import math
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import yfinance as yf
from services.cache_managers import MarketCache
from core.config import settings
from services.container import rabbitmq_publisher
from helpers.constants import STOCK_PRICE_FANOUT_EXCHANGE
from ..shared.worker_alert_service import WorkerAlertService
from ..shared.worker_asset_service import WorkerAssetService


logger = logging.getLogger(__name__)


class PriceMonitor:
    def __init__(
            self,
            market_cache: MarketCache,
            alert_service: WorkerAlertService,
            asset_service: WorkerAssetService,
        ):
        self.market_cache = market_cache
        self.alert_service = alert_service
        self.asset_service = asset_service
        self.rabbitmq_publisher = rabbitmq_publisher

    async def run_loop(self, interval: int = 60) -> None:
        logger.info("PriceMonitor started...")
        while True:
            try:
                start_time = asyncio.get_event_loop().time()
                
                logger.debug("Starting worker iteration...")
                await self.run_worker()
                logger.debug("Worker iteration completed successfully.")
                
                elapsed = asyncio.get_event_loop().time() - start_time
                sleep_time = max(0, interval - elapsed)
                
                logger.debug(f"Worker took {elapsed:.2f}s, sleeping for {sleep_time:.2f}s")
                await asyncio.sleep(sleep_time)

            except asyncio.CancelledError:
                logger.info("PriceMonitor is shutting down...")
                break
            except Exception as e:
                logger.exception(f"Critical error in PriceMonitor: {e}")
                await asyncio.sleep(interval)

    async def run_worker(self) -> None:
        logger.info("Starting Worker iteration")
        loop = asyncio.get_running_loop()
        
        active_symbols = await self.alert_service.get_active_symbols()
        
        active_prices = await loop.run_in_executor(None, self.fetch_prices_from_api, active_symbols)
        cached_prices = await self.market_cache.get_prices(active_symbols)

        updates_needed = {}

        for symbol, new_price in active_prices.items():
            old_price = cached_prices.get(symbol)
            
            if old_price is None or float(old_price) != float(new_price):
                updates_needed[symbol] = new_price

        if updates_needed:
            logger.info(f"Detected {len(updates_needed)} price changes. Updating systems...")
            
            redis_formatted_updates = {f"stock:price:{s}": p for s, p in updates_needed.items()}

            try:
                await self.market_cache.set_prices(redis_formatted_updates)
            except Exception as redis_error:
                logger.error(f"Redis failure (cache update skipped): {redis_error}")

            await self.asset_service.bulk_update_prices(updates_needed, send_event=True)
            await self.rabbitmq_publisher.publish_to_exchange(STOCK_PRICE_FANOUT_EXCHANGE, updates_needed)
        else:
            logger.info("No price changes detected. Systems are up to date.")

    def fetch_prices_from_api(self, symbols: list[str], chunk_size: int = 50) -> dict:
        all_prices = {}

        def get_chunks(lst: list[str], n: int):
            for i in range(0, len(lst), n):
                yield lst[i:i + n]

        def fetch_chunk(chunk: list[str]) -> dict:
            try:
                tickers = yf.Tickers(" ".join(chunk))
                data = tickers.history(
                    period="1d",
                    interval="1m",
                    progress=False,
                    timeout=settings.PRICE_FETCH_TIMEOUT_SECONDS
                )
                
                if data is not None and not data.empty and 'Close' in data.columns:
                    latest_data = data['Close'].iloc[-1]
                    batch_prices = latest_data.to_dict()

                    chunk_prices = {}
                    for symbol, price in batch_prices.items():
                        if price is not None and not math.isnan(price):
                            chunk_prices[symbol] = round(float(price), 2)
                        else:
                            logger.warning(f"Invalid price for {symbol}: {price}")
                    return chunk_prices
                else:
                    logger.warning(f"No valid data returned for chunk: {chunk}")
                    return {}
            except Exception as e:
                logger.error(f"Error fetching batch {chunk}: {e}")
                return {}

        chunks = list(get_chunks(symbols, chunk_size))
        if not chunks:
            return all_prices

        max_workers = min(4, len(chunks))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(fetch_chunk, chunk) for chunk in chunks]
            for future in as_completed(futures):
                all_prices.update(future.result())

        return all_prices
