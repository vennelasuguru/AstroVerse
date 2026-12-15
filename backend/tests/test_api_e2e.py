import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Point DATABASE_PATH to a temporary SQLite file before importing app modules
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
# Tests must use the temporary SQLite database even when backend/.env has a production DATABASE_URL.
os.environ["DATABASE_URL"] = ""
os.environ["DATABASE_PATH"] = _tmp.name

from fastapi.testclient import TestClient  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402


def run_tests():
    with TestClient(app) as client:
        # 1. Health & Public metadata
        r = client.get("/api/health")
        assert r.status_code == 200, r.text
        assert r.json()["ephemeris"] == "ready"

        r = client.get("/api/horoscope/signs")
        assert r.status_code == 200
        assert len(r.json()["signs"]) == 12

        for period in ("daily", "weekly", "monthly"):
            r = client.get(f"/api/horoscope/aries?period={period}")
            assert r.status_code == 200, r.text
            assert r.json()["period"] == period

        r = client.get("/api/services")
        assert r.status_code == 200
        services = r.json()["services"]
        assert len(services) == 6
        assert all(s["price_rupees"] == 0 and s["price_label"] == "FREE" for s in services)

        r = client.get("/api/astrologers")
        assert r.status_code == 200
        astrologers = r.json()["astrologers"]
        assert len(astrologers) >= 1

        r = client.get("/api/testimonials")
        assert r.status_code == 200
        assert len(r.json()["testimonials"]) >= 1

        r = client.get("/api/locations?q=Mumbai")
        assert r.status_code == 200
        assert len(r.json()["locations"]) == 1

        # 1b. Live Sky Snapshot
        r = client.get("/api/sky/today")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "calculated"
        assert len(r.json()["planets"]) == 7

        # 2. Numerology, Sun Compatibility & Ashtakoota Kundli Matching
        r = client.post("/api/numerology", json={"birth_date": "1998-05-14"})
        assert r.status_code == 200
        assert r.json()["life_path"] == 1

        r = client.post(
            "/api/compatibility",
            json={
                "birth_date_a": "1996-03-25",
                "birth_date_b": "1997-11-12",
                "name_a": "Aarav",
                "name_b": "Meera",
            },
        )
        assert r.status_code == 200
        assert r.json()["status"] == "calculated"

        r = client.post(
            "/api/compatibility/kundli",
            json={
                "person_a": {"birth_date": "1996-03-25", "birth_time": "08:15", "location_name": "Mumbai", "label": "Aarav"},
                "person_b": {"birth_date": "1997-11-12", "birth_time": "14:40", "location_name": "New Delhi", "label": "Meera"},
            },
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "calculated"
        assert r.json()["max_score"] == 36
        assert len(r.json()["kootas"]) == 8

        # 3. User Registration, Login, Profile Update
        r = client.post(
            "/api/auth/register",
            json={"name": "Test User", "email": "testuser@example.com", "password": "Password123!"},
        )
        assert r.status_code == 200, r.text
        user_token = r.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}

        r = client.post(
            "/api/auth/login",
            json={"email": "testuser@example.com", "password": "Password123!"},
        )
        assert r.status_code == 200

        r = client.patch(
            "/api/me",
            headers=user_headers,
            json={"name": "Updated User", "phone": "+91 98765 43210"},
        )
        assert r.status_code == 200
        assert r.json()["name"] == "Updated User"

        # 4. Kundli & Tropical Chart generation + persistence
        r = client.post(
            "/api/chart",
            headers=user_headers,
            json={
                "birth_date": "1998-05-14",
                "birth_time": "09:30",
                "location_name": "Mumbai",
                "label": "My Birth Chart",
                "save": True,
            },
        )
        assert r.status_code == 200, r.text
        chart_data = r.json()
        assert chart_data["chart"]["status"] == "calculated"
        assert len(chart_data["chart"]["planets"]) == 10
        assert chart_data["chart"]["vedic"]["lagna"]["sign"] == "Gemini"
        assert chart_data["chart"]["vedic"]["rashi"]["nakshatra"] == "Jyeshtha"
        assert len(chart_data["chart"]["vedic"]["mahadasha"]) == 9
        assert len(chart_data["chart"]["vedic"]["mahadasha"][0]["antardasha"]) >= 1
        assert chart_data["chart"]["vedic"]["current_dasha"] is not None
        assert len(chart_data["chart"]["vedic"]["navamsa_houses"]) == 12
        assert len(chart_data["chart"]["aspects"]) >= 1
        assert chart_data["saved_profile"] is not None
        assert chart_data["saved_report"] is not None
        profile_id = chart_data["saved_profile"]["id"]
        report_id = chart_data["saved_report"]["id"]

        # 4b. Geocoding & Historical Timezone + Uninvented failure test
        r = client.post(
            "/api/locations/geocode",
            json={
                "country": "India",
                "state": "Telangana",
                "district": "Hyderabad",
                "city": "Hyderabad",
                "area": "Banjara Hills",
                "birth_date": "1943-08-15",
                "birth_time": "10:15:30",
            },
        )
        assert r.status_code == 200, r.text
        geo = r.json()
        assert geo["resolved"] is True
        assert geo["timezone"] == "Asia/Kolkata"
        assert abs(geo["latitude"] - 17.417) < 0.05

        r = client.post(
            "/api/locations/geocode",
            json={
                "country": "XyzNonExistentCountry999",
                "state": "NoSuchState999",
                "city": "ZzzFakeCity999",
                "area": "NoArea999",
            },
        )
        assert r.status_code == 422

        # 4c. Personal Horoscope & 2027 Individual Predictions (must differ across distinct charts)
        r = client.post("/api/personal-horoscope", headers=user_headers, json={"birth_profile_id": profile_id})
        assert r.status_code == 200, r.text
        ph = r.json()
        assert ph["status"] == "calculated"
        assert len(ph["sections"]) == 9

        r = client.post("/api/predictions/2027", headers=user_headers, json={"birth_profile_id": profile_id})
        assert r.status_code == 200, r.text
        p27_a = r.json()
        assert p27_a["status"] == "calculated"
        assert len(p27_a["categories"]) == 8
        assert len(p27_a["monthly_predictions"]) == 12

        r = client.post(
            "/api/predictions/2027",
            json={
                "birth": {
                    "full_name": "Second Person",
                    "birth_date": "1991-11-22",
                    "birth_time": "22:45",
                    "location_name": "London",
                }
            },
        )
        assert r.status_code == 200, r.text
        p27_b = r.json()
        assert p27_b["overview_2027"] != p27_a["overview_2027"]
        assert p27_b["monthly_predictions"][0]["summary"] != p27_a["monthly_predictions"][0]["summary"]

        # 4d. 2027 General Rashi Predictions (all 12 Rashis, 12 months each)
        r = client.get("/api/rashi-predictions/2027")
        assert r.status_code == 200, r.text
        rashis = r.json()["rashis"]
        assert len(rashis) == 12
        assert all(len(item["monthly_predictions"]) == 12 for item in rashis)

        # 4e. AI Astrology Chat (with calculated chart & without chart guard)
        r = client.post(
            "/api/ai-chat",
            headers=user_headers,
            json={"question": "What is my Lagna, Rashi, Nakshatra, Dasha, and 2027 Saturn transit?", "birth_profile_id": profile_id},
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "answered"
        assert "Gemini" in r.json()["answer"] or "Mithuna" in r.json()["answer"]
        assert "Jyeshtha" in r.json()["answer"]

        with TestClient(app) as anon_client:
            r_no_chart = anon_client.post("/api/ai-chat", json={"question": "What is my Lagna?"})
            assert r_no_chart.status_code == 200
            assert r_no_chart.json()["status"] == "chart_required"

        # Edit Birth Profile
        r = client.patch(
            f"/api/me/birth-profiles/{profile_id}",
            headers=user_headers,
            json={
                "birth_date": "1998-05-14",
                "birth_time": "10:00",
                "location_name": "Pune",
                "label": "Updated Birth Chart",
            },
        )
        assert r.status_code == 200, r.text
        assert r.json()["label"] == "Updated Birth Chart"
        assert "Pune" in r.json()["location_name"]

        # Submit client testimonial & change password
        r = client.post(
            "/api/testimonials",
            headers=user_headers,
            json={
                "service_label": "Kundli reading",
                "quote": "Detailed Vedic and Western insights helped me reflect clearly.",
            },
        )
        assert r.status_code == 200, r.text
        review_id = r.json()["id"]
        assert r.json()["published"] is False

        r = client.patch(
            "/api/me/password",
            headers=user_headers,
            json={"current_password": "Password123!", "new_password": "NewPassword456!"},
        )
        assert r.status_code == 200
        assert client.post("/api/auth/login", json={"email": "testuser@example.com", "password": "Password123!"}).status_code == 401
        assert client.post("/api/auth/login", json={"email": "testuser@example.com", "password": "NewPassword456!"}).status_code == 200

        r = client.get("/api/me/birth-profiles", headers=user_headers)
        assert r.status_code == 200
        assert len(r.json()["profiles"]) == 1

        r = client.get("/api/me/charts", headers=user_headers)
        assert r.status_code == 200
        assert len(r.json()["reports"]) == 1

        r = client.get(f"/api/me/charts/{report_id}", headers=user_headers)
        assert r.status_code == 200
        assert "payload" in r.json()

        # 5. Booking workflow: slots, create, duplicate conflict, reschedule, cancel
        target_day = date.today() + timedelta(days=2)
        if target_day.weekday() == 6:
            target_day += timedelta(days=1)
        r = client.get(f"/api/slots?on={target_day.isoformat()}")
        assert r.status_code == 200
        slots = r.json()["slots"]
        assert len(slots) >= 2

        r = client.post(
            "/api/bookings",
            headers=user_headers,
            json={
                "service_id": services[0]["id"],
                "starts_at": slots[0]["starts_at"],
                "astrologer_id": astrologers[0]["id"],
                "birth_profile_id": profile_id,
                "notes": "Focus on career and Kundli overview.",
            },
        )
        assert r.status_code == 200, r.text
        booking_id = r.json()["id"]
        assert r.json()["status"] == "pending"

        # Duplicate slot booking should return 409
        r = client.post(
            "/api/bookings",
            headers=user_headers,
            json={"service_id": services[0]["id"], "starts_at": slots[0]["starts_at"]},
        )
        assert r.status_code == 409

        # Reschedule to second slot
        r = client.patch(
            f"/api/bookings/{booking_id}/reschedule",
            headers=user_headers,
            json={"starts_at": slots[1]["starts_at"]},
        )
        assert r.status_code == 200, r.text
        assert r.json()["starts_at"] == slots[1]["starts_at"]

        # 6. Admin workflow
        r = client.post(
            "/api/auth/login",
            json={"email": settings.admin_email, "password": settings.admin_password},
        )
        assert r.status_code == 200, r.text
        admin_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

        # Non-admin denied on admin route
        r = client.get("/api/admin/stats", headers=user_headers)
        assert r.status_code == 403

        r = client.get("/api/admin/stats", headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["total_bookings"] == 1

        # Confirm booking as admin
        r = client.patch(
            f"/api/admin/bookings/{booking_id}",
            headers=admin_headers,
            json={"status": "confirmed"},
        )
        assert r.status_code == 200
        assert r.json()["status"] == "confirmed"

        # Cancel booking as user
        r = client.patch(f"/api/bookings/{booking_id}/cancel", headers=user_headers)
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"

        # Admin service creation & testimonial publish moderation
        r = client.post(
            "/api/admin/services",
            headers=admin_headers,
            json={
                "name": "Solar Return Review",
                "slug": "solar-return-review",
                "summary": "Annual birthday chart review for the year ahead.",
                "description": "A focused 45-minute conversation exploring your upcoming solar return themes.",
                "duration_minutes": 45,
                "price_rupees": 1400,
                "tool": "birth-chart",
                "active": True,
            },
        )
        assert r.status_code == 200, r.text

        r = client.patch(
            f"/api/admin/testimonials/{review_id}",
            headers=admin_headers,
            json={"published": True},
        )
        assert r.status_code == 200
        assert r.json()["published"] is True

        # Cleanup user chart report and profile
        assert client.delete(f"/api/me/charts/{report_id}", headers=user_headers).status_code == 200
        assert client.delete(f"/api/me/birth-profiles/{profile_id}", headers=user_headers).status_code == 200

    print("ALL E2E API TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    try:
        run_tests()
    finally:
        try:
            Path(_tmp.name).unlink(missing_ok=True)
        except OSError:
            pass
