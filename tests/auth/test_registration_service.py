import time

import pytest

from landppt.auth.registration_service import RegistrationService


class _CodeRepo:
    def __init__(self):
        self.record = None

    def create_code(self, *, email: str, purpose: str, expires_at: float):
        self.record = {
            "email": email,
            "purpose": purpose,
            "code": "123456",
            "expires_at": expires_at,
            "used": False,
        }
        return type("CodeRecord", (), self.record)


def test_send_code_rejects_non_shanshui_domain():
    service = RegistrationService(code_repo=None, user_repo=None, mail_service=None)

    with pytest.raises(ValueError, match="@shanshui.org"):
        service.validate_registration_email("user@example.com")


def test_register_rejects_used_or_expired_code():
    code_repo = _CodeRepo()
    code_repo.create_code(
        email="alice@shanshui.org",
        purpose="register",
        expires_at=time.time() - 1,
    )
    service = RegistrationService(code_repo=code_repo, user_repo=None, mail_service=None)

    with pytest.raises(ValueError, match="验证码"):
        service.register_user(
            username="alice",
            email="alice@shanshui.org",
            password="secret123",
            verification_code="123456",
        )
