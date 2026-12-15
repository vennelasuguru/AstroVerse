"""Verification suite for Personalized Horoscope across 4+ distinct users, auth isolation, and missing profiles."""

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
from app.main import app  # noqa: E402


TEST_USERS = [
    {
        "name": "Aarav Kulkarni",
        "email": "aarav.k@example.com",
        "password": "Password123!",
        "gender": "Male",
        "birth_date": "1994-03-18",
        "birth_time": "06:15",
        "location_name": "Mumbai",
    },
    {
        "name": "Meera Nair",
        "email": "meera.n@example.com",
        "password": "Password123!",
        "gender": "Female",
        "birth_date": "1998-08-27",
        "birth_time": "14:42",
        "location_name": "London",
    },
    {
        "name": "Rohan Verma",
        "email": "rohan.v@example.com",
        "password": "Password123!",
        "gender": "Non-binary",
        "birth_date": "1989-12-05",
        "birth_time": "21:10",
        "location_name": "New York",
    },
    {
        "name": "Kavya Reddy",
        "email": "kavya.r@example.com",
        "password": "Password123!",
        "gender": None,
        "birth_date": "2001-06-11",
        "birth_time": "02:15",
        "location_name": "Hyderabad",
    },
]


def run_personal_horoscope_tests():
    with TestClient(app) as client:
        # 1. Unauthenticated access must be rejected
        assert client.get("/api/personal-horoscope").status_code == 401
        assert client.post("/api/personal-horoscope", json={}).status_code == 401

        user_tokens = []
        profile_ids = []
        horoscopes = []

        # 2. Register 4 distinct users; verify missing-profile state BEFORE adding birth details
        for idx, spec in enumerate(TEST_USERS):
            reg = client.post(
                "/api/auth/register",
                json={"name": spec["name"], "email": spec["email"], "password": spec["password"]},
            )
            assert reg.status_code == 200, reg.text
            token = reg.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            user_tokens.append(headers)

            # Before completing profile -> must NOT generate fake/default horoscope
            missing_get = client.get("/api/personal-horoscope", headers=headers)
            assert missing_get.status_code == 200, missing_get.text
            mg_json = missing_get.json()
            assert mg_json["status"] == "chart_required"
            assert mg_json["profile_complete"] is False
            assert "complete your profile" in mg_json["reason"].lower()

            missing_post = client.post("/api/personal-horoscope", headers=headers, json={})
            assert missing_post.status_code == 200
            assert missing_post.json()["status"] == "chart_required"

            # Save user's birth profile (tests both /api/me/birth-profiles and save=True via /api/personal-horoscope)
            if idx == 3:
                ph_save = client.post(
                    "/api/personal-horoscope",
                    headers=headers,
                    json={
                        "birth": {
                            "full_name": spec["name"],
                            "gender": spec["gender"],
                            "birth_date": spec["birth_date"],
                            "birth_time": spec["birth_time"],
                            "location_name": spec["location_name"],
                            "save": True,
                        }
                    },
                )
                assert ph_save.status_code == 200, ph_save.text
                assert ph_save.json()["saved_profile"] is not None
                profile_ids.append(ph_save.json()["saved_profile"]["id"])
            else:
                prof = client.post(
                    "/api/me/birth-profiles",
                    headers=headers,
                    json={
                        "full_name": spec["name"],
                        "label": spec["name"],
                        "gender": spec["gender"],
                        "birth_date": spec["birth_date"],
                        "birth_time": spec["birth_time"],
                        "location_name": spec["location_name"],
                    },
                )
                assert prof.status_code == 200, prof.text
                profile_ids.append(prof.json()["id"])

            # Fetch personalized horoscope via GET and refresh via POST
            r_get = client.get("/api/personal-horoscope", headers=headers)
            assert r_get.status_code == 200, r_get.text
            assert "no-store" in r_get.headers.get("cache-control", "")
            r_refresh = client.post(
                "/api/personal-horoscope",
                headers=headers,
                json={"birth_profile_id": profile_ids[-1], "refresh": True},
            )
            assert r_refresh.status_code == 200, r_refresh.text
            ph = r_refresh.json()
            assert ph["status"] == "calculated"
            assert ph["profile_complete"] is True

            # Verify required profile summary fields
            ps = ph["profile_summary"]
            assert ps["full_name"] == spec["name"]
            assert ps["birth_date"] == spec["birth_date"]
            assert ps["birth_time"] == spec["birth_time"]
            assert spec["location_name"] in ps["location_name"]
            assert ps["gender"] == spec["gender"]
            assert ps["lagna"]
            assert ps["rashi"]
            assert ps["nakshatra"] and "Pada" in ps["nakshatra"]
            assert ps["ayanamsa"] and "Lahiri" in ps["ayanamsa"]
            assert ps["current_dasha"]["mahadasha"]
            assert ps["tara_bala"]["name"]
            assert ps["chandra_bala"]["house_from_moon"] in range(1, 13)

            # Verify current planetary positions & natal positions (9 Navagrahas)
            assert len(ph["current_planetary_positions"]) == 9
            assert len(ph["natal_planetary_positions"]) == 9
            for p in ph["current_planetary_positions"]:
                assert p["house_from_lagna"] in range(1, 13)
                assert p["house_from_moon"] in range(1, 13)

            # Verify favorable timing & planetary influences
            fav = ph["favorable_influences"]
            assert len(fav["windows"]) >= 1
            assert fav["vara_lord"]

            # Verify all required insight sections exist
            sec_keys = {s["key"]: s for s in ph["sections"]}
            for required_key in (
                "daily_horoscope",
                "career_finance",
                "love_relationships",
                "health_wellbeing",
                "favorable_timing",
            ):
                assert required_key in sec_keys, f"Missing {required_key}"
                assert len(sec_keys[required_key]["prediction"]) > 40

            horoscopes.append(ph)

        # 3. Verify cross-user isolation: User 0 cannot access User 1's birth_profile_id
        cross_get = client.get(f"/api/personal-horoscope?birth_profile_id={profile_ids[1]}", headers=user_tokens[0])
        assert cross_get.status_code == 404
        cross_post = client.post(
            "/api/personal-horoscope",
            headers=user_tokens[0],
            json={"birth_profile_id": profile_ids[1]},
        )
        assert cross_post.status_code == 404

        # 4. Verify all 4 users receive genuinely distinct personalized horoscopes
        lagnas = {h["profile_summary"]["lagna"] for h in horoscopes}
        rashis = {h["profile_summary"]["rashi"] for h in horoscopes}
        nakshatras = {h["profile_summary"]["nakshatra"] for h in horoscopes}
        daily_texts = {
            next(s["prediction"] for s in h["sections"] if s["key"] == "daily_horoscope")
            for h in horoscopes
        }
        career_texts = {
            next(s["prediction"] for s in h["sections"] if s["key"] == "career_finance")
            for h in horoscopes
        }
        love_texts = {
            next(s["prediction"] for s in h["sections"] if s["key"] == "love_relationships")
            for h in horoscopes
        }
        health_texts = {
            next(s["prediction"] for s in h["sections"] if s["key"] == "health_wellbeing")
            for h in horoscopes
        }
        favorable_texts = {
            next(s["prediction"] for s in h["sections"] if s["key"] == "favorable_timing")
            for h in horoscopes
        }

        assert len(lagnas) == 4, f"Expected 4 distinct Lagnas, got {lagnas}"
        assert len(rashis) == 4, f"Expected 4 distinct Rashis, got {rashis}"
        assert len(nakshatras) == 4, f"Expected 4 distinct Nakshatras, got {nakshatras}"
        assert len(daily_texts) == 4
        assert len(career_texts) == 4
        assert len(love_texts) == 4
        assert len(health_texts) == 4
        assert len(favorable_texts) == 4

        print("4-USER PERSONAL HOROSCOPE SUMMARY:")
        for h in horoscopes:
            ps = h["profile_summary"]
            print(
                f"  - {ps['full_name']} ({ps['gender'] or 'N/A'}) | {ps['birth_date']} {ps['birth_time']} {ps['location_name']} "
                f"=> Lagna: {ps['lagna']} | Rashi: {ps['rashi']} | {ps['nakshatra']} | "
                f"Dasha: {ps['current_dasha']['mahadasha']}-{ps['current_dasha']['antardasha']} | "
                f"Tara: {ps['tara_bala']['name']}"
            )
        print("ALL PERSONAL HOROSCOPE MULTI-USER TESTS PASSED!")


if __name__ == "__main__":
    try:
        run_personal_horoscope_tests()
    finally:
        try:
            Path(_tmp.name).unlink(missing_ok=True)
        except OSError:
            pass
