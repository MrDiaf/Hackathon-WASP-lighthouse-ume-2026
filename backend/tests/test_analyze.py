from fastapi.testclient import TestClient

from app import app


client = TestClient(app)


def test_analyze_returns_weighted_files_without_api_key():
    response = client.post(
        "/analyze",
        data={"prompt": "Which tests have the highest behavioral impact?", "api_key": ""},
        files=[
            (
                "files",
                (
                    "test_auth.py",
                    b"def test_login():\n    assert authenticate('alice')\n",
                    "text/x-python",
                ),
            ),
            (
                "files",
                (
                    "utils.py",
                    b"def authenticate(user):\n    return user == 'alice'\n",
                    "text/x-python",
                ),
            ),
        ],
    )

    assert response.status_code == 200
    payload = response.json()
    labels = {item["label"] for item in payload["weights"]}
    assert payload["statistics"]["total_files_analyzed"] == 2
    assert payload["statistics"]["total_inputs_analyzed"] == 3
    assert payload["statistics"]["used_api_key"] is False
    assert payload["statistics"]["most_important_input"] in {"Prompt", "test_auth.py", "utils.py"}
    assert labels == {"Prompt", "test_auth.py", "utils.py"}
    assert len(payload["weights"]) == 3
    assert round(sum(item["weight"] for item in payload["weights"]), 6) == 1
    assert "llmSHAP" not in payload["ai_output"]


def test_prompt_is_weighted_when_prompt_ignores_files():
    response = client.post(
        "/analyze",
        data={"prompt": "Make a recipe for pancakes.", "api_key": ""},
        files=[
            ("files", ("calculator.py", b"def add(a, b):\n    return a + b\n", "text/x-python")),
            ("files", ("todo_list.py", b"items = []\nitems.append('buy milk')\n", "text/x-python")),
        ],
    )

    assert response.status_code == 200
    payload = response.json()
    prompt_weight = next(item["weight"] for item in payload["weights"] if item["kind"] == "prompt")
    file_weights = [item["weight"] for item in payload["weights"] if item["kind"] == "file"]
    assert "pancake recipe" in payload["ai_output"].lower()
    assert prompt_weight > max(file_weights)


def test_analyze_rejects_unsupported_file_type():
    response = client.post(
        "/analyze",
        data={"prompt": "Analyze these files."},
        files=[("files", ("image.png", b"\x89PNG", "image/png"))],
    )

    assert response.status_code == 400
    assert "not a supported" in response.json()["detail"]


def test_analyze_requires_prompt():
    response = client.post(
        "/analyze",
        data={"prompt": "   "},
        files=[("files", ("test_example.py", b"def test_ok(): assert True", "text/x-python"))],
    )

    assert response.status_code == 400
    assert "Prompt is required" in response.json()["detail"]
