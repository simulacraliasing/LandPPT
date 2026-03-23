"""
Restricted self-registration service.
"""

import secrets
import time
from typing import Optional

from sqlalchemy.orm import Session

from .auth_service import get_auth_service
from .mail_service import get_mail_service, MailService
from ..core.config import app_config
from ..database.models import EmailVerificationCode, User


class RegistrationService:
    """Registration domain logic for internal team use"""

    def __init__(
        self,
        code_repo=None,
        user_repo=None,
        mail_service: Optional[MailService] = None,
    ):
        self.code_repo = code_repo
        self.user_repo = user_repo
        self.mail_service = mail_service or get_mail_service()
        self.auth_service = get_auth_service()

    def validate_registration_email(self, email: str) -> str:
        normalized = (email or "").strip().lower()
        allowed_suffix = f"@{app_config.allowed_registration_domain.lower()}"
        if not normalized or not normalized.endswith(allowed_suffix):
            raise ValueError(f"仅支持 {allowed_suffix} 邮箱注册")
        return normalized

    def _load_stub_code(self):
        if self.code_repo is None:
            return None
        return getattr(self.code_repo, "record", None)

    def _find_code(self, db: Optional[Session], email: str, code: str):
        if db is None:
            return self._load_stub_code()
        return db.query(EmailVerificationCode).filter(
            EmailVerificationCode.email == email,
            EmailVerificationCode.purpose == "register",
            EmailVerificationCode.code == code,
        ).order_by(EmailVerificationCode.created_at.desc()).first()

    def _mark_code_used(self, db: Optional[Session], record):
        if record is None:
            return
        if db is None:
            record["used"] = True
            return
        record.used = True
        db.commit()

    def send_registration_code(self, db: Session, email: str) -> EmailVerificationCode:
        normalized_email = self.validate_registration_email(email)
        now = time.time()

        recent_send_count = db.query(EmailVerificationCode).filter(
            EmailVerificationCode.email == normalized_email,
            EmailVerificationCode.purpose == "register",
            EmailVerificationCode.created_at >= now - 3600,
        ).count()
        if recent_send_count >= app_config.registration_hourly_limit:
            raise ValueError("验证码发送过于频繁，请稍后再试")

        latest_code = db.query(EmailVerificationCode).filter(
            EmailVerificationCode.email == normalized_email,
            EmailVerificationCode.purpose == "register",
        ).order_by(EmailVerificationCode.created_at.desc()).first()
        if latest_code and now - latest_code.created_at < app_config.registration_send_cooldown_seconds:
            raise ValueError("验证码发送过于频繁，请稍后再试")

        verification_code = f"{secrets.randbelow(1000000):06d}"
        code_record = EmailVerificationCode(
            email=normalized_email,
            purpose="register",
            code=verification_code,
            expires_at=now + app_config.registration_code_expire_seconds,
            used=False,
            created_at=now,
        )
        db.add(code_record)
        db.commit()
        db.refresh(code_record)

        self.mail_service.send_registration_code(
            normalized_email,
            verification_code,
            expires_in_seconds=app_config.registration_code_expire_seconds,
        )
        return code_record

    def register_user(
        self,
        username: str,
        email: str,
        password: str,
        verification_code: str,
        db: Optional[Session] = None,
    ) -> User:
        normalized_email = self.validate_registration_email(email)
        normalized_username = (username or "").strip()
        if not normalized_username:
            raise ValueError("用户名不能为空")
        if len(password or "") < 6:
            raise ValueError("密码长度至少6位")

        code_record = self._find_code(db, normalized_email, (verification_code or "").strip())
        if not code_record:
            raise ValueError("验证码无效")

        used = code_record["used"] if isinstance(code_record, dict) else code_record.used
        expires_at = code_record["expires_at"] if isinstance(code_record, dict) else code_record.expires_at
        if used or expires_at < time.time():
            raise ValueError("验证码已过期或已使用")

        if db is None:
            self._mark_code_used(db, code_record)
            return type("RegisteredUser", (), {"username": normalized_username, "email": normalized_email})()

        user = self.auth_service.create_user(
            db=db,
            username=normalized_username,
            password=password,
            email=normalized_email,
            is_admin=False,
        )
        self._mark_code_used(db, code_record)
        return user


registration_service = RegistrationService()


def get_registration_service() -> RegistrationService:
    return registration_service
