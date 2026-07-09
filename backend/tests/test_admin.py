import pytest
from fastapi.testclient import TestClient

def test_admin_route_unauthenticated(client: TestClient):
    # clear cookies just in case
    client.cookies.clear()
    
    response = client.post(
        "/admin/add-student",
        json={
            "name": "New Student",
            "email": "newst@test.com",
            "roll_no": "999",
            "branch": "CSE",
            "year": "1",
            "section": "A"
        }
    )
    assert response.status_code in [401, 403] # Should block unauthenticated users

def test_admin_route_forbidden_for_student(client: TestClient):
    # Login as student
    login_res = client.post(
        "/auth/login",
        json={"email": "student@test.com", "password": "studentpass"},
    )
    assert login_res.status_code == 200

    csrf_token = client.cookies.get("csrf_token")

    # Act as student, try to add another student
    response = client.post(
        "/admin/add-student",
        json={
            "name": "New Student",
            "email": "newst@test.com",
            "roll_no": "999",
            "branch": "CSE",
            "year": "1",
            "section": "A"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    # The role dependency get_current_admin should block this
    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"

def test_admin_route_add_student_success(client: TestClient):
    # Login as admin
    login_res = client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "adminpass"},
    )
    assert login_res.status_code == 200

    csrf_token = client.cookies.get("csrf_token")

    # Add student
    response = client.post(
        "/admin/add-student",
        json={
            "name": "Valid Student",
            "email": "validst@test.com",
            "roll_no": "1001",
            "branch": "CSE",
            "year": "1",
            "section": "A"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Student added successfully"
    assert "student_id" in data
    assert "temporary_password" in data

    temp_password = data["temporary_password"]

    # Verify that the student can login with the generated temporary password
    client.cookies.clear()
    login_new_student = client.post(
        "/auth/login",
        json={"email": "validst@test.com", "password": temp_password},
    )
    assert login_new_student.status_code == 200
    assert login_new_student.json()["user"]["role"] == "student"
