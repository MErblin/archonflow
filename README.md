<div align="center">

# 🏛️ ArchonFlow

### Multi-Agent Orchestration with Persistent Memory & Human Oversight

[![CI](https://github.com/yourusername/archonflow/actions/workflows/ci.yml/badge.svg)](https://github.com/yourusername/archonflow/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Pydantic AI](https://img.shields.io/badge/Pydantic_AI-0.2+-purple.svg)](https://ai.pydantic.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![A2A Protocol](https://img.shields.io/badge/A2A-Protocol-orange.svg)](https://a2a-protocol.org/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-blue.svg)](https://modelcontextprotocol.io/)

*A production-ready framework for orchestrating AI agents with persistent memory, human oversight gates, and cloud-native deployment on both AWS and Azure.*

</div>

---

## 🎯 What is ArchonFlow?

ArchonFlow is an open-source multi-agent orchestration system that implements the **A2A (Agent-to-Agent)** and **MCP (Model Context Protocol)** standards. It enables teams of specialized AI agents to collaborate on complex tasks while maintaining robust human oversight through checkpoint approval gates.

---

## 🚀 Key Features

* 🤖 **Multi-Agent Orchestration**: Supervisor + Specialist agents (Researcher, Analyst, Writer) with role-based delegation.
* 🧠 **Persistent Memory**: Cross-session memory powered by [Mem0](https://mem0.ai/) with user, session, and agent scopes.
* ⏸️ **Human Oversight**: Approval checkpoints where agents pause for human review before sensitive operations.
* 🔗 **A2A Protocol**: Agent Cards and task delegation following the Agent-to-Agent specification.
* 🔧 **MCP Tool Servers**: Standardized tool access (web search, file system, database) via Model Context Protocol.
* 📊 **Real-Time Dashboard**: Streamlit-based Oversight dashboard for workflow monitoring and approval management.
* ☁️ **Dual-Cloud Deployment**: Terraform IaC for both AWS (ECS Fargate) and Azure (Container Apps).
* 🔍 **Observability**: Built-in tracing with Pydantic Logfire and OpenTelemetry.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User Request]) --> Gateway[FastAPI Gateway]
    Gateway --> Graph[Orchestration Graph]
    
    subgraph Graph Nodes
        Graph --> Intake[Intake]
        Intake --> Plan[Plan]
        Plan --> Delegate[Delegate]
        Delegate --> Execute[Execute]
        Execute --> Oversight{Oversight Gate}
        Oversight -- Approved --> Synth[Synthesize]
        Oversight -- Rejected/Feedback --> Plan
        Synth --> Complete([Complete])
    end

    subgraph Agents
        Supervisor[Supervisor Agent]
        Researcher[Researcher Agent]
        Analyst[Analyst Agent]
        Writer[Writer Agent]
    end

    subgraph Memory & Tools
        Memory[(Mem0 Store)]
        Tools[MCP Tool Servers]
    end

    Plan -.-> Supervisor
    Delegate -.-> Supervisor
    Execute -.-> Researcher & Analyst & Writer
    Researcher & Analyst & Writer <--> Memory
    Researcher & Analyst & Writer <--> Tools
```

---

## 🚀 Quick Start

### Prerequisites

* Python 3.12+
* [uv](https://docs.astral.sh/uv/) (extremely fast package installer and resolver)
* Docker (for local backing services)

### 1. Clone & Install

```bash
git clone https://github.com/yourusername/archonflow.git
cd archonflow

# Install dependencies using uv
uv sync
```

### 2. Start Local Services

```bash
# Start PostgreSQL, Redis, and Qdrant
docker-compose up -d
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env and supply your API keys (at minimum, set OPENAI_API_KEY)
```

### 4. Run the API Server

```bash
# Start the FastAPI server on port 8001 (port 8000 is reserved for local LLM proxy)
uv run uvicorn src.api.main:app --host 127.0.0.1 --port 8001
```

### 5. Run the Dashboard

```bash
# Start the Streamlit dashboard on port 8501
uv run streamlit run src/dashboard/app.py
```

### 6. Try It Out

* **API Docs**: [http://localhost:8001/docs](http://localhost:8001/docs)
* **Dashboard**: [http://localhost:8501](http://localhost:8501)
* **Health Check**: [http://localhost:8001/api/v1/health](http://localhost:8001/api/v1/health)

---

## 📋 API Endpoints

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/v1/health` | Health check |
| `GET` | `/api/v1/agents` | List all agent cards (A2A) |
| `GET` | `/api/v1/agents/{role}` | Get specific agent card |
| `GET` | `/api/v1/tools` | List MCP tools |
| `POST` | `/api/v1/oversight/workflows` | Submit new workflow |
| `GET` | `/api/v1/oversight/workflows` | List all workflows |
| `GET` | `/api/v1/oversight/workflows/{id}` | Get workflow status |
| `GET` | `/api/v1/oversight/approvals` | List pending approvals |
| `POST` | `/api/v1/oversight/approvals` | Submit approval decision |

---

## 🧪 Testing

```bash
# Run all tests
uv run pytest tests/ -v

# Run with coverage
uv run pytest tests/ -v --cov=src --cov-report=html

# Linting and Formatting
uv run ruff check src/ tests/
uv run ruff format src/ tests/
```

---

## ☁️ Deployment

### AWS (ECS Fargate + Step Functions)

```bash
cd infra/aws
terraform init
terraform plan -var="db_password=your-secure-password"
terraform apply
```

**Deployed Resources:**
* VPC with public/private subnets
* ECS Fargate cluster + service
* RDS PostgreSQL (state store)
* ElastiCache Redis (session cache)
* ECR (container registry)
* ALB (load balancer)
* CloudWatch (logs + metrics)

### Azure (Container Apps)

```bash
cd infra/azure
terraform init
terraform plan -var="db_password=your-secure-password"
terraform apply
```

**Deployed Resources:**
* Resource Group
* Container Apps Environment + App
* PostgreSQL Flexible Server
* Azure Cache for Redis
* Container Registry (ACR)
* Key Vault (secrets)
* Log Analytics

### CI/CD

* **GitHub Actions**: `.github/workflows/ci.yml` (lint + test) and `deploy.yml` (AWS)
* **Azure Pipelines**: `azure-pipelines.yml` (build → test → ACR → Container Apps)

---

## 📁 Project Structure

```
archonflow/
├── .github/workflows/          # CI/CD pipelines
├── infra/
│   ├── aws/                    # AWS Terraform (ECS, RDS, ElastiCache)
│   └── azure/                  # Azure Terraform (Container Apps, PSQL)
├── src/
│   ├── core/                   # Config, models, logging
│   ├── agents/                 # Supervisor + specialist agents
│   ├── memory/                 # Mem0 integration
│   ├── oversight/              # Human Oversight checkpoints
│   ├── tools/                  # MCP tool servers
│   ├── graph/                  # Workflow orchestration graph
│   ├── api/                    # FastAPI application
│   └── dashboard/              # Streamlit Oversight dashboard
├── tests/                      # pytest test suite
├── Dockerfile                  # Multi-stage Docker build with uv
├── docker-compose.yml          # Local dev services (Postgre, Redis, Qdrant)
├── pyproject.toml              # Project configuration (uv)
└── azure-pipelines.yml         # Azure DevOps pipeline
```

---

## 📜 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with ❤️ using Pydantic AI, Mem0, and modern Python**

*If you find this useful, please ⭐ the repo!*

</div>
