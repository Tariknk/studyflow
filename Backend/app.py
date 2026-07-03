from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import hashlib

app = Flask(__name__)
CORS(app)

DATABASE = "tasks.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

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

    # Migration douce : ajoute user_id si la table existait déjà sans cette colonne
    try:
        cursor.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER")
    except Exception:
        pass  # colonne déjà présente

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
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "").strip()

    if not name or not email or not password:
        return jsonify({"error": "Tous les champs sont obligatoires"}), 400

    password_hash = hashlib.sha256(password.encode()).hexdigest()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return jsonify({"error": "Cet email est déjà utilisé"}), 409

    cursor.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash)
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "message": "Compte créé avec succès",
        "user": {"id": user_id, "name": name, "email": email}
    }), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    email = data.get("email", "").strip()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"error": "Tous les champs sont obligatoires"}), 400

    password_hash = hashlib.sha256(password.encode()).hexdigest()

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, email FROM users WHERE email = ? AND password_hash = ?",
        (email, password_hash)
    )
    user = cursor.fetchone()
    conn.close()

    if not user:
        return jsonify({"error": "Email ou mot de passe incorrect"}), 401

    return jsonify({
        "message": "Connexion réussie",
        "user": {"id": user["id"], "name": user["name"], "email": user["email"]}
    }), 200


@app.route("/tasks", methods=["GET"])
def get_tasks():
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows]), 200


@app.route("/tasks", methods=["POST"])
def add_task():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    title   = data.get("title", "").strip()
    subject = data.get("subject", "Général").strip() or "Général"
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
    task_id = cursor.lastrowid
    conn.close()

    return jsonify({"message": "Tâche ajoutée", "id": task_id}), 201


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json()

    if not data:
        return jsonify({"error": "Aucune donnée reçue"}), 400

    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    # Mise à jour dynamique : seuls les champs présents dans la requête sont modifiés
    allowed = ("title", "subject", "priority", "deadline", "status")
    pairs   = [(f, data[f]) for f in allowed if f in data and data[f] is not None]

    if not pairs:
        return jsonify({"error": "Aucun champ à mettre à jour"}), 400

    set_clause = ", ".join(f"{f} = ?" for f, _ in pairs)
    values     = [v for _, v in pairs] + [task_id, user_id]

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"UPDATE tasks SET {set_clause} WHERE id = ? AND user_id = ?",
        values
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Tâche mise à jour"}), 200


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    user_id = request.args.get("user_id", type=int)
    if not user_id:
        return jsonify({"error": "user_id requis"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, user_id)
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Tâche supprimée"}), 200


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
