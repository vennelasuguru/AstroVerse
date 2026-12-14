from datetime import date

MEANINGS = {
    1: "Traditional keyword: initiative. The life path is reduced to 1.",
    2: "Traditional keyword: cooperation. The life path is reduced to 2.",
    3: "Traditional keyword: expression. The life path is reduced to 3.",
    4: "Traditional keyword: structure. The life path is reduced to 4.",
    5: "Traditional keyword: change. The life path is reduced to 5.",
    6: "Traditional keyword: responsibility. The life path is reduced to 6.",
    7: "Traditional keyword: inquiry. The life path is reduced to 7.",
    8: "Traditional keyword: material effort. The life path is reduced to 8.",
    9: "Traditional keyword: completion. The life path is reduced to 9.",
    11: "Master number 11 is kept. Traditional keyword: intuition. It is not reduced to 2.",
    22: "Master number 22 is kept. Traditional keyword: building. It is not reduced to 4.",
    33: "Master number 33 is kept. Traditional keyword: teaching. It is not reduced to 6.",
}

DISCLAIMER = (
    "This is a Pythagorean life-path reduction of the birth date. "
    "It is arithmetic, not an astronomical calculation, and it is not a personal prediction."
)


def life_path(birth_day: date) -> dict:
    digits = [int(character) for character in birth_day.strftime("%Y%m%d")]
    steps = []
    total = sum(digits)
    steps.append(
        {
            "from": "+".join(str(digit) for digit in digits),
            "total": total,
        }
    )
    current = total
    while current > 9 and current not in {11, 22, 33}:
        parts = [int(character) for character in str(current)]
        current = sum(parts)
        steps.append({"from": "+".join(str(part) for part in parts), "total": current})
    return {
        "system": "Pythagorean life path",
        "birth_date": birth_day.isoformat(),
        "life_path": current,
        "steps": steps,
        "master_numbers_kept": [11, 22, 33],
        "keyword": MEANINGS[current],
        "disclaimer": DISCLAIMER,
    }
