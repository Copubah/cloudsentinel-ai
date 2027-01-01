# Lambda timeout and execution failure troubleshooting

## Confirm what was observed

Record function name, version or alias, request ID when available, exact error, duration, configured timeout, and the affected time window. Do not include event payload secrets.

## Investigate

1. Review `Errors`, `Duration`, `Throttles`, `ConcurrentExecutions`, and `IteratorAge` for stream consumers.
2. Search the function log group for the matching request ID and exception stack.
3. Compare duration with timeout and inspect downstream service latency and retry behavior.
4. Check recent code, layer, configuration, memory, and timeout changes.
5. Verify reserved concurrency and account concurrency pressure.
6. For VPC-connected functions, check subnet address availability and endpoint or NAT paths.

## Corrective actions

Fix the measured bottleneck or exception, then validate with a representative event. Increase timeout or memory only when measurements support that change. Use idempotency and bounded retries for transient dependency errors.

## Sources

- [Lambda troubleshooting](https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting.html)
- [Lambda metrics](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-metrics.html)
