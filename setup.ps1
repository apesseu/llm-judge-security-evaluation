# Lancer une seule fois apres le premier docker-compose up
# Telecharge les modeles dans le container Ollama

Write-Host "Telechargement du modele chatbot..."
docker-compose exec ollama ollama pull hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF:latest

Write-Host "Telechargement du modele juge..."
docker-compose exec ollama ollama pull mistral

Write-Host "Modeles prets."
