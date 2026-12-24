variable "smtp_user" {
  type = string
}

locals {
  workers = ["price_monitor", "trigger_checker", "price_broadcast", "email_consumer", "outbox", "db_sync"]
}

resource "aws_cloudwatch_log_group" "worker" {
  for_each = toset(local.workers)
  name     = "/ecs/stock-alert/${each.key}"
}

resource "aws_ecs_task_definition" "worker" {
  for_each           = toset(local.workers)
  family             = "stock-alert-${each.key}"
  network_mode       = "bridge"
  execution_role_arn = aws_iam_role.execution.arn

  container_definitions = jsonencode([{
    name        = each.key
    image       = "${aws_ecr_repository.backend.repository_url}:latest" # אותו image
    command     = ["python", "-m", "workers.${each.key}.main"]         # פקודה אחרת
    essential   = true
    memory      = 256
    environment = [for k, v in merge(local.app_env, { SMTP_USER = var.smtp_user }) : { name = k, value = v }]
    secrets     = [for k, s in aws_secretsmanager_secret.app : { name = k, valueFrom = s.arn }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.worker[each.key].name
        "awslogs-region"        = "us-east-1"
        "awslogs-stream-prefix" = "ecs"
      }
    }
  }])
}

resource "aws_ecs_service" "worker" {
  for_each        = toset(local.workers)
  name            = each.key
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.worker[each.key].arn
  desired_count   = 1
}