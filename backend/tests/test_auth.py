from fastapi.testclient import TestClient

def test_login_success(client: TestClient):
    response = client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "adminpass"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Login successful"
    assert "user" in data
    assert data["user"]["role"] == "admin"
    # Ensure HttpOnly cookie is set
    assert "access_token" in response.cookies

def test_login_invalid_password(client: TestClient):
    response = client.post(
        "/auth/login",
        json={"email": "admin@test.com", "password": "wrongpass"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"

def test_login_invalid_email(client: TestClient):
    response = client.post(
        "/auth/login",
        json={"email": "nobody@test.com", "password": "adminpass"},
    )
    assert response.status_code == 401

def test_get_me_unauthorized(client: TestClient):
    # Call /auth/me without logging in
    client.cookies.clear()
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"

def test_get_me_authorized(client: TestClient):
    # 1. Login to get cookie
    login_response = client.post(
        "/auth/login",
        json={"email": "student@test.com", "password": "studentpass"},
    )
    assert login_response.status_code == 200
    
    # 2. Test /me using the session cookie that TestClient stores automatically
    response = client.get("/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "student@test.com"
    assert data["role"] == "student"

def test_logout(client: TestClient):
    client.cookies.clear()
    login_response = client.post("/auth/login", json={"email": "admin@test.com", "password": "adminpass"})
    csrf_token = client.cookies.get("csrf_token")

    # Test missing CSRF Header -> expect 403
    response_no_csrf = client.post("/auth/logout")
    assert response_no_csrf.status_code == 403

    # Test correct CSRF Header -> expect success (200)
    response = client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200
    # On logout, the cookie is expired/deleted by FastAPI

def test_rate_limit_login(client: TestClient):
    from app.main import app
    app.state.limiter.enabled = True
    
    try:
        # We should only be allowed 5 requests per minute.
        # We will make 6 bad login requests to trigger the rate limit based on our IP.
        for i in range(5):
            res = client.post(
                "/auth/login",
                json={"email": f"bad{i}@test.com", "password": "wrongpassword"}
            )
            # Should be 401 invalid credentials because limit isn't hit yet
            assert res.status_code == 401

        # 6th request
        res_limited = client.post(
            "/auth/login",
            json={"email": "bad6@test.com", "password": "wrongpassword"}
        )
        
        # Assert we're hit with 429 Too Many Requests
        assert res_limited.status_code == 429
        assert res_limited.json()["detail"] == "Too many login attempts. Please try again later."
    finally:
        app.state.limiter.enabled = False
