from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
from enum import Enum


class DashboardTemplateType(Enum):
    """
    Enum for different dashboard template types
    """
    TASK_OVERVIEW = "task_overview"
    PERFORMANCE_MONITORING = "performance_monitoring"
    USER_ENGAGEMENT = "user_engagement"
    SYSTEM_HEALTH = "system_health"
    EVENTS_MONITORING = "events_monitoring"


class DashboardGenerator:
    """
    Service class for generating Grafana dashboards for monitoring
    """

    def __init__(self):
        self.template_types = DashboardTemplateType

    def generate_task_overview_dashboard(self) -> Dict[str, Any]:
        """
        Generate a dashboard for task-related metrics overview
        """
        dashboard = {
            "dashboard": {
                "id": None,
                "uid": "todo-task-overview",
                "title": "Todo App - Task Overview",
                "tags": ["todo-app", "tasks", "metrics"],
                "timezone": "browser",
                "panels": [],
                "schemaVersion": 16,
                "version": 0,
                "refresh": "5s"
            },
            "folderId": 0,
            "overwrite": False
        }

        panels = []

        # Task creation rate panel
        panels.append({
            "id": 1,
            "title": "Task Creation Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_tasks_total[5m])",
                    "legendFormat": "Tasks Created",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Tasks per Minute",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Task completion rate panel
        panels.append({
            "id": 2,
            "title": "Task Completion Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_tasks_completed_total[5m])",
                    "legendFormat": "Tasks Completed",
                    "refId": "A"
                },
                {
                    "expr": "rate(todo_app_tasks_total[5m]) - rate(todo_app_tasks_completed_total[5m])",
                    "legendFormat": "Tasks Pending",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Tasks per Minute",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Tasks by priority panel
        panels.append({
            "id": 3,
            "title": "Tasks by Priority",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "sum(todo_app_tasks_total{priority=\"0\"})",
                    "legendFormat": "Low Priority",
                    "refId": "A"
                },
                {
                    "expr": "sum(todo_app_tasks_total{priority=\"1\"})",
                    "legendFormat": "Medium Priority",
                    "refId": "B"
                },
                {
                    "expr": "sum(todo_app_tasks_total{priority=\"2\"})",
                    "legendFormat": "High Priority",
                    "refId": "C"
                },
                {
                    "expr": "sum(todo_app_tasks_total{priority=\"3\"})",
                    "legendFormat": "Urgent Priority",
                    "refId": "D"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "color": {
                        "mode": "palette-classic"
                    },
                    "unit": "none"
                }
            }
        })

        # Tasks by status panel
        panels.append({
            "id": 4,
            "title": "Tasks by Status",
            "type": "piechart",
            "gridPos": {"h": 8, "w": 6, "x": 6, "y": 8},
            "targets": [
                {
                    "expr": "sum(todo_app_tasks_total{status=\"active\"})",
                    "legendFormat": "Active",
                    "refId": "A"
                },
                {
                    "expr": "sum(todo_app_tasks_total{status=\"completed\"})",
                    "legendFormat": "Completed",
                    "refId": "B"
                },
                {
                    "expr": "sum(todo_app_tasks_total{status=\"overdue\"})",
                    "legendFormat": "Overdue",
                    "refId": "C"
                }
            ]
        })

        # Due date distribution panel
        panels.append({
            "id": 5,
            "title": "Tasks by Due Date",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "sum(todo_app_tasks_total{due_date_category=\"overdue\"})",
                    "legendFormat": "Overdue",
                    "refId": "A"
                },
                {
                    "expr": "sum(todo_app_tasks_total{due_date_category=\"due_today\"})",
                    "legendFormat": "Due Today",
                    "refId": "B"
                },
                {
                    "expr": "sum(todo_app_tasks_total{due_date_category=\"due_tomorrow\"})",
                    "legendFormat": "Due Tomorrow",
                    "refId": "C"
                },
                {
                    "expr": "sum(todo_app_tasks_total{due_date_category=\"due_next_week\"})",
                    "legendFormat": "Due Next Week",
                    "refId": "D"
                },
                {
                    "expr": "sum(todo_app_tasks_total{due_date_category=\"due_future\"})",
                    "legendFormat": "Due Future",
                    "refId": "E"
                }
            ],
            "yAxes": [
                {
                    "label": "Number of Tasks",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Recurring task generation panel
        panels.append({
            "id": 6,
            "title": "Recurring Task Generation",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "rate(todo_app_recurring_tasks_generated_total[5m])",
                    "legendFormat": "Recurring Tasks Generated",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Tasks Generated per Minute",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Tag usage panel
        panels.append({
            "id": 7,
            "title": "Top Tags Usage",
            "type": "bargauge",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "topk(10, sum by (tag_name) (todo_app_task_tags_total))",
                    "legendFormat": "{{tag_name}}",
                    "refId": "A"
                }
            ],
            "options": {
                "displayMode": "gradient",
                "orientation": "horizontal",
                "text": {}
            }
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def generate_performance_monitoring_dashboard(self) -> Dict[str, Any]:
        """
        Generate a dashboard for performance monitoring
        """
        dashboard = {
            "dashboard": {
                "id": None,
                "uid": "todo-performance-monitoring",
                "title": "Todo App - Performance Monitoring",
                "tags": ["todo-app", "performance", "latency"],
                "timezone": "browser",
                "panels": [],
                "schemaVersion": 16,
                "version": 0,
                "refresh": "5s"
            },
            "folderId": 0,
            "overwrite": False
        }

        panels = []

        # API response time panel
        panels.append({
            "id": 1,
            "title": "API Response Time (p95)",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_request_duration_seconds_bucket[5m])) by (le, handler))",
                    "legendFormat": "{{handler}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Response Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Database query performance panel
        panels.append({
            "id": 2,
            "title": "Database Query Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_database_query_duration_seconds_bucket[5m])) by (le, operation))",
                    "legendFormat": "{{operation}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Query Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Task CRUD operations performance panel
        panels.append({
            "id": 3,
            "title": "Task Operations Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_task_operation_duration_seconds_bucket[5m])) by (le, operation))",
                    "legendFormat": "{{operation}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Operation Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Event processing latency panel
        panels.append({
            "id": 4,
            "title": "Event Processing Latency",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_event_processing_duration_seconds_bucket[5m])) by (le, event_type))",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Processing Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Dapr component performance panel
        panels.append({
            "id": 5,
            "title": "Dapr Component Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(dapr_operator_client_roundtrip_seconds_bucket[5m])) by (le, method))",
                    "legendFormat": "Operator: {{method}}",
                    "refId": "A"
                },
                {
                    "expr": "histogram_quantile(0.95, sum(rate(dapr_runtime_processing_duration_seconds_bucket[5m])) by (le, component))",
                    "legendFormat": "Runtime: {{component}}",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Processing Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # System resource usage panel
        panels.append({
            "id": 6,
            "title": "System Resource Usage",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "rate(process_cpu_seconds_total[5m]) * 100",
                    "legendFormat": "CPU Usage (%)",
                    "refId": "A"
                },
                {
                    "expr": "process_resident_memory_bytes",
                    "legendFormat": "Memory Usage (bytes)",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Resource Usage",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def generate_user_engagement_dashboard(self) -> Dict[str, Any]:
        """
        Generate a dashboard for user engagement metrics
        """
        dashboard = {
            "dashboard": {
                "id": None,
                "uid": "todo-user-engagement",
                "title": "Todo App - User Engagement",
                "tags": ["todo-app", "engagement", "users"],
                "timezone": "browser",
                "panels": [],
                "schemaVersion": 16,
                "version": 0,
                "refresh": "5s"
            },
            "folderId": 0,
            "overwrite": False
        }

        panels = []

        # Active users panel
        panels.append({
            "id": 1,
            "title": "Active Users",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "count(todo_app_active_user_minutes_total)",
                    "legendFormat": "Active Users (Last Hour)",
                    "refId": "A"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "color": {
                        "mode": "thresholds"
                    },
                    "thresholds": {
                        "steps": [
                            {"color": "red", "value": 0},
                            {"color": "yellow", "value": 10},
                            {"color": "green", "value": 50}
                        ]
                    },
                    "unit": "none"
                }
            }
        })

        # User activity over time panel
        panels.append({
            "id": 2,
            "title": "User Activity Over Time",
            "type": "graph",
            "gridPos": {"h": 8, "w": 6, "x": 6, "y": 0},
            "targets": [
                {
                    "expr": "increase(todo_app_user_active_minutes_total[1h])",
                    "legendFormat": "Active Minutes",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Active Minutes",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Task completion rate by user panel
        panels.append({
            "id": 3,
            "title": "Task Completion Rate by User",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "sum by (user_id) (increase(todo_app_tasks_completed_total[1h])) / sum by (user_id) (increase(todo_app_tasks_total[1h]))",
                    "legendFormat": "{{user_id}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Completion Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Feature adoption panel
        panels.append({
            "id": 4,
            "title": "Feature Adoption Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "sum(increase(todo_app_tasks_with_due_date_total[1h])) / sum(increase(todo_app_tasks_total[1h]))",
                    "legendFormat": "Due Dates",
                    "refId": "A"
                },
                {
                    "expr": "sum(increase(todo_app_tasks_with_priority_total[1h])) / sum(increase(todo_app_tasks_total[1h]))",
                    "legendFormat": "Priorities",
                    "refId": "B"
                },
                {
                    "expr": "sum(increase(todo_app_tasks_with_tags_total[1h])) / sum(increase(todo_app_tasks_total[1h]))",
                    "legendFormat": "Tags",
                    "refId": "C"
                },
                {
                    "expr": "sum(increase(todo_app_recurring_tasks_created_total[1h])) / sum(increase(todo_app_tasks_total[1h]))",
                    "legendFormat": "Recurring Tasks",
                    "refId": "D"
                }
            ],
            "yAxes": [
                {
                    "label": "Adoption Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Notification engagement panel
        panels.append({
            "id": 5,
            "title": "Notification Engagement",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "sum(increase(todo_app_notifications_opened_total[1h])) / sum(increase(todo_app_notifications_sent_total[1h]))",
                    "legendFormat": "Open Rate",
                    "refId": "A"
                },
                {
                    "expr": "sum(increase(todo_app_notifications_clicked_total[1h])) / sum(increase(todo_app_notifications_sent_total[1h]))",
                    "legendFormat": "Click Rate",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Engagement Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def generate_system_health_dashboard(self) -> Dict[str, Any]:
        """
        Generate a dashboard for system health metrics
        """
        dashboard = {
            "dashboard": {
                "id": None,
                "uid": "todo-system-health",
                "title": "Todo App - System Health",
                "tags": ["todo-app", "health", "system"],
                "timezone": "browser",
                "panels": [],
                "schemaVersion": 16,
                "version": 0,
                "refresh": "5s"
            },
            "folderId": 0,
            "overwrite": False
        }

        panels = []

        # Error rate panel
        panels.append({
            "id": 1,
            "title": "Error Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_requests_total{status_code=~\"5..\"}[5m])",
                    "legendFormat": "5xx Errors",
                    "refId": "A"
                },
                {
                    "expr": "rate(todo_app_requests_total{status_code=~\"4..\"}[5m])",
                    "legendFormat": "4xx Errors",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Errors per Second",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Service uptime panel
        panels.append({
            "id": 2,
            "title": "Service Uptime",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "up{job=\"todo-app\"}",
                    "legendFormat": "Service Status",
                    "refId": "A"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "color": {
                        "mode": "thresholds"
                    },
                    "thresholds": {
                        "steps": [
                            {"color": "red", "value": 0},
                            {"color": "green", "value": 1}
                        ]
                    },
                    "unit": "none"
                }
            }
        })

        # Health status panel
        panels.append({
            "id": 3,
            "title": "Component Health Status",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 18, "y": 0},
            "targets": [
                {
                    "expr": "todo_app_component_health_status",
                    "legendFormat": "{{component}}",
                    "refId": "A"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "color": {
                        "mode": "thresholds"
                    },
                    "thresholds": {
                        "steps": [
                            {"color": "red", "value": 0},
                            {"color": "yellow", "value": 0.5},
                            {"color": "green", "value": 0.8}
                        ]
                    }
                }
            }
        })

        # Database health panel
        panels.append({
            "id": 4,
            "title": "Database Health",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "todo_app_database_connection_pool_utilization",
                    "legendFormat": "Pool Utilization",
                    "refId": "A"
                },
                {
                    "expr": "todo_app_database_connections_failed_total",
                    "legendFormat": "Failed Connections",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Connection Metrics",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Kafka/Redpanda health panel
        panels.append({
            "id": 5,
            "title": "Kafka/Redpanda Health",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "kafka_topic_partition_current_offset",
                    "legendFormat": "{{topic}}:{{partition}}",
                    "refId": "A"
                },
                {
                    "expr": "rate(kafka_topic_partition_failed_messages_total[5m])",
                    "legendFormat": "Failed Messages: {{topic}}",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Messages",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Dapr health panel
        panels.append({
            "id": 6,
            "title": "Dapr Component Health",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "dapr_sidecar_status",
                    "legendFormat": "Sidecar Status: {{app_id}}",
                    "refId": "A"
                },
                {
                    "expr": "dapr_placement_member_change_count",
                    "legendFormat": "Member Changes",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Health Status",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Request rate and success panel
        panels.append({
            "id": 7,
            "title": "Request Rate and Success",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "sum(rate(todo_app_requests_total[5m]))",
                    "legendFormat": "Total Requests",
                    "refId": "A"
                },
                {
                    "expr": "sum(rate(todo_app_requests_total{status_code!~\"5..\"}[5m]))",
                    "legendFormat": "Successful Requests",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Requests per Second",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def generate_events_monitoring_dashboard(self) -> Dict[str, Any]:
        """
        Generate a dashboard for event monitoring
        """
        dashboard = {
            "dashboard": {
                "id": None,
                "uid": "todo-events-monitoring",
                "title": "Todo App - Events Monitoring",
                "tags": ["todo-app", "events", "kafka", "dapr"],
                "timezone": "browser",
                "panels": [],
                "schemaVersion": 16,
                "version": 0,
                "refresh": "5s"
            },
            "folderId": 0,
            "overwrite": False
        }

        panels = []

        # Event processing rate panel
        panels.append({
            "id": 1,
            "title": "Event Processing Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_events_processed_total[5m])",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Events per Second",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Event failure rate panel
        panels.append({
            "id": 2,
            "title": "Event Failure Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_events_failed_total[5m])",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Failed Events per Second",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Kafka topic metrics panel
        panels.append({
            "id": 3,
            "title": "Kafka Topic Metrics",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "kafka_topic_partitions",
                    "legendFormat": "{{topic}} Partitions",
                    "refId": "A"
                },
                {
                    "expr": "kafka_topic_partition_current_offset",
                    "legendFormat": "{{topic}}:{{partition}} Offset",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Messages",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Consumer lag panel
        panels.append({
            "id": 4,
            "title": "Consumer Lag",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "kafka_consumergroup_lag",
                    "legendFormat": "{{consumergroup}}:{{topic}}:{{partition}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Lag (messages)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Dapr pub/sub metrics panel
        panels.append({
            "id": 5,
            "title": "Dapr Pub/Sub Metrics",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "dapr_io_pubsub_message_received_total",
                    "legendFormat": "Received: {{pubsub_name}}",
                    "refId": "A"
                },
                {
                    "expr": "dapr_io_pubsub_message_sent_total",
                    "legendFormat": "Sent: {{pubsub_name}}",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Messages",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        # Event latency panel
        panels.append({
            "id": 6,
            "title": "Event Processing Latency",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_event_processing_duration_seconds_bucket[5m])) by (le, event_type))",
                    "legendFormat": "{{event_type}} (p95)",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Processing Time (seconds)",
                    "show": True
                }
            ],
            "x-axis": True,
            "y-axis": True
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def generate_dashboard(self, template_type: DashboardTemplateType) -> Dict[str, Any]:
        """
        Generate a dashboard based on the specified template type
        """
        if template_type == DashboardTemplateType.TASK_OVERVIEW:
            return self.generate_task_overview_dashboard()
        elif template_type == DashboardTemplateType.PERFORMANCE_MONITORING:
            return self.generate_performance_monitoring_dashboard()
        elif template_type == DashboardTemplateType.USER_ENGAGEMENT:
            return self.generate_user_engagement_dashboard()
        elif template_type == DashboardTemplateType.SYSTEM_HEALTH:
            return self.generate_system_health_dashboard()
        elif template_type == DashboardTemplateType.EVENTS_MONITORING:
            return self.generate_events_monitoring_dashboard()
        else:
            raise ValueError(f"Unknown dashboard template type: {template_type}")

    def generate_all_dashboards(self) -> List[Dict[str, Any]]:
        """
        Generate all dashboard templates
        """
        dashboards = []
        for template_type in DashboardTemplateType:
            dashboard = self.generate_dashboard(template_type)
            dashboards.append(dashboard)

        return dashboards

    def export_dashboard_json(self, dashboard: Dict[str, Any]) -> str:
        """
        Export a dashboard as JSON string
        """
        return json.dumps(dashboard, indent=2)

    def import_dashboard_from_json(self, json_str: str) -> Dict[str, Any]:
        """
        Import a dashboard from JSON string
        """
        return json.loads(json_str)


class GrafanaDashboardService:
    """
    Service class for interacting with Grafana API to manage dashboards
    """

    def __init__(self, grafana_url: str, api_key: str):
        self.grafana_url = grafana_url
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.dashboard_generator = DashboardGenerator()

    def create_dashboard(self, dashboard_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a dashboard in Grafana
        """
        import requests

        try:
            response = requests.post(
                f"{self.grafana_url}/api/dashboards/db",
                headers=self.headers,
                json=dashboard_json
            )

            if response.status_code == 200:
                result = response.json()
                print(f"Dashboard created successfully: {result['title']}")
                return result
            else:
                error_msg = response.text
                print(f"Failed to create dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to create dashboard: {error_msg}")

        except Exception as e:
            print(f"Error creating dashboard: {e}")
            raise

    def update_dashboard(self, dashboard_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an existing dashboard in Grafana
        """
        import requests

        try:
            response = requests.put(
                f"{self.grafana_url}/api/dashboards/db",
                headers=self.headers,
                json=dashboard_json
            )

            if response.status_code == 200:
                result = response.json()
                print(f"Dashboard updated successfully: {result['title']}")
                return result
            else:
                error_msg = response.text
                print(f"Failed to update dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to update dashboard: {error_msg}")

        except Exception as e:
            print(f"Error updating dashboard: {e}")
            raise

    def get_dashboard(self, uid: str) -> Dict[str, Any]:
        """
        Get a dashboard by UID
        """
        import requests

        try:
            response = requests.get(
                f"{self.grafana_url}/api/dashboards/uid/{uid}",
                headers=self.headers
            )

            if response.status_code == 200:
                return response.json()
            else:
                error_msg = response.text
                print(f"Failed to get dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to get dashboard: {error_msg}")

        except Exception as e:
            print(f"Error getting dashboard: {e}")
            raise

    def delete_dashboard(self, uid: str) -> bool:
        """
        Delete a dashboard by UID
        """
        import requests

        try:
            response = requests.delete(
                f"{self.grafana_url}/api/dashboards/uid/{uid}",
                headers=self.headers
            )

            if response.status_code == 200:
                print(f"Dashboard deleted successfully: {uid}")
                return True
            else:
                error_msg = response.text
                print(f"Failed to delete dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to delete dashboard: {error_msg}")

        except Exception as e:
            print(f"Error deleting dashboard: {e}")
            raise

    def create_standard_dashboards(self) -> List[Dict[str, Any]]:
        """
        Create all standard dashboards for the Todo App
        """
        results = []

        # Generate all dashboard templates
        dashboard_generator = DashboardGenerator()
        all_dashboards = dashboard_generator.generate_all_dashboards()

        # Create each dashboard in Grafana
        for dashboard in all_dashboards:
            try:
                result = self.create_dashboard(dashboard)
                results.append({
                    "dashboard": dashboard["dashboard"]["title"],
                    "success": True,
                    "result": result
                })
            except Exception as e:
                results.append({
                    "dashboard": dashboard["dashboard"]["title"],
                    "success": False,
                    "error": str(e)
                })

        return results


# Convenience functions for creating specific dashboards
def create_task_overview_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the task overview dashboard in Grafana
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    generator = DashboardGenerator()
    dashboard = generator.generate_task_overview_dashboard()
    return service.create_dashboard(dashboard)


def create_performance_monitoring_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the performance monitoring dashboard in Grafana
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    generator = DashboardGenerator()
    dashboard = generator.generate_performance_monitoring_dashboard()
    return service.create_dashboard(dashboard)


def create_user_engagement_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the user engagement dashboard in Grafana
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    generator = DashboardGenerator()
    dashboard = generator.generate_user_engagement_dashboard()
    return service.create_dashboard(dashboard)


def create_system_health_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the system health dashboard in Grafana
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    generator = DashboardGenerator()
    dashboard = generator.generate_system_health_dashboard()
    return service.create_dashboard(dashboard)


def create_events_monitoring_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the events monitoring dashboard in Grafana
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    generator = DashboardGenerator()
    dashboard = generator.generate_events_monitoring_dashboard()
    return service.create_dashboard(dashboard)


def create_all_standard_dashboards(grafana_url: str, api_key: str) -> List[Dict[str, Any]]:
    """
    Create all standard dashboards for the Todo App
    """
    service = GrafanaDashboardService(grafana_url, api_key)
    return service.create_standard_dashboards()


# Default dashboard configurations
def get_default_dashboard_configs() -> Dict[str, Any]:
    """
    Get default dashboard configurations for the Todo App
    """
    generator = DashboardGenerator()

    return {
        "task_overview": generator.generate_task_overview_dashboard(),
        "performance_monitoring": generator.generate_performance_monitoring_dashboard(),
        "user_engagement": generator.generate_user_engagement_dashboard(),
        "system_health": generator.generate_system_health_dashboard(),
        "events_monitoring": generator.generate_events_monitoring_dashboard()
    }