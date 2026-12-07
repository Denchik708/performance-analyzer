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