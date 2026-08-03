from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.habit_read import HabitRead
from ...models.habit_reorder import HabitReorder
from ...models.http_validation_error import HTTPValidationError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: HabitReorder,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_habit_ledger_token, Unset):
        headers["x-habit-ledger-token"] = x_habit_ledger_token

    if not isinstance(authorization, Unset):
        headers["authorization"] = authorization

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/habits/reorder",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> HTTPValidationError | list[HabitRead] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = HabitRead.from_dict(response_200_item_data)

            response_200.append(response_200_item)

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
) -> Response[HTTPValidationError | list[HabitRead]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HabitReorder,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[HTTPValidationError | list[HabitRead]]:
    """Habits Reorder

    Args:
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HabitReorder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | list[HabitRead]]
    """

    kwargs = _get_kwargs(
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: HabitReorder,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> HTTPValidationError | list[HabitRead] | None:
    """Habits Reorder

    Args:
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HabitReorder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | list[HabitRead]
    """

    return sync_detailed(
        client=client,
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HabitReorder,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> Response[HTTPValidationError | list[HabitRead]]:
    """Habits Reorder

    Args:
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HabitReorder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | list[HabitRead]]
    """

    kwargs = _get_kwargs(
        body=body,
        x_habit_ledger_token=x_habit_ledger_token,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: HabitReorder,
    x_habit_ledger_token: None | str | Unset = UNSET,
    authorization: None | str | Unset = UNSET,
) -> HTTPValidationError | list[HabitRead] | None:
    """Habits Reorder

    Args:
        x_habit_ledger_token (None | str | Unset):
        authorization (None | str | Unset):
        body (HabitReorder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | list[HabitRead]
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_habit_ledger_token=x_habit_ledger_token,
            authorization=authorization,
        )
    ).parsed
