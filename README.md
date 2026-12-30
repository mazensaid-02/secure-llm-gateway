# Secure LLM Gateway

A secure API gateway for Large Language Model (LLM) inference, built with **FastAPI, vLLM, and MySQL**.

The gateway provides centralized API key authentication, per-client rate limiting, tokenization, inference request handling, and usage tracking.

## Architecture

```mermaid
flowchart TD
    A[Client Application] --> B[FastAPI Gateway]
    B --> C[API Key Authentication]
    C --> D[Rate Limiting]
    D --> E[Tokenization]
    E --> F[Token Limit Validation]
    F --> G[vLLM Inference Server]
    G --> H[Usage Tracking]
    H --> I[(MySQL Database)]
    G --> B
    B --> A
```

## Technology Stack

| Component | Technology |
|---|---|
| Backend API | Python, FastAPI |
| Inference Server | vLLM |
| Language Model | Qwen3-1.7B |
| Database | MySQL |
| ORM | SQLAlchemy |
| HTTP Client | HTTPX |
| Rate Limiting | llm-rate-limiter-kit |
| Data Validation | Pydantic |
| Container Runtime | Docker |

## Implemented Features

### 1. LLM Inference Integration

- FastAPI gateway connected to a separate vLLM inference server.
- Asynchronous HTTP communication using HTTPX.
- Chat completion requests forwarded to the configured model.
- Prompt tokenization using the vLLM `/tokenize` endpoint.
- Response validation using Pydantic schemas.

### 2. API Key Authentication

- API key generation for clients.
- SHA-256 hashing before storing API keys in MySQL.
- Verification of incoming API keys.
- Association of API keys with registered clients.
- Validation of API key and client active status.
- Raw API keys are not stored in the database.

### 3. Per-Client Rate Limiting

The gateway enforces three independent limits for each client.

| Limiter | Default limit | Purpose |
|---|---:|---|
| Requests per minute (RPM) | 60 | Restricts request frequency |
| Tokens per minute (TPM) | 100,000 | Controls token consumption |
| Concurrent requests | 2 | Limits simultaneous inference requests |

**Implementation details:**

- Uses the external `llm-rate-limiter-kit` Python package.
- Maintains a dedicated limiter registry for each client.
- Checks request limits before inference.
- Uses vLLM tokenization to estimate prompt token consumption.
- Reserves `prompt_tokens + max_tokens` before inference for conservative token admission control.
- Releases concurrency slots after request processing, including when errors occur.

### 4. Usage Tracking

The gateway records actual token consumption after successful inference.

Each usage record contains:

| Field | Description |
|---|---|
| `id` | Unique usage record identifier |
| `client_id` | Client associated with the request |
| `model` | Model identifier returned by vLLM |
| `prompt_tokens` | Number of prompt tokens |
| `completion_tokens` | Number of generated tokens |
| `total_tokens` | Total tokens consumed |
| `created_at` | Usage record timestamp |

Usage records are persisted in MySQL using SQLAlchemy.

## Request Processing Flow

1. A client submits a chat completion request with an API key.
2. FastAPI authenticates the client.
3. The gateway acquires a concurrency slot.
4. The RPM limiter checks request frequency.
5. The gateway tokenizes the prompt through vLLM.
6. The TPM limiter checks the estimated token reservation.
7. The gateway forwards the request to vLLM.
8. The inference response is validated.
9. Actual token usage is stored in MySQL.
10. The response is returned to the client.
11. The concurrency slot is released.

## Database Schema

The gateway currently uses three database tables.

| Table | Responsibility |
|---|---|
| `clients` | Stores registered clients |
| `api_keys` | Stores hashed API keys and their status |
| `usage_records` | Stores per-client token usage |

## Local Development

### Prerequisites

- Python
- Docker
- MySQL
- A running vLLM inference server
- The configured Qwen3-1.7B model

### 1. Clone the repository

```powershell
git clone https://github.com/mazensaid-02/secure-llm-gateway.git
cd secure-llm-gateway
```

### 2. Create and activate the virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Configure the application using the provided `.env.example` as a reference.

Set the database connection, inference server URL, model configuration, and rate limits according to your environment.

### 5. Start the FastAPI application

```powershell
python -m uvicorn backend.app.main:app --reload --port 8001
```

The API is available at:

```text
http://localhost:8001
```

Interactive API documentation:

```text
http://localhost:8001/docs
```

Ensure MySQL and the vLLM inference server are running and reachable before sending chat completion requests.

## Repository

GitHub: https://github.com/mazensaid-02/secure-llm-gateway