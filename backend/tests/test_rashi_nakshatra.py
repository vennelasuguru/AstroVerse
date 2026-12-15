"""Comprehensive test suite for Vedic Rashi & Nakshatra Calculation System.

Covers all 12 Nama Rashis, 12 Rashi boundaries, 27 Nakshatras, 108 Padas,
split Nakshatras, Swiss Ephemeris reference checks, international cities,
historical timezones, DST gaps/folds, leap years, validation errors,
ambiguous pronunciation, database persistence, and absence of Nama Nakshatra.
"""

import os
import sys
import tempfile
from datetime import date, time
from pathlib import Path

import swisseph as swe

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
# Tests must use the temporary SQLite database even when backend/.env has a production DATABASE_URL.
os.environ["DATABASE_URL"] = ""
os.environ["DATABASE_PATH"] = _tmp.name

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.vedic_rashi_nakshatra import (  # noqa: E402
    NAK_SPAN,
    NAKSHATRA_DB,
    PADA_DB,
    PADA_SPAN,
    RASHI_DB,
    calculate_birth_rashi_nakshatra,
    calculate_nama_rashi,
    local_to_utc_validated,
    nakshatra_rashi_from_sidereal_lon,
)


def test_12_rashis_and_nama_rashi_mappings():
    assert len(RASHI_DB) == 12
    samples = [
        ("Aarav", "English", None, "Mesha", "Aries"),
        ("Wani", "English", None, "Vrishabha", "Taurus"),
        ("Kartik", "English", None, "Mithuna", "Gemini"),
        ("దీపిక", "Telugu", None, "Karka", "Cancer"),
        ("Manoj", "English", None, "Simha", "Leo"),
        ("Priya", "English", None, "Kanya", "Virgo"),
        ("Rahul", "English", None, "Tula", "Libra"),
        ("Nikhil", "English", None, "Vrishchika", "Scorpio"),
        ("Farhan", "English", None, "Dhanu", "Sagittarius"),
        ("Janaki", "English", None, "Makara", "Capricorn"),
        ("Surya", "English", None, "Kumbha", "Aquarius"),
        ("Chandana", "English", None, "Meena", "Pisces"),
    ]
    for name, lang, manual, exp_sanskrit, exp_english in samples:
        res = calculate_nama_rashi(name, lang, manual_syllable=manual)
        assert res["nama_rashi"] == exp_sanskrit, f"{name} -> {res}"
        assert res["english_sign"] == exp_english
        assert "nama_nakshatra" not in res

    # Hard vs Soft D & T in Telugu and Hindi
    assert calculate_nama_rashi("దీపిక", "Telugu")["nama_rashi"] == "Karka"
    assert calculate_nama_rashi("డోలి", "Telugu")["nama_rashi"] == "Meena"
    assert calculate_nama_rashi("तरुण", "Hindi")["nama_rashi"] == "Tula"
    assert calculate_nama_rashi("टिकू", "Hindi")["nama_rashi"] == "Simha"

    # Ambiguous English D/T + manual override + ignore initials/surnames
    amb = calculate_nama_rashi("K. Divya Sharma", "English")
    assert amb["first_name"] == "Divya"
    assert amb["is_ambiguous"] is True
    assert len(amb["pronunciation_options"]) == 2
    overridden = calculate_nama_rashi("Divya", "English", manual_syllable="di_hard")
    assert overridden["nama_rashi"] == "Meena"
    assert overridden["manual_confirmation_used"] is True


def test_all_12_rashi_27_nakshatra_108_pada_boundaries():
    assert len(NAKSHATRA_DB) == 27
    assert len(PADA_DB) == 108

    # All 12 Rashi boundaries
    for idx, rashi in enumerate(RASHI_DB):
        low = nakshatra_rashi_from_sidereal_lon((idx * 30.0) + 0.0001)
        high = nakshatra_rashi_from_sidereal_lon(((idx + 1) * 30.0) - 0.0001)
        assert low["janma_rashi"] == rashi["sanskrit"]
        assert high["janma_rashi"] == rashi["sanskrit"]

    # Every one of 27 Nakshatras & 108 Padas + boundaries
    for idx, pada_entry in enumerate(PADA_DB):
        eps = 0.0002
        start_res = nakshatra_rashi_from_sidereal_lon(idx * PADA_SPAN + eps)
        end_res = nakshatra_rashi_from_sidereal_lon((idx + 1) * PADA_SPAN - eps)
        for res in (start_res, end_res):
            assert res["janma_nakshatra"] == pada_entry["nakshatra"]
            assert res["nakshatra_pada"] == pada_entry["pada"]
            assert res["janma_rashi"] == pada_entry["rashi"]
            assert res["pada_syllable"] == pada_entry["syllable"]

    # Every Nakshatra boundary (13°20' * k)
    for k in range(27):
        before = nakshatra_rashi_from_sidereal_lon((k * NAK_SPAN - 0.0002) % 360.0)
        after = nakshatra_rashi_from_sidereal_lon((k * NAK_SPAN + 0.0002) % 360.0)
        assert before["janma_nakshatra"] != after["janma_nakshatra"]

    # Nakshatras spanning two Rashis
    split_checks = [
        ("Krittika", 1, "Mesha", 2, "Vrishabha"),
        ("Mrigashira", 2, "Vrishabha", 3, "Mithuna"),
        ("Punarvasu", 3, "Mithuna", 4, "Karka"),
        ("Uttara Phalguni", 1, "Simha", 2, "Kanya"),
        ("Chitra", 2, "Kanya", 3, "Tula"),
        ("Vishakha", 3, "Tula", 4, "Vrishchika"),
        ("Uttara Ashadha", 1, "Dhanu", 2, "Makara"),
        ("Dhanishta", 2, "Makara", 3, "Kumbha"),
        ("Purva Bhadrapada", 3, "Kumbha", 4, "Meena"),
    ]
    for nak_name, p_a, r_a, p_b, r_b in split_checks:
        nak = next(n for n in NAKSHATRA_DB if n["name"] == nak_name)
        assert nak["spans_two_rashis"] is True
        assert nak["padas"][p_a - 1]["rashi"] == r_a
        assert nak["padas"][p_b - 1]["rashi"] == r_b


def test_timezones_dst_historical_and_swisseph_reference():
    # Historical timezone: India 1943 war time (UTC+06:30) vs 1998 (UTC+05:30)
    hist_1943 = local_to_utc_validated(date(1943, 8, 15), time(12, 0), "Asia/Kolkata")
    assert hist_1943["utc_offset"] == "+06:30"
    normal_1998 = local_to_utc_validated(date(1998, 5, 14), time(9, 30), "Asia/Kolkata")
    assert normal_1998["utc_offset"] == "+05:30"

    # DST nonexistent spring-forward time in New York (2024-03-10 02:30 skipped)
    try:
        local_to_utc_validated(date(2024, 3, 10), time(2, 30), "America/New_York")
        raise AssertionError("Expected nonexistent DST time to raise ValueError")
    except ValueError:
        pass

    # DST ambiguous fall-back time in New York (2024-11-03 01:30 occurred twice)
    fold0 = local_to_utc_validated(date(2024, 11, 3), time(1, 30), "America/New_York", dst_fold=0)
    fold1 = local_to_utc_validated(date(2024, 11, 3), time(1, 30), "America/New_York", dst_fold=1)
    assert fold0["dst_ambiguous"] is True
    assert fold0["utc_offset"] == "-04:00"
    assert fold1["utc_offset"] == "-05:00"

    # Leap year birth + international cities cross-checked against direct Swiss Ephemeris
    for city, state, country, lat, lon, tz, bdate, btime in [
        ("New York", "New York", "United States", 40.7128, -74.0060, "America/New_York", date(2024, 2, 29), time(14, 15)),
        ("London", "England", "United Kingdom", 51.5072, -0.1276, "Europe/London", date(2000, 2, 29), time(18, 45)),
        ("Tokyo", "Tokyo", "Japan", 35.6762, 139.6503, "Asia/Tokyo", date(1995, 7, 20), time(6, 5)),
        ("Sydney", "New South Wales", "Australia", -33.8688, 151.2093, "Australia/Sydney", date(2020, 1, 10), time(22, 10)),
    ]:
        res = calculate_birth_rashi_nakshatra(
            full_name="Intl Test",
            birth_date=bdate,
            birth_time=btime,
            city=city,
            state=state,
            country=country,
            latitude=lat,
            longitude=lon,
            tz_name=tz,
        )
        # Verify directly against Swiss Ephemeris reference
        utc_dt = local_to_utc_validated(bdate, btime, tz)["utc_datetime"]
        jd = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, utc_dt.hour + utc_dt.minute / 60.0, swe.GREG_CAL)
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        trop = swe.calc_ut(jd, swe.MOON, swe.FLG_MOSEPH | swe.FLG_SPEED)[0][0] % 360.0
        aya = swe.get_ayanamsa_ut(jd)
        sid = (trop - aya + 360.0) % 360.0
        assert abs(res["astronomical"]["sidereal_moon_longitude"] - sid) < 1e-4


def test_api_endpoints_and_db_persistence():
    with TestClient(app) as client:
        r = client.get("/api/rashi-nakshatra/reference")
        assert r.status_code == 200
        assert len(r.json()["rashis"]) == 12
        assert len(r.json()["nakshatras"]) == 27
        assert r.json()["total_padas"] == 108

        reg = client.post(
            "/api/auth/register",
            json={"name": "Rashi Tester", "email": "rashitest@example.com", "password": "Password123!"},
        )
        assert reg.status_code == 200
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Method A: Nama Rashi saved to DB
        r_nama = client.post(
            "/api/rashi-nakshatra/nama",
            headers=headers,
            json={"first_name": "Aarav", "language": "English", "save": True},
        )
        assert r_nama.status_code == 200, r_nama.text
        assert r_nama.json()["nama_rashi"] == "Mesha"
        assert "nama_nakshatra" not in str(r_nama.json()).lower()

        # Method B: Birth Details saved to DB
        r_birth = client.post(
            "/api/rashi-nakshatra/birth",
            headers=headers,
            json={
                "full_name": "Aarav Sharma",
                "birth_date": "1998-05-14",
                "birth_time": "09:30",
                "birth_city": "Mumbai",
                "state": "Maharashtra",
                "country": "India",
                "save": True,
            },
        )
        assert r_birth.status_code == 200, r_birth.text
        assert r_birth.json()["birth_result"]["janma_nakshatra"] == "Jyeshtha"
        assert r_birth.json()["birth_result"]["nakshatra_pada"] == 4
        assert r_birth.json()["birth_result"]["janma_rashi"] == "Vrishchika"

        # Method C: Combined saved to DB
        r_comb = client.post(
            "/api/rashi-nakshatra/combined",
            headers=headers,
            json={
                "full_name": "Aarav Sharma",
                "birth_date": "1998-05-14",
                "birth_time": "09:30",
                "birth_city": "Mumbai",
                "state": "Maharashtra",
                "country": "India",
                "language": "English",
                "save": True,
            },
        )
        assert r_comb.status_code == 200, r_comb.text
        assert r_comb.json()["comparison"]["matches"] is False
        assert r_comb.json()["nama_rashi_result"]["nama_rashi"] == "Mesha"
        assert r_comb.json()["birth_result"]["janma_rashi"] == "Vrishchika"
        assert "nama_nakshatra" not in str(r_comb.json()).lower()

        # History retrieval & individual report retrieval
        r_hist = client.get("/api/rashi-nakshatra/history", headers=headers)
        assert r_hist.status_code == 200
        reports = r_hist.json()["reports"]
        assert len(reports) == 3

        r_det = client.get(f"/api/rashi-nakshatra/history/{reports[0]['id']}", headers=headers)
        assert r_det.status_code == 200
        assert "payload" in r_det.json()

        # Validation error cases: invalid dates, leap year non-leap, invalid times, missing birth details
        assert client.post("/api/rashi-nakshatra/birth", json={"full_name": "X", "birth_date": "2023-02-29", "birth_time": "09:00", "birth_city": "Mumbai", "country": "India"}).status_code == 422
        assert client.post("/api/rashi-nakshatra/birth", json={"full_name": "X", "birth_date": "1850-01-01", "birth_time": "09:00", "birth_city": "Mumbai", "country": "India"}).status_code == 422
        assert client.post("/api/rashi-nakshatra/birth", json={"full_name": "X", "birth_date": "1998-05-14", "birth_time": "25:00", "birth_city": "Mumbai", "country": "India"}).status_code == 422
        assert client.post("/api/rashi-nakshatra/birth", json={"full_name": "X", "birth_date": "1998-05-14", "birth_city": "Mumbai", "country": "India"}).status_code == 422


if __name__ == "__main__":
    try:
        test_12_rashis_and_nama_rashi_mappings()
        test_all_12_rashi_27_nakshatra_108_pada_boundaries()
        test_timezones_dst_historical_and_swisseph_reference()
        test_api_endpoints_and_db_persistence()
        print("ALL RASHI & NAKSHATRA UNIT + API + BOUNDARY TESTS PASSED!")
    finally:
        try:
            Path(_tmp.name).unlink(missing_ok=True)
        except OSError:
            pass
