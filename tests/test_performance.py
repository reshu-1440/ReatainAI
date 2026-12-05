"""Performance and concurrent reliability tests (RET-043)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import statistics
import time


def test_sequential_prediction_latency_under_budget(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key
    latencies_ms: list[float] = []

    for _ in range(30):
        t0 = time.perf_counter()
        resp = client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": raw_key},
            json=sample_customer_payload,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert resp.status_code == 200
        latencies_ms.append(elapsed_ms)

    p50 = statistics.median(latencies_ms)
    p95 = sorted(latencies_ms)[int(0.95 * len(latencies_ms)) - 1]
    assert p95 < 250.0, f"p95 latency too high: {p95:.2f} ms (p50={p50:.2f} ms)"


def test_concurrent_prediction_requests(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key

    def call_once(_idx: int) -> int:
        resp = client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": raw_key},
            json=sample_customer_payload,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = list(pool.map(call_once, range(18)))

    assert all(code == 200 for code in statuses)
