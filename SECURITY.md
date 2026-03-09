# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Security Features

This project implements multiple layers of security for production LLM deployment:

### API Security

- **API Key Authentication**: All endpoints (except `/health`) require a valid API key via `X-API-Key` header
- **Rate Limiting**: 10 requests per minute per IP address to prevent abuse
- **Input Validation**: Pydantic schemas validate all inputs (max 2000 chars for prompts)
- **CORS Configuration**: Controlled cross-origin resource sharing
- **Request Timeout**: 60-second timeout on LLM calls to prevent resource exhaustion

### Data Security

- **Environment Variables**: All sensitive configuration stored in `.env` (never committed to Git)
- **Strong Password Policy**: PostgreSQL credentials must be strong (20+ characters recommended)
- **No Hardcoded Secrets**: All secrets injected via environment variables
- **Artifact Isolation**: ML artifacts stored in dedicated volumes with restricted access

### Network Security

- **Internal Network**: All services communicate through isolated Docker network
- **Service Dependencies**: Health checks ensure services start in correct order
- **Connection Strings**: Database connections use parameterized configuration

### Logging & Monitoring

- **Structured Logging**: All API calls logged with timestamps and request details
- **Error Tracking**: Failed authentication attempts and rate limit violations logged
- **MLflow Tracking**: All evaluations tracked with full audit trail

## Configuration Best Practices

### 1. Environment Setup

```bash
# Copy the example environment file
cp .env.example .env

# Generate a strong API key
openssl rand -hex 32

# Generate a strong database password
openssl rand -base64 32
```

### 2. Production Checklist

Before deploying to production:

- [ ] Change all default passwords in `.env`
- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Configure CORS to allow only your domain
- [ ] Set up HTTPS/TLS with reverse proxy (nginx/traefik)
- [ ] Enable database backups
- [ ] Configure log aggregation
- [ ] Set up monitoring and alerting
- [ ] Review and adjust rate limiting thresholds
- [ ] Implement secret management (AWS Secrets Manager, HashiCorp Vault, etc.)

### 3. Secret Management

**Development**:
- Use `.env` file (in `.gitignore`)
- Rotate keys regularly

**Production**:
- Use dedicated secret management service
- Enable secret rotation
- Use IAM roles instead of long-lived credentials where possible

## Reporting a Vulnerability

If you discover a security vulnerability:

1. **DO NOT** open a public issue
2. Email the maintainer directly with:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

Expected response time: 48 hours

## Security Updates

Security patches are released as soon as possible after discovery. Subscribe to releases to stay updated.

## Known Limitations

### MLflow Host Validation

MLflow 2.14.3 includes host validation that can interfere with Docker healthchecks. This is mitigated by:
- Using `MLFLOW_SERVER_ALLOWED_HOSTS=*` in containerized environments
- Python-based healthcheck instead of curl to avoid host header issues

For production, configure specific allowed hosts via environment variables.

### Rate Limiting

Current implementation uses in-memory storage. For multi-instance deployments, use Redis-backed rate limiting.

## Dependencies

This project uses fixed dependency versions to prevent supply chain attacks. Regularly audit dependencies with:

```bash
pip install safety
safety check -r api/requirements.txt
safety check -r evaluator/requirements.txt
```

## Compliance

This framework is designed for evaluation environments. For production deployment in regulated industries:

- Implement data retention policies
- Add audit logging to database
- Encrypt data at rest
- Implement access controls (RBAC)
- Add compliance reporting features

## License

See LICENSE file for details.
