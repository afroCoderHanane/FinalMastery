# =============================================================================
# AWS Learner Lab Terraform Configuration
# Uses LabRole IAM role for EC2 instance permissions
# =============================================================================

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# =============================================================================
# Variables
# =============================================================================

variable "aws_region" {
  description = "AWS region to deploy to"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t2.micro"
}

variable "project_name" {
  description = "Project name for resource tagging"
  type        = string
  default     = "online-store"
}

# =============================================================================
# Data Sources
# =============================================================================

# Get the LabRole IAM role (pre-created in AWS Learner Lab)
data "aws_iam_role" "lab_role" {
  name = "LabRole"
}

# Get the latest Ubuntu 22.04 AMI
data "aws_ami" "ubuntu" {
  most_recent = true

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }

  owners = ["099720109477"] # Canonical
}

# Get default VPC (simpler for Learner Lab)
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

# =============================================================================
# IAM Instance Profile (using LabRole)
# =============================================================================

resource "aws_iam_instance_profile" "app_profile" {
  name = "${var.project_name}-profile"
  role = data.aws_iam_role.lab_role.name
}

# =============================================================================
# Security Group
# =============================================================================

resource "aws_security_group" "app_sg" {
  name        = "${var.project_name}-sg"
  description = "Allow HTTP and SSH traffic"
  vpc_id      = data.aws_vpc.default.id

  # SSH access
  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # API access
  ingress {
    description = "API"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # All outbound traffic
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name    = "${var.project_name}-sg"
    Project = var.project_name
  }
}

# =============================================================================
# S3 Bucket for Receipts
# =============================================================================

resource "aws_s3_bucket" "receipts" {
  bucket_prefix = "${var.project_name}-receipts-"
  force_destroy = true

  tags = {
    Name    = "${var.project_name}-receipts"
    Project = var.project_name
  }
}

# =============================================================================
# EC2 Instance
# =============================================================================

resource "aws_instance" "app_server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = data.aws_subnets.default.ids[0]
  iam_instance_profile   = aws_iam_instance_profile.app_profile.name
  vpc_security_group_ids = [aws_security_group.app_sg.id]

  user_data = templatefile("${path.module}/user_data.sh", {
    s3_bucket  = aws_s3_bucket.receipts.id
    aws_region = var.aws_region
  })

  tags = {
    Name    = "${var.project_name}-server"
    Project = var.project_name
  }

  # Wait for instance to be ready
  lifecycle {
    create_before_destroy = true
  }
}

# =============================================================================
# Outputs
# =============================================================================

output "instance_public_ip" {
  description = "Public IP of the EC2 instance"
  value       = aws_instance.app_server.public_ip
}

output "instance_public_dns" {
  description = "Public DNS of the EC2 instance"
  value       = aws_instance.app_server.public_dns
}

output "s3_bucket_name" {
  description = "Name of the S3 bucket for receipts"
  value       = aws_s3_bucket.receipts.id
}

output "api_url" {
  description = "API endpoint URL"
  value       = "http://${aws_instance.app_server.public_ip}:8080"
}

output "ssh_command" {
  description = "SSH command to connect to instance"
  value       = "ssh -i ~/.ssh/labsuser.pem ubuntu@${aws_instance.app_server.public_ip}"
}
