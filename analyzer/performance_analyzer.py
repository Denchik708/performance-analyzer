import cProfile
import pstats

from datetime import datetime, timezone

from sqlalchemy import text

from app.core.database import async_session

from analyzer.models import (
    LoadTestResult,
    FunctionProfile,
    FunctionTimingStats,
    QueryAnalysisResult,
    SQLBottleneck,
    PerformanceReport
)

from analyzer.endpoints import ENDPOINTS
from analyzer.load_tester import run_load_test

from analyzer.timing import (
    get_timing_results,
    clear_timing_results
)

from analyzer.metrics import calculate_timing_stats

from analyzer.profiler import (
    extract_profiles,
    filter_project_functions
)

from analyzer.sql_queries import ANALYTICS_QUERIES

from analyzer.sql_analyzer import (
    analyze_query,
    detect_sql_bottlenecks
)

from analyzer.bottleneck_detector import (
    detect_bottlenecks,
    detect_http_bottlenecks,
    combine_bottlenecks
)

from scripts.measure_app import run_measurements
from scripts.profile_app import run_analytics


async def run_http_analysis(
    base_url: str,
    count: int,
    concurrency: int,
    timeout: float
) -> list[LoadTestResult]:

    results = []

    for name, endpoint in ENDPOINTS.items():
        url = f"{base_url.rstrip('/')}{endpoint}"

        print(f"\nTesting endpoint: {name}")

        result = await run_load_test(
            url=url,
            count=count,
            concurrency=concurrency,
            timeout=timeout
        )

        results.append(result)

        print(f"Average: {result.average_latency:.2f} ms")
        print(f"P95: {result.p95:.2f} ms")
        print(f"RPS: {result.rps:.2f}")
        print(f"Error rate: {result.error_rate:.2f}%")

    return results


async def run_python_profiling() -> list[FunctionProfile]:

    profiler = cProfile.Profile()

    profiler.enable()

    try:
        await run_analytics()
    finally:
        profiler.disable()

    stats = pstats.Stats(profiler)
    profiles = extract_profiles(stats)

    project_profiles = filter_project_functions(profiles)

    return sorted(
        project_profiles,
        key=lambda item: item.cumulative_time,
        reverse=True
    )


async def run_python_analysis(
    iterations: int
) -> list[FunctionTimingStats]:

    clear_timing_results()

    await run_measurements(iterations=iterations)

    results = get_timing_results()
    stats = calculate_timing_stats(results)

    return sorted(
        stats,
        key=lambda item: item.average_duration,
        reverse=True
    )


async def run_sql_analysis() -> tuple[
    list[QueryAnalysisResult],
    list[SQLBottleneck]
]:

    results = []
    issues = []

    async with async_session() as session:

        await session.execute(
            text("SET TRANSACTION READ ONLY")
        )

        await session.execute(
            text("SET LOCAL statement_timeout = '30s'")
        )

        for query_name, query in ANALYTICS_QUERIES.items():

            result = await analyze_query(
                session=session,
                query_name=query_name,
                query=query
            )

            results.append(result)
            issues.extend(detect_sql_bottlenecks(result))

            print(
                f"{query_name}: "
                f"{result.execution_time:.2f} ms"
            )

    return results, issues


async def run_full_analysis(
    base_url: str = "http://127.0.0.1:8000",
    count: int = 100,
    concurrency: int = 10,
    timeout: float = 5.0,
    iterations: int = 20
) -> PerformanceReport:

    if min(count, concurrency, iterations) <= 0 or timeout <= 0:
        raise ValueError("Analysis parameters must be positive")

    created_at = datetime.now(timezone.utc).isoformat()

    print("\n=== Stage 1: HTTP load testing ===")

    load_results = await run_http_analysis(
        base_url=base_url,
        count=count,
        concurrency=concurrency,
        timeout=timeout
    )

    print("\n=== Stage 2: Python profiling ===")

    function_profiles = await run_python_profiling()

    print("\n=== Stage 3: Python timing analysis ===")

    timing_stats = await run_python_analysis(iterations)

    print("\n=== Stage 4: SQL analysis ===")

    sql_results, sql_issues = await run_sql_analysis()

    print("\n=== Stage 5: Bottleneck detection ===")

    http_issues = detect_http_bottlenecks(load_results)
    python_issues = detect_bottlenecks(timing_stats)

    issues = combine_bottlenecks(
        http_issues=http_issues,
        python_issues=python_issues,
        sql_issues=sql_issues
    )

    return PerformanceReport(
        created_at=created_at,
        base_url=base_url,
        requests_per_endpoint=count,
        concurrency=concurrency,
        iterations=iterations,
        load_results=load_results,
        function_profiles=function_profiles,
        timing_stats=timing_stats,
        sql_results=sql_results,
        issues=issues
    )