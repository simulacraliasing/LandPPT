from landppt.services.user_config_service import UserConfigService


def test_non_admin_user_can_read_own_config(
    client,
    db_session,
    make_user,
    auth_cookie_for,
):
    owner = make_user("config-owner-a")
    other = make_user("config-owner-b")
    service = UserConfigService(db_session)
    service.update_config(
        owner,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "owner-only-key",
        },
    )

    response = client.get("/api/config/all", cookies=auth_cookie_for(other))

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["config"]["openai_api_key"] != "owner-only-key"


def test_non_admin_user_can_update_own_config(
    client,
    db_session,
    make_user,
    auth_cookie_for,
):
    user = make_user("config-writer")

    response = client.post(
        "/api/config/all",
        json={
            "config": {
                "default_ai_provider": "openai",
                "openai_api_key": "writer-key",
                "enable_streaming": False,
            }
        },
        cookies=auth_cookie_for(user),
    )

    assert response.status_code == 200
    stored = UserConfigService(db_session).get_all_config(user)
    assert stored["openai_api_key"] == "writer-key"
    assert stored["enable_streaming"] is False


def test_default_provider_updates_only_current_user(
    client,
    db_session,
    make_user,
    auth_cookie_for,
):
    user = make_user("provider-user")
    other = make_user("provider-other")

    response = client.post(
        "/api/config/default-provider",
        json={"provider": "deepseek"},
        cookies=auth_cookie_for(user),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["current_provider"] == "deepseek"

    service = UserConfigService(db_session)
    assert service.get_all_config(user)["default_ai_provider"] == "deepseek"
    assert service.get_all_config(other)["default_ai_provider"] != "deepseek"
