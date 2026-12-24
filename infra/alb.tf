# רשת ברירת המחדל
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

# הכתובת החיצונית
resource "aws_lb" "main" {
  name               = "stock-alert-alb"
  load_balancer_type = "application"
  subnets            = data.aws_subnets.default.ids
}

# לאן להעביר, ואיך לבדוק שתקין
resource "aws_lb_target_group" "backend" {
  name     = "stock-alert-backend"
  port     = 8000
  protocol = "HTTP"
  vpc_id   = data.aws_vpc.default.id

  health_check {
    path    = "/health"
    matcher = "200"
  }
}

# מאזין בפורט 80 ומעביר ל-backend
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.backend.arn
  }
}

output "alb_dns" {
  value = aws_lb.main.dns_name
}