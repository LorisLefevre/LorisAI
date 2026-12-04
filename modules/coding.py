import os
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

_CACHED_GROQ_CODER = None


def get_active_groq_model() -> str:
    """Interroge Groq pour récupérer un modèle actif (avec cache)."""
    global _CACHED_GROQ_CODER
    if _CACHED_GROQ_CODER:
        return _CACHED_GROQ_CODER

    if not GROQ_API_KEY:
        return ""

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        res = requests.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=5)
        if res.status_code == 200:
            models = res.json().get("data", [])
            valid_models = [
                m["id"] for m in models
                if "whisper" not in m["id"].lower()
                and "guard" not in m["id"].lower()
                and "tts" not in m["id"].lower()
            ]
            # Privilégie un modèle orienté code (qwen-coder) ou 70b
            for preferred in ["coder", "qwen", "70b", "llama-4", "llama-3"]:
                for model_id in valid_models:
                    if preferred in model_id.lower():
                        _CACHED_GROQ_CODER = model_id
                        return _CACHED_GROQ_CODER

            if valid_models:
                _CACHED_GROQ_CODER = valid_models[0]
                return _CACHED_GROQ_CODER
    except Exception as e:
        print(f"[Groq Models] Impossible de lister les modèles : {e}")

    return "llama-3.1-8b-instant"


class CodingEngine:
    def generate_response(self, prompt: str, model_tier: str = "cloud") -> str:
        global _CACHED_GROQ_CODER

        if not GROQ_API_KEY:
            return "Erreur : Clé API Groq (GROQ_API_KEY) manquante dans le fichier .env."

        system_instruction = (
            "Tu es l'assistant de développement de LorisAI, créé par Loris. "
            "Tu es expert en programmation multi-langages (Python, SQL, Web, Bash, C/C++). "
            "Fournis directement le code demandé dans des blocs de code formatés avec la coloration syntaxique appropriée "
            "(ex: ```sql ... ``` ou ```python ... ```), accompagné d'explications très courtes et concises en français. "
            "Ne génère pas de remplissage inutile."
        )

        active_model = get_active_groq_model()
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": active_model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 2000
        }

        try:
            res = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
            print(f"[Groq Coding] Erreur HTTP ({res.status_code}) : {res.text}")
            _CACHED_GROQ_CODER = None
        except Exception as e:
            print(f"[Groq Coding] Erreur réseau : {e}")

        return "Erreur : Le moteur de code Cloud est momentanément inaccessible (vérifie ta connexion Internet)."