from datetime import timedelta
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration de la base de données MySQL
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "votre_mot_de_passe_mysql"),
    "database": os.getenv("DB_NAME", "loris_ai_database"),
}

# Configuration globale de l'application Flask
class AppConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "changez-moi-par-une-cle-secrete")
    PERMANENT_SESSION_LIFETIME = timedelta(days=180)
    SESSION_COOKIE_SECURE = True  # Valide pour HTTPS (mettre False si test en HTTP local)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Dossier d'upload
    UPLOAD_FOLDER = os.path.join(
        os.path.abspath(os.path.dirname(__file__)), "uploads"
    )