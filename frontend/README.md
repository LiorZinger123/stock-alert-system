# Frontend

The Stock Alert System frontend is built with React 19, Vite, and TypeScript.

## Technology Stack

- React 19 and React Router
- TanStack React Query
- Zustand
- Axios
- WebSocket
- Material UI and Emotion
- Sass
- React Hook Form and Zod resolvers
- ESLint and Stylelint

## Structure

- `src/components`: UI components and pages.
- `src/services/api`: REST API clients.
- `src/services/queries`: Queries and mutations.
- `src/hooks`: Authentication, debounce, and WebSocket hooks.
- `src/store`: Zustand stores.
- `src/lib`: Query Client configuration.
- `src/utils`: Schemas, constants, and interfaces.

## Prerequisites

- Node.js LTS.
- npm.
- The backend running at `http://localhost:8000`.

## Configuration

```powershell
cd frontend
Copy-Item .env.example .env
npm install
```

Environment values:

```text
VITE_BACKEND_URL=http://localhost:8000
VITE_GOOGLE_CLIENT_ID=your_google_client_id
```

When Google login is not used, `VITE_GOOGLE_CLIENT_ID` may remain empty.

## Development

```powershell
npm run dev
```

The Vite development server is normally available at `http://localhost:5173`.

## Docker

The frontend is built and served through Nginx:

```powershell
docker compose up -d --build frontend
```

Docker URL: `http://localhost:3000`.

## Build and Lint

Create a production build:

```powershell
npm run build
```

The build runs TypeScript compilation and linting before creating the Vite output.

Run lint only:

```powershell
npm run lint
```

Apply available automatic fixes:

```powershell
npm run lint:fix
```

## Main Components

- Dashboard: Main application view.
- Asset Search: Stock search.
- Alert Form: Create and update alerts.
- Alerts List: Display and manage alert status.
- Login/Register: Local and Google authentication.

## WebSocket

Real-time updates are received through [useWebSocket.ts](src/hooks/useWebSocket.ts).
The WebSocket URL is built from `VITE_BACKEND_URL` and connects to `/ws/{user_id}`.
