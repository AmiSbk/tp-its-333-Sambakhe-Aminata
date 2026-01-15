import os
import sqlite3
from flask import Flask, request, jsonify, g
import jwt

app = Flask(__name__)

DB_PATH = os.environ.get("PERSON_DB_PATH", "/data/persons.db")
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me")
JWT_ISSUER = os.environ.get("JWT_ISSUER", "auth-service")

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_err):
    db = g.pop("db", None)
    if db:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS persons (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)
    db.commit()
    db.close()

def require_jwt():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None, (jsonify(error="Token manquant"), 401)

    token = auth.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], issuer=JWT_ISSUER)
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, (jsonify(error="Token expiré"), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify(error="Token invalide"), 401)

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.post("/persons")
def create_person():
    _payload, err = require_jwt()
    if err: return err

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not name or not isinstance(name, str):
        return jsonify(error="Champ 'name' requis"), 400

    db = get_db()
    cur = db.execute("INSERT INTO persons(name) VALUES(?)", (name,))
    db.commit()
    person_id = cur.lastrowid
    return jsonify(id=person_id, name=name), 201

@app.get("/persons/<int:person_id>")
def get_person(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    db = get_db()
    row = db.execute("SELECT id, name FROM persons WHERE id=?", (person_id,)).fetchone()
    if not row:
        return jsonify(error="Personne inexistante"), 404
    return jsonify(id=row["id"], name=row["name"])

@app.delete("/persons/<int:person_id>")
def delete_person(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    db = get_db()
    cur = db.execute("DELETE FROM persons WHERE id=?", (person_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Personne inexistante"), 404
    return ("", 204)

if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_db()
    app.run(host="0.0.0.0", port=5001, debug=True)
