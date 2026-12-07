from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from analyzer.models import PerformanceReport


BLUE = "#3478F6"
LIGHT_BLUE = "#93B9FC"
RED = "#FF453A"
ORANGE = "#FF9F0A"
GREEN = "#30D158"


def configure_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.alpha": 0.2,
        "font.size": 10,
        "axes.titlesize": 15,
        "axes.titleweight": "bold"
    })


def save_figure(fig, filepath: Path) -> None:
    fig.tight_layout()

    fig.savefig(
        filepath,
        dpi=150,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)


def create_http_latency_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    results = sorted(
        report.load_results,
        key=lambda item: item.average_latency,
        reverse=True
    )

    labels = [
        urlsplit(item.url).path
        for item in results
    ]

    averages = [
        item.average_latency for item in results
    ]

    p95_values = [
        item.p95 for item in results
    ]

    positions = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.barh(
        [position - 0.18 for position in positions],
        averages,
        height=0.35,
        color=BLUE,
        label="Average"
    )

    ax.barh(
        [position + 0.18 for position in positions],
        p95_values,
        height=0.35,
        color=LIGHT_BLUE,
        label="P95"
    )

    ax.set_yticks(positions, labels)
    ax.invert_yaxis()

    ax.set_xlabel("Response time, ms")
    ax.set_title("HTTP endpoint latency")

    ax.legend()

    save_figure(fig, filepath)


def create_rps_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    results = sorted(
        report.load_results,
        key=lambda item: item.rps,
        reverse=True
    )

    labels = [
        urlsplit(item.url).path
        for item in results
    ]

    values = [
        item.rps for item in results
    ]

    fig, ax = plt.subplots(figsize=(11, 6))

    bars = ax.barh(
        labels,
        values,
        color=BLUE
    )

    ax.invert_yaxis()
    ax.set_xlabel("Requests per second")
    ax.set_title("HTTP endpoint throughput")

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=4
    )

    ax.margins(x=0.15)

    save_figure(fig, filepath)


def create_python_timing_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    results = sorted(
        report.timing_stats,
        key=lambda item: item.average_duration,
        reverse=True
    )

    labels = [
        item.function_name.split(".")[-1]
        for item in results
    ]

    averages = [
        item.average_duration for item in results
    ]

    p95_values = [
        item.p95 for item in results
    ]

    positions = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(11, 5))

    ax.barh(
        [position - 0.18 for position in positions],
        averages,
        height=0.35,
        color=BLUE,
        label="Average"
    )

    ax.barh(
        [position + 0.18 for position in positions],
        p95_values,
        height=0.35,
        color=LIGHT_BLUE,
        label="P95"
    )

    ax.set_yticks(positions, labels)
    ax.invert_yaxis()

    ax.set_xlabel("Execution time, ms")
    ax.set_title("Python function execution time")

    ax.legend()

    save_figure(fig, filepath)


def create_sql_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    results = sorted(
        report.sql_results,
        key=lambda item: item.execution_time,
        reverse=True
    )

    labels = [
        item.query_name for item in results
    ]

    values = [
        item.execution_time for item in results
    ]

    colors = [
        ORANGE if value >= 200 else BLUE
        for value in values
    ]

    fig, ax = plt.subplots(figsize=(11, 5))

    bars = ax.barh(
        labels,
        values,
        color=colors
    )

    ax.invert_yaxis()

    ax.axvline(
        200,
        color=RED,
        linestyle="--",
        label="Threshold: 200 ms"
    )

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=4
    )

    ax.margins(x=0.15)

    ax.set_xlabel("Execution time, ms")
    ax.set_title("SQL query execution time")

    ax.legend()

    save_figure(fig, filepath)


def create_severity_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    counts = Counter(
        issue.severity for issue in report.issues
    )

    severity_colors = {
        "high": RED,
        "medium": ORANGE,
        "low": GREEN
    }

    labels = [
        severity for severity in severity_colors
        if counts[severity] > 0
    ]

    fig, ax = plt.subplots(figsize=(7, 5))

    if not labels:
        ax.text(
            0.5,
            0.5,
            "No issues detected",
            ha="center",
            va="center",
            fontsize=16
        )

        ax.axis("off")

    else:
        values = [
            counts[label] for label in labels
        ]

        colors = [
            severity_colors[label] for label in labels
        ]

        ax.pie(
            values,
            labels=[label.upper() for label in labels],
            colors=colors,
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={
                "width": 0.35,
                "edgecolor": "white"
            }
        )

        ax.text(
            0,
            0,
            str(sum(values)),
            ha="center",
            va="center",
            fontsize=24,
            fontweight="bold"
        )

    ax.set_title("Bottlenecks by severity")

    save_figure(fig, filepath)


def create_issues_source_chart(
    report: PerformanceReport,
    filepath: Path
) -> None:

    counts = Counter(
        issue.source for issue in report.issues
    )

    labels = ["HTTP", "Python", "SQL"]

    values = [
        counts[label] for label in labels
    ]

    fig, ax = plt.subplots(figsize=(7, 5))

    bars = ax.bar(
        labels,
        values,
        color=BLUE,
        width=0.5
    )

    ax.bar_label(
        bars,
        padding=4
    )

    ax.margins(y=0.15)

    ax.set_ylabel("Number of issues")
    ax.set_title("Bottlenecks by analysis level")

    save_figure(fig, filepath)


def generate_charts(
    report: PerformanceReport,
    output_dir: str
) -> None:

    configure_style()

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    create_http_latency_chart(
        report,
        directory / "http_latency.png"
    )

    create_rps_chart(
        report,
        directory / "http_rps.png"
    )

    create_python_timing_chart(
        report,
        directory / "python_timing.png"
    )

    create_sql_chart(
        report,
        directory / "sql_execution.png"
    )

    create_severity_chart(
        report,
        directory / "issues_severity.png"
    )

    create_issues_source_chart(
        report,
        directory / "issues_source.png"
    )