def test_owner_can_add_project_member(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-member")
    teammate = make_user("teammate-member")
    project = make_project(owner, project_id="member-api-project", title="Member API Project")

    response = client.post(
        f"/api/projects/{project.project_id}/members",
        json={"email": teammate.email, "role": "viewer"},
        cookies=auth_cookie_for(owner),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["member"]["email"] == teammate.email
    assert payload["member"]["role"] == "viewer"


def test_viewer_cannot_add_project_member(
    client,
    make_user,
    make_project,
    add_project_member,
    auth_cookie_for,
):
    owner = make_user("owner-viewer")
    viewer = make_user("viewer-viewer")
    teammate = make_user("target-viewer")
    project = make_project(owner, project_id="viewer-api-project", title="Viewer API Project")
    add_project_member(project, viewer, role="viewer")

    response = client.post(
        f"/api/projects/{project.project_id}/members",
        json={"email": teammate.email, "role": "viewer"},
        cookies=auth_cookie_for(viewer),
    )

    assert response.status_code == 403


def test_owner_project_detail_shows_member_section(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-ui")
    project = make_project(owner, project_id="member-ui-project", title="Member UI Project")

    response = client.get(
        f"/projects/{project.project_id}",
        cookies=auth_cookie_for(owner),
    )

    assert "项目成员" in response.text
