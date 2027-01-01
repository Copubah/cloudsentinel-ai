# API Gateway elevated 5xx troubleshooting

## Confirm what was observed

Identify API, stage, route, status code, request ID, integration type, and time range. Separate API Gateway generated errors from backend integration errors.

## Investigate

1. Compare `5XXError`, `IntegrationLatency`, and `Latency` with request volume.
2. Review access and execution logs using request IDs, with request/response body tracing disabled unless tightly controlled.
3. Check backend health, Lambda errors, throttling, and timeout settings.
4. Look for recent deployment, authorizer, mapping, quota, or integration changes.
5. Confirm configured integration timeout and backend capacity.

## Corrective actions

Restore or scale the failing backend, correct the integration configuration, or roll back a verified bad deployment. Keep authentication and throttling protections enabled during mitigation.

## Sources

- [API Gateway CloudWatch metrics](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-metrics-and-dimensions.html)
- [API Gateway troubleshooting](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-troubleshooting.html)
