"""Integration tests verifying multi-tenant isolation and RBAC enforcement."""


def _register_org(client, slug, admin_email):
    resp = client.post("/api/v1/auth/register-organization", json={
        "organization_name": slug.title(),
        "organization_slug": slug,
        "admin_name": "Admin",
        "admin_email": admin_email,
        "admin_password": "SuperSecret123",
    })
    return resp.get_json()["data"]


def test_organization_cannot_access_other_organizations_project(client):
    org_a = _register_org(client, "org-a", "admin@orga.com")
    org_b = _register_org(client, "org-b", "admin@orgb.com")

    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    create_resp = client.post("/api/v1/projects", json={
        "name": "Org A Secret Project", "status": "Planning", "priority": "High",
    }, headers=headers_a)
    project_id = create_resp.get_json()["data"]["id"]

    # Org B tries to fetch Org A's project directly by ID -> must be 404, never 200.
    fetch_resp = client.get(f"/api/v1/projects/{project_id}", headers=headers_b)
    assert fetch_resp.status_code == 404

    # Org B's project list must not include Org A's project.
    list_resp = client.get("/api/v1/projects", headers=headers_b)
    assert list_resp.get_json()["meta"]["total_count"] == 0

    # Org B cannot delete Org A's project either.
    delete_resp = client.delete(f"/api/v1/projects/{project_id}", headers=headers_b)
    assert delete_resp.status_code == 404


def test_employee_cannot_register_new_users(client):
    org = _register_org(client, "org-c", "admin@orgc.com")
    admin_headers = {"Authorization": f"Bearer {org['access_token']}"}

    employee_resp = client.post("/api/v1/auth/register-user", json={
        "name": "Employee One", "email": "emp1@orgc.com",
        "password": "SuperSecret123", "role": "employee",
    }, headers=admin_headers)
    assert employee_resp.status_code == 201

    login_resp = client.post("/api/v1/auth/login", json={
        "email": "emp1@orgc.com", "password": "SuperSecret123", "organization_slug": "org-c",
    })
    employee_headers = {"Authorization": f"Bearer {login_resp.get_json()['data']['access_token']}"}

    forbidden_resp = client.post("/api/v1/auth/register-user", json={
        "name": "Employee Two", "email": "emp2@orgc.com",
        "password": "SuperSecret123", "role": "employee",
    }, headers=employee_headers)
    assert forbidden_resp.status_code == 401


def test_employee_cannot_create_project(client):
    org = _register_org(client, "org-d", "admin@orgd.com")
    admin_headers = {"Authorization": f"Bearer {org['access_token']}"}

    client.post("/api/v1/auth/register-user", json={
        "name": "Employee", "email": "emp@orgd.com",
        "password": "SuperSecret123", "role": "employee",
    }, headers=admin_headers)
    login_resp = client.post("/api/v1/auth/login", json={
        "email": "emp@orgd.com", "password": "SuperSecret123", "organization_slug": "org-d",
    })
    employee_headers = {"Authorization": f"Bearer {login_resp.get_json()['data']['access_token']}"}

    resp = client.post("/api/v1/projects", json={
        "name": "Should Fail", "status": "Planning", "priority": "Low",
    }, headers=employee_headers)
    assert resp.status_code == 403
