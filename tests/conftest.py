import os
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient


TEST_DB_PATH = Path(__file__).resolve().parents[1] / "test_landppt.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DEBUG"] = "false"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from landppt.auth.auth_service import get_auth_service, init_default_admin
from landppt.database.database import AsyncSessionLocal, SessionLocal, async_engine, engine
from landppt.database.models import Base, Project, ProjectMember
from landppt.main import app


@pytest.fixture(autouse=True)
def reset_database():
    async_engine.sync_engine.dispose()
    engine.dispose()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_default_admin(db)
        yield
    finally:
        db.close()
        async_engine.sync_engine.dispose()
        engine.dispose()


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def make_user(db_session):
    auth_service = get_auth_service()

    def _make_user(username: str, *, email: str | None = None, is_admin: bool = False):
        return auth_service.create_user(
            db=db_session,
            username=username,
            password="secret123",
            email=email or f"{username}@shanshui.org",
            is_admin=is_admin,
        )

    return _make_user


@pytest.fixture
def auth_cookie_for(db_session):
    auth_service = get_auth_service()

    def _auth_cookie_for(user):
        session_id = auth_service.create_session(db_session, user)
        return {"session_id": session_id}

    return _auth_cookie_for


@pytest.fixture
def make_project(db_session):
    def _make_project(owner, *, project_id: str, title: str, topic: str | None = None):
        project = Project(
            project_id=project_id,
            title=title,
            scenario="general",
            topic=topic or title,
            requirements="",
            status="draft",
            owner_user_id=owner.id,
        )
        db_session.add(project)
        db_session.commit()
        db_session.refresh(project)
        return project

    return _make_project


@pytest.fixture
def add_project_member(db_session):
    def _add_project_member(project, user, *, role: str = "viewer"):
        membership = ProjectMember(
            project_id=project.project_id,
            user_id=user.id,
            role=role,
        )
        db_session.add(membership)
        db_session.commit()
        db_session.refresh(membership)
        return membership

    return _add_project_member


@pytest_asyncio.fixture
async def async_session():
    async with AsyncSessionLocal() as session:
        yield session
