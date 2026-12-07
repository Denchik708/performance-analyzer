import json
from dataclasses import asdict
from pathlib import Path
from analyzer.models import Bottleneck
from analyzer.models import FunctionProfile, FunctionTimingStats
from analyzer.models import QueryAnalysisResult, SQLBottleneck
from analyzer.models import PerformanceReport


def save_profile_report(
    profiles: list[FunctionProfile],
    filepath: str
) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = [asdict(profile) for profile in profiles]

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def save_timing_report(
    stats: list[FunctionTimingStats],
    filepath: str
) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = [asdict(item) for item in stats]

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

def save_bottleneck_report(
    bottlenecks: list[Bottleneck],
    filepath: str
) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = [asdict(item) for item in bottlenecks]

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

def save_sql_analysis_report(
    results: list[QueryAnalysisResult],
    filepath: str
) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = [asdict(item) for item in results]

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def save_sql_bottleneck_report(
    bottlenecks: list[SQLBottleneck],
    filepath: str
) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = [asdict(item) for item in bottlenecks]

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

def save_performance_report(
    report: PerformanceReport,
    filepath: str
) -> None:

    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = asdict(report)

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )