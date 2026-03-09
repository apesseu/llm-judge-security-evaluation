-- Initialize MLflow database
-- This script runs automatically when PostgreSQL container starts for the first time
-- Note: The database 'mlflow' is automatically created by POSTGRES_DB env var

-- Connect to the mlflow database
\c mlflow

-- Grant privileges to the configured user
GRANT ALL PRIVILEGES ON SCHEMA public TO CURRENT_USER;
