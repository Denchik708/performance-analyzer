from analyzer.models import FunctionTimingStats, Bottleneck


def detect_bottlenecks(
    stats: list[FunctionTimingStats],
    average_threshold: float = 300.0,
    p95_threshold: float = 200.0,
    instability_threshold: float = 3.0
) -> list[Bottleneck]:

    bottlenecks = []

    for item in stats:

        if item.average_duration >= average_threshold:
            bottlenecks.append(Bottleneck(
                function_name=item.function_name,
                issue_type="slow_function",
                severity="high",
                description=(
                    f"Average duration is {item.average_duration:.2f} ms "
                    f"(threshold: {average_threshold} ms)"
                ),
                recommendation=(
                    "Analyze function logic, database queries "
                    "and execution plans."
                )
            ))

        if item.p95 >= p95_threshold:
            bottlenecks.append(Bottleneck(
                function_name=item.function_name,
                issue_type="high_latency",
                severity="medium",
                description=(
                    f"P95 is {item.p95:.2f} ms "
                    f"(threshold: {p95_threshold} ms)"
                ),
                recommendation=(
                    "Investigate slow executions and database "
                    "or resource contention."
                )
            ))

        if item.min_duration > 0:
            ratio = item.max_duration / item.min_duration

            if ratio >= instability_threshold:
                bottlenecks.append(Bottleneck(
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
                    )
                ))

        if item.failed_calls > 0:
            bottlenecks.append(Bottleneck(
                function_name=item.function_name,
                issue_type="execution_errors",
                severity="high",
                description=(
                    f"{item.failed_calls} of "
                    f"{item.total_calls} calls failed"
                ),
                recommendation=(
                    "Analyze application logs and exception handling."
                )
            ))

    return bottlenecks