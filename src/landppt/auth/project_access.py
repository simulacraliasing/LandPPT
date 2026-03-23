"""
Project access helpers and request-scoped actor context.
"""

from contextvars import ContextVar, Token
from enum import Enum
from typing import Optional


class ProjectRole(str, Enum):
    ADMIN = "admin"
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


_current_actor: ContextVar[object | None] = ContextVar("landppt_current_actor", default=None)


def set_current_actor(actor) -> Token:
    return _current_actor.set(actor)


def reset_current_actor(token: Token):
    _current_actor.reset(token)


def get_current_actor():
    return _current_actor.get()


def has_role(role: Optional[str], minimum: ProjectRole) -> bool:
    if role is None:
        return False
    if role == ProjectRole.ADMIN.value:
        return True

    rank = {
        ProjectRole.VIEWER.value: 1,
        ProjectRole.EDITOR.value: 2,
        ProjectRole.OWNER.value: 3,
        ProjectRole.ADMIN.value: 4,
    }
    return rank.get(role, 0) >= rank[minimum.value]


def can_manage_project(role: Optional[str]) -> bool:
    return has_role(role, ProjectRole.OWNER)
