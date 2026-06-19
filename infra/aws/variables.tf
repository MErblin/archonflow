# =============================================================================
# ArchonFlow — AWS Terraform Variables
# =============================================================================

variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment (development, staging, production)"
  type        = string
  default     = "development"

  validation {
    condition     = contains(["development", "staging", "production"], var.environment)
    error_message = "Environment must be development, staging, or production."
  }
}

# ECS
variable "supervisor_cpu" {
  description = "CPU units for the supervisor task (1024 = 1 vCPU)"
  type        = number
  default     = 512
}

variable "supervisor_memory" {
  description = "Memory (MiB) for the supervisor task"
  type        = number
  default     = 1024
}

variable "supervisor_desired_count" {
  description = "Number of supervisor task instances"
  type        = number
  default     = 1
}

# RDS
variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t4g.micro"
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "archonflow"
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "archonflow"
  sensitive   = true
}

variable "db_password" {
  description = "Database master password"
  type        = string
  sensitive   = true
}

# Redis
variable "redis_node_type" {
  description = "ElastiCache node type"
  type        = string
  default     = "cache.t4g.micro"
}
