#!/usr/bin/env python3
"""Encrypted local password vault.

Project #31 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, g, jsonify, render_template, request

DB_PATH = Path(os.environ.get("VAULT_DB", "vault.db"))
KEY_FILE = Path(".vault-key")


def load_key() -> bytes:
    """Read the key from the environment or the key file, creating it if needed."""
    env_key = os.environ.get("VAULT_KEY")
    if env_key:
        return env_key.encode()
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes().strip()
    key = Fernet.generate_key()
    KEY_FILE.write_bytes(key)
    return key


app = Flask(__name__)
fernet = Fernet(load_key())


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exception=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS secrets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site TEXT NOT NULL,
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/secrets")
def list_secrets():
    rows = get_db().execute(
        "SELECT id, site, username, notes, created_at FROM secrets ORDER BY site COLLATE NOCASE"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.post("/api/secrets")
def create_secret():
    data = request.get_json(silent=True) or {}
    site = (data.get("site") or "").strip()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not site or not username or not password:
        return jsonify(error="site, username and password are required"), 400

    token = fernet.encrypt(password.encode()).decode()
    connection = get_db()
    cursor = connection.execute(
        "INSERT INTO secrets (site, username, password, notes) VALUES (?, ?, ?, ?)",
        (site, username, token, (data.get("notes") or "").strip()),
    )
    connection.commit()
    return jsonify(id=cursor.lastrowid), 201


@app.get("/api/secrets/<int:secret_id>/password")
def reveal_secret(secret_id: int):
    row = get_db().execute("SELECT password FROM secrets WHERE id = ?", (secret_id,)).fetchone()
    if row is None:
        return jsonify(error="Not found"), 404
    try:
        password = fernet.decrypt(row["password"].encode()).decode()
    except InvalidToken:
        return jsonify(error="Stored value could not be decrypted with this key"), 500
    return jsonify(password=password)


@app.delete("/api/secrets/<int:secret_id>")
def delete_secret(secret_id: int):
    connection = get_db()
    cursor = connection.execute("DELETE FROM secrets WHERE id = ?", (secret_id,))
    connection.commit()
    if cursor.rowcount == 0:
        return jsonify(error="Not found"), 404
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(debug=True)