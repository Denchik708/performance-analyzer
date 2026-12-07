from dataclasses import asdict, fields
from pathlib import Path

import pandas as pd

from analyzer.models import (
    PerformanceReport,
    LoadTestResult,
    FunctionProfile,
    FunctionTimingStats,
    PerformanceIssue
)


def save_csv_reports(
    report: PerformanceReport,
    output_dir: str
) -> None:

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    http_df = pd.DataFrame(
        [asdict(item) for item in report.load_results],
        columns=[field.name for field in fields(LoadTestResult)]
    )

    profiling_df = pd.DataFrame(
        [asdict(item) for item in report.function_profiles],
        columns=[field.name for field in fields(FunctionProfile)]
    )

    timing_df = pd.DataFrame(
        [asdict(item) for item in report.timing_stats],
        columns=[
            field.name for field in fields(FunctionTimingStats)
        ]
    )

    sql_df = pd.DataFrame([
        {
            "query_name": item.query_name,
            "planning_time": item.planning_time,
            "execution_time": item.execution_time,
            "total_nodes": len(item.nodes)
        }
        for item in report.sql_results
    ], columns=[
        "query_name",
        "planning_time",
        "execution_time",
        "total_nodes"
    ])

    issues_df = pd.DataFrame(
        [asdict(item) for item in report.issues],
        columns=[field.name for field in fields(PerformanceIssue)]
    )

    reports = {
        "http_metrics.csv": http_df,
        "python_profiling.csv": profiling_df,
        "python_timing.csv": timing_df,
        "sql_metrics.csv": sql_df,
        "bottlenecks.csv": issues_df
    }

    for filename, dataframe in reports.items():
        dataframe.to_csv(
            directory / filename,
            index=False,
            encoding="utf-8-sig"
        )