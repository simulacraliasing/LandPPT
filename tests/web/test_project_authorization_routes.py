def test_foreign_user_cannot_open_project_detail(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-detail")
    stranger = make_user("stranger-detail")
    project = make_project(owner, project_id="private-project", title="Private Project")

    response = client.get(f"/projects/{project.project_id}", cookies=auth_cookie_for(stranger))

    assert response.status_code == 403


def test_foreign_user_cannot_generate_share_link(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-share")
    stranger = make_user("stranger-share")
    project = make_project(owner, project_id="share-project", title="Share Project")

    response = client.post(
        f"/api/projects/{project.project_id}/share/generate",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_start_project_workflow(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-start-workflow")
    stranger = make_user("stranger-start-workflow")
    project = make_project(owner, project_id="workflow-project", title="Workflow Project")

    response = client.post(
        f"/projects/{project.project_id}/start-workflow",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_generate_project_outline(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-generate-outline")
    stranger = make_user("stranger-generate-outline")
    project = make_project(owner, project_id="outline-project", title="Outline Project")
    project.confirmed_requirements = {
        "topic": "Internal Topic",
        "target_audience": "内部团队",
        "ppt_style": "general",
    }
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/projects/{project.project_id}/generate-outline",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_open_project_requirements_page(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-requirements-page")
    stranger = make_user("stranger-requirements-page")
    project = make_project(owner, project_id="requirements-project", title="Requirements Project")

    response = client.get(
        f"/projects/{project.project_id}/requirements",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_stream_project_outline(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-outline-stream")
    stranger = make_user("stranger-outline-stream")
    project = make_project(owner, project_id="outline-stream-project", title="Outline Stream Project")

    response = client.get(
        f"/projects/{project.project_id}/outline-stream",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_regenerate_project_outline(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-regenerate-outline")
    stranger = make_user("stranger-regenerate-outline")
    project = make_project(owner, project_id="regenerate-outline-project", title="Regenerate Outline Project")
    project.confirmed_requirements = {
        "topic": "Internal Topic",
        "target_audience": "内部团队",
        "ppt_style": "general",
    }
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/projects/{project.project_id}/regenerate-outline",
        cookies=auth_cookie_for(stranger),
        json={"custom_requirements": "Please update outline"},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_generate_file_outline(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-file-outline")
    stranger = make_user("stranger-file-outline")
    project = make_project(owner, project_id="file-outline-project", title="File Outline Project")

    response = client.post(
        f"/projects/{project.project_id}/generate-file-outline",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_open_project_todo_editor(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-todo-editor")
    stranger = make_user("stranger-todo-editor")
    project = make_project(owner, project_id="todo-editor-project", title="Todo Editor Project")

    response = client.get(
        f"/projects/{project.project_id}/todo-editor",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_open_project_edit_page(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-edit-page")
    stranger = make_user("stranger-edit-page")
    project = make_project(owner, project_id="edit-page-project", title="Edit Page Project")

    response = client.get(
        f"/projects/{project.project_id}/edit",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_update_project_outline(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-update-outline")
    stranger = make_user("stranger-update-outline")
    project = make_project(owner, project_id="update-outline-project", title="Update Outline Project")

    response = client.post(
        f"/projects/{project.project_id}/update-outline",
        cookies=auth_cookie_for(stranger),
        json={"outline_content": "{\"title\": \"X\", \"slides\": []}"},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_confirm_project_outline(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-confirm-outline")
    stranger = make_user("stranger-confirm-outline")
    project = make_project(owner, project_id="confirm-outline-project", title="Confirm Outline Project")
    project.outline = {"title": "Outline", "slides": [{"title": "Slide 1"}]}
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/projects/{project.project_id}/confirm-outline",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_update_project_html(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-update-html")
    stranger = make_user("stranger-update-html")
    project = make_project(owner, project_id="update-html-project", title="Update HTML Project")

    response = client.post(
        f"/api/projects/{project.project_id}/update-html",
        cookies=auth_cookie_for(stranger),
        json={"slides_html": "<section>secret</section>"},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_update_project_slides(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-update-slides")
    stranger = make_user("stranger-update-slides")
    project = make_project(owner, project_id="update-slides-project", title="Update Slides Project")

    response = client.put(
        f"/api/projects/{project.project_id}/slides",
        cookies=auth_cookie_for(stranger),
        json={"slides_data": [{"title": "secret slide"}]},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_confirm_project_requirements(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-confirm-requirements")
    stranger = make_user("stranger-confirm-requirements")
    project = make_project(owner, project_id="confirm-requirements-project", title="Confirm Requirements Project")

    response = client.post(
        f"/projects/{project.project_id}/confirm-requirements",
        cookies=auth_cookie_for(stranger),
        data={
            "topic": "Internal Topic",
            "audience_type": "内部团队",
            "page_count_mode": "ai_decide",
            "min_pages": "8",
            "max_pages": "15",
            "fixed_pages": "10",
            "ppt_style": "general",
            "content_source": "manual",
            "file_processing_mode": "markitdown",
            "content_analysis_depth": "standard",
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_stream_stage_response(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-stage-stream")
    stranger = make_user("stranger-stage-stream")
    project = make_project(owner, project_id="stage-stream-project", title="Stage Stream Project")

    response = client.get(
        f"/projects/{project.project_id}/stage-stream/outline_generation",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_regenerate_project_html(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-regenerate-html")
    stranger = make_user("stranger-regenerate-html")
    project = make_project(owner, project_id="regenerate-html-project", title="Regenerate HTML Project")

    response = client.post(
        f"/api/projects/{project.project_id}/regenerate-html",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_regenerate_single_slide(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-regenerate-slide")
    stranger = make_user("stranger-regenerate-slide")
    project = make_project(owner, project_id="regenerate-slide-project", title="Regenerate Slide Project")
    project.outline = {"title": "Outline", "slides": [{"title": "Slide 1", "slide_type": "content"}]}
    project.confirmed_requirements = {"topic": "Internal Topic"}
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/1/regenerate",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_batch_regenerate_slides(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-batch-regenerate")
    stranger = make_user("stranger-batch-regenerate")
    project = make_project(owner, project_id="batch-regenerate-project", title="Batch Regenerate Project")
    project.outline = {"title": "Outline", "slides": [{"title": "Slide 1", "slide_type": "content"}]}
    project.confirmed_requirements = {"topic": "Internal Topic"}
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/batch-regenerate",
        cookies=auth_cookie_for(stranger),
        json={"slide_indices": [0], "regenerate_all": False},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_open_project_todo_board(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-todo-board")
    stranger = make_user("stranger-todo-board")
    project = make_project(owner, project_id="todo-board-project", title="Todo Board Project")

    response = client.get(
        f"/projects/{project.project_id}/todo",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_open_project_fullscreen(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-fullscreen")
    stranger = make_user("stranger-fullscreen")
    project = make_project(owner, project_id="fullscreen-project", title="Fullscreen Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/projects/{project.project_id}/fullscreen",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_auto_repair_layout(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-auto-repair")
    stranger = make_user("stranger-auto-repair")
    project = make_project(owner, project_id="auto-repair-project", title="Auto Repair Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/1/auto-repair-layout",
        cookies=auth_cookie_for(stranger),
        json={
            "html_content": "<div>secret</div>",
            "slide_data": {"title": "Slide 1", "page_number": 1},
        },
    )

    assert response.status_code == 403
