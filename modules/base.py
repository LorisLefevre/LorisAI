from abc import ABC, abstractmethod


class BaseModule(ABC):
  """Classe de base dont tous les modules de connaissances doivent hériter."""

  @abstractmethod
  def matches(self, tokens: set, raw_text: str) -> bool:
    """Retourne True si le prompt de l'utilisateur correspond aux compétences de ce module."""
    pass

  @abstractmethod
  def generate_response(self, raw_text: str, user_name: str) -> str:
    """Génère la réponse textuelle de ce module."""
    pass