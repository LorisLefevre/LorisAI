import requests


class GeneralEngine:

  def __init__(
      self,
      model_name="qwen2.5:1.5b",
      ollama_url="http://localhost:11434/api/generate",
  ):
    self.model_name = model_name
    self.ollama_url = ollama_url

  def generate_response(self, prompt: str, user_name: str = "Ami") -> str:
    """Génère une réponse naturelle sans filtre moralisateur imposé par l'API."""
    system_instruction = (
        f"Tu es LorisAI, un assistant personnel intelligent, direct et"
        f" serviable. Tu t'adresses à {user_name}. Réponds en français de"
        " manière claire, naturelle et concise, sans faire de morale ni de"
        " refus inutile."
    )

    full_prompt = f"{system_instruction}\n\nUtilisateur : {prompt}\nLorisAI :"

    payload = {
        "model": self.model_name,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 300,  # Réponses concises
        },
    }

    try:
      response = requests.post(self.ollama_url, json=payload, timeout=30)
      if response.status_code == 200:
        return response.json().get("response", "").strip()
      return "Désolé, je rencontre une difficulté pour traiter cette demande."
    except Exception as e:
      print(f"Erreur GeneralEngine (Ollama) : {e}")
      return "Le moteur de connaissances local n'est pas joignable."