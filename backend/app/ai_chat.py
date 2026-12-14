"""AI Astrology Chat grounded strictly in calculated Vedic & Western birth-chart data.

Never invents or pretends to know chart values that were not calculated.
Uses GEMINI_API_KEY or OPENAI_API_KEY if configured in the environment; otherwise runs
a transparent, deterministic chart-grounded Vedic reasoning engine.
"""

from datetime import date
import json
import logging
import os

import httpx

from app.astronomy import compute_2027_transits, dasha_on_date

logger = logging.getLogger("astroverse.ai_chat")


def build_chart_context(chart_data: dict, birth_meta: dict) -> dict:
    vedic = (chart_data or {}).get("vedic") or {}
    lagna = vedic.get("lagna") or {}
    rashi = vedic.get("rashi") or {}
    planets = vedic.get("planets") or []
    houses = vedic.get("houses") or []
    mahadasha = vedic.get("mahadasha") or []
    current_dasha = vedic.get("current_dasha") or (dasha_on_date(mahadasha, date.today()) if mahadasha else None)
    dasha_2027 = vedic.get("dasha_2027_mid") or (dasha_on_date(mahadasha, date(2027, 7, 1)) if mahadasha else None)

    transits_2027 = compute_2027_transits()
    transit_summary_2027 = {}
    if transits_2027.get("status") == "calculated" and lagna:
        lagna_idx = lagna["sign_index"]
        jul_planets = transits_2027["months"][6]["planets"]
        for pname in ("Jupiter", "Saturn", "Rahu", "Ketu", "Sun", "Mars", "Venus", "Mercury"):
            tp = jul_planets[pname]
            transit_summary_2027[pname] = {
                "rashi_mid_2027": tp["sidereal_sign"],
                "house_from_lagna": ((tp["sign_index"] - lagna_idx) % 12) + 1,
                "retrograde": tp["retrograde"],
            }

    return {
        "birth_details": {
            "full_name": birth_meta.get("full_name") or birth_meta.get("label") or "User",
            "birth_date": birth_meta.get("birth_date"),
            "birth_time": birth_meta.get("birth_time"),
            "location_name": birth_meta.get("location_name"),
            "latitude": birth_meta.get("latitude"),
            "longitude": birth_meta.get("longitude"),
            "timezone": birth_meta.get("timezone"),
            "utc_offset_label": birth_meta.get("utc_offset_label"),
        },
        "ayanamsa": vedic.get("ayanamsa_label"),
        "lagna": {
            "sign": lagna.get("sanskrit_sign"),
            "degree": lagna.get("label"),
            "nakshatra": lagna.get("nakshatra"),
            "pada": lagna.get("pada"),
            "navamsa": lagna.get("navamsa_sign"),
        } if lagna else None,
        "rashi": {
            "sign": rashi.get("sanskrit_sign"),
            "degree": rashi.get("label"),
            "nakshatra": rashi.get("nakshatra"),
            "pada": rashi.get("pada"),
            "nakshatra_lord": rashi.get("nakshatra_lord"),
            "navamsa": rashi.get("navamsa_sign"),
        } if rashi else None,
        "planetary_placements": [
            {
                "name": p["name"],
                "vedic_name": p["vedic_name"],
                "rashi": p["sanskrit_sign"],
                "degree": f"{p['degree']}°{p['arcminute']:02d}'",
                "house": p["house"],
                "nakshatra": f"{p['nakshatra']} (Pada {p['pada']})",
                "navamsa": p["navamsa_sign"],
                "retrograde": p["retrograde"],
            }
            for p in planets
        ],
        "houses": [
            {
                "house": h["house"],
                "rashi": h["sanskrit_sign"],
                "lord": h["lord"],
                "planets": h["planets"],
            }
            for h in houses
        ],
        "current_dasha": current_dasha,
        "dasha_2027": dasha_2027,
        "transits_2027_midyear": transit_summary_2027,
    }


def _try_external_llm(question: str, history: list[dict], context: dict) -> tuple[str | None, str]:
    system_prompt = (
        "You are AstroVerse Vedic Astrology Assistant. Answer ONLY using the calculated birth chart context JSON below. "
        "Cite the exact calculated Lagna, Rashi, Nakshatra, Pada, planetary houses, Dashas, and 2027 transits. "
        "NEVER invent or guess any planetary position, house, or chart detail that is null or absent in the context. "
        "Maintain a calm, thoughtful, traditional Vedic tone.\n\n"
        f"CHART CONTEXT:\n{json.dumps(context, indent=2)}"
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            contents = []
            for msg in history[-6:]:
                role = "user" if msg.get("role") == "user" else "model"
                contents.append({"role": role, "parts": [{"text": msg.get("content", "")}]})
            contents.append({"role": "user", "parts": [{"text": question}]})
            resp = httpx.post(
                url,
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents,
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return text.strip(), "gemini-api"
        except Exception as exc:
            logger.warning("Gemini API call failed, falling back to local chart engine: %s", exc)

    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if openai_key:
        try:
            messages = [{"role": "system", "content": system_prompt}]
            for msg in history[-6:]:
                messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
            messages.append({"role": "user", "content": question})
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={"model": "gpt-4o-mini", "messages": messages, "temperature": 0.4},
                timeout=15.0,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return text.strip(), "openai-api"
        except Exception as exc:
            logger.warning("OpenAI API call failed, falling back to local chart engine: %s", exc)

    return None, "astroverse-chart-engine"


def _local_grounded_answer(question: str, context: dict) -> str:
    q = question.lower()
    bd = context["birth_details"]
    lagna = context.get("lagna")
    rashi = context.get("rashi")
    planets = {p["name"]: p for p in context.get("planetary_placements") or []}
    houses = {h["house"]: h for h in context.get("houses") or []}
    cur_dasha = context.get("current_dasha")
    d2027 = context.get("dasha_2027")
    tr27 = context.get("transits_2027_midyear") or {}

    if not lagna or not rashi:
        return (
            "Your chart has planetary longitudes, but Lagna and house cusps could not be calculated "
            "(for example, if latitude exceeds 66°). I will not guess your Lagna or houses."
        )

    lines = [
        f"Based on your calculated chart for **{bd['full_name']}** ({bd['birth_date']} at {bd['birth_time']}, "
        f"{bd['location_name']} · {bd['latitude']}°, {bd['longitude']}° · {bd['timezone']}):"
    ]
    lines.append(
        f"- **Core Identity:** Lagna is **{lagna['sign']}** ({lagna['nakshatra']} Pada {lagna['pada']}), "
        f"Janma Rashi is **{rashi['sign']}**, and Birth Nakshatra is **{rashi['nakshatra']} (Pada {rashi['pada']})**."
    )

    matched_topic = False

    if any(w in q for w in ("career", "job", "work", "profession", "promotion")):
        matched_topic = True
        h10 = houses.get(10, {})
        sat = planets.get("Saturn")
        sun = planets.get("Sun")
        sat27 = tr27.get("Saturn")
        lines.append(
            f"- **Career (10th House):** Your 10th house is **{h10.get('rashi')}** (lord **{h10.get('lord')}**), "
            f"occupied by {', '.join(h10.get('planets') or []) or 'no natal planets'}. "
            f"Sun sits in House {sun['house']} ({sun['rashi']}) and Saturn in House {sat['house']} ({sat['rashi']})."
        )
        if sat27:
            lines.append(
                f"- **2027 Career Transit:** Saturn transits **{sat27['rashi_mid_2027']}** (your **House {sat27['house_from_lagna']}**), "
                f"highlighting structured accountability and steady professional building."
            )

    if any(w in q for w in ("love", "marriage", "partner", "relationship", "spouse", "wedding")):
        matched_topic = True
        h5 = houses.get(5, {})
        h7 = houses.get(7, {})
        ven = planets.get("Venus")
        jup = planets.get("Jupiter")
        jup27 = tr27.get("Jupiter")
        lines.append(
            f"- **Love & Marriage (5th & 7th Houses):** 5th house is **{h5.get('rashi')}** (lord {h5.get('lord')}) and "
            f"7th house is **{h7.get('rashi')}** (lord {h7.get('lord')}, occupants: {', '.join(h7.get('planets') or []) or 'none'}). "
            f"Venus is in **House {ven['house']} ({ven['rashi']}, Navamsa {ven['navamsa']})** and Jupiter in **House {jup['house']} ({jup['rashi']})**."
        )
        if jup27:
            lines.append(
                f"- **2027 Partnership Outlook:** Jupiter transits your **House {jup27['house_from_lagna']} ({jup27['rashi_mid_2027']})**, "
                f"while Navamsa (D9) Lagna in **{lagna['navamsa']}** underscores harmony through mutual clarity."
            )

    if any(w in q for w in ("finance", "money", "wealth", "business", "income", "salary")):
        matched_topic = True
        h2 = houses.get(2, {})
        h11 = houses.get(11, {})
        mer = planets.get("Mercury")
        jup = planets.get("Jupiter")
        lines.append(
            f"- **Wealth & Business (2nd & 11th Houses):** 2nd house is **{h2.get('rashi')}** (lord {h2.get('lord')}) and "
            f"11th house is **{h11.get('rashi')}** (lord {h11.get('lord')}). Mercury sits in **House {mer['house']} ({mer['rashi']})** "
            f"and Jupiter in **House {jup['house']} ({jup['rashi']})**."
        )

    if any(w in q for w in ("health", "wellness", "stress", "body", "fitness")):
        matched_topic = True
        h6 = houses.get(6, {})
        lines.append(
            f"- **Health & Vitality (Lagna & 6th House):** Your Lagna lord is **{houses.get(1, {}).get('lord')}** and your 6th house is "
            f"**{h6.get('rashi')}** (occupants: {', '.join(h6.get('planets') or []) or 'none'}). "
            f"Maintaining steady daily sleep and recovery routines supports your {rashi['nakshatra']} Moon temperament."
        )

    if any(w in q for w in ("education", "study", "exam", "degree", "learning")):
        matched_topic = True
        h4 = houses.get(4, {})
        h5 = houses.get(5, {})
        mer = planets.get("Mercury")
        lines.append(
            f"- **Education (4th & 5th Houses):** 4th house **{h4.get('rashi')}** and 5th house **{h5.get('rashi')}** combine with "
            f"Mercury in **House {mer['house']} ({mer['rashi']}, {mer['nakshatra']})**, favoring structured analysis and disciplined revision."
        )

    if any(w in q for w in ("dasha", "mahadasha", "antardasha", "period", "timing")):
        matched_topic = True
        if cur_dasha:
            lines.append(
                f"- **Current Vimshottari Dasha:** **{cur_dasha['mahadasha']} Mahadasha** ({cur_dasha['mahadasha_start']} to {cur_dasha['mahadasha_end']}) "
                f"and **{cur_dasha['antardasha']} Antardasha** ({cur_dasha['antardasha_start']} to {cur_dasha['antardasha_end']})."
            )
        if d2027:
            lines.append(
                f"- **2027 Mid-Year Dasha:** **{d2027['mahadasha']}–{d2027['antardasha']}** ({d2027['antardasha_start']} to {d2027['antardasha_end']})."
            )

    if any(w in q for w in ("2027", "next year", "transit", "future")):
        matched_topic = True
        if d2027:
            lines.append(
                f"- **2027 Dasha Window:** Mid-2027 runs **{d2027['mahadasha']} Mahadasha / {d2027['antardasha']} Antardasha**."
            )
        if tr27:
            jup27 = tr27.get("Jupiter", {})
            sat27 = tr27.get("Saturn", {})
            rah27 = tr27.get("Rahu", {})
            ket27 = tr27.get("Ketu", {})
            lines.append(
                f"- **2027 Sidereal Transits from your {lagna['sign']} Lagna:** "
                f"Jupiter in **House {jup27.get('house_from_lagna')}** ({jup27.get('rashi_mid_2027')}), "
                f"Saturn in **House {sat27.get('house_from_lagna')}** ({sat27.get('rashi_mid_2027')}), "
                f"Rahu in **House {rah27.get('house_from_lagna')}**, Ketu in **House {ket27.get('house_from_lagna')}**."
            )

    # Check if user asked about a specific planet
    for pname, pdata in planets.items():
        if pname.lower() in q:
            matched_topic = True
            lines.append(
                f"- **{pdata['vedic_name']}:** Placed in **{pdata['rashi']}** at {pdata['degree']} in **House {pdata['house']}**, "
                f"Nakshatra **{pdata['nakshatra']}**, D9 Navamsa **{pdata['navamsa']}**"
                + (" (Retrograde)." if pdata["retrograde"] and pname not in ("Rahu", "Ketu") else ".")
            )

    if not matched_topic:
        if cur_dasha:
            lines.append(
                f"- **Active Timing:** Running **{cur_dasha['mahadasha']}–{cur_dasha['antardasha']}** Dasha "
                f"(until {cur_dasha['antardasha_end']})."
            )
        top_planets = ", ".join(f"{p['name']} in H{p['house']} ({p['rashi'].split(' ')[0]})" for p in list(planets.values())[:5])
        lines.append(f"- **Key Natal Placements:** {top_planets}.")
        if tr27.get("Jupiter") and tr27.get("Saturn"):
            lines.append(
                f"- **2027 Transits:** Jupiter crosses House {tr27['Jupiter']['house_from_lagna']} and Saturn occupies House {tr27['Saturn']['house_from_lagna']}."
            )
        lines.append("Ask me specifically about your **career, love, marriage, finance, health, education, Dasha, or 2027 transits** for deeper chart-grounded details.")

    return "\n".join(lines)


def answer_astrology_question(
    question: str,
    history: list[dict],
    chart_data: dict | None,
    birth_meta: dict | None,
) -> dict:
    if not chart_data or chart_data.get("status") != "calculated" or not birth_meta:
        return {
            "status": "chart_required",
            "engine": "chart-guard",
            "answer": (
                "No birth chart has been calculated yet, so I cannot see your Lagna, Rashi, Nakshatra, "
                "planetary placements, houses, or Dasha. Please select a saved Birth Profile or enter your "
                "birth date, exact birth time, and geocoded birthplace first—I will never guess or fabricate chart details."
            ),
            "context": None,
        }

    context = build_chart_context(chart_data, birth_meta)
    llm_text, engine_name = _try_external_llm(question, history, context)
    if llm_text:
        return {
            "status": "answered",
            "engine": engine_name,
            "answer": llm_text,
            "context": context,
        }

    return {
        "status": "answered",
        "engine": "astroverse-chart-engine",
        "answer": _local_grounded_answer(question, context),
        "context": context,
    }
