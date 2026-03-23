from landppt.database.models import Project


def test_database_stats_requires_admin(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("database-stats-user")

    response = client.get("/api/database/stats", cookies=auth_cookie_for(user))

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_database_migration_status_requires_admin(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("database-migration-user")

    response = client.get("/api/database/migrations/status", cookies=auth_cookie_for(user))

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_database_projects_summary_requires_admin(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("database-summary-user")

    response = client.get("/api/database/projects/summary", cookies=auth_cookie_for(user))

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_database_delete_project_requires_admin(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("database-delete-owner")
    user = make_user("database-delete-user")
    project = make_project(
        owner,
        project_id="database-admin-delete-protected",
        title="Protected Delete",
    )

    response = client.delete(
        f"/api/database/projects/{project.project_id}",
        cookies=auth_cookie_for(user),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_database_quick_health_allows_admin(
    client,
    make_user,
    auth_cookie_for,
    monkeypatch,
):
    admin = make_user("database-admin-health", is_admin=True)

    async def fake_run_health_check(checks):
        assert checks == ["connection"]
        return {
            "overall_status": "healthy",
            "timestamp": 123.45,
            "checks": {"connection": {"status": "healthy"}},
        }

    monkeypatch.setattr(
        "landppt.api.database_api.health_checker.run_health_check",
        fake_run_health_check,
    )

    response = client.get(
        "/api/database/health/quick",
        cookies=auth_cookie_for(admin),
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "timestamp": 123.45,
        "connection": "healthy",
    }


def test_database_delete_project_allows_admin(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("database-delete-admin-owner")
    admin = make_user("database-delete-admin", is_admin=True)
    project = make_project(
        owner,
        project_id="database-admin-delete-allowed",
        title="Admin Delete",
    )

    response = client.delete(
        f"/api/database/projects/{project.project_id}",
        cookies=auth_cookie_for(admin),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert (
        db_session.query(Project)
        .filter_by(project_id=project.project_id)
        .one_or_none()
        is None
    )
