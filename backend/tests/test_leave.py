import pytest
import datetime
from fastapi.testclient import TestClient

def test_leave_application(client: TestClient):
    # Login as student
    l_res = client.post("/auth/login", json={"email": "student@test.com", "password": "studentpass"})
    assert l_res.status_code == 200

    csrf_token = client.cookies.get("csrf_token")

    # Student applies for leave
    req = client.post(
        "/leave/apply",
        json={
            "start_date": str(datetime.date.today()),
            "end_date": str(datetime.date.today() + datetime.timedelta(days=2)),
            "reason": "Sick Leave"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    assert req.status_code == 200
    data = req.json()
    assert data["message"] == "Leave request submitted"
    assert "leave_id" in data

    # Verify student can fetch
    me_req = client.get("/auth/me")
    uid = me_req.json()["id"]

    fetch_res = client.get(f"/leave/student/{uid}")
    assert fetch_res.status_code == 200
    leaves = fetch_res.json()
    assert len(leaves) >= 1
    assert leaves[0]["reason"] == "Sick Leave"
    assert leaves[0]["status"] == "Pending"
