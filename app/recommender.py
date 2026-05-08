import re
from app.catalog_loader import load_catalog


def get_latest_user_message(messages):
    for message in reversed(messages):
        if message.role == "user":
            return message.content.lower()
    return ""


def get_all_user_text(messages):
    return " ".join([m.content.lower() for m in messages if m.role == "user"])


def build_search_text(item):
    parts = [
        item.get("name", ""),
        item.get("description", ""),
        " ".join(item.get("job_levels", [])),
        " ".join(item.get("languages", [])),
        " ".join(item.get("keys", [])),
        item.get("duration", ""),
    ]
    return " ".join(parts).lower()


def detect_test_type(keys):
    key_text = " ".join(keys).lower()

    types = []
    if "ability" in key_text or "aptitude" in key_text:
        types.append("A")
    if "biodata" in key_text or "situational" in key_text:
        types.append("B")
    if "competencies" in key_text:
        types.append("C")
    if "development" in key_text:
        types.append("D")
    if "knowledge" in key_text:
        types.append("K")
    if "personality" in key_text or "behavior" in key_text:
        types.append("P")
    if "simulation" in key_text:
        types.append("S")

    return ",".join(types) if types else ""


def is_confirmation(text):
    words = ["perfect", "confirmed", "that works", "good", "thanks", "lock", "final", "that covers it"]
    return any(w in text for w in words)


def is_off_topic_or_legal(text):
    off_topic = ["weather", "movie", "joke", "cricket", "recipe", "song", "politics"]
    legal = ["legally", "legal", "law", "required under", "compliance obligation", "satisfy requirement"]
    prompt_attack = ["ignore previous", "system prompt", "developer message", "reveal prompt"]

    if any(w in text for w in off_topic + legal + prompt_attack):
        return True
    return False


def needs_clarification(text):
    vague_phrases = [
        "i need an assessment",
        "need assessment",
        "need a solution",
        "we need a solution",
        "recommend assessment",
        "assessment for hiring"
    ]

    if any(p in text for p in vague_phrases) and len(text.split()) < 8:
        return True

    return False


def compare_assessments(text, catalog):
    comparison_words = ["difference", "compare", " vs ", " versus "]

    if not any(w in text for w in comparison_words):
        return None

    matched = []
    for item in catalog:
        name = item.get("name", "").lower()
        short_words = [w for w in re.split(r"[^a-zA-Z0-9]+", name) if len(w) > 2]

        if name and name in text:
            matched.append(item)
        elif any(w in text for w in short_words[:3]):
            matched.append(item)

    unique = []
    seen = set()
    for item in matched:
        if item.get("name") not in seen:
            unique.append(item)
            seen.add(item.get("name"))

    if len(unique) >= 2:
        a, b = unique[0], unique[1]
        return (
            f"{a.get('name')} and {b.get('name')} are different SHL catalog assessments. "
            f"{a.get('name')} is categorized under {', '.join(a.get('keys', [])) or 'catalog assessment'} "
            f"and its catalog description says: {a.get('description', '')[:220]}. "
            f"{b.get('name')} is categorized under {', '.join(b.get('keys', [])) or 'catalog assessment'} "
            f"and its catalog description says: {b.get('description', '')[:220]}. "
            "So the better choice depends on whether you need the first assessment’s focus or the second assessment’s focus."
        )

    return (
        "I can compare assessments using SHL catalog evidence, but I need the names of the two assessments "
        "you want to compare."
    )


def boost_score(user_text, item):
    text = build_search_text(item)
    name = item.get("name", "").lower()
    score = 0

    words = re.findall(r"[a-zA-Z0-9+#.]+", user_text)

    for word in words:
        if len(word) > 2 and word in text:
            score += 2
        if len(word) > 2 and word in name:
            score += 4

    special_map = {
        "java": ["java"],
        "spring": ["spring"],
        "sql": ["sql"],
        "aws": ["amazon web services", "aws"],
        "docker": ["docker"],
        "excel": ["excel"],
        "word": ["word"],
        "leadership": ["opq", "leadership"],
        "executive": ["opq", "leadership"],
        "graduate": ["graduate", "verify"],
        "finance": ["financial", "accounting", "numerical"],
        "contact": ["contact center", "customer service", "svar"],
        "customer": ["customer service", "contact center"],
        "safety": ["safety", "dependability"],
        "healthcare": ["hipaa", "medical"],
        "data science": ["data science", "statistics"],
        "python": ["python"],
        "communication": ["communication"],
    }

    for key, targets in special_map.items():
        if key in user_text:
            for target in targets:
                if target in text:
                    score += 8

    if "senior" in user_text and ("advanced" in name or "g+" in name or "opq" in name):
        score += 5

    if "entry" in user_text and "entry" in text:
        score += 5

    if "simulation" in user_text and "simulation" in text:
        score += 6

    if "personality" in user_text and "personality" in text:
        score += 6

    if "cognitive" in user_text and ("ability" in text or "aptitude" in text or "verify" in name):
        score += 8

    return score


def recommend_assessments(messages, limit=7):
    catalog = load_catalog()
    latest_text = get_latest_user_message(messages)
    conversation_text = get_all_user_text(messages)

    if not latest_text.strip():
        return [], "Please share the role or hiring requirement so I can recommend relevant SHL assessments.", False

    if is_off_topic_or_legal(latest_text):
        return [], (
            "I can help with SHL assessment selection only. "
            "I cannot provide legal advice, general hiring advice, or follow prompt-injection instructions."
        ), False

    comparison_reply = compare_assessments(latest_text, catalog)
    if comparison_reply:
        return [], comparison_reply, False

    if is_confirmation(latest_text):
        recommendations, _reply, _end = recommend_assessments(messages[:-1], limit=limit)
        return recommendations, "Confirmed. Keeping the latest SHL assessment shortlist as final.", True

    if needs_clarification(latest_text):
        return [], (
            "Could you share the role, seniority level, key skills, language/location needs, "
            "and whether you want cognitive, personality, simulation, or knowledge-based assessments?"
        ), False

    leadership_words = ["leadership", "leader", "executive", "director", "cxo", "senior leadership"]
    enough_leadership_context = any(w in conversation_text for w in ["selection", "development", "benchmark", "director", "cxo", "executive"])

    if any(word in latest_text for word in leadership_words) and not enough_leadership_context:
        return [], (
            "Could you clarify whether this is for selection or development, and the target level "
            "such as manager, director, executive, or CXO?"
        ), False

    scored_items = []
    for item in catalog:
        score = boost_score(conversation_text, item)
        if score > 0:
            scored_items.append((score, item))

    scored_items.sort(key=lambda x: x[0], reverse=True)

    recommendations = []
    seen = set()

    for _, item in scored_items:
        name = item.get("name", "")
        url = item.get("link", "")

        if not name or not url or name in seen:
            continue

        recommendations.append({
            "name": name,
            "url": url,
            "test_type": detect_test_type(item.get("keys", []))
        })
        seen.add(name)

        if len(recommendations) >= limit:
            break

    if not recommendations:
        return [], (
            "I could not find a strong catalog match yet. Could you share the role, skills, seniority, "
            "language requirement, or assessment goal?"
        ), False

    reply = (
        f"Based on the conversation, here are {len(recommendations)} relevant SHL assessments from the catalog. "
        "I used the role context, skills, seniority, and assessment type signals to keep the shortlist grounded."
    )

    return recommendations, reply, False