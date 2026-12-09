from dataclasses import dataclass


@dataclass
class RequestResult:
    latency: float
    status_code: int | None
    success: bool
    error: str | None = None


@dataclass
class LoadTestResult:
    url: str
    concurrency: int
    total_requests: int
    successful_requests: int
    failed_requests: int
    error_rate: float
    min_latency: float
    max_latency: float
    average_latency: float
    p50: float
    p95: float
    p99: float
    duration: float
    rps: float


@dataclass
class FunctionProfile:
    filename: str
    line_number: int
    function_name: str
    primitive_calls: int
    total_calls: int
    total_time: float
    cumulative_time: float


@dataclass
class TimingResult:
    function_name: str
    duration: float
    success: bool


@dataclass
class FunctionTimingStats:
    function_name: str
    total_calls: int
    successful_calls: int
    failed_calls: int
    min_duration: float
    max_duration: float
    average_duration: float
    p95: float


@dataclass
class Bottleneck:
    function_name: str
    issue_type: str
    severity: str
    description: str
    recommendation: str


@dataclass
class QueryPlanNode:
    node_type: str
    relation_name: str | None
    index_name: str | None
    actual_rows: int
    actual_loops: int
    actual_total_time: float
    planned_rows: int
    rows_removed_by_filter: int
    shared_hit_blocks: int
    shared_read_blocks: int
    sort_method: str | None
    sort_space_type: str | None


@dataclass
class QueryAnalysisResult:
    query_name: str
    query: str
    planning_time: float
    execution_time: float
    nodes: list[QueryPlanNode]
    execution_plan: dict


@dataclass
class SQLBottleneck:
    query_name: str
    node_type: str
    issue_type: str
    severity: str
    description: str
    recommendation: str


@dataclass
class PerformanceIssue:
    source: str
    target: str
    issue_type: str
    severity: str
    description: str
    recommendation: str


@dataclass
class PerformanceReport:
    created_at: str
    base_url: str
    requests_per_endpoint: int
    concurrency: int
    iterations: int
    load_results: list[LoadTestResult]
    function_profiles: list[FunctionProfile]
    timing_stats: list[FunctionTimingStats]
    sql_results: list[QueryAnalysisResult]
    issues: list[PerformanceIssue]


@dataclass
class MetricComparison:
    source: str
    target: str
    metric: str
    unit: str
    before: float
    after: float
    improvement_percent: float | None
    status: str
