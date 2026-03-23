import asyncio
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from landppt.database.migrations import DatabaseMigration
from landppt.database.models import Base


@pytest.fixture(autouse=True)
def reset_database():
    yield


async def _migration_007_down_index_names(db_path: Path) -> set[str]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    migration = DatabaseMigration()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_projects_status
            ON projects(status)
        """))
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_projects_scenario
            ON projects(scenario)
        """))
        await session.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_projects_created_at
            ON projects(created_at)
        """))
        await session.commit()

        await migration._migration_007_down(session)

        result = await session.execute(text("PRAGMA index_list(projects)"))
        index_names = {row[1] for row in result.fetchall()}

    await engine.dispose()
    return index_names


def test_migration_007_down_recreates_legacy_project_indexes():
    temp_root = Path(__file__).resolve().parents[2] / ".pytest-temp"
    temp_root.mkdir(exist_ok=True)
    db_path = temp_root / "migration-test.db"
    if db_path.exists():
        db_path.unlink()

    index_names = asyncio.run(_migration_007_down_index_names(db_path))

    if db_path.exists():
        db_path.unlink()

    assert "idx_projects_status" in index_names
    assert "idx_projects_scenario" in index_names
    assert "idx_projects_created_at" in index_names
