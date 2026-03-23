"""
Configuration management API for LandPPT.
"""

from typing import Any, Dict

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth.middleware import get_current_user_required
from ..database.database import get_db
from ..database.models import User
from ..services.config_service import ConfigService, get_config_service
from ..services.user_config_service import UserConfigService

logger = logging.getLogger(__name__)

router = APIRouter()


class ConfigUpdateRequest(BaseModel):
    config: Dict[str, Any]


class DefaultProviderRequest(BaseModel):
    provider: str


def _provider_config_for_response(config: Dict[str, Any], provider: str) -> Dict[str, Any]:
    normalized = (provider or "").strip().lower()
    prefix = f"{normalized}_"
    return {
        key: value
        for key, value in config.items()
        if key == "default_ai_provider" or key.startswith(prefix)
    }


@router.get("/api/config/all")
async def get_all_config(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        return {
            "success": True,
            "config": user_config_service.get_all_config(user),
        }
    except Exception as exc:
        logger.error("Failed to get user configuration: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to get configuration")


@router.get("/api/config/{category}")
async def get_config_by_category(
    category: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        return {
            "success": True,
            "config": user_config_service.get_config_by_category(user, category),
            "category": category,
        }
    except Exception as exc:
        logger.error("Failed to get configuration for category %s: %s", category, exc)
        raise HTTPException(status_code=500, detail=f"Failed to get configuration for category {category}")


@router.post("/api/config/all")
async def update_all_config(
    request: ConfigUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        errors = user_config_service.validate_config(request.config)
        if errors:
            return {"success": False, "errors": errors}

        user_config_service.update_config(user, request.config)
        return {"success": True, "message": "Configuration updated successfully"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to update configuration: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to update configuration")


@router.post("/api/config/default-provider")
async def set_default_provider(
    request: DefaultProviderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        user_config_service.update_config(user, {"default_ai_provider": request.provider})
        current_config = user_config_service.get_all_config(user)
        current_provider = current_config.get("default_ai_provider", "openai")

        return {
            "success": True,
            "message": f"Default provider set to {request.provider}",
            "current_provider": current_provider,
            "config_applied": current_provider == request.provider,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to set default provider: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to set default provider")


@router.get("/api/config/current-provider")
async def get_current_provider(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        config = user_config_service.get_all_config(user)
        current_provider = config.get("default_ai_provider", "openai")
        return {
            "success": True,
            "current_provider": current_provider,
            "provider_config": _provider_config_for_response(config, current_provider),
        }
    except Exception as exc:
        logger.error("Failed to get current provider: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to get current provider")


@router.get("/api/config/schema")
async def get_config_schema(
    user: User = Depends(get_current_user_required),
    config_service: ConfigService = Depends(get_config_service),
):
    try:
        return {
            "success": True,
            "schema": config_service.get_config_schema(),
        }
    except Exception as exc:
        logger.error("Failed to get configuration schema: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to get configuration schema")


@router.post("/api/config/validate")
async def validate_config(
    request: ConfigUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        errors = user_config_service.validate_config(request.config)
        return {
            "success": len(errors) == 0,
            "errors": errors,
        }
    except Exception as exc:
        logger.error("Failed to validate configuration: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to validate configuration")


@router.post("/api/config/reset/{category}")
async def reset_config_category(
    category: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        success = user_config_service.reset_to_defaults(user, category)
        if not success:
            raise HTTPException(status_code=400, detail=f"Failed to reset configuration for {category}")

        return {
            "success": True,
            "message": f"Configuration for {category} reset to defaults",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to reset configuration for category %s: %s", category, exc)
        raise HTTPException(status_code=500, detail=f"Failed to reset configuration for {category}")


@router.post("/api/config/reset")
async def reset_all_config(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        success = user_config_service.reset_to_defaults(user)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to reset configuration")

        return {"success": True, "message": "All configuration reset to defaults"}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to reset configuration: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to reset configuration")


@router.post("/api/config/{category}")
async def update_config_by_category(
    category: str,
    request: ConfigUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_required),
):
    try:
        user_config_service = UserConfigService(db)
        errors = user_config_service.validate_config(request.config, category=category)
        if errors:
            return {"success": False, "errors": errors}

        user_config_service.update_config_by_category(user, category, request.config)
        return {
            "success": True,
            "message": f"Configuration for {category} updated successfully",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to update configuration for category %s: %s", category, exc)
        raise HTTPException(status_code=500, detail=f"Failed to update configuration for {category}")
