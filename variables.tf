variable "aws_region" {
  description = "AWS region to deploy pentest Lambda functions"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Prefix for all resource names"
  type        = string
  default     = "vector-lab"
}

variable "results_bucket_name" {
  description = "S3 bucket name for storing scan results. Leave empty to auto-generate."
  type        = string
  default     = ""
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 300
}

variable "lambda_memory" {
  description = "Lambda function memory in MB"
  type        = number
  default     = 256
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default = {
    Project     = "vector"
    Environment = "lab"
    ManagedBy   = "terraform"
  }
}
