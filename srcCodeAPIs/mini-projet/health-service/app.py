import os
import sqlite3
import requests
from flask import Flask, request, jsonify, g
import jwt

app = Flask(__name__)

DB_PATH = os.environ.get("HEALTH_DB_PATH", "/data/health.db")
PERSON_SERVICE_URL = os.environ.get("PERSON_SERVICE_URL", "http://person-service:5001")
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
        CREATE TABLE IF NOT EXISTS health (
            person_id INTEGER PRIMARY KEY,
            poids REAL,
            taille REAL,
            frequence_cardiaque INTEGER,
            tension TEXT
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

def person_exists(person_id: int):
    """
    Appelle le service Personne via HTTP, avec le même Bearer token.
    """
    auth_header = request.headers.get("Authorization", "")
    try:
        r = requests.get(
            f"{PERSON_SERVICE_URL}/persons/{person_id}",
            headers={"Authorization": auth_header},
            timeout=2.5
        )
        return r.status_code == 200, r.status_code
    except requests.RequestException:
        return False, 503

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/health/<int:person_id>")
def get_health(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    ok, code = person_exists(person_id)
    if not ok:
        if code == 404:
            return jsonify(error="Personne inexistante (vérifiée via person-service)"), 404
        return jsonify(error="person-service indisponible"), 503

    db = get_db()
    row = db.execute("SELECT * FROM health WHERE person_id=?", (person_id,)).fetchone()
    if not row:
        return jsonify(error="Données santé inexistantes"), 404

    return jsonify(
        person_id=row["person_id"],
        poids=row["poids"],
        taille=row["taille"],
        frequence_cardiaque=row["frequence_cardiaque"],
        tension=row["tension"],
    )

@app.post("/health/<int:person_id>")
def create_health(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    ok, code = person_exists(person_id)
    if not ok:
        if code == 404:
            return jsonify(error="Personne inexistante (vérifiée via person-service)"), 404
        return jsonify(error="person-service indisponible"), 503

    data = request.get_json(silent=True) or {}
    poids = data.get("poids")
    taille = data.get("taille")
    fc = data.get("frequence_cardiaque")
    tension = data.get("tension")

    db = get_db()
    try:
        db.execute(
            "INSERT INTO health(person_id, poids, taille, frequence_cardiaque, tension) VALUES(?,?,?,?,?)",
            (person_id, poids, taille, fc, tension)
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify(error="Données santé déjà existantes (utilise PUT pour modifier)"), 409

    return jsonify(message="Données santé créées", person_id=person_id), 201

@app.put("/health/<int:person_id>")
def update_health(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    ok, code = person_exists(person_id)
    if not ok:
        if code == 404:
            return jsonify(error="Personne inexistante (vérifiée via person-service)"), 404
        return jsonify(error="person-service indisponible"), 503

    data = request.get_json(silent=True) or {}
    fields = {
        "poids": data.get("poids"),
        "taille": data.get("taille"),
        "frequence_cardiaque": data.get("frequence_cardiaque"),
        "tension": data.get("tension"),
    }

    # Update partiel: on ne change que ce qui est fourni
    sets = []
    values = []
    for k, v in fields.items():
        if v is not None:
            sets.append(f"{k}=?")
            values.append(v)

    if not sets:
        return jsonify(error="Aucun champ à mettre à jour"), 400

    values.append(person_id)
    db = get_db()
    cur = db.execute(f"UPDATE health SET {', '.join(sets)} WHERE person_id=?", tuple(values))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Données santé inexistantes"), 404

    return jsonify(message="Données santé mises à jour", person_id=person_id)

@app.delete("/health/<int:person_id>")
def delete_health(person_id: int):
    _payload, err = require_jwt()
    if err: return err

    ok, code = person_exists(person_id)
    if not ok:
        if code == 404:
            return jsonify(error="Personne inexistante (vérifiée via person-service)"), 404
        return jsonify(error="person-service indisponible"), 503

    db = get_db()
    cur = db.execute("DELETE FROM health WHERE person_id=?", (person_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Données santé inexistantes"), 404
    return ("", 204)

if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_db()
    app.run(host="0.0.0.0", port=5002, debug=True)
