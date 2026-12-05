import os
import sqlite3
import tempfile
import unittest

from cryptography.fernet import Fernet

_tmp = tempfile.TemporaryDirectory()
os.environ["VAULT_DB"] = os.path.join(_tmp.name, "test.db")
os.environ["VAULT_KEY"] = Fernet.generate_key().decode()

from app import app, init_db  # noqa: E402


class VaultApiTests(unittest.TestCase):
    def setUp(self):
        app.testing = True
        self.client = app.test_client()
        init_db()
        with sqlite3.connect(os.environ["VAULT_DB"]) as connection:
            connection.execute("DELETE FROM secrets")

    def create(self, site="GitHub", username="manzi", password="s3cret"):
        return self.client.post(
            "/api/secrets",
            json={"site": site, "username": username, "password": password, "notes": "work"},
        )

    def test_create_and_list(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)

        listing = self.client.get("/api/secrets").get_json()
        self.assertEqual(len(listing), 1)
        self.assertEqual(listing[0]["site"], "GitHub")
        self.assertNotIn("password", listing[0])

    def test_password_is_encrypted_at_rest(self):
        self.create(password="plaintext-secret")
        with sqlite3.connect(os.environ["VAULT_DB"]) as connection:
            stored = connection.execute("SELECT password FROM secrets").fetchone()[0]
        self.assertNotEqual(stored, "plaintext-secret")
        self.assertNotIn("plaintext-secret", stored)

    def test_reveal_returns_plaintext(self):
        created = self.create(password="multi word pass").get_json()
        response = self.client.get(f"/api/secrets/{created['id']}/password")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["password"], "multi word pass")

    def test_delete_removes_entry(self):
        created = self.create().get_json()
        self.assertEqual(self.client.delete(f"/api/secrets/{created['id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/secrets").get_json(), [])

    def test_requires_all_fields(self):
        response = self.client.post("/api/secrets", json={"site": "X"})
        self.assertEqual(response.status_code, 400)

    def test_reveal_missing_entry(self):
        self.assertEqual(self.client.get("/api/secrets/999/password").status_code, 404)


if __name__ == "__main__":
    unittest.main()