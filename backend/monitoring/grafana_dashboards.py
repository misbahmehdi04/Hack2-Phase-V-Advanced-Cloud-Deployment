import json
from typing import Dict, List, Any
from datetime import datetime
import logging


class GrafanaDashboardBuilder:
    """
    Service class for creating and managing Grafana dashboards for the Todo application
    """

    def __init__(self):
        self.dashboard_template = {
            "dashboard": {
                "id": None,
                "uid": None,
                "title": "",
                "tags": ["todo-app", "phase-v", "event-driven"],
                "timezone": "browser",
                "panels": [],
                "time": {
                    "from": "now-6h",
                    "to": "now"
                },
                "timepicker": {},
                "templating": {
                    "list": []
                },
                "annotations": {
                    "list": []
                },
                "refresh": "5s",
                "schemaVersion": 16,
                "version": 0,
                "links": [],
                "gnetId": None
            },
            "folderId": 0,
            "overwrite": False
        }

    def create_overview_dashboard(self) -> Dict[str, Any]:
        """
        Create an overview dashboard showing high-level application metrics
        """
        dashboard = self.dashboard_template.copy()
        dashboard["dashboard"]["title"] = "Todo App - Overview"

        panels = []

        # Active Users Panel
        panels.append({
            "id": 1,
            "title": "Active Users",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "todo_app_active_users",
                    "legendFormat": "Active Users",
                    "refId": "A"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "unit": "none",
                    "min": 0,
                    "thresholds": {
                        "steps": [
                            {"color": "green", "value": 0},
                            {"color": "red", "value": 80}
                        ]
                    }
                }
            }
        })

        # Total Requests Panel
        panels.append({
            "id": 2,
            "title": "Total Requests",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 6, "y": 0},
            "targets": [
                {
                    "expr": "increase(todo_app_requests_total[$__range])",
                    "legendFormat": "Total Requests",
                    "refId": "A"
                }
            ],
            "fieldConfig": {
                "defaults": {
                    "unit": "none",
                    "thresholds": {
                        "steps": [
                            {"color": "green", "value": 0},
                            {"color": "red", "value": 1000}
                        ]
                    }
                }
            }
        })

        # Request Rate Panel
        panels.append({
            "id": 3,
            "title": "Requests Per Second",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_requests_total[$__interval])",
                    "legendFormat": "{{method}} {{endpoint}} ({{status_code}})",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Requests/sec",
                    "show": True
                }
            ]
        })

        # Request Duration Panel
        panels.append({
            "id": 4,
            "title": "Request Duration (p95)",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_request_duration_seconds_bucket[$__interval])) by (le, method, endpoint))",
                    "legendFormat": "{{method}} {{endpoint}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Duration (seconds)",
                    "show": True
                }
            ]
        })

        # Task Statistics Panel
        panels.append({
            "id": 5,
            "title": "Task Operations",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "increase(todo_app_tasks_total[$__range])",
                    "legendFormat": "Tasks {{status}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Tasks",
                    "show": True
                }
            ]
        })

        # Notification Statistics Panel
        panels.append({
            "id": 6,
            "title": "Notifications Sent",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "increase(todo_app_notifications_sent_total[$__range])",
                    "legendFormat": "{{channel}} - {{status}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Notifications",
                    "show": True
                }
            ]
        })

        # Reminder Processing Panel
        panels.append({
            "id": 7,
            "title": "Reminders Processed",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "increase(todo_app_reminders_processed_total[$__range])",
                    "legendFormat": "{{reminder_type}} - {{status}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Reminders",
                    "show": True
                }
            ]
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def create_event_driven_architecture_dashboard(self) -> Dict[str, Any]:
        """
        Create a dashboard focused on event-driven architecture metrics
        """
        dashboard = self.dashboard_template.copy()
        dashboard["dashboard"]["title"] = "Todo App - Event Driven Architecture"

        panels = []

        # Event Processing Latency Panel
        panels.append({
            "id": 1,
            "title": "Event Processing Latency (p95)",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_event_processing_duration_seconds_bucket[$__interval])) by (le, event_type))",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Latency (seconds)",
                    "show": True
                }
            ]
        })

        # Event Processing Rate Panel
        panels.append({
            "id": 2,
            "title": "Events Processed Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_event_processing_duration_seconds_count[$__interval])",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Events/sec",
                    "show": True
                }
            ]
        })

        # Kafka/Redpanda Metrics Panel
        panels.append({
            "id": 3,
            "title": "Kafka/Redpanda Message Processing",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "kafka_topic_partition_current_offset",
                    "legendFormat": "{{topic}} - {{partition}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Messages",
                    "show": True
                }
            ]
        })

        # Dapr Component Health Panel
        panels.append({
            "id": 4,
            "title": "Dapr Component Health",
            "type": "stat",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "todo_app_dapr_component_health",
                    "legendFormat": "{{component_name}} ({{component_type}})",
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
                    }
                }
            }
        })

        # Recurring Task Generation Panel
        panels.append({
            "id": 5,
            "title": "Recurring Task Instances Generated",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "increase(todo_app_recurring_tasks_generated_total[$__range])",
                    "legendFormat": "{{frequency}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Instances",
                    "show": True
                }
            ]
        })

        # Notification Delivery Rates Panel
        panels.append({
            "id": 6,
            "title": "Notification Delivery Success Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "sum(increase(todo_app_notifications_sent_total{status=\"success\"}[$__range])) by (channel) / sum(increase(todo_app_notifications_sent_total[$__range])) by (channel)",
                    "legendFormat": "{{channel}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Success Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ]
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def create_performance_dashboard(self) -> Dict[str, Any]:
        """
        Create a dashboard focused on application performance metrics
        """
        dashboard = self.dashboard_template.copy()
        dashboard["dashboard"]["title"] = "Todo App - Performance"

        panels = []

        # Request Duration Heatmap Panel
        panels.append({
            "id": 1,
            "title": "Request Duration Heatmap",
            "type": "heatmap",
            "gridPos": {"h": 10, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "todo_app_request_duration_seconds_bucket",
                    "format": "time_series",
                    "refId": "A"
                }
            ],
            "yAxis": {
                "format": "s"
            }
        })

        # Database Connection Pool Panel
        panels.append({
            "id": 2,
            "title": "Database Connections",
            "type": "graph",
            "gridPos": {"h": 10, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "todo_app_database_connections",
                    "legendFormat": "{{pool}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Connections",
                    "show": True
                }
            ]
        })

        # Task Creation Performance Panel
        panels.append({
            "id": 3,
            "title": "Task Creation Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 10},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_task_creation_duration_seconds_bucket[$__interval])) by (le))",
                    "legendFormat": "p95",
                    "refId": "A"
                },
                {
                    "expr": "histogram_quantile(0.50, sum(rate(todo_app_task_creation_duration_seconds_bucket[$__interval])) by (le))",
                    "legendFormat": "p50",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Duration (seconds)",
                    "show": True
                }
            ]
        })

        # Task Query Performance Panel
        panels.append({
            "id": 4,
            "title": "Task Query Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 10},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(todo_app_task_query_duration_seconds_bucket[$__interval])) by (le))",
                    "legendFormat": "p95",
                    "refId": "A"
                },
                {
                    "expr": "histogram_quantile(0.50, sum(rate(todo_app_task_query_duration_seconds_bucket[$__interval])) by (le))",
                    "legendFormat": "p50",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Duration (seconds)",
                    "show": True
                }
            ]
        })

        # Dapr API Performance Panel
        panels.append({
            "id": 5,
            "title": "Dapr API Performance",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 18},
            "targets": [
                {
                    "expr": "histogram_quantile(0.95, sum(rate(dapr_api_method_completed_count[$__interval])) by (le, method))",
                    "legendFormat": "{{method}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Duration (seconds)",
                    "show": True
                }
            ]
        })

        # System Resources Panel
        panels.append({
            "id": 6,
            "title": "System Resources",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 18},
            "targets": [
                {
                    "expr": "process_resident_memory_bytes",
                    "legendFormat": "Memory Usage",
                    "refId": "A"
                },
                {
                    "expr": "rate(process_cpu_seconds_total[$__interval])",
                    "legendFormat": "CPU Usage",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Bytes / CPU Seconds",
                    "show": True
                }
            ]
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def create_user_engagement_dashboard(self) -> Dict[str, Any]:
        """
        Create a dashboard focused on user engagement metrics
        """
        dashboard = self.dashboard_template.copy()
        dashboard["dashboard"]["title"] = "Todo App - User Engagement"

        panels = []

        # Active Users Over Time Panel
        panels.append({
            "id": 1,
            "title": "Active Users Over Time",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "todo_app_active_users",
                    "legendFormat": "Active Users",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Users",
                    "show": True
                }
            ]
        })

        # Task Completion Rate Panel
        panels.append({
            "id": 2,
            "title": "Task Completion Rate",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "sum(increase(todo_app_tasks_total{status=\"completed\"}[$__range])) / sum(increase(todo_app_tasks_total[$__range]))",
                    "legendFormat": "Completion Rate",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ]
        })

        # Feature Usage Panel
        panels.append({
            "id": 3,
            "title": "Feature Usage (Tasks with Advanced Features)",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "increase(todo_app_tasks_with_due_date[$__range])",
                    "legendFormat": "With Due Date",
                    "refId": "A"
                },
                {
                    "expr": "increase(todo_app_tasks_with_priority[$__range])",
                    "legendFormat": "With Priority",
                    "refId": "B"
                },
                {
                    "expr": "increase(todo_app_recurring_tasks_created[$__range])",
                    "legendFormat": "Recurring Tasks",
                    "refId": "C"
                },
                {
                    "expr": "increase(todo_app_tasks_with_tags[$__range])",
                    "legendFormat": "With Tags",
                    "refId": "D"
                }
            ],
            "yAxes": [
                {
                    "label": "Features Used",
                    "show": True
                }
            ]
        })

        # Notification Engagement Panel
        panels.append({
            "id": 4,
            "title": "Notification Engagement",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "sum(increase(todo_app_notifications_opened[$__range])) / sum(increase(todo_app_notifications_sent_total[$__range]))",
                    "legendFormat": "Open Rate",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Engagement Rate",
                    "show": True,
                    "format": "percentunit"
                }
            ]
        })

        # User Retention Panel
        panels.append({
            "id": 5,
            "title": "User Activity Patterns",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "avg(todo_app_tasks_per_user)",
                    "legendFormat": "Average Tasks per User",
                    "refId": "A"
                },
                {
                    "expr": "avg(todo_app_active_days_per_user)",
                    "legendFormat": "Active Days per User",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Metrics",
                    "show": True
                }
            ]
        })

        # Peak Usage Times Panel
        panels.append({
            "id": 6,
            "title": "Peak Usage Times",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "sum by (hour) (increase(todo_app_requests_total[$__range]))",
                    "legendFormat": "Hour {{hour}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Requests",
                    "show": True
                }
            ]
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def create_alerting_dashboard(self) -> Dict[str, Any]:
        """
        Create a dashboard focused on system health and alerting
        """
        dashboard = self.dashboard_template.copy()
        dashboard["dashboard"]["title"] = "Todo App - Health & Alerts"

        panels = []

        # Error Rates Panel
        panels.append({
            "id": 1,
            "title": "Error Rates",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
            "targets": [
                {
                    "expr": "rate(todo_app_requests_total{status_code=~\"5..\"}[$__interval])",
                    "legendFormat": "Server Errors (5xx)",
                    "refId": "A"
                },
                {
                    "expr": "rate(todo_app_requests_total{status_code=~\"4..\"}[$__interval])",
                    "legendFormat": "Client Errors (4xx)",
                    "refId": "B"
                }
            ],
            "yAxes": [
                {
                    "label": "Errors/sec",
                    "show": True
                }
            ]
        })

        # Failed Notifications Panel
        panels.append({
            "id": 2,
            "title": "Failed Notifications",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
            "targets": [
                {
                    "expr": "increase(todo_app_notifications_sent_total{status=\"failed\"}[$__range])",
                    "legendFormat": "{{channel}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Failures",
                    "show": True
                }
            ]
        })

        # System Health Panel
        panels.append({
            "id": 3,
            "title": "System Health Status",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 0, "y": 8},
            "targets": [
                {
                    "expr": "up",
                    "legendFormat": "System Up",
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
                    }
                }
            }
        })

        # Dapr Component Health Panel
        panels.append({
            "id": 4,
            "title": "Dapr Component Health",
            "type": "stat",
            "gridPos": {"h": 8, "w": 6, "x": 6, "y": 8},
            "targets": [
                {
                    "expr": "avg(todo_app_dapr_component_health)",
                    "legendFormat": "Avg Health",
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

        # Database Connection Issues Panel
        panels.append({
            "id": 5,
            "title": "Database Connection Issues",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
            "targets": [
                {
                    "expr": "increase(todo_app_database_connection_failures[$__range])",
                    "legendFormat": "{{pool}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Connection Failures",
                    "show": True
                }
            ]
        })

        # Event Processing Failures Panel
        panels.append({
            "id": 6,
            "title": "Event Processing Failures",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16},
            "targets": [
                {
                    "expr": "increase(todo_app_event_processing_duration_seconds_count{status=\"failed\"}[$__range])",
                    "legendFormat": "{{event_type}}",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Failed Events",
                    "show": True
                }
            ]
        })

        # Task Overdue Alerts Panel
        panels.append({
            "id": 7,
            "title": "Task Overdue Alerts",
            "type": "graph",
            "gridPos": {"h": 8, "w": 12, "x": 12, "y": 16},
            "targets": [
                {
                    "expr": "increase(todo_app_reminders_processed_total{reminder_type=\"task_overdue\"}[$__range])",
                    "legendFormat": "Overdue Alerts",
                    "refId": "A"
                }
            ],
            "yAxes": [
                {
                    "label": "Alerts",
                    "show": True
                }
            ]
        })

        dashboard["dashboard"]["panels"] = panels
        return dashboard

    def get_all_dashboard_configs(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all dashboard configurations
        """
        return {
            "overview": self.create_overview_dashboard(),
            "event_driven": self.create_event_driven_architecture_dashboard(),
            "performance": self.create_performance_dashboard(),
            "user_engagement": self.create_user_engagement_dashboard(),
            "alerting": self.create_alerting_dashboard()
        }

    def export_dashboard_json(self, dashboard_name: str) -> str:
        """
        Export a specific dashboard as JSON
        """
        dashboards = self.get_all_dashboard_configs()

        if dashboard_name not in dashboards:
            raise ValueError(f"Unknown dashboard: {dashboard_name}")

        return json.dumps(dashboards[dashboard_name], indent=2)

    def import_dashboard_from_json(self, dashboard_json: str) -> Dict[str, Any]:
        """
        Import a dashboard from JSON
        """
        try:
            dashboard = json.loads(dashboard_json)
            return dashboard
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")


class GrafanaService:
    """
    Service class for interacting with Grafana API
    """

    def __init__(self, grafana_url: str, api_key: str):
        self.grafana_url = grafana_url
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.dashboard_builder = GrafanaDashboardBuilder()

    def create_dashboard(self, dashboard_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a dashboard in Grafana
        """
        import requests

        try:
            response = requests.post(
                f"{self.grafana_url}/api/dashboards/db",
                headers=self.headers,
                json=dashboard_config
            )

            if response.status_code == 200:
                result = response.json()
                logging.info(f"Dashboard created successfully: {result['title']}")
                return result
            else:
                error_msg = response.text
                logging.error(f"Failed to create dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to create dashboard: {error_msg}")

        except Exception as e:
            logging.error(f"Error creating dashboard: {e}")
            raise

    def update_dashboard(self, dashboard_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an existing dashboard in Grafana
        """
        import requests

        try:
            response = requests.put(
                f"{self.grafana_url}/api/dashboards/db",
                headers=self.headers,
                json=dashboard_config
            )

            if response.status_code == 200:
                result = response.json()
                logging.info(f"Dashboard updated successfully: {result['title']}")
                return result
            else:
                error_msg = response.text
                logging.error(f"Failed to update dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to update dashboard: {error_msg}")

        except Exception as e:
            logging.error(f"Error updating dashboard: {e}")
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
                logging.error(f"Failed to get dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to get dashboard: {error_msg}")

        except Exception as e:
            logging.error(f"Error getting dashboard: {e}")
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
                logging.info(f"Dashboard deleted successfully: {uid}")
                return True
            else:
                error_msg = response.text
                logging.error(f"Failed to delete dashboard: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to delete dashboard: {error_msg}")

        except Exception as e:
            logging.error(f"Error deleting dashboard: {e}")
            raise

    def create_all_default_dashboards(self) -> List[Dict[str, Any]]:
        """
        Create all default dashboards in Grafana
        """
        results = []
        dashboard_configs = self.dashboard_builder.get_all_dashboard_configs()

        for name, config in dashboard_configs.items():
            try:
                result = self.create_dashboard(config)
                results.append({
                    "dashboard_name": name,
                    "success": True,
                    "result": result
                })
            except Exception as e:
                logging.error(f"Failed to create dashboard {name}: {e}")
                results.append({
                    "dashboard_name": name,
                    "success": False,
                    "error": str(e)
                })

        return results

    def setup_grafana_datasource(self, datasource_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Setup a Prometheus datasource in Grafana
        """
        import requests

        try:
            response = requests.post(
                f"{self.grafana_url}/api/datasources",
                headers=self.headers,
                json=datasource_config
            )

            if response.status_code == 200:
                result = response.json()
                logging.info(f"Datasource created successfully: {result['name']}")
                return result
            else:
                error_msg = response.text
                logging.error(f"Failed to create datasource: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to create datasource: {error_msg}")

        except Exception as e:
            logging.error(f"Error creating datasource: {e}")
            raise

    def create_prometheus_datasource(self, prometheus_url: str = "http://prometheus:9090") -> Dict[str, Any]:
        """
        Create a Prometheus datasource with the appropriate configuration
        """
        datasource_config = {
            "name": "Prometheus",
            "type": "prometheus",
            "url": prometheus_url,
            "access": "proxy",
            "basicAuth": False,
            "isDefault": True,
            "jsonData": {
                "httpMethod": "POST",
                "manageAlerts": True,
                "prometheusType": "Prometheus",
                "prometheusVersion": "2.37.0"
            }
        }

        return self.setup_grafana_datasource(datasource_config)

    def create_alert_rule(self, alert_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an alert rule in Grafana
        """
        import requests

        try:
            response = requests.post(
                f"{self.grafana_url}/api/v1/provisioning/alert-rules",
                headers=self.headers,
                json=alert_config
            )

            if response.status_code == 202:  # 202 is accepted for alert rules
                result = response.json()
                logging.info(f"Alert rule created successfully: {result.get('title', 'Unknown')}")
                return result
            else:
                error_msg = response.text
                logging.error(f"Failed to create alert rule: {response.status_code} - {error_msg}")
                raise Exception(f"Failed to create alert rule: {error_msg}")

        except Exception as e:
            logging.error(f"Error creating alert rule: {e}")
            raise


# Default dashboard configurations
def get_default_grafana_dashboards() -> Dict[str, Dict[str, Any]]:
    """
    Get default dashboard configurations for the Todo App
    """
    builder = GrafanaDashboardBuilder()
    return builder.get_all_dashboard_configs()


def create_default_grafana_setup(grafana_url: str, api_key: str, prometheus_url: str = "http://prometheus:9090") -> Dict[str, Any]:
    """
    Create the complete default Grafana setup for the Todo App
    """
    grafana_service = GrafanaService(grafana_url, api_key)

    # Create Prometheus datasource
    try:
        datasource_result = grafana_service.create_prometheus_datasource(prometheus_url)
        datasource_created = True
    except Exception as e:
        logging.error(f"Failed to create Prometheus datasource: {e}")
        datasource_created = False
        datasource_result = {"error": str(e)}

    # Create all default dashboards
    try:
        dashboard_results = grafana_service.create_all_default_dashboards()
        dashboards_created = True
    except Exception as e:
        logging.error(f"Failed to create default dashboards: {e}")
        dashboards_created = False
        dashboard_results = [{"error": str(e)}]

    # Define some alert rules
    alert_rules = [
        {
            "title": "High Error Rate",
            "condition": "A",
            "data": [
                {
                    "refId": "A",
                    "relativeTimeRange": {
                        "from": 300,
                        "to": 0
                    },
                    "datasourceUid": "__expr__",
                    "model": {
                        "expression": "rate(todo_app_requests_total{status_code=~\"5..\"}[5m]) > 0.1",
                        "refId": "A",
                        "type": "math",
                        "conditions": [
                            {
                                "evaluator": {
                                    "params": [0.1],
                                    "type": "gt"
                                },
                                "operator": {
                                    "type": "and"
                                },
                                "query": {
                                    "params": ["A"]
                                },
                                "reducer": {
                                    "params": [],
                                    "type": "last"
                                },
                                "type": "query"
                            }
                        ]
                    }
                }
            ],
            "noDataState": "OK",
            "execErrState": "Alerting",
            "for": "5m",
            "annotations": {
                "summary": "High error rate detected"
            },
            "labels": {
                "severity": "critical"
            }
        }
    ]

    # Create alert rules (if possible with the current Grafana version)
    alert_results = []
    for alert_rule in alert_rules:
        try:
            result = grafana_service.create_alert_rule(alert_rule)
            alert_results.append({"success": True, "result": result})
        except Exception as e:
            logging.error(f"Failed to create alert rule: {e}")
            alert_results.append({"success": False, "error": str(e)})

    return {
        "datasource_setup": {
            "created": datasource_created,
            "result": datasource_result
        },
        "dashboards_created": {
            "success": dashboards_created,
            "results": dashboard_results
        },
        "alerts_created": alert_results,
        "timestamp": datetime.utcnow().isoformat()
    }


def export_dashboard_to_file(dashboard_name: str, output_path: str) -> bool:
    """
    Export a specific dashboard to a JSON file
    """
    try:
        builder = GrafanaDashboardBuilder()
        dashboard_json = builder.export_dashboard_json(dashboard_name)

        with open(output_path, 'w') as f:
            f.write(dashboard_json)

        logging.info(f"Dashboard exported to {output_path}")
        return True
    except Exception as e:
        logging.error(f"Error exporting dashboard: {e}")
        return False


def import_dashboard_from_file(file_path: str) -> Dict[str, Any]:
    """
    Import a dashboard from a JSON file
    """
    try:
        with open(file_path, 'r') as f:
            dashboard_json = f.read()

        builder = GrafanaDashboardBuilder()
        dashboard = builder.import_dashboard_from_json(dashboard_json)

        logging.info(f"Dashboard imported from {file_path}")
        return dashboard
    except Exception as e:
        logging.error(f"Error importing dashboard: {e}")
        raise


# Convenience functions for common dashboard operations
def create_todo_app_overview_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the overview dashboard for the Todo App
    """
    service = GrafanaService(grafana_url, api_key)
    dashboard_config = service.dashboard_builder.create_overview_dashboard()
    return service.create_dashboard(dashboard_config)


def create_event_driven_architecture_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the event-driven architecture dashboard for the Todo App
    """
    service = GrafanaService(grafana_url, api_key)
    dashboard_config = service.dashboard_builder.create_event_driven_architecture_dashboard()
    return service.create_dashboard(dashboard_config)


def create_performance_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the performance dashboard for the Todo App
    """
    service = GrafanaService(grafana_url, api_key)
    dashboard_config = service.dashboard_builder.create_performance_dashboard()
    return service.create_dashboard(dashboard_config)


def create_user_engagement_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the user engagement dashboard for the Todo App
    """
    service = GrafanaService(grafana_url, api_key)
    dashboard_config = service.dashboard_builder.create_user_engagement_dashboard()
    return service.create_dashboard(dashboard_config)


def create_health_alerting_dashboard(grafana_url: str, api_key: str) -> Dict[str, Any]:
    """
    Create the health and alerting dashboard for the Todo App
    """
    service = GrafanaService(grafana_url, api_key)
    dashboard_config = service.dashboard_builder.create_alerting_dashboard()
    return service.create_dashboard(dashboard_config)


# Default alert rules for the Todo App
DEFAULT_ALERT_RULES = [
    {
        "name": "High Error Rate",
        "query": "rate(todo_app_requests_total{status_code=~\"5..\"}[5m]) > 0.1",
        "message": "High error rate detected in Todo App",
        "labels": {"severity": "critical", "team": "backend"},
        "annotations": {"summary": "More than 10% of requests resulted in server errors over the last 5 minutes"}
    },
    {
        "name": "Slow Response Time",
        "query": "histogram_quantile(0.95, sum(rate(todo_app_request_duration_seconds_bucket[5m])) by (le)) > 1.0",
        "message": "95th percentile response time is too high",
        "labels": {"severity": "warning", "team": "performance"},
        "annotations": {"summary": "95th percentile response time exceeded 1 second"}
    },
    {
        "name": "Task Creation Spike",
        "query": "rate(todo_app_tasks_total[5m]) > 100",
        "message": "Unusual spike in task creation",
        "labels": {"severity": "info", "team": "product"},
        "annotations": {"summary": "More than 100 tasks created per minute - possible bulk import or anomaly"}
    }
]


def get_default_alert_rules() -> List[Dict[str, Any]]:
    """
    Get the default alert rules for the Todo App
    """
    return DEFAULT_ALERT_RULES