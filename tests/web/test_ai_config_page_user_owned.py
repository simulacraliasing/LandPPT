from landppt.services.user_config_service import UserConfigService


def test_ai_config_page_uses_personal_copy(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("config-ui")

    response = client.get("/ai-config", cookies=auth_cookie_for(user))

    assert response.status_code == 200
    assert "我的 AI 配置" in response.text
    assert "仅对当前账号生效" in response.text
    assert "系统配置管理" not in response.text


def test_ai_config_page_reads_current_users_config(
    client,
    db_session,
    make_user,
    auth_cookie_for,
):
    user = make_user("config-ui-owner")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "owner-page-key",
        },
    )

    response = client.get("/ai-config", cookies=auth_cookie_for(user))

    assert response.status_code == 200
    assert "owner-page-key" in response.text


def test_dashboard_shows_ai_setup_hint_when_user_config_missing(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("dashboard-config-hint")

    response = client.get("/dashboard", cookies=auth_cookie_for(user))

    assert response.status_code == 200
    assert "请先前往 /ai-config 完成个人 AI 配置" in response.text
    assert "去配置我的 AI" in response.text


def test_projects_list_shows_ai_setup_hint_when_user_config_missing(
    client,
    make_user,
    auth_cookie_for,
):
    user = make_user("projects-config-hint")

    response = client.get("/projects", cookies=auth_cookie_for(user))

    assert response.status_code == 200
    assert "请先前往 /ai-config 完成个人 AI 配置" in response.text
