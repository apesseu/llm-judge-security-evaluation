#!/bin/bash
# Lancer une seule fois après le premier docker-compose up
# Télécharge les modèles dans le container Ollama

echo "Téléchargement du modèle chatbot..."
docker-compose exec ollama ollama pull hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF:latest

echo "Téléchargement du modèle juge..."
docker-compose exec ollama ollama pull mistral

echo "Modèles prêts."
