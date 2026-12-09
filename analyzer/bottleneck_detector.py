from analyzer.models import (
    Bottleneck,
    FunctionTimingStats,
    LoadTestResult,
    PerformanceIssue,
    SQLBottleneck,
)


def detect_bottlenecks(
    stats: list[FunctionTimingStats],
    average_threshold: float = 300.0,
    p95_threshold: float = 200.0,
    instability_threshold: float = 3.0,
) -> list[Bottleneck]:

    bottlenecks = []

    for item in stats:
        if item.average_duration >= average_threshold:
            bottlenecks.append(
                Bottleneck(
                    function_name=item.function_name,
                    issue_type="slow_function",
                    severity="high",
                    description=(
                        f"Average duration is {item.average_duration:.2f} ms "
                        f"(threshold: {average_threshold} ms)"
                    ),
                    recommendation=(
                        "Analyze function logic, database queries and execution plans."
                    ),
                )
            )

        if item.p95 >= p95_threshold:
            bottlenecks.append(
                Bottleneck(
                    function_name=item.function_name,
                    issue_type="high_latency",
                    severity="medium",
                    description=(
                        f"P95 is {item.p95:.2f} ms (threshold: {p95_threshold} ms)"
                    ),
                    recommendation=(
                        "Investigate slow executions and database "
                        "or resource contention."
                    ),
                )
            )

        if item.min_duration > 0:
            ratio = item.max_duration / item.min_duration

            if ratio >= instability_threshold:
                bottlenecks.append(
                    Bottleneck(
                        function_name=item.function_name,
                        issue_type="unstable_execution",
                        severity="medium",
                        description=(
                            f"Max/Min duration ratio is {ratio:.2f} "
                            f"(threshold: {instability_threshold})"
                        ),
                        recommendation=(
                            "Investigate caching, resource contention "
                            "and database execution variability."
                        ),
                    )
                )

        if item.failed_calls > 0:
            bottlenecks.append(
                Bottleneck(
                    function_name=item.function_name,
                    issue_type="execution_errors",
                    severity="high",
                    description=(
                        f"{item.failed_calls} of {item.total_calls} calls failed"
                    ),
                    recommendation=("Analyze application logs and exception handling."),
                )
            )

    return bottlenecks


def detect_http_bottlenecks(
    results: list[LoadTestResult],
    average_threshold: float = 500.0,
    p95_threshold: float = 1000.0,
    error_rate_threshold: float = 1.0,
) -> list[PerformanceIssue]:

    issues = []

    for result in results:
        if result.average_latency >= average_threshold:
            issues.append(
                PerformanceIssue(
                    source="HTTP",
                    target=result.url,
                    issue_type="slow_endpoint",
                    severity="high",
                    description=(
                        f"Average latency: "
                        f"{result.average_latency:.2f} ms "
                        f"(threshold: {average_threshold} ms)"
                    ),
                    recommendation=("Analyze endpoint logic and database queries."),
                )
            )

        if result.p95 >= p95_threshold:
            issues.append(
                PerformanceIssue(
                    source="HTTP",
                    target=result.url,
                    issue_type="high_p95_latency",
                    severity="medium",
                    description=(
                        f"P95 latency: {result.p95:.2f} ms "
                        f"(threshold: {p95_threshold} ms)"
                    ),
                    recommendation=(
                        "Investigate slow requests, connection pools "
                        "and resource contention."
                    ),
                )
            )

        if result.failed_requests > 0 and result.error_rate >= error_rate_threshold:
            issues.append(
                PerformanceIssue(
                    source="HTTP",
                    target=result.url,
                    issue_type="high_error_rate",
                    severity="high",
                    description=(
                        f"Error rate: {result.error_rate:.2f}% "
                        f"(threshold: {error_rate_threshold}%)"
                    ),
                    recommendation=(
                        "Check application logs, HTTP status codes "
                        "and request timeouts."
                    ),
                )
            )

    return issues


def combine_bottlenecks(
    http_issues: list[PerformanceIssue],
    python_issues: list[Bottleneck],
    sql_issues: list[SQLBottleneck],
) -> list[PerformanceIssue]:

    issues = list(http_issues)

    for item in python_issues:
        issues.append(
            PerformanceIssue(
                source="Python",
                target=item.function_name,
                issue_type=item.issue_type,
                severity=item.severity,
                description=item.description,
                recommendation=item.recommendation,
            )
        )

    for item in sql_issues:
        issues.append(
            PerformanceIssue(
                source="SQL",
                target=item.query_name,
                issue_type=item.issue_type,
                severity=item.severity,
                description=(f"{item.node_type}: {item.description}"),
                recommendation=item.recommendation,
            )
        )

    severity_order = {"high": 0, "medium": 1, "low": 2}

    return sorted(issues, key=lambda item: severity_order.get(item.severity, 3))
