"""Auditable quality checks for the 12 x 12 DE421 Rashi forecast set.

Run with: python tests/test_rashi_predictions_2027_quality.py
The runner writes a Markdown summary beside this test file.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.astronomy import _sidereal_transit_sign, _sign_parts, compute_2027_transits, load_ephemeris, sidereal_snapshot_at
from app.predictions import RASHI_META, _transit_house, generate_rashi_2027_predictions
from fastapi import Response
from app.routes import rashi_predictions_2027_all, rashi_predictions_2027_one


def _normalize(text):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


def _similarity(left, right):
    return SequenceMatcher(None, _normalize(left).split(), _normalize(right).split()).ratio()


class RashiPredictions2027QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.forecast = generate_rashi_2027_predictions()
        cls.transits = compute_2027_transits()
        cls.rows = [
            (rashi["rashi"]["slug"], month["month"], month)
            for rashi in cls.forecast.get("rashis", [])
            for month in rashi.get("monthly_predictions", [])
        ]
        cls.prediction_texts = [month["prediction"] for _, _, month in cls.rows]

    def test_complete_144_monthly_readings_and_categories(self):
        self.assertEqual(self.forecast["status"], "calculated")
        self.assertEqual(len(self.forecast["rashis"]), 12)
        expected = {(meta["slug"], month) for meta in RASHI_META for month in range(1, 13)}
        actual = {(slug, month) for slug, month, _ in self.rows}
        self.assertEqual(len(actual), 144)
        self.assertEqual(actual, expected)
        for rashi in self.forecast["rashis"]:
            self.assertEqual(set(rashi["categories"]), {"career", "business", "finance", "love", "marriage", "family", "health", "education"})
            for category in rashi["categories"]:
                self.assertTrue(rashi["categories"][category].strip())
        for category in self.forecast["rashis"][0]["categories"]:
            self.assertEqual(len({r["categories"][category] for r in self.forecast["rashis"]}), 12)

    def test_slug_lookup_returns_only_requested_rashi(self):
        selected = generate_rashi_2027_predictions("karka")
        self.assertEqual(selected["status"], "calculated")
        self.assertEqual(selected["rashis"]["rashi"]["slug"], "karka")
        self.assertEqual(len(selected["rashis"]["monthly_predictions"]), 12)

    def test_public_api_mapping_and_no_store_headers(self):
        response = Response()
        payload = rashi_predictions_2027_all(response)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(len(payload["rashis"]), 12)
        single_response = Response()
        one = rashi_predictions_2027_one("mesha", single_response)
        self.assertEqual(single_response.headers["Cache-Control"], "no-store")
        self.assertEqual(one["rashis"]["rashi"]["slug"], "mesha")

    def test_sign_rounding_does_not_move_a_body_early(self):
        self.assertEqual(_sign_parts(149.9999)["sign_index"], 4)
        self.assertEqual(_sign_parts(150.0)["sign_index"], 5)

    def test_no_exact_duplicate_monthly_paragraphs_or_sentences(self):
        paragraphs = [text for _, _, month in self.rows for text in (month["prediction"], month["advice"])]
        paragraph_keys = [_normalize(text) for text in paragraphs]
        duplicates = [text for text, count in Counter(paragraph_keys).items() if count > 1]
        self.assertEqual(duplicates, [])

        sentence_keys = []
        for paragraph in paragraphs:
            sentence_keys.extend(_normalize(part) for part in re.findall(r"[^.!?]+[.!?]?", paragraph) if _normalize(part))
        sentence_counts = Counter(sentence_keys)
        duplicate_sentences = [text for text, count in sentence_counts.items() if count > 1]
        self.assertEqual(duplicate_sentences, [])

    def test_similarity_report_flags_every_pair_over_80_percent(self):
        scored = []
        for left_idx, right_idx in combinations(range(len(self.rows)), 2):
            score = _similarity(self.prediction_texts[left_idx], self.prediction_texts[right_idx])
            if score > 0.80:
                scored.append((score, left_idx, right_idx))
        report = self._write_report(scored)
        self.assertEqual(scored, [], f"Highly similar monthly predictions (>80%) found. Report: {report}")

    def test_monthly_houses_match_de421_signs_and_whole_sign_mapping(self):
        self.assertEqual(self.transits["ephemeris"], "JPL DE421")
        self.assertEqual(self.transits["ayanamsa_system"], "Lahiri (Chitra Paksha)")
        by_slug = {r["rashi"]["slug"]: r for r in self.forecast["rashis"]}
        for meta in RASHI_META:
            row = by_slug[meta["slug"]]
            base_sign = meta["number"] - 1
            for month in row["monthly_predictions"]:
                transit_month = self.transits["months"][month["month"] - 1]
                expected_dt = datetime(2027, month["month"], 15, 12, tzinfo=timezone.utc)
                self.assertEqual(month["reference_utc"], expected_dt.isoformat())
                self.assertEqual(transit_month["reference_utc"], month["reference_utc"])
                self.assertEqual(transit_month["ayanamsa"], transit_month["ayanamsa"])
                for planet in ("Sun", "Mars", "Mercury", "Venus", "Jupiter", "Saturn", "Rahu", "Ketu"):
                    sign_idx = transit_month["planets"][planet]["sign_index"]
                    expected_house = ((sign_idx - base_sign) % 12) + 1
                    self.assertEqual(_transit_house(sign_idx, base_sign), expected_house)
                rahu = transit_month["planets"]["Rahu"]["sign_index"]
                ketu = transit_month["planets"]["Ketu"]["sign_index"]
                self.assertEqual(ketu, (rahu + 6) % 12)
        for transit_month in self.transits["months"]:
            sampled_at = datetime.fromisoformat(transit_month["reference_utc"])
            recomputed = sidereal_snapshot_at(sampled_at)
            self.assertEqual(recomputed["ayanamsa"], transit_month["ayanamsa"])
            self.assertEqual(
                {planet["name"]: planet["sign_index"] for planet in recomputed["planets"]},
                {planet["name"]: planet["sign_index"] for planet in transit_month["planets"].values()},
            )

    def test_ingress_timestamps_are_on_the_sign_boundary(self):
        eph, ts, error = load_ephemeris()
        self.assertIsNone(error)
        for event in self.transits["ingresses"]:
            instant = datetime.fromisoformat(event["at_utc"].replace("Z", "+00:00"))
            self.assertEqual(_sidereal_transit_sign(instant - timedelta(seconds=2), event["planet"], eph, ts), event["from_sign_index"])
            self.assertEqual(_sidereal_transit_sign(instant + timedelta(seconds=2), event["planet"], eph, ts), event["to_sign_index"])

    def test_cached_data_isolated_from_caller_mutation(self):
        cached = compute_2027_transits()
        original = cached["months"][0]["planets"]["Jupiter"]["sign_index"]
        cached["months"][0]["planets"]["Jupiter"]["sign_index"] = (original + 1) % 12
        fresh = compute_2027_transits()
        self.assertEqual(fresh["months"][0]["planets"]["Jupiter"]["sign_index"], original)

    def _write_report(self, similar_pairs):
        expected = {(meta["slug"], month) for meta in RASHI_META for month in range(1, 13)}
        actual = {(slug, month) for slug, month, _ in self.rows}
        paragraphs = [
            _normalize(text)
            for _, _, month in self.rows
            for text in (month["prediction"], month["advice"])
        ]
        duplicates = [text for text, count in Counter(paragraphs).items() if count > 1]
        sentences = [
            _normalize(sentence)
            for paragraph in paragraphs
            for sentence in re.findall(r"[^.!?]+[.!?]?", paragraph)
            if _normalize(sentence)
        ]
        duplicate_sentences = [text for text, count in Counter(sentences).items() if count > 1]
        lines = [
            "# AstroVerse 2027 Rashi Prediction Quality Report",
            "",
            f"- Monthly predictions expected: {len(expected)}",
            f"- Monthly predictions generated: {len(actual)}",
            f"- Missing Rashi/month pairs: {len(expected - actual)}",
            f"- Duplicate monthly prediction/advice paragraphs: {len(duplicates)}",
            f"- Duplicate sentences: {len(duplicate_sentences)}",
            f"- Pairs over 80% text similarity: {len(similar_pairs)}",
            f"- Ephemeris: {self.transits.get('ephemeris')}",
            f"- Ayanamsa: {self.transits.get('ayanamsa_system')}",
            "- House system: whole-sign houses from Moon Rashi",
            "- Reference sample: 15th day of each month at 12:00 UTC; ingress times bisected to nearest second.",
            f"- Exact sign ingress events: {len(self.transits.get('ingresses', []))}",
            f"- Node model: {self.forecast.get('node_model')}",
            "",
            "## Similarity flags",
        ]
        if similar_pairs:
            for score, left_idx, right_idx in similar_pairs:
                left = self.rows[left_idx]
                right = self.rows[right_idx]
                lines.append(f"- {score:.1%}: {left[0]} {left[1]} vs {right[0]} {right[1]}")
        else:
            lines.append("- None.")
        path = Path(__file__).resolve().parent / "reports" / "rashi_predictions_2027_quality.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RashiPredictions2027QualityTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
