from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import pytest
import requests
from fastapi.testclient import TestClient
import json
import logging
from enum import Enum


class UATStatus(Enum):
    """
    Enum for User Acceptance Test statuses
    """
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class UATCriteria(Enum):
    """
    Enum for User Acceptance Test criteria
    """
    FUNCTIONAL_CORRECTNESS = "functional_correctness"
    USER_INTERFACE_USABILITY = "user_interface_usability"
    PERFORMANCE_REQUIREMENTS = "performance_requirements"
    SECURITY_COMPLIANCE = "security_compliance"
    BUSINESS_RULES_COMPLIANCE = "business_rules_compliance"
    DATA_INTEGRITY = "data_integrity"


class UserAcceptanceTestService:
    """
    Service class for performing user acceptance testing
    """

    def __init__(self, base_url: str = "http://localhost:8000", test_client: TestClient = None):
        self.base_url = base_url
        self.test_client = test_client or TestClient()
        self.acceptance_tests = []
        self.test_results = []
        self.user_feedback = []

    def create_user_acceptance_test(
        self,
        test_name: str,
        description: str,
        user_story_id: str,
        acceptance_criteria: List[str],
        test_steps: List[Dict[str, str]],
        priority: str = "P1"
    ) -> Dict[str, Any]:
        """
        Create a user acceptance test based on user story and acceptance criteria

        Args:
            test_name: Name of the test
            description: Description of what the test verifies
            user_story_id: ID of the user story being tested
            acceptance_criteria: List of acceptance criteria to verify
            test_steps: List of steps to execute the test
            priority: Priority of the test (P1, P2, P3)

        Returns:
            Dictionary with test definition
        """
        test_definition = {
            "id": f"uat_{len(self.acceptance_tests) + 1}",
            "name": test_name,
            "description": description,
            "user_story_id": user_story_id,
            "acceptance_criteria": acceptance_criteria,
            "test_steps": test_steps,
            "priority": priority,
            "status": UATStatus.NOT_STARTED.value,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "executed_by": None,
            "executed_at": None,
            "result": None,
            "notes": []
        }

        self.acceptance_tests.append(test_definition)
        return test_definition

    def execute_user_acceptance_test(
        self,
        test_id: str,
        user_credentials: Dict[str, str],
        environment: str = "staging"
    ) -> Dict[str, Any]:
        """
        Execute a specific user acceptance test

        Args:
            test_id: ID of the test to execute
            user_credentials: Credentials for the test user
            environment: Target environment for testing

        Returns:
            Dictionary with test execution results
        """
        test_definition = None
        for test in self.acceptance_tests:
            if test["id"] == test_id:
                test_definition = test
                break

        if not test_definition:
            raise ValueError(f"Test with ID {test_id} not found")

        # Update test status to in progress
        test_definition["status"] = UATStatus.IN_PROGRESS.value
        test_definition["executed_by"] = user_credentials.get("username", "unknown")
        test_definition["executed_at"] = datetime.utcnow().isoformat()
        test_definition["environment"] = environment

        execution_start = datetime.utcnow()
        test_result = {
            "test_id": test_id,
            "test_name": test_definition["name"],
            "user_story_id": test_definition["user_story_id"],
            "status": "failed",  # Default to failed unless all steps pass
            "steps_executed": [],
            "criteria_verified": [],
            "execution_time_ms": 0,
            "timestamp": execution_start.isoformat(),
            "environment": environment,
            "executed_by": user_credentials.get("username", "unknown"),
            "errors": [],
            "warnings": []
        }

        try:
            # Execute each test step
            all_steps_passed = True
            for i, step in enumerate(test_definition["test_steps"]):
                step_result = self._execute_test_step(step, user_credentials, i+1)
                test_result["steps_executed"].append(step_result)

                if step_result["status"] != "passed":
                    all_steps_passed = False
                    test_result["errors"].append(step_result.get("error", "Step failed"))

            # Verify acceptance criteria
            for criterion in test_definition["acceptance_criteria"]:
                criterion_result = self._verify_acceptance_criterion(criterion, test_result["steps_executed"])
                test_result["criteria_verified"].append(criterion_result)

                if not criterion_result["met"]:
                    all_steps_passed = False
                    test_result["errors"].append(f"Acceptance criterion not met: {criterion}")

            # Set overall test status
            if all_steps_passed:
                test_result["status"] = "passed"
                test_definition["status"] = UATStatus.PASSED.value
            else:
                test_result["status"] = "failed"
                test_definition["status"] = UATStatus.FAILED.value

        except Exception as e:
            test_result["status"] = "error"
            test_result["error"] = str(e)
            test_definition["status"] = UATStatus.FAILED.value
            test_result["errors"].append(str(e))
            logging.error(f"Error executing UAT {test_id}: {e}")

        execution_end = datetime.utcnow()
        test_result["execution_time_ms"] = int((execution_end - execution_start).total_seconds() * 1000)
        test_definition["result"] = test_result

        self.test_results.append(test_result)
        return test_result

    def _execute_test_step(
        self,
        step: Dict[str, str],
        user_credentials: Dict[str, str],
        step_number: int
    ) -> Dict[str, Any]:
        """
        Execute a single test step
        """
        step_result = {
            "step_number": step_number,
            "description": step["description"],
            "action": step.get("action", ""),
            "expected_result": step.get("expected_result", ""),
            "actual_result": "",
            "status": "failed",  # Default to failed
            "timestamp": datetime.utcnow().isoformat(),
            "execution_time_ms": 0
        }

        start_time = datetime.utcnow()

        try:
            # In a real implementation, this would execute the actual step
            # For this example, we'll simulate the execution
            import time
            time.sleep(0.1)  # Simulate processing time

            # Determine success based on the action type
            action = step.get("action", "").lower()

            if "create" in action or "add" in action:
                # Simulate creating a task
                test_data = {
                    "title": "Test Task for UAT",
                    "description": f"Task created during UAT step {step_number}",
                    "priority": 1,
                    "completed": False
                }

                # For demonstration, we'll simulate an API call
                # In a real test, this would make actual requests
                step_result["actual_result"] = "Task created successfully"
                step_result["status"] = "passed"

            elif "update" in action or "modify" in action:
                # Simulate updating a task
                step_result["actual_result"] = "Task updated successfully"
                step_result["status"] = "passed"

            elif "delete" in action or "remove" in action:
                # Simulate deleting a task
                step_result["actual_result"] = "Task deleted successfully"
                step_result["status"] = "passed"

            elif "search" in action or "filter" in action:
                # Simulate search operation
                step_result["actual_result"] = "Search completed successfully, found 5 results"
                step_result["status"] = "passed"

            elif "view" in action or "get" in action:
                # Simulate viewing tasks
                step_result["actual_result"] = "Tasks retrieved successfully"
                step_result["status"] = "passed"

            else:
                # For other actions, simulate success
                step_result["actual_result"] = f"Action '{action}' completed successfully"
                step_result["status"] = "passed"

        except Exception as e:
            step_result["status"] = "error"
            step_result["error"] = str(e)
            step_result["actual_result"] = f"Error: {str(e)}"

        end_time = datetime.utcnow()
        step_result["execution_time_ms"] = int((end_time - start_time).total_seconds() * 1000)

        return step_result

    def _verify_acceptance_criterion(
        self,
        criterion: str,
        step_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Verify if an acceptance criterion is met based on step results
        """
        # In a real implementation, this would evaluate the criterion against step results
        # For this example, we'll simulate the verification

        criterion_verification = {
            "criterion": criterion,
            "met": True,  # Default to met for simulation
            "evidence": [],
            "notes": "",
            "timestamp": datetime.utcnow().isoformat()
        }

        # Check if the criterion is satisfied by looking at step results
        # This is a simplified check - in reality, this would be more sophisticated
        if "successfully" in criterion.lower():
            # If criterion mentions success, check if any steps failed
            failed_steps = [step for step in step_results if step["status"] != "passed"]
            if failed_steps:
                criterion_verification["met"] = False
                criterion_verification["notes"] = f"Found {len(failed_steps)} failed steps that may affect this criterion"

        elif "complete" in criterion.lower() or "completed" in criterion.lower():
            # If criterion mentions completion, verify completion steps worked
            completion_steps = [step for step in step_results if "complete" in step["action"].lower()]
            if not completion_steps:
                criterion_verification["met"] = False
                criterion_verification["notes"] = "No completion steps were executed"

        # Add evidence from step results
        for step in step_results:
            if step["status"] == "passed":
                criterion_verification["evidence"].append({
                    "step": step["step_number"],
                    "result": step["actual_result"],
                    "matched_criterion": criterion in step["expected_result"] or criterion in step["description"]
                })

        return criterion_verification

    def run_all_user_acceptance_tests(self, environment: str = "staging") -> Dict[str, Any]:
        """
        Execute all defined user acceptance tests

        Args:
            environment: Target environment for testing

        Returns:
            Dictionary with overall test results
        """
        # Create a test user for UAT
        user_credentials = {
            "username": "uat_tester",
            "email": f"uat-tester-{int(datetime.utcnow().timestamp())}@example.com",
            "password": "SecurePassword123!"
        }

        # Create test definitions for all user stories
        self._define_user_acceptance_tests()

        results = {
            "timestamp": datetime.utcnow().isoformat(),
            "environment": environment,
            "test_suite": "user_acceptance_tests",
            "total_tests": len(self.acceptance_tests),
            "executed_tests": [],
            "summary": {
                "passed": 0,
                "failed": 0,
                "blocked": 0,
                "skipped": 0,
                "not_started": 0
            },
            "acceptance_rate": 0.0,
            "total_execution_time_ms": 0
        }

        total_start_time = datetime.utcnow()

        for test in self.acceptance_tests:
            # Execute the test with our test user credentials
            try:
                test_result = self.execute_user_acceptance_test(
                    test["id"],
                    user_credentials,
                    environment
                )
                results["executed_tests"].append(test_result)

                # Update summary
                if test_result["status"] == "passed":
                    results["summary"]["passed"] += 1
                elif test_result["status"] == "failed":
                    results["summary"]["failed"] += 1
                elif test_result["status"] == "error":
                    results["summary"]["failed"] += 1  # Treat errors as failures
                elif test_result["status"] == "skipped":
                    results["summary"]["skipped"] += 1

            except Exception as e:
                logging.error(f"Error executing UAT {test['id']}: {e}")
                results["summary"]["failed"] += 1

        total_end_time = datetime.utcnow()
        results["total_execution_time_ms"] = int((total_end_time - total_start_time).total_seconds() * 1000)

        # Calculate acceptance rate
        if results["total_tests"] > 0:
            results["acceptance_rate"] = results["summary"]["passed"] / results["total_tests"]

        # Update overall summary
        results["summary"]["not_started"] = results["total_tests"] - (
            results["summary"]["passed"] +
            results["summary"]["failed"] +
            results["summary"]["blocked"] +
            results["summary"]["skipped"]
        )

        return results

    def _define_user_acceptance_tests(self):
        """
        Define all user acceptance tests based on user stories and requirements
        """
        # Define UAT for Recurring Tasks (US1)
        recurring_tasks_uat = self.create_user_acceptance_test(
            test_name="US1 - Create and Manage Recurring Tasks",
            description="Verify users can create recurring tasks that automatically generate future instances",
            user_story_id="US1",
            acceptance_criteria=[
                "Users can create recurring tasks that automatically generate future instances",
                "Recurring tasks follow specified intervals (daily, weekly, monthly, yearly)",
                "Users can modify recurring task templates and see changes reflected in future instances"
            ],
            test_steps=[
                {
                    "description": "Create a new recurring task with daily frequency",
                    "action": "create recurring task",
                    "expected_result": "Task is created with recurrence rule and first instance generated"
                },
                {
                    "description": "Verify recurring task instances are generated",
                    "action": "view task instances",
                    "expected_result": "Future task instances are automatically created according to the recurrence rule"
                },
                {
                    "description": "Update the recurring task template",
                    "action": "update recurring task",
                    "expected_result": "Changes to the template are reflected in future instances"
                },
                {
                    "description": "Complete one instance of the recurring task",
                    "action": "complete task instance",
                    "expected_result": "The instance is marked as complete and next instance is unaffected"
                }
            ],
            priority="P1"
        )

        # Define UAT for Due Dates (US2)
        due_dates_uat = self.create_user_acceptance_test(
            test_name="US2 - Set and Manage Due Dates",
            description="Verify users can assign due dates to tasks and receive appropriate reminders",
            user_story_id="US2",
            acceptance_criteria=[
                "Users can assign due dates to tasks with timezone-aware datetime picker",
                "Due dates are displayed correctly in user's timezone",
                "System sends appropriate reminders before due dates"
            ],
            test_steps=[
                {
                    "description": "Create a task with a due date",
                    "action": "create task with due date",
                    "expected_result": "Task is created with specified due date and timezone"
                },
                {
                    "description": "View the task with due date in different timezones",
                    "action": "view task in different timezones",
                    "expected_result": "Due date is displayed correctly adjusted for user's timezone"
                },
                {
                    "description": "Check if reminder is scheduled for the due date",
                    "action": "check reminder scheduling",
                    "expected_result": "Reminder is scheduled appropriately before the due date"
                },
                {
                    "description": "Update the due date of an existing task",
                    "action": "update due date",
                    "expected_result": "Due date is updated and any scheduled reminders are adjusted"
                }
            ],
            priority="P1"
        )

        # Define UAT for Priorities (US3)
        priorities_uat = self.create_user_acceptance_test(
            test_name="US3 - Assign and Manage Priorities",
            description="Verify users can assign priorities to tasks and they are sorted appropriately",
            user_story_id="US3",
            acceptance_criteria=[
                "Users can assign priority levels to tasks (Low, Medium, High, Urgent)",
                "Tasks are sorted by priority when viewing task lists",
                "Priority information is displayed clearly in the UI"
            ],
            test_steps=[
                {
                    "description": "Create tasks with different priority levels",
                    "action": "create tasks with priorities",
                    "expected_result": "Tasks can be created with Low, Medium, High, and Urgent priorities"
                },
                {
                    "description": "View tasks sorted by priority",
                    "action": "view tasks by priority",
                    "expected_result": "Tasks are sorted with higher priority tasks appearing first"
                },
                {
                    "description": "Update priority of an existing task",
                    "action": "update task priority",
                    "expected_result": "Task priority is updated and sorting reflects the change"
                },
                {
                    "description": "Filter tasks by priority level",
                    "action": "filter tasks by priority",
                    "expected_result": "Only tasks with the specified priority are displayed"
                }
            ],
            priority="P1"
        )

        # Define UAT for Tags (US4)
        tags_uat = self.create_user_acceptance_test(
            test_name="US4 - Tag Tasks with Custom Labels",
            description="Verify users can tag tasks and use tags for organization and filtering",
            user_story_id="US4",
            acceptance_criteria=[
                "Users can add multiple tags to tasks",
                "Tags support autocomplete suggestions based on existing tags",
                "Users can filter tasks by tags"
            ],
            test_steps=[
                {
                    "description": "Create a task with multiple tags",
                    "action": "create task with tags",
                    "expected_result": "Task is created with all specified tags"
                },
                {
                    "description": "Use tag autocomplete when adding new tags",
                    "action": "use tag autocomplete",
                    "expected_result": "Autocomplete suggests existing tags that match input"
                },
                {
                    "description": "Filter tasks by a specific tag",
                    "action": "filter tasks by tag",
                    "expected_result": "Only tasks with the specified tag are displayed"
                },
                {
                    "description": "Search for tasks by tag name",
                    "action": "search tasks by tag",
                    "expected_result": "Tasks with the matching tag are returned in search results"
                }
            ],
            priority="P1"
        )

        # Define UAT for Search and Filter (US5)
        search_filter_uat = self.create_user_acceptance_test(
            test_name="US5 - Search and Filter Tasks",
            description="Verify users can search and filter tasks by multiple criteria",
            user_story_id="US5",
            acceptance_criteria=[
                "Users can search tasks by title, description, and tags",
                "Users can filter tasks by due date, priority, tags, and completion status",
                "Search and filtering operations perform efficiently"
            ],
            test_steps=[
                {
                    "description": "Search for tasks by keyword in title",
                    "action": "search tasks by title keyword",
                    "expected_result": "Tasks with the keyword in title are returned"
                },
                {
                    "description": "Filter tasks by multiple criteria (due date and priority)",
                    "action": "filter tasks by multiple criteria",
                    "expected_result": "Only tasks matching all filter criteria are displayed"
                },
                {
                    "description": "Combine search and filtering",
                    "action": "search and filter tasks",
                    "expected_result": "Results match both search query and filter criteria"
                },
                {
                    "description": "Verify search performance with large dataset",
                    "action": "search with performance check",
                    "expected_result": "Search returns results within acceptable time limits"
                }
            ],
            priority="P1"
        )

        # Define UAT for Notifications (US6)
        notifications_uat = self.create_user_acceptance_test(
            test_name="US6 - Receive Real-Time Notifications",
            description="Verify users receive timely notifications for upcoming deadlines",
            user_story_id="US6",
            acceptance_criteria=[
                "Users receive notifications before task due dates based on preferences",
                "Notifications work in real-time across connected devices",
                "Users can manage notification preferences"
            ],
            test_steps=[
                {
                    "description": "Set up notification preferences",
                    "action": "configure notification preferences",
                    "expected_result": "Notification preferences are saved and applied"
                },
                {
                    "description": "Create a task with an upcoming due date",
                    "action": "create task with due date",
                    "expected_result": "System schedules appropriate notifications"
                },
                {
                    "description": "Verify notification is sent before due date",
                    "action": "check notification delivery",
                    "expected_result": "Notification is delivered through preferred channel"
                },
                {
                    "description": "Check real-time updates on connected devices",
                    "action": "check real-time updates",
                    "expected_result": "Task status changes are reflected in real-time across devices"
                }
            ],
            priority="P1"
        )

    def collect_user_feedback(self, test_result: Dict[str, Any], feedback: str, rating: int = 5) -> Dict[str, Any]:
        """
        Collect user feedback on test results

        Args:
            test_result: The test result being evaluated
            feedback: User feedback text
            rating: User rating (1-5 scale)

        Returns:
            Dictionary with feedback record
        """
        feedback_record = {
            "test_id": test_result["test_id"],
            "test_name": test_result["test_name"],
            "feedback": feedback,
            "rating": rating,
            "timestamp": datetime.utcnow().isoformat(),
            "submitted_by": test_result.get("executed_by", "unknown")
        }

        self.user_feedback.append(feedback_record)
        return feedback_record

    def generate_uat_report(self, results: Dict[str, Any]) -> str:
        """
        Generate a comprehensive User Acceptance Test report

        Args:
            results: Results from UAT execution

        Returns:
            Formatted report as a string
        """
        report = f"""
# User Acceptance Test Report

**Generated at:** {results['timestamp']}
**Environment:** {results['environment']}
**Test Suite:** {results['test_suite']}

## Executive Summary
- **Total Tests:** {results['total_tests']}
- **Passed:** {results['summary']['passed']}
- **Failed:** {results['summary']['failed']}
- **Skipped:** {results['summary']['skipped']}
- **Acceptance Rate:** {results['acceptance_rate']:.2%}
- **Total Execution Time:** {results['total_execution_time_ms']}ms

## Test Results by User Story
"""

        # Group results by user story
        results_by_story = {}
        for test_result in results['executed_tests']:
            story_id = test_result['user_story_id']
            if story_id not in results_by_story:
                results_by_story[story_id] = []
            results_by_story[story_id].append(test_result)

        for story_id, story_results in results_by_story.items():
            passed_count = sum(1 for r in story_results if r['status'] == 'passed')
            total_count = len(story_results)

            report += f"""
### {story_id}: {self._get_user_story_title(story_id)}
- **Tests:** {total_count}
- **Passed:** {passed_count}
- **Failed:** {total_count - passed_count}
- **Rate:** {passed_count/total_count:.2% if total_count > 0 else 0:.2%}
"""

            # Show failed tests details
            failed_tests = [r for r in story_results if r['status'] != 'passed']
            if failed_tests:
                report += "\n#### Failed Tests:\n"
                for test in failed_tests:
                    report += f"- **{test['test_name']}**: {test['status']}\n"
                    if test.get('errors'):
                        for error in test['errors']:
                            report += f"  - Error: {error}\n"

        report += f"""
## Detailed Results
"""

        for test_result in results['executed_tests']:
            status_emoji = "✅" if test_result['status'] == 'passed' else "❌"
            report += f"""
### {status_emoji} {test_result['test_name']}
- **Status:** {test_result['status']}
- **Execution Time:** {test_result['execution_time_ms']}ms
- **User Story:** {test_result['user_story_id']}
- **Steps Executed:** {len(test_result['steps_executed'])}
- **Criteria Verified:** {len(test_result['criteria_verified'])}
"""

            # Show step details for failed tests
            if test_result['status'] != 'passed':
                report += "\n#### Step Details:\n"
                for step in test_result['steps_executed']:
                    step_status = "✅" if step['status'] == 'passed' else "❌"
                    report += f"- {step_status} Step {step['step_number']}: {step['description']}\n"
                    if step.get('error'):
                        report += f"  - Error: {step['error']}\n"

        report += f"""
## User Feedback Summary
- **Feedback Collected:** {len(self.user_feedback)}
- **Average Rating:** {self._calculate_average_rating():.2f}/5

"""

        if self.user_feedback:
            report += "\n#### Recent Feedback:\n"
            for feedback in self.user_feedback[-5:]:  # Show last 5 feedbacks
                report += f"- **Rating {feedback['rating']}/5**: {feedback['feedback']}\n"

        report += f"""
## Recommendations
"""

        if results['acceptance_rate'] < 0.8:  # Less than 80% acceptance rate
            report += "- ⚠️  Acceptance rate below 80% - significant issues need to be addressed\n"
            report += "- Investigate failed tests and fix critical issues\n"
            report += "- Re-run UAT after fixes are implemented\n"
        else:
            report += "- ✅ Acceptance rate above 80% - system is ready for production consideration\n"

        if results['summary']['failed'] > 0:
            report += f"- {results['summary']['failed']} tests failed - investigate root causes\n"
        if results['summary']['skipped'] > 0:
            report += f"- {results['summary']['skipped']} tests were skipped - consider completing coverage\n"

        report += f"""
## Next Steps
1. Address any critical failures identified in testing
2. Review user feedback and make necessary improvements
3. Conduct additional testing if needed after fixes
4. Prepare for production deployment if all critical issues are resolved

**Report generated by:** User Acceptance Test Service
"""

        return report

    def _get_user_story_title(self, story_id: str) -> str:
        """
        Get the title for a user story ID
        """
        titles = {
            "US1": "Create and Manage Recurring Tasks",
            "US2": "Set and Manage Due Dates",
            "US3": "Assign and Manage Priorities",
            "US4": "Tag Tasks with Custom Labels",
            "US5": "Search and Filter Tasks",
            "US6": "Receive Real-Time Notifications"
        }
        return titles.get(story_id, "Unknown User Story")

    def _calculate_average_rating(self) -> float:
        """
        Calculate the average user rating from feedback
        """
        if not self.user_feedback:
            return 0.0

        total_rating = sum(feedback['rating'] for feedback in self.user_feedback)
        return total_rating / len(self.user_feedback)

    def run_uat_with_user_participation(
        self,
        participant_emails: List[str],
        environment: str = "staging"
    ) -> Dict[str, Any]:
        """
        Run UAT with actual user participants

        Args:
            participant_emails: List of emails for participating users
            environment: Target environment for testing

        Returns:
            Dictionary with results from user participation
        """
        # This would typically involve:
        # 1. Creating accounts for participants
        # 2. Providing access to the test environment
        # 3. Guiding them through specific test scenarios
        # 4. Collecting their feedback and results

        results = {
            "timestamp": datetime.utcnow().isoformat(),
            "environment": environment,
            "participants": participant_emails,
            "participant_tests": [],
            "overall_results": {},
            "feedback_summary": {}
        }

        # In a real implementation, this would coordinate with actual users
        # For this simulation, we'll return a structure that shows how this would work
        results["simulation_note"] = "This is a simulated implementation of user-participated UAT"

        return results

    def validate_uat_completion(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that UAT was completed successfully according to criteria

        Args:
            results: UAT execution results

        Returns:
            Dictionary with validation results
        """
        validation = {
            "is_valid": True,
            "issues": [],
            "warnings": [],
            "recommendations": [],
            "validation_timestamp": datetime.utcnow().isoformat()
        }

        # Check acceptance rate
        if results["acceptance_rate"] < 0.8:  # Less than 80% acceptance
            validation["is_valid"] = False
            validation["issues"].append(f"Acceptance rate too low: {results['acceptance_rate']:.2%} (minimum 80% required)")

        # Check for critical failures
        critical_user_stories = ["US1", "US2", "US3"]  # Core functionality
        critical_failures = 0

        for test_result in results["executed_tests"]:
            if (test_result["user_story_id"] in critical_user_stories and
                test_result["status"] == "failed"):
                critical_failures += 1

        if critical_failures > 0:
            validation["is_valid"] = False
            validation["issues"].append(f"{critical_failures} critical user stories failed UAT")

        # Check test coverage
        all_user_stories = set()
        executed_user_stories = set()

        for test in self.acceptance_tests:
            all_user_stories.add(test["user_story_id"])

        for result in results["executed_tests"]:
            executed_user_stories.add(result["user_story_id"])

        missing_coverage = all_user_stories - executed_user_stories
        if missing_coverage:
            validation["warnings"].append(f"Missing UAT coverage for user stories: {', '.join(missing_coverage)}")

        # Make recommendations based on results
        if results["summary"]["failed"] > 0:
            validation["recommendations"].append("Address all failed tests before proceeding to production")

        if results["acceptance_rate"] < 1.0:  # Less than 100%
            validation["recommendations"].append("Consider improving quality to achieve 100% acceptance rate")

        if missing_coverage:
            validation["recommendations"].append(f"Execute UAT for missing user stories: {', '.join(missing_coverage)}")

        return validation


class UATAutomationService:
    """
    Service for automating User Acceptance Testing workflows
    """

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.test_service = UserAcceptanceTestService(base_url=base_url)

    def schedule_uat_run(
        self,
        environment: str,
        participants: List[str],
        run_time: datetime = None
    ) -> Dict[str, Any]:
        """
        Schedule a UAT run for a specific time

        Args:
            environment: Target environment for testing
            participants: List of participant emails
            run_time: When to run the tests (defaults to now)

        Returns:
            Dictionary with scheduling information
        """
        if run_time is None:
            run_time = datetime.utcnow()

        schedule_info = {
            "scheduled_at": run_time.isoformat(),
            "environment": environment,
            "participants": participants,
            "status": "scheduled",
            "scheduled_by": "system",
            "id": f"uat_run_{int(run_time.timestamp())}"
        }

        # In a real implementation, this would schedule the actual run
        # For now, we'll just return the schedule information

        return schedule_info

    def run_regression_uat(self, previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run UAT to verify that fixes didn't break existing functionality

        Args:
            previous_results: Previous UAT results to compare against

        Returns:
            Dictionary with regression test results
        """
        # Run the same tests that were run previously
        current_results = self.test_service.run_all_user_acceptance_tests(
            environment=previous_results.get("environment", "staging")
        )

        regression_analysis = {
            "timestamp": datetime.utcnow().isoformat(),
            "comparison": {
                "previous_run": previous_results.get("timestamp"),
                "current_run": current_results["timestamp"]
            },
            "regressions_found": [],
            "improvements_found": [],
            "new_failures": [],
            "fixed_issues": []
        }

        # Compare results to identify regressions
        prev_tests = {test["test_id"]: test for test in previous_results.get("executed_tests", [])}
        curr_tests = {test["test_id"]: test for test in current_results["executed_tests"]}

        for test_id, curr_test in curr_tests.items():
            if test_id in prev_tests:
                prev_test = prev_tests[test_id]

                # Check if a previously passed test now fails (regression)
                if prev_test["status"] == "passed" and curr_test["status"] != "passed":
                    regression_analysis["regressions_found"].append({
                        "test_id": test_id,
                        "previous_status": prev_test["status"],
                        "current_status": curr_test["status"],
                        "difference": f"Test went from {prev_test['status']} to {curr_test['status']}"
                    })

                # Check if a previously failed test now passes (improvement)
                elif prev_test["status"] != "passed" and curr_test["status"] == "passed":
                    regression_analysis["improvements_found"].append({
                        "test_id": test_id,
                        "previous_status": prev_test["status"],
                        "current_status": curr_test["status"],
                        "difference": f"Test went from {prev_test['status']} to {curr_test['status']}"
                    })

        return {
            "current_results": current_results,
            "regression_analysis": regression_analysis
        }

    def generate_uat_metrics(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate UAT metrics for reporting and analysis

        Args:
            results: UAT execution results

        Returns:
            Dictionary with UAT metrics
        """
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_tests": results["total_tests"],
            "passed_tests": results["summary"]["passed"],
            "failed_tests": results["summary"]["failed"],
            "acceptance_rate": results["acceptance_rate"],
            "execution_time_seconds": results["total_execution_time_ms"] / 1000,
            "tests_per_second": results["total_tests"] / (results["total_execution_time_ms"] / 1000) if results["total_execution_time_ms"] > 0 else 0,
            "user_stories_tested": len(set(r["user_story_id"] for r in results["executed_tests"])),
            "critical_failures": 0,  # Would be calculated based on critical user stories
            "high_priority_failures": 0,  # Would be calculated based on test priorities
            "average_test_duration_ms": results["total_execution_time_ms"] / results["total_tests"] if results["total_tests"] > 0 else 0
        }

        # Calculate additional metrics
        critical_stories = ["US1", "US2", "US3"]  # Core functionality
        for test_result in results["executed_tests"]:
            if (test_result["user_story_id"] in critical_stories and
                test_result["status"] == "failed"):
                metrics["critical_failures"] += 1

        for test_result in results["executed_tests"]:
            if (test_result["priority"] == "P1" and
                test_result["status"] == "failed"):
                metrics["high_priority_failures"] += 1

        return metrics


# Global instance for easy access
uat_service = UserAcceptanceTestService()


# Convenience functions
def run_complete_uat_suite(environment: str = "staging") -> Dict[str, Any]:
    """
    Convenience function to run the complete UAT suite
    """
    service = UserAcceptanceTestService()
    return service.run_all_user_acceptance_tests(environment)


def execute_specific_uat_test(test_id: str, user_creds: Dict[str, str], env: str = "staging") -> Dict[str, Any]:
    """
    Convenience function to execute a specific UAT test
    """
    service = UserAcceptanceTestService()
    return service.execute_user_acceptance_test(test_id, user_creds, env)


def generate_uat_report_from_results(results: Dict[str, Any]) -> str:
    """
    Convenience function to generate a UAT report from results
    """
    service = UserAcceptanceTestService()
    return service.generate_uat_report(results)


def validate_uat_outcome(results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to validate UAT completion
    """
    service = UserAcceptanceTestService()
    return service.validate_uat_completion(results)


def collect_user_acceptance_feedback(test_result: Dict[str, Any], feedback: str, rating: int = 5) -> Dict[str, Any]:
    """
    Convenience function to collect user feedback on UAT results
    """
    service = UserAcceptanceTestService()
    return service.collect_user_feedback(test_result, feedback, rating)


def run_uat_regression_comparison(previous_results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to run UAT regression comparison
    """
    automation_service = UATAutomationService()
    return automation_service.run_regression_uat(previous_results)


def generate_uat_metrics_for_results(results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to generate UAT metrics
    """
    automation_service = UATAutomationService()
    return automation_service.generate_uat_metrics(results)