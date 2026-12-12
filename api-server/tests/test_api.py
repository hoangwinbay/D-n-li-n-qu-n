import os
import tempfile
import time
import unittest
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

# Point DB to a temporary file before importing app
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["VORTEX_DB_PATH"] = _tmp_db.name

from app.config import settings
from app.db import init_db
from app.main import app
from app.security import compute_hmac


class VortexApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db(_tmp_db.name)
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls) -> None:
        if os.path.exists(_tmp_db.name):
            os.remove(_tmp_db.name)

    def test_status_endpoint(self) -> None:
        r = self.client.get("/api/v1/status")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["target_package"], "com.garena.game.kgvn")
        self.assertEqual(data["target_game_version"], "1.64.1.14")

    def test_two_step_get_key_and_device_binding(self) -> None:
        # 1. Init session
        r1 = self.client.post("/api/v1/key/init", json={"turnstile_token": "dev-ok"})
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        q1 = parse_qs(urlparse(d1["next_url"]).query)

        # 2. Step 1 -> Step 2
        r2 = self.client.get(
            "/api/v1/key/step",
            params={"session_id": q1["session_id"][0], "token": q1["token"][0]},
        )
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertFalse(d2["completed"])
        q2 = parse_qs(urlparse(d2["next_url"]).query)

        # 3. Step 2 -> Key issued
        r3 = self.client.get(
            "/api/v1/key/step",
            params={"session_id": q2["session_id"][0], "token": q2["token"][0]},
        )
        self.assertEqual(r3.status_code, 200)
        d3 = r3.json()
        self.assertTrue(d3["completed"])
        key = d3["key"]
        self.assertTrue(key.startswith(settings.key_prefix))

        # 4. Verify auth on Device A (binds device)
        ts = int(time.time())
        sig_a = compute_hmac(f"{key}|DEVICE-AAAA-1111|com.garena.game.kgvn:{ts}")
        ra = self.client.post(
            "/api/v1/auth/verify",
            json={
                "key": key,
                "device_id": "DEVICE-AAAA-1111",
                "device_model": "Pixel 9 Pro",
                "timestamp": ts,
                "signature": sig_a,
            },
        )
        self.assertEqual(ra.status_code, 200)
        self.assertTrue(ra.json()["runtime_config"]["features"]["maphack"])

        # 5. Verify same key on Device B -> rejected (403)
        sig_b = compute_hmac(f"{key}|DEVICE-BBBB-2222|com.garena.game.kgvn:{ts}")
        rb = self.client.post(
            "/api/v1/auth/verify",
            json={
                "key": key,
                "device_id": "DEVICE-BBBB-2222",
                "device_model": "Galaxy S25",
                "timestamp": ts,
                "signature": sig_b,
            },
        )
        self.assertEqual(rb.status_code, 403)

    def test_admin_create_and_reset_daily(self) -> None:
        r = self.client.post(
            "/api/v1/admin/keys",
            headers={"X-Admin-Token": settings.admin_token},
            json={"count": 2, "tier": "vip", "days": 30},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()["keys"]), 2)

        r_reset = self.client.post(
            "/api/v1/admin/reset-daily",
            headers={"X-Admin-Token": settings.admin_token},
        )
        self.assertEqual(r_reset.status_code, 200)


if __name__ == "__main__":
    unittest.main()
