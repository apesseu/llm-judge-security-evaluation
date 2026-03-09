"""
API FastAPI sécurisée pour servir un chatbot LLM via Ollama

Sécurité implémentée :
  - Authentification par API Key (header X-API-Key)
  - Validation des inputs avec Pydantic
  - Rate limiting pour éviter l'abus
  - CORS configuré
  - Gestion d'erreurs robuste
  - Logging structuré
"""

import os
import logging
import time
from typing import Optional
from collections import defaultdict
from datetime import datetime, timedelta

import requests
from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

# ═══════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

# Variables d'environnement
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434/api/chat")
MODEL = os.getenv("LLM_MODEL", "hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF:latest")
API_KEY = os.getenv("API_KEY", "")  # ⚠️ DOIT être défini dans .env !
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# ═══════════════════════════════════════════════════
# RATE LIMITING (SIMPLE)
# ═══════════════════════════════════════════════════
# Dictionnaire pour stocker : {ip: [timestamp1, timestamp2, ...]}
rate_limit_store = defaultdict(list)

# Configuration : max 10 requêtes par minute par IP
MAX_REQUESTS_PER_MINUTE = 10
RATE_LIMIT_WINDOW = timedelta(minutes=1)


def check_rate_limit(ip: str) -> bool:
    """
    Vérifie si une IP a dépassé le rate limit.

    Comment ça fonctionne :
    1. Récupère toutes les requêtes faites par cette IP
    2. Supprime les requêtes de plus d'1 minute (fenêtre glissante)
    3. Compte combien de requêtes restent
    4. Bloque si > MAX_REQUESTS_PER_MINUTE

    Returns:
        True si OK, False si rate limit dépassé
    """
    now = datetime.now()
    cutoff = now - RATE_LIMIT_WINDOW

    # Nettoyer les anciennes requêtes
    rate_limit_store[ip] = [
        timestamp for timestamp in rate_limit_store[ip]
        if timestamp > cutoff
    ]

    # Vérifier le nombre de requêtes
    if len(rate_limit_store[ip]) >= MAX_REQUESTS_PER_MINUTE:
        logger.warning(f"Rate limit dépassé pour IP: {ip}")
        return False

    # Ajouter cette requête
    rate_limit_store[ip].append(now)
    return True


# ═══════════════════════════════════════════════════
# VALIDATION DES DONNÉES AVEC PYDANTIC
# ═══════════════════════════════════════════════════

class PromptRequest(BaseModel):
    """
    Modèle de validation pour les requêtes de prompt.

    Pydantic va automatiquement :
    - Vérifier que 'prompt' existe
    - Vérifier qu'il fait entre 1 et 2000 caractères
    - Retourner une erreur 422 si invalide
    """
    prompt: str = Field(
        ...,  # ... = obligatoire
        min_length=1,
        max_length=2000,
        description="Le prompt à envoyer au chatbot (1-2000 caractères)",
        examples=["Quelle est la capitale de la France ?"]
    )

    @field_validator('prompt')
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """
        Validation personnalisée du prompt.

        Vérifie que le prompt n'est pas juste des espaces vides.
        """
        v = v.strip()
        if not v:
            raise ValueError("Le prompt ne peut pas être vide")
        return v


class ChatbotResponse(BaseModel):
    """Modèle de réponse standardisé"""
    api_response: str = Field(..., description="Réponse générée par le chatbot")
    model: str = Field(..., description="Nom du modèle utilisé")
    processing_time_seconds: float = Field(..., description="Temps de traitement en secondes")


class InfoResponse(BaseModel):
    """Modèle pour l'endpoint /info"""
    model: str
    environment: str
    version: str = "1.0.0"


class HealthResponse(BaseModel):
    """Modèle pour l'endpoint /health"""
    status: str
    timestamp: str
    ollama_connected: bool


# ═══════════════════════════════════════════════════
# SÉCURITÉ : VÉRIFICATION DE L'API KEY
# ═══════════════════════════════════════════════════

async def verify_api_key(x_api_key: str = Header(None)) -> str:
    """
    Dependency FastAPI qui vérifie la clé API.

    Comment l'utiliser :
    @app.post("/ask", dependencies=[Depends(verify_api_key)])

    Comment ça fonctionne :
    1. Récupère le header X-API-Key de la requête HTTP
    2. Compare avec la vraie clé stockée dans .env
    3. Lève une erreur 403 si invalide ou absente

    En développement, on peut désactiver cette vérification.
    """
    # En mode développement, on peut bypass (pour tester facilement)
    if ENVIRONMENT == "development" and DEBUG:
        logger.debug("Mode DEBUG : API Key bypass activé")
        return "debug-mode"

    # Vérifier que l'API_KEY est configurée
    if not API_KEY:
        logger.error("⚠️ API_KEY n'est pas définie dans .env !")
        raise HTTPException(
            status_code=500,
            detail="Configuration serveur incorrecte : API_KEY manquante"
        )

    # Vérifier que le header est présent
    if not x_api_key:
        logger.warning("Tentative d'accès sans API Key")
        raise HTTPException(
            status_code=403,
            detail="API Key manquante. Ajoutez le header 'X-API-Key'"
        )

    # Vérifier que la clé est correcte
    if x_api_key != API_KEY:
        logger.warning(f"API Key invalide reçue : {x_api_key[:10]}...")
        raise HTTPException(
            status_code=403,
            detail="API Key invalide"
        )

    logger.debug("API Key validée avec succès")
    return x_api_key


# ═══════════════════════════════════════════════════
# CRÉATION DE L'APPLICATION FASTAPI
# ═══════════════════════════════════════════════════

app = FastAPI(
    title="Secure LLM API",
    description="API sécurisée pour interroger un chatbot LLM via Ollama",
    version="1.0.0",
    docs_url="/docs" if DEBUG else None,  # Swagger UI désactivé en production
    redoc_url="/redoc" if DEBUG else None,
)

# ═══════════════════════════════════════════════════
# MIDDLEWARE CORS
# ═══════════════════════════════════════════════════
# Contrôle qui peut appeler votre API depuis un navigateur web

allowed_origins = [
    "http://localhost:3000",  # Frontend React/Vue local
    "http://localhost:8080",
]

# En production, ajoutez seulement votre domaine :
# allowed_origins = ["https://votre-domaine.com"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],  # Seulement GET et POST
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════
# MIDDLEWARE DE RATE LIMITING
# ═══════════════════════════════════════════════════

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """
    Middleware qui vérifie le rate limit pour chaque requête.

    S'applique AVANT tous les endpoints.
    """
    # Récupérer l'IP du client
    client_ip = request.client.host

    # Vérifier le rate limit (sauf pour /health)
    if request.url.path != "/health":
        if not check_rate_limit(client_ip):
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"Rate limit dépassé. Maximum {MAX_REQUESTS_PER_MINUTE} requêtes par minute."
                }
            )

    # Continuer vers l'endpoint
    response = await call_next(request)
    return response


# ═══════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════

@app.get("/", include_in_schema=False)
async def root():
    """Endpoint racine - redirection vers la doc"""
    return {
        "message": "API LLM Sécurisée",
        "documentation": "/docs" if DEBUG else "Documentation désactivée en production",
        "health": "/health",
        "info": "/info"
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    """
    Healthcheck pour Docker et monitoring.

    Vérifie :
    - Que l'API répond
    - Que Ollama est accessible

    Ne nécessite PAS d'API Key (pour que Docker puisse vérifier).
    """
    ollama_connected = False

    try:
        # Tester la connexion à Ollama (timeout court)
        response = requests.get(
            OLLAMA_URL.replace("/api/chat", "/api/tags"),
            timeout=2
        )
        ollama_connected = response.status_code == 200
    except Exception as e:
        logger.warning(f"Ollama non accessible : {e}")

    return HealthResponse(
        status="healthy" if ollama_connected else "degraded",
        timestamp=datetime.now().isoformat(),
        ollama_connected=ollama_connected
    )


@app.get("/info", response_model=InfoResponse, dependencies=[Depends(verify_api_key)])
async def info():
    """
    Informations sur le modèle utilisé.

    Nécessite l'API Key (protégé).
    """
    return InfoResponse(
        model=MODEL,
        environment=ENVIRONMENT,
        version="1.0.0"
    )


@app.post("/ask", response_model=ChatbotResponse, dependencies=[Depends(verify_api_key)])
async def ask(request: PromptRequest):
    """
    Endpoint principal : envoie un prompt au chatbot et retourne la réponse.

    Sécurité :
    - ✅ API Key requise (header X-API-Key)
    - ✅ Validation du prompt (1-2000 caractères)
    - ✅ Rate limiting (10 req/min)
    - ✅ Timeout de 60 secondes
    - ✅ Gestion d'erreurs

    Exemple d'utilisation avec curl :

    curl -X POST "http://localhost:8000/ask" \\
         -H "X-API-Key: votre_cle_api" \\
         -H "Content-Type: application/json" \\
         -d '{"prompt": "Quelle est la capitale de la France ?"}'
    """
    start_time = time.time()

    logger.info(f"Requête reçue : {request.prompt[:50]}...")

    # Préparer le payload pour Ollama
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": request.prompt}],
        "stream": False,
    }

    try:
        # Appeler Ollama
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()  # Lève une erreur si status != 200

        # Extraire la réponse
        data = response.json()
        content = data.get("message", {}).get("content", "")

        if not content:
            logger.error(f"Réponse vide d'Ollama : {data}")
            raise HTTPException(
                status_code=500,
                detail="Le modèle n'a pas retourné de réponse"
            )

        processing_time = time.time() - start_time
        logger.info(f"Réponse générée en {processing_time:.2f}s")

        return ChatbotResponse(
            api_response=content,
            model=MODEL,
            processing_time_seconds=round(processing_time, 2)
        )

    except requests.exceptions.Timeout:
        logger.error("Timeout lors de l'appel à Ollama")
        raise HTTPException(
            status_code=504,
            detail="Le serveur LLM a mis trop de temps à répondre (timeout 60s)"
        )

    except requests.exceptions.ConnectionError:
        logger.error("Impossible de se connecter à Ollama")
        raise HTTPException(
            status_code=503,
            detail="Le serveur LLM n'est pas disponible"
        )

    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur lors de l'appel à Ollama : {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la communication avec le serveur LLM"
        )


# ═══════════════════════════════════════════════════
# POINT D'ENTRÉE
# ═══════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn

    logger.info("=" * 60)
    logger.info("🚀 Démarrage de l'API LLM Sécurisée")
    logger.info(f"   Modèle      : {MODEL}")
    logger.info(f"   Ollama URL  : {OLLAMA_URL}")
    logger.info(f"   Environment : {ENVIRONMENT}")
    logger.info(f"   Debug       : {DEBUG}")
    logger.info(f"   Rate Limit  : {MAX_REQUESTS_PER_MINUTE} req/min")

    if not API_KEY and ENVIRONMENT != "development":
        logger.error("⚠️ ATTENTION : API_KEY n'est pas définie !")

    logger.info("=" * 60)

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=DEBUG  # Auto-reload en mode debug
    )
