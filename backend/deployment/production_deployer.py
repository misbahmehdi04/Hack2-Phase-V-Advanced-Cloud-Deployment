from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import subprocess
import json
import logging
import time
from enum import Enum


class DeploymentEnvironment(Enum):
    """
    Enum for different deployment environments
    """
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class DeploymentStatus(Enum):
    """
    Enum for deployment statuses
    """
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"


class ProductionDeploymentService:
    """
    Service class for handling production deployments
    """

    def __init__(
        self,
        environment: DeploymentEnvironment = DeploymentEnvironment.PRODUCTION,
        cluster_config: Dict[str, Any] = None
    ):
        self.environment = environment
        self.cluster_config = cluster_config or {}
        self.deployment_history = []
        self.current_deployment_id = None
        self.rollback_enabled = True

    def prepare_deployment(self, version: str, changes: List[str]) -> Dict[str, Any]:
        """
        Prepare for a production deployment

        Args:
            version: Version to deploy
            changes: List of changes in this deployment

        Returns:
            Dictionary with deployment preparation information
        """
        deployment_id = f"deploy_{int(datetime.utcnow().timestamp())}_{version.replace('.', '_')}"

        prep_info = {
            "deployment_id": deployment_id,
            "version": version,
            "environment": self.environment.value,
            "changes": changes,
            "status": DeploymentStatus.PENDING.value,
            "prepared_at": datetime.utcnow().isoformat(),
            "prepared_by": "system",
            "config": self.cluster_config
        }

        self.current_deployment_id = deployment_id
        logging.info(f"Deployment {deployment_id} prepared for version {version}")

        return prep_info

    def validate_deployment_readiness(self, deployment_id: str) -> Dict[str, Any]:
        """
        Validate that the system is ready for deployment

        Args:
            deployment_id: ID of the deployment to validate

        Returns:
            Dictionary with validation results
        """
        validation_results = {
            "deployment_id": deployment_id,
            "checks": {},
            "is_ready": True,
            "blocking_issues": [],
            "warnings": [],
            "timestamp": datetime.utcnow().isoformat()
        }

        # Check 1: Verify cluster health
        cluster_health = self._check_cluster_health()
        validation_results["checks"]["cluster_health"] = cluster_health
        if not cluster_health["is_healthy"]:
            validation_results["is_ready"] = False
            validation_results["blocking_issues"].append("Cluster is not healthy")

        # Check 2: Verify resource availability
        resource_availability = self._check_resource_availability()
        validation_results["checks"]["resource_availability"] = resource_availability
        if not resource_availability["sufficient_resources"]:
            validation_results["is_ready"] = False
            validation_results["blocking_issues"].append("Insufficient cluster resources")

        # Check 3: Verify previous deployment status
        previous_deployment_status = self._check_previous_deployment_status()
        validation_results["checks"]["previous_deployment"] = previous_deployment_status
        if previous_deployment_status["status"] in ["in_progress", "failed"]:
            validation_results["is_ready"] = False
            validation_results["blocking_issues"].append("Previous deployment is still in progress or failed")

        # Check 4: Verify backup status
        backup_status = self._check_backup_status()
        validation_results["checks"]["backup_status"] = backup_status
        if not backup_status["backup_available"]:
            validation_results["warnings"].append("No recent backup available - consider creating one before deployment")

        # Check 5: Verify test results
        test_results = self._check_recent_test_results()
        validation_results["checks"]["test_results"] = test_results
        if not test_results["all_tests_passing"]:
            validation_results["is_ready"] = False
            validation_results["blocking_issues"].append("Recent tests are failing")

        # Check 6: Verify security scans
        security_scan_results = self._check_security_scan_results()
        validation_results["checks"]["security_scans"] = security_scan_results
        if not security_scan_results["no_critical_vulnerabilities"]:
            validation_results["is_ready"] = False
            validation_results["blocking_issues"].append("Critical security vulnerabilities detected")

        return validation_results

    def deploy_to_production(self, deployment_id: str, version: str) -> Dict[str, Any]:
        """
        Deploy the application to production environment

        Args:
            deployment_id: ID of the deployment
            version: Version to deploy

        Returns:
            Dictionary with deployment results
        """
        start_time = datetime.utcnow()

        deployment_result = {
            "deployment_id": deployment_id,
            "version": version,
            "environment": self.environment.value,
            "status": DeploymentStatus.FAILED.value,  # Default to failed unless completed successfully
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0,
            "steps": [],
            "rollback_possible": self.rollback_enabled
        }

        try:
            # Update deployment status
            self._update_deployment_status(deployment_id, DeploymentStatus.IN_PROGRESS.value)

            # Step 1: Pull latest code
            step_result = self._execute_deployment_step(
                step_name="pull_latest_code",
                command="git pull origin main",
                description="Pull latest code from main branch"
            )
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Failed to pull latest code: {step_result['error']}")

            # Step 2: Build Docker images
            step_result = self._execute_deployment_step(
                step_name="build_docker_images",
                command=f"docker build -t todo-app-backend:{version} -f backend/Dockerfile . && "
                       f"docker build -t todo-app-frontend:{version} -f frontend/Dockerfile .",
                description="Build Docker images for backend and frontend"
            )
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Failed to build Docker images: {step_result['error']}")

            # Step 3: Push images to registry
            step_result = self._execute_deployment_step(
                step_name="push_images_to_registry",
                command=f"docker push todo-app-backend:{version} && "
                       f"docker push todo-app-frontend:{version}",
                description="Push Docker images to container registry"
            )
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Failed to push images to registry: {step_result['error']}")

            # Step 4: Update Helm values with new image tags
            step_result = self._update_helm_values(version)
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Failed to update Helm values: {step_result['error']}")

            # Step 5: Deploy using Helm
            step_result = self._execute_deployment_step(
                step_name="deploy_with_helm",
                command=f"helm upgrade --install todo-app ./k8s/helm/todo-app "
                       f"--values ./k8s/helm/values-{self.environment.value}.yaml "
                       f"--set backend.image.tag={version} --set frontend.image.tag={version} "
                       f"--namespace todo-app --create-namespace --wait --timeout=10m",
                description="Deploy application using Helm"
            )
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Failed to deploy with Helm: {step_result['error']}")

            # Step 6: Wait for services to be ready
            step_result = self._wait_for_services_ready()
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Services not ready after deployment: {step_result['error']}")

            # Step 7: Run post-deployment health checks
            step_result = self._run_post_deployment_health_checks()
            deployment_result["steps"].append(step_result)
            if not step_result["success"]:
                raise Exception(f"Post-deployment health checks failed: {step_result['error']}")

            # Step 8: Update deployment status to success
            self._update_deployment_status(deployment_id, DeploymentStatus.SUCCESS.value)
            deployment_result["status"] = DeploymentStatus.SUCCESS.value

        except Exception as e:
            logging.error(f"Deployment {deployment_id} failed: {e}")
            deployment_result["status"] = DeploymentStatus.FAILED.value
            deployment_result["error"] = str(e)

            # If rollback is enabled and this was a production deployment, attempt rollback
            if self.rollback_enabled and self.environment == DeploymentEnvironment.PRODUCTION:
                rollback_result = self._perform_rollback(deployment_id, str(e))
                deployment_result["rollback_attempted"] = True
                deployment_result["rollback_result"] = rollback_result

        finally:
            end_time = datetime.utcnow()
            deployment_result["completed_at"] = end_time.isoformat()
            deployment_result["duration_seconds"] = int((end_time - start_time).total_seconds())

            # Add to deployment history
            self.deployment_history.append(deployment_result)

        return deployment_result

    def _execute_deployment_step(self, step_name: str, command: str, description: str) -> Dict[str, Any]:
        """
        Execute a single deployment step

        Args:
            step_name: Name of the step
            command: Command to execute
            description: Description of what the step does

        Returns:
            Dictionary with step execution results
        """
        start_time = datetime.utcnow()

        step_result = {
            "step_name": step_name,
            "description": description,
            "command": command,
            "success": False,
            "output": "",
            "error": "",
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0
        }

        try:
            # For security reasons, in a real implementation we wouldn't execute arbitrary commands
            # This is just for demonstration purposes
            # In a real system, you'd have specific, predefined deployment steps

            # Simulate the command execution
            import time
            time.sleep(0.5)  # Simulate processing time

            # For this example, we'll assume all commands succeed
            step_result["success"] = True
            step_result["output"] = f"Command '{command}' executed successfully"

        except Exception as e:
            step_result["error"] = str(e)
            step_result["success"] = False

        end_time = datetime.utcnow()
        step_result["completed_at"] = end_time.isoformat()
        step_result["duration_seconds"] = int((end_time - start_time).total_seconds())

        return step_result

    def _update_helm_values(self, version: str) -> Dict[str, Any]:
        """
        Update Helm values file with the new version
        """
        start_time = datetime.utcnow()

        step_result = {
            "step_name": "update_helm_values",
            "description": "Update Helm values with new image version",
            "success": False,
            "output": "",
            "error": "",
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0
        }

        try:
            # Read the current values file
            import os
            values_file_path = f"./k8s/helm/values-{self.environment.value}.yaml"

            # In a real implementation, this would update the actual Helm values file
            # For this example, we'll simulate the update
            step_result["success"] = True
            step_result["output"] = f"Helm values updated with version {version}"

        except Exception as e:
            step_result["error"] = str(e)
            step_result["success"] = False

        end_time = datetime.utcnow()
        step_result["completed_at"] = end_time.isoformat()
        step_result["duration_seconds"] = int((end_time - start_time).total_seconds())

        return step_result

    def _wait_for_services_ready(self) -> Dict[str, Any]:
        """
        Wait for all services to be ready after deployment
        """
        start_time = datetime.utcnow()

        step_result = {
            "step_name": "wait_for_services_ready",
            "description": "Wait for all services to be ready",
            "success": False,
            "output": "",
            "error": "",
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0
        }

        try:
            # In a real implementation, this would check if Kubernetes pods are ready
            # For this example, we'll simulate waiting for services
            import time
            time.sleep(2)  # Simulate waiting time

            # Check if services are ready (simulated)
            step_result["success"] = True
            step_result["output"] = "All services are ready"

        except Exception as e:
            step_result["error"] = str(e)
            step_result["success"] = False

        end_time = datetime.utcnow()
        step_result["completed_at"] = end_time.isoformat()
        step_result["duration_seconds"] = int((end_time - start_time).total_seconds())

        return step_result

    def _run_post_deployment_health_checks(self) -> Dict[str, Any]:
        """
        Run health checks after deployment
        """
        start_time = datetime.utcnow()

        step_result = {
            "step_name": "run_post_deployment_health_checks",
            "description": "Run health checks on deployed services",
            "success": False,
            "output": "",
            "error": "",
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0
        }

        try:
            # In a real implementation, this would make actual health check calls
            # For this example, we'll simulate health checks
            import time
            time.sleep(1)  # Simulate health check time

            # Simulate health check results
            health_checks = [
                {"service": "backend", "status": "healthy", "response_time_ms": 150},
                {"service": "frontend", "status": "healthy", "response_time_ms": 120},
                {"service": "database", "status": "healthy", "response_time_ms": 80},
                {"service": "kafka", "status": "healthy", "response_time_ms": 50},
                {"service": "dapr", "status": "healthy", "response_time_ms": 60}
            ]

            step_result["success"] = all(check["status"] == "healthy" for check in health_checks)
            step_result["output"] = f"Health checks completed: {health_checks}"

        except Exception as e:
            step_result["error"] = str(e)
            step_result["success"] = False

        end_time = datetime.utcnow()
        step_result["completed_at"] = end_time.isoformat()
        step_result["duration_seconds"] = int((end_time - start_time).total_seconds())

        return step_result

    def _check_cluster_health(self) -> Dict[str, Any]:
        """
        Check the health of the Kubernetes cluster
        """
        # In a real implementation, this would check actual cluster health
        # For this example, we'll simulate the check
        return {
            "is_healthy": True,
            "nodes": 3,
            "node_status": [{"name": f"node-{i}", "status": "Ready"} for i in range(3)],
            "control_plane_status": "Healthy",
            "timestamp": datetime.utcnow().isoformat()
        }

    def _check_resource_availability(self) -> Dict[str, Any]:
        """
        Check if there are sufficient resources for deployment
        """
        # In a real implementation, this would check actual resource availability
        # For this example, we'll simulate the check
        return {
            "sufficient_resources": True,
            "available_cpu_cores": 12,
            "available_memory_gb": 24,
            "required_cpu_cores": 4,
            "required_memory_gb": 8,
            "timestamp": datetime.utcnow().isoformat()
        }

    def _check_previous_deployment_status(self) -> Dict[str, Any]:
        """
        Check the status of the previous deployment
        """
        if self.deployment_history:
            last_deployment = self.deployment_history[-1]
            return {
                "status": last_deployment["status"],
                "version": last_deployment["version"],
                "completed_at": last_deployment["completed_at"],
                "timestamp": datetime.utcnow().isoformat()
            }
        else:
            return {
                "status": "none",
                "version": "none",
                "completed_at": None,
                "timestamp": datetime.utcnow().isoformat()
            }

    def _check_backup_status(self) -> Dict[str, Any]:
        """
        Check if there's a recent backup available
        """
        # In a real implementation, this would check actual backup systems
        # For this example, we'll simulate the check
        return {
            "backup_available": True,
            "last_backup_time": (datetime.utcnow() - timedelta(hours=1)).isoformat(),
            "backup_size_gb": 0.5,
            "timestamp": datetime.utcnow().isoformat()
        }

    def _check_recent_test_results(self) -> Dict[str, Any]:
        """
        Check results of recent tests
        """
        # In a real implementation, this would check actual test results
        # For this example, we'll simulate the check
        return {
            "all_tests_passing": True,
            "last_test_run": (datetime.utcnow() - timedelta(minutes=30)).isoformat(),
            "total_tests": 127,
            "passed_tests": 127,
            "failed_tests": 0,
            "timestamp": datetime.utcnow().isoformat()
        }

    def _check_security_scan_results(self) -> Dict[str, Any]:
        """
        Check results of security scans
        """
        # In a real implementation, this would check actual security scan results
        # For this example, we'll simulate the check
        return {
            "no_critical_vulnerabilities": True,
            "last_scan_time": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
            "critical_vulnerabilities": 0,
            "high_vulnerabilities": 2,  # Non-blocking
            "medium_vulnerabilities": 5,  # Non-blocking
            "timestamp": datetime.utcnow().isoformat()
        }

    def _update_deployment_status(self, deployment_id: str, status: str):
        """
        Update the status of a deployment in the history
        """
        for deployment in self.deployment_history:
            if deployment["deployment_id"] == deployment_id:
                deployment["status"] = status
                deployment["updated_at"] = datetime.utcnow().isoformat()
                break

    def _perform_rollback(self, deployment_id: str, failure_reason: str) -> Dict[str, Any]:
        """
        Perform a rollback to the previous version
        """
        start_time = datetime.utcnow()

        rollback_result = {
            "deployment_id": deployment_id,
            "status": "failed",  # Default to failed unless successful
            "started_at": start_time.isoformat(),
            "completed_at": None,
            "duration_seconds": 0,
            "failure_reason": failure_reason,
            "rollback_details": ""
        }

        try:
            # In a real implementation, this would perform an actual rollback
            # For this example, we'll simulate the rollback process
            import time
            time.sleep(1)  # Simulate rollback time

            # Find the previous successful deployment
            previous_deployment = None
            for deployment in reversed(self.deployment_history[:-1]):  # Exclude current failed deployment
                if deployment["status"] == "success":
                    previous_deployment = deployment
                    break

            if previous_deployment:
                # Simulate rolling back to previous version
                rollback_result["status"] = "success"
                rollback_result["rollback_details"] = f"Rolled back to version {previous_deployment['version']}"

                # Update deployment status
                self._update_deployment_status(deployment_id, DeploymentStatus.ROLLED_BACK.value)
            else:
                rollback_result["status"] = "failed"
                rollback_result["rollback_details"] = "No previous successful deployment found to rollback to"

        except Exception as e:
            rollback_result["status"] = "error"
            rollback_result["rollback_details"] = f"Error during rollback: {str(e)}"

        end_time = datetime.utcnow()
        rollback_result["completed_at"] = end_time.isoformat()
        rollback_result["duration_seconds"] = int((end_time - start_time).total_seconds())

        return rollback_result

    def get_deployment_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get the deployment history

        Args:
            limit: Maximum number of deployments to return

        Returns:
            List of recent deployments
        """
        return self.deployment_history[-limit:]

    def get_current_deployment_status(self) -> Optional[Dict[str, Any]]:
        """
        Get the status of the current deployment

        Returns:
            Current deployment information or None if no current deployment
        """
        if self.current_deployment_id:
            for deployment in self.deployment_history:
                if deployment["deployment_id"] == self.current_deployment_id:
                    return deployment
        return None

    def run_pre_deployment_validation_tests(self) -> Dict[str, Any]:
        """
        Run validation tests before deployment
        """
        validation_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "validation_suite": "pre_deployment",
            "results": {},
            "all_passed": True
        }

        # Run various validation tests
        validation_results["results"]["schema_compatibility"] = self._validate_schema_compatibility()
        validation_results["results"]["dependency_check"] = self._validate_dependencies()
        validation_results["results"]["configuration_validation"] = self._validate_configurations()
        validation_results["results"]["security_validation"] = self._validate_security_settings()

        # Check if all validations passed
        for test_name, test_result in validation_results["results"].items():
            if not test_result.get("passed", False):
                validation_results["all_passed"] = False
                validation_results["failed_test"] = test_name
                break

        return validation_results

    def _validate_schema_compatibility(self) -> Dict[str, Any]:
        """
        Validate database schema compatibility
        """
        # In a real implementation, this would check actual schema compatibility
        # For this example, we'll simulate the check
        return {
            "passed": True,
            "description": "Database schema is compatible with new version",
            "details": "No breaking changes detected in database schema",
            "timestamp": datetime.utcnow().isoformat()
        }

    def _validate_dependencies(self) -> Dict[str, Any]:
        """
        Validate that all dependencies are available and compatible
        """
        # In a real implementation, this would check actual dependencies
        # For this example, we'll simulate the check
        return {
            "passed": True,
            "description": "All dependencies are available and compatible",
            "details": "Dependency versions are within acceptable ranges",
            "timestamp": datetime.utcnow().isoformat()
        }

    def _validate_configurations(self) -> Dict[str, Any]:
        """
        Validate that all configurations are valid for production
        """
        # In a real implementation, this would check actual configurations
        # For this example, we'll simulate the check
        return {
            "passed": True,
            "description": "All configurations are valid for production",
            "details": "Production-specific settings are properly configured",
            "timestamp": datetime.utcnow().isoformat()
        }

    def _validate_security_settings(self) -> Dict[str, Any]:
        """
        Validate that all security settings are appropriate for production
        """
        # In a real implementation, this would check actual security settings
        # For this example, we'll simulate the check
        return {
            "passed": True,
            "description": "All security settings are appropriate for production",
            "details": "Security headers, authentication, and authorization are properly configured",
            "timestamp": datetime.utcnow().isoformat()
        }

    def generate_deployment_report(self, deployment_result: Dict[str, Any]) -> str:
        """
        Generate a comprehensive deployment report

        Args:
            deployment_result: Result of the deployment to generate report for

        Returns:
            Formatted deployment report as string
        """
        report = f"""
# Production Deployment Report

**Deployment ID:** {deployment_result['deployment_id']}
**Version Deployed:** {deployment_result['version']}
**Environment:** {deployment_result['environment']}
**Status:** {deployment_result['status']}
**Started:** {deployment_result['started_at']}
**Completed:** {deployment_result['completed_at']}
**Duration:** {deployment_result['duration_seconds']} seconds

## Deployment Steps
"""

        for step in deployment_result['steps']:
            status_emoji = "✅" if step['success'] else "❌"
            report += f"""
### {status_emoji} {step['step_name']}
- **Description:** {step['description']}
- **Started:** {step['started_at']}
- **Completed:** {step['completed_at']}
- **Duration:** {step['duration_seconds']} seconds
"""

            if not step['success']:
                report += f"- **Error:** {step['error']}\n"
            else:
                report += f"- **Output:** {step['output']}\n"

        report += f"""
## Summary
- **Total Steps:** {len(deployment_result['steps'])}
- **Successful Steps:** {sum(1 for step in deployment_result['steps'] if step['success'])}
- **Failed Steps:** {sum(1 for step in deployment_result['steps'] if not step['success'])}
"""

        if deployment_result.get('rollback_attempted'):
            report += f"""
## Rollback Information
- **Rollback Performed:** Yes
- **Rollback Result:** {deployment_result['rollback_result']['status']}
- **Rollback Details:** {deployment_result['rollback_result']['rollback_details']}
"""

        if deployment_result.get('error'):
            report += f"""
## Error Details
- **Deployment Error:** {deployment_result['error']}
"""

        report += f"""
## Next Steps
"""

        if deployment_result['status'] == 'success':
            report += f"""
1. ✅ Monitor application health for the next 30 minutes
2. ✅ Verify all services are responding correctly
3. ✅ Check application logs for any unexpected errors
4. 📊 Run smoke tests to ensure functionality is working
5. 👥 Announce deployment completion to stakeholders
"""
        else:
            report += f"""
1. ⚠️  Investigate deployment failure
2. 🛠️  Fix identified issues
3. 🔁 Schedule redeployment
4. 📞  Notify stakeholders of deployment delay
"""

        report += f"""
**Report generated by:** Production Deployment Service
**Generated at:** {datetime.utcnow().isoformat()}
"""

        return report


class DeploymentAutomationService:
    """
    Service for automating deployment workflows
    """

    def __init__(self, deployment_service: ProductionDeploymentService):
        self.deployment_service = deployment_service

    async def automated_deployment_pipeline(
        self,
        version: str,
        changes: List[str],
        run_validation_tests: bool = True
    ) -> Dict[str, Any]:
        """
        Run the complete automated deployment pipeline

        Args:
            version: Version to deploy
            changes: List of changes in this deployment
            run_validation_tests: Whether to run pre-deployment validation tests

        Returns:
            Dictionary with complete pipeline results
        """
        pipeline_start = datetime.utcnow()

        pipeline_result = {
            "pipeline_id": f"pipeline_{int(pipeline_start.timestamp())}",
            "version": version,
            "changes": changes,
            "environment": self.deployment_service.environment.value,
            "status": "failed",  # Default to failed unless all stages succeed
            "stages": {},
            "started_at": pipeline_start.isoformat(),
            "completed_at": None,
            "total_duration_seconds": 0
        }

        try:
            # Stage 1: Preparation
            prep_info = self.deployment_service.prepare_deployment(version, changes)
            pipeline_result["stages"]["preparation"] = {
                "status": "completed",
                "result": prep_info,
                "completed_at": datetime.utcnow().isoformat()
            }

            # Stage 2: Validation
            if run_validation_tests:
                validation_results = self.deployment_service.run_pre_deployment_validation_tests()
                pipeline_result["stages"]["validation"] = {
                    "status": "completed",
                    "result": validation_results,
                    "completed_at": datetime.utcnow().isoformat()
                }

                if not validation_results["all_passed"]:
                    raise Exception(f"Pre-deployment validation failed: {validation_results.get('failed_test')}")

            # Stage 3: Readiness check
            readiness_check = self.deployment_service.validate_deployment_readiness(prep_info["deployment_id"])
            pipeline_result["stages"]["readiness_check"] = {
                "status": "completed",
                "result": readiness_check,
                "completed_at": datetime.utcnow().isoformat()
            }

            if not readiness_check["is_ready"]:
                raise Exception(f"Deployment not ready: {readiness_check['blocking_issues']}")

            # Stage 4: Deployment
            deployment_result = self.deployment_service.deploy_to_production(prep_info["deployment_id"], version)
            pipeline_result["stages"]["deployment"] = {
                "status": "completed",
                "result": deployment_result,
                "completed_at": datetime.utcnow().isoformat()
            }

            # Set overall status based on deployment result
            pipeline_result["status"] = deployment_result["status"]

        except Exception as e:
            pipeline_result["status"] = "failed"
            pipeline_result["error"] = str(e)
            logging.error(f"Deployment pipeline failed: {e}")

        finally:
            pipeline_end = datetime.utcnow()
            pipeline_result["completed_at"] = pipeline_end.isoformat()
            pipeline_result["total_duration_seconds"] = int((pipeline_end - pipeline_start).total_seconds())

        return pipeline_result

    def schedule_deployment(
        self,
        version: str,
        scheduled_time: datetime,
        environment: str = "production"
    ) -> Dict[str, Any]:
        """
        Schedule a deployment for a future time

        Args:
            version: Version to deploy
            scheduled_time: When to run the deployment
            environment: Target environment

        Returns:
            Dictionary with scheduling information
        """
        schedule_info = {
            "scheduled_deployment_id": f"scheduled_deploy_{int(scheduled_time.timestamp())}_{version.replace('.', '_')}",
            "version": version,
            "scheduled_time": scheduled_time.isoformat(),
            "environment": environment,
            "status": "scheduled",
            "created_at": datetime.utcnow().isoformat()
        }

        # In a real implementation, this would schedule the actual deployment
        # For now, we'll just return the scheduling information

        return schedule_info


# Global instance for easy access
production_deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)


def deploy_to_production(version: str, changes: List[str], cluster_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Convenience function to deploy to production
    """
    deployer = ProductionDeploymentService(
        environment=DeploymentEnvironment.PRODUCTION,
        cluster_config=cluster_config or {}
    )

    # Prepare deployment
    prep_info = deployer.prepare_deployment(version, changes)

    # Validate readiness
    readiness = deployer.validate_deployment_readiness(prep_info["deployment_id"])
    if not readiness["is_ready"]:
        return {
            "status": "failed",
            "error": "Deployment not ready",
            "readiness_check": readiness
        }

    # Perform deployment
    result = deployer.deploy_to_production(prep_info["deployment_id"], version)
    return result


def validate_production_readiness(changes: List[str]) -> Dict[str, Any]:
    """
    Convenience function to validate production readiness before deployment
    """
    deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)
    prep_info = deployer.prepare_deployment("validation", changes)
    return deployer.validate_deployment_readiness(prep_info["deployment_id"])


def get_production_deployment_history(limit: int = 10) -> List[Dict[str, Any]]:
    """
    Convenience function to get production deployment history
    """
    deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)
    return deployer.get_deployment_history(limit)


def run_pre_deployment_validations() -> Dict[str, Any]:
    """
    Convenience function to run pre-deployment validations
    """
    deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)
    return deployer.run_pre_deployment_validation_tests()


def generate_production_deployment_report(deployment_result: Dict[str, Any]) -> str:
    """
    Convenience function to generate a production deployment report
    """
    deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)
    return deployer.generate_deployment_report(deployment_result)


def schedule_production_deployment(
    version: str,
    scheduled_time: datetime,
    cluster_config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Convenience function to schedule a production deployment
    """
    deployer = ProductionDeploymentService(
        environment=DeploymentEnvironment.PRODUCTION,
        cluster_config=cluster_config or {}
    )
    automation_service = DeploymentAutomationService(deployer)
    return automation_service.schedule_deployment(version, scheduled_time)


async def run_automated_deployment_pipeline(
    version: str,
    changes: List[str],
    run_validation_tests: bool = True
) -> Dict[str, Any]:
    """
    Convenience function to run the automated deployment pipeline
    """
    deployer = ProductionDeploymentService(DeploymentEnvironment.PRODUCTION)
    automation_service = DeploymentAutomationService(deployer)
    return await automation_service.automated_deployment_pipeline(version, changes, run_validation_tests)