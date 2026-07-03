from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import hashlib

# Flask est le framework qui transforme ce fichier Python en serveur web
app = Flask(__name__)

# CORS autorise le navigateur à contacter ce serveur depuis une autre adresse
# (sans ça, le frontend serait bloqué par une règle de sécurité du navigateur)
CORS(app)

# Nom du fichier qui contient toute la base de données (créé automatiquement)
DATABASE = "tasks.db"


def get_db_connection():
    """Ouvre une connexion à la base de données et la retourne."""
    conn = sqlite3.connect(DATABASE)
    # Cette ligne permet d'écrire row["title"] au lieu de row[0] pour lire les données
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Crée les tables de la base de données si elles n'existent pas encore.
    Cette fonction est appelée au démarrage du serveur."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table "tasks" : stocke toutes les tâches de tous les utilisateurs
    # Chaque colonne correspond à une information de la tâche
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL DEFAULT 'Général',
            priority TEXT NOT NULL,
            deadline TEXT,
            status TEXT NOT NULL DEFAULT 'À faire',
            user_id INTEGER
        )
    """)

    # Migration douce : si la base de données existait avant l'ajout de user_id,
    # on ajoute la colonne sans perdre les données existantes
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER")
    except Exception:
        pass  # La colonne existe déjà, rien à faire

    # Table "users" : stocke les comptes (le mot de passe n'est JAMAIS stocké en clair)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


@app.route("/register", methods=["POST"])
def register():
    """Crée un nouveau compte utilisateur.
    Reçoit : { name, email, password }
    Retourne : les infos du compte créé (sans le mot de passe)"""
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip()
    password = data.get("password", "").strip()

    if not name or not email or not password:
        return jsonify({"error": "Tous les champs sont obligatoires"}), 400

    # On convertit le mot de passe en une empreinte numérique unique (SHA-256)
    # Ainsi, même si la base de données est piratée, les vrais mots de passe restent secrets
    password_hash = hashlib.sha256(password.encode()).hexdigest()

    conn = get_db_connection()
    cursor = conn.cursor()

    # On vérifie que cet email n'est pas déjà utilisé par un autre compte
    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return jsonify({"error": "Cet email est déjà utilisé"}), 409

    cursor.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash)
    )
    conn.commit()
    user_id = cursor.lastrowid  # Récupère l'identifiant auto-généré du nouvel utilisateur
    conn.close()

    return jsonify({
        "message": "Compte créé avec succès",
        "user": {"id": user_id, "name": name, "email": email}
    }), 201


@app.route("/login", methods=["POST"])
def login():
    """Vérifie les identifiants et connecte l'utilisateur.
    Reçoit : { email, password }
    Retourne : les infos de l'utilisateur si les identifiants sont corrects"""
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    email    = data.get("email", "").strip()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"error": "Tous les champs sont obligatoires"}), 400

    # On chiffre le mot de passe saisi pour le comparer à l'empreinte stockée
    password_hash = hashlib.sha256(password.encode()).hexdigest()

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email FROM users WHERE email = ? AND password_hash = ?",
        (email, password_hash)
    )
    user = cursor.fetchone()
    conn.close()

    # Si aucun utilisateur ne correspond, les identifiants sont incorrects
    if not user:
        return jsonify({"error": "Email ou mot de passe incorrect"}), 401

    return jsonify({
        "message": "Connexion réussie",
        "user": {"id": user["id"], "name": user["name"], "email": user["email"]}
    }), 200


@app.route("/tasks", methods=["GET"])
def get_tasks():
    """Récupère toutes les tâches d'un utilisateur, triées de la plus récente à la plus ancienne.
    Paramètre URL : ?user_id=X"""
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    # WHERE user_id = ? garantit que chaque utilisateur ne voit que SES tâches
    cursor.execute(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    # On convertit chaque ligne en dictionnaire pour pouvoir l'envoyer en JSON
    return jsonify([dict(row) for row in rows]), 200


@app.route("/tasks", methods=["POST"])
def add_task():
    """Ajoute une nouvelle tâche pour l'utilisateur connecté.
    Reçoit : { title, subject, priority, deadline, user_id }"""
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    title    = data.get("title", "").strip()
    subject  = data.get("subject", "Général").strip() or "Général"
    priority = data.get("priority", "Faible")
    deadline = data.get("deadline", "")
    user_id  = data.get("user_id")

    if not title:
        return jsonify({"error": "Le titre est obligatoire"}), 400
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO tasks (title, subject, priority, deadline, status, user_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (title, subject, priority, deadline, "À faire", user_id))
    conn.commit()
    task_id = cursor.lastrowid  # Identifiant de la tâche qui vient d'être créée
    conn.close()

    return jsonify({"message": "Tâche ajoutée", "id": task_id}), 201


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    """Modifie une tâche existante. Seuls les champs envoyés sont mis à jour
    (pratique pour marquer "Terminée" sans toucher aux autres infos).
    Reçoit : { user_id, et un ou plusieurs parmi : title, subject, priority, deadline, status }"""
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    # On filtre : on ne garde que les champs modifiables qui sont présents dans la requête
    allowed = ("title", "subject", "priority", "deadline", "status")
    pairs   = [(f, data[f]) for f in allowed if f in data and data[f] is not None]

    if not pairs:
        return jsonify({"error": "Aucun champ à mettre à jour"}), 400

    # On construit la requête SQL dynamiquement selon les champs reçus
    # Exemple : "title = ?, priority = ?" si on modifie le titre et la priorité
    set_clause = ", ".join(f"{f} = ?" for f, _ in pairs)
    values     = [v for _, v in pairs] + [task_id, user_id]

    conn = get_db_connection()
    cursor = conn.cursor()
    # La condition AND user_id = ? protège : un utilisateur ne peut modifier que SES tâches
    cursor.execute(
        f"UPDATE tasks SET {set_clause} WHERE id = ? AND user_id = ?",
        values
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Tâche mise à jour"}), 200


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """Supprime une tâche. La vérification du user_id empêche de supprimer
    la tâche de quelqu'un d'autre.
    Paramètre URL : ?user_id=X"""
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    # La condition AND user_id = ? protège : un utilisateur ne peut supprimer que SES tâches
    cursor.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, user_id)
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Tâche supprimée"}), 200


if __name__ == "__main__":
    # Au démarrage : on s'assure que la base de données est prête, puis on lance le serveur
    init_db()
    app.run(debug=True)
