provider "aws" {
  region     = "us-east-1"
  access_key = "test"
  secret_key = "test"

  s3_use_path_style           = true
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true

  endpoints {
    s3             = "http://localhost:4566"
    ecr            = "http://localhost:4566"
    secretsmanager = "http://localhost:4566"
    rds            = "http://localhost:4566"
    elasticache    = "http://localhost:4566"
    mq = "http://localhost:4566"
    ecs  = "http://localhost:4566"
    iam  = "http://localhost:4566"
    logs = "http://localhost:4566"
    ec2 = "http://localhost:4566"
    elbv2 = "http://localhost:4566"
    cloudfront = "http://localhost:4566"
  }
}

# Frontend
resource "aws_s3_bucket" "frontend" {
  bucket = "stock-alert-frontend"
}

# Images
resource "aws_ecr_repository" "backend" {
  name = "stock-alert-backend"
}

# Secrets
resource "aws_secretsmanager_secret" "backend" {
  name = "stock-alert/backend"
}

# Postgres
variable "db_password" {
  type      = string
  sensitive = true
}

resource "aws_db_instance" "db" {
  identifier          = "stock-alert-db"
  engine              = "postgres"
  engine_version      = "15"
  instance_class      = "db.t3.micro"
  allocated_storage   = 20
  db_name             = "stockalert"
  username            = "postgres"
  password            = var.db_password
  skip_final_snapshot = true
}

# Redis
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id = "stock-alert-redis"
  description          = "Redis for stock alert"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_clusters   = 1
}

output "ecr_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "db_address" {
  value = aws_db_instance.db.address
}

output "db_port" {
  value = aws_db_instance.db.port
}

output "redis_address" {
  value = aws_elasticache_replication_group.redis.primary_endpoint_address
}

# RabbitMQ
variable "mq_password" {
  type      = string
  sensitive = true
}

resource "aws_mq_broker" "rabbitmq" {
  broker_name                = "stock-alert-mq"
  engine_type                = "RabbitMQ"
  engine_version             = "3.13"
  host_instance_type         = "mq.t3.micro"
  auto_minor_version_upgrade = true

  user {
    username = "appuser"
    password = var.mq_password
  }
}