[🇫🇷 Version française](README.md) | [🇬🇧 English version](README.en.md)

# LorisAI

## Project Overview
LorisAI is a web-based personal AI assistant suite written in Python. 
The goal is to provide a centralized space for daily needs, software development, and office/editorial tasks.

The main advantage of LorisAI is that it offers 3 specialized workspaces tailored to the user's needs:
* **Chat (`/lorisai`):** A versatile and factual assistant for everyday questions, equipped with **persistent memory** per user.
* **Coding (`/coding`):** A workspace dedicated to multi-language software development with formatted code generation and syntax highlighting.
* **Working (`/work`):** A low-temperature (`0.1`) editorial and office assistant with anti-hallucination rules, capable of extracting, summarizing, and proofreading documents (`.pdf`, `.docx`, `.odt`, `.txt`) as well as **scanned PDFs** via a Vision model.

In addition, sensitive data such as user accounts, conversations, persistent memory, and uploaded documents are stored exclusively in a local database and are never shared.

## Preview / Screenshots

### Main Interface
![LorisAI Main Interface](assets/images/LorisAI_Chat.png)

### Development Mode
![LorisAI Coding Interface](assets/images/LorisAI_Coding.png)

### Work / Office Mode
![LorisAI Working Interface](assets/images/LorisAI_Working.png)

## Key Features

### Chat Mode
Chat mode is the interface used to discuss various topics with LorisAI. It can be used for everyday questions such as "Who is the main actor in Terminator?" or "How do you make a chocolate cake?"

The goal is to give users a direct space dedicated to daily questions.

Additionally, this workspace allows users to upload images for LorisAI to analyze. Uploaded images can be viewed by clicking the "Fichiers" (Files) button under "Espaces" (Workspaces). Images are only accessible by the user who uploaded them.

Here is an example of a response given by LorisAI:
![LorisAI Chat Prompt](assets/images/LorisAI_ChatPrompt.png)

### Coding Mode
Coding mode is an interface dedicated to IT professionals and developers, or anyone looking to try their hand at programming.

The model used has broad knowledge in computer science, as shown in this screenshot:
![LorisAI Computer Science Knowledge Prompt](assets/images/LorisAI_KnowledgePrompt.png)

### Working Mode
Working mode is the interface dedicated to classic office tasks. Here, you can paste an email draft and ask to improve it, or upload a file and ask LorisAI to analyze and/or proofread it.

When a file is sent without a prompt, LorisAI simply analyzes the file and summarizes its content for the user, as shown in this screenshot:
![LorisAI File sent without prompt](assets/images/LorisAI_FileOnly.png)

When a file is sent with a prompt requesting adjustments or corrections, LorisAI returns a corrected or improved version of the content, as shown in this screenshot:
![LorisAI File sent with prompt](assets/images/LorisAI_FileWithPrompt.png)

## Architecture & Technologies Used
* **Backend:** Python, Flask
* **Frontend:** HTML5, CSS3, JavaScript (Vanilla)
* **Database:** MySQL (local storage for users, conversations, memories, and images as `LONGBLOB`)
* **Image Processing:** Pillow (resizing and JPEG compression before sending to Vision APIs)
* **Security & Networking:** HTTPS with local certificates, Flask session management, environment variables (`python-dotenv`)

### AI Models
* **Text & Code (Chat / Coding / Working):** **Groq** API (dynamic selection of an active model: Llama / Qwen, with automatic fallback to a higher token-quota model for large documents).
* **Vision (image & scanned PDF analysis):** **Google Gemini Flash** API (fast models with `thinkingBudget: 0`), with **OpenRouter Vision** as an automatic fallback (`qwen/qwen2.5-vl-72b-instruct:free`, `google/gemma-3-27b-it:free`, `meta-llama/llama-3.2-11b-vision-instruct:free`) in case of rate limits or timeouts.

## Project Structure
```text
📁certs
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
📁uploads
📄brain.py
📄config.py
📄database_requests.py
📄requirements.txt
📄server.py / server_web.py
🔐.env
📄README.md
📄README.en.md
```

## Database
The LorisAI database is a local database. This means data is not saved on a cloud server.
To use LorisAI, you will need to install a database system (e.g., MySQL) and run the table creation script:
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

## Installation and Configuration

### Need to have
1.Python 3.10+

2.MySQL (or MariaDB) installed locally

3.A Groq API key (required for text and code)

4.A Google Gemini and/or OpenRouter API key (for image and scanned PDF analysis)

### Installation Steps
1.Clone the repository:

git clone [https://github.com/LorisLefevre/LorisAI.git](https://github.com/LorisLefevre/LorisAI.git)
cd LorisAI

2.Create and activate a virtual environment:

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

3.Install dependencies:

```bash
pip install -r requirements.txt
```

4.Create the database and tables by running the SQL script in the Database section above.

5.Configure the .env file (see next section).

### Environment Variables (.env)
Create a .env file at the root of the project and fill in the following variables:

```env
GROQ_API_KEY=gsk_your_groq_key
GEMINI_API_KEY=AIzaSy_your_gemini_key
OPENROUTER_API_KEY=sk-or-v1_your_openrouter_key
SECRET_KEY=your_flask_secret_key
DB_PASSWORD=your_mysql_password
```

1.GROQ_API_KEY: To generate a Groq key, log in to the Groq console, open API Keys, and click Create API Key. For more information, visit https://console.groq.com/keys.

2.GEMINI_API_KEY: To generate a Gemini key, log in to Google AI Studio and click Create API key (or Get API key). For more information, visit https://aistudio.google.com/apikey.

3.OPENROUTER_API_KEY: To generate an OpenRouter key, create an account on OpenRouter, go to Keys, and click Create Key. For more information, visit https://openrouter.ai/keys.

4.SECRET_KEY: To generate a secure secret key for Flask sessions, run the following command in your terminal and copy the output:
python -c "import secrets; print(secrets.token_hex(32))"
For more information, see the official Python secrets module documentation: https://docs.python.org/3/library/secrets.html.

5.DB_PASSWORD: This is your local MySQL user password (set during MySQL installation). For more information on MySQL password management, visit https://dev.mysql.com/doc/refman/8.4/en/user-account-management.html. If you are using another database system, please refer to the relevant documentation for your environment.

## Usage
Start the Flask Server:
python server.py
(or python server_web.py depending on your HTTPS entry point)

2.Open your browser at the local address displayed in the terminal (e.g., https://127.0.0.1:5000).

3.Create an account or log in to access the 3 workspaces (Chat, Coding, Working), persistent memory, and uploaded files.

## Security
1.Personal data (accounts, conversations, memory, and images) is hosted locally in MySQL.

2.Secrets (.env), private keys (certs/*privkey.pem), and the uploads/ folder must be added to .gitignore before publishing to GitHub.

3.Every query for images or conversations is filtered by user_id so each user can only access their own data.

## License
Personal project developed by Loris Lefèvre. All rights reserved.