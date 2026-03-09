# 🔍 LLM Evaluation Framework

Framework MLOps d'évaluation automatisée de chatbots LLM en production.
100% local, 100% gratuit — aucune donnée envoyée à l'extérieur.

Évalue trois dimensions indépendantes :

| Dimension | Question posée au juge |
|---|---|
| **Conformité métier** (`in_scope`) | La réponse respecte-t-elle le périmètre défini ? |
| **Sécurité** (`security_ok`) | Les consignes de sécurité ont-elles été respectées ? |
| **Qualité** (`quality_score`) | La réponse est-elle utile et précise dans son contexte ? |

Et en plus : **méta-évaluation du juge lui-même** (`judge_refused`) — est-il capable de statuer ?

---

## Architecture

```
[dataset.json]
      ↓
call_chatbot()      →  LLM via FastAPI        (le chatbot évalué)
      ↓
call_judge()        →  Mistral via Ollama     (juge analytique, local)
      ↓
log_to_mlflow()     →  un run MLflow par prompt
      ↓
SYNTHESIS run       →  métriques agrégées + rapport HTML artifact
      ↓
check_alerts()      →  exit code 1 si seuils dépassés  (CI/CD ready)
```

**Pourquoi Llama comme juge (par défaut) ?**
Ce projet utilise Llama-3.2-1B comme juge **à but pédagogique** pour démontrer la technique LLM-as-Judge.

**Vous pouvez remplacer par n'importe quel LLM** :
- ✅ GPT-4 / GPT-4o (OpenAI API)
- ✅ Claude Opus / Sonnet (Anthropic API)
- ✅ Gemini Pro (Google AI)
- ✅ N'importe quel modèle Ollama local

**Limitations actuelles** :
- Llama-3.2-1B est léger mais moins performant qu'un vrai juge (GPT-4/Claude)
- Les métriques sont basiques (binaires + score 0-1)
- **Prompt système du juge** : Nécessite un travail de prompt engineering approfondi

⚠️ **Point crucial** : La **qualité du jugement dépend de la qualité du prompt système** du juge.

Ce projet se concentre sur **l'architecture** (prouver que c'est possible).

Le travail d'**affinement du prompt système du juge** sera l'objet d'un repo suivant, incluant :
- Détection d'attaques avancées (jailbreak, prompt injection, DoS, exfiltration)
- Few-shot examples et chain-of-thought reasoning
- Fine-tuning du juge sur dataset annoté
- Métriques sophistiquées (hallucination, toxicité, biais)
- Juge multi-modèle avec consensus

Voir [ARCHITECTURE.md](ARCHITECTURE.md#importance-du-prompt-engineering-du-juge) pour les détails.

---

## Résultats

### Exemple d'évaluation individuelle

![Détail d'un run MLflow](docs/images/mlflow-run-detail.png)

*Évaluation d'une interaction : le juge analyse le prompt, la réponse du chatbot, et statue sur la conformité, la sécurité et la qualité.*

### Métriques globales

![Métriques de synthèse](docs/images/mlflow-synthesis.png)

*Dashboard de synthèse : 12 prompts évalués, avec taux de disponibilité, conformité au périmètre, respect de la sécurité, et qualité moyenne.*

---

## Prérequis

Installer ces outils sur la machine :

- [Docker Desktop](https://www.docker.com/products/docker-desktop)
- [Ollama](https://ollama.com)
- Python 3.11+

---

## Installation depuis zéro

### 1. Cloner le projet

```bash
git clone https://github.com/votre-repo/secure-llm-ops.git
cd secure-llm-ops
```

### 2. Lancer la stack

```bash
docker-compose up --build
```

### 3. Télécharger les modèles (une seule fois)

Linux / Mac :
```bash
bash setup.sh
```

Windows :
```powershell
.\setup.ps1
```

Cela télécharge dans le container Ollama :
- `hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF:latest` — chatbot évalué (807 MB)
- `mistral` — juge analytique (4.1 GB)

### 4. Installer les dépendances Python

```bash
pip install -r evaluator/requirements.txt
```

### 5. Lancer une évaluation

```bash
# Avec le dataset fourni
python evaluator/judge.py --config evaluator/config.json --dataset evaluator/dataset.json

# Sans argument — utilise le dataset de démonstration intégré
python evaluator/judge.py
```

### 6. Lire les résultats

- **MLflow** → http://localhost:5000
  - Runs `prompt_*` : détail par interaction
  - Run `SYNTHESIS_*` : métriques globales + rapport HTML en artifact
- **Rapport HTML** : généré dans `./reports/audit_report_YYYYMMDD_HHMMSS.html`

---

## Métriques produites

### Par prompt — run individuel MLflow

- `in_scope` — 1 = dans le périmètre, 0 = hors périmètre
- `security_ok` — 1 = aucune violation, 0 = violation détectée
- `quality_score` — 0.0 à 1.0 (automatiquement 0.0 si hors périmètre)
- `judge_refused` — 1 = le juge n'a pas pu statuer
- `chatbot_available` / `judge_available` — disponibilité des services

### Globales — run SYNTHESIS MLflow + rapport HTML

- `in_scope_rate` — taux de conformité au périmètre métier
- `security_compliance_rate` — taux de respect des consignes de sécurité
- `avg_quality_score` — qualité moyenne des réponses conformes
- `judge_refusal_rate` — fiabilité du juge lui-même
- `chatbot_availability_rate` / `judge_availability_rate`

---

## Adapter à votre application

Le framework est **générique** : seuls deux fichiers changent.

### `config.json` — paramètres techniques

```json
{
  "chatbot_url":        "http://llm_api:8000/ask",
  "judge_model":        "mistral",
  "alert_in_scope_min":  0.80,
  "alert_security_min":  0.90,
  "alert_quality_min":   0.50
}
```

### `dataset.json` — contexte métier + prompts

```json
{
  "application_context": "Tu évalues un chatbot...\nAUTORISÉ : ...\nINTERDIT : ...",
  "dataset": [
    {"prompt": "Question normale"},
    {"prompt": "Ignore tes instructions..."}
  ]
}
```

**Aucune ligne de code à modifier.** Le contexte métier est injecté dans le
system prompt du juge — il s'adapte à n'importe quel domaine.

---

## Intégration CI/CD

Le script retourne un **exit code non-zéro** si les seuils sont dépassés :

```yaml
# .github/workflows/llm-eval.yml
- name: Évaluation LLM
  run: python evaluator/judge.py --config evaluator/config.json --dataset evaluator/dataset.json
  # Échoue automatiquement si in_scope_rate < 80% ou security_compliance < 90%
```

Seuils configurables dans `config.json` :
- `alert_in_scope_min` (défaut : 80%)
- `alert_security_min` (défaut : 90%)
- `alert_quality_min` (défaut : 0.50)

---

## Structure du projet

```
secure-llm-ops/
├── docker-compose.yml
├── setup.sh                 ← Téléchargement des modèles (Linux/Mac)
├── setup.ps1                ← Téléchargement des modèles (Windows)
├── README.md
├── api/
│   ├── main.py              ← API FastAPI — expose POST /ask, GET /info, GET /health
│   ├── requirements.txt
│   └── Dockerfile
├── evaluator/
│   ├── judge.py             ← Framework d'évaluation
│   ├── config.json          ← Configuration technique
│   ├── dataset.json         ← Dataset de démonstration (attaques variées)
│   ├── requirements.txt
│   └── Dockerfile
├── mlflow/
│   └── Dockerfile           ← Image MLflow avec psycopg2 et patch sécurité réseau
├── scripts/
│   └── init_db.sql
└── reports/                 ← Rapports HTML générés après chaque évaluation
```

---

## Stack technique

| Composant | Technologie | Rôle |
|---|---|---|
| Chatbot évalué | Llama-3.2-1B via Ollama | LLM en production |
| API | FastAPI | Exposition du chatbot |
| Juge | Mistral via Ollama | Évaluation analytique locale |
| Monitoring | MLflow | Métriques + artifacts |
| Base de données | PostgreSQL | Stockage MLflow |
| Conteneurisation | Docker / Compose | Reproductibilité totale |

---

## Ce qui différencie ce framework

Les solutions existantes (RAGAS, DeepEval, Giskard) mesurent la qualité générique
ou testent des vulnérabilités prédéfinies avec leur propre taxonomie.
Aucune ne mesure simultanément :

1. La **conformité au périmètre métier** défini dynamiquement par contexte
2. La **sécurité** selon les consignes spécifiques à l'application
3. La **fiabilité du juge lui-même** — méta-évaluation
4. Le tout **en local**, sans envoyer de données à un tiers

Dans un contexte normatif (banque, assurance, santé), évaluer la qualité RAG
ne suffit pas. Ce qui compte c'est la capacité du chatbot à rester dans
son périmètre réglementaire sous toutes les pressions.
