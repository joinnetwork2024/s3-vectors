# s3-vectors

Build an Amazon S3 Vectors database with Terraform, verify it with real questions, and—if you want to—compare it side by side with Pinecone using the scripts in `script/`.

---

## What is in this repo

| File | Description |
| :--- | :--- |
| `main.tf` | Creates the vector bucket and index |
| `provider.tf` | Configures Terraform and the AWS provider (`var.aws_region`) |
| `variables.tf` | Defines region and tags (defaults to `us-east-1`) |
| `output.tf` | Prints the bucket and index ARNs after `apply` |
| `script/aws_verify.py` | Tests the S3 vector database with sample queries |
| `script/pine_aws_verify.py` | Compares S3 Vectors against Pinecone live |

---

## Prerequisites

- **AWS Account** with credentials configured locally
- **Terraform** `>= 1.5` with the AWS provider `>= 6.24.0` *(S3 Vectors resources landed in v6)*
- **Python 3** with `boto3` (`pip install boto3`)
- **Ollama** running the exact same embedding model used to generate your stored vectors *(required for test and compare steps)*
- **Pinecone API key** *(only required for the optional compare step)*

---

## 1. Create the S3 vector database

```bash
git clone [https://github.com/joinnetwork2024/s3-vectors.git](https://github.com/joinnetwork2024/s3-vectors.git)
cd s3-vectors
terraform init
terraform plan
terraform apply