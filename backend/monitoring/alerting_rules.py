from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
from enum import Enum
import logging


class AlertSeverity(str, Enum):
    """
    Enumeration of alert severity levels
    """
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlertCondition(str, Enum):
    """
    Enumeration of alert condition operators
    """
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    EQUAL = "eq"
    NOT_EQUAL = "ne"
    GREATER_EQUAL = "ge"
    LESS_EQUAL = "le"


class AlertRule:
    """
    Represents a single alert rule
    """
    def __init__(
        self,
        name: str,
        query: str,
        threshold: float,
        condition: AlertCondition,
        duration: str,
        labels: Dict[str, str],
        annotations: Dict[str, str],
        severity: AlertSeverity,
        enabled: bool = True
    ):
        self.name = name
        self.query = query
        self.threshold = threshold
        self.condition = condition
        self.duration = duration  # e.g., "5m", "15m", "1h"
        self.labels = labels
        self.annotations = annotations
        self.severity = severity
        self.enabled = enabled
        self.created_at = datetime.utcnow()
        self.last_evaluated = None
        self.is_firing = False

    def evaluate(self, current_value: float) -> bool:
        """
        Evaluate if the alert rule should fire based on current value
        """
        self.last_evaluated = datetime.utcnow()

        if not self.enabled:
            return False

        condition_met = False
        if self.condition == AlertCondition.GREATER_THAN:
            condition_met = current_value > self.threshold
        elif self.condition == AlertCondition.LESS_THAN:
            condition_met = current_value < self.threshold
        elif self.condition == AlertCondition.EQUAL:
            condition_met = current_value == self.threshold
        elif self.condition == AlertCondition.NOT_EQUAL:
            condition_met = current_value != self.threshold
        elif self.condition == AlertCondition.GREATER_EQUAL:
            condition_met = current_value >= self.threshold
        elif self.condition == AlertCondition.LESS_EQUAL:
            condition_met = current_value <= self.threshold

        # In a real implementation, we'd also check if the condition has held for the specified duration
        # For now, we'll just return if the condition is currently met
        self.is_firing = condition_met
        return condition_met

    def to_prometheus_rule(self) -> Dict[str, Any]:
        """
        Convert to Prometheus alert rule format
        """
        return {
            "alert": self.name,
            "expr": f"{self.query} {self.condition.value} {self.threshold}",
            "for": self.duration,
            "labels": self.labels,
            "annotations": self.annotations
        }


class AlertManager:
    """
    Manager class for handling alert rules and evaluation
    """

    def __init__(self):
        self.rules: List[AlertRule] = []
        self.alert_history: List[Dict[str, Any]] = []
        self.notifications_sent: List[Dict[str, Any]] = []

    def add_rule(self, rule: AlertRule):
        """
        Add an alert rule to the manager
        """
        self.rules.append(rule)

    def remove_rule(self, rule_name: str) -> bool:
        """
        Remove an alert rule by name
        """
        for i, rule in enumerate(self.rules):
            if rule.name == rule_name:
                del self.rules[i]
                return True
        return False

    def get_rule(self, rule_name: str) -> Optional[AlertRule]:
        """
        Get an alert rule by name
        """
        for rule in self.rules:
            if rule.name == rule_name:
                return rule
        return None

    def evaluate_all_rules(self, metric_provider) -> List[Dict[str, Any]]:
        """
        Evaluate all enabled rules and return firing alerts
        """
        firing_alerts = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            try:
                # Get current metric value from the provider
                current_value = self._get_metric_value(metric_provider, rule.query)

                if rule.evaluate(current_value) and rule.is_firing:
                    alert_info = {
                        "name": rule.name,
                        "value": current_value,
                        "threshold": rule.threshold,
                        "condition": rule.condition.value,
                        "severity": rule.severity.value,
                        "labels": rule.labels,
                        "annotations": rule.annotations,
                        "timestamp": datetime.utcnow().isoformat()
                    }

                    # Check if this alert is already firing to avoid duplicates
                    if not self._is_duplicate_alert(alert_info):
                        firing_alerts.append(alert_info)
                        self._record_alert_firing(alert_info)

            except Exception as e:
                logging.error(f"Error evaluating rule {rule.name}: {e}")
                # Record the error in alert history
                self.alert_history.append({
                    "rule_name": rule.name,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                    "type": "evaluation_error"
                })

        return firing_alerts

    def _get_metric_value(self, metric_provider, query: str) -> float:
        """
        Get the current value for a metric query
        """
        # This would interface with your metrics provider (Prometheus, etc.)
        # For now, we'll simulate getting a value
        # In a real implementation, this would query the metrics database
        return 0.0

    def _is_duplicate_alert(self, alert_info: Dict[str, Any]) -> bool:
        """
        Check if this alert is a duplicate of a recently fired alert
        """
        # Check if an identical alert fired in the last 5 minutes
        five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)

        for alert in self.alert_history:
            if (alert.get("name") == alert_info["name"] and
                alert.get("timestamp") > five_minutes_ago.isoformat() and
                alert.get("type") == "firing"):
                return True

        return False

    def _record_alert_firing(self, alert_info: Dict[str, Any]):
        """
        Record that an alert fired
        """
        self.alert_history.append({
            **alert_info,
            "type": "firing"
        })

    def send_alert_notifications(self, firing_alerts: List[Dict[str, Any]], notification_targets: List[str]):
        """
        Send notifications for firing alerts
        """
        for alert in firing_alerts:
            for target in notification_targets:
                try:
                    notification_sent = {
                        "alert_name": alert["name"],
                        "target": target,
                        "severity": alert["severity"],
                        "timestamp": datetime.utcnow().isoformat(),
                        "status": "sent"
                    }

                    # In a real implementation, this would send the actual notification
                    # (e.g., to Slack, email, webhook, etc.)
                    self.notifications_sent.append(notification_sent)

                except Exception as e:
                    logging.error(f"Error sending notification for alert {alert['name']} to {target}: {e}")
                    self.notifications_sent.append({
                        "alert_name": alert["name"],
                        "target": target,
                        "severity": alert["severity"],
                        "timestamp": datetime.utcnow().isoformat(),
                        "status": "failed",
                        "error": str(e)
                    })

    def get_alert_history(self, hours_back: int = 24) -> List[Dict[str, Any]]:
        """
        Get alert history for the specified time period
        """
        cutoff_time = (datetime.utcnow() - timedelta(hours=hours_back)).isoformat()
        return [alert for alert in self.alert_history if alert.get("timestamp", "") >= cutoff_time]

    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """
        Get currently firing alerts
        """
        # In a real implementation, this would check which alerts are currently active
        # For now, we'll return alerts from the last hour that are marked as firing
        one_hour_ago = (datetime.utcnow() - timedelta(hours=1)).isoformat()
        return [
            alert for alert in self.alert_history
            if alert.get("timestamp", "") >= one_hour_ago and alert.get("type") == "firing"
        ]

    def export_rules(self) -> str:
        """
        Export all rules in Prometheus format
        """
        groups = {
            "groups": [
                {
                    "name": "todo_app_alerts",
                    "rules": [rule.to_prometheus_rule() for rule in self.rules]
                }
            ]
        }
        return json.dumps(groups, indent=2)

    def import_rules(self, rules_json: str):
        """
        Import alert rules from JSON
        """
        try:
            data = json.loads(rules_json)
            for group in data.get("groups", []):
                for rule_data in group.get("rules", []):
                    # Convert Prometheus rule format back to AlertRule object
                    # This is a simplified implementation
                    pass
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON for alert rules: {e}")


# Predefined alert rules for the Todo App
def get_default_alert_rules() -> List[AlertRule]:
    """
    Get default alert rules for the Todo App
    """
    return [
        # High error rate alert
        AlertRule(
            name="HighErrorRate",
            query="rate(todo_app_requests_total{status_code=~\"5..\"}[5m])",
            threshold=0.05,  # 5% error rate
            condition=AlertCondition.GREATER_THAN,
            duration="5m",
            labels={
                "severity": AlertSeverity.CRITICAL.value,
                "team": "backend",
                "service": "todo-app"
            },
            annotations={
                "summary": "High error rate detected",
                "description": "More than 5% of requests are resulting in 5xx errors over the last 5 minutes"
            },
            severity=AlertSeverity.CRITICAL
        ),

        # Slow response time alert
        AlertRule(
            name="SlowResponseTime",
            query="histogram_quantile(0.95, sum(rate(todo_app_request_duration_seconds_bucket[5m])) by (le))",
            threshold=2.0,  # 2 seconds
            condition=AlertCondition.GREATER_THAN,
            duration="10m",
            labels={
                "severity": AlertSeverity.WARNING.value,
                "team": "performance",
                "service": "todo-app"
            },
            annotations={
                "summary": "95th percentile response time is too high",
                "description": "95th percentile response time has exceeded 2 seconds for more than 10 minutes"
            },
            severity=AlertSeverity.WARNING
        ),

        # High task creation rate alert (potential abuse or system issue)
        AlertRule(
            name="HighTaskCreationRate",
            query="rate(todo_app_tasks_total[5m])",
            threshold=100.0,  # 100 tasks per minute
            condition=AlertCondition.GREATER_THAN,
            duration="5m",
            labels={
                "severity": AlertSeverity.WARNING.value,
                "team": "product",
                "service": "todo-app"
            },
            annotations={
                "summary": "Unusually high task creation rate",
                "description": "More than 100 tasks are being created per minute, which may indicate abuse or a system issue"
            },
            severity=AlertSeverity.WARNING
        ),

        # Failed notification rate alert
        AlertRule(
            name="HighNotificationFailureRate",
            query="rate(todo_app_notifications_sent_total{status=\"failed\"}[5m]) / rate(todo_app_notifications_sent_total[5m])",
            threshold=0.1,  # 10% failure rate
            condition=AlertCondition.GREATER_THAN,
            duration="5m",
            labels={
                "severity": AlertSeverity.WARNING.value,
                "team": "notifications",
                "service": "todo-app"
            },
            annotations={
                "summary": "High notification failure rate",
                "description": "More than 10% of notifications are failing to send over the last 5 minutes"
            },
            severity=AlertSeverity.WARNING
        ),

        # Event processing backlog alert
        AlertRule(
            name="EventProcessingBacklog",
            query="todo_app_event_processing_lag_seconds",
            threshold=300.0,  # 5 minutes
            condition=AlertCondition.GREATER_THAN,
            duration="10m",
            labels={
                "severity": AlertSeverity.WARNING.value,
                "team": "events",
                "service": "todo-app"
            },
            annotations={
                "summary": "Event processing backlog detected",
                "description": "Events are lagging by more than 5 minutes, indicating a potential processing issue"
            },
            severity=AlertSeverity.WARNING
        ),

        # Dapr component health alert
        AlertRule(
            name="DaprComponentHealthDegraded",
            query="todo_app_dapr_component_health",
            threshold=0.8,  # Less than 80% healthy
            condition=AlertCondition.LESS_THAN,
            duration="5m",
            labels={
                "severity": AlertSeverity.CRITICAL.value,
                "team": "platform",
                "service": "todo-app"
            },
            annotations={
                "summary": "Dapr component health is degraded",
                "description": "Dapr component health has dropped below 80% for more than 5 minutes"
            },
            severity=AlertSeverity.CRITICAL
        ),

        # Database connection pool alert
        AlertRule(
            name="HighDatabaseConnectionUsage",
            query="todo_app_database_connections_used / todo_app_database_connections_max",
            threshold=0.8,  # 80% usage
            condition=AlertCondition.GREATER_THAN,
            duration="5m",
            labels={
                "severity": AlertSeverity.WARNING.value,
                "team": "database",
                "service": "todo-app"
            },
            annotations={
                "summary": "Database connection pool nearly exhausted",
                "description": "Database connection pool usage is above 80%, indicating potential resource pressure"
            },
            severity=AlertSeverity.WARNING
        ),

        # Task completion rate drop alert
        AlertRule(
            name="TaskCompletionRateDrop",
            query="rate(todo_app_tasks_completed_total[1h]) / rate(todo_app_tasks_total[1h])",
            threshold=0.1,  # Less than 10% completion rate
            condition=AlertCondition.LESS_THAN,
            duration="30m",
            labels={
                "severity": AlertSeverity.INFO.value,
                "team": "product",
                "service": "todo-app"
            },
            annotations={
                "summary": "Task completion rate has dropped significantly",
                "description": "Task completion rate has fallen below 10% for more than 30 minutes"
            },
            severity=AlertSeverity.INFO
        )
    ]


class TodoAppAlertConfiguration:
    """
    Configuration class for Todo App alerting system
    """

    def __init__(self):
        self.alert_manager = AlertManager()
        self.notification_targets = []
        self.evaluation_interval = "1m"  # How often to evaluate rules
        self.default_rules_added = False

    def initialize_default_rules(self):
        """
        Initialize the alert manager with default rules
        """
        if not self.default_rules_added:
            default_rules = get_default_alert_rules()
            for rule in default_rules:
                self.alert_manager.add_rule(rule)
            self.default_rules_added = True

    def add_notification_target(self, target: str):
        """
        Add a notification target (e.g., webhook URL, email, Slack channel)
        """
        if target not in self.notification_targets:
            self.notification_targets.append(target)

    def remove_notification_target(self, target: str) -> bool:
        """
        Remove a notification target
        """
        if target in self.notification_targets:
            self.notification_targets.remove(target)
            return True
        return False

    def evaluate_and_notify(self, metric_provider):
        """
        Evaluate all rules and send notifications for firing alerts
        """
        firing_alerts = self.alert_manager.evaluate_all_rules(metric_provider)

        if firing_alerts and self.notification_targets:
            self.alert_manager.send_alert_notifications(firing_alerts, self.notification_targets)

        return firing_alerts

    def get_alert_status_summary(self) -> Dict[str, Any]:
        """
        Get a summary of alert status
        """
        active_alerts = self.alert_manager.get_active_alerts()
        alert_history = self.alert_manager.get_alert_history(hours_back=24)

        # Count alerts by severity
        severity_counts = {}
        for alert in active_alerts:
            severity = alert.get("severity", "unknown")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        return {
            "active_alerts_count": len(active_alerts),
            "active_alerts_by_severity": severity_counts,
            "total_alerts_last_24h": len(alert_history),
            "notification_targets_count": len(self.notification_targets),
            "rules_count": len(self.alert_manager.rules),
            "last_evaluation": datetime.utcnow().isoformat()
        }

    def export_configuration(self) -> Dict[str, Any]:
        """
        Export the current alert configuration
        """
        return {
            "evaluation_interval": self.evaluation_interval,
            "notification_targets": self.notification_targets,
            "rules": [rule.to_prometheus_rule() for rule in self.alert_manager.rules],
            "exported_at": datetime.utcnow().isoformat()
        }

    def import_configuration(self, config_data: Dict[str, Any]):
        """
        Import alert configuration from a dictionary
        """
        self.evaluation_interval = config_data.get("evaluation_interval", "1m")
        self.notification_targets = config_data.get("notification_targets", [])

        # Clear existing rules and import new ones
        self.alert_manager.rules = []
        for rule_data in config_data.get("rules", []):
            # In a real implementation, you would convert the rule_data back to an AlertRule object
            pass


# Global alert configuration instance
todo_app_alert_config = TodoAppAlertConfiguration()


def initialize_alerting_system():
    """
    Initialize the alerting system with default rules and configuration
    """
    global todo_app_alert_config

    if not todo_app_alert_config.default_rules_added:
        todo_app_alert_config.initialize_default_rules()
        logging.info("Todo App alerting system initialized with default rules")


def evaluate_and_send_alerts(metric_provider):
    """
    Evaluate all alert rules and send notifications for firing alerts
    """
    return todo_app_alert_config.evaluate_and_notify(metric_provider)


def add_alert_notification_target(target: str):
    """
    Add a notification target to the alerting system
    """
    todo_app_alert_config.add_notification_target(target)


def get_alert_status_summary() -> Dict[str, Any]:
    """
    Get a summary of the current alert status
    """
    return todo_app_alert_config.get_alert_status_summary()


def get_active_alerts() -> List[Dict[str, Any]]:
    """
    Get currently firing alerts
    """
    return todo_app_alert_config.alert_manager.get_active_alerts()


def get_alert_history(hours_back: int = 24) -> List[Dict[str, Any]]:
    """
    Get alert history
    """
    return todo_app_alert_config.alert_manager.get_alert_history(hours_back)


# Initialize the alerting system when this module is loaded
initialize_alerting_system()


class AlertEvaluationService:
    """
    Service class to handle periodic alert evaluation
    """

    def __init__(self, alert_config: TodoAppAlertConfiguration, metric_provider):
        self.alert_config = alert_config
        self.metric_provider = metric_provider
        self.is_running = False
        self.evaluation_interval = timedelta(seconds=60)  # Default to 1 minute

    async def start_evaluation_loop(self):
        """
        Start the periodic alert evaluation loop
        """
        import asyncio

        self.is_running = True
        logging.info("Starting alert evaluation loop")

        while self.is_running:
            try:
                # Evaluate and send alerts
                firing_alerts = self.alert_config.evaluate_and_notify(self.metric_provider)

                if firing_alerts:
                    logging.info(f"Firing {len(firing_alerts)} alerts")
                else:
                    logging.debug("No alerts firing")

                # Wait for the evaluation interval
                await asyncio.sleep(self.evaluation_interval.total_seconds())

            except Exception as e:
                logging.error(f"Error in alert evaluation loop: {e}")
                # Wait a bit before retrying to avoid rapid error loops
                await asyncio.sleep(10)

    def stop_evaluation_loop(self):
        """
        Stop the periodic alert evaluation loop
        """
        self.is_running = False
        logging.info("Stopped alert evaluation loop")


class HealthCheckAlertService:
    """
    Service specifically for health check related alerts
    """

    @staticmethod
    def create_health_check_rules() -> List[AlertRule]:
        """
        Create health check specific alert rules
        """
        return [
            AlertRule(
                name="ServiceHealthCritical",
                query="up{job=\"todo-app\"}",
                threshold=1.0,
                condition=AlertCondition.LESS_THAN,
                duration="1m",
                labels={
                    "severity": AlertSeverity.CRITICAL.value,
                    "team": "platform",
                    "service": "todo-app"
                },
                annotations={
                    "summary": "Service is unhealthy",
                    "description": "The todo-app service has been down for more than 1 minute"
                },
                severity=AlertSeverity.CRITICAL
            ),

            AlertRule(
                name="KafkaHealthCheck",
                query="kafka_consumergroup_lag",
                threshold=100.0,  # More than 100 messages behind
                condition=AlertCondition.GREATER_THAN,
                duration="5m",
                labels={
                    "severity": AlertSeverity.WARNING.value,
                    "team": "events",
                    "service": "todo-app"
                },
                annotations={
                    "summary": "Kafka consumer lag is high",
                    "description": "Kafka consumer is lagging by more than 100 messages for more than 5 minutes"
                },
                severity=AlertSeverity.WARNING
            ),

            AlertRule(
                name="DatabaseHealthCheck",
                query="todo_app_database_ping_success",
                threshold=1.0,
                condition=AlertCondition.LESS_THAN,
                duration="2m",
                labels={
                    "severity": AlertSeverity.CRITICAL.value,
                    "team": "database",
                    "service": "todo-app"
                },
                annotations={
                    "summary": "Database connection failed",
                    "description": "Database connection has been failing for more than 2 minutes"
                },
                severity=AlertSeverity.CRITICAL
            )
        ]

    @staticmethod
    def register_health_check_rules(alert_manager: AlertManager):
        """
        Register health check specific rules with an alert manager
        """
        health_rules = HealthCheckAlertService.create_health_check_rules()
        for rule in health_rules:
            alert_manager.add_rule(rule)


# Function to register health check rules with the main alert configuration
def register_health_check_alerts():
    """
    Register health check specific alert rules
    """
    HealthCheckAlertService.register_health_check_rules(todo_app_alert_config.alert_manager)
    logging.info("Health check alert rules registered")


# Register health check alerts when the module loads
register_health_check_alerts()