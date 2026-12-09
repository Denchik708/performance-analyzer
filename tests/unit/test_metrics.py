import pytest

from analyzer.metrics import calculate_metrics, calculate_timing_stats
from analyzer.models import RequestResult, TimingResult


def test_calculate_metrics_successful_requests():
    results = [
        RequestResult(latency=100.0, status_code=200, success=True),
        RequestResult(latency=200.0, status_code=200, success=True),
        RequestResult(latency=300.0, status_code=200, success=True),
    ]

    metrics = calculate_metrics(
        results=results, url="http://127.0.0.1:8000/users/", concurrency=1, duration=2.0
    )

    assert metrics.total_requests == 3
    assert metrics.successful_requests == 3
    assert metrics.failed_requests == 0
    assert metrics.error_rate == 0.0

    assert metrics.min_latency == 100.0
    assert metrics.max_latency == 300.0
    assert metrics.average_latency == 200.0

    assert metrics.p50 == 200.0
    assert metrics.p95 == pytest.approx(290.0)
    assert metrics.p99 == pytest.approx(298.0)

    assert metrics.rps == 1.5


def test_calculate_metrics_failed_requests():
    results = [
        RequestResult(latency=100.0, status_code=200, success=True),
        RequestResult(latency=200.0, status_code=200, success=True),
        RequestResult(latency=300.0, status_code=500, success=False),
        RequestResult(latency=400.0, status_code=404, success=False),
    ]

    metrics = calculate_metrics(
        results=results, url="http://127.0.0.1:8000/users/", concurrency=2, duration=2.0
    )

    assert metrics.total_requests == 4
    assert metrics.successful_requests == 2
    assert metrics.failed_requests == 2
    assert metrics.error_rate == 50.0

    assert metrics.min_latency == 100.0
    assert metrics.max_latency == 400.0
    assert metrics.average_latency == 250.0

    assert metrics.p50 == 250.0
    assert metrics.p95 == pytest.approx(385.0)
    assert metrics.p99 == pytest.approx(397.0)

    assert metrics.rps == 2.0


def test_calculate_metrics_empty_results():
    with pytest.raises(ValueError):
        calculate_metrics(
            results=[], url="http://127.0.0.1:8000/users/", concurrency=1, duration=2.0
        )


def test_calculate_metrics_zero_duration():
    results = [RequestResult(latency=100.0, status_code=200, success=True)]

    with pytest.raises(ValueError):
        calculate_metrics(
            results=results,
            url="http://127.0.0.1:8000/users/",
            concurrency=1,
            duration=0.0,
        )


def test_calculate_metrics_negative_duration():
    results = [RequestResult(latency=100.0, status_code=200, success=True)]

    with pytest.raises(ValueError):
        calculate_metrics(
            results=results,
            url="http://127.0.0.1:8000/users/",
            concurrency=1,
            duration=-1.0,
        )


def test_calculate_metrics_single_request():
    results = [RequestResult(latency=150.0, status_code=200, success=True)]

    metrics = calculate_metrics(
        results=results, url="http://127.0.0.1:8000/users/", concurrency=1, duration=2.0
    )

    assert metrics.total_requests == 1
    assert metrics.successful_requests == 1
    assert metrics.failed_requests == 0
    assert metrics.error_rate == 0.0

    assert metrics.min_latency == 150.0
    assert metrics.max_latency == 150.0
    assert metrics.average_latency == 150.0

    assert metrics.p50 == 150.0
    assert metrics.p95 == 150.0
    assert metrics.p99 == 150.0

    assert metrics.rps == 0.5


def test_calculate_timing_stats_single_function():
    results = [
        TimingResult(function_name="get_users", duration=100.0, success=True),
        TimingResult(function_name="get_users", duration=200.0, success=True),
        TimingResult(function_name="get_users", duration=300.0, success=False),
    ]

    stats = calculate_timing_stats(results)

    assert len(stats) == 1

    function_stats = stats[0]

    assert function_stats.function_name == "get_users"
    assert function_stats.total_calls == 3
    assert function_stats.successful_calls == 2
    assert function_stats.failed_calls == 1

    assert function_stats.min_duration == 100.0
    assert function_stats.max_duration == 300.0
    assert function_stats.average_duration == 200.0
    assert function_stats.p95 == pytest.approx(290.0)


def test_calculate_timing_stats_multiple_functions():
    results = [
        TimingResult("get_users", 100.0, True),
        TimingResult("get_products", 50.0, True),
        TimingResult("get_users", 200.0, True),
        TimingResult("get_products", 150.0, True),
    ]

    stats = calculate_timing_stats(results)

    assert len(stats) == 2

    stats_by_name = {item.function_name: item for item in stats}

    users_stats = stats_by_name["get_users"]
    products_stats = stats_by_name["get_products"]

    assert users_stats.total_calls == 2
    assert users_stats.average_duration == 150.0

    assert products_stats.total_calls == 2
    assert products_stats.average_duration == 100.0


def test_calculate_timing_stats_empty_results():
    stats = calculate_timing_stats([])

    assert stats == []


def test_calculate_timing_stats_all_failed():
    results = [
        TimingResult("get_users", 100.0, False),
        TimingResult("get_users", 200.0, False),
    ]

    stats = calculate_timing_stats(results)

    assert len(stats) == 1
    assert stats[0].total_calls == 2
    assert stats[0].successful_calls == 0
    assert stats[0].failed_calls == 2
    assert stats[0].average_duration == 150.0
