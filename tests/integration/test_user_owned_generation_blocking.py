from landppt.services.user_config_service import UserConfigService


def test_shared_project_generation_uses_requesting_users_config(
    client,
    db_session,
    make_user,
    make_project,
    add_project_member,
    auth_cookie_for,
):
    owner = make_user("owner-runtime")
    editor = make_user("editor-runtime")
    project = make_project(owner, project_id="runtime-project", title="Runtime Project")
    project.confirmed_requirements = {
        "topic": "Team Runtime Topic",
        "target_audience": "内部团队",
        "ppt_style": "general",
    }
    db_session.add(project)
    db_session.commit()
    add_project_member(project, editor, role="editor")

    service = UserConfigService(db_session)
    service.update_config(
        owner,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "owner-only-runtime-key",
        },
    )

    response = client.post(
        f"/projects/{project.project_id}/generate-outline",
        cookies=auth_cookie_for(editor),
    )

    assert response.status_code in {200, 400, 403}
    payload = response.json()
    assert "/ai-config" in (payload.get("error") or payload.get("detail") or "")


def test_research_requires_personal_provider_config(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("research-user")

    response = client.post(
        "/api/research/conduct",
        params={"topic": "Team research", "language": "zh"},
        cookies=auth_cookie_for(user),
    )

    assert response.status_code in {400, 403}
    assert "/ai-config" in response.json()["detail"]


def test_image_search_requires_personal_provider_key(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("image-user")

    response = client.post(
        "/api/image/generate",
        json={"prompt": "A modern office collaboration scene"},
        cookies=auth_cookie_for(user),
    )

    assert response.status_code in {400, 403}
    assert "/ai-config" in response.json()["detail"]
