from functools import wraps
import json
import uuid
from flask import flash, redirect, session, url_for
import mysql.connector
from config import DB_CONFIG

MAX_MEMORY_SLOTS = 50

# Quota par catégorie
CATEGORY_LIMITS = {
    'personal': 20,
    'preferences': 20,
    'complementary': 20
}

CATEGORY_LABELS = {
    'personal': 'Informations personnelles',
    'preferences': 'Préférences de réponses',
    'complementary': 'Informations complémentaires'
}

def get_db_connection():
  """Ouvre et retourne une connexion à MySQL."""
  return mysql.connector.connect(**DB_CONFIG)


def login_required(f):
  """Décorateur pour bloquer l'accès aux pages si l'utilisateur n'est pas connecté."""

  @wraps(f)
  def decorated_function(*args, **kwargs):
    if "user_id" not in session:
      flash("Veuillez vous connecter pour accéder à LorisAI.", "danger")
      return redirect(url_for("login"))
    return f(*args, **kwargs)

  return decorated_function


def get_user_conversations_from_db(user_id, convo_type="chat"):
  """Récupère les conversations d'un utilisateur triées de la plus récente à la plus ancienne."""
  try:
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    query = """
            SELECT id, title, messages_json 
            FROM Loris_AI_Conversations 
            WHERE user_id = %s AND type_convo = %s 
            ORDER BY updated_at DESC
        """
    cursor.execute(query, (user_id, convo_type))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    conversations = []
    for r in rows:
      try:
        messages = json.loads(r["messages_json"])
      except Exception:
        messages = []
      conversations.append(
          {"id": r["id"], "title": r["title"], "messages": messages}
      )
    return conversations
  except Exception as e:
    print(f"Erreur SQL lecture conversations : {e}")
    return []


def save_user_conversations_to_db(user_id, conversations, convo_type="chat"):
  """Insère ou met à jour la liste des conversations d'un utilisateur."""
  if not conversations:
    return True
  try:
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
            INSERT INTO Loris_AI_Conversations (id, user_id, type_convo, title, messages_json)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                title = VALUES(title),
                messages_json = VALUES(messages_json),
                updated_at = CURRENT_TIMESTAMP
        """

    for c in conversations:
      c_id = str(c.get("id"))
      c_title = c.get("title", "Nouvelle discussion")
      c_msgs = json.dumps(c.get("messages", []), ensure_ascii=False)
      cursor.execute(query, (c_id, user_id, convo_type, c_title, c_msgs))

    conn.commit()
    cursor.close()
    conn.close()
    return True
  except Exception as e:
    print(f"Erreur SQL écriture conversations : {e}")
    return False


def delete_user_conversation_from_db(user_id, convo_id):
  """Supprime une discussion précise pour l'utilisateur."""
  try:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM Loris_AI_Conversations WHERE id = %s AND user_id = %s",
        (convo_id, user_id),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True
  except Exception as e:
    print(f"Erreur SQL suppression conversation : {e}")
    return False


def save_image_to_db(user_id, file_storage):
  """Sauvegarde une image uploadée directement dans la base MySQL."""
  image_bytes = file_storage.read()
  mimetype = file_storage.mimetype or "application/octet-stream"
  filename = file_storage.filename
  image_id = str(uuid.uuid4())

  conn = get_db_connection()
  cursor = conn.cursor()
  query = """
        INSERT INTO Loris_AI_Images (id, user_id, filename, mimetype, image)
        VALUES (%s, %s, %s, %s, %s)
    """
  cursor.execute(query, (image_id, user_id, filename, mimetype, image_bytes))
  conn.commit()
  cursor.close()
  conn.close()

  return image_id


def get_user_profile_from_db(user_id):
  """Récupère les informations modifiables du profil utilisateur."""
  try:
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
            SELECT nom, prenom, datenaissance, email 
            FROM Loris_AI_Users 
            WHERE id = %s
        """,
        (user_id,),
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and user.get("datenaissance"):
      # Formate la date au format standard YYYY-MM-DD pour l'input type="date"
      user["datenaissance"] = str(user["datenaissance"])

    return user
  except Exception as e:
    print(f"[!] Erreur SQL lecture profil : {e}")
    return None


def update_user_profile_in_db(user_id, nom, prenom, datenaissance, email):
  """Met à jour le nom, prénom, date de naissance et email de l'utilisateur."""
  try:
    conn = get_db_connection()
    cursor = conn.cursor()

    # Vérifie si le nouvel email n'est pas déjà pris par un AUTRE utilisateur
    cursor.execute(
        "SELECT id FROM Loris_AI_Users WHERE email = %s AND id != %s",
        (email, user_id),
    )
    if cursor.fetchone():
      cursor.close()
      conn.close()
      return False, "Cette adresse email est déjà utilisée par un autre compte."

    query = """
            UPDATE Loris_AI_Users 
            SET nom = %s, prenom = %s, datenaissance = %s, email = %s
            WHERE id = %s
        """
    cursor.execute(query, (nom, prenom, datenaissance, email, user_id))
    conn.commit()
    cursor.close()
    conn.close()
    return True, "Profil mis à jour avec succès !"
  except Exception as e:
    print(f"[!] Erreur SQL mise à jour profil : {e}")
    return False, f"Erreur lors de la mise à jour : {e}"


#TOUT CE QUI EST LIÉ À LA MÉMOIRE

# 1. CREATE : Ajout d'un fait dans la mémoire
def create_user_memory(user_id, text, category='personal'):
    """Ajoute un élément dans la catégorie choisie si le quota de 20 n'est pas atteint."""
    text = text.strip()
    if not text:
        return False, "Le texte ne peut pas être vide."

    if category not in CATEGORY_LIMITS:
        category = 'personal'

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Vérification du quota spécifique à cette catégorie
        cursor.execute(
            "SELECT COUNT(*) FROM Loris_AI_Memory WHERE user_id = %s AND category = %s",
            (user_id, category)
        )
        count = cursor.fetchone()[0]
        limit = CATEGORY_LIMITS[category]

        if count >= limit:
            cursor.close()
            conn.close()
            return False, f"Quota atteint pour « {CATEGORY_LABELS[category]} » ({limit} slots max)."

        memory_id = str(uuid.uuid4())
        cursor.execute(
            """
            INSERT INTO Loris_AI_Memory (id, user_id, category, text)
            VALUES (%s, %s, %s, %s)
            """,
            (memory_id, user_id, category, text)
        )
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Information enregistrée dans la catégorie sélectionnée !"
    except Exception as e:
        print(f"[!] Erreur SQL création mémoire : {e}")
        return False, f"Erreur : {e}"


def get_user_memories_by_category(user_id):
    """Retourne un dictionnaire groupé par catégorie avec les calculs de slots."""
    categories_data = {
        'personal': {'label': 'Informations personnelles', 'icon': '👤', 'items': [], 'used': 0, 'limit': 20,
                     'available': 20},
        'preferences': {'label': 'Préférences de réponses', 'icon': '⚙️', 'items': [], 'used': 0, 'limit': 20,
                        'available': 20},
        'complementary': {'label': 'Informations complémentaires', 'icon': '📌', 'items': [], 'used': 0, 'limit': 20,
                          'available': 20}
    }

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, category, text, updated_at 
            FROM Loris_AI_Memory 
            WHERE user_id = %s 
            ORDER BY updated_at DESC
            """,
            (user_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        for r in rows:
            cat = r.get('category') or 'personal'
            if cat in categories_data:
                categories_data[cat]['items'].append(r)

        for cat, data in categories_data.items():
            data['used'] = len(data['items'])
            data['available'] = max(0, data['limit'] - data['used'])

        return categories_data
    except Exception as e:
        print(f"[!] Erreur SQL lecture mémoires : {e}")
        return categories_data


# 3. UPDATE : Modification d'un slot de mémoire précis
def update_user_memory(user_id, memory_id, new_text):
  """Met à jour un texte de mémoire existant."""
  new_text = new_text.strip()
  if not new_text:
    return False, 'Le texte ne peut pas être vide.'

  try:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
            UPDATE Loris_AI_Memory
            SET text = %s
            WHERE id = %s AND user_id = %s
        """,
        (new_text, memory_id, user_id),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True, 'Mémoire mise à jour avec succès !'
  except Exception as e:
    print(f'[!] Erreur SQL mise à jour mémoire : {e}')
    return False, f'Erreur : {e}'


# 4. DELETE : Suppression d'un slot
def delete_user_memory(user_id, memory_id):
  """Supprime un souvenir précis de l'utilisateur."""
  try:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
            DELETE FROM Loris_AI_Memory
            WHERE id = %s AND user_id = %s
        """,
        (memory_id, user_id),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True, 'Élément supprimé de la mémoire.'
  except Exception as e:
    print(f'[!] Erreur SQL suppression mémoire : {e}')
    return False, f'Erreur : {e}'


def get_user_memory_context(user_id):
    """
    Récupère la mémoire d'un utilisateur et génère un bloc de contexte
    séparant le profil et les règles de réponse.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT category, text 
            FROM Loris_AI_Memory 
            WHERE user_id = %s
            ORDER BY updated_at ASC
            """,
            (user_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        personal_facts = []
        response_rules = []
        complementary_facts = []

        for r in rows:
            cat = r.get("category")
            txt = r.get("text", "").strip()
            if not txt:
                continue

            if cat == "preferences":
                response_rules.append(f"- {txt}")
            elif cat == "personal":
                personal_facts.append(f"- {txt}")
            else:
                complementary_facts.append(f"- {txt}")

        memory_prompt_block = ""

        # Directives de style
        if response_rules:
            memory_prompt_block += "DIRECTIVES OBLIGATOIRES SUR TON STYLE DE RÉPONSE :\n"
            memory_prompt_block += "\n".join(response_rules) + "\n\n"

        # Connaissances sur l'utilisateur
        facts = personal_facts + complementary_facts
        if facts:
            memory_prompt_block += "CONNAISSANCES SUR L'UTILISATEUR (À garder en mémoire) :\n"
            memory_prompt_block += "\n".join(facts) + "\n\n"

        return memory_prompt_block.strip()
    except Exception as e:
        print(f"[!] Erreur récupération contexte mémoire : {e}")
        return ""