resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  default_root_object = "index.html"

  origin {
    origin_id   = "s3-frontend"
    domain_name = aws_s3_bucket.frontend.bucket_regional_domain_name
  }

  default_cache_behavior {
    target_origin_id       = "s3-frontend"
    viewer_protocol_policy = "allow-all" # ב-AWS אמיתי: redirect-to-https
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]

    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }
  }

  # כדי שרענון בדף כמו /alerts לא יחזיר שגיאה (React Router)
  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

output "frontend_url" {
  value = "http://${lower(aws_cloudfront_distribution.frontend.id)}.cloudfront.localhost:4566"
}