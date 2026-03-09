#!/usr/bin/env python3
"""
Configuration validation script for secure-llm-ops
Verifies environment setup before deployment
"""

import os
import sys
from pathlib import Path


def check_env_file():
    """Check if .env file exists"""
    env_path = Path(".env")
    if not env_path.exists():
        print("❌ .env file not found")
        print("   Run: cp .env.example .env")
        return False
    print("✓ .env file exists")
    return True


def check_required_vars():
    """Check if required environment variables are set"""
    required_vars = [
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "API_KEY",
        "ENVIRONMENT"
    ]

    from dotenv import load_dotenv
    load_dotenv()

    missing = []
    weak_passwords = []

    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing.append(var)
        elif var in ["POSTGRES_PASSWORD", "API_KEY"]:
            if len(value) < 16:
                weak_passwords.append(f"{var} (only {len(value)} chars)")

    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        return False

    print("✓ All required environment variables set")

    if weak_passwords:
        print(f"⚠️  Weak passwords detected: {', '.join(weak_passwords)}")
        print("   Passwords should be 20+ characters for production")

    return True


def check_default_values():
    """Check for insecure default values"""
    from dotenv import load_dotenv
    load_dotenv()

    insecure_defaults = {
        "POSTGRES_PASSWORD": [
            "airflow",
            "changeme",
            "password",
            "mlflow",
            "ChangeMoi"
        ],
        "API_KEY": [
            "dev_key",
            "test_key",
            "changeme",
            "ChangeMoi"
        ]
    }

    issues = []
    for var, bad_values in insecure_defaults.items():
        value = os.getenv(var, "")
        for bad in bad_values:
            if bad.lower() in value.lower():
                issues.append(f"{var} contains '{bad}'")

    if issues:
        print(f"⚠️  Insecure default values detected:")
        for issue in issues:
            print(f"   - {issue}")
        print("   Generate secure values with: openssl rand -hex 32")
        return False

    print("✓ No default passwords detected")
    return True


def check_gitignore():
    """Check if .gitignore protects .env"""
    gitignore_path = Path(".gitignore")
    if not gitignore_path.exists():
        print("⚠️  .gitignore not found")
        return False

    with open(gitignore_path) as f:
        content = f.read()

    if ".env" not in content:
        print("❌ .env not in .gitignore")
        return False

    print("✓ .gitignore protects secrets")
    return True


def check_docker_files():
    """Check if required Docker files exist"""
    required_files = [
        "docker-compose.yml",
        "api/Dockerfile",
        "evaluator/Dockerfile",
        "mlflow/Dockerfile"
    ]

    missing = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing.append(file_path)

    if missing:
        print(f"❌ Missing Docker files: {', '.join(missing)}")
        return False

    print("✓ All Docker files present")
    return True


def check_directories():
    """Ensure required directories exist"""
    dirs = ["reports", "scripts"]
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
    print("✓ Required directories created")
    return True


def main():
    print("="*60)
    print("Secure LLM Ops - Configuration Check")
    print("="*60)
    print()

    checks = [
        ("Environment file", check_env_file),
        ("Docker files", check_docker_files),
        ("Directories", check_directories),
        ("Git protection", check_gitignore),
    ]

    # Try to import python-dotenv
    try:
        import dotenv
        checks.extend([
            ("Required variables", check_required_vars),
            ("Default values", check_default_values),
        ])
    except ImportError:
        print("⚠️  python-dotenv not installed, skipping environment validation")
        print("   Install with: pip install python-dotenv")

    results = []
    for name, check_func in checks:
        print(f"\nChecking {name}...")
        try:
            result = check_func()
            results.append(result)
        except Exception as e:
            print(f"❌ Error: {e}")
            results.append(False)

    print("\n" + "="*60)
    if all(results):
        print("✓ All checks passed! Ready to deploy.")
        print("\nNext steps:")
        print("  1. docker-compose up --build -d")
        print("  2. bash setup.sh (or .\\setup.ps1 on Windows)")
        print("  3. python evaluator/judge.py")
        return 0
    else:
        print("❌ Some checks failed. Fix the issues above before deploying.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
