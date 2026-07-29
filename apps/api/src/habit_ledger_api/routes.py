from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Body, Depends, Query, Response, status
from sqlalchemy.orm import Session

from .analytics import get_stats
from .auth import require_web_access
from .backup import export_csv, export_snapshot, import_snapshot
from .database import get_session
from .schemas import (
    ChartCreate,
    ChartPatch,
    ChartRead,
    ContextRead,
    EntriesRead,
    EntryRead,
    EntryWrite,
    HabitCreate,
    HabitPatch,
    HabitRead,
    HabitReorder,
    ImportResult,
    ProfilePatch,
    ProfileRead,
    SectionCreate,
    SectionPatch,
    SectionRead,
    StatsRead,
)
from .serializers import entry_read, habit_read
from .services import (
    clear_entry,
    create_chart,
    create_habit,
    create_section,
    delete_chart,
    get_profile,
    list_charts,
    list_entries,
    list_habits,
    list_sections,
    patch_chart,
    patch_habit,
    patch_profile,
    patch_section,
    reorder_habits,
    set_archived,
    set_entry,
    today_for_profile,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_web_access)])


@router.get("/context", response_model=ContextRead, tags=["account"], operation_id="get_context")
def context(session: Session = Depends(get_session)) -> ContextRead:
    profile = get_profile(session)
    return ContextRead(
        profile=ProfileRead.model_validate(profile),
        today=today_for_profile(profile),
        capabilities=[
            "boolean_entries",
            "numeric_entries",
            "time_entries",
            "select_entries",
            "notes",
            "stats",
            "charts",
            "backup",
            "mcp",
        ],
    )


@router.patch(
    "/profile",
    response_model=ProfileRead,
    tags=["account"],
    operation_id="update_profile",
)
def profile_patch(payload: ProfilePatch, session: Session = Depends(get_session)) -> ProfileRead:
    return ProfileRead.model_validate(patch_profile(session, payload))


@router.get(
    "/sections",
    response_model=list[SectionRead],
    tags=["sections"],
    operation_id="list_sections",
)
def sections(session: Session = Depends(get_session)) -> list[SectionRead]:
    return [SectionRead.model_validate(section) for section in list_sections(session)]


@router.post(
    "/sections",
    response_model=SectionRead,
    status_code=status.HTTP_201_CREATED,
    tags=["sections"],
    operation_id="create_section",
)
def sections_create(payload: SectionCreate, session: Session = Depends(get_session)) -> SectionRead:
    return SectionRead.model_validate(create_section(session, payload))


@router.patch(
    "/sections/{section_id}",
    response_model=SectionRead,
    tags=["sections"],
    operation_id="update_section",
)
def sections_patch(
    section_id: uuid.UUID, payload: SectionPatch, session: Session = Depends(get_session)
) -> SectionRead:
    return SectionRead.model_validate(patch_section(session, section_id, payload))


@router.get("/habits", response_model=list[HabitRead], tags=["habits"], operation_id="list_habits")
def habits(
    include_archived: bool = False, session: Session = Depends(get_session)
) -> list[HabitRead]:
    return [habit_read(habit) for habit in list_habits(session, include_archived)]


@router.post(
    "/habits",
    response_model=HabitRead,
    status_code=status.HTTP_201_CREATED,
    tags=["habits"],
    operation_id="create_habit",
)
def habits_create(payload: HabitCreate, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(create_habit(session, payload))


@router.patch(
    "/habits/{habit_id}",
    response_model=HabitRead,
    tags=["habits"],
    operation_id="update_habit",
)
def habits_patch(
    habit_id: uuid.UUID, payload: HabitPatch, session: Session = Depends(get_session)
) -> HabitRead:
    return habit_read(patch_habit(session, habit_id, payload))


@router.post(
    "/habits/reorder",
    response_model=list[HabitRead],
    tags=["habits"],
    operation_id="reorder_habits",
)
def habits_reorder(
    payload: HabitReorder, session: Session = Depends(get_session)
) -> list[HabitRead]:
    return [habit_read(habit) for habit in reorder_habits(session, payload)]


@router.post(
    "/habits/{habit_id}/archive",
    response_model=HabitRead,
    tags=["habits"],
    operation_id="archive_habit",
)
def habit_archive(habit_id: uuid.UUID, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(set_archived(session, habit_id, True))


@router.post(
    "/habits/{habit_id}/restore",
    response_model=HabitRead,
    tags=["habits"],
    operation_id="restore_habit",
)
def habit_restore(habit_id: uuid.UUID, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(set_archived(session, habit_id, False))


@router.get("/entries", response_model=EntriesRead, tags=["entries"], operation_id="list_entries")
def entries(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: Session = Depends(get_session),
) -> EntriesRead:
    records = list_entries(session, from_date, to_date)
    return EntriesRead(
        from_date=from_date, to_date=to_date, entries=[entry_read(entry) for entry in records]
    )


@router.put(
    "/habits/{habit_id}/entries/{local_date}",
    response_model=EntryRead,
    tags=["entries"],
    operation_id="set_entry",
)
def entry_set(
    habit_id: uuid.UUID,
    local_date: date,
    payload: EntryWrite,
    session: Session = Depends(get_session),
) -> EntryRead:
    return entry_read(set_entry(session, habit_id, local_date, payload))


@router.delete(
    "/habits/{habit_id}/entries/{local_date}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["entries"],
    operation_id="clear_entry",
)
def entry_clear(
    habit_id: uuid.UUID, local_date: date, session: Session = Depends(get_session)
) -> Response:
    clear_entry(session, habit_id, local_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/stats", response_model=StatsRead, tags=["analytics"], operation_id="get_stats")
def stats(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: Session = Depends(get_session),
) -> StatsRead:
    return get_stats(session, from_date, to_date)


@router.get("/charts", response_model=list[ChartRead], tags=["charts"], operation_id="list_charts")
def charts(session: Session = Depends(get_session)) -> list[ChartRead]:
    return [ChartRead.model_validate(chart) for chart in list_charts(session)]


@router.post(
    "/charts",
    response_model=ChartRead,
    status_code=status.HTTP_201_CREATED,
    tags=["charts"],
    operation_id="create_chart",
)
def charts_create(payload: ChartCreate, session: Session = Depends(get_session)) -> ChartRead:
    return ChartRead.model_validate(create_chart(session, payload))


@router.patch(
    "/charts/{chart_id}",
    response_model=ChartRead,
    tags=["charts"],
    operation_id="update_chart",
)
def charts_patch(
    chart_id: uuid.UUID, payload: ChartPatch, session: Session = Depends(get_session)
) -> ChartRead:
    return ChartRead.model_validate(patch_chart(session, chart_id, payload))


@router.delete(
    "/charts/{chart_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["charts"],
    operation_id="delete_chart",
)
def charts_delete(chart_id: uuid.UUID, session: Session = Depends(get_session)) -> Response:
    delete_chart(session, chart_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/export/json", tags=["data"], operation_id="export_json")
def export_json(session: Session = Depends(get_session)) -> dict[str, Any]:
    return export_snapshot(session)


@router.get("/export/csv", tags=["data"], operation_id="export_csv")
def export_csv_route(session: Session = Depends(get_session)) -> Response:
    return Response(
        content=export_csv(session),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="tala-entries.csv"'},
    )


@router.post("/import/json", response_model=ImportResult, tags=["data"], operation_id="import_json")
def import_json(
    snapshot: dict[str, Any] = Body(), session: Session = Depends(get_session)
) -> ImportResult:
    return import_snapshot(session, snapshot)
