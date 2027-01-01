# RDS database connectivity and timeout troubleshooting

## Confirm what was observed

Capture the database identifier, endpoint, port, client timestamp, error text, and whether the failure is intermittent or continuous. Avoid storing credentials or full connection strings in incident evidence.

## Investigate

1. Check RDS instance or cluster status, failover events, and recent maintenance.
2. Review `DatabaseConnections`, CPU, free memory, storage, and relevant engine metrics over the same time window.
3. Verify the client uses the current endpoint and correct port.
4. Check security group and network ACL rules from the application source, plus DNS resolution and routing.
5. Inspect application connection pool limits, retry behavior, and database engine logs.
6. Determine whether connection limits or a recent deployment caused pool exhaustion.

## Corrective actions

Restore connectivity by correcting the verified network, endpoint, pool, or capacity issue. Use bounded retries with backoff and avoid retry storms. Do not expose database ports publicly. Do not recommend credential rotation unless evidence indicates credential compromise or expiry.

## Sources

- [Troubleshooting Amazon RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Troubleshooting.html)
- [RDS CloudWatch metrics](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/monitoring-cloudwatch.html)
