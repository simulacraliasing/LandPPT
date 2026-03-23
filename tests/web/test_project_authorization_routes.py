import time

from landppt.database.models import SpeechScript
from landppt.services.background_tasks import TaskStatus, get_task_manager
from landppt.services.progress_tracker import progress_tracker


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


def test_foreign_user_cannot_open_template_selection_page(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-template-selection")
    stranger = make_user("stranger-template-selection")
    project = make_project(owner, project_id="template-selection-project", title="Template Selection Project")

    response = client.get(
        f"/projects/{project.project_id}/template-selection",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_generate_speech_script(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-generate")
    stranger = make_user("stranger-speech-generate")
    project = make_project(owner, project_id="speech-generate-project", title="Speech Generate Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/speech-script/generate",
        cookies=auth_cookie_for(stranger),
        json={
            "generation_type": "single",
            "slide_indices": [0],
            "customization": {},
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_speech_script(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-export")
    stranger = make_user("stranger-speech-export")
    project = make_project(owner, project_id="speech-export-project", title="Speech Export Project")

    response = client.post(
        f"/api/projects/{project.project_id}/speech-script/export",
        cookies=auth_cookie_for(stranger),
        json={
            "export_format": "markdown",
            "scripts_data": [
                {
                    "slide_index": 0,
                    "slide_title": "Slide 1",
                    "script_content": "secret script",
                }
            ],
            "include_metadata": True,
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_list_speech_scripts(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-list")
    stranger = make_user("stranger-speech-list")
    project = make_project(owner, project_id="speech-list-project", title="Speech List Project")
    db_session.add(
        SpeechScript(
            project_id=project.project_id,
            slide_index=0,
            slide_title="Slide 1",
            script_content="secret script",
            estimated_duration="1分钟",
            speaker_notes=None,
            generation_type="single",
            tone="conversational",
            target_audience="general_public",
            custom_audience=None,
            language_complexity="moderate",
            speaking_pace="normal",
            custom_style_prompt=None,
            include_transitions=True,
            include_timing_notes=False,
            created_at=time.time(),
            updated_at=time.time(),
        )
    )
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/speech-scripts",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_delete_speech_script(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-delete")
    stranger = make_user("stranger-speech-delete")
    project = make_project(owner, project_id="speech-delete-project", title="Speech Delete Project")
    db_session.add(
        SpeechScript(
            project_id=project.project_id,
            slide_index=0,
            slide_title="Slide 1",
            script_content="secret script",
            estimated_duration="1分钟",
            speaker_notes=None,
            generation_type="single",
            tone="conversational",
            target_audience="general_public",
            custom_audience=None,
            language_complexity="moderate",
            speaking_pace="normal",
            custom_style_prompt=None,
            include_transitions=True,
            include_timing_notes=False,
            created_at=time.time(),
            updated_at=time.time(),
        )
    )
    db_session.commit()

    response = client.delete(
        f"/api/projects/{project.project_id}/speech-scripts/slide/0",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_fetch_speech_script_result(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-result")
    stranger = make_user("stranger-speech-result")
    project = make_project(owner, project_id="speech-result-project", title="Speech Result Project")
    task_id = "speech-result-task"
    progress_tracker.create_task(task_id, project.project_id, total_slides=1)

    response = client.get(
        f"/api/projects/{project.project_id}/speech-scripts/result/{task_id}",
        cookies=auth_cookie_for(stranger),
    )
    progress_tracker.remove_task(task_id)

    assert response.status_code == 403


def test_foreign_user_cannot_fetch_speech_script_progress(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-progress")
    stranger = make_user("stranger-speech-progress")
    project = make_project(owner, project_id="speech-progress-project", title="Speech Progress Project")
    task_id = "speech-progress-task"
    progress_tracker.create_task(task_id, project.project_id, total_slides=1)

    response = client.get(
        f"/api/projects/{project.project_id}/speech-scripts/progress/{task_id}",
        cookies=auth_cookie_for(stranger),
    )
    progress_tracker.remove_task(task_id)

    assert response.status_code == 403


def test_foreign_user_cannot_update_speech_script(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-speech-update")
    stranger = make_user("stranger-speech-update")
    project = make_project(owner, project_id="speech-update-project", title="Speech Update Project")
    db_session.add(
        SpeechScript(
            project_id=project.project_id,
            slide_index=0,
            slide_title="Slide 1",
            script_content="secret script",
            estimated_duration="1分钟",
            speaker_notes=None,
            generation_type="single",
            tone="conversational",
            target_audience="general_public",
            custom_audience=None,
            language_complexity="moderate",
            speaking_pace="normal",
            custom_style_prompt=None,
            include_transitions=True,
            include_timing_notes=False,
            created_at=time.time(),
            updated_at=time.time(),
        )
    )
    db_session.commit()

    response = client.put(
        f"/api/projects/{project.project_id}/speech-scripts/slide/0",
        cookies=auth_cookie_for(stranger),
        json={
            "script_content": "tampered script",
            "slide_title": "Slide 1",
            "estimated_duration": "2分钟",
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_get_free_template(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-free-template")
    stranger = make_user("stranger-free-template")
    project = make_project(owner, project_id="free-template-project", title="Free Template Project")
    project.project_metadata = {
        "template_mode": "free",
        "free_template_html": "<section>secret template</section>",
        "free_template_name": "Secret Template",
        "free_template_status": "ready",
        "free_template_confirmed": True,
    }
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/free-template",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_confirm_free_template(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-free-template-confirm")
    stranger = make_user("stranger-free-template-confirm")
    project = make_project(owner, project_id="free-template-confirm-project", title="Free Template Confirm Project")
    project.project_metadata = {
        "template_mode": "free",
        "free_template_html": "<section>secret template</section>",
        "free_template_name": "Secret Template",
        "free_template_status": "ready",
        "free_template_confirmed": False,
    }
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/free-template/confirm",
        cookies=auth_cookie_for(stranger),
        json={"save_to_library": False},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_save_single_slide(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-slide-save")
    stranger = make_user("stranger-slide-save")
    project = make_project(owner, project_id="slide-save-project", title="Slide Save Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/0/save",
        cookies=auth_cookie_for(stranger),
        json={"html_content": "<div>tampered</div>"},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_cleanup_slides(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-slide-cleanup")
    stranger = make_user("stranger-slide-cleanup")
    project = make_project(owner, project_id="slide-cleanup-project", title="Slide Cleanup Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/cleanup",
        cookies=auth_cookie_for(stranger),
        json={"current_slide_count": 1},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_batch_save_slides(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-slide-batch-save")
    stranger = make_user("stranger-slide-batch-save")
    project = make_project(owner, project_id="slide-batch-save-project", title="Slide Batch Save Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/batch-save",
        cookies=auth_cookie_for(stranger),
        json={
            "slides_data": [
                {
                    "page_number": 1,
                    "title": "Slide 1",
                    "html_content": "<div>tampered</div>",
                }
            ]
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_set_slide_user_edited_status(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-slide-user-edited")
    stranger = make_user("stranger-slide-user-edited")
    project = make_project(owner, project_id="slide-user-edited-project", title="Slide User Edited Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.post(
        f"/api/projects/{project.project_id}/slides/0/user-edited",
        cookies=auth_cookie_for(stranger),
        json={"is_user_edited": True},
    )

    assert response.status_code == 403


def test_foreign_user_cannot_disable_share_link(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-share-disable")
    stranger = make_user("stranger-share-disable")
    project = make_project(owner, project_id="share-disable-project", title="Share Disable Project")

    response = client.post(
        f"/api/projects/{project.project_id}/share/disable",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_get_share_info(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-share-info")
    stranger = make_user("stranger-share-info")
    project = make_project(owner, project_id="share-info-project", title="Share Info Project")

    response = client.get(
        f"/api/projects/{project.project_id}/share/info",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_stream_slides_generation(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-slides-stream")
    stranger = make_user("stranger-slides-stream")
    project = make_project(owner, project_id="slides-stream-project", title="Slides Stream Project")
    project.project_metadata = {
        "template_mode": "free",
        "free_template_confirmed": False,
    }
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/slides/stream",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_project_pdf(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-export-pdf")
    stranger = make_user("stranger-export-pdf")
    project = make_project(owner, project_id="export-pdf-project", title="Export PDF Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/export/pdf",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_project_individual_pdf(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-export-pdf-individual")
    stranger = make_user("stranger-export-pdf-individual")
    project = make_project(owner, project_id="export-pdf-individual-project", title="Export PDF Individual Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/export/pdf/individual",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_project_pptx(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-export-pptx")
    stranger = make_user("stranger-export-pptx")
    project = make_project(owner, project_id="export-pptx-project", title="Export PPTX Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/export/pptx",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_project_pptx_from_images(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-export-pptx-images")
    stranger = make_user("stranger-export-pptx-images")
    project = make_project(owner, project_id="export-pptx-images-project", title="Export PPTX Images Project")

    response = client.post(
        f"/api/projects/{project.project_id}/export/pptx-images",
        cookies=auth_cookie_for(stranger),
        json={
            "slides": [
                {
                    "index": 0,
                    "title": "Slide 1",
                    "html_content": "<div>secret</div>",
                }
            ]
        },
    )

    assert response.status_code == 403


def test_foreign_user_cannot_export_project_html(
    client,
    db_session,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-export-html")
    stranger = make_user("stranger-export-html")
    project = make_project(owner, project_id="export-html-project", title="Export HTML Project")
    project.slides_data = [{"page_number": 1, "title": "Slide 1", "html_content": "<div>secret</div>"}]
    db_session.add(project)
    db_session.commit()

    response = client.get(
        f"/api/projects/{project.project_id}/export/html",
        cookies=auth_cookie_for(stranger),
    )

    assert response.status_code == 403


def test_foreign_user_cannot_view_background_task_for_other_project(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-task-status")
    stranger = make_user("stranger-task-status")
    project = make_project(owner, project_id="task-status-project", title="Task Status Project")
    task_manager = get_task_manager()
    task_id = task_manager.create_task(
        "html_to_pptx_screenshot",
        metadata={"project_id": project.project_id, "project_topic": project.title},
    )

    try:
        response = client.get(
            f"/api/landppt/tasks/{task_id}",
            cookies=auth_cookie_for(stranger),
        )
    finally:
        task_manager.tasks.pop(task_id, None)
        task_manager.running_tasks.pop(task_id, None)

    assert response.status_code == 403


def test_project_owner_can_view_background_task_status(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-task-status-ok")
    project = make_project(owner, project_id="task-status-ok-project", title="Task Status OK Project")
    task_manager = get_task_manager()
    task_id = task_manager.create_task(
        "html_to_pptx_screenshot",
        metadata={"project_id": project.project_id, "project_topic": project.title},
    )

    try:
        task_manager.update_task_status(task_id, TaskStatus.RUNNING, progress=42.0)
        response = client.get(
            f"/api/landppt/tasks/{task_id}",
            cookies=auth_cookie_for(owner),
        )
    finally:
        task_manager.tasks.pop(task_id, None)
        task_manager.running_tasks.pop(task_id, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["task_id"] == task_id
    assert payload["metadata"]["project_id"] == project.project_id


def test_foreign_user_cannot_download_background_task_result_for_other_project(
    client,
    make_user,
    make_project,
    auth_cookie_for,
):
    owner = make_user("owner-task-download")
    stranger = make_user("stranger-task-download")
    project = make_project(owner, project_id="task-download-project", title="Task Download Project")

    task_manager = get_task_manager()
    task_id = task_manager.create_task(
        "pdf_to_pptx_conversion",
        metadata={"project_id": project.project_id, "project_topic": project.title},
    )

    try:
        task_manager.update_task_status(
            task_id,
            TaskStatus.COMPLETED,
            progress=100.0,
            result={
                "success": True,
                "pptx_path": "C:/private/foreign-task-result.pptx",
                "pdf_path": "C:/private/foreign-task-source.pdf",
            },
        )
        response = client.get(
            f"/api/landppt/tasks/{task_id}/download",
            cookies=auth_cookie_for(stranger),
        )
    finally:
        task_manager.tasks.pop(task_id, None)
        task_manager.running_tasks.pop(task_id, None)

    assert response.status_code == 403
