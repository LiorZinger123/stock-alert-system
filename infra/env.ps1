$env:AWS_ENDPOINT_URL="http://localhost:4566"
$env:AWS_DEFAULT_REGION="us-east-1"
$env:AWS_ACCESS_KEY_ID="test"
$env:AWS_SECRET_ACCESS_KEY="test"

function Get-EnvValue($name) {
  ((Get-Content backend\.env | Where-Object { $_ -match "^$name=" }) -split '=',2)[1].Trim().Trim('"').Trim("'")
}

$env:TF_VAR_db_password = Get-EnvValue "DB_PASSWORD"
$env:TF_VAR_mq_password = Get-EnvValue "RABBITMQ_DEFAULT_PASS"
$env:TF_VAR_smtp_user   = Get-EnvValue "SMTP_USER"