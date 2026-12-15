"""Automated authentication, HttpOnly cookie, session revocation, and route security tests."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
# Tests must use the temporary SQLite database even when backend/.env has a production DATABASE_URL.
os.environ["DATABASE_URL"] = ""
os.environ["DATABASE_PATH"] = _tmp.name

from fastapi.testclient import TestClient  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.security import SESSION_COOKIE_NAME  # noqa: E402


def run_auth_tests():
    with TestClient(app) as client:
        # 1. Protected backend APIs reject unauthenticated requests with 401
        protected_get_endpoints = [
            "/api/me",
            "/api/me/birth-profiles",
            "/api/me/charts",
            "/api/bookings",
            "/api/rashi-nakshatra/history",
            "/api/admin/stats",
            "/api/admin/users",
            "/api/admin/bookings",
            "/api/admin/services",
        ]
        for ep in protected_get_endpoints:
            r = client.get(ep)
            assert r.status_code == 401, f"Expected 401 on {ep}, got {r.status_code}"

        # 2. Register a user and verify HttpOnly SameSite cookie is set
        reg = client.post(
            "/api/auth/register",
            json={"name": "Auth Tester", "email": "authtest@example.com", "password": "Password123!"},
        )
        assert reg.status_code == 200, reg.text
        set_cookie_header = reg.headers.get("set-cookie", "")
        assert SESSION_COOKIE_NAME in set_cookie_header
        assert "HttpOnly" in set_cookie_header
        assert "SameSite=lax" in set_cookie_header.replace("SameSite=Lax", "SameSite=lax")

        # 3. Cookie persists session across requests (e.g., page refresh calling /api/me)
        me_resp = client.get("/api/me")
        assert me_resp.status_code == 200, me_resp.text
        assert me_resp.json()["email"] == "authtest@example.com"
        assert "no-store" in me_resp.headers.get("cache-control", "")

        # Save a calculation to verify persistence across logout/login
        save_resp = client.post(
            "/api/rashi-nakshatra/nama",
            json={"first_name": "Aarav", "language": "English", "save": True},
        )
        assert save_resp.status_code == 200
        assert save_resp.json()["saved_report"] is not None

        # Non-admin user gets 403 on admin endpoints
        assert client.get("/api/admin/stats").status_code == 403

        # 4. Capture token before logout to test server-side revocation
        token_before_logout = client.cookies.get(SESSION_COOKIE_NAME)
        assert token_before_logout

        # 5. Logout revokes token server-side and clears cookie
        logout_resp = client.post("/api/auth/logout")
        assert logout_resp.status_code == 200
        assert logout_resp.json()["logged_out"] is True
        assert client.get("/api/me").status_code == 401

        # Replaying the revoked token via Authorization header OR cookie must fail with 401
        assert (
            client.get("/api/me", headers={"Authorization": f"Bearer {token_before_logout}"}).status_code == 401
        )
        client.cookies.set(SESSION_COOKIE_NAME, token_before_logout)
        assert client.get("/api/me").status_code == 401
        client.cookies.clear()

        # 6. Incorrect password returns 401 with secure error message
        bad_login = client.post(
            "/api/auth/login",
            json={"email": "authtest@example.com", "password": "WrongPassword999!"},
        )
        assert bad_login.status_code == 401
        assert "incorrect" in bad_login.json()["detail"].lower()

        # 7. Login again with valid credentials -> previous user data remains intact
        good_login = client.post(
            "/api/auth/login",
            json={"email": "authtest@example.com", "password": "Password123!"},
        )
        assert good_login.status_code == 200
        hist_resp = client.get("/api/rashi-nakshatra/history")
        assert hist_resp.status_code == 200
        assert len(hist_resp.json()["reports"]) == 1

        # 8. Admin login succeeds and accesses admin stats
        client.post("/api/auth/logout")
        adm_login = client.post(
            "/api/auth/login",
            json={"email": settings.admin_email, "password": settings.admin_password},
        )
        assert adm_login.status_code == 200
        assert adm_login.json()["user"]["role"] == "admin"
        assert client.get("/api/admin/stats").status_code == 200

    print("ALL AUTHENTICATION & SESSION SECURITY TESTS PASSED!")


if __name__ == "__main__":
    try:
        run_auth_tests()
    finally:
        try:
            Path(_tmp.name).unlink(missing_ok=True)
        except OSError:
            pass
