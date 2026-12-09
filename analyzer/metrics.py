from collections import defaultdict
from statistics import mean

import numpy as np

from analyzer.models import (
    FunctionTimingStats,
    LoadTestResult,
    RequestResult,
    TimingResult,
)


def calculate_metrics(
    results: list[RequestResult], url: str, concurrency: int, duration: float
) -> LoadTestResult:

    if not results:
        raise ValueError("Request results cannot be empty")

    if duration <= 0:
        raise ValueError("Duration must be positive")

    latencies = [result.latency for result in results]

    total_requests = len(results)
    successful_requests = sum(1 for result in results if result.success)
    failed_requests = total_requests - successful_requests
    error_rate = failed_requests / total_requests * 100

    return LoadTestResult(
        url=url,
        concurrency=concurrency,
        total_requests=total_requests,
        successful_requests=successful_requests,
        failed_requests=failed_requests,
        error_rate=error_rate,
        min_latency=min(latencies),
        max_latency=max(latencies),
        average_latency=mean(latencies),
        p50=float(np.percentile(latencies, 50)),
        p95=float(np.percentile(latencies, 95)),
        p99=float(np.percentile(latencies, 99)),
        duration=duration,
        rps=total_requests / duration,
    )


def calculate_timing_stats(results: list[TimingResult]) -> list[FunctionTimingStats]:

    groups = defaultdict(list)

    for result in results:
        groups[result.function_name].append(result)

    stats = []

    for function_name, function_results in groups.items():
        durations = [result.duration for result in function_results]

        total_calls = len(function_results)
        successful_calls = sum(1 for result in function_results if result.success)
        failed_calls = total_calls - successful_calls

        stats.append(
            FunctionTimingStats(
                function_name=function_name,
                total_calls=total_calls,
                successful_calls=successful_calls,
                failed_calls=failed_calls,
                min_duration=min(durations),
                max_duration=max(durations),
                average_duration=mean(durations),
                p95=float(np.percentile(durations, 95)),
            )
        )

    return stats
