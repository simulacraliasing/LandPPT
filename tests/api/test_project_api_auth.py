def test_project_api_requires_authentication(client):
    response = client.get("/api/projects")

    assert response.status_code in {401, 403}


def test_project_api_list_isolated_to_current_user(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("api-project-owner")
    viewer = make_user("api-project-viewer")
    make_project(owner, project_id="owner-only-project", title="Owner Project")

    response = client.get("/api/projects", cookies=auth_cookie_for(viewer))

    assert response.status_code == 200
    payload = response.json()
    project_ids = {project["project_id"] for project in payload["projects"]}
    assert "owner-only-project" not in project_ids


def test_project_api_detail_rejects_foreign_user(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("api-detail-owner")
    viewer = make_user("api-detail-viewer")
    project = make_project(owner, project_id="private-api-project", title="Private API Project")

    response = client.get(
        f"/api/projects/{project.project_id}",
        cookies=auth_cookie_for(viewer),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "您无权访问该项目"


def test_project_selected_template_rejects_foreign_user(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("api-template-owner")
    viewer = make_user("api-template-viewer")
    project = make_project(owner, project_id="private-template-project", title="Private Template Project")

    response = client.get(
        f"/api/projects/{project.project_id}/selected-template",
        cookies=auth_cookie_for(viewer),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "您无权访问该项目"


def test_project_select_template_rejects_foreign_user(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("api-select-template-owner")
    viewer = make_user("api-select-template-viewer")
    project = make_project(owner, project_id="private-select-template-project", title="Private Select Template Project")

    response = client.post(
        f"/api/projects/{project.project_id}/select-template",
        json={
            "project_id": project.project_id,
            "template_mode": "default",
            "selected_template_id": None,
        },
        cookies=auth_cookie_for(viewer),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "您无权访问该项目"
