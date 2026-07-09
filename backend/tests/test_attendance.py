import pytest
import datetime
from fastapi.testclient import TestClient

def test_attendance_unauthenticated(client: TestClient):
    # clear cookies
    client.cookies.clear()
    
    res = client.post(
        "/attendance/mark",
        json={
            "student_user_id": 2,
            "date": str(datetime.date.today()),
            "status": "Present"
        }
    )
    assert res.status_code in [401, 403]

def test_attendance_mark_forbidden(client: TestClient):
    # Log in as student
    l_res = client.post("/auth/login", json={"email": "student@test.com", "password": "studentpass"})
    assert l_res.status_code == 200

    csrf_token = client.cookies.get("csrf_token")

    res = client.post(
        "/attendance/mark",
        json={
            "student_user_id": 2,
            "date": str(datetime.date.today()),
            "status": "Present"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    
    # Students cannot mark attendance
    assert res.status_code == 403
    assert res.json()["detail"] == "Mentor access required"
