# AWS Local README

This guide describes how to run the system in a local AWS-style environment using Floci and Terraform.
Stop the regular Docker Compose setup first because both environments use port 3000.

All commands are for PowerShell and run from the project root.
The site is served at http://localhost:3000.

## Prerequisites

- Docker Desktop.
- AWS CLI v2.
- Terraform.
- Node.js.
- Python 3.11 with the backend dependencies.
- A `backend/.env` file.
- The files under `infra/`, including `docker-compose.floci.yml`, `env.ps1`, and `nginx.conf`.

`DB_PASSWORD` and `RABBITMQ_DEFAULT_PASS` must contain only English letters and digits.
The database password needs at least 8 characters and the RabbitMQ password at least 12.

## 1. Start Floci

```powershell
docker compose stop
docker compose -f infra/docker-compose.floci.yml up -d
. .\infra\env.ps1
terraform -chdir=infra init
```

## 2. Create the image repository and secrets

```powershell
terraform -chdir=infra apply -target="aws_ecr_repository.backend" -target="aws_secretsmanager_secret.app"

foreach ($key in "JWT_SECRET","DB_PASSWORD","RABBITMQ_DEFAULT_PASS","SMTP_PASSWORD") {
  [IO.File]::WriteAllText("$PWD\secret.tmp", (Get-EnvValue $key))
  aws secretsmanager put-secret-value --secret-id "stock-alert/$key" --secret-string file://secret.tmp
  Remove-Item secret.tmp
}
```

## 3. Build and push the backend image

```powershell
$repo = terraform -chdir=infra output -raw ecr_url
aws ecr get-login-password | docker login --username AWS --password-stdin $repo.Split('/')[0]
docker build -t "${repo}:latest" ./backend
docker push "${repo}:latest"
```

## 4. Create the infrastructure

```powershell
terraform -chdir=infra apply
```

## 5. Create the database tables

```powershell
cd backend
$env:DB_HOST="localhost"
$env:DB_PORT="7001"
$env:DB_NAME="stockalert"
$env:DB_USER="postgres"
$env:DB_PASSWORD=$env:TF_VAR_db_password
alembic upgrade head
Remove-Item Env:DB_HOST, Env:DB_PORT, Env:DB_NAME, Env:DB_USER, Env:DB_PASSWORD
cd ..
```

If `db_port` in the Terraform outputs is not `7001`, use that value instead.

## 6. Upload the frontend

```powershell
cd frontend
npm install
$env:VITE_BACKEND_URL="http://localhost:8080"
$env:VITE_GOOGLE_CLIENT_ID="<the Client ID from docker-compose.yml>"
npm run build
aws s3 sync dist s3://stock-alert-frontend --delete
Remove-Item Env:VITE_BACKEND_URL, Env:VITE_GOOGLE_CLIENT_ID
cd ..
```

## 7. Update the proxy

A new setup has a new CloudFront ID:

```powershell
terraform -chdir=infra output -raw frontend_url
```

Copy the host name without `http://` or the port into `infra/nginx.conf`, then run:

```powershell
docker compose -f infra/docker-compose.floci.yml restart frontend-proxy
```

## Updating the Code

Build and push the backend image again, then force a new ECS deployment:

```powershell
foreach ($s in "backend","price_monitor","trigger_checker","price_broadcast","email_consumer","outbox","db_sync") {
  aws ecs update-service --cluster stock-alert --service $s --force-new-deployment --query "service.serviceName" --output text
}
```

Repeat the frontend build and upload step after frontend changes.

In Floci, if the old backend container remains running or the ALB loses its target:

```powershell
$c = docker ps -a --format "{{.Names}}" | Where-Object { $_ -like "floci-aws-ecs-*-backend" }
if ($c) { docker rm -f $c }
terraform -chdir=infra apply -replace="aws_ecs_service.backend"
```

## Health Checks

```powershell
docker ps --filter "name=floci-aws-ecs" --format "table {{.Names}}\t{{.Status}}"
curl.exe -i http://localhost:8080/health
aws logs tail /ecs/stock-alert/backend --since 5m
```

Then verify in the browser:

- Sign up and log in.
- View live price updates.
- Create an alert.
- Receive the email.

## Troubleshooting

| Problem | Solution |
|---|---|
| `Unable to locate credentials` | `. .\infra\env.ps1` |
| `502` on `localhost:3000` | Restart the frontend proxy. |
| `503 No targets available` | Replace the backend ECS service. |
| `Disallowed CORS origin` | Update `origins` in `backend/main.py` and rebuild. |
| `ACCESS_REFUSED` from RabbitMQ | Make sure the password matches in `.env`, the secret, and the broker. |
| A worker keeps restarting | Check `aws logs tail /ecs/stock-alert/<name> --since 5m`. |
| `ERR_CONNECTION_REFUSED` | Verify the frontend was built with port `8080`. |

## Stop and Delete

Stop while preserving local data:

```powershell
docker compose -f infra/docker-compose.floci.yml stop
```

Delete all Terraform resources:

```powershell
. .\infra\env.ps1
terraform -chdir=infra destroy
```

## Related Documentation

- [Docker Compose README](README-DOCKER-COMPOSE.md)
- [Backend README](../backend/README.md)
- [Frontend README](../frontend/README.md)
- [Project README](../README.md)
