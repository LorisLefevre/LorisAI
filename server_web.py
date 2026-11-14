import io
import json
import os
import shutil
import socket
import ssl
import uuid

import bcrypt
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from brain import get_ai_response
from config import AppConfig
from database_requests import (
    MAX_MEMORY_SLOTS,
    create_user_memory,
    delete_user_conversation_from_db,
    delete_user_memory,
    get_db_connection,
    get_user_conversations_from_db,
    get_user_memories_by_category,
    get_user_memory_context,
    get_user_profile_from_db,
    login_required,
    save_user_conversations_to_db,
    update_user_memory,
    update_user_profile_in_db,
)
from modules.coding import CodingEngine
from modules.vision_image import Vision_Image

load_dotenv()

app = Flask(__name__)
app.config.from_object(AppConfig)
app.secret_key = AppConfig.SECRET_KEY

UPLOAD_FOLDER = AppConfig.UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Instanciation des moteurs d'IA (version Web/GitHub sans qa_analyzer)
vision_engine = Vision_Image()
coding_engine = CodingEngine()

# --- Routes d'authentification et navigation ---

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("chat"))
    return redirect(url_for("login"))


@app.route("/loginaccount", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Veuillez renseigner votre email et votre mot de passe.", "danger")
            return render_template("login.html")

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM Loris_AI_Users WHERE email = %s", (email,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user and bcrypt.checkpw(
                password.encode("utf-8"), user["password"].encode("utf-8")
            ):
                session.permanent = True
                session["user_id"] = user["id"]
                session["prenom"] = user["prenom"]
                session["nom"] = user["nom"]
                return redirect(url_for("chat"))
            else:
                flash("Adresse email ou mot de passe incorrect.", "danger")
        except Exception as e:
            flash(f"Erreur de connexion à la base de données : {e}", "danger")

    return render_template("login.html")


@app.route("/registeraccount", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        prenom = request.form.get("prenom", "").strip()
        nom = request.form.get("nom", "").strip()
        datenaissance = request.form.get("datenaissance")
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not (prenom and nom and datenaissance and email and password):
            flash("Tous les champs sont obligatoires.", "danger")
            return render_template("register.html")

        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("SELECT id FROM Loris_AI_Users WHERE email = %s", (email,))
            if cursor.fetchone():
                flash("Un compte existe déjà avec cette adresse email.", "danger")
                cursor.close()
                conn.close()
                return render_template("register.html")

            query = """
                INSERT INTO Loris_AI_Users (prenom, nom, datenaissance, email, password)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (prenom, nom, datenaissance, email, hashed_password))
            conn.commit()
            cursor.close()
            conn.close()

            flash("Compte créé avec succès ! Vous pouvez vous connecter.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            flash(f"Erreur lors de l'inscription : {e}", "danger")

    return render_template("register.html")


@app.route("/forgotpassword", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        identity = request.form.get("identity", "").strip()
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not (email and identity and new_password and confirm_password):
            flash("Veuillez renseigner tous les champs.", "danger")
            return render_template("forgot_password.html")

        if new_password != confirm_password:
            flash("Les deux mots de passe ne correspondent pas.", "danger")
            return render_template("forgot_password.html")

        if len(new_password) < 4:
            flash("Le mot de passe doit contenir au moins 4 caractères.", "danger")
            return render_template("forgot_password.html")

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, nom, prenom FROM Loris_AI_Users WHERE email = %s",
                (email,),
            )
            user = cursor.fetchone()

            if not user:
                flash("Aucun compte trouvé avec cette adresse email.", "danger")
                cursor.close()
                conn.close()
                return render_template("forgot_password.html")

            identity_lower = identity.lower()
            nom_db = user["nom"].lower()
            prenom_db = user["prenom"].lower()

            if identity_lower != nom_db and identity_lower != prenom_db:
                flash(
                    "Le nom ou prénom saisi ne correspond pas aux informations de ce compte.",
                    "danger",
                )
                cursor.close()
                conn.close()
                return render_template("forgot_password.html")

            hashed_password = bcrypt.hashpw(
                new_password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

            update_query = "UPDATE Loris_AI_Users SET password = %s WHERE id = %s"
            cursor.execute(update_query, (hashed_password, user["id"]))
            conn.commit()
            cursor.close()
            conn.close()

            flash("Mot de passe mis à jour avec succès ! Vous pouvez vous connecter.", "success")
            return redirect(url_for("login"))

        except Exception as e:
            flash(f"Erreur lors de la réinitialisation : {e}", "danger")

    return render_template("forgot_password.html")


@app.route("/lorisai")
@login_required
def chat():
    prenom = session.get("prenom", "Ami")
    return render_template("chat.html", prenom=prenom)


@app.route("/logout")
def logout():
    session.clear()
    flash("Vous avez été déconnecté.", "success")
    return redirect(url_for("login"))


# --- Route API principale de chat et analyse d'image ---
@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    user_id = session.get("user_id")
    user_name = session.get("prenom", "Ami")
    prompt = request.form.get("prompt", "").strip()
    model_tier = request.form.get("model_tier", "cloud")

    memory_context = get_user_memory_context(user_id)

    existing_image_name = request.form.get("existing_image_name")
    if existing_image_name in (None, "", "null", "undefined", "None"):
        existing_image_name = None

    image_file = request.files.get("image")
    if image_file and (not image_file.filename or image_file.filename.strip() == ""):
        image_file = None

    image_path = None
    saved_filename = None
    db_image_id = None

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # 1. NOUVELLE IMAGE REÇUE DIRECTEMENT
    if image_file is not None:
        clean_name = secure_filename(image_file.filename)
        unique_name = f"{uuid.uuid4().hex}_{clean_name}"
        image_path = os.path.join(UPLOAD_FOLDER, unique_name)

        image_file.save(image_path)
        saved_filename = unique_name
        print(f"[*] Image locale enregistrée avec succès : {image_path}")

        try:
            with open(image_path, "rb") as f_img:
                img_bytes = f_img.read()
            mimetype = image_file.mimetype or "image/jpeg"
            db_image_id = str(uuid.uuid4())

            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO Loris_AI_Images (id, user_id, filename, mimetype, image)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (db_image_id, user_id, clean_name, mimetype, img_bytes)
            )
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as err:
            print(f"[!] Avertissement SQL Loris_AI_Images : {err}")

    # 2. IMAGE DÉJÀ EXISTANTE (GALERIE OU BASE DE DONNÉES)
    elif existing_image_name is not None:
        clean_name = secure_filename(existing_image_name)
        potential_path = os.path.join(UPLOAD_FOLDER, clean_name)

        if os.path.exists(potential_path):
            image_path = potential_path
            saved_filename = clean_name
        else:
            try:
                conn = get_db_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute(
                    "SELECT id, filename, image FROM Loris_AI_Images WHERE (id = %s OR filename = %s) AND user_id = %s LIMIT 1",
                    (existing_image_name, clean_name, user_id)
                )
                row = cursor.fetchone()
                cursor.close()
                conn.close()

                if row and row.get("image"):
                    tmp_name = f"db_{row['id']}_{secure_filename(row['filename'])}"
                    tmp_path = os.path.join(UPLOAD_FOLDER, tmp_name)
                    with open(tmp_path, "wb") as f_out:
                        f_out.write(row["image"])
                    image_path = tmp_path
                    saved_filename = tmp_name
            except Exception as e:
                print(f"[!] Erreur récupération MySQL : {e}")

    print(f"[*] État traitement : image_path='{image_path}', prompt='{prompt}'")

    final_response = ""
    media_url = None
    media_type = None

    # --- TRAITEMENT DU CAS AVEC IMAGE (via Vision_Image uniquement) ---
    if image_path:
        description = vision_engine.analyze_image(image_path)
        if prompt:
            ai_query = (
                f"Analyse visuelle de l'image envoyée : {description}\n"
                f"Question ou demande de l'utilisateur à propos de cette image : {prompt}"
            )
            final_response = get_ai_response(
                ai_query,
                user_name,
                model_tier=model_tier,
                memory_context=memory_context,
            )
        else:
            final_response = description

    # --- TRAITEMENT DU CAS TEXTE SEUL ---
    elif prompt:
        final_response = get_ai_response(
            prompt,
            user_name,
            model_tier=model_tier,
            memory_context=memory_context,
        )

    else:
        final_response = "Aucune entrée exploitable."

    return jsonify({
        "prompt": prompt,
        "saved_filename": saved_filename,
        "response": final_response,
        "media_url": media_url,
        "media_type": media_type,
    })


# --- Gestion des fichiers et galerie uploads ---

@app.route("/uploads/<filename>")
@login_required
def get_uploaded_file(filename):
    local_path = os.path.join(UPLOAD_FOLDER, filename)
    if os.path.isfile(local_path):
        return send_from_directory(UPLOAD_FOLDER, filename)

    user_id = session.get("user_id")
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT image, mimetype, filename FROM Loris_AI_Images WHERE id = %s AND user_id = %s",
        (filename, user_id),
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if not row:
        abort(404)

    return send_file(
        io.BytesIO(row["image"]),
        mimetype=row["mimetype"],
        as_attachment=False,
        download_name=row["filename"],
    )


@app.route("/uploads/download/<file_id>")
@login_required
def download_uploaded_file(file_id):
    user_id = session.get("user_id")
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT image, mimetype, filename FROM Loris_AI_Images WHERE id = %s AND user_id = %s",
        (file_id, user_id),
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if not row:
        abort(404)

    return send_file(
        io.BytesIO(row["image"]),
        mimetype=row["mimetype"],
        as_attachment=True,
        download_name=row["filename"],
    )


@app.route("/uploads/delete/<file_id>", methods=["POST"])
@login_required
def delete_uploaded_file(file_id):
    user_id = session.get("user_id")

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT filename FROM Loris_AI_Images WHERE id = %s AND user_id = %s",
            (file_id, user_id)
        )
        row = cursor.fetchone()

        if row:
            cursor.execute(
                "DELETE FROM Loris_AI_Images WHERE id = %s AND user_id = %s",
                (file_id, user_id)
            )
            conn.commit()

            for fname in os.listdir(UPLOAD_FOLDER):
                if file_id in fname:
                    try:
                        os.remove(os.path.join(UPLOAD_FOLDER, fname))
                    except Exception:
                        pass

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[!] Erreur SQL suppression image : {e}")

    return redirect(url_for("generated_files"))


@app.route("/api/uploads/list")
@login_required
def list_uploaded_images():
    user_id = session.get("user_id")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT id, filename, updated_at 
        FROM Loris_AI_Images 
        WHERE user_id = %s 
        ORDER BY updated_at DESC
        """,
        (user_id,),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    images = [
        {
            "id": r["id"],
            "filename": r["filename"],
            "url": f"/uploads/{r['id']}",
        }
        for r in rows
    ]

    return jsonify({"images": images})


@app.route("/generatedfiles")
@login_required
def generated_files():
    user_id = session.get("user_id")
    files = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, filename, mimetype, LENGTH(image) AS size_bytes, updated_at
            FROM Loris_AI_Images
            WHERE user_id = %s
            ORDER BY updated_at DESC
            """,
            (user_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        for r in rows:
            size_kb = round(r["size_bytes"] / 1024, 1) if r["size_bytes"] else 0
            fname = r["filename"]
            mimetype = r.get("mimetype", "").lower()
            files.append({
                "id": r["id"],
                "name": fname,
                "size": f"{size_kb} Ko",
                "is_image": "image" in mimetype or fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")),
                "is_video": "video" in mimetype or fname.lower().endswith((".mp4", ".mov", ".webm")),
            })
    except Exception as e:
        print(f"[!] Erreur récupération fichiers SQL : {e}")

    return render_template("generated_files.html", files=files)


@app.route("/coding")
@login_required
def coding_page():
    user_prenom = session.get("prenom", "Loris")
    return render_template("coding.html", prenom=user_prenom)


@app.route("/api/coding", methods=["POST"])
@login_required
def api_coding():
    data = request.get_json() or {}
    prompt = data.get("prompt", "").strip()
    model_tier = data.get("model_tier", "cloud")

    if not prompt:
        return jsonify({"error": "Demande vide."}), 400

    reply = coding_engine.generate_response(prompt, model_tier=model_tier)
    return jsonify({"reply": reply})


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile_Page():
    user_id = session.get("user_id")

    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        prenom = request.form.get("prenom", "").strip()
        datenaissance = request.form.get("datenaissance")
        email = request.form.get("email", "").strip()

        if not (nom and prenom and datenaissance and email):
            flash("Tous les champs sont obligatoires.", "danger")
        else:
            success, message = update_user_profile_in_db(
                user_id, nom, prenom, datenaissance, email
            )
            if success:
                session["prenom"] = prenom
                session["nom"] = nom
                flash(message, "success")
            else:
                flash(message, "danger")

    user_data = get_user_profile_from_db(user_id)
    if not user_data:
        flash("Impossible de charger les données du profil.", "danger")
        return redirect(url_for("chat"))

    return render_template(
        "profile.html", user=user_data, prenom=session.get("prenom")
    )


@app.route("/memory", methods=["GET", "POST"])
@login_required
def memory_Page():
    user_id = session.get("user_id")

    if request.method == "POST":
        text = request.form.get("memory_text", "").strip()
        category = request.form.get("category", "personal").strip()

        if text:
            success, msg = create_user_memory(user_id, text, category)
            flash(msg, "success" if success else "danger")
        return redirect(url_for("memory_Page"))

    categorized_memories = get_user_memories_by_category(user_id)

    total_used = sum(c["used"] for c in categorized_memories.values())
    total_slots = sum(c["limit"] for c in categorized_memories.values())

    return render_template(
        "memory.html",
        prenom=session.get("prenom", "Ami"),
        categories=categorized_memories,
        total_used=total_used,
        total_slots=total_slots,
    )


@app.route("/memory/update/<memory_id>", methods=["POST"])
@login_required
def update_memory_route(memory_id):
    user_id = session.get("user_id")
    new_text = request.form.get("updated_text", "").strip()

    success, msg = update_user_memory(user_id, memory_id, new_text)
    flash(msg, "success" if success else "danger")
    return redirect(url_for("memory_Page"))


@app.route("/memory/delete/<memory_id>", methods=["POST"])
@login_required
def delete_memory_route(memory_id):
    user_id = session.get("user_id")
    success, msg = delete_user_memory(user_id, memory_id)
    flash(msg, "success" if success else "danger")
    return redirect(url_for("memory_Page"))


@app.route("/delete-account", methods=["POST"])
def delete_account():
    user_id = session.get("user_id")
    if not user_id:
        flash("Vous devez être connecté pour supprimer votre compte.", "danger")
        return redirect(url_for("login"))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM Loris_AI_Users WHERE id = %s", (user_id,))
        conn.commit()
        cursor.close()
        conn.close()

        user_upload_dir = os.path.join("uploads", str(user_id))
        if os.path.exists(user_upload_dir):
            shutil.rmtree(user_upload_dir)

        session.clear()
        flash(
            "Votre compte ainsi que toutes vos données ont été définitivement supprimés.",
            "success",
        )
        return redirect(url_for("login"))

    except Exception as e:
        flash(f"Erreur lors de la suppression du compte : {e}", "danger")
        return redirect(url_for("chat"))


@app.route("/api/conversations", methods=["GET"])
def api_get_conversations():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Non authentifié"}), 401

    convo_type = request.args.get("type", "chat")
    convos = get_user_conversations_from_db(user_id, convo_type=convo_type)
    return jsonify(convos)


@app.route("/api/conversations", methods=["POST"])
def api_save_conversations():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Non authentifié"}), 401

    data = request.get_json() or []
    convo_type = request.args.get("type", "chat")
    success = save_user_conversations_to_db(user_id, data, convo_type=convo_type)
    return jsonify({"status": "ok" if success else "error"})


@app.route("/api/conversations/<convo_id>", methods=["DELETE"])
def api_delete_conversation(convo_id):
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Non authentifié"}), 401

    success = delete_user_conversation_from_db(user_id, convo_id)
    return jsonify({"status": "ok" if success else "error"})


if __name__ == "__main__":
    cert_file = os.path.join("certs", "lorisai_server.cer")
    key_file = os.path.join("certs", "lorisai_server.privkey.pem")
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = "127.0.0.1"

    if os.path.exists(cert_file) and os.path.exists(key_file):
        port = 5443
        print(f"[*] LorisAI démarré en HTTPS :")
        print(f"    - Sur le PC       : https://localhost:{port}")
        print(f"    - Sur le smartphone : https://{local_ip}:{port}")

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=cert_file, keyfile=key_file)
        app.run(host="0.0.0.0", port=port, ssl_context=context, debug=True)
    else:
        port = 5080
        print(f"[*] LorisAI démarré en HTTP :")
        print(f"    - Sur le PC       : http://localhost:{port}")
        print(f"    - Sur le smartphone : http://{local_ip}:{port}")
        app.run(host="0.0.0.0", port=port, debug=True)