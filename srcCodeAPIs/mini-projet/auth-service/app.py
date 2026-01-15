import os
import datetime as dt
from flask import Flask, request, jsonify
import jwt

app = Flask(__name__)

JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me")
JWT_ISSUER = os.environ.get("JWT_ISSUER", "auth-service")

# Mini "users" en dur pour le TP
USERS = {
    "admin": "admin123",
    "bob": "bob123",
}

@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify(error="username/password requis"), 400

    if USERS.get(username) != password:
        return jsonify(error="identifiants invalides"), 401

    now = dt.datetime.utcnow()
    payload = {
        "sub": username,
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": now + dt.timedelta(hours=2),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return jsonify(access_token=token)

@app.get("/health")
def health():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
