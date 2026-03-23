"""
User-scoped configuration service.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth.project_access import get_current_actor
from ..core.config import ai_config
from ..database.database import SessionLocal
from ..database.models import User, UserSettings
from .config_service import ConfigService, get_config_service

T = TypeVar("T")


class UserConfigService:
    """Manage user-owned AI/image/research configuration."""

    READINESS_HINT = "请先前往 /ai-config 完成个人 AI 配置"
    _PROVIDER_FIELD_MAP = {
        "openai": {
            "api_key": "openai_api_key",
            "base_url": "openai_base_url",
            "model": "openai_model",
            "use_responses_api": "openai_use_responses_api",
            "enable_reasoning": "openai_enable_reasoning",
            "reasoning_effort": "openai_reasoning_effort",
        },
        "deepseek": {
            "api_key": "deepseek_api_key",
            "base_url": "deepseek_base_url",
            "model": "deepseek_model",
        },
        "kimi": {
            "api_key": "kimi_api_key",
            "base_url": "kimi_base_url",
            "model": "kimi_model",
        },
        "minimax": {
            "api_key": "minimax_api_key",
            "base_url": "minimax_base_url",
            "model": "minimax_model",
        },
        "anthropic": {
            "api_key": "anthropic_api_key",
            "base_url": "anthropic_base_url",
            "model": "anthropic_model",
        },
        "google": {
            "api_key": "google_api_key",
            "base_url": "google_base_url",
            "model": "google_model",
        },
        "gemini": {
            "api_key": "google_api_key",
            "base_url": "google_base_url",
            "model": "google_model",
        },
        "ollama": {
            "base_url": "ollama_base_url",
            "model": "ollama_model",
        },
        "302ai": {
            "api_key": "302ai_api_key",
            "base_url": "302ai_base_url",
            "model": "302ai_model",
        },
    }
    _RESEARCH_KEYS = {
        "research_provider",
        "tavily_api_key",
        "tavily_max_results",
        "tavily_search_depth",
        "searxng_host",
        "searxng_max_results",
        "searxng_language",
        "searxng_timeout",
        "research_enable_content_extraction",
        "research_max_content_length",
        "research_extraction_timeout",
        "mineru_api_key",
        "mineru_base_url",
        "apryse_license_key",
    }

    def __init__(self, db: Session, config_service: Optional[ConfigService] = None):
        self.db = db
        self.config_service = config_service or get_config_service()

    def get_or_create_settings(self, user: User) -> UserSettings:
        settings = self.db.query(UserSettings).filter(UserSettings.user_id == user.id).one_or_none()
        if settings:
            return settings

        settings = UserSettings(
            user_id=user.id,
            ai_provider_config={},
            image_provider_config={},
            research_config={},
            feature_flags={},
        )
        self.db.add(settings)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(UserSettings).filter(UserSettings.user_id == user.id).one_or_none()
            if existing:
                return existing
            raise
        self.db.refresh(settings)
        return settings

    def get_all_config(self, user: User) -> Dict[str, Any]:
        defaults: Dict[str, Any] = {}
        for category in ConfigService.USER_EDITABLE_CATEGORIES:
            defaults.update(self.config_service.get_default_config(category))
        settings = self.get_or_create_settings(user)
        user_editable_keys = self.config_service.get_user_editable_keys()

        merged = dict(defaults)
        merged.update(self._as_dict(settings.ai_provider_config))
        merged.update(self._as_dict(settings.research_config))
        merged.update(self._as_dict(settings.image_provider_config))
        merged.update(self._as_dict(settings.feature_flags))
        return {
            key: value
            for key, value in merged.items()
            if key in user_editable_keys
        }

    def get_config_by_category(self, user: User, category: str) -> Dict[str, Any]:
        if category not in ConfigService.USER_EDITABLE_CATEGORIES:
            return {}

        schema = self.config_service.get_config_schema()
        all_config = self.get_all_config(user)
        user_editable_keys = self.config_service.get_user_editable_keys()
        return {
            key: all_config.get(key)
            for key, meta in schema.items()
            if self.config_service.key_belongs_to_category(key, category) and key in user_editable_keys
        }

    def update_config(self, user: User, payload: Dict[str, Any]) -> bool:
        errors = self.validate_config(payload)
        if errors:
            raise ValueError(self._first_error(errors))

        settings = self.get_or_create_settings(user)
        buckets = {
            "ai_provider_config": self._as_dict(settings.ai_provider_config),
            "research_config": self._as_dict(settings.research_config),
            "image_provider_config": self._as_dict(settings.image_provider_config),
            "feature_flags": self._as_dict(settings.feature_flags),
        }

        for key, value in payload.items():
            bucket = self._resolve_bucket_for_key(key)
            if bucket:
                buckets[bucket][key] = value

        settings.ai_provider_config = buckets["ai_provider_config"]
        settings.research_config = buckets["research_config"]
        settings.image_provider_config = buckets["image_provider_config"]
        settings.feature_flags = buckets["feature_flags"]

        self.db.add(settings)
        self.db.commit()
        self.db.refresh(settings)
        return True

    def update_config_by_category(self, user: User, category: str, payload: Dict[str, Any]) -> bool:
        errors = self.validate_config(payload, category=category)
        if errors:
            raise ValueError(self._first_error(errors))

        schema = self.config_service.get_config_schema()
        filtered = {
            key: value
            for key, value in payload.items()
            if key in schema and self.config_service.key_belongs_to_category(key, category)
        }
        return self.update_config(user, filtered)

    def validate_config(self, payload: Dict[str, Any], category: Optional[str] = None) -> Dict[str, Any]:
        errors = self.config_service.validate_config(payload)
        schema = self.config_service.get_config_schema()

        for key in payload:
            meta = schema.get(key)
            if not meta:
                continue

            key_category = meta["category"]
            if key_category not in ConfigService.USER_EDITABLE_CATEGORIES:
                self._append_error(errors, "unknown", f"Configuration key is not user-editable: {key}")
                continue

            if category and not self.config_service.key_belongs_to_category(key, category):
                self._append_error(
                    errors,
                    "unknown",
                    f"Configuration key does not belong to {category}: {key}",
                )

        return errors

    def reset_to_defaults(self, user: User, category: Optional[str] = None) -> bool:
        if category is not None and category not in ConfigService.USER_EDITABLE_CATEGORIES:
            return False

        payload: Dict[str, Any] = {}
        categories = [category] if category else list(ConfigService.USER_EDITABLE_CATEGORIES)
        for current_category in categories:
            payload.update(self.config_service.get_default_config(current_category))

        return self.update_config(user, payload)

    def ensure_generation_ready(self, user: User, provider_override: Optional[str] = None) -> None:
        config = self.get_all_config(user)
        provider = self._normalize_provider(provider_override or config.get("default_ai_provider") or "openai")

        if provider == "ollama":
            return

        provider_to_keys = {
            "openai": ("openai_api_key",),
            "deepseek": ("deepseek_api_key",),
            "kimi": ("kimi_api_key",),
            "minimax": ("minimax_api_key",),
            "anthropic": ("anthropic_api_key",),
            "google": ("google_api_key",),
            "302ai": ("302ai_api_key",),
        }
        required_keys = provider_to_keys.get(provider, (f"{provider}_api_key",))
        if not self._has_any_value(config, required_keys):
            raise ValueError(self.READINESS_HINT)

    def get_provider_config(self, user: User, provider: Optional[str] = None) -> Dict[str, Any]:
        config = self.get_all_config(user)
        normalized_provider = self._normalize_provider(provider or config.get("default_ai_provider") or "openai")
        field_map = self._PROVIDER_FIELD_MAP.get(normalized_provider, self._PROVIDER_FIELD_MAP["openai"])

        provider_config = {
            key: config.get(field_name)
            for key, field_name in field_map.items()
        }
        provider_config.update(
            {
                "max_tokens": config.get("max_tokens", ai_config.max_tokens),
                "temperature": config.get("temperature", ai_config.temperature),
                "top_p": config.get("top_p", ai_config.top_p),
            }
        )
        return provider_config

    def get_model_config_for_role(
        self,
        user: User,
        role: str,
        provider_override: Optional[str] = None,
    ) -> Dict[str, Optional[str]]:
        role_key = (role or "default").lower()
        if role_key not in ai_config.MODEL_ROLE_FIELDS:
            raise ValueError(f"Unknown model role: {role}")

        all_config = self.get_all_config(user)
        provider_field, model_field = ai_config.MODEL_ROLE_FIELDS[role_key]
        configured_provider = self._normalize_provider(all_config.get(provider_field))
        configured_model = self._normalize_optional_str(all_config.get(model_field))
        override_provider = self._normalize_provider(provider_override)

        effective_provider = override_provider or configured_provider or self._normalize_provider(
            all_config.get("default_ai_provider")
        ) or "openai"

        if override_provider:
            if override_provider == configured_provider and configured_model:
                effective_model = configured_model
            else:
                effective_model = self._get_default_model_for_provider(all_config, override_provider)
        else:
            effective_model = configured_model or self._get_default_model_for_provider(all_config, effective_provider)

        return {
            "role": role_key,
            "provider": effective_provider,
            "model": effective_model,
        }

    def get_readiness_summary(self, user: User) -> Dict[str, bool]:
        summary = {
            "ai_generation_ready": True,
            "research_ready": True,
            "image_ready": True,
        }
        try:
            self.ensure_generation_ready(user)
        except ValueError:
            summary["ai_generation_ready"] = False
        try:
            self.ensure_research_ready(user)
        except ValueError:
            summary["research_ready"] = False
        try:
            self.ensure_image_ready(user, mode="search")
        except ValueError:
            summary["image_ready"] = False
        return summary

    def ensure_research_ready(self, user: User) -> None:
        config = self.get_all_config(user)
        provider = str(config.get("research_provider") or "tavily").strip().lower()

        if provider in {"tavily", "both"} and not self._has_any_value(config, ("tavily_api_key",)):
            raise ValueError(self.READINESS_HINT)
        if provider in {"searxng", "both"} and not self._has_any_value(config, ("searxng_host",)):
            raise ValueError(self.READINESS_HINT)
        if provider not in {"tavily", "searxng", "both"}:
            raise ValueError(self.READINESS_HINT)

    def ensure_image_ready(self, user: User, mode: str = "search") -> None:
        config = self.get_all_config(user)
        normalized_mode = (mode or "search").strip().lower()

        if normalized_mode == "search":
            provider = str(config.get("default_network_search_provider") or "unsplash").strip().lower()
            provider_keys = {
                "unsplash": ("unsplash_access_key",),
                "pixabay": ("pixabay_api_key",),
                "searxng": ("searxng_host",),
            }
            required_keys = provider_keys.get(provider)
            if required_keys is None:
                raise ValueError(self.READINESS_HINT)
            if required_keys and not self._has_any_value(config, required_keys):
                raise ValueError(self.READINESS_HINT)
            return

        if normalized_mode != "generate":
            raise ValueError(self.READINESS_HINT)

        provider = str(config.get("default_ai_image_provider") or "dalle").strip().lower()
        provider_keys = {
            "dalle": ("openai_image_api_key", "openai_api_key_image"),
            "openai_image": ("openai_image_api_key", "openai_api_key_image"),
            "siliconflow": ("siliconflow_api_key",),
            "gemini": ("gemini_image_api_key",),
            "stability": ("stability_api_key",),
            "pollinations": ("pollinations_api_token",),
        }
        required_keys = provider_keys.get(provider)
        if required_keys is None:
            raise ValueError(self.READINESS_HINT)
        if required_keys and not self._has_any_value(config, required_keys):
            raise ValueError(self.READINESS_HINT)

    def _resolve_bucket_for_key(self, key: str) -> Optional[str]:
        if key in self._RESEARCH_KEYS and self.config_service.key_belongs_to_category(key, "generation_params"):
            return "research_config"

        schema = self.config_service.get_config_schema()
        meta = schema.get(key)
        if not meta:
            return None

        category = meta["category"]
        if category == "feature_flags":
            return "feature_flags"
        if category == "image_service":
            return "image_provider_config"
        if category in {"ai_providers", "model_roles", "generation_params"}:
            return "ai_provider_config"
        return None

    @staticmethod
    def _as_dict(value: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if isinstance(value, dict):
            return dict(value)
        return {}

    @staticmethod
    def _append_error(errors: Dict[str, Any], key: str, message: str) -> None:
        errors.setdefault(key, [])
        errors[key].append(message)

    @staticmethod
    def _first_error(errors: Dict[str, Any]) -> str:
        for messages in errors.values():
            if messages:
                return messages[0]
        return "Invalid configuration payload"

    @staticmethod
    def _normalize_optional_str(value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            value = str(value)
        value = value.strip()
        return value or None

    def _normalize_provider(self, provider: Optional[str]) -> Optional[str]:
        normalized = self._normalize_optional_str(provider)
        if normalized is None:
            return None
        normalized = normalized.lower()
        if normalized == "gemini":
            return "google"
        return normalized

    def _get_default_model_for_provider(self, all_config: Dict[str, Any], provider: Optional[str]) -> Optional[str]:
        provider_key = self._normalize_provider(provider)
        field_map = self._PROVIDER_FIELD_MAP.get(provider_key or "", {})
        model_field = field_map.get("model")
        if model_field:
            return self._normalize_optional_str(all_config.get(model_field))
        return self._normalize_optional_str(all_config.get("openai_model"))

    @staticmethod
    def _has_any_value(config: Dict[str, Any], keys: tuple[str, ...]) -> bool:
        return any(str(config.get(key) or "").strip() for key in keys)


def load_current_actor_value(loader: Callable[[UserConfigService, User], T]) -> Optional[T]:
    actor = get_current_actor()
    if actor is None or not getattr(actor, "id", None):
        return None

    db = SessionLocal()
    try:
        service = UserConfigService(db)
        return loader(service, actor)
    finally:
        db.close()


def get_current_actor_all_config() -> Optional[Dict[str, Any]]:
    return load_current_actor_value(lambda service, actor: service.get_all_config(actor))


def get_current_actor_category_config(category: str) -> Optional[Dict[str, Any]]:
    return load_current_actor_value(lambda service, actor: service.get_config_by_category(actor, category))
