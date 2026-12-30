[🇫🇷 Version française](README.md) | [🇬🇧 English version](README.en.md)

# LorisAI
## Présentation du projet
LorisAI est une suite web d'assistants personnels d'intelligence artificielle codée en Python. 
Le but est de pouvoir disposer d'un espace centralisé pour mes besoins quotidiens, de développement et en bureautique.

L'avantage de LorisAI réside principalement dans le fait qu'il propose 3 espaces spécialisés, adaptés selon les besoins de l'utilisateur :
* **Chat (`/lorisai`) :** Assistant polyvalent et factuel pour les questions du quotidien, équipé d'une **mémoire permanente** par utilisateur.
* **Coding (`/coding`) :** Espace dédié au développement multi-langages avec génération de code formaté et coloration syntaxique.
* **Working (`/work`) :** Assistant éditorial et bureautique à température basse (`0.1`) avec règles anti-hallucination, capable d'extraire, résumer et corriger des documents (`.pdf`, `.docx`, `.odt`, `.txt`) ainsi que des **PDF scannés** via un modèle Vision.

De plus, les données sensibles telles que les comptes utilisateurs, les conversations, la mémoire permanente et les documents uploadés sont stockées exclusivement dans une base de données locale et ne sont jamais partagées.

## Aperçu / Captures d'écran

### Interface principale
![Interface principale de LorisAI](assets/images/LorisAI_Chat.png)

### Mode Développement
![Interface de code de LorisAI](assets/images/LorisAI_Coding.png)

### Mode Travail/Bureautique
![Interface de travail de LorisAI](assets/images/LorisAI_Working.png)

## Fonctionnalités principales

### Mode Chat
Le mode chat est l'interface utilisée pour discuter de choses diverses et variées avec LorisAI. Il peut s'agir de poser des questions banales telles que "Qui est l'acteur principal du film Terminator ?" ou encore "Comment faire un gâteau au chocolat ?"

Le but est de fournir aux utilisateurs un espace direct dédié aux questions quotidiennes.

De plus, cet espace permet d'envoyer des images que LorisAI pourra analyser. Les images envoyées sont visibles en cliquant sur le bouton "Fichiers" dans "Espaces". Les images ne sont consultables que par l'utilisateur qui les a envoyées.

Voici un exemple de réponses données par LorisAI :
![Prompt de chat de LorisAI](assets/images/LorisAI_ChatPrompt.png)

### Mode Coding
Le mode Coding est une interface dédiée aux utilisateurs qui sont dans le monde de l'informatique, ou qui désirent simplement s'essayer à la programmation.

Le modèle utilisé a une vaste connaissance en informatique, comme le stipule cette capture d'écran :
![Prompt de connaissances informatiques de LorisAI](assets/images/LorisAI_KnowledgePrompt.png)

### Mode Working
Le mode Working est l'interface dédiée aux tâches bureautiques classiques. Ici, on peut envoyer un texte de mail et demander de l'améliorer, envoyer un fichier et lui demander de l'analyser et/ou de le corriger.

Lorsqu'un fichier est envoyé sans prompt, LorisAI se contentera d'analyser le fichier et de révéler ce qu'il contient à l'utilisateur comme le montre cette capture d'écran :
![Fichier envoyé sans prompt LorisAI](assets/images/LorisAI_FileOnly.png)

Lorsqu'un fichier est envoyé avec un prompt demandant un ajustement ou une correction, LorisAI renverra une version corrigée ou améliorée du contenu, comme le montre cette capture d'écran
![Fichier envoyé avec prompt LorisAI](assets/images/LorisAI_FileWithPrompt.png)

## Architecture & Technologies utilisées
* **Backend :** Python, Flask
* **Frontend :** HTML5, CSS3, JavaScript (Vanilla)
* **Base de données :** MySQL (stockage local des utilisateurs, conversations, mémoires et images en `LONGBLOB`)
* **Traitement d'images :** Pillow (redimensionnement et compression JPEG avant envoi aux APIs Vision)
* **Sécurité & réseau :** HTTPS avec certificats locaux, gestion de sessions Flask, variables d'environnement (`python-dotenv`)

### Modèles IA
* **Texte & Code (Chat / Coding / Working) :** API **Groq** (sélection dynamique d'un modèle actif : Llama / Qwen, avec bascule automatique sur un modèle à plus grand quota de tokens en cas de document volumineux).
* **Vision (analyse d'images & PDF scannés) :** API **Google Gemini Flash** (modèles rapides avec `thinkingBudget: 0`), avec **OpenRouter Vision** en secours automatique (`qwen/qwen2.5-vl-72b-instruct:free`, `google/gemma-3-27b-it:free`, `meta-llama/llama-3.2-11b-vision-instruct:free`) en cas de saturation ou de timeout.

## Structure du projet
```text
📁certs (ce dossier n'est pas le github)
    🔐XXX_ca.cer
    🔐XXX_server.cer
    🔐XXX_server.csr
    🔐XXX_server.privkey.pem
    🔐XXX_server_signed.cer
📁modules
    📄__init__.py
    📄base.py
    📄coding.py
    📄file_analyzer.py
📁static
    📁css
        📄style.css
        📄style_coding.css
        📄style_memory.css
        📄style_profile.css
        📄style_work.css
    📁js
        📄chat.js
        📄coding.js
        📄memory.js
        📄profile.js
        📄work.js
📁templates
    📄chat.html
    📄coding.html
    📄forgot_password.html
    📄generated_files.html
    📄login.html
    📄memory.html
    📄profile.html
    📄register.html
    📄work.html
📁uploads (ce dossier n'est pas dans le github)
📄brain.py
📄config.py
📄database_requests.py
📄requirements.txt
📄server.py/server_web.py
🔐.env (seule la version d'exemple est sur le github)
📄README.md
📄README.en.md
```
## Base de données
La base de données de LorisAI est une base de données locale. Cela signifie que les données ne sont pas sauvegardées dans une serveur cloud.
Pour cela, si vous voulez utiliser LorisAI, il vous faudra télécharger un système de base de données et exécuter les scripts de création de table :
```text
CREATE DATABASE loris_ai_database;

USE loris_ai_database;

CREATE TABLE IF NOT EXISTS Loris_AI_Users 
(
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    datenaissance DATE,
    email VARCHAR(255) NOT NULL,
    password varchar(255) NOT NULL,
    datecreation TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Loris_AI_Conversations (
    id VARCHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    type_convo VARCHAR(20) DEFAULT 'chat', -- 'chat' ou 'coding'
    title VARCHAR(255) NOT NULL,
    messages_json LONGTEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_convo_user FOREIGN KEY (user_id) REFERENCES Loris_AI_Users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Loris_AI_Images (
    id VARCHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    filename VARCHAR(255) NOT NULL,
    mimetype VARCHAR(100) NOT NULL,
    image LONGBLOB NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_image_user FOREIGN KEY (user_id) REFERENCES Loris_AI_Users(id) ON DELETE CASCADE
);

Create TABLE IF NOT EXISTS Loris_AI_Memory (
	id VARCHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    text TEXT NOT NULL,
    category ENUM('personal', 'preferences', 'complementary') NOT NULL DEFAULT 'personal',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_memory_user FOREIGN KEY (user_id) REFERENCES Loris_AI_Users(id) ON DELETE CASCADE
);
```
## Installation et configuration

### Prérequis
1.Python 3.10+

2.MySQL (ou MariaDB) installé en local

3.Une clé API Groq (obligatoire pour le texte et le code)

4.Une clé API Google Gemini et/ou OpenRouter (pour l'analyse d'images et de PDF scannés)

### Étapes d'installation
1.Cloner le dépôt :
git clone [https://github.com/LorisLefevre/LorisAI.git](https://github.com/votre-utilisateur/LorisAI.git)
cd LorisAI

2.Créer et activer un environnement virtuel :
python -m venv venv
# Windows :
venv\Scripts\activate
# macOS / Linux :
source venv/bin/activate

3.Installer les dépendances :
pip install -r requirements.txt

4.Créer la base de données et les tables en exécutant le script SQL situé dans la section Base de données.

5.Configurer le fichier .env (voir section suivante).
### Variables d'environnement (.env)
Crée un fichier `.env` à la racine du projet et remplis les variables suivantes :

```env
GROQ_API_KEY=gsk_votre_cle_groq
GEMINI_API_KEY=AIzaSy_votre_cle_gemini
OPENROUTER_API_KEY=sk-or-v1_votre_cle_openrouter
SECRET_KEY=votre_cle_secrete_flask
DB_PASSWORD=votre_mot_de_passe_mysql ou autre base de données
```
1.GROQ_API_KEY : Pour générer une clé Groq, connecte-toi à la console Groq, ouvre la section API Keys, puis clique sur Create API Key. Pour plus d'informations, veuillez consulter https://console.groq.com/keys.

2.GEMINI_API_KEY : Pour générer une clé Gemini, connecte-toi à Google AI Studio et clique sur Create API key (ou Get API key). Pour plus d'informations, veuillez consulter https://aistudio.google.com/apikey.

3.OPENROUTER_API_KEY : Pour générer une clé OpenRouter, crée un compte sur OpenRouter, va dans Keys, puis clique sur Create Key. Pour plus d'informations, veuillez consulter https://openrouter.ai/keys.

4.SECRET_KEY : Pour générer une clé secrète sécurisée pour les sessions Flask, exécute la commande suivante dans ton terminal et copie le résultat :

python -c "import secrets; print(secrets.token_hex(32))"

Pour plus d'informations, veuillez consulter la documentation officielle du module secrets de Python : https://docs.python.org/fr/3/library/secrets.html.

5.DB_PASSWORD : Il s'agit du mot de passe de ton utilisateur MySQL local (défini lors de l'installation de MySQL). Pour plus d'informations sur la gestion des mots de passe MySQL, veuillez consulter https://dev.mysql.com/doc/refman/8.4/en/user-account-management.html. Si vous utilisez une autre base de données, veuillez vous en référer à la documentation pertinente à votre espace de travail.

## Utilisation
1.Lancer le serveur Flask :
python server.py
(ou python server_web.py selon le point d'entrée HTTPS)

2.Ouvrir le navigateur à l'adresse locale affichée dans le terminal (ex: https://127.0.0.1:5000).

3.Créer un compte ou se connecter pour accéder aux 3 espaces (Chat, Coding, Working), à la mémoire permanente et aux fichiers uploadés.
## Sécurité
1.Les données personnelles (comptes, conversations, mémoire et images) sont hébergées localement dans MySQL.

2.Les secrets (.env), les clés privées (certs/*privkey.pem) et le dossier uploads/ doivent impérativement être ajoutés au .gitignore avant toute publication sur GitHub.

3.Chaque requête aux images ou aux conversations est filtrée par user_id afin qu'un utilisateur ne puisse consulter que ses propres données.
## Licence
Projet personnel développé par Loris Lefèvre. Tous droits réservés.