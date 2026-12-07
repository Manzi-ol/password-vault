# Password Vault

> Project #31 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A local password manager: a Flask app backed by SQLite, with every password
encrypted at rest using Fernet (AES-128-CBC + HMAC).

## Features

- Add, list, reveal and delete credentials
- Passwords encrypted before they touch the database
- Encryption key loaded from `VAULT_KEY`, or generated once into `.vault-key`
- Notes field per entry
- Reveal is an explicit action, not part of the list response
- Simple single-page UI

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

On first run a key is written to `.vault-key` (gitignored) and a `vault.db`
database is created. Back up the key: without it the passwords cannot be
decrypted.

## Configuration

| Variable | Purpose |
|----------|---------|
| `VAULT_KEY` | Fernet key (URL-safe base64, 32 bytes) |
| `VAULT_DB` | Database path (default: `vault.db`) |

Generate a key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/secrets` | List entries (no passwords) |
| `POST` | `/api/secrets` | Create `{site, username, password, notes}` |
| `GET` | `/api/secrets/<id>/password` | Decrypt one password |
| `DELETE` | `/api/secrets/<id>` | Delete an entry |

## Test

```bash
python -m unittest -v
```

The tests use a temporary database and key, and assert that the raw stored value
is not the plaintext password.

## Security notes

This is a learning project for local, single-user use. It does not protect
against a compromised machine, and there is no multi-user authentication. Do not
expose it to the internet as-is.

## Layout

| File | Purpose |
|------|---------|
| `app.py` | Flask app, encryption and database |
| `templates/index.html` | Vault UI |
| `static/style.css` | Styling |
| `test_app.py` | API and encryption tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 2: Real Projects.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/password-vault)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t password-vault .
docker run -p 8000:8000 -e PORT=8000 password-vault
```
