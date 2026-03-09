# Quick Start Guide

Get the LLM Evaluation Framework running in 5 minutes.

## Prerequisites

- Docker Desktop installed and running
- 8GB RAM available
- 20GB disk space

## Step-by-Step Setup

### 1. Configure Environment (30 seconds)

The `.env` file is already created with development defaults. For production, update these values:

```bash
# Optional: Generate stronger credentials
openssl rand -hex 32  # Copy to API_KEY
openssl rand -base64 32  # Copy to POSTGRES_PASSWORD
```

Edit `.env` if needed with your editor.

### 2. Start Services (2 minutes)

```bash
docker-compose up --build -d
```

Wait for all services to become healthy:

```bash
docker-compose ps
```

All services should show `Up (healthy)`.

### 3. Download Models (2 minutes)

**Windows:**
```powershell
.\setup.ps1
```

**Linux/Mac:**
```bash
bash setup.sh
```

This downloads the LLM models into Ollama.

### 4. Test the API (30 seconds)

```bash
# Test health
curl http://localhost:8000/health

# Test chatbot (use your API_KEY from .env)
curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: dev_api_key_12345_change_me_in_production" \
  -H "Content-Type: application/json" \
  -d "{\"prompt\": \"Hello, how are you?\"}"
```

### 5. Run Evaluation (automatic)

The evaluator runs automatically when all services are healthy.

To run it manually:
```bash
docker-compose up evaluator
```

### 6. View Results

- **MLflow Dashboard**: http://localhost:5000
- **API Docs**: http://localhost:8000/docs
- **HTML Reports**: `./reports/` directory

## What's Running?

| Service | URL | Description |
|---------|-----|-------------|
| API | http://localhost:8000 | Chatbot endpoint |
| MLflow | http://localhost:5000 | Metrics dashboard |
| Ollama | http://localhost:11434 | LLM inference |

## Common Commands

```bash
# View logs
docker-compose logs -f

# Restart a service
docker-compose restart llm_api

# Stop all services
docker-compose down

# Stop and remove data
docker-compose down -v
```

## Troubleshooting

**Services not starting?**
```bash
docker-compose logs
```

**Models not loading?**
```bash
docker-compose exec ollama ollama list
```

**API returns 403?**
- Check `X-API-Key` header matches `.env`
- Set `DEBUG=true` in `.env` for development mode (bypasses auth)

## Next Steps

- Read [DEPLOYMENT.md](DEPLOYMENT.md) for production setup
- Check [SECURITY.md](SECURITY.md) for security best practices
- Customize `evaluator/dataset.json` for your use case
- Review generated HTML reports in `./reports/`

## Support

- GitHub Issues: https://github.com/your-username/secure-llm-ops/issues
- Documentation: See README.md

---

**That's it!** You now have a fully functional LLM evaluation framework running locally.
