"""Integration tests for authentication endpoints."""


def test_register_organization_endpoint(client):
    resp = client.post("/api/v1/auth/register-organization", json={
        "organization_name": "Acme Corp",
        "organization_slug": "acme",
        "admin_name": "Alice Admin",
        "admin_email": "alice@acme.com",
        "admin_password": "SuperSecret123",
    })
    body = resp.get_json()
    assert resp.status_code == 201
    assert body["success"] is True
    assert body["data"]["organization"]["slug"] == "acme"
    assert body["data"]["access_token"]


def test_register_organization_validation_error(client):
    resp = client.post("/api/v1/auth/register-organization", json={
        "organization_name": "A",
        "admin_name": "Alice",
        "admin_email": "not-an-email",
        "admin_password": "short",
    })
    body = resp.get_json()
    assert resp.status_code == 422
    assert body["success"] is False
    assert "errors" in body


def test_login_success(client, registered_org):
    resp = client.post("/api/v1/auth/login", json={
        "email": "alice@acme.com", "password": "SuperSecret123", "organization_slug": "acme",
    })
    body = resp.get_json()
    assert resp.status_code == 200
    assert body["data"]["access_token"]


def test_login_wrong_password(client, registered_org):
    resp = client.post("/api/v1/auth/login", json={
        "email": "alice@acme.com", "password": "WrongPass", "organization_slug": "acme",
    })
    assert resp.status_code == 401
    assert resp.get_json()["success"] is False


def test_protected_route_requires_token(client):
    resp = client.get("/api/v1/organizations/me")
    assert resp.status_code == 401


def test_refresh_and_logout_flow(client, registered_org):
    refresh_token = registered_org["refresh_token"]

    refresh_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.get_json()["data"]

    headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
    logout_resp = client.post(
        "/api/v1/auth/logout", json={"refresh_token": new_tokens["refresh_token"]}, headers=headers
    )
    assert logout_resp.status_code == 200

    # The blacklisted access token should now be rejected.
    me_resp = client.get("/api/v1/organizations/me", headers=headers)
    assert me_resp.status_code == 401
