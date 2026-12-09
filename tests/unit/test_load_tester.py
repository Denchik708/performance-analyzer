import asyncio

import httpx
import pytest

from analyzer.load_tester import run_load_test, send_request

TEST_URL = "http://test/users/"


async def test_send_successful_request():
    def handler(request):
        return httpx.Response(200, json={"status": "ok"})

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        semaphore = asyncio.Semaphore(1)

        result = await send_request(client, TEST_URL, semaphore)

    assert result.success is True
    assert result.status_code == 200
    assert result.latency >= 0
    assert result.error is None


async def test_send_failed_request():
    def handler(request):
        return httpx.Response(500)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        semaphore = asyncio.Semaphore(1)

        result = await send_request(client, TEST_URL, semaphore)

    assert result.success is False
    assert result.status_code == 500
    assert result.latency >= 0


async def test_send_not_found_request():
    def handler(request):
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        semaphore = asyncio.Semaphore(1)

        result = await send_request(client, TEST_URL, semaphore)

    assert result.success is False
    assert result.status_code == 404


async def test_send_request_connection_error():
    def handler(request):
        raise httpx.ConnectError("Connection failed", request=request)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        semaphore = asyncio.Semaphore(1)

        result = await send_request(client, TEST_URL, semaphore)

    assert result.success is False
    assert result.status_code is None
    assert result.error is not None
    assert "Connection failed" in result.error


async def test_send_request_timeout():
    def handler(request):
        raise httpx.ReadTimeout("Request timed out", request=request)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        semaphore = asyncio.Semaphore(1)

        result = await send_request(client, TEST_URL, semaphore)

    assert result.success is False
    assert result.status_code is None
    assert result.error is not None


def mock_http_client(monkeypatch, handler):
    original_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)

        return original_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", create_client)


async def test_run_load_test_successful(monkeypatch):
    def handler(request):
        return httpx.Response(200)

    mock_http_client(monkeypatch, handler)

    result = await run_load_test(url=TEST_URL, count=20, concurrency=5, timeout=5.0)

    assert result.total_requests == 20
    assert result.successful_requests == 20
    assert result.failed_requests == 0
    assert result.error_rate == 0.0
    assert result.concurrency == 5
    assert result.duration > 0
    assert result.rps > 0


async def test_run_load_test_all_failed(monkeypatch):
    def handler(request):
        return httpx.Response(500)

    mock_http_client(monkeypatch, handler)

    result = await run_load_test(url=TEST_URL, count=10, concurrency=2, timeout=5.0)

    assert result.total_requests == 10
    assert result.successful_requests == 0
    assert result.failed_requests == 10
    assert result.error_rate == 100.0


async def test_run_load_test_mixed_results(monkeypatch):
    request_count = 0

    def handler(request):
        nonlocal request_count

        request_count += 1

        if request_count % 2 == 0:
            return httpx.Response(500)

        return httpx.Response(200)

    mock_http_client(monkeypatch, handler)

    result = await run_load_test(url=TEST_URL, count=10, concurrency=2, timeout=5.0)

    assert result.total_requests == 10
    assert result.successful_requests == 5
    assert result.failed_requests == 5
    assert result.error_rate == 50.0


async def test_run_load_test_concurrency(monkeypatch):
    active_requests = 0
    max_active_requests = 0

    async def handler(request):
        nonlocal active_requests
        nonlocal max_active_requests

        active_requests += 1

        max_active_requests = max(max_active_requests, active_requests)

        try:
            await asyncio.sleep(0.01)

            return httpx.Response(200)
        finally:
            active_requests -= 1

    mock_http_client(monkeypatch, handler)

    result = await run_load_test(url=TEST_URL, count=20, concurrency=3, timeout=5.0)

    assert result.total_requests == 20
    assert result.successful_requests == 20
    assert max_active_requests == 3
    assert active_requests == 0


@pytest.mark.parametrize("count", [0, -1])
async def test_run_load_test_invalid_count(count):
    with pytest.raises(ValueError):
        await run_load_test(url=TEST_URL, count=count, concurrency=1, timeout=5.0)


@pytest.mark.parametrize("concurrency", [0, -1])
async def test_run_load_test_invalid_concurrency(concurrency):
    with pytest.raises(ValueError):
        await run_load_test(
            url=TEST_URL, count=10, concurrency=concurrency, timeout=5.0
        )


@pytest.mark.parametrize("timeout", [0.0, -1.0])
async def test_run_load_test_invalid_timeout(timeout):
    with pytest.raises(ValueError):
        await run_load_test(url=TEST_URL, count=10, concurrency=2, timeout=timeout)
