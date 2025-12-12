# Deployment Instructions

You have successfully simulated the project locally using **LocalStack**. To complete the "Deployment Analysis" and get real AWS metrics, follow these steps to deploy to your **AWS Learner Lab** account.

## Prerequisites
1.  **AWS Credentials**: Ensure you have your `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` from the Learner Lab console.
2.  **Terraform**: Installed on your machine.

## Step 1: Configure Credentials
Export your credentials in your terminal:

```bash
export AWS_ACCESS_KEY_ID="your_access_key"
export AWS_SECRET_ACCESS_KEY="your_secret_key"
export AWS_SESSION_TOKEN="your_session_token"
export AWS_REGION="us-east-1"
```

## Step 2: Provision Infrastructure
Navigate to the AWS deploy directory and apply the Terraform configuration:

```bash
cd deploy/aws
terraform init
terraform apply
```
*Type `yes` when prompted.*

This will create:
*   An **EC2 Instance** (t2.micro) running Docker.
*   An **S3 Bucket** for receipts.
*   **IAM Roles** for secure access.

## Step 3: Get the Public IP
After Terraform completes, it will output the `public_ip` of your instance.
Example output:
```
public_ip = "54.123.45.67"
```

## Step 4: Run the Load Test (Against AWS)
Now, run the Locust test from your local machine, pointing it at the AWS IP:

```bash
# From the project root
source venv/bin/activate
python3 -m locust -f experiments/locustfile.py --headless -u 10 -r 2 --run-time 30s --host http://<AWS_PUBLIC_IP>:8080 --csv experiments/results_aws
```

## Step 5: Analyze & Compare
Generate the chart for the AWS run:

```bash
python3 experiments/analyze.py experiments/results_aws_stats_history.csv experiments/
```

Now you can compare `experiments/response_time.png` (LocalStack) with the new AWS chart!

## Step 6: Cleanup (Important!)
To avoid burning through your Learner Lab budget, destroy the resources when done:

```bash
cd deploy/aws
terraform destroy
```
