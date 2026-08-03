from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import hash_api_token, require_token_management
from .database import get_session
from .errors import ApplicationError
from .models import ApiToken
from .schemas import ApiTokenCreate, ApiTokenCreated, ApiTokenRead

router = APIRouter(
    prefix="/api/access-tokens",
    dependencies=[Depends(require_token_management)],
    tags=["access-tokens"],
)


@router.get("", response_model=list[ApiTokenRead], operation_id="list_api_tokens")
def list_api_tokens(session: Session = Depends(get_session)) -> list[ApiToken]:
    return list(session.scalars(select(ApiToken).order_by(ApiToken.created_at.desc())))


@router.post(
    "",
    response_model=ApiTokenCreated,
    status_code=status.HTTP_201_CREATED,
    operation_id="create_api_token",
)
def create_api_token(
    payload: ApiTokenCreate, session: Session = Depends(get_session)
) -> ApiTokenCreated:
    token = f"tala_{secrets.token_urlsafe(32)}"
    record = ApiToken(
        name=payload.name,
        token_hash=hash_api_token(token),
        token_prefix=token[:8],
    )
    session.add(record)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise ApplicationError(
            "An API token with this name already exists", "conflict", 409
        ) from error
    session.refresh(record)
    return ApiTokenCreated(
        id=record.id,
        name=record.name,
        token_prefix=record.token_prefix,
        created_at=record.created_at,
        last_used_at=record.last_used_at,
        token=token,
    )


@router.delete(
    "/{token_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="revoke_api_token",
)
def revoke_api_token(token_id: uuid.UUID, session: Session = Depends(get_session)) -> Response:
    record = session.get(ApiToken, token_id)
    if record is None:
        raise ApplicationError("API token not found", "not_found", 404)
    session.delete(record)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
