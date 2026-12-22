locals {
  secret_names = ["JWT_SECRET", "DB_PASSWORD", "RABBITMQ_DEFAULT_PASS", "SMTP_PASSWORD"]

  app_env = {
    FRONTEND_URL = "http://${lower(aws_cloudfront_distribution.frontend.id)}.cloudfront.localhost:4566"
    DB_HOST               = "host.docker.internal"
    DB_PORT               = tostring(aws_db_instance.db.port)
    DB_NAME               = "stockalert"
    DB_USER               = "postgres"
    REDIS_HOST            = "host.docker.internal"
    REDIS_PORT            = "6379"
    RABBITMQ_HOST         = regex("//([^:/]+)", aws_mq_broker.rabbitmq.instances[0].endpoints[0])[0]
    RABBITMQ_DEFAULT_USER = "appuser"
  }
}

resource "aws_secretsmanager_secret" "app" {
  for_each = toset(local.secret_names)
  name     = "stock-alert/${each.key}"
}

resource "aws_ecs_cluster" "main" {
  name = "stock-alert"
}

resource "aws_cloudwatch_log_group" "backend" {
  name = "/ecs/stock-alert/backend"
}

# ההרשאה ש-ECS משתמש בה כדי למשוך image, לקרוא סודות ולכתוב לוגים
resource "aws_iam_role" "execution" {
  name = "stock-alert-execution"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "secrets" {
  role = aws_iam_role.execution.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = [for s in aws_secretsmanager_secret.app : s.arn] }]
  })
}

resource "aws_ecs_task_definition" "backend" {
  family             = "stock-alert-backend"
  network_mode       = "bridge" # ב-AWS אמיתי עם Fargate: awsvpc
  execution_role_arn = aws_iam_role.execution.arn

  container_definitions = jsonencode([{
    name         = "backend"
    image        = "${aws_ecr_repository.backend.repository_url}:latest"
    essential    = true
    memory       = 512
    portMappings = [{ containerPort = 8000, hostPort = 8001 }]
    environment  = [for k, v in local.app_env : { name = k, value = v }]
    secrets      = [for k, s in aws_secretsmanager_secret.app : { name = k, valueFrom = s.arn }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.backend.name
        "awslogs-region"        = "us-east-1"
        "awslogs-stream-prefix" = "ecs"
      }
    }
  }])
}

resource "aws_ecs_service" "backend" {
  name            = "backend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.backend.arn
  desired_count   = 1
  deployment_minimum_healthy_percent = 0
  deployment_maximum_percent         = 100

  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 8000
  }

  depends_on = [aws_lb_listener.http]
}