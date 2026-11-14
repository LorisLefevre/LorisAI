import os
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

_CACHED_GROQ_CODER = None

CODER_MODELS = {
    "cloud": "auto",
    "small": "qwen2.5-coder:1.5b",
    "medium": "qwen2.5-coder:3b",
    "big": "qwen2.5-coder:7b"
}

FALLBACK_ORDER = {
    "cloud": ["medium", "small"],
    "big": ["medium", "small"],
    "medium": ["small"],
    "small": []
}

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
    def __init__(self):
        self.api_url = "http://localhost:11434/api/generate"

    def generate_response(self, prompt: str, model_tier: str = "cloud") -> str:
        global _CACHED_GROQ_CODER
        selected_tier = model_tier.lower() if model_tier.lower() in CODER_MODELS else "cloud"
        tiers_to_try = [selected_tier] + FALLBACK_ORDER.get(selected_tier, [])

        system_instruction = (
            "Tu es l'assistant de développement de LorisAI, créé par Loris. "
            "Tu es expert en programmation multi-langages (Python, SQL, Web, Bash, C/C++). "
            "Fournis directement le code demandé dans des blocs de code formatés avec la coloration syntaxique appropriée "
            "(ex: ```sql ... ``` ou ```python ... ```), accompagné d'explications très courtes et concises en français. "
            "Ne génère pas de remplissage inutile."
        )

        for tier in tiers_to_try:
            # --- CAS 1 : MODÈLE CLOUD (GROQ) ---
            if tier == "cloud":
                if not GROQ_API_KEY:
                    continue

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
                    "max_tokens": 1500
                }
                try:
                    res = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=10)
                    if res.status_code == 200:
                        return res.json()["choices"][0]["message"]["content"].strip()
                    else:
                        print(f"[Fallback Coding] Erreur HTTP Groq ({res.status_code}) : {res.text}")
                        _CACHED_GROQ_CODER = None
                except Exception as e:
                    print(f"[Fallback Coding] Hors-ligne ou erreur Groq ({e}), passage en local...")
                    continue

            # --- CAS 2 : MODÈLES LOCAUX (OLLAMA) ---
            else:
                model_name = CODER_MODELS[tier]
                timeout_val = 500 if tier == "small" else (750 if tier == "medium" else 1000)
                payload = {
                    "model": model_name,
                    "prompt": prompt,
                    "system": system_instruction,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 800,
                        "num_ctx": 1536,
                        "num_thread": 4,
                    },
                }
                try:
                    response = requests.post(self.api_url, json=payload, timeout=timeout_val)
                    if response.status_code == 200:
                        code_res = response.json().get("response", "").strip()
                        if tier != selected_tier:
                            mode_msg = "Mode hors-ligne (Local Medium)" if selected_tier == "cloud" else f"Repli sur {tier.capitalize()}"
                            return f"*({mode_msg})*\n\n{code_res}"
                        return code_res
                except Exception as e:
                    print(f"[Fallback Coding] Échec avec {model_name} : {e}, repli en cours...")
                    continue

        return "Erreur : Les moteurs de code (Cloud et Locaux) n'ont pas pu répondre."