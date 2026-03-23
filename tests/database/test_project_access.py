import pytest

from landppt.database.service import DatabaseService


@pytest.mark.asyncio
async def test_list_projects_returns_only_owned_and_member_projects(
    async_session,
    make_user,
    make_project,
    add_project_member,
):
    owner = make_user("owner")
    member = make_user("member")
    outsider = make_user("outsider")

    owned_project = make_project(member, project_id="owned-project", title="Owned Project")
    member_project = make_project(outsider, project_id="member-project", title="Member Project")
    make_project(outsider, project_id="foreign-project", title="Foreign Project")
    add_project_member(member_project, member, role="viewer")

    db_service = DatabaseService(async_session)
    visible = await db_service.list_projects_for_user(actor=member, page=1, page_size=20)

    assert {project.project_id for project in visible.projects} == {
        owned_project.project_id,
        member_project.project_id,
    }
