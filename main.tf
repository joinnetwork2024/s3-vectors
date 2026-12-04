resource "aws_s3vectors_vector_bucket" "vectors" {
  vector_bucket_name = "my-vectors-bucket"
}

resource "aws_s3vectors_index" "main" {
  vector_bucket_name = aws_s3vectors_vector_bucket.vectors.vector_bucket_name
  index_name         = "my-index"
  data_type          = "float32"
  dimension          = 768
  distance_metric    = "cosine"

  metadata_configuration {
    non_filterable_metadata_keys = ["source_text"]
  }
}

