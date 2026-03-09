# Deployment Guide

Complete deployment instructions for the LLM Evaluation Framework.

## Prerequisites

- Docker Desktop 20.10+ or Docker Engine 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum (16GB recommended for GPU support)
- 20GB disk space

## Quick Start

### 1. Clone and Configure

```bash
git clone https://github.com/your-username/secure-llm-ops.git
cd secure-llm-ops
```

### 2. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Generate secure credentials
openssl rand -hex 32  # Use for API_KEY
openssl rand -base64 32  # Use for POSTGRES_PASSWORD

# Edit .env and update the values
nano .env  # or your preferred editor
```

Required variables in `.env`:
- `POSTGRES_USER`: Database username (default: mlflow_user)
- `POSTGRES_PASSWORD`: **CHANGE THIS** strong password
- `POSTGRES_DB`: Database name (default: mlflow)
- `API_KEY`: **CHANGE THIS** API authentication key
- `ENVIRONMENT`: development or production
- `DEBUG`: true or false

### 3. Launch Services

```bash
# Build and start all containers
docker-compose up --build -d

# Verify all services are running
docker-compose ps
```

Expected output:
```
NAME                COMMAND                  SERVICE     STATUS
secure-llm-ops-llm_api-1      "uvicorn main:app"       llm_api     Up (healthy)
secure-llm-ops-mlflow-1       "mlflow server"          mlflow      Up (healthy)
secure-llm-ops-ollama-1       "ollama serve"           ollama      Up (healthy)
secure-llm-ops-postgres-1     "docker-entrypoint.sh"   postgres    Up (healthy)
```

### 4. Download Models (First Time Only)

**Linux/Mac:**
```bash
bash setup.sh
```

**Windows (PowerShell):**
```powershell
.\setup.ps1
```

This downloads:
- `Llama-3.2-1B-Instruct-GGUF` (807 MB) - Chatbot model
- `mistral` (4.1 GB) - Judge model

### 5. Test the API

```bash
# Test health endpoint (no auth required)
curl http://localhost:8000/health

# Test authenticated endpoint
curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: YOUR_API_KEY_FROM_ENV" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is machine learning?"}'
```

### 6. Run Evaluation

```bash
# Install Python dependencies (if running locally)
pip install -r evaluator/requirements.txt

# Run evaluation with custom dataset
python evaluator/judge.py --config evaluator/config.json --dataset evaluator/dataset.json

# Or use the demo dataset
python evaluator/judge.py
```

### 7. View Results

- **MLflow Dashboard**: http://localhost:5000
- **API Documentation**: http://localhost:8000/docs (if DEBUG=true)
- **HTML Reports**: Check `./reports/` directory

## Service Details

### Ports

| Service | Port | Description |
|---------|------|-------------|
| API | 8000 | FastAPI chatbot endpoint |
| MLflow | 5000 | Metrics dashboard |
| Ollama | 11434 | LLM inference engine |
| PostgreSQL | 5432 | Database (internal only) |

### Volumes

Persistent data stored in Docker volumes:

```bash
# List volumes
docker volume ls | grep secure-llm-ops

# Backup volumes
docker run --rm -v secure-llm-ops_postgres_data:/data -v $(pwd)/backups:/backup \
  alpine tar czf /backup/postgres_backup_$(date +%Y%m%d).tar.gz -C /data .
```

## Production Deployment

### SSL/TLS Configuration

Use nginx or traefik as reverse proxy:

```nginx
# nginx example
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Environment Configuration

Update `.env` for production:

```bash
ENVIRONMENT=production
DEBUG=false
API_KEY=your-strong-production-key
POSTGRES_PASSWORD=your-strong-password

# Add allowed origins for CORS (update in api/main.py)
```

### Resource Limits

Add to `docker-compose.yml`:

```yaml
services:
  llm_api:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
```

### GPU Support (NVIDIA)

Uncomment in `docker-compose.yml`:

```yaml
ollama:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

Requires:
- NVIDIA GPU
- NVIDIA Container Toolkit installed

## Monitoring

### Health Checks

```bash
# Check all services
docker-compose ps

# View logs
docker-compose logs -f llm_api
docker-compose logs -f mlflow
docker-compose logs -f ollama

# Check specific container
docker-compose exec llm_api python -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```

### Metrics

MLflow provides:
- Run-level metrics (per prompt)
- Aggregated metrics (full evaluation)
- Artifacts (HTML reports, model info)

Access at: http://localhost:5000

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker-compose logs

# Restart specific service
docker-compose restart llm_api

# Full reset (WARNING: deletes data)
docker-compose down -v
docker-compose up --build
```

### Models Not Loading

```bash
# Verify models are downloaded
docker-compose exec ollama ollama list

# Re-download if needed
docker-compose exec ollama ollama pull mistral
docker-compose exec ollama ollama pull hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF:latest
```

### API Returns 403 (Forbidden)

Check:
1. API key in `.env` matches request header
2. `X-API-Key` header is set correctly
3. In development, set `DEBUG=true` to bypass auth for testing

### Database Connection Errors

```bash
# Verify PostgreSQL is running
docker-compose exec postgres pg_isready -U mlflow_user

# Check connection string
docker-compose exec mlflow env | grep POSTGRES
```

### Rate Limiting Issues

Adjust in `api/main.py`:

```python
MAX_REQUESTS_PER_MINUTE = 100  # Increase if needed
```

## Backup and Restore

### Backup

```bash
# Create backups directory
mkdir -p backups

# Backup PostgreSQL
docker-compose exec -T postgres pg_dump -U mlflow_user mlflow > backups/mlflow_$(date +%Y%m%d).sql

# Backup volumes
docker run --rm -v secure-llm-ops_mlflow_artifacts:/data -v $(pwd)/backups:/backup \
  alpine tar czf /backup/artifacts_$(date +%Y%m%d).tar.gz -C /data .
```

### Restore

```bash
# Restore database
cat backups/mlflow_YYYYMMDD.sql | docker-compose exec -T postgres psql -U mlflow_user mlflow

# Restore artifacts
docker run --rm -v secure-llm-ops_mlflow_artifacts:/data -v $(pwd)/backups:/backup \
  alpine tar xzf /backup/artifacts_YYYYMMDD.tar.gz -C /data
```

## Scaling

### Multi-Instance API

Use docker-compose scale:

```bash
docker-compose up -d --scale llm_api=3
```

Add load balancer (nginx, HAProxy, or cloud load balancer).

### External Database

For production, use managed PostgreSQL:

```yaml
# docker-compose.yml
# Comment out postgres service, update connection strings
mlflow:
  command: >
    mlflow server
    --backend-store-uri postgresql://user:pass@your-db-host:5432/mlflow
```

## Maintenance

### Update Dependencies

```bash
# Pull latest images
docker-compose pull

# Rebuild with new dependencies
docker-compose build --no-cache

# Restart
docker-compose up -d
```

### Clean Up

```bash
# Remove stopped containers
docker-compose rm

# Remove unused images
docker image prune

# Remove unused volumes (WARNING: deletes data)
docker volume prune
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: LLM Evaluation

on: [push, pull_request]

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up environment
        run: |
          cp .env.example .env
          echo "API_KEY=${{ secrets.API_KEY }}" >> .env

      - name: Start services
        run: docker-compose up -d

      - name: Wait for healthy state
        run: |
          timeout 300 bash -c 'until docker-compose ps | grep -q "healthy"; do sleep 5; done'

      - name: Run evaluation
        run: |
          pip install -r evaluator/requirements.txt
          python evaluator/judge.py

      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: evaluation-report
          path: reports/
```

## Support

For issues and questions:
- Check existing [Issues](https://github.com/your-username/secure-llm-ops/issues)
- Read [SECURITY.md](SECURITY.md) for security concerns
- Review [README.md](README.md) for architecture details

## License

See [LICENSE](LICENSE) file for details.
