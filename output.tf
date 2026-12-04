output "vector_bucket_arn" {
  description = "ARN of the S3 Vectors vector bucket"
  value       = aws_s3vectors_vector_bucket.vectors.vector_bucket_arn
}

output "index_arn" {
  description = "ARN of the vector index"
  value       = aws_s3vectors_index.main.index_arn
}