from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chart_patch import ChartPatch
from ...models.chart_read import ChartRead
from ...models.http_validation_error import HTTPValidationError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    chart_id: UUID,
    *,
    body: ChartPatch,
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
        "url": "/api/charts/{chart_id}".format(
            chart_id=quote(str(chart_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChartRead | HTTPValidationError | None:
    if response.status_code == 200:
        response_200 = ChartRead.from_dict(response.json())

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
) -> Response[ChartRead | HTTPValidationError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    chart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChartPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[ChartRead | HTTPValidationError]:
    """Charts Patch

    Args:
        chart_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (ChartPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChartRead | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        chart_id=chart_id,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    chart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChartPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> ChartRead | HTTPValidationError | None:
    """Charts Patch

    Args:
        chart_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (ChartPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChartRead | HTTPValidationError
    """

    return sync_detailed(
        chart_id=chart_id,
        client=client,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    chart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChartPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[ChartRead | HTTPValidationError]:
    """Charts Patch

    Args:
        chart_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (ChartPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChartRead | HTTPValidationError]
    """

    kwargs = _get_kwargs(
        chart_id=chart_id,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    chart_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChartPatch,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> ChartRead | HTTPValidationError | None:
    """Charts Patch

    Args:
        chart_id (UUID):
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (ChartPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChartRead | HTTPValidationError
    """

    return (
        await asyncio_detailed(
            chart_id=chart_id,
            client=client,
            body=body,
            x_habit_ledger_token=x_habit_ledger_token,
            authorization=authorization,
        )
    ).parsed
