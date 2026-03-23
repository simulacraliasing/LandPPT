def test_foreign_user_cannot_open_project_detail(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-detail")
    stranger = make_user("stranger-detail")
    project = make_project(owner, project_id="private-project", title="Private Project")

    response = client.get(f"/projects/{project.project_id}", cookies=auth_cookie_for(stranger))

    assert response.status_code == 403


def test_foreign_user_cannot_generate_share_link(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-share")
    stranger = make_user("stranger-share")
    project = make_project(owner, project_id="share-project", title="Share Project")

    response = client.post(
        f"/api/projects/{project.project_id}/share/generate",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403
