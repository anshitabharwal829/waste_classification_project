"""End-to-end API tests against the real model. Run: python -m unittest discover tests"""
import io
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app import db
from app.main import app

ROOT = Path(__file__).resolve().parent.parent


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.original_db = db.DB_PATH
        db.DB_PATH = Path(cls.tmp.name) / "test.db"  # never touch real history
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        db.DB_PATH = cls.original_db
        cls.tmp.cleanup()

    def upload(self, data, name="item.jpg"):
        return self.client.post("/api/classify", files={"file": (name, data, "image/jpeg")})

    def test_full_flow(self):
        response = self.upload((ROOT / "R_10001.jpg").read_bytes(), "=curtain.jpg")
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["category"], "textile")
        self.assertAlmostEqual(sum(s["score"] for s in result["scores"]), 1.0, places=4)

        item = f"/api/history/{result['id']}"
        self.assertEqual(self.client.get(f"{item}/image").headers["content-type"], "image/jpeg")
        self.assertEqual(self.client.post(f"{item}/feedback", json={"category": "paper"}).status_code, 200)
        self.assertEqual(self.client.post(f"{item}/feedback", json={"category": "nope"}).status_code, 422)
        self.assertEqual(self.client.get("/api/history").json()[0]["correction"], "paper")
        self.assertIn("'=curtain.jpg", self.client.get("/api/export.csv").text)
        self.assertEqual(self.client.delete(item).status_code, 200)
        self.assertEqual(self.client.delete(item).status_code, 404)

    def test_transparent_png(self):
        buffer = io.BytesIO()
        Image.new("RGBA", (10, 600), (0, 0, 0, 0)).save(buffer, "PNG")
        self.assertEqual(self.upload(buffer.getvalue(), "t.png").status_code, 200)

    def test_rejects_bad_input(self):
        self.assertEqual(self.upload(b"not an image").status_code, 400)
        self.assertEqual(self.upload(b"0" * (10 * 1024 * 1024 + 1)).status_code, 413)

    def test_pages(self):
        self.assertIn("EcoSort", self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)


if __name__ == "__main__":
    unittest.main()
