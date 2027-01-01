# IAM access denied and suspicious access troubleshooting

## Confirm what was observed

Capture the AWS service, action, affected resource ARN, principal ARN, Region, request ID, and timestamp. Redact tokens, credentials, and sensitive payloads.

## Investigate

1. Review the CloudTrail event and verify the identity, source, session issuer, and event source.
2. Check attached identity policies, permissions boundaries, session policies, SCPs, resource policies, and explicit denies.
3. Confirm the requested resource and Region are correct and that the principal has the intended trust relationship.
4. Compare the activity with known role assumption and deployment patterns.
5. For suspicious behavior, preserve relevant CloudTrail evidence and follow the organization’s incident response process.

## Corrective actions

Grant only the specific missing action on the required resources after verifying business need. For suspected credential compromise, contain the principal using the incident response procedure and rotate or revoke credentials through the approved identity workflow. Never broaden permissions to `*` as a diagnostic workaround.

## Sources

- [IAM troubleshooting](https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
