import datetime
from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.entry_read import EntryRead
from ...models.home_assistant_entry_write import HomeAssistantEntryWrite
from ...models.http_validation_error import HTTPValidationError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    body: HomeAssistantEntryWrite,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_habit_ledger_token, Unset):
        headers["x-habit-ledger-token"] = x_habit_ledger_token

    if not isinstance(authorization, Unset):
        headers["authorization"] = authorization

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/api/home-assistant/habits/{habit_id}/entries/{local_date}".format(
            habit_id=quote(str(habit_id), safe=""),
            local_date=quote(str(local_date), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EntryRead | HTTPValidationError | None:
    if response.status_code == 200:
        response_200 = EntryRead.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EntryRead | HTTPValidationError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient | Client,
    body: HomeAssistantEntryWrite,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[EntryRead | HTTPValidationError]:
    """Entry Set

    Args:
        habit_id (UUID):
        local_date (datetime.date):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HomeAssistantEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntryRead | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        habit_id=habit_id,
        local_date=local_date,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient | Client,
    body: HomeAssistantEntryWrite,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> EntryRead | HTTPValidationError | None:
    """Entry Set

    Args:
        habit_id (UUID):
        local_date (datetime.date):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HomeAssistantEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntryRead | HTTPValidationError
    """

    return sync_detailed(
        habit_id=habit_id,
        local_date=local_date,
        client=client,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient | Client,
    body: HomeAssistantEntryWrite,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[EntryRead | HTTPValidationError]:
    """Entry Set

    Args:
        habit_id (UUID):
        local_date (datetime.date):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HomeAssistantEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntryRead | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        habit_id=habit_id,
        local_date=local_date,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient | Client,
    body: HomeAssistantEntryWrite,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> EntryRead | HTTPValidationError | None:
    """Entry Set

    Args:
        habit_id (UUID):
        local_date (datetime.date):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HomeAssistantEntryWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntryRead | HTTPValidationError
    """

    return (
        await asyncio_detailed(
            habit_id=habit_id,
            local_date=local_date,
            client=client,
            body=body,
            x_habit_ledger_token=x_habit_ledger_token,
            authorization=authorization,
        )
    ).parsed
