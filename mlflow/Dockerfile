FROM ghcr.io/mlflow/mlflow:latest

RUN pip install -q psycopg2-binary

# Note: MLflow 2.14.3 security module can raise HTTPException for host validation
# in containerized environments. The healthcheck uses Python urllib instead of curl
# to avoid installation dependencies and network configuration issues.
# For production, configure proper host validation via MLFLOW_SERVER_ALLOWED_HOSTS.
