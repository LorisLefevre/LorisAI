import base64
import io
import os
import re
import socket
import unicodedata
from dotenv import load_dotenv
from modules import ACTIVE_MODULES
from PIL import Image
import requests
import urllib3.util.connection as urllib3_cn

# Force IPv4 pour supprimer les délais de connexion IPv6 sous Windows
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

load_dotenv()

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

OPENROUTER_VISION_MODELS = [
    "qwen/qwen2.5-vl-72b-instruct:free",
    "google/gemma-3-27b-it:free",
    "meta-llama/llama-3.2-11b-vision-instruct:free",
]

_CACHED_GROQ_MODEL = None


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
  """Interroge Groq Cloud pour le chat général."""
  global _CACHED_GROQ_MODEL

  if not GROQ_API_KEY:
    return "Erreur : Clé API Groq (GROQ_API_KEY) manquante dans le fichier .env."

  system_instruction = (
      "Tu es LorisAI, un système conçu et développé par Loris. "
      f"Tu t'adresses à {user_name}. Réponds en français de manière claire,"
      " synthétique et factuelle. RÈGLE CRITIQUE : Base-toi uniquement sur des"
      " faits historiques et scientifiques vérifiés. Si tu as un doute ou si tu"
      " n'es pas certain d'une date ou d'un événement, indique clairement que"
      " tu ne sais pas."
  )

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
      "max_tokens": 1000,
  }

  try:
    res = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=15)
    if res.status_code == 200:
      return res.json()["choices"][0]["message"]["content"].strip()
    print(f"[Groq Chat] Erreur HTTP ({res.status_code}) : {res.text}")
    _CACHED_GROQ_MODEL = None
  except Exception as e:
    print(f"[Groq Chat] Erreur réseau : {e}")

  return "Le moteur Cloud LorisAI est momentanément inaccessible (vérifie ta connexion Internet)."


def ask_work_llm(
    prompt: str,
    user_name: str = "Ami",
    model_tier: str = "cloud",
    memory_context: str = "",
) -> str:
  """Moteur Cloud spécialisé pour l'espace Working (analyse, synthèse et réécriture de documents)."""
  global _CACHED_GROQ_MODEL

  if not GROQ_API_KEY:
    return "Erreur : Clé API Groq (GROQ_API_KEY) manquante dans le fichier .env."

  system_instruction = (
      "Tu es LorisAI en mode Working, un assistant éditorial et bureautique conçu par Loris. "
      f"Tu t'adresses à {user_name}. Réponds en français de manière soignée et structurée.\n"
      "RÈGLES STRICTES ANTI-HALLUCINATION :\n"
      "1. Base-toi EXCLUSIVEMENT sur le texte fourni entre les balises === DOCUMENT ===.\n"
      "2. N'invente JAMAIS de faits, de noms, de chiffres ou de paragraphes absents du document d'origine "
      "(sauf si l'utilisateur demande explicitement d'enrichir ou d'ajouter du contenu créatif).\n"
      "3. Ne développe JAMAIS un sigle ou un acronyme (ex: HEPL, Swift) s'il n'est pas explicitement défini dans le texte : conserve-le tel quel.\n"
      "4. Si l'utilisateur demande de conserver sa structure, garde exactement le même découpage en paragraphes "
      "(ne transforme pas un paragraphe en liste à puces sans qu'on te le demande).\n"
      "5. Si l'utilisateur fournit un document sans consigne spécifique, produis un résumé clair, structuré et fidèle de son contenu.\n"
      "6. Si l'utilisateur demande de corriger ou reformuler un texte, fournis directement la version complète corrigée, "
      "suivie d'un bref récapitulatif des modifications apportées."
  )

  if memory_context:
    system_instruction += (
        "\n\n--- MÉMOIRE PERMANENTE DE L'UTILISATEUR ---\n"
        f"{memory_context}\n"
        "--- FIN DE LA MÉMOIRE ---\n"
        "Tiens compte des préférences de style mémorisées ci-dessus."
    )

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
      "temperature": 0.1,
      "max_tokens": 2500,
  }

  try:
    res = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=25)
    if res.status_code == 200:
      return res.json()["choices"][0]["message"]["content"].strip()
    print(f"[Groq Work] Erreur HTTP ({res.status_code}) : {res.text}")
    _CACHED_GROQ_MODEL = None
  except Exception as e:
    print(f"[Groq Work] Erreur réseau : {e}")

  return "Le moteur Cloud Working est momentanément inaccessible (vérifie ta connexion Internet)."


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

  return ask_llm(prompt, user_name, model_tier, memory_context=memory_context)


def _optimize_image_bytes(image_bytes: bytes, max_size: int = 1024) -> tuple[str, str]:
  """Redimensionne l'image (max 1024px) et la compresse en JPEG pour un envoi quasi instantané."""
  try:
    img = Image.open(io.BytesIO(image_bytes))
    if img.mode in ("RGBA", "P", "LA"):
      img = img.convert("RGB")
    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return "image/jpeg", base64.b64encode(buffer.getvalue()).decode("utf-8")
  except Exception:
    return "image/jpeg", base64.b64encode(image_bytes).decode("utf-8")


def _call_openrouter_vision(
    prompt: str,
    images_data: list[tuple[str, str]],
    system_instruction: str,
    max_tokens: int = 1200,
    temperature: float = 0.2,
) -> str:
  """Secours Vision Cloud via OpenRouter (modèles gratuits)."""
  if not OPENROUTER_API_KEY:
    return ""

  content_blocks = [{"type": "text", "text": prompt}]
  for mime_type, b64_str in images_data:
    content_blocks.append({
        "type": "image_url",
        "image_url": {"url": f"data:{mime_type};base64,{b64_str}"},
    })

  headers = {
      "Authorization": f"Bearer {OPENROUTER_API_KEY}",
      "Content-Type": "application/json",
  }

  for model_name in OPENROUTER_VISION_MODELS:
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": content_blocks},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
      res = requests.post(
          OPENROUTER_API_URL, headers=headers, json=payload, timeout=(5, 25)
      )
      if res.status_code == 200:
        print(f"[OpenRouter Vision] Succès avec {model_name}")
        return res.json()["choices"][0]["message"]["content"].strip()
      print(f"[OpenRouter Vision] {model_name} indisponible ({res.status_code})")
    except Exception as e:
      print(f"[OpenRouter Vision] Erreur sur {model_name} : {e}")

  return ""


def _call_gemini_vision(
    prompt: str,
    images_data: list[tuple[str, str]],
    system_instruction: str,
    max_tokens: int = 1200,
    temperature: float = 0.2,
) -> str:
  """Tente Gemini Vision, puis bascule automatiquement sur OpenRouter Vision si Google sature."""
  if GEMINI_API_KEY:
    parts = [{"text": prompt}]
    for mime_type, b64_str in images_data:
      parts.append({
          "inline_data": {
              "mime_type": mime_type,
              "data": b64_str,
          }
      })

    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    for model_name in ["gemini-3.8-flash", "gemini-3.6-flash"]:
      url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
      try:
        res = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=(4, 15),
        )
        if res.status_code == 200:
          print(f"[Gemini Vision] Succès avec {model_name}")
          data = res.json()
          return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        print(f"[Gemini Vision] {model_name} saturé ({res.status_code})")
      except Exception as e:
        print(f"[Gemini Vision] Timeout sur {model_name} : {e}")

  # Bascule immédiate sur OpenRouter si Gemini est saturé ou en timeout
  fallback_response = _call_openrouter_vision(
      prompt, images_data, system_instruction, max_tokens, temperature
  )
  if fallback_response:
    return fallback_response

  return "Les serveurs Vision gratuits (Google et OpenRouter) sont momentanément saturés. Réessaie dans quelques secondes."


def ask_work_vision(
    prompt: str,
    base64_images: list[str],
    user_name: str = "Ami",
    memory_context: str = "",
) -> str:
  """Analyse les pages d'un PDF scanné/image dans l'espace Working."""
  system_instruction = (
      "Tu es LorisAI en mode Working, un assistant éditorial et bureautique conçu par Loris. "
      f"Tu t'adresses à {user_name}. Réponds en français de manière soignée et structurée.\n"
      "RÈGLES STRICTES :\n"
      "1. Analyse fidèlement le contenu visuel et textuel des pages fournies.\n"
      "2. N'invente JAMAIS d'informations ou d'acronymes absents de l'image.\n"
      "3. Si l'utilisateur demande d'extraire ou de corriger le texte de l'image, transcris-le proprement sans modifier son sens."
  )

  if memory_context:
    system_instruction += f"\n\n--- MÉMOIRE PERMANENTE ---\n{memory_context}\n--- FIN ---"

  images_data = [("image/png", b64) for b64 in base64_images]

  return _call_gemini_vision(
      prompt=prompt,
      images_data=images_data,
      system_instruction=system_instruction,
      max_tokens=2500,
      temperature=0.1,
  )


def ask_chat_vision(
    image_path: str,
    prompt: str = "",
    user_name: str = "Ami",
    memory_context: str = "",
) -> str:
  """Analyse une image envoyée dans le chat général."""
  try:
    with open(image_path, "rb") as f:
      raw_bytes = f.read()
    mime_type, b64_img = _optimize_image_bytes(raw_bytes, max_size=1024)
  except Exception as e:
    return f"Impossible de lire le fichier image : {e}"

  user_text = (
      prompt.strip()
      if prompt and prompt.strip()
      else "Décris précisément cette image en français (sujet principal, marque/modèle si identifiable, contexte et détails notables)."
  )

  system_instruction = (
      "Tu es LorisAI, un système conçu et développé par Loris. "
      f"Tu t'adresses à {user_name}. Réponds en français de manière claire, précise et naturelle. "
      "Base-toi uniquement sur ce que tu observes réellement sur l'image sans inventer de détails."
  )

  if memory_context:
    system_instruction += f"\n\n--- MÉMOIRE PERMANENTE ---\n{memory_context}\n--- FIN ---"

  return _call_gemini_vision(
      prompt=user_text,
      images_data=[(mime_type, b64_img)],
      system_instruction=system_instruction,
      max_tokens=1000,
      temperature=0.2,
  )