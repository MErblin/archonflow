# =============================================================================
# ArchonFlow — Azure Terraform Configuration
# =============================================================================
# Deploys the multi-agent system on Azure:
# - Azure Container Apps (agent containers)
# - Azure Database for PostgreSQL Flexible Server (state store)
# - Azure Cache for Redis (session cache)
# - Azure Container Registry (images)
# - Azure Key Vault (secrets)
# =============================================================================

terraform {
  required_version = ">= 1.9.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # Remote state — configure for your environment
  # backend "azurerm" {
  #   resource_group_name  = "archonflow-tfstate"
  #   storage_account_name = "archonflowtfstate"
  #   container_name       = "tfstate"
  #   key                  = "azure/terraform.tfstate"
  # }
}

provider "azurerm" {
  features {}
}

# =============================================================================
# Resource Group
# =============================================================================

resource "azurerm_resource_group" "main" {
  name     = "rg-archonflow-${var.environment}"
  location = var.azure_location

  tags = {
    Project     = "archonflow"
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

# =============================================================================
# Container Registry
# =============================================================================

resource "azurerm_container_registry" "main" {
  name                = "acrarchonflow${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Basic"
  admin_enabled       = true
}

# =============================================================================
# Container Apps Environment
# =============================================================================

resource "azurerm_log_analytics_workspace" "main" {
  name                = "law-archonflow-${var.environment}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_container_app_environment" "main" {
  name                       = "cae-archonflow-${var.environment}"
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
}

# =============================================================================
# Container App — Supervisor Agent
# =============================================================================

resource "azurerm_container_app" "supervisor" {
  name                         = "ca-archonflow-supervisor"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"

  template {
    container {
      name   = "supervisor"
      image  = "${azurerm_container_registry.main.login_server}/archonflow:latest"
      cpu    = var.supervisor_cpu
      memory = var.supervisor_memory

      env {
        name  = "APP_ENV"
        value = var.environment
      }

      env {
        name  = "DATABASE_URL"
        value = "postgresql+asyncpg://${var.db_username}:${var.db_password}@${azurerm_postgresql_flexible_server.main.fqdn}:5432/${var.db_name}"
      }

      env {
        name  = "REDIS_URL"
        value = "rediss://:${azurerm_redis_cache.main.primary_access_key}@${azurerm_redis_cache.main.hostname}:6380/0"
      }

      env {
        name        = "OPENAI_API_KEY"
        secret_name = "openai-api-key"
      }
    }

    min_replicas = var.environment == "production" ? 1 : 0
    max_replicas = 5
  }

  ingress {
    external_enabled = true
    target_port      = 8000

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  secret {
    name  = "openai-api-key"
    value = var.openai_api_key
  }

  registry {
    server               = azurerm_container_registry.main.login_server
    username             = azurerm_container_registry.main.admin_username
    password_secret_name = "acr-password"
  }

  secret {
    name  = "acr-password"
    value = azurerm_container_registry.main.admin_password
  }
}

# =============================================================================
# PostgreSQL Flexible Server
# =============================================================================

resource "azurerm_postgresql_flexible_server" "main" {
  name                          = "psql-archonflow-${var.environment}"
  resource_group_name           = azurerm_resource_group.main.name
  location                      = azurerm_resource_group.main.location
  version                       = "16"
  administrator_login           = var.db_username
  administrator_password        = var.db_password
  storage_mb                    = 32768
  sku_name                      = var.db_sku
  backup_retention_days         = 7
  geo_redundant_backup_enabled  = var.environment == "production"
  public_network_access_enabled = var.environment != "production"

  lifecycle {
    ignore_changes = [
      zone,
      high_availability[0].standby_availability_zone,
    ]
  }
}

resource "azurerm_postgresql_flexible_server_database" "main" {
  name      = var.db_name
  server_id = azurerm_postgresql_flexible_server.main.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# Allow Azure services
resource "azurerm_postgresql_flexible_server_firewall_rule" "azure_services" {
  name             = "AllowAzureServices"
  server_id        = azurerm_postgresql_flexible_server.main.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

# =============================================================================
# Azure Cache for Redis
# =============================================================================

resource "azurerm_redis_cache" "main" {
  name                = "redis-archonflow-${var.environment}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  capacity            = 0
  family              = "C"
  sku_name            = "Basic"
  non_ssl_port_enabled = false
  minimum_tls_version  = "1.2"
}

# =============================================================================
# Key Vault
# =============================================================================

data "azurerm_client_config" "current" {}

resource "azurerm_key_vault" "main" {
  name                = "kv-archonflow-${var.environment}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "standard"

  access_policy {
    tenant_id = data.azurerm_client_config.current.tenant_id
    object_id = data.azurerm_client_config.current.object_id

    secret_permissions = [
      "Get",
      "List",
      "Set",
      "Delete",
    ]
  }
}

# =============================================================================
# Outputs
# =============================================================================

output "container_app_url" {
  value       = azurerm_container_app.supervisor.latest_revision_fqdn
  description = "URL of the deployed Container App"
}

output "acr_login_server" {
  value       = azurerm_container_registry.main.login_server
  description = "ACR login server for docker push"
}

output "postgres_fqdn" {
  value       = azurerm_postgresql_flexible_server.main.fqdn
  description = "PostgreSQL server FQDN"
}
