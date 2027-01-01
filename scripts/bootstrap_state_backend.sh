#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <globally-unique-bucket-name> <aws-region>" >&2
  exit 2
fi
bucket_name="$1"
region="$2"
aws_cli=(aws --region "$region")

if [[ "$region" == "us-east-1" ]]; then
  "${aws_cli[@]}" s3api create-bucket --bucket "$bucket_name"
else
  "${aws_cli[@]}" s3api create-bucket --bucket "$bucket_name" \
    --create-bucket-configuration "LocationConstraint=$region"
fi
"${aws_cli[@]}" s3api put-public-access-block --bucket "$bucket_name" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
"${aws_cli[@]}" s3api put-bucket-versioning --bucket "$bucket_name" \
  --versioning-configuration Status=Enabled
"${aws_cli[@]}" s3api put-bucket-encryption --bucket "$bucket_name" \
  --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

policy_file="$(mktemp)"
trap 'rm -f "$policy_file"' EXIT
cat > "$policy_file" <<POLICY
{"Version":"2012-10-17","Statement":[{"Sid":"DenyInsecureTransport","Effect":"Deny","Principal":"*","Action":"s3:*","Resource":["arn:aws:s3:::$bucket_name","arn:aws:s3:::$bucket_name/*"],"Condition":{"Bool":{"aws:SecureTransport":"false"}}}]}
POLICY
"${aws_cli[@]}" s3api put-bucket-policy --bucket "$bucket_name" --policy "file://$policy_file"
echo "State backend bucket configured: $bucket_name ($region)"
