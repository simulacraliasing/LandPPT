import os
import json

import pytest

from landppt.auth.project_access import reset_current_actor, set_current_actor
from landppt.api.models import CompletionRequest, PPTProject
from landppt.services.ai_service import AIService
from landppt.services.deep_research_service import DEEPResearchService
from landppt.services.enhanced_ppt_service import EnhancedPPTService
from landppt.services.global_master_template_service import GlobalMasterTemplateService
from landppt.services.image.config.image_config import get_image_config
from landppt.services.image.image_service import get_image_service
from landppt.services.ppt_image_processor import PPTImageProcessor
from landppt.services.research.content_extractor import WebContentExtractor
from landppt.services.research.enhanced_research_service import EnhancedResearchService
from landppt.services.speech_script_service import SpeechScriptCustomization, SpeechScriptService
from landppt.services.user_config_service import UserConfigService
from landppt.web import routes as web_routes


class DummyTavilyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key


class DummyResponse:
    def __init__(self, content: str = "ok"):
        self.content = content


class DummyTextProvider:
    def __init__(self, content: str = "ok"):
        self.last_kwargs = None
        self.content = content

    async def text_completion(self, **kwargs):
        self.last_kwargs = kwargs
        return DummyResponse(self.content)

    async def chat_completion(self, **kwargs):
        self.last_kwargs = kwargs
        return DummyResponse(self.content)


class DummyStreamingTemplateProvider:
    def __init__(self):
        self.calls = []

    async def stream_text_completion(self, **kwargs):
        self.calls.append(("stream_text_completion", kwargs))
        yield "```html\n<!DOCTYPE html><html><head><title>Template</title></head><body><main>Template</main></body></html>\n```"

    async def stream_chat_completion(self, **kwargs):
        self.calls.append(("stream_chat_completion", kwargs))
        yield "```html\n<!DOCTYPE html><html><head><title>Template</title></head><body><main>Template</main></body></html>\n```"


def test_deep_research_service_uses_current_users_runtime_config(db_session, make_user, monkeypatch):
    monkeypatch.setattr(
        "landppt.services.deep_research_service.TavilyClient",
        DummyTavilyClient,
    )

    alice = make_user("research-alice")
    bob = make_user("research-bob")
    service = UserConfigService(db_session)

    service.update_config(
        alice,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "alice-openai-key",
            "tavily_api_key": "alice-tavily-key",
            "tavily_max_results": 3,
            "tavily_search_depth": "basic",
        },
    )
    service.update_config(
        bob,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "bob-openai-key",
            "tavily_api_key": "bob-tavily-key",
            "tavily_max_results": 9,
            "tavily_search_depth": "advanced",
        },
    )

    research_service = DEEPResearchService()

    alice_token = set_current_actor(alice)
    try:
        alice_status = research_service.get_status()
        alice_client = research_service.tavily_client
    finally:
        reset_current_actor(alice_token)

    bob_token = set_current_actor(bob)
    try:
        bob_status = research_service.get_status()
        bob_client = research_service.tavily_client
    finally:
        reset_current_actor(bob_token)

    assert alice_client.api_key == "alice-tavily-key"
    assert alice_status["max_results"] == 3
    assert alice_status["search_depth"] == "basic"

    assert bob_client.api_key == "bob-tavily-key"
    assert bob_status["max_results"] == 9
    assert bob_status["search_depth"] == "advanced"


def test_enhanced_research_service_status_follows_current_user(db_session, make_user):
    alice = make_user("enhanced-alice")
    bob = make_user("enhanced-bob")
    service = UserConfigService(db_session)

    service.update_config(
        alice,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "alice-openai-key",
            "research_provider": "tavily",
            "tavily_api_key": "alice-tavily-key",
            "research_enable_content_extraction": True,
            "research_max_content_length": 4000,
        },
    )
    service.update_config(
        bob,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "bob-openai-key",
            "research_provider": "searxng",
            "searxng_host": "https://search.bob.example",
            "research_enable_content_extraction": False,
            "research_max_content_length": 1800,
        },
    )

    enhanced_service = EnhancedResearchService()

    alice_token = set_current_actor(alice)
    try:
        alice_status = enhanced_service.get_status()
    finally:
        reset_current_actor(alice_token)

    bob_token = set_current_actor(bob)
    try:
        bob_status = enhanced_service.get_status()
    finally:
        reset_current_actor(bob_token)

    assert alice_status["configuration"]["research_provider"] == "tavily"
    assert alice_status["configuration"]["enable_content_extraction"] is True
    assert alice_status["configuration"]["max_content_length"] == 4000
    assert alice_status["providers"]["tavily"] is True

    assert bob_status["configuration"]["research_provider"] == "searxng"
    assert bob_status["configuration"]["enable_content_extraction"] is False
    assert bob_status["configuration"]["max_content_length"] == 1800
    assert bob_status["providers"]["searxng"] is True


def test_web_content_extractor_uses_current_users_limits(db_session, make_user):
    alice = make_user("extractor-alice")
    bob = make_user("extractor-bob")
    service = UserConfigService(db_session)

    service.update_config(
        alice,
        {
            "research_extraction_timeout": 11,
            "research_max_content_length": 2100,
        },
    )
    service.update_config(
        bob,
        {
            "research_extraction_timeout": 29,
            "research_max_content_length": 3900,
        },
    )

    extractor = WebContentExtractor()

    alice_token = set_current_actor(alice)
    try:
        alice_status = extractor.get_status()
    finally:
        reset_current_actor(alice_token)

    bob_token = set_current_actor(bob)
    try:
        bob_status = extractor.get_status()
    finally:
        reset_current_actor(bob_token)

    assert alice_status["timeout"] == 11
    assert alice_status["max_content_length"] == 2100
    assert bob_status["timeout"] == 29
    assert bob_status["max_content_length"] == 3900


def test_image_runtime_config_and_service_are_isolated_per_user(db_session, make_user):
    alice = make_user("image-alice")
    bob = make_user("image-bob")
    service = UserConfigService(db_session)

    service.update_config(
        alice,
        {
            "default_network_search_provider": "unsplash",
            "unsplash_access_key": "alice-unsplash-key",
            "default_ai_image_provider": "openai_image",
            "openai_image_api_key": "alice-image-key",
            "openai_image_model": "gpt-image-alice",
        },
    )
    service.update_config(
        bob,
        {
            "default_network_search_provider": "searxng",
            "searxng_host": "https://search.bob.example",
            "default_ai_image_provider": "gemini",
            "gemini_image_api_key": "bob-gemini-key",
            "gemini_image_model": "gemini-image-bob",
        },
    )

    alice_token = set_current_actor(alice)
    try:
        alice_config = get_image_config()
        alice_image_service = get_image_service()
    finally:
        reset_current_actor(alice_token)

    bob_token = set_current_actor(bob)
    try:
        bob_config = get_image_config()
        bob_image_service = get_image_service()
    finally:
        reset_current_actor(bob_token)

    assert alice_config.get_provider_config("unsplash")["api_key"] == "alice-unsplash-key"
    assert alice_config.get_provider_config("openai_image")["api_key"] == "alice-image-key"
    assert alice_config.should_enable_search_provider("unsplash") is True

    assert bob_config.get_provider_config("searxng")["host"] == "https://search.bob.example"
    assert bob_config.get_provider_config("gemini")["api_key"] == "bob-gemini-key"
    assert bob_config.should_enable_search_provider("searxng") is True

    assert alice_image_service.config["openai_image"]["api_key"] == "alice-image-key"
    assert bob_image_service.config["gemini"]["api_key"] == "bob-gemini-key"
    assert alice_image_service.config["openai_image"]["api_key"] != bob_image_service.config["openai_image"]["api_key"]


@pytest.mark.asyncio
async def test_ppt_image_processor_reads_current_users_image_settings(db_session, make_user, monkeypatch):
    user = make_user("ppt-image-owner")
    UserConfigService(db_session).update_config_by_category(
        user,
        "image_service",
        {
            "enable_image_service": True,
            "enable_local_images": True,
        },
    )

    processor = PPTImageProcessor(image_service=object(), ai_provider=object())
    analyze_called = False

    async def fake_analyze(*args, **kwargs):
        nonlocal analyze_called
        analyze_called = True
        return None

    monkeypatch.setattr(processor, "_ai_analyze_image_requirements", fake_analyze)

    token = set_current_actor(user)
    try:
        await processor.process_slide_image(
            {"title": "Slide 1", "content_points": ["A", "B"]},
            {"project_topic": "Internal", "project_scenario": "general"},
            1,
            3,
        )
    finally:
        reset_current_actor(token)

    assert analyze_called is True


@pytest.mark.asyncio
async def test_ai_service_uses_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("ai-service-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 321,
            "temperature": 0.25,
            "top_p": 0.55,
        },
    )

    dummy_provider = DummyTextProvider()
    service = AIService()
    monkeypatch.setattr(AIService, "ai_provider", property(lambda self: dummy_provider))

    token = set_current_actor(user)
    try:
        request = CompletionRequest(
            model="test-model",
            prompt="hello",
            max_tokens=None,
            temperature=None,
            top_p=None,
        )
        await service.handle_general_completion_request(request)
    finally:
        reset_current_actor(token)

    assert dummy_provider.last_kwargs["max_tokens"] == 321
    assert dummy_provider.last_kwargs["temperature"] == 0.25
    assert dummy_provider.last_kwargs["top_p"] == 0.55


@pytest.mark.asyncio
async def test_speech_script_service_uses_current_users_generation_params(db_session, make_user):
    user = make_user("speech-script-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 420,
            "temperature": 0.33,
        },
    )

    dummy_provider = DummyTextProvider()
    service = SpeechScriptService()
    service.ai_provider = dummy_provider
    service.provider_settings = None

    token = set_current_actor(user)
    try:
        project = PPTProject(
            project_id="speech-project",
            title="Speech Project",
            scenario="general",
            topic="Internal demo",
            slides_data=[{"title": "Intro", "html_content": "<p>Hello</p>"}],
        )
        await service._generate_script_for_slide(
            slide=project.slides_data[0],
            slide_index=0,
            total_slides=1,
            project=project,
            previous_slide_context="",
            customization=SpeechScriptCustomization(),
        )
    finally:
        reset_current_actor(token)

    assert dummy_provider.last_kwargs["max_tokens"] == 420
    assert dummy_provider.last_kwargs["temperature"] == 0.33


def test_speech_script_service_fallback_model_follows_current_user_role_config(db_session, make_user, monkeypatch):
    user = make_user("speech-script-fallback-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "deepseek",
            "deepseek_api_key": "user-deepseek-key",
            "deepseek_model": "deepseek-default-user",
            "speech_script_model_provider": "deepseek",
            "speech_script_model_name": "deepseek-speech-user",
            "openai_model": "should-not-be-used",
        },
    )

    provider_marker = object()

    def fail_get_role_provider(_role):
        raise RuntimeError("role provider unavailable")

    monkeypatch.setattr("landppt.services.speech_script_service.get_role_provider", fail_get_role_provider)
    monkeypatch.setattr("landppt.services.speech_script_service.get_ai_provider", lambda: provider_marker)

    token = set_current_actor(user)
    try:
        service = SpeechScriptService()
    finally:
        reset_current_actor(token)

    assert service.ai_provider is provider_marker
    assert service.provider_settings["provider"] == "deepseek"
    assert service.provider_settings["model"] == "deepseek-speech-user"


@pytest.mark.asyncio
async def test_speech_script_service_closing_remarks_returns_generated_content(db_session, make_user):
    user = make_user("speech-script-closing-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 200,
            "temperature": 0.41,
        },
    )

    dummy_provider = DummyTextProvider("closing remarks")
    service = SpeechScriptService()
    service.ai_provider = dummy_provider
    service.provider_settings = None

    project = PPTProject(
        project_id="speech-closing-project",
        title="Speech Closing Project",
        scenario="general",
        topic="Closing Demo",
        slides_data=[{"title": "Summary", "html_content": "<p>Done</p>"}],
    )

    token = set_current_actor(user)
    try:
        closing = await service._generate_closing_remarks(
            project,
            SpeechScriptCustomization(),
        )
    finally:
        reset_current_actor(token)

    assert closing == "closing remarks"
    assert dummy_provider.last_kwargs["max_tokens"] == 100
    assert dummy_provider.last_kwargs["temperature"] == 0.41


@pytest.mark.asyncio
async def test_enhanced_ppt_service_uses_current_users_generation_params(db_session, make_user):
    user = make_user("enhanced-ppt-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 654,
            "temperature": 0.28,
        },
    )

    service = EnhancedPPTService.__new__(EnhancedPPTService)
    service.provider_name = None
    service._create_slide_content_prompt = lambda *args, **kwargs: "slide prompt"
    captured = {}

    async def fake_text_completion(role, *, prompt, **kwargs):
        captured["role"] = role
        captured["prompt"] = prompt
        captured["kwargs"] = kwargs
        return DummyResponse("generated slide content")

    service._text_completion_for_role = fake_text_completion

    token = set_current_actor(user)
    try:
        content = await service.generate_slide_content("Intro", "general", "Internal", "zh")
    finally:
        reset_current_actor(token)

    assert content == "generated slide content"
    assert captured["role"] == "slide_generation"
    assert captured["kwargs"]["max_tokens"] == 654
    assert captured["kwargs"]["temperature"] == 0.28


def test_enhanced_ppt_service_ai_provider_follows_current_user_provider(db_session, make_user, monkeypatch):
    user = make_user("enhanced-ppt-provider")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "deepseek",
            "deepseek_api_key": "user-deepseek-key",
            "deepseek_model": "deepseek-chat-user",
        },
    )

    captured = {}
    marker = object()

    def fake_get_ai_provider(provider_name=None):
        captured["provider_name"] = provider_name
        return marker

    monkeypatch.setattr("landppt.services.enhanced_ppt_service.get_ai_provider", fake_get_ai_provider)

    service = EnhancedPPTService.__new__(EnhancedPPTService)
    service.provider_name = None

    token = set_current_actor(user)
    try:
        provider = service.ai_provider
    finally:
        reset_current_actor(token)

    assert provider is marker
    assert captured["provider_name"] is None


def test_enhanced_ppt_service_configures_summeryanyfile_from_current_user(db_session, make_user, monkeypatch):
    user = make_user("summeryanyfile-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "deepseek",
            "deepseek_api_key": "user-deepseek-key",
            "deepseek_base_url": "https://deepseek.user.example/v1",
            "deepseek_model": "deepseek-chat-user",
            "outline_model_provider": "deepseek",
            "outline_model_name": "deepseek-outline-user",
            "max_tokens": 777,
            "temperature": 0.19,
            "mineru_api_key": "mineru-user-key",
            "mineru_base_url": "https://mineru.user.example/api",
        },
    )

    for key in (
        "MINERU_API_KEY",
        "MINERU_BASE_URL",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "MAX_TOKENS",
        "TEMPERATURE",
        "OPENAI_USE_RESPONSES_API",
        "OPENAI_ENABLE_REASONING",
        "OPENAI_REASONING_EFFORT",
    ):
        monkeypatch.delenv(key, raising=False)

    service = EnhancedPPTService.__new__(EnhancedPPTService)
    service.provider_name = None

    token = set_current_actor(user)
    try:
        service._configure_summeryfile_api(object(), role="outline")
    finally:
        reset_current_actor(token)

    assert os.environ["MINERU_API_KEY"] == "mineru-user-key"
    assert os.environ["MINERU_BASE_URL"] == "https://mineru.user.example/api"
    assert os.environ["OPENAI_API_KEY"] == "user-deepseek-key"
    assert os.environ["OPENAI_BASE_URL"] == "https://deepseek.user.example/v1"
    assert os.environ["OPENAI_MODEL"] == "deepseek-outline-user"
    assert os.environ["MAX_TOKENS"] == "777"
    assert os.environ["TEMPERATURE"] == "0.19"


@pytest.mark.asyncio
async def test_global_master_template_stream_uses_current_users_text_generation_params(db_session, make_user, monkeypatch):
    user = make_user("template-stream-text")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 888,
            "temperature": 0.21,
        },
    )

    provider = DummyStreamingTemplateProvider()
    service = GlobalMasterTemplateService()
    monkeypatch.setattr(service, "_get_template_role_provider", lambda: (provider, {"model": "template-user-model"}))

    async def fake_sleep(_):
        return None

    monkeypatch.setattr("asyncio.sleep", fake_sleep)

    token = set_current_actor(user)
    try:
        events = [event async for event in service.generate_template_with_ai_stream("internal deck", "Team Template")]
    finally:
        reset_current_actor(token)

    assert events[-1]["type"] == "complete"
    assert provider.calls[0][0] == "stream_text_completion"
    assert provider.calls[0][1]["max_tokens"] == 888
    assert provider.calls[0][1]["temperature"] == 0.21
    assert provider.calls[0][1]["model"] == "template-user-model"


@pytest.mark.asyncio
async def test_global_master_template_stream_uses_current_users_multimodal_params(db_session, make_user, monkeypatch):
    user = make_user("template-stream-image")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 932,
            "temperature": 0.17,
        },
    )

    provider = DummyStreamingTemplateProvider()
    service = GlobalMasterTemplateService()
    monkeypatch.setattr(service, "_get_template_role_provider", lambda: (provider, {"model": "template-vision-model"}))

    async def fake_sleep(_):
        return None

    monkeypatch.setattr("asyncio.sleep", fake_sleep)

    token = set_current_actor(user)
    try:
        events = [
            event
            async for event in service.generate_template_with_ai_stream(
                "internal deck",
                "Team Template",
                generation_mode="reference_style",
                reference_image={"data": "ZmFrZQ==", "type": "image/png"},
            )
        ]
    finally:
        reset_current_actor(token)

    assert provider.calls[0][0] == "stream_chat_completion"
    assert provider.calls[0][1]["max_tokens"] == 932
    assert provider.calls[0][1]["temperature"] == 0.17
    assert provider.calls[0][1]["model"] == "template-vision-model"
    assert events[0]["type"] == "thinking"


@pytest.mark.asyncio
async def test_global_master_template_adjust_stream_uses_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("template-adjust-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 701,
            "temperature": 0.26,
        },
    )

    provider = DummyStreamingTemplateProvider()
    service = GlobalMasterTemplateService()
    monkeypatch.setattr(service, "_get_template_role_provider", lambda: (provider, {"model": "template-adjust-model"}))

    async def fake_sleep(_):
        return None

    monkeypatch.setattr("asyncio.sleep", fake_sleep)

    token = set_current_actor(user)
    try:
        events = [
            event async for event in service.adjust_template_with_ai_stream(
                "<!DOCTYPE html><html><head><title>Old</title></head><body></body></html>",
                "把标题改成左对齐",
            )
        ]
    finally:
        reset_current_actor(token)

    assert events[-1]["type"] == "complete"
    assert provider.calls[0][0] == "stream_text_completion"
    assert provider.calls[0][1]["max_tokens"] == 701
    assert provider.calls[0][1]["temperature"] == 0.26
    assert provider.calls[0][1]["model"] == "template-adjust-model"


@pytest.mark.asyncio
async def test_ppt_image_processor_uses_current_users_image_prompt_model(db_session, make_user):
    user = make_user("image-prompt-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "image_prompt_model_provider": "openai",
            "image_prompt_model_name": "image-prompt-user-model",
        },
    )

    dummy_provider = DummyTextProvider()
    processor = PPTImageProcessor(image_service=object(), ai_provider=dummy_provider)

    token = set_current_actor(user)
    try:
        await processor._text_completion(prompt="hello")
    finally:
        reset_current_actor(token)

    assert dummy_provider.last_kwargs["model"] == "image-prompt-user-model"


@pytest.mark.asyncio
async def test_ai_slide_edit_route_uses_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("route-slide-edit-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 543,
            "temperature": 0.44,
            "top_p": 0.66,
        },
    )

    provider = DummyTextProvider("edited response")
    monkeypatch.setattr(
        "landppt.web.routes.get_role_provider",
        lambda role: (provider, {"model": "editor-user-model"}),
    )

    request = web_routes.AISlideEditRequest(
        slideIndex=1,
        slideTitle="Intro",
        slideContent="<p>Hello</p>",
        userRequest="把标题更专业",
        projectInfo={"title": "Team Deck", "scenario": "internal"},
    )

    token = set_current_actor(user)
    try:
        response = await web_routes.ai_slide_edit(request, user=user)
    finally:
        reset_current_actor(token)

    assert response["success"] is True
    assert provider.last_kwargs["max_tokens"] == 543
    assert provider.last_kwargs["temperature"] == 0.44
    assert provider.last_kwargs["top_p"] == 0.66
    assert provider.last_kwargs["model"] == "editor-user-model"


@pytest.mark.asyncio
async def test_ai_slide_edit_stream_route_uses_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("route-slide-edit-stream-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 654,
            "temperature": 0.23,
            "top_p": 0.61,
        },
    )

    provider = DummyStreamingTemplateProvider()
    monkeypatch.setattr(
        "landppt.web.routes.get_role_provider",
        lambda role: (provider, {"model": "editor-stream-model"}),
    )

    request = web_routes.AISlideEditRequest(
        slideIndex=1,
        slideTitle="Intro",
        slideContent="<p>Hello</p>",
        userRequest="改成更商务",
        projectInfo={"title": "Team Deck", "scenario": "internal"},
    )

    token = set_current_actor(user)
    try:
        response = await web_routes.ai_slide_edit_stream(request, user=user)
        events = [chunk async for chunk in response.body_iterator]
    finally:
        reset_current_actor(token)

    assert events
    assert provider.calls[0][0] == "stream_chat_completion"
    assert provider.calls[0][1]["max_tokens"] == 654
    assert provider.calls[0][1]["temperature"] == 0.23
    assert provider.calls[0][1]["top_p"] == 0.61
    assert provider.calls[0][1]["model"] == "editor-stream-model"


@pytest.mark.asyncio
async def test_ai_optimize_outline_route_uses_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("route-outline-optimize-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 432,
            "temperature": 0.18,
            "top_p": 0.57,
        },
    )

    provider = DummyTextProvider('{"title":"Optimized","slides":[],"metadata":{"optimized":true}}')
    monkeypatch.setattr(
        "landppt.web.routes.get_role_provider",
        lambda role: (provider, {"model": "outline-user-model"}),
    )

    request = web_routes.OutlineAIOptimizeRequest(
        outline_content=json.dumps({"title": "Draft", "slides": [], "metadata": {"language": "zh"}}, ensure_ascii=False),
        user_request="更适合内部汇报",
        project_info={"scenario": "internal", "target_audience": "团队"},
    )

    token = set_current_actor(user)
    try:
        response = await web_routes.ai_optimize_outline(request, user=user)
    finally:
        reset_current_actor(token)

    assert response["success"] is True
    assert provider.last_kwargs["max_tokens"] == 432
    assert provider.last_kwargs["temperature"] == 0.18
    assert provider.last_kwargs["top_p"] == 0.57
    assert provider.last_kwargs["model"] == "outline-user-model"


@pytest.mark.asyncio
async def test_ai_enhance_bullet_routes_use_current_users_generation_params(db_session, make_user, monkeypatch):
    user = make_user("route-bullet-enhance-user")
    UserConfigService(db_session).update_config(
        user,
        {
            "default_ai_provider": "openai",
            "openai_api_key": "user-openai-key",
            "max_tokens": 501,
            "temperature": 0.27,
            "top_p": 0.73,
        },
    )

    single_provider = DummyTextProvider("增强后的单个要点内容")
    all_provider = DummyTextProvider("市场份额扩大到18%\n渠道效率提升30%")
    provider_queue = [(single_provider, {"model": "outline-single-model"}), (all_provider, {"model": "outline-all-model"})]

    def fake_get_role_provider(_role):
        return provider_queue.pop(0)

    monkeypatch.setattr("landppt.web.routes.get_role_provider", fake_get_role_provider)

    request = web_routes.AIBulletPointEnhanceRequest(
        slideIndex=2,
        slideTitle="Key Points",
        slideContent="<ul><li>A</li><li>B</li></ul>",
        userRequest="增强表达",
        projectInfo={"title": "Team Deck", "topic": "增长", "scenario": "internal"},
        contextInfo={
            "originalBulletPoint": "原始要点",
            "otherBulletPoints": ["其他要点"],
            "pointIndex": 0,
            "allBulletPoints": ["原始要点", "第二个要点"],
            "totalPoints": 2,
        },
    )

    token = set_current_actor(user)
    try:
        single_response = await web_routes.ai_enhance_bullet_point(request, user=user)
        all_response = await web_routes.ai_enhance_all_bullet_points(request, user=user)
    finally:
        reset_current_actor(token)

    assert single_response["success"] is True
    assert single_provider.last_kwargs["max_tokens"] == 250
    assert single_provider.last_kwargs["temperature"] == 0.27
    assert single_provider.last_kwargs["top_p"] == 0.73
    assert single_provider.last_kwargs["model"] == "outline-single-model"

    assert all_response["success"] is True
    assert all_provider.last_kwargs["max_tokens"] == 501
    assert all_provider.last_kwargs["temperature"] == 0.27
    assert all_provider.last_kwargs["top_p"] == 0.73
    assert all_provider.last_kwargs["model"] == "outline-all-model"
