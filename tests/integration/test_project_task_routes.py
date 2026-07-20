"""Integration tests for project and task CRUD endpoints."""
import pytest


def test_create_and_list_projects(client, auth_headers):
    resp = client.post("/api/v1/projects", json={
        "name": "Website Revamp", "description": "Redo the site",
        "status": "Planning", "priority": "High",
    }, headers=auth_headers)
    assert resp.status_code == 201
    project = resp.get_json()["data"]
    assert project["name"] == "Website Revamp"

    list_resp = client.get("/api/v1/projects", headers=auth_headers)
    assert list_resp.status_code == 200
    body = list_resp.get_json()
    assert body["meta"]["total_count"] == 1


def test_create_task_and_update_status(client, auth_headers):
    project_resp = client.post("/api/v1/projects", json={
        "name": "Mobile App", "status": "Active", "priority": "Medium",
    }, headers=auth_headers)
    project_id = project_resp.get_json()["data"]["id"]

    task_resp = client.post("/api/v1/tasks", json={
        "project_id": project_id, "title": "Design onboarding flow", "priority": "High",
    }, headers=auth_headers)
    assert task_resp.status_code == 201
    task_id = task_resp.get_json()["data"]["id"]

    update_resp = client.put(
        f"/api/v1/tasks/{task_id}", json={"status": "In Progress"}, headers=auth_headers
    )
    assert update_resp.status_code == 200
    assert update_resp.get_json()["data"]["status"] == "In Progress"


def test_comment_on_task(client, auth_headers):
    project_resp = client.post("/api/v1/projects", json={
        "name": "Mobile App", "status": "Active", "priority": "Medium",
    }, headers=auth_headers)
    project_id = project_resp.get_json()["data"]["id"]

    task_resp = client.post("/api/v1/tasks", json={
        "project_id": project_id, "title": "Design onboarding flow",
    }, headers=auth_headers)
    task_id = task_resp.get_json()["data"]["id"]

    comment_resp = client.post(
        f"/api/v1/comments/task/{task_id}", json={"content": "Looks great so far!"}, headers=auth_headers
    )
    assert comment_resp.status_code == 201

    list_resp = client.get(f"/api/v1/comments/task/{task_id}", headers=auth_headers)
    assert list_resp.get_json()["meta"]["total_count"] == 1


def test_dashboard_summary(client, auth_headers):
    client.post("/api/v1/projects", json={
        "name": "Mobile App", "status": "Active", "priority": "Medium",
    }, headers=auth_headers)

    resp = client.get("/api/v1/dashboard/summary", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()["data"]
    assert data["total_projects"] == 1


def test_search_projects_by_keyword(client, auth_headers):
    client.post("/api/v1/projects", json={
        "name": "Website Revamp", "status": "Planning", "priority": "High",
    }, headers=auth_headers)
    client.post("/api/v1/projects", json={
        "name": "Mobile App", "status": "Active", "priority": "Medium",
    }, headers=auth_headers)

    resp = client.get("/api/v1/search/projects?keyword=Website", headers=auth_headers)
    body = resp.get_json()
    assert body["meta"]["total_count"] == 1
    assert body["data"][0]["name"] == "Website Revamp"


def test_activity_log_created_on_project_creation(client, auth_headers):
    client.post("/api/v1/projects", json={
        "name": "Website Revamp", "status": "Planning", "priority": "High",
    }, headers=auth_headers)

    resp = client.get("/api/v1/activity-logs?entity_type=project", headers=auth_headers)
    body = resp.get_json()
    assert body["meta"]["total_count"] >= 1
    assert body["data"][0]["action"] == "Created Project"
