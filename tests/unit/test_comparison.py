import pytest

from analyzer.comparison import (
    aggregate_metrics,
    calculate_improvement,
    collect_metrics,
    compare_reports,
    create_comparison,
)
from analyzer.models import LoadTestResult, PerformanceReport


def create_report(average_latency=100.0, concurrency=10):
    load_result = LoadTestResult(
        url="http://127.0.0.1:8000/users/",
        concurrency=concurrency,
        total_requests=100,
        successful_requests=100,
        failed_requests=0,
        error_rate=0.0,
        min_latency=50.0,
        max_latency=500.0,
        average_latency=average_latency,
        p50=average_latency,
        p95=400.0,
        p99=450.0,
        duration=10.0,
        rps=10.0,
    )

    return PerformanceReport(
        created_at="2026-12-09T12:00:00",
        base_url="http://127.0.0.1:8000",
        requests_per_endpoint=100,
        concurrency=concurrency,
        iterations=20,
        load_results=[load_result],
        function_profiles=[],
        timing_stats=[],
        sql_results=[],
        issues=[],
    )


def test_calculate_improvement():
    result = calculate_improvement(before=100.0, after=60.0)

    assert result == 40.0


def test_performance_degradation():
    result = calculate_improvement(before=100.0, after=150.0)

    assert result == -50.0


def test_unchanged_performance():
    result = calculate_improvement(before=100.0, after=100.0)

    assert result == 0.0


def test_rps_improvement():
    result = calculate_improvement(before=100.0, after=150.0, higher_is_better=True)

    assert result == 50.0


def test_zero_before():
    result = calculate_improvement(before=0.0, after=50.0)

    assert result is None


def test_both_zero():
    result = calculate_improvement(before=0.0, after=0.0)

    assert result == 0.0


def test_create_comparison_improved():
    result = create_comparison(
        source="HTTP",
        target="/users/",
        metric="average_latency",
        unit="ms",
        before=200.0,
        after=100.0,
    )

    assert result.source == "HTTP"
    assert result.target == "/users/"
    assert result.metric == "average_latency"
    assert result.unit == "ms"
    assert result.before == 200.0
    assert result.after == 100.0
    assert result.improvement_percent == 50.0
    assert result.status == "improved"


def test_create_comparison_degraded():
    result = create_comparison(
        source="HTTP",
        target="/users/",
        metric="average_latency",
        unit="ms",
        before=100.0,
        after=150.0,
    )

    assert result.improvement_percent == -50.0
    assert result.status == "degraded"


def test_create_comparison_unchanged():
    result = create_comparison(
        source="HTTP",
        target="/users/",
        metric="average_latency",
        unit="ms",
        before=100.0,
        after=100.0,
    )

    assert result.improvement_percent == 0.0
    assert result.status == "unchanged"


def test_create_comparison_rps():
    result = create_comparison(
        source="HTTP",
        target="/users/",
        metric="rps",
        unit="requests/sec",
        before=50.0,
        after=100.0,
        higher_is_better=True,
    )

    assert result.improvement_percent == 100.0
    assert result.status == "improved"


def test_create_comparison_zero_before():
    result = create_comparison(
        source="HTTP",
        target="/users/",
        metric="error_rate",
        unit="%",
        before=0.0,
        after=10.0,
    )

    assert result.improvement_percent is None
    assert result.status == "degraded"


def test_collect_metrics():
    report = create_report()

    metrics = collect_metrics(report)

    assert len(metrics) == 5


def test_aggregate_metrics():
    reports = [
        create_report(average_latency=100.0),
        create_report(average_latency=200.0),
        create_report(average_latency=400.0),
    ]

    metrics = aggregate_metrics(reports)

    assert len(metrics) == 5
    assert 200.0 in metrics.values()


def test_compare_reports_improvement():
    before_reports = [create_report(average_latency=200.0)]

    after_reports = [create_report(average_latency=100.0)]

    comparisons = compare_reports(before_reports, after_reports)

    assert len(comparisons) == 5

    assert any(
        item.before == 200.0
        and item.after == 100.0
        and item.improvement_percent == 50.0
        and item.status == "improved"
        for item in comparisons
    )


def test_compare_reports_unchanged():
    before_reports = [create_report()]
    after_reports = [create_report()]

    comparisons = compare_reports(before_reports, after_reports)

    assert len(comparisons) == 5

    assert all(item.status == "unchanged" for item in comparisons)


def test_compare_reports_multiple_experiments():
    before_reports = [
        create_report(average_latency=200.0),
        create_report(average_latency=300.0),
        create_report(average_latency=500.0),
    ]

    after_reports = [
        create_report(average_latency=50.0),
        create_report(average_latency=100.0),
        create_report(average_latency=150.0),
    ]

    comparisons = compare_reports(before_reports, after_reports)

    assert any(
        item.before == 300.0
        and item.after == 100.0
        and item.improvement_percent == pytest.approx(66.6667)
        and item.status == "improved"
        for item in comparisons
    )


def test_compare_reports_empty_before():
    with pytest.raises(ValueError):
        compare_reports([], [create_report()])


def test_compare_reports_empty_after():
    with pytest.raises(ValueError):
        compare_reports([create_report()], [])


def test_compare_reports_different_parameters():
    before_reports = [create_report(concurrency=10)]

    after_reports = [create_report(concurrency=20)]

    with pytest.raises(ValueError):
        compare_reports(before_reports, after_reports)


def test_compare_reports_different_metrics():
    before_report = create_report()
    after_report = create_report()

    after_report.load_results = []

    with pytest.raises(ValueError):
        compare_reports([before_report], [after_report])
