from statistics import median

from analyzer.models import (
    PerformanceReport,
    MetricComparison
)


def calculate_improvement(
    before: float,
    after: float,
    higher_is_better: bool = False
) -> float | None:

    if before == 0:
        return 0.0 if after == 0 else None

    if higher_is_better:
        return (after - before) / before * 100

    return (before - after) / before * 100


def create_comparison(
    source: str,
    target: str,
    metric: str,
    unit: str,
    before: float,
    after: float,
    higher_is_better: bool = False
) -> MetricComparison:

    improvement = calculate_improvement(
        before,
        after,
        higher_is_better
    )

    if before == after:
        status = "unchanged"

    elif higher_is_better:
        status = (
            "improved" if after > before else "degraded"
        )

    else:
        status = (
            "improved" if after < before else "degraded"
        )

    return MetricComparison(
        source=source,
        target=target,
        metric=metric,
        unit=unit,
        before=before,
        after=after,
        improvement_percent=improvement,
        status=status
    )


def collect_metrics(
    report: PerformanceReport
) -> dict:

    metrics = {}

    for item in report.load_results:

        metrics[
            ("HTTP", item.url, "average_latency", "ms", False)
        ] = item.average_latency

        metrics[
            ("HTTP", item.url, "p95", "ms", False)
        ] = item.p95

        metrics[
            ("HTTP", item.url, "p99", "ms", False)
        ] = item.p99

        metrics[
            ("HTTP", item.url, "rps", "req/s", True)
        ] = item.rps

        metrics[
            ("HTTP", item.url, "error_rate", "%", False)
        ] = item.error_rate

    for item in report.timing_stats:

        metrics[
            (
                "Python",
                item.function_name,
                "average_duration",
                "ms",
                False
            )
        ] = item.average_duration

        metrics[
            (
                "Python",
                item.function_name,
                "p95",
                "ms",
                False
            )
        ] = item.p95

    for item in report.sql_results:

        metrics[
            (
                "SQL",
                item.query_name,
                "execution_time",
                "ms",
                False
            )
        ] = item.execution_time

    return metrics


def aggregate_metrics(
    reports: list[PerformanceReport]
) -> dict:

    if not reports:
        raise ValueError("No reports provided")

    collected = [
        collect_metrics(report)
        for report in reports
    ]

    expected_keys = set(collected[0])

    for metrics in collected:
        if set(metrics) != expected_keys:
            raise ValueError(
                "Reports contain different metrics"
            )

    return {
        key: float(median(
            metrics[key] for metrics in collected
        ))
        for key in collected[0]
    }


def compare_reports(
    before_reports: list[PerformanceReport],
    after_reports: list[PerformanceReport]
) -> list[MetricComparison]:

    reports = before_reports + after_reports

    if not before_reports or not after_reports:
        raise ValueError(
            "Both experiment groups must contain reports"
        )

    settings = {
        (
            report.base_url,
            report.requests_per_endpoint,
            report.concurrency,
            report.iterations
        )
        for report in reports
    }

    if len(settings) != 1:
        raise ValueError(
            "Experiment parameters must be identical"
        )

    before_metrics = aggregate_metrics(before_reports)
    after_metrics = aggregate_metrics(after_reports)

    if set(before_metrics) != set(after_metrics):
        raise ValueError(
            "Before and after metrics do not match"
        )

    comparisons = []

    for key, before in before_metrics.items():

        source, target, metric, unit, higher_is_better = key

        after = after_metrics[key]

        comparisons.append(create_comparison(
            source=source,
            target=target,
            metric=metric,
            unit=unit,
            before=before,
            after=after,
            higher_is_better=higher_is_better
        ))

    return comparisons