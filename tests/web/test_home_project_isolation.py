def test_home_redirect_uses_current_users_projects_only(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("home-owner")
    newcomer = make_user("home-newcomer")
    make_project(owner, project_id="owner-home-project", title="Owner Home Project")

    response = client.get(
        "/home",
        cookies=auth_cookie_for(newcomer),
        follow_redirects=False,
    )

    assert response.status_code == 200
    assert "LandPPT" in response.text
