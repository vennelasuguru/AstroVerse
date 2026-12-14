from datetime import date, timedelta

SIGNS = [
    {
        "slug": "aries",
        "name": "Aries",
        "symbol": "♈",
        "element": "Fire",
        "modality": "Cardinal",
        "date_range": "21 March – 19 April",
        "blurb": "A cardinal fire sign in the tropical zodiac, traditionally associated with beginnings and direct action.",
    },
    {
        "slug": "taurus",
        "name": "Taurus",
        "symbol": "♉",
        "element": "Earth",
        "modality": "Fixed",
        "date_range": "20 April – 20 May",
        "blurb": "A fixed earth sign, traditionally associated with steadiness, craft, and the pace of material life.",
    },
    {
        "slug": "gemini",
        "name": "Gemini",
        "symbol": "♊",
        "element": "Air",
        "modality": "Mutable",
        "date_range": "21 May – 20 June",
        "blurb": "A mutable air sign, traditionally associated with conversation, curiosity, and more than one task at once.",
    },
    {
        "slug": "cancer",
        "name": "Cancer",
        "symbol": "♋",
        "element": "Water",
        "modality": "Cardinal",
        "date_range": "21 June – 22 July",
        "blurb": "A cardinal water sign, traditionally associated with home, memory, and protective care.",
    },
    {
        "slug": "leo",
        "name": "Leo",
        "symbol": "♌",
        "element": "Fire",
        "modality": "Fixed",
        "date_range": "23 July – 22 August",
        "blurb": "A fixed fire sign, traditionally associated with visibility, warmth, and creative pride.",
    },
    {
        "slug": "virgo",
        "name": "Virgo",
        "symbol": "♍",
        "element": "Earth",
        "modality": "Mutable",
        "date_range": "23 August – 22 September",
        "blurb": "A mutable earth sign, traditionally associated with craft, analysis, and useful improvement.",
    },
    {
        "slug": "libra",
        "name": "Libra",
        "symbol": "♎",
        "element": "Air",
        "modality": "Cardinal",
        "date_range": "23 September – 22 October",
        "blurb": "A cardinal air sign, traditionally associated with balance, agreements, and one-to-one relationships.",
    },
    {
        "slug": "scorpio",
        "name": "Scorpio",
        "symbol": "♏",
        "element": "Water",
        "modality": "Fixed",
        "date_range": "23 October – 21 November",
        "blurb": "A fixed water sign, traditionally associated with depth, privacy, and concentrated attention.",
    },
    {
        "slug": "sagittarius",
        "name": "Sagittarius",
        "symbol": "♐",
        "element": "Fire",
        "modality": "Mutable",
        "date_range": "22 November – 21 December",
        "blurb": "A mutable fire sign, traditionally associated with range, study, and a wider horizon.",
    },
    {
        "slug": "capricorn",
        "name": "Capricorn",
        "symbol": "♑",
        "element": "Earth",
        "modality": "Cardinal",
        "date_range": "22 December – 19 January",
        "blurb": "A cardinal earth sign, traditionally associated with structure, responsibility, and long projects.",
    },
    {
        "slug": "aquarius",
        "name": "Aquarius",
        "symbol": "♒",
        "element": "Air",
        "modality": "Fixed",
        "date_range": "20 January – 18 February",
        "blurb": "A fixed air sign, traditionally associated with ideas, independence, and the wider group.",
    },
    {
        "slug": "pisces",
        "name": "Pisces",
        "symbol": "♓",
        "element": "Water",
        "modality": "Mutable",
        "date_range": "19 February – 20 March",
        "blurb": "A mutable water sign, traditionally associated with imagination, compassion, and porous boundaries.",
    },
]

RULERS = {
    "aries": "Traditional ruler: Mars.",
    "taurus": "Traditional ruler: Venus.",
    "gemini": "Traditional ruler: Mercury.",
    "cancer": "Traditional ruler: the Moon.",
    "leo": "Traditional ruler: the Sun.",
    "virgo": "Traditional ruler: Mercury.",
    "libra": "Traditional ruler: Venus.",
    "scorpio": "Traditional ruler: Mars. Modern association: Pluto.",
    "sagittarius": "Traditional ruler: Jupiter.",
    "capricorn": "Traditional ruler: Saturn.",
    "aquarius": "Traditional ruler: Saturn. Modern association: Uranus.",
    "pisces": "Traditional ruler: Jupiter. Modern association: Neptune.",
}

COPY = {
    "aries": {
        "daily": [
            "Today favors a clean start rather than a louder one. Choose the single task you have been circling, give it a first step with a finish line, and leave the extra battles for another day.",
            "Energy is available, but it scatters if every request gets a yes. Decide what deserves your speed, say so plainly, and let the rest wait without an apology essay.",
        ],
        "weekly": [
            "This week asks Aries to turn impatience into a schedule. A beginning you can explain in one sentence is stronger than three half-started plans. Midweek is better for asking than for announcing.",
        ],
        "monthly": [
            "The month rewards a project you can point to. Lead where you already have standing, and treat collaboration as part of the work rather than a delay. Pride is useful when it keeps the standard high, and expensive when it refuses a correction.",
        ],
    },
    "taurus": {
        "daily": [
            "Slow is not the same as stuck. Spend the day on quality: the meal, the budget line, the conversation you do not want to rush. A small comfort chosen on purpose will do more than a purchase made to escape the afternoon.",
            "Something practical wants finishing. Return to the object, document, or promise you left almost done. Steady hands beat a new plan today.",
        ],
        "weekly": [
            "The week is about keeping what is already working. Review money, time, and the rooms you actually live in. Say no to a change that only looks productive, and yes to maintenance you have postponed.",
        ],
        "monthly": [
            "Taurus builds by repetition. This month, protect a routine that supports your body and your savings, and negotiate rather than endure if a commitment has become unfair. Loyalty includes telling the truth about capacity.",
        ],
    },
    "gemini": {
        "daily": [
            "Your advantage today is a clear question. Write it down before you open another tab. One thoughtful message will travel farther than a stack of half-sent thoughts.",
            "Conversations move quickly. Repeat back what you heard before you agree. A short walk between tasks will keep the cleverness from turning into noise.",
        ],
        "weekly": [
            "This week wants editing. Gather the ideas, then cut them to the few you can deliver. Sibling-like debates at work or at home go better if you argue the point and not the person.",
        ],
        "monthly": [
            "Gemini's month is a study month, not a personality overhaul. Learn the skill the work actually needs, put names to the people who help you think, and leave a paper trail so your future self is not guessing.",
        ],
    },
    "cancer": {
        "daily": [
            "Home, in the broad sense, sets the tone. Tend one private matter before you perform for the room. A boundary spoken gently still counts as a boundary.",
            "Feeling is information today, not a verdict. Cook, call, or close a loop with family, then return to the task with a smaller emotional load.",
        ],
        "weekly": [
            "The week asks you to notice who you are caretaking by habit. Keep the care that is mutual. For the rest, offer a specific help instead of taking over the whole problem.",
        ],
        "monthly": [
            "Cancer's month is about shelter that is chosen. Improve the place you live, the people you trust, or the story you tell about the past. Nostalgia can guide you toward what mattered. It should not be asked to make today's decision.",
        ],
    },
    "leo": {
        "daily": [
            "Be seen for the work, not for the performance around it. Share one finished thing. Praise someone else in public and keep your own doubt for a private notebook.",
            "Warmth opens the day. A generous gesture lands better than a speech. If you need recognition, ask for a response to the work itself.",
        ],
        "weekly": [
            "This week, lead the room you are actually in. Creative work wants a deadline and an audience of one honest person. Drama is optional. Dignity is not.",
        ],
        "monthly": [
            "Leo grows when pride is attached to craft. Take the visible role you can sustain for a month, and decline the one that only flatters you. Heart is the point. Exhaustion is not proof of devotion.",
        ],
    },
    "virgo": {
        "daily": [
            "Use the instinct to improve, then stop at useful. Fix the process that wastes an hour, not the person who made one mistake. A list of three is a plan. A list of thirty is a delay.",
            "Details will cooperate if you give them a container. File, schedule, or repair one system. Your body is part of the system: eat before you optimize anything else.",
        ],
        "weekly": [
            "The week is for service that does not erase you. Offer skill where it was requested. If you are rewriting everyone else's work, pause and ask what 'done' means.",
        ],
        "monthly": [
            "Virgo's month favors competence you can show. Health routines, craft, and the unglamorous middle of a project matter more than a new identity. Kind precision will take you further than criticism you did not mean to say aloud.",
        ],
    },
    "libra": {
        "daily": [
            "A decision gets easier once the real options are on paper. Remove the imaginary third path. Then choose the fair one, not the one that keeps every person temporarily comfortable.",
            "Partnership is the mirror today. Ask what the other person needs, and say what you need in the same conversation. Beauty helps: tidy the space where the talk will happen.",
        ],
        "weekly": [
            "This week is about agreements. Contracts, plans, and social promises should be specific. Courtesy is not the same as consent, and a graceful no will save a longer resentment.",
        ],
        "monthly": [
            "Libra spends the month balancing a relationship and a standard. Design the terms you can live with, including money and time. Harmony that requires you to disappear is not balance.",
        ],
    },
    "scorpio": {
        "daily": [
            "Go deep on one subject and leave the rest at the door. Privacy is a resource. Share the fact that matters, not every feeling attached to it.",
            "A buried irritation will run the day if you do not name it. Name it to yourself first. Then decide whether it needs a conversation or simply an ending.",
        ],
        "weekly": [
            "The week rewards honesty with yourself about desire, money, or a loyalty that has changed. Intensity is not required in every room. Save it for the work that deserves it.",
        ],
        "monthly": [
            "Scorpio's month is a sorting month. Keep the bond, debt, or project that still has life in it, and close the one you are maintaining out of fear. Trust is rebuilt by consistent small proofs, not by a single confession.",
        ],
    },
    "sagittarius": {
        "daily": [
            "Aim farther, then pack for the actual trip. A class, a candid opinion, or a plan that leaves the neighborhood will lift the day. Keep the promise realistic so the enthusiasm survives contact with Tuesday.",
            "Say the hopeful thing, and also the number. People can follow a vision when it includes a date, a cost, or a next stop.",
        ],
        "weekly": [
            "This week wants a horizon and a map. Study, travel, teaching, or a belief you are ready to test in practice. Leave a little room in the schedule for the detour that teaches you something.",
        ],
        "monthly": [
            "Sagittarius grows by telling a truer story about the future. Commit to the learning or the journey you can fund with time. Optimism is part of your judgment. It still needs a calendar.",
        ],
    },
    "capricorn": {
        "daily": [
            "Take the serious task first, while your attention is expensive. A public result matters less than a step your future self can stand on. Rest is part of the structure, not a reward you have to earn twice.",
            "Authority is available if you use it quietly. Set the standard, meet it, and do not collect extra duties to prove the point.",
        ],
        "weekly": [
            "The week is for the long staircase. Choose the professional or family responsibility that is truly yours, and decline one that is only habit. A modest deadline you keep will repair more trust than a grand one you slide.",
        ],
        "monthly": [
            "Capricorn's month favors reputation built in public view of the work, not of the worry. Clarify the role, the budget, and the finish line. Ambition is cleanest when the people beside you know the plan.",
        ],
    },
    "aquarius": {
        "daily": [
            "An unusual solution is welcome if it can be explained. Share the idea with one person who will argue with it. Friendship matters today: show up as you are, not as the role the group assigned you.",
            "Distance can be useful. Step back from a tense thread, write the principle you are defending, and return with a practical suggestion rather than a speech.",
        ],
        "weekly": [
            "This week concerns the group you belong to and the future you keep describing. Contribute a system, not only an opinion. Leave room for people who do not think at your speed.",
        ],
        "monthly": [
            "Aquarius spends the month making an idea livable. Community, technology, and personal freedom all want a schedule. Reform one thing you can maintain. Independence is stronger when your friends know how to reach you.",
        ],
    },
    "pisces": {
        "daily": [
            "Imagination is an instrument today. Use it to draft, compose, comfort, or rest. Do not use it to fill in someone else's silence with a story you have not checked.",
            "Water needs a shore. Give the day one ordinary boundary: a closing time, a budget, or a kind refusal. Art and care both survive that limit.",
        ],
        "weekly": [
            "The week asks Pisces to sort signal from mood. Creative work and private recovery belong on the calendar as themselves. If you are rescuing a situation that is not yours, hand it back with the facts attached.",
        ],
        "monthly": [
            "Pisces' month is porous, which is a gift in art and friendship and a risk in obligations. Name what you are offering. Keep a little of your attention unclaimed. Compassion does not require you to become the other person's weather.",
        ],
    },
}

DISCLAIMER = (
    "General sun-sign commentary for reflection. It is not calculated from your birth chart, "
    "and it is not a personal, medical, legal, or financial forecast."
)


def sign_by_slug(slug: str) -> dict | None:
    for sign in SIGNS:
        if sign["slug"] == slug:
            return sign
    return None


def _period_bounds(period: str, day: date) -> tuple[date, date, date]:
    if period == "daily":
        return day, day, day
    if period == "weekly":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6), start
    start = day.replace(day=1)
    if start.month == 12:
        next_month = date(start.year + 1, 1, 1)
    else:
        next_month = date(start.year, start.month + 1, 1)
    return start, next_month - timedelta(days=1), start


def reading_for(slug: str, period: str, day: date) -> dict | None:
    sign = sign_by_slug(slug)
    if sign is None or period not in {"daily", "weekly", "monthly"}:
        return None
    start, end, key_date = _period_bounds(period, day)
    options = COPY[slug][period]
    text = options[key_date.toordinal() % len(options)]
    return {
        "sign": sign,
        "period": period,
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "text": text,
        "traditional_ruler": RULERS[slug],
        "calendar_range_note": (
            "The date range is the common tropical calendar range. "
            "The Sun's exact ingress changes slightly from year to year."
        ),
        "disclaimer": DISCLAIMER,
        "kind": "editorial-sun-sign-commentary",
    }
