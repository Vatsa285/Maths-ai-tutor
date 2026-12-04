"""Two deliberately different learner journeys through the same public HTTP contract."""

import json
import uuid


def events(response):
    assert response.status_code == 200, response.text
    blocks = [b.splitlines() for b in response.text.strip().split("\n\n")]
    result = [json.loads(b[1][6:]) for b in blocks if b[0] == "event: result"]
    assert result, response.text
    return result[-1]


def open_sample(client, name, language="en", live=False):
    if live:
        from app.config import ROOT

        response = client.post(
            "/api/sessions",
            data={"language": language},
            files={
                "images": (name + ".jpg", (ROOT / "samples" / (name + ".jpg")).read_bytes(), "image/jpeg")
            },
        )
    else:
        response = client.post("/api/sessions", data={"sample": name, "language": language})
    base = "/api/sessions/" + response.json()["session_id"]
    read = events(client.post(base + "/read"))
    diagnosis = events(
        client.post(base + "/confirm", json={"question": read["question_text"], "steps": read["steps"]})
    )
    return base, diagnosis


def send(client, base, text, op="reply"):
    result = client.post(base + "/" + op, json={"turn_id": uuid.uuid4().hex, "text": text})
    assert result.status_code == 200, result.text
    return result.json()


PERSONAS = [
    ("Quick", "quadratic", ["+7", "3 and 1/2"], "2 and 7"),
    (
        "Confused",
        "expansion",
        ["I don't understand", "samajh nahi aaya", "just tell me", "middle term", "x^2 + 4x + 4", "2"],
        "4",
    ),
]


def journey(client, persona, live=False):
    name, sample, lines, twin = persona
    base, opening = open_sample(client, sample, live=live)
    transcript = [opening["turn"]]
    for text in lines:
        transcript.append(send(client, base, text))
    assert transcript[-1]["phase"] == "practice", transcript
    from app.session import store

    problems = []
    for round_number in (1, 2):
        practice = client.post(base + "/twin")
        assert practice.is_success, practice.text
        problems.append(practice.json()["problem"])
        if live or round_number == 2:
            twin = " or ".join(store.get(base.rsplit("/", 1)[-1]).twin.answers)
        result = send(client, base, twin, "twin/answer")
        assert result["twins_solved"] == round_number
        assert result["phase"] == ("practice" if round_number == 1 else "done")
        transcript.append(result)
    assert problems[0] != problems[1]
    assert client.get(base).json()["mastered"]
    levels = [t["level"] for t in transcript]
    assert max(levels) <= 1 if name == "Quick" else max(levels) >= 3 and len(set(levels)) >= 3
    assert 7 not in levels
    return transcript
