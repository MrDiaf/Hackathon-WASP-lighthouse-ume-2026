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
    assert payload["statistics"]["total_files_analyzed"] == 2
    assert payload["statistics"]["used_api_key"] is False
    assert payload["statistics"]["most_important_file"] in {"test_auth.py", "utils.py"}
    assert len(payload["weights"]) == 2
    assert sum(item["weight"] for item in payload["weights"]) == 1
    assert "Local heuristic analysis" in payload["ai_output"]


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
