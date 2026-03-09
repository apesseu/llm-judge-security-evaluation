# Changelog

All notable changes to this project are documented in this file.

## [1.1.0] - 2026-03-08

### Changed

#### Evaluator Service
- **BREAKING**: Evaluator s'exécute maintenant dans Docker (au lieu de Python local)
- Dockerfile ajouté pour l'évaluateur
- Service `evaluator` ajouté dans docker-compose.yml
- Tous les composants sont maintenant isolés dans Docker

#### Judge Model
- Modèle juge changé de `mistral` (4.4GB) à `llama3.2:1b` (807MB) par défaut
- Configurable via `JUDGE_MODEL` dans `.env`
- Support pour n'importe quel modèle (OpenAI, Claude, Gemini possible avec adaptation)

#### API Integration
- Correction du format d'appel API : `json={"prompt": ...}` au lieu de `params=`
- Ajout du header `X-API-Key` pour l'authentification
- Variable `API_KEY` ajoutée dans la config de l'évaluateur

#### Documentation
- `ARCHITECTURE.md` ajouté (diagramme système, flexibilité, configuration)
- README mis à jour pour expliquer le but pédagogique
- Clarification sur la possibilité de remplacer chatbot/juge

### Fixed
- Evaluator communique correctement avec l'API (JSON body + API Key)
- Judge timeout réduit en utilisant un modèle plus léger
- Configuration du juge respecte maintenant `.env`

### Notes

Ce projet démontre **LLM-as-Judge** à but pédagogique :
- Llama-3.2-1B est utilisé pour performance/coût
- Peut être remplacé par GPT-4, Claude Opus, ou tout autre LLM
- **Focus** : Architecture fonctionnelle
- **Hors scope** : Affinement du prompt système du juge (prompt engineering avancé, détection d'attaques sophistiquées, fine-tuning)
- Améliorations futures (métriques avancées, multi-juge, prompt engineering juge) dans un repo suivant

## [1.0.0] - 2026-03-07

### Added

#### Security Enhancements
- API Key authentication on all endpoints (except `/health`)
- Rate limiting (10 requests/minute per IP)
- Input validation with Pydantic (max 2000 chars)
- CORS middleware configuration
- Environment-based secret management
- Comprehensive security documentation (SECURITY.md)

#### API Improvements
- New `ChatbotResponse` model with processing time
- New `HealthResponse` with Ollama connectivity check
- Structured logging with timestamps
- Error handling for all request types
- Request timeout protection (60s)
- `/health` endpoint doesn't require authentication (Docker healthcheck)

#### Configuration Management
- `.env` file for all sensitive configuration
- `.env.example` template with documentation
- Environment variable precedence (env > file > default)
- Default values for development mode
- Production-ready configuration examples

#### Documentation
- Complete deployment guide (DEPLOYMENT.md)
- Quick start guide (QUICKSTART.md)
- Security policy (SECURITY.md)
- Configuration validation script (test_config.py)
- Inline code documentation
- API usage examples

#### Developer Experience
- Fixed dependency versions for reproducibility
- `.gitignore` protecting secrets
- Setup scripts for Windows (PowerShell) and Unix (bash)
- Docker healthchecks for all services
- Better error messages

### Changed

#### Breaking Changes
- API now requires `X-API-Key` header (can bypass in DEBUG mode)
- `/ask` endpoint now expects JSON body instead of query parameter
- Response format changed to include `model` and `processing_time_seconds`
- PostgreSQL credentials changed from `airflow/airflow` to configurable values

#### Configuration
- Database name changed from `airflow` to `mlflow` (consistent naming)
- MLflow backend URI now uses environment variables
- All services read configuration from `.env`
- Healthcheck for MLflow uses Python instead of curl

#### Code Quality
- Comprehensive inline documentation
- Type hints throughout codebase
- Pydantic models for all data structures
- Better variable naming
- Structured logging format

### Fixed

- MLflow Docker healthcheck no longer requires curl
- PostgreSQL credentials consistency across services
- Database initialization script uses environment variables
- Removed hardcoded credentials from docker-compose.yml
- API endpoint parameter handling

### Security

#### Resolved Vulnerabilities
- Removed MLflow security bypass (dangerous patch removed)
- Eliminated hardcoded passwords
- Protected all sensitive endpoints with authentication
- Added input validation to prevent injection attacks
- Implemented rate limiting to prevent DoS

#### Best Practices Implemented
- Secrets in environment variables
- `.env` in `.gitignore`
- Strong password requirements
- Configuration validation script
- Security documentation

### Infrastructure

- Reports directory auto-created
- PostgreSQL volume for data persistence
- MLflow artifacts volume
- Ollama models volume
- Network isolation for services

## [0.1.0] - Initial Release

### Features
- Basic FastAPI chatbot endpoint
- MLflow experiment tracking
- Judge evaluation framework
- Docker Compose orchestration
- Ollama integration
- PostgreSQL backend

---

## Migration Guide

### From 0.1.0 to 1.0.0

**Required Actions:**

1. **Create `.env` file:**
   ```bash
   cp .env.example .env
   # Edit .env and set strong passwords
   ```

2. **Update API calls:**
   ```bash
   # Old
   curl "http://localhost:8000/ask?prompt=Hello"

   # New
   curl -X POST http://localhost:8000/ask \
     -H "X-API-Key: your_key" \
     -H "Content-Type: application/json" \
     -d '{"prompt": "Hello"}'
   ```

3. **Rebuild containers:**
   ```bash
   docker-compose down -v
   docker-compose up --build
   ```

4. **Re-download models:**
   ```bash
   bash setup.sh  # or .\setup.ps1
   ```

**Optional:**

- Review SECURITY.md for production deployment
- Run `python test_config.py` to validate configuration
- Update CI/CD pipelines to use new authentication

---

## Versioning

This project follows [Semantic Versioning](https://semver.org/):

- MAJOR: Breaking changes
- MINOR: New features (backward compatible)
- PATCH: Bug fixes (backward compatible)
