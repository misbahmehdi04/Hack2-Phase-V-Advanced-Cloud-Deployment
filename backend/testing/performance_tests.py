from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import time
import json
import statistics
from dataclasses import dataclass
import logging
from enum import Enum
import requests
from concurrent.futures import ThreadPoolExecutor
import aiohttp
import psutil
import os


class PerformanceTestType(Enum):
    """
    Enum for different types of performance tests
    """
    LOAD_TEST = "load_test"
    STRESS_TEST = "stress_test"
    SOAK_TEST = "soak_test"
    SPIKE_TEST = "spike_test"
    SCALABILITY_TEST = "scalability_test"


@dataclass
class PerformanceResult:
    """
    Data class for performance test results
    """
    test_type: PerformanceTestType
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    requests_sent: int
    successful_requests: int
    failed_requests: int
    avg_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    throughput_requests_per_second: float
    errors: List[str]
    resource_usage: Dict[str, float]  # CPU, memory, etc.


class PerformanceTestService:
    """
    Service class for conducting performance tests
    """

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.test_results = []
        self.system_monitoring = True

    async def run_load_test(
        self,
        endpoint: str,
        duration_seconds: int = 60,
        concurrent_users: int = 10,
        request_rate_per_second: int = 5,
        test_data: Optional[Dict[str, Any]] = None
    ) -> PerformanceResult:
        """
        Run a load test on a specific endpoint

        Args:
            endpoint: The API endpoint to test
            duration_seconds: Duration of the test in seconds
            concurrent_users: Number of concurrent users/requests
            request_rate_per_second: Rate of requests per second
            test_data: Optional data to send with requests

        Returns:
            PerformanceResult with test metrics
        """
        start_time = datetime.utcnow()
        response_times = []
        successful_requests = 0
        failed_requests = 0
        errors = []

        # Prepare test data if not provided
        if test_data is None:
            test_data = {
                "title": "Performance Test Task",
                "description": f"Task created during performance test at {start_time.isoformat()}",
                "priority": 1,
                "completed": False
            }

        # Calculate total requests based on duration and rate
        total_requests = request_rate_per_second * duration_seconds

        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(concurrent_users)

        async def make_request():
            async with semaphore:
                try:
                    start_req_time = time.time()

                    async with aiohttp.ClientSession() as session:
                        if endpoint.startswith('/api/tasks'):
                            # For task-related endpoints, use POST method
                            url = f"{self.base_url}{endpoint}"
                            async with session.post(url, json=test_data) as response:
                                response_time = (time.time() - start_req_time) * 1000  # Convert to milliseconds
                                response_times.append(response_time)

                                if response.status == 200:
                                    nonlocal successful_requests
                                    successful_requests += 1
                                else:
                                    nonlocal failed_requests
                                    failed_requests += 1
                                    errors.append(f"Request failed with status {response.status}: {await response.text()}")
                        else:
                            # For other endpoints, use GET method
                            url = f"{self.base_url}{endpoint}"
                            async with session.get(url) as response:
                                response_time = (time.time() - start_req_time) * 1000  # Convert to milliseconds
                                response_times.append(response_time)

                                if 200 <= response.status < 300:
                                    nonlocal successful_requests
                                    successful_requests += 1
                                else:
                                    nonlocal failed_requests
                                    failed_requests += 1
                                    errors.append(f"Request failed with status {response.status}: {await response.text()}")

                except Exception as e:
                    nonlocal failed_requests
                    failed_requests += 1
                    errors.append(f"Request error: {str(e)}")

        # Calculate the time interval between requests based on the desired rate
        interval = 1.0 / request_rate_per_second

        # Create tasks to send requests at the specified rate
        tasks = []
        for i in range(total_requests):
            # Schedule the request with a delay to achieve the desired rate
            task = asyncio.create_task(
                asyncio.wait_for(make_request(), timeout=30.0)  # 30 second timeout per request
            )
            tasks.append(task)

            # Add delay between requests to achieve the target rate
            if i < total_requests - 1:  # Don't delay after the last request
                await asyncio.sleep(interval)

        # Wait for all requests to complete
        await asyncio.gather(*tasks, return_exceptions=True)

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Calculate metrics
        if response_times:
            avg_response_time = statistics.mean(response_times)
            p95_response_time = statistics.quantiles(response_times, n=20)[-1] if len(response_times) >= 20 else max(response_times)
            p99_response_time = statistics.quantiles(response_times, n=100)[-1] if len(response_times) >= 100 else max(response_times)
        else:
            avg_response_time = 0
            p95_response_time = 0
            p99_response_time = 0

        total_requests = successful_requests + failed_requests
        throughput = total_requests / duration if duration > 0 else 0

        # Get resource usage
        resource_usage = self._get_resource_usage()

        result = PerformanceResult(
            test_type=PerformanceTestType.LOAD_TEST,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=duration,
            requests_sent=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            avg_response_time_ms=avg_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            throughput_requests_per_second=throughput,
            errors=errors,
            resource_usage=resource_usage
        )

        self.test_results.append(result)
        return result

    async def run_stress_test(
        self,
        endpoint: str,
        max_concurrent_users: int = 100,
        increment_step: int = 10,
        duration_per_step: int = 30
    ) -> List[PerformanceResult]:
        """
        Run a stress test by gradually increasing load until failure

        Args:
            endpoint: The API endpoint to test
            max_concurrent_users: Maximum number of concurrent users to test
            increment_step: Number of users to add at each step
            duration_per_step: Duration of each step in seconds

        Returns:
            List of PerformanceResult objects for each step
        """
        results = []

        for concurrent_users in range(increment_step, max_concurrent_users + 1, increment_step):
            print(f"Running stress test with {concurrent_users} concurrent users...")

            result = await self.run_load_test(
                endpoint=endpoint,
                duration_seconds=duration_per_step,
                concurrent_users=concurrent_users,
                request_rate_per_second=min(concurrent_users, 50)  # Cap at 50 req/sec per user
            )

            results.append(result)

            # Check if failure rate is too high to continue
            failure_rate = result.failed_requests / result.requests_sent if result.requests_sent > 0 else 0
            if failure_rate > 0.5:  # If more than 50% of requests are failing
                print(f"Stopping stress test at {concurrent_users} users due to high failure rate: {failure_rate:.2%}")
                break

        return results

    async def run_soak_test(
        self,
        endpoint: str,
        duration_hours: int = 1,
        concurrent_users: int = 5,
        request_rate_per_second: int = 1
    ) -> PerformanceResult:
        """
        Run a soak test (long-duration performance test)

        Args:
            endpoint: The API endpoint to test
            duration_hours: Duration of the test in hours
            concurrent_users: Number of concurrent users
            request_rate_per_second: Rate of requests per second

        Returns:
            PerformanceResult with test metrics
        """
        duration_seconds = duration_hours * 3600
        return await self.run_load_test(
            endpoint=endpoint,
            duration_seconds=duration_seconds,
            concurrent_users=concurrent_users,
            request_rate_per_second=request_rate_per_second
        )

    async def run_spike_test(
        self,
        endpoint: str,
        baseline_concurrent_users: int = 5,
        peak_concurrent_users: int = 50,
        spike_duration_seconds: int = 10,
        total_duration_seconds: int = 60
    ) -> PerformanceResult:
        """
        Run a spike test (sudden load increase/decrease)

        Args:
            endpoint: The API endpoint to test
            baseline_concurrent_users: Baseline number of concurrent users
            peak_concurrent_users: Peak number of concurrent users during spike
            spike_duration_seconds: Duration of the spike in seconds
            total_duration_seconds: Total test duration in seconds

        Returns:
            PerformanceResult with test metrics
        """
        start_time = datetime.utcnow()
        response_times = []
        successful_requests = 0
        failed_requests = 0
        errors = []

        # Prepare test data
        test_data = {
            "title": "Spike Test Task",
            "description": f"Spike test task created at {start_time.isoformat()}",
            "priority": 1,
            "completed": False
        }

        # Calculate total requests based on duration and rate
        request_rate = 5  # Fixed rate for spike test
        total_requests = request_rate * total_duration_seconds

        # Create semaphore to control concurrent requests
        # We'll dynamically adjust the semaphore based on current load
        baseline_semaphore = asyncio.Semaphore(baseline_concurrent_users)
        peak_semaphore = asyncio.Semaphore(peak_concurrent_users)

        async def make_request(current_semaphore):
            async with current_semaphore:
                try:
                    start_req_time = time.time()

                    async with aiohttp.ClientSession() as session:
                        url = f"{self.base_url}{endpoint}"
                        async with session.post(url, json=test_data) as response:
                            response_time = (time.time() - start_req_time) * 1000  # Convert to milliseconds
                            response_times.append(response_time)

                            if response.status == 200:
                                nonlocal successful_requests
                                successful_requests += 1
                            else:
                                nonlocal failed_requests
                                failed_requests += 1
                                errors.append(f"Request failed with status {response.status}: {await response.text()}")

                except Exception as e:
                    nonlocal failed_requests
                    failed_requests += 1
                    errors.append(f"Request error: {str(e)}")

        # Calculate the time interval between requests
        interval = 1.0 / request_rate

        # Create tasks with dynamic semaphore based on time
        tasks = []
        for i in range(total_requests):
            current_time = time.time()
            elapsed_time = current_time - start_time.timestamp()

            # Determine which semaphore to use based on current phase
            if (total_duration_seconds / 2 - spike_duration_seconds / 2) <= elapsed_time <= (total_duration_seconds / 2 + spike_duration_seconds / 2):
                # During spike period
                current_semaphore = peak_semaphore
            else:
                # During baseline period
                current_semaphore = baseline_semaphore

            task = asyncio.create_task(
                asyncio.wait_for(make_request(current_semaphore), timeout=30.0)
            )
            tasks.append(task)

            # Add delay between requests
            if i < total_requests - 1:
                await asyncio.sleep(interval)

        await asyncio.gather(*tasks, return_exceptions=True)

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Calculate metrics
        if response_times:
            avg_response_time = statistics.mean(response_times)
            p95_response_time = statistics.quantiles(response_times, n=20)[-1] if len(response_times) >= 20 else max(response_times)
            p99_response_time = statistics.quantiles(response_times, n=100)[-1] if len(response_times) >= 100 else max(response_times)
        else:
            avg_response_time = 0
            p95_response_time = 0
            p99_response_time = 0

        total_requests = successful_requests + failed_requests
        throughput = total_requests / duration if duration > 0 else 0

        # Get resource usage
        resource_usage = self._get_resource_usage()

        result = PerformanceResult(
            test_type=PerformanceTestType.SPIKE_TEST,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=duration,
            requests_sent=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            avg_response_time_ms=avg_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            throughput_requests_per_second=throughput,
            errors=errors,
            resource_usage=resource_usage
        )

        self.test_results.append(result)
        return result

    def _get_resource_usage(self) -> Dict[str, float]:
        """
        Get system resource usage during test
        """
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent,
            "timestamp": datetime.utcnow().isoformat()
        }

    def analyze_performance_results(self, results: List[PerformanceResult]) -> Dict[str, Any]:
        """
        Analyze performance test results and identify trends

        Args:
            results: List of performance test results to analyze

        Returns:
            Dictionary with analysis of performance trends
        """
        if not results:
            return {"error": "No results to analyze"}

        # Calculate overall metrics
        total_requests = sum(r.requests_sent for r in results)
        successful_requests = sum(r.successful_requests for r in results)
        failed_requests = sum(r.failed_requests for r in results)

        all_response_times = []
        for result in results:
            # For simplicity, we'll assume average response time represents individual response times
            all_response_times.extend([result.avg_response_time_ms] * result.requests_sent)

        analysis = {
            "overall_success_rate": successful_requests / total_requests if total_requests > 0 else 0,
            "average_response_time": statistics.mean(all_response_times) if all_response_times else 0,
            "p95_response_time": statistics.quantiles(all_response_times, n=20)[-1] if len(all_response_times) >= 20 else max(all_response_times) if all_response_times else 0,
            "p99_response_time": statistics.quantiles(all_response_times, n=100)[-1] if len(all_response_times) >= 100 else max(all_response_times) if all_response_times else 0,
            "average_throughput": statistics.mean([r.throughput_requests_per_second for r in results]) if results else 0,
            "peak_throughput": max([r.throughput_requests_per_second for r in results]) if results else 0,
            "test_summary": {
                "total_tests_run": len(results),
                "test_types": list(set(r.test_type.value for r in results)),
                "total_duration": sum(r.duration_seconds for r in results),
                "time_range": {
                    "start": min(r.start_time for r in results).isoformat(),
                    "end": max(r.end_time for r in results).isoformat()
                }
            },
            "resource_usage_trends": {
                "avg_cpu": statistics.mean([r.resource_usage.get("cpu_percent", 0) for r in results]),
                "avg_memory": statistics.mean([r.resource_usage.get("memory_percent", 0) for r in results]),
                "max_cpu": max([r.resource_usage.get("cpu_percent", 0) for r in results]),
                "max_memory": max([r.resource_usage.get("memory_percent", 0) for r in results])
            }
        }

        # Identify performance degradation trends
        if len(results) > 1:
            # Check if response times are increasing over time
            response_times_by_time = [(r.start_time, r.avg_response_time_ms) for r in results]
            response_times_by_time.sort(key=lambda x: x[0])

            if len(response_times_by_time) >= 2:
                early_avg = statistics.mean([rt for _, rt in response_times_by_time[:len(response_times_by_time)//2]])
                late_avg = statistics.mean([rt for _, rt in response_times_by_time[len(response_times_by_time)//2:]])

                analysis["degradation_trend"] = {
                    "early_avg_response_time": early_avg,
                    "late_avg_response_time": late_avg,
                    "degradation_percentage": ((late_avg - early_avg) / early_avg * 100) if early_avg > 0 else 0
                }

        return analysis

    def generate_performance_report(self, results: List[PerformanceResult]) -> str:
        """
        Generate a comprehensive performance test report

        Args:
            results: List of performance test results

        Returns:
            Formatted performance report as a string
        """
        if not results:
            return "# Performance Test Report\n\nNo test results available."

        analysis = self.analyze_performance_results(results)

        report = f"""# Performance Test Report

**Generated at:** {datetime.utcnow().isoformat()}
**Test Suite:** Todo App Phase V Performance Tests

## Executive Summary
- Total Tests Run: {analysis['test_summary']['total_tests_run']}
- Overall Success Rate: {analysis['overall_success_rate']:.2%}
- Average Response Time: {analysis['average_response_time']:.2f}ms
- P95 Response Time: {analysis['p95_response_time']:.2f}ms
- P99 Response Time: {analysis['p99_response_time']:.2f}ms
- Average Throughput: {analysis['average_throughput']:.2f} req/s
- Peak Throughput: {analysis['peak_throughput']:.2f} req/s

## Test Details
"""

        for i, result in enumerate(results):
            success_rate = result.successful_requests / result.requests_sent if result.requests_sent > 0 else 0
            report += f"""
### Test {i+1}: {result.test_type.value}
- **Duration:** {result.duration_seconds:.2f}s
- **Requests:** {result.requests_sent} ({result.successful_requests} successful, {result.failed_requests} failed)
- **Success Rate:** {success_rate:.2%}
- **Avg Response Time:** {result.avg_response_time_ms:.2f}ms
- **P95 Response Time:** {result.p95_response_time_ms:.2f}ms
- **P99 Response Time:** {result.p99_response_time_ms:.2f}ms
- **Throughput:** {result.throughput_requests_per_second:.2f} req/s
"""

        report += f"""
## Resource Usage
- Average CPU Usage: {analysis['resource_usage_trends']['avg_cpu']:.2f}%
- Average Memory Usage: {analysis['resource_usage_trends']['avg_memory']:.2f}%
- Peak CPU Usage: {analysis['resource_usage_trends']['max_cpu']:.2f}%
- Peak Memory Usage: {analysis['resource_usage_trends']['max_memory']:.2f}%

## Performance Analysis
- Degradation Trend: {analysis.get('degradation_trend', {}).get('degradation_percentage', 0):+.2f}% change over test duration

## Recommendations
Based on the performance test results:
"""

        # Add specific recommendations based on results
        if analysis['p95_response_time'] > 1000:  # More than 1 second
            report += "- ⚠️  P95 response time exceeds 1 second - consider optimization\n"
        else:
            report += "- ✅ P95 response time is acceptable\n"

        if analysis['overall_success_rate'] < 0.95:  # Less than 95%
            report += "- ⚠️  Success rate below 95% - investigate failures\n"
        else:
            report += "- ✅ Success rate is acceptable\n"

        if analysis.get('degradation_trend', {}).get('degradation_percentage', 0) > 10:  # More than 10% degradation
            report += "- ⚠️  Performance degradation observed over time - investigate memory leaks or resource exhaustion\n"
        else:
            report += "- ✅ No significant performance degradation over time\n"

        report += f"""
- Target: Maintain response times under 500ms for 95% of requests
- Target: Achieve 99%+ success rate under normal load conditions

## Raw Results Data
```json
{json.dumps([{
    "test_type": r.test_type.value,
    "duration_seconds": r.duration_seconds,
    "requests_sent": r.requests_sent,
    "successful_requests": r.successful_requests,
    "failed_requests": r.failed_requests,
    "success_rate": r.successful_requests/r.requests_sent if r.requests_sent > 0 else 0,
    "avg_response_time_ms": r.avg_response_time_ms,
    "p95_response_time_ms": r.p95_response_time_ms,
    "p99_response_time_ms": r.p99_response_time_ms,
    "throughput_rps": r.throughput_requests_per_second
} for r in results], indent=2, default=str)}
```
"""

        return report

    def run_comprehensive_performance_suite(self) -> Dict[str, Any]:
        """
        Run a comprehensive performance test suite covering all major endpoints

        Returns:
            Dictionary with all test results and analysis
        """
        endpoints_to_test = [
            "/api/tasks/",
            "/api/tasks/search",
            "/api/tasks/filter",
            "/api/users/me",
            "/api/tags/"
        ]

        all_results = []
        test_suite_start = datetime.utcnow()

        for endpoint in endpoints_to_test:
            print(f"Running performance tests for endpoint: {endpoint}")

            # Run load test
            load_result = asyncio.run(
                self.run_load_test(
                    endpoint=endpoint,
                    duration_seconds=30,  # 30 seconds for each endpoint
                    concurrent_users=10,
                    request_rate_per_second=5
                )
            )
            all_results.append(load_result)

            # For task-related endpoints, also run stress test
            if "tasks" in endpoint:
                stress_results = asyncio.run(
                    self.run_stress_test(
                        endpoint=endpoint,
                        max_concurrent_users=50,
                        increment_step=10,
                        duration_per_step=15
                    )
                )
                all_results.extend(stress_results)

        test_suite_end = datetime.utcnow()

        analysis = self.analyze_performance_results(all_results)
        report = self.generate_performance_report(all_results)

        comprehensive_results = {
            "test_suite_start": test_suite_start.isoformat(),
            "test_suite_end": test_suite_end.isoformat(),
            "total_duration_seconds": (test_suite_end - test_suite_start).total_seconds(),
            "endpoints_tested": endpoints_to_test,
            "individual_results": all_results,
            "analysis": analysis,
            "report": report,
            "recommendations": analysis.get("recommendations", [])
        }

        return comprehensive_results

    def run_database_performance_tests(self) -> PerformanceResult:
        """
        Run specific performance tests for database operations
        """
        start_time = datetime.utcnow()
        response_times = []
        successful_requests = 0
        failed_requests = 0
        errors = []

        # Test different database operations
        operations = [
            {"name": "create_task", "endpoint": "/api/tasks/", "method": "POST", "data": {"title": "DB Perf Test", "description": "Database performance test task"}},
            {"name": "get_tasks", "endpoint": "/api/tasks/", "method": "GET", "data": None},
            {"name": "update_task", "endpoint": "/api/tasks/", "method": "GET"},  # We'll get a task first to update
            {"name": "filter_tasks", "endpoint": "/api/tasks/filter", "method": "GET", "params": {"priority": 1}},
        ]

        for operation in operations:
            try:
                op_start = time.time()

                async with aiohttp.ClientSession() as session:
                    url = f"{self.base_url}{operation['endpoint']}"

                    if operation['method'] == 'POST':
                        async with session.post(url, json=operation.get('data', {})) as response:
                            op_time = (time.time() - op_start) * 1000
                            response_times.append(op_time)

                            if response.status == 200:
                                successful_requests += 1
                            else:
                                failed_requests += 1
                                errors.append(f"{operation['name']} failed: {response.status}")

                    elif operation['method'] == 'GET':
                        params = operation.get('params', {})
                        async with session.get(url, params=params) as response:
                            op_time = (time.time() - op_start) * 1000
                            response_times.append(op_time)

                            if 200 <= response.status < 300:
                                successful_requests += 1
                            else:
                                failed_requests += 1
                                errors.append(f"{operation['name']} failed: {response.status}")

            except Exception as e:
                failed_requests += 1
                errors.append(f"{operation['name']} error: {str(e)}")

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Calculate metrics
        if response_times:
            avg_response_time = statistics.mean(response_times)
            p95_response_time = statistics.quantiles(response_times, n=20)[-1] if len(response_times) >= 20 else max(response_times)
            p99_response_time = statistics.quantiles(response_times, n=100)[-1] if len(response_times) >= 100 else max(response_times)
        else:
            avg_response_time = 0
            p95_response_time = 0
            p99_response_time = 0

        total_requests = successful_requests + failed_requests
        throughput = total_requests / duration if duration > 0 else 0

        # Get resource usage
        resource_usage = self._get_resource_usage()

        result = PerformanceResult(
            test_type=PerformanceTestType.LOAD_TEST,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=duration,
            requests_sent=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            avg_response_time_ms=avg_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            throughput_requests_per_second=throughput,
            errors=errors,
            resource_usage=resource_usage
        )

        self.test_results.append(result)
        return result

    def run_event_processing_performance_test(self) -> PerformanceResult:
        """
        Run performance tests for event processing components
        """
        start_time = datetime.utcnow()
        response_times = []
        successful_requests = 0
        failed_requests = 0
        errors = []

        # Test event publishing and processing performance
        # This would involve creating tasks that trigger events and measuring processing time
        for i in range(50):  # Test with 50 events
            try:
                event_start = time.time()

                # Create a task that would trigger events
                task_data = {
                    "title": f"Performance Test Task {i}",
                    "description": f"Task created for event processing performance test #{i}",
                    "due_date": (datetime.utcnow() + timedelta(days=1)).isoformat(),
                    "priority": i % 4,  # Cycle through priority levels
                    "tags": ["performance", "test"],
                    "recurrence_rule": "FREQ=DAILY;INTERVAL=1" if i % 10 == 0 else None  # Every 10th task is recurring
                }

                async with aiohttp.ClientSession() as session:
                    url = f"{self.base_url}/api/tasks/"
                    async with session.post(url, json=task_data) as response:
                        event_time = (time.time() - event_start) * 1000
                        response_times.append(event_time)

                        if response.status == 200:
                            successful_requests += 1
                        else:
                            failed_requests += 1
                            errors.append(f"Task creation failed: {response.status}")

            except Exception as e:
                failed_requests += 1
                errors.append(f"Event processing test error: {str(e)}")

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Calculate metrics
        if response_times:
            avg_response_time = statistics.mean(response_times)
            p95_response_time = statistics.quantiles(response_times, n=20)[-1] if len(response_times) >= 20 else max(response_times)
            p99_response_time = statistics.quantiles(response_times, n=100)[-1] if len(response_times) >= 100 else max(response_times)
        else:
            avg_response_time = 0
            p95_response_time = 0
            p99_response_time = 0

        total_requests = successful_requests + failed_requests
        throughput = total_requests / duration if duration > 0 else 0

        # Get resource usage
        resource_usage = self._get_resource_usage()

        result = PerformanceResult(
            test_type=PerformanceTestType.LOAD_TEST,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=duration,
            requests_sent=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            avg_response_time_ms=avg_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            throughput_requests_per_second=throughput,
            errors=errors,
            resource_usage=resource_usage
        )

        self.test_results.append(result)
        return result


class PerformanceOptimizationService:
    """
    Service class for performance optimization recommendations and tracking
    """

    def __init__(self):
        self.optimization_history = []
        self.performance_bottlenecks = []

    def identify_bottlenecks(self, performance_results: List[PerformanceResult]) -> List[Dict[str, Any]]:
        """
        Identify potential performance bottlenecks from test results
        """
        bottlenecks = []

        for result in performance_results:
            # Check for high response times
            if result.avg_response_time_ms > 1000:  # More than 1 second
                bottlenecks.append({
                    "type": "high_response_time",
                    "severity": "high",
                    "location": f"{result.test_type.value} test",
                    "metric": f"Average response time: {result.avg_response_time_ms}ms",
                    "recommendation": "Investigate database queries, add caching, or optimize code paths",
                    "timestamp": result.start_time.isoformat()
                })

            # Check for high failure rates
            if result.requests_sent > 0:
                failure_rate = result.failed_requests / result.requests_sent
                if failure_rate > 0.1:  # More than 10% failure rate
                    bottlenecks.append({
                        "type": "high_failure_rate",
                        "severity": "critical",
                        "location": f"{result.test_type.value} test",
                        "metric": f"Failure rate: {failure_rate:.2%}",
                        "recommendation": "Check system resources, error handling, and service dependencies",
                        "timestamp": result.start_time.isoformat()
                    })

            # Check for resource usage issues
            if result.resource_usage.get("cpu_percent", 0) > 80:
                bottlenecks.append({
                    "type": "high_cpu_usage",
                    "severity": "medium",
                    "location": f"{result.test_type.value} test",
                    "metric": f"CPU usage: {result.resource_usage['cpu_percent']}%",
                    "recommendation": "Optimize CPU-intensive operations, consider scaling options",
                    "timestamp": result.start_time.isoformat()
                })

            if result.resource_usage.get("memory_percent", 0) > 80:
                bottlenecks.append({
                    "type": "high_memory_usage",
                    "severity": "medium",
                    "location": f"{result.test_type.value} test",
                    "metric": f"Memory usage: {result.resource_usage['memory_percent']}%",
                    "recommendation": "Check for memory leaks, optimize data structures, consider garbage collection",
                    "timestamp": result.start_time.isoformat()
                })

        self.performance_bottlenecks.extend(bottlenecks)
        return bottlenecks

    def generate_optimization_report(self, performance_results: List[PerformanceResult]) -> Dict[str, Any]:
        """
        Generate a performance optimization report
        """
        bottlenecks = self.identify_bottlenecks(performance_results)

        # Group bottlenecks by severity
        critical_bottlenecks = [b for b in bottlenecks if b["severity"] == "critical"]
        high_bottlenecks = [b for b in bottlenecks if b["severity"] == "high"]
        medium_bottlenecks = [b for b in bottlenecks if b["severity"] == "medium"]

        # Identify optimization opportunities
        optimization_opportunities = []

        # Check if caching could help (high repeated queries)
        avg_response_time = statistics.mean([r.avg_response_time_ms for r in performance_results])
        if avg_response_time > 500:
            optimization_opportunities.append({
                "opportunity": "Implement caching layer",
                "impact": "high",
                "effort": "medium",
                "description": "With average response times above 500ms, implementing a caching layer could significantly improve performance"
            })

        # Check if database optimization is needed
        db_slow_results = [r for r in performance_results if "db" in r.test_type.value.lower() or r.avg_response_time_ms > 800]
        if db_slow_results:
            optimization_opportunities.append({
                "opportunity": "Database query optimization",
                "impact": "high",
                "effort": "medium",
                "description": "Database operations show high response times, suggesting indexing or query optimization is needed"
            })

        # Check if async processing could help
        if any(r.throughput_requests_per_second < 5 for r in performance_results):
            optimization_opportunities.append({
                "opportunity": "Implement async processing",
                "impact": "medium",
                "effort": "high",
                "description": "Low throughput suggests operations could benefit from asynchronous processing"
            })

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "performance_analysis": {
                "total_tests": len(performance_results),
                "average_response_time": avg_response_time,
                "p95_response_time": statistics.mean([r.p95_response_time_ms for r in performance_results]),
                "p99_response_time": statistics.mean([r.p99_response_time_ms for r in performance_results]),
                "average_throughput": statistics.mean([r.throughput_requests_per_second for r in performance_results if r.throughput_requests_per_second > 0]),
            },
            "bottlenecks": {
                "critical": critical_bottlenecks,
                "high": high_bottlenecks,
                "medium": medium_bottlenecks
            },
            "optimization_opportunities": optimization_opportunities,
            "recommendations": [
                "Address critical bottlenecks first",
                "Implement caching for frequently accessed data",
                "Optimize database queries and add proper indexing",
                "Consider adding a CDN for static assets",
                "Review and optimize Dapr component configurations",
                "Implement proper connection pooling",
                "Add performance monitoring and alerting"
            ],
            "next_steps": [
                "Fix critical performance issues",
                "Implement recommended optimizations",
                "Re-run performance tests to validate improvements",
                "Set up continuous performance monitoring"
            ]
        }

    def track_optimization_progress(self, optimization_id: str, before_results: List[PerformanceResult], after_results: List[PerformanceResult]) -> Dict[str, Any]:
        """
        Track the progress of optimizations by comparing before/after results
        """
        before_avg = statistics.mean([r.avg_response_time_ms for r in before_results])
        after_avg = statistics.mean([r.avg_response_time_ms for r in after_results])

        improvement = ((before_avg - after_avg) / before_avg * 100) if before_avg > 0 else 0

        optimization_record = {
            "optimization_id": optimization_id,
            "before_avg_response_time": before_avg,
            "after_avg_response_time": after_avg,
            "improvement_percentage": improvement,
            "tests_run_before": len(before_results),
            "tests_run_after": len(after_results),
            "timestamp": datetime.utcnow().isoformat()
        }

        self.optimization_history.append(optimization_record)
        return optimization_record


# Global instances for easy access
performance_test_service = PerformanceTestService()
performance_optimization_service = PerformanceOptimizationService()


def run_comprehensive_performance_testing(base_url: str = "http://localhost:8000") -> Dict[str, Any]:
    """
    Convenience function to run comprehensive performance testing
    """
    service = PerformanceTestService(base_url=base_url)
    return service.run_comprehensive_performance_suite()


def run_load_test_on_endpoint(
    endpoint: str,
    base_url: str = "http://localhost:8000",
    duration: int = 60,
    users: int = 10,
    rate: int = 5
) -> PerformanceResult:
    """
    Convenience function to run a load test on a specific endpoint
    """
    service = PerformanceTestService(base_url=base_url)
    return asyncio.run(
        service.run_load_test(
            endpoint=endpoint,
            duration_seconds=duration,
            concurrent_users=users,
            request_rate_per_second=rate
        )
    )


def run_stress_test_on_endpoint(
    endpoint: str,
    base_url: str = "http://localhost:8000",
    max_users: int = 100
) -> List[PerformanceResult]:
    """
    Convenience function to run a stress test on a specific endpoint
    """
    service = PerformanceTestService(base_url=base_url)
    return asyncio.run(
        service.run_stress_test(
            endpoint=endpoint,
            max_concurrent_users=max_users
        )
    )


def generate_performance_optimization_report(performance_results: List[PerformanceResult]) -> Dict[str, Any]:
    """
    Convenience function to generate a performance optimization report
    """
    return performance_optimization_service.generate_optimization_report(performance_results)


def identify_performance_bottlenecks(performance_results: List[PerformanceResult]) -> List[Dict[str, Any]]:
    """
    Convenience function to identify performance bottlenecks
    """
    return performance_optimization_service.identify_bottlenecks(performance_results)


def run_database_performance_tests(base_url: str = "http://localhost:8000") -> PerformanceResult:
    """
    Convenience function to run database-specific performance tests
    """
    service = PerformanceTestService(base_url=base_url)
    return service.run_database_performance_tests()


def run_event_processing_performance_test(base_url: str = "http://localhost:8000") -> PerformanceResult:
    """
    Convenience function to run event processing performance tests
    """
    service = PerformanceTestService(base_url=base_url)
    return service.run_event_processing_performance_test()


def get_performance_test_summary(results: List[PerformanceResult]) -> Dict[str, Any]:
    """
    Get a summary of performance test results
    """
    if not results:
        return {"error": "No results to summarize"}

    total_requests = sum(r.requests_sent for r in results)
    successful_requests = sum(r.successful_requests for r in results)
    failed_requests = sum(r.failed_requests for r in results)
    success_rate = successful_requests / total_requests if total_requests > 0 else 0

    return {
        "total_tests": len(results),
        "total_requests": total_requests,
        "successful_requests": successful_requests,
        "failed_requests": failed_requests,
        "success_rate": success_rate,
        "average_response_time_ms": statistics.mean([r.avg_response_time_ms for r in results]),
        "p95_response_time_ms": statistics.mean([r.p95_response_time_ms for r in results]),
        "p99_response_time_ms": statistics.mean([r.p99_response_time_ms for r in results]),
        "average_throughput_rps": statistics.mean([r.throughput_requests_per_second for r in results]),
        "timestamp": datetime.utcnow().isoformat()
    }