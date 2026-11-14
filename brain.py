import os
import re
import unicodedata
from dotenv import load_dotenv
from modules import ACTIVE_MODULES
import requests

load_dotenv()

OLLAMA_API_URL = "http://localhost:11434/api/generate"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

_CACHED_GROQ_MODEL = None

CHAT_MODELS = {
    "cloud": "auto",
    "small": "qwen2.5:1.5b",
    "medium": "qwen2.5:3b",
    "big": "qwen2.5:7b",
}

FALLBACK_ORDER = {
    "cloud": ["medium", "small"],
    "big": ["medium", "small"],
    "medium": ["small"],
    "small": [],
}


def get_active_groq_model() -> str:
  """Interroge Groq pour récupérer un modèle de chat actif et disponible (avec cache)."""
  global _CACHED_GROQ_MODEL
  if _CACHED_GROQ_MODEL:
    return _CACHED_GROQ_MODEL

  if not GROQ_API_KEY:
    return ""

  headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
  try:
    res = requests.get(
        "https://api.groq.com/openai/v1/models", headers=headers, timeout=5
    )
    if res.status_code == 200:
      models = res.json().get("data", [])
      valid_models = [
          m["id"]
          for m in models
          if "whisper" not in m["id"].lower()
          and "guard" not in m["id"].lower()
          and "tts" not in m["id"].lower()
      ]
      for preferred in ["70b", "qwen", "llama-4", "llama-3"]:
        for model_id in valid_models:
          if preferred in model_id.lower():
            _CACHED_GROQ_MODEL = model_id
            print(f"[Groq] Modèle actif sélectionné : {_CACHED_GROQ_MODEL}")
            return _CACHED_GROQ_MODEL

      if valid_models:
        _CACHED_GROQ_MODEL = valid_models[0]
        return _CACHED_GROQ_MODEL
  except Exception as e:
    print(f"[Groq Models] Impossible de lister les modèles : {e}")

  return "llama-3.1-8b-instant"


def clean_text(text: str) -> str:
  if not text:
    return ""
  text = text.lower().strip()
  text = "".join(
      c
      for c in unicodedata.normalize("NFD", text)
      if unicodedata.category(c) != "Mn"
  )
  text = re.sub(r"[^\w\s]", " ", text)
  return " ".join(text.split())


def ask_llm(
    prompt: str,
    user_name: str = "Ami",
    model_tier: str = "cloud",
    memory_context: str = "",
) -> str:
  global _CACHED_GROQ_MODEL
  selected_tier = (
      model_tier.lower() if model_tier.lower() in CHAT_MODELS else "cloud"
  )
  tiers_to_try = [selected_tier] + FALLBACK_ORDER.get(selected_tier, [])

  # 1. Construction du System Prompt de base
  system_instruction = (
      "Tu es LorisAI, un système conçu et développé par Loris. "
      f"Tu t'adresses à {user_name}. Réponds en français de manière claire,"
      " synthétique et factuelle. RÈGLE CRITIQUE : Base-toi uniquement sur des"
      " faits historiques et scientifiques vérifiés. Si tu as un doute ou si tu"
      " n'es pas certain d'une date ou d'un événement, indique clairement que"
      " tu ne sais pas."
  )

  # 2. Injection dynamique de la mémoire si elle existe
  if memory_context:
    system_instruction += (
        "\n\n--- MÉMOIRE PERMANENTE DE L'UTILISATEUR ---\n"
        f"{memory_context}\n"
        "--- FIN DE LA MÉMOIRE ---\n\n"
        "Règles d'utilisation de la mémoire :\n"
        "1. Si l'utilisateur te demande ce que tu sais sur lui, synthétise"
        " avec fluidité toutes les informations personnelles mémorisées (en"
        " parlant à la 2ème personne : 'Tu t'appelles...', 'Tu habites à...').\n"
        "2. Respecte rigoureusement les directives sur ton style de réponse"
        " indiquées ci-dessus."
    )

  for tier in tiers_to_try:
    # --- CAS 1 : MODÈLE CLOUD (GROQ) ---
    if tier == "cloud":
      if not GROQ_API_KEY:
        print("[Fallback Chat] Clé GROQ_API_KEY manquante, passage au local...")
        continue

      active_model = get_active_groq_model()
      headers = {
          "Authorization": f"Bearer {GROQ_API_KEY}",
          "Content-Type": "application/json",
      }
      payload = {
          "model": active_model,
          "messages": [
              {"role": "system", "content": system_instruction},
              {"role": "user", "content": prompt},
          ],
          "temperature": 0.2,
          "max_tokens": 800,
      }
      try:
        res = requests.post(
            GROQ_API_URL, headers=headers, json=payload, timeout=8
        )
        if res.status_code == 200:
          data = res.json()
          return data["choices"][0]["message"]["content"].strip()
        else:
          print(
              f"[Fallback Chat] Erreur HTTP Groq ({res.status_code}) :"
              f" {res.text}"
          )
          _CACHED_GROQ_MODEL = None
      except Exception as e:
        print(
            f"[Fallback Chat] Hors-ligne ou erreur réseau Groq ({e}), passage"
            " en mode local..."
        )
        continue

    # --- CAS 2 : MODÈLES LOCAUX (OLLAMA) ---
    else:
      model_name = CHAT_MODELS[tier]
      full_prompt = (
          f"{system_instruction}\n\nUtilisateur : {prompt}\nLorisAI :"
      )
      timeout_val = 30 if tier == "small" else (70 if tier == "medium" else 150)
      payload = {
          "model": model_name,
          "prompt": full_prompt,
          "stream": False,
          "options": {
              "temperature": 0.2,
              "top_p": 0.8,
              "num_predict": 350,
              "num_ctx": 1024,
              "num_thread": 4,
          },
      }
      try:
        res = requests.post(OLLAMA_API_URL, json=payload, timeout=timeout_val)
        if res.status_code == 200:
          answer = res.json().get("response", "").strip()
          if tier != selected_tier:
            mode_msg = (
                "Mode hors-ligne (Local Medium)"
                if selected_tier == "cloud"
                else f"Repli sur {tier.capitalize()}"
            )
            return f"*({mode_msg})*\n\n{answer}"
          return answer
      except Exception as e:
        print(
            f"[Fallback Chat] Échec avec {model_name} : {e}, passage au modèle"
            " inférieur..."
        )
        continue

  return (
      "Mes moteurs de réflexion (Cloud et Local) ne répondent pas pour le"
      " moment."
  )


def get_ai_response(
    prompt: str,
    user_name: str = "Ami",
    model_tier: str = "cloud",
    memory_context: str = "",
) -> str:
  cleaned = clean_text(prompt)
  tokens = set(cleaned.split())

  if not cleaned:
    return (
        f"Tu n'as rien écrit, {user_name} ! Pose-moi une question ou"
        " envoie-moi une photo."
    )

  if (
      any(w in tokens for w in ["bonjour", "salut", "coucou", "hello"])
      and len(tokens) <= 3
  ):
    return (
        f"Bonjour {user_name} ! Je suis LorisAI. En quoi puis-je t'aider"
        " aujourd'hui ?"
    )

  for module in ACTIVE_MODULES:
    if hasattr(module, "matches") and module.matches(tokens, cleaned):
      return module.generate_response(cleaned, user_name)

  # Transmission du memory_context au LLM
  return ask_llm(prompt, user_name, model_tier, memory_context=memory_context)