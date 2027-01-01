# DynamoDB module

Creates an on-demand, encrypted incident table keyed by `incident_id` with a `record_type`/`created_at` GSI for newest-first incident listing. Production enables point-in-time recovery and deletion protection; development keeps costs lower. Inputs: table name, environment, tags. Outputs: table name/ARN. The runtime role receives GetItem, PutItem, UpdateItem on this table and Query on the listing index.
