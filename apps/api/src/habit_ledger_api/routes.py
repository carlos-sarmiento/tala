from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from .auth import require_web_access
from .database import get_session
from .schemas import (
    ContextRead,
    EntriesRead,
    EntryRead,
    EntryWrite,
    HabitCreate,
    HabitPatch,
    HabitRead,
    HabitReorder,
    ProfileRead,
    SectionCreate,
    SectionPatch,
    SectionRead,
)
from .serializers import entry_read, habit_read
from .services import (
    clear_entry,
    create_habit,
    create_section,
    get_profile,
    list_entries,
    list_habits,
    list_sections,
    patch_habit,
    patch_section,
    reorder_habits,
    set_archived,
    set_entry,
    today_for_profile,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_web_access)])


@router.get("/context", response_model=ContextRead)
def context(session: Session = Depends(get_session)) -> ContextRead:
    profile = get_profile(session)
    return ContextRead(
        profile=ProfileRead.model_validate(profile),
        today=today_for_profile(profile),
        capabilities=["boolean_entries", "numeric_entries", "time_entries", "mcp_scaffold"],
    )


@router.get("/sections", response_model=list[SectionRead])
def sections(session: Session = Depends(get_session)) -> list[SectionRead]:
    return [SectionRead.model_validate(section) for section in list_sections(session)]


@router.post("/sections", response_model=SectionRead, status_code=status.HTTP_201_CREATED)
def sections_create(payload: SectionCreate, session: Session = Depends(get_session)) -> SectionRead:
    return SectionRead.model_validate(create_section(session, payload))


@router.patch("/sections/{section_id}", response_model=SectionRead)
def sections_patch(
    section_id: uuid.UUID, payload: SectionPatch, session: Session = Depends(get_session)
) -> SectionRead:
    return SectionRead.model_validate(patch_section(session, section_id, payload))


@router.get("/habits", response_model=list[HabitRead])
def habits(
    include_archived: bool = False, session: Session = Depends(get_session)
) -> list[HabitRead]:
    return [habit_read(habit) for habit in list_habits(session, include_archived)]


@router.post("/habits", response_model=HabitRead, status_code=status.HTTP_201_CREATED)
def habits_create(payload: HabitCreate, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(create_habit(session, payload))


@router.patch("/habits/{habit_id}", response_model=HabitRead)
def habits_patch(
    habit_id: uuid.UUID, payload: HabitPatch, session: Session = Depends(get_session)
) -> HabitRead:
    return habit_read(patch_habit(session, habit_id, payload))


@router.post("/habits/reorder", response_model=list[HabitRead])
def habits_reorder(
    payload: HabitReorder, session: Session = Depends(get_session)
) -> list[HabitRead]:
    return [habit_read(habit) for habit in reorder_habits(session, payload)]


@router.post("/habits/{habit_id}/archive", response_model=HabitRead)
def habit_archive(habit_id: uuid.UUID, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(set_archived(session, habit_id, True))


@router.post("/habits/{habit_id}/restore", response_model=HabitRead)
def habit_restore(habit_id: uuid.UUID, session: Session = Depends(get_session)) -> HabitRead:
    return habit_read(set_archived(session, habit_id, False))


@router.get("/entries", response_model=EntriesRead)
def entries(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: Session = Depends(get_session),
) -> EntriesRead:
    records = list_entries(session, from_date, to_date)
    return EntriesRead(
        from_date=from_date, to_date=to_date, entries=[entry_read(entry) for entry in records]
    )


@router.put("/habits/{habit_id}/entries/{local_date}", response_model=EntryRead)
def entry_set(
    habit_id: uuid.UUID,
    local_date: date,
    payload: EntryWrite,
    session: Session = Depends(get_session),
) -> EntryRead:
    return entry_read(set_entry(session, habit_id, local_date, payload))


@router.delete("/habits/{habit_id}/entries/{local_date}", status_code=status.HTTP_204_NO_CONTENT)
def entry_clear(
    habit_id: uuid.UUID, local_date: date, session: Session = Depends(get_session)
) -> Response:
    clear_entry(session, habit_id, local_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
