import pytest
from fastapi.testclient import TestClient

def test_chat_forbidden_sending(client: TestClient):
    # Setup - log in as student to try sending chat to an unmapped mentor
    # The setup_database seeds "admin" and "student", but no mentor mappings by default
    res = client.post("/auth/login", json={"email": "student@test.com", "password": "studentpass"})
    assert res.status_code == 200

    csrf_token = client.cookies.get("csrf_token")

    # Act
    chat_res = client.post(
        "/chat/send",
        json={"receiver_id": 1, "content": "Hello Mentor"},
        headers={"X-CSRF-Token": csrf_token}
    )

    # Assert 
    # Because user with ID 1 is Admin, role isn't 'mentor' -> should block or raise invalid receiver
    assert chat_res.status_code in [400, 403]
