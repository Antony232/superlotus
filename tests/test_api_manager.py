import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import aiohttp

from core.api_manager import APIManager


class _FakeResponse:
    def __init__(self, status: int, payload):
        self.status = status
        self._payload = payload

    async def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _FakeRequestContext:
    def __init__(self, response=None, error=None):
        self._response = response
        self._error = error

    async def __aenter__(self):
        if self._error is not None:
            raise self._error
        return self._response

    async def __aexit__(self, exc_type, exc, tb):
        return False


class _RequestSequence:
    def __init__(self, *items):
        self._items = list(items)
        self.call_count = 0

    def __call__(self, *args, **kwargs):
        self.call_count += 1
        return self._items.pop(0)


class APIManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_retries_on_429_then_succeeds(self) -> None:
        manager = APIManager()
        manager.max_retries = 3
        manager.rate_limit = AsyncMock()
        manager.ensure_session = AsyncMock()
        manager.session = SimpleNamespace()
        manager.session.request = _RequestSequence(
            _FakeRequestContext(_FakeResponse(429, {})),
            _FakeRequestContext(
                _FakeResponse(200, {"apiVersion": "v2", "data": {"ok": True}})
            ),
        )

        with patch("core.api_manager.asyncio.sleep", new=AsyncMock()) as sleep_mock:
            result = await manager.request("GET", "/test")

        self.assertEqual({"ok": True}, result)
        self.assertEqual(2, manager.session.request.call_count)
        sleep_mock.assert_awaited_once()

    async def test_request_returns_none_on_invalid_payload(self) -> None:
        manager = APIManager()
        manager.rate_limit = AsyncMock()
        manager.ensure_session = AsyncMock()
        manager.session = SimpleNamespace()
        manager.session.request = lambda *args, **kwargs: _FakeRequestContext(
            _FakeResponse(200, {"data": {"ok": True}})
        )

        result = await manager.request("GET", "/test")

        self.assertIsNone(result)

    async def test_request_returns_none_on_client_error(self) -> None:
        manager = APIManager()
        manager.rate_limit = AsyncMock()
        manager.ensure_session = AsyncMock()
        manager.session = SimpleNamespace()
        manager.session.request = lambda *args, **kwargs: _FakeRequestContext(
            error=aiohttp.ClientError("boom")
        )

        result = await manager.request("GET", "/test")

        self.assertIsNone(result)
