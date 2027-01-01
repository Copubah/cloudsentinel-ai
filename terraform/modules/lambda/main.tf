resource "aws_lambda_function" "app" {
  function_name    = var.function_name
  role             = var.role_arn
  runtime          = "python3.12"
  handler          = "cloudsentinel.handler.lambda_handler"
  filename         = var.package_path
  source_code_hash = filebase64sha256(var.package_path)
  memory_size      = var.memory_size
  timeout          = var.timeout
  architectures    = ["arm64"]
  environment { variables = var.environment }
  tracing_config { mode = "Active" }
  tags = var.tags
}

resource "aws_cloudwatch_event_rule" "alarm_state" {
  name        = "${var.function_name}-alarm-state"
  description = "Send CloudWatch alarms entering ALARM state to CloudSentinel for analysis."
  event_pattern = jsonencode({
    source        = ["aws.cloudwatch"]
    "detail-type" = ["CloudWatch Alarm State Change"]
    detail = {
      state = { value = ["ALARM"] }
    }
  })
  tags = var.tags
}

resource "aws_cloudwatch_event_target" "alarm_state" {
  rule      = aws_cloudwatch_event_rule.alarm_state.name
  target_id = "CloudSentinelLambda"
  arn       = aws_lambda_function.app.arn
}

resource "aws_lambda_permission" "eventbridge" {
  statement_id  = "AllowCloudWatchAlarmEvents"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.app.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.alarm_state.arn
}
