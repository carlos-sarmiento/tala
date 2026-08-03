import datetime
from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...types import Response


def _get_kwargs(
    habit_id: UUID,
    local_date: datetime.date,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/api/home-assistant/habits/{habit_id}/entries/{local_date}".format(
            habit_id=quote(str(habit_id), safe=""),
            local_date=quote(str(local_date), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | HTTPValidationError | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | HTTPValidationError]:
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
    client: AuthenticatedClient,
) -> Response[Any | HTTPValidationError]:
    """Entry Clear

    Args:
        habit_id (UUID):
        local_date (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        habit_id=habit_id,
        local_date=local_date,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient,
) -> Any | HTTPValidationError | None:
    """Entry Clear

    Args:
        habit_id (UUID):
        local_date (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | HTTPValidationError
    """

    return sync_detailed(
        habit_id=habit_id,
        local_date=local_date,
        client=client,
    ).parsed


async def asyncio_detailed(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient,
) -> Response[Any | HTTPValidationError]:
    """Entry Clear

    Args:
        habit_id (UUID):
        local_date (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        habit_id=habit_id,
        local_date=local_date,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    habit_id: UUID,
    local_date: datetime.date,
    *,
    client: AuthenticatedClient,
) -> Any | HTTPValidationError | None:
    """Entry Clear

    Args:
        habit_id (UUID):
        local_date (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | HTTPValidationError
    """

    return (
        await asyncio_detailed(
            habit_id=habit_id,
            local_date=local_date,
            client=client,
        )
    ).parsed
