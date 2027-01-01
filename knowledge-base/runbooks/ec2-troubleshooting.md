# EC2 CPU and instance health troubleshooting

## Confirm what was observed

Check the instance ID, the `CPUUtilization` metric period and statistic, the time range, and whether the spike is sustained. Compare CPU credits for burstable instance families. CloudWatch Agent metrics such as memory and disk are available only when the agent is configured; do not infer them from EC2 default metrics.

## Investigate

1. Review instance status checks and recent state transitions.
2. Correlate the metric window with application logs, deployment activity, and scheduled jobs.
3. Inspect process-level CPU data using an approved access path such as Systems Manager Session Manager.
4. Check network, disk, and memory metrics where agents publish them.
5. Compare the instance size and workload pattern with the expected baseline.

## Corrective actions

Scale or optimize the workload after confirming the process and capacity cause. Consider a larger instance or a scaling policy for sustained load. Reboot only when an operator has confirmed it is safe and the target is in the approved remediation allowlist. Preserve instance and application evidence before making changes.

## Sources

- [EC2 monitoring metrics](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/viewing_metrics_with_cloudwatch.html)
- [EC2 status checks](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/monitoring-system-instance-status-check.html)
