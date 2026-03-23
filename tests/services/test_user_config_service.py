import pytest

from landppt.database.models import UserSettings
from landppt.services.user_config_service import UserConfigService


def test_get_or_create_user_settings_creates_single_record(db_session, make_user):
    user = make_user("config-owner")
    service = UserConfigService(db_session)

    first = service.get_or_create_settings(user)
    second = service.get_or_create_settings(user)

    assert first.user_id == user.id
    assert second.id == first.id
    assert db_session.query(UserSettings).filter_by(user_id=user.id).count() == 1


def test_user_config_persists_and_updates(db_session, make_user):
    user = make_user("config-updater")
    service = UserConfigService(db_session)

    service.update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "enable_streaming": False,
        },
    )
    service.update_config_by_category(
        user,
        "ai_providers",
        {
            "openai_model": "gpt-4.1-mini",
        },
    )

    reloaded_service = UserConfigService(db_session)
    all_config = reloaded_service.get_all_config(user)
    ai_config = reloaded_service.get_config_by_category(user, "ai_providers")

    assert all_config["default_ai_provider"] == "openai"
    assert all_config["openai_api_key"] == "user-openai-key"
    assert all_config["enable_streaming"] is False
    assert ai_config["openai_model"] == "gpt-4.1-mini"


def test_user_config_only_exposes_user_editable_keys(db_session, make_user):
    user = make_user("user-only-keys")
    service = UserConfigService(db_session)

    all_config = service.get_all_config(user)
    app_config = service.get_config_by_category(user, "app_config")

    assert "secret_key" not in all_config
    assert "database_url" not in all_config
    assert "host" not in all_config
    assert "smtp_host" not in all_config
    assert app_config == {}


def test_generation_readiness_requires_personal_provider_key(db_session, make_user):
    user = make_user("missing-personal-key")
    service = UserConfigService(db_session)

    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_generation_ready(user)


def test_generation_readiness_does_not_fallback_to_global_config(db_session, make_user, monkeypatch):
    user = make_user("no-fallback")
    service = UserConfigService(db_session)
    monkeypatch.setenv("OPENAI_API_KEY", "shared-global-key")

    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_generation_ready(user)


def test_research_and_image_readiness_require_personal_config(db_session, make_user):
    user = make_user("missing-research-image")
    service = UserConfigService(db_session)

    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_research_ready(user)

    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_image_ready(user, mode="search")


def test_image_generation_readiness_requires_personal_provider_key(db_session, make_user):
    user = make_user("missing-image-generate-key")
    service = UserConfigService(db_session)

    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_image_ready(user, mode="generate")


def test_unknown_image_providers_are_blocked(db_session, make_user):
    user = make_user("unknown-image-provider")
    service = UserConfigService(db_session)

    service.update_config_by_category(
        user,
        "image_service",
        {"default_network_search_provider": "unknown-search-provider"},
    )
    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_image_ready(user, mode="search")

    service.update_config_by_category(
        user,
        "image_service",
        {"default_ai_image_provider": "unknown-generate-provider"},
    )
    with pytest.raises(ValueError, match="/ai-config"):
        service.ensure_image_ready(user, mode="generate")


def test_searxng_host_can_be_updated_and_read_via_generation_params(db_session, make_user):
    user = make_user("research-searxng-generation")
    service = UserConfigService(db_session)
    host = "https://search.example.org"

    service.update_config_by_category(
        user,
        "generation_params",
        {"searxng_host": host},
    )

    generation_config = service.get_config_by_category(user, "generation_params")
    settings = service.get_or_create_settings(user)

    assert generation_config["searxng_host"] == host
    assert settings.research_config["searxng_host"] == host
