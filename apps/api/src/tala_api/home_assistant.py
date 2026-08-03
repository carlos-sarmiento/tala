from __future__ import annotations

import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from .analytics import get_stats
from .auth import require_api_access
from .database import get_session
from .schemas import (
    ContextRead,
    EntryRead,
    HomeAssistantEntryWrite,
    HomeAssistantSnapshotRead,
    ProfileRead,
)
from .serializers import entry_read, habit_read
from .services import (
    clear_entry,
    get_habit,
    get_profile,
    list_entries,
    list_habits,
    set_home_assistant_entry,
    today_for_profile,
)

router = APIRouter(
    prefix="/api/home-assistant",
    dependencies=[Depends(require_api_access)],
    tags=["home-assistant"],
)


@router.get(
    "/snapshot",
    response_model=HomeAssistantSnapshotRead,
    operation_id="get_home_assistant_snapshot",
)
def snapshot(
    stats_days: int = Query(default=30, ge=7, le=365),
    session: Session = Depends(get_session),
) -> HomeAssistantSnapshotRead:
    profile = get_profile(session)
    today = today_for_profile(profile)
    from_date = today - timedelta(days=stats_days - 1)
    habits = list_habits(session)
    entries = list_entries(session, today, today)
    return HomeAssistantSnapshotRead(
        context=ContextRead(
            profile=ProfileRead.model_validate(profile),
            today=today,
            capabilities=["habit_devices", "entry_actions", "windowed_stats"],
        ),
        habits=[habit_read(habit) for habit in habits],
        entries=[entry_read(entry) for entry in entries],
        stats_days=stats_days,
        stats=get_stats(session, from_date, today),
    )


@router.patch(
    "/habits/{habit_id}/entries/{local_date}",
    response_model=EntryRead,
    operation_id="set_home_assistant_entry",
)
def entry_set(
    habit_id: uuid.UUID,
    local_date: date,
    payload: HomeAssistantEntryWrite,
    session: Session = Depends(get_session),
) -> EntryRead:
    return entry_read(set_home_assistant_entry(session, habit_id, local_date, payload))


@router.delete(
    "/habits/{habit_id}/entries/{local_date}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="clear_home_assistant_entry",
)
def entry_clear(
    habit_id: uuid.UUID,
    local_date: date,
    session: Session = Depends(get_session),
) -> Response:
    get_habit(session, habit_id)
    clear_entry(session, habit_id, local_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
