output "database_endpoint" {
  description = "RDS endpoint"
  value       = module.database.endpoint
}

output "database_address" {
  description = "RDS address"
  value       = module.database.address
}

output "database_port" {
  description = "RDS port"
  value       = module.database.port
}

output "database_name" {
  description = "Database name"
  value       = module.database.database_name
}

output "database_username" {
  description = "Database master username"
  value       = module.database.master_username
  sensitive   = true
}

output "database_credentials_secret_arn" {
  description = "ARN of database credentials secret"
  value       = module.database.credentials_secret_arn
}

output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}
