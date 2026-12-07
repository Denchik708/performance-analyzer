import asyncio
import httpx
import argparse
from time import perf_counter
from analyzer.metrics import calculate_metrics
from analyzer.models import RequestResult, LoadTestResult



async def send_request(client: httpx.AsyncClient, url: str, semaphore: asyncio.Semaphore) -> RequestResult:
    async with semaphore:
        start = perf_counter()
        try:
            response = await client.get(url)
            latency = (perf_counter() - start) * 1000
            status_code = response.status_code
            success = response.is_success
            return RequestResult(latency=latency,status_code=status_code,success=success)
        except httpx.RequestError as e:
            latency = (perf_counter() - start) * 1000
            return RequestResult(latency=latency,status_code=None,success=False,error=str(e))

async def run_load_test(
    url: str,
    count: int = 100,
    concurrency: int = 10,
    timeout: float = 5.0
) -> LoadTestResult:

    if count <= 0:
        raise ValueError("Count must be positive")

    if concurrency <= 0:
        raise ValueError("Concurrency must be positive")

    if timeout <= 0:
        raise ValueError("Timeout must be positive")

    semaphore = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(
        trust_env=False,
        timeout=timeout
    ) as client:

        tasks = [
            send_request(client, url, semaphore)
            for _ in range(count)
        ]

        start = perf_counter()
        results = list(await asyncio.gather(*tasks))
        duration = perf_counter() - start

    return calculate_metrics(
        results=results,
        url=url,
        concurrency=concurrency,
        duration=duration
    )

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Web application performance analyzer"
    )

    parser.add_argument(
        "--url",
        type=str,
        required=True,
        help="Target endpoint URL"
    )

    parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="Total number of requests"
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10,
        help="Maximum concurrent requests"
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="HTTP timeout in seconds"
    )

    return parser.parse_args()

async def main() -> None:
    args = parse_args()

    result = await run_load_test(
        url=args.url,
        count=args.count,
        concurrency=args.concurrency,
        timeout=args.timeout
    )

    print("\n--- Results ---")
    print(f"URL: {result.url}")
    print(f"Concurrency: {result.concurrency}")
    print(f"Total requests: {result.total_requests}")
    print(f"Successful requests: {result.successful_requests}")
    print(f"Failed requests: {result.failed_requests}")
    print(f"Error rate: {result.error_rate:.2f}%")
    print(f"Min latency: {result.min_latency:.2f} ms")
    print(f"Max latency: {result.max_latency:.2f} ms")
    print(f"Average latency: {result.average_latency:.2f} ms")
    print(f"P50: {result.p50:.2f} ms")
    print(f"P95: {result.p95:.2f} ms")
    print(f"P99: {result.p99:.2f} ms")
    print(f"Duration: {result.duration:.2f} s")
    print(f"RPS: {result.rps:.2f}")


if __name__ == "__main__":
    asyncio.run(main())
