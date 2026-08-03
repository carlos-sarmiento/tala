from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.section_patch import SectionPatch
from ...models.section_read import SectionRead
from ...types import UNSET, Response, Unset


def _get_kwargs(
    section_id: UUID,
    *,
    body: SectionPatch,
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
        "url": "/api/sections/{section_id}".format(
            section_id=quote(str(section_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> HTTPValidationError | SectionRead | None:
    if response.status_code == 200:
        response_200 = SectionRead.from_dict(response.json())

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
) -> Response[HTTPValidationError | SectionRead]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    section_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SectionPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[HTTPValidationError | SectionRead]:
    """Sections Patch

    Args:
        section_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (SectionPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SectionRead]
    """

    kwargs = _get_kwargs(
        section_id=section_id,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    section_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SectionPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> HTTPValidationError | SectionRead | None:
    """Sections Patch

    Args:
        section_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (SectionPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SectionRead
    """

    return sync_detailed(
        section_id=section_id,
        client=client,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    section_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SectionPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[HTTPValidationError | SectionRead]:
    """Sections Patch

    Args:
        section_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (SectionPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SectionRead]
    """

    kwargs = _get_kwargs(
        section_id=section_id,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    section_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SectionPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> HTTPValidationError | SectionRead | None:
    """Sections Patch

    Args:
        section_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (SectionPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SectionRead
    """

    return (
        await asyncio_detailed(
            section_id=section_id,
            client=client,
            body=body,
            x_habit_ledger_token=x_habit_ledger_token,
            authorization=authorization,
        )
    ).parsed
