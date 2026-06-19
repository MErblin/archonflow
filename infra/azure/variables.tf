# =============================================================================
# ArchonFlow — Azure Terraform Variables
# =============================================================================

variable "azure_location" {
  description = "Azure region for deployment"
  type        = string
  default     = "uksouth"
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

# Container Apps
variable "supervisor_cpu" {
  description = "CPU cores for the supervisor container (e.g., 0.5, 1.0, 2.0)"
  type        = number
  default     = 0.5
}

variable "supervisor_memory" {
  description = "Memory for the supervisor container (e.g., '1Gi', '2Gi')"
  type        = string
  default     = "1Gi"
}

# PostgreSQL
variable "db_sku" {
  description = "PostgreSQL Flexible Server SKU"
  type        = string
  default     = "B_Standard_B1ms"
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "archonflow"
}

variable "db_username" {
  description = "Database administrator username"
  type        = string
  default     = "archonflow"
  sensitive   = true
}

variable "db_password" {
  description = "Database administrator password"
  type        = string
  sensitive   = true
}

# Secrets
variable "openai_api_key" {
  description = "OpenAI API key"
  type        = string
  sensitive   = true
  default     = ""
}
