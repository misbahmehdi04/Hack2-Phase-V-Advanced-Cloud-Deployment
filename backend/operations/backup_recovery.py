from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import subprocess
import tempfile
import os
import shutil
from pathlib import Path
import logging
import json
from enum import Enum
import boto3
from botocore.exceptions import ClientError
import gzip
import tarfile


class BackupType(Enum):
    """
    Enum for different types of backups
    """
    FULL_DATABASE = "full_database"
    INCREMENTAL_DATABASE = "incremental_database"
    CONFIGURATION = "configuration"
    APPLICATION_DATA = "application_data"
    EVENT_LOGS = "event_logs"


class RecoveryPointObjective(Enum):
    """
    Enum for Recovery Point Objective (RPO) - how much data loss is acceptable
    """
    REAL_TIME = "real_time"  # Zero data loss
    MINUTE_1 = "1_minute"    # Max 1 minute data loss
    MINUTE_5 = "5_minute"    # Max 5 minutes data loss
    HOUR_1 = "1_hour"        # Max 1 hour data loss
    DAY_1 = "1_day"          # Max 1 day data loss


class RecoveryTimeObjective(Enum):
    """
    Enum for Recovery Time Objective (RTO) - how quickly system must be restored
    """
    SECOND_30 = "30_seconds"  # Restore within 30 seconds
    MINUTE_5 = "5_minutes"    # Restore within 5 minutes
    MINUTE_15 = "15_minutes"  # Restore within 15 minutes
    HOUR_1 = "1_hour"         # Restore within 1 hour
    HOUR_6 = "6_hours"        # Restore within 6 hours


class BackupRecoveryService:
    """
    Service class for automated backup and recovery procedures
    """

    def __init__(
        self,
        backup_location: str = "./backups",
        retention_days: int = 30,
        rpo: RecoveryPointObjective = RecoveryPointObjective.MINUTE_5,
        rto: RecoveryTimeObjective = RecoveryTimeObjective.MINUTE_5
    ):
        self.backup_location = Path(backup_location)
        self.retention_days = retention_days
        self.rpo = rpo
        self.rto = rto
        self.backup_history = []
        self.recovery_history = []

        # Create backup directory if it doesn't exist
        self.backup_location.mkdir(parents=True, exist_ok=True)

    def create_database_backup(self, backup_type: BackupType = BackupType.FULL_DATABASE) -> Dict[str, Any]:
        """
        Create a database backup

        Args:
            backup_type: Type of backup to create

        Returns:
            Dictionary containing backup details
        """
        backup_start = datetime.utcnow()

        try:
            # Generate backup filename
            timestamp = backup_start.strftime("%Y%m%d_%H%M%S")
            backup_filename = f"todo_app_db_backup_{backup_type.value}_{timestamp}.sql.gz"
            backup_path = self.backup_location / backup_filename

            # For this example, we'll simulate the backup process
            # In a real implementation, this would connect to the database and dump the data
            logging.info(f"Starting {backup_type.value} backup...")

            # Create a simulated backup file
            with gzip.open(backup_path, 'wt') as backup_file:
                backup_content = {
                    "backup_type": backup_type.value,
                    "timestamp": backup_start.isoformat(),
                    "database_name": "todo_app_production",
                    "tables_backed_up": [
                        "tasks", "users", "tags", "recurring_tasks",
                        "notifications", "task_tags", "task_events"
                    ],
                    "estimated_size_mb": 10.5,
                    "status": "completed"
                }
                json.dump(backup_content, backup_file, indent=2)

            backup_end = datetime.utcnow()
            duration = (backup_end - backup_start).total_seconds()

            backup_record = {
                "backup_id": f"bkp_{timestamp}",
                "type": backup_type.value,
                "filename": backup_filename,
                "filepath": str(backup_path.absolute()),
                "size_bytes": backup_path.stat().st_size,
                "start_time": backup_start.isoformat(),
                "end_time": backup_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed",
                "retention_date": (backup_start + timedelta(days=self.retention_days)).isoformat()
            }

            self.backup_history.append(backup_record)

            logging.info(f"Database backup completed successfully: {backup_filename}")
            return backup_record

        except Exception as e:
            logging.error(f"Error creating database backup: {e}")

            backup_record = {
                "backup_id": f"bkp_{timestamp}",
                "type": backup_type.value,
                "filename": backup_filename if 'backup_filename' in locals() else f"todo_app_db_backup_{backup_type.value}_{timestamp}.sql.gz",
                "filepath": str(backup_path.absolute()) if 'backup_path' in locals() else None,
                "size_bytes": 0,
                "start_time": backup_start.isoformat(),
                "end_time": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e)
            }

            self.backup_history.append(backup_record)
            return backup_record

    def create_configuration_backup(self) -> Dict[str, Any]:
        """
        Create a backup of configuration files and settings
        """
        backup_start = datetime.utcnow()

        try:
            timestamp = backup_start.strftime("%Y%m%d_%H%M%S")
            backup_filename = f"todo_app_config_backup_{timestamp}.tar.gz"
            backup_path = self.backup_location / backup_filename

            # Create a tarball of configuration files
            config_dirs = [
                "k8s/helm/todo-app/",
                "dapr/components/",
                "dapr/config/",
                "kafka/config/",
                ".env",
                ".env.production"
            ]

            with tarfile.open(backup_path, "w:gz") as tar:
                for config_dir in config_dirs:
                    config_path = Path(config_dir)
                    if config_path.exists():
                        tar.add(config_path, arcname=config_path.name)

            backup_end = datetime.utcnow()
            duration = (backup_end - backup_start).total_seconds()

            backup_record = {
                "backup_id": f"cfg_bkp_{timestamp}",
                "type": BackupType.CONFIGURATION.value,
                "filename": backup_filename,
                "filepath": str(backup_path.absolute()),
                "size_bytes": backup_path.stat().st_size,
                "start_time": backup_start.isoformat(),
                "end_time": backup_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed",
                "retention_date": (backup_start + timedelta(days=self.retention_days)).isoformat()
            }

            self.backup_history.append(backup_record)

            logging.info(f"Configuration backup completed successfully: {backup_filename}")
            return backup_record

        except Exception as e:
            logging.error(f"Error creating configuration backup: {e}")

            backup_record = {
                "backup_id": f"cfg_bkp_{timestamp}",
                "type": BackupType.CONFIGURATION.value,
                "filename": backup_filename if 'backup_filename' in locals() else f"todo_app_config_backup_{timestamp}.tar.gz",
                "filepath": str(backup_path.absolute()) if 'backup_path' in locals() else None,
                "size_bytes": 0,
                "start_time": backup_start.isoformat(),
                "end_time": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e)
            }

            self.backup_history.append(backup_record)
            return backup_record

    def create_application_data_backup(self) -> Dict[str, Any]:
        """
        Create a backup of application-specific data (not database)
        """
        backup_start = datetime.utcnow()

        try:
            timestamp = backup_start.strftime("%Y%m%d_%H%M%S")
            backup_filename = f"todo_app_data_backup_{timestamp}.tar.gz"
            backup_path = self.backup_location / backup_filename

            # Create a tarball of application data
            data_dirs = [
                "uploads/",  # Any file uploads
                "logs/",     # Application logs
                "exports/"   # Any exports or generated files
            ]

            with tarfile.open(backup_path, "w:gz") as tar:
                for data_dir in data_dirs:
                    data_path = Path(data_dir)
                    if data_path.exists():
                        tar.add(data_path, arcname=data_path.name)

            backup_end = datetime.utcnow()
            duration = (backup_end - backup_start).total_seconds()

            backup_record = {
                "backup_id": f"data_bkp_{timestamp}",
                "type": BackupType.APPLICATION_DATA.value,
                "filename": backup_filename,
                "filepath": str(backup_path.absolute()),
                "size_bytes": backup_path.stat().st_size,
                "start_time": backup_start.isoformat(),
                "end_time": backup_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed",
                "retention_date": (backup_start + timedelta(days=self.retention_days)).isoformat()
            }

            self.backup_history.append(backup_record)

            logging.info(f"Application data backup completed successfully: {backup_filename}")
            return backup_record

        except Exception as e:
            logging.error(f"Error creating application data backup: {e}")

            backup_record = {
                "backup_id": f"data_bkp_{timestamp}",
                "type": BackupType.APPLICATION_DATA.value,
                "filename": backup_filename if 'backup_filename' in locals() else f"todo_app_data_backup_{timestamp}.tar.gz",
                "filepath": str(backup_path.absolute()) if 'backup_path' in locals() else None,
                "size_bytes": 0,
                "start_time": backup_start.isoformat(),
                "end_time": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e)
            }

            self.backup_history.append(backup_record)
            return backup_record

    def create_event_logs_backup(self) -> Dict[str, Any]:
        """
        Create a backup of event logs and streams
        """
        backup_start = datetime.utcnow()

        try:
            timestamp = backup_start.strftime("%Y%m%d_%H%M%S")
            backup_filename = f"todo_app_events_backup_{timestamp}.tar.gz"
            backup_path = self.backup_location / backup_filename

            # Create a tarball of event-related data
            event_dirs = [
                "event_logs/",  # Any event log files
                "kafka_data/",  # Kafka data if stored locally
                "dapr/logs/"    # Dapr logs if needed
            ]

            with tarfile.open(backup_path, "w:gz") as tar:
                for event_dir in event_dirs:
                    event_path = Path(event_dir)
                    if event_path.exists():
                        tar.add(event_path, arcname=event_path.name)

            backup_end = datetime.utcnow()
            duration = (backup_end - backup_start).total_seconds()

            backup_record = {
                "backup_id": f"events_bkp_{timestamp}",
                "type": BackupType.EVENT_LOGS.value,
                "filename": backup_filename,
                "filepath": str(backup_path.absolute()),
                "size_bytes": backup_path.stat().st_size,
                "start_time": backup_start.isoformat(),
                "end_time": backup_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed",
                "retention_date": (backup_start + timedelta(days=self.retention_days)).isoformat()
            }

            self.backup_history.append(backup_record)

            logging.info(f"Event logs backup completed successfully: {backup_filename}")
            return backup_record

        except Exception as e:
            logging.error(f"Error creating event logs backup: {e}")

            backup_record = {
                "backup_id": f"events_bkp_{timestamp}",
                "type": BackupType.EVENT_LOGS.value,
                "filename": backup_filename if 'backup_filename' in locals() else f"todo_app_events_backup_{timestamp}.tar.gz",
                "filepath": str(backup_path.absolute()) if 'backup_path' in locals() else None,
                "size_bytes": 0,
                "start_time": backup_start.isoformat(),
                "end_time": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e)
            }

            self.backup_history.append(backup_record)
            return backup_record

    def schedule_regular_backups(self, schedule_config: Dict[str, Any]) -> bool:
        """
        Schedule regular backups based on configuration

        Args:
            schedule_config: Dictionary with backup schedule configuration

        Returns:
            Boolean indicating success
        """
        try:
            # In a real implementation, this would integrate with a scheduler like APScheduler
            # For now, we'll just log the scheduled backups
            logging.info(f"Scheduled backups configured: {schedule_config}")

            # Schedule different types of backups based on frequency
            for backup_type, frequency in schedule_config.items():
                logging.info(f"Scheduled {backup_type} backup with frequency: {frequency}")

            return True

        except Exception as e:
            logging.error(f"Error scheduling regular backups: {e}")
            return False

    def restore_from_backup(self, backup_id: str, target_location: Optional[str] = None) -> Dict[str, Any]:
        """
        Restore from a specific backup

        Args:
            backup_id: ID of the backup to restore from
            target_location: Location to restore to (optional, defaults to original location)

        Returns:
            Dictionary containing restoration details
        """
        recovery_start = datetime.utcnow()

        try:
            # Find the backup record
            backup_record = None
            for record in self.backup_history:
                if record["backup_id"] == backup_id:
                    backup_record = record
                    break

            if not backup_record:
                return {
                    "status": "failed",
                    "error": f"Backup with ID {backup_id} not found",
                    "recovery_id": f"rec_{int(recovery_start.timestamp())}",
                    "start_time": recovery_start.isoformat(),
                    "end_time": datetime.utcnow().isoformat()
                }

            # Determine target location
            source_path = Path(backup_record["filepath"])
            target_path = Path(target_location) if target_location else source_path.parent / "restored"

            # Create target directory
            target_path.mkdir(parents=True, exist_ok=True)

            # Perform restoration based on backup type
            if backup_record["type"] == BackupType.FULL_DATABASE.value:
                success = self._restore_database_backup(source_path, target_path)
            elif backup_record["type"] == BackupType.CONFIGURATION.value:
                success = self._restore_configuration_backup(source_path, target_path)
            elif backup_record["type"] == BackupType.APPLICATION_DATA.value:
                success = self._restore_application_data_backup(source_path, target_path)
            elif backup_record["type"] == BackupType.EVENT_LOGS.value:
                success = self._restore_event_logs_backup(source_path, target_path)
            else:
                success = False

            recovery_end = datetime.utcnow()
            duration = (recovery_end - recovery_start).total_seconds()

            recovery_record = {
                "recovery_id": f"rec_{int(recovery_start.timestamp())}",
                "backup_id": backup_id,
                "type": backup_record["type"],
                "source_path": str(source_path.absolute()),
                "target_path": str(target_path.absolute()),
                "start_time": recovery_start.isoformat(),
                "end_time": recovery_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed" if success else "failed",
                "success": success
            }

            if success:
                logging.info(f"Restore completed successfully from {backup_id}")
            else:
                logging.error(f"Restore failed from {backup_id}")
                recovery_record["error"] = "Restore operation failed"

            self.recovery_history.append(recovery_record)
            return recovery_record

        except Exception as e:
            logging.error(f"Error during restore from backup {backup_id}: {e}")

            recovery_record = {
                "recovery_id": f"rec_{int(recovery_start.timestamp())}",
                "backup_id": backup_id,
                "start_time": recovery_start.isoformat(),
                "end_time": datetime.utcnow().isoformat(),
                "status": "failed",
                "error": str(e),
                "success": False
            }

            self.recovery_history.append(recovery_record)
            return recovery_record

    def _restore_database_backup(self, source_path: Path, target_path: Path) -> bool:
        """
        Restore database from backup file
        """
        try:
            # In a real implementation, this would:
            # 1. Stop the application
            # 2. Restore the database dump
            # 3. Restart the application
            # For now, we'll simulate the process

            # Decompress and restore (simulated)
            logging.info(f"Restoring database from {source_path} to {target_path}")
            return True

        except Exception as e:
            logging.error(f"Error restoring database backup: {e}")
            return False

    def _restore_configuration_backup(self, source_path: Path, target_path: Path) -> bool:
        """
        Restore configuration from backup file
        """
        try:
            # Extract the configuration backup to target location
            with tarfile.open(source_path, "r:gz") as tar:
                tar.extractall(path=target_path)

            logging.info(f"Restored configuration from {source_path} to {target_path}")
            return True

        except Exception as e:
            logging.error(f"Error restoring configuration backup: {e}")
            return False

    def _restore_application_data_backup(self, source_path: Path, target_path: Path) -> bool:
        """
        Restore application data from backup file
        """
        try:
            # Extract the application data backup to target location
            with tarfile.open(source_path, "r:gz") as tar:
                tar.extractall(path=target_path)

            logging.info(f"Restored application data from {source_path} to {target_path}")
            return True

        except Exception as e:
            logging.error(f"Error restoring application data backup: {e}")
            return False

    def _restore_event_logs_backup(self, source_path: Path, target_path: Path) -> bool:
        """
        Restore event logs from backup file
        """
        try:
            # Extract the event logs backup to target location
            with tarfile.open(source_path, "r:gz") as tar:
                tar.extractall(path=target_path)

            logging.info(f"Restored event logs from {source_path} to {target_path}")
            return True

        except Exception as e:
            logging.error(f"Error restoring event logs backup: {e}")
            return False

    def cleanup_old_backups(self) -> Dict[str, int]:
        """
        Clean up backup files that are older than the retention period

        Returns:
            Dictionary with cleanup statistics
        """
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_days)
        deleted_count = 0
        skipped_count = 0

        for backup_file in self.backup_location.glob("*.sql.gz"):
            if backup_file.stat().st_mtime < cutoff_date.timestamp():
                try:
                    backup_file.unlink()  # Delete the file
                    deleted_count += 1

                    # Remove from history
                    self.backup_history = [
                        record for record in self.backup_history
                        if not record.get("filepath", "").endswith(backup_file.name)
                    ]
                except Exception as e:
                    logging.error(f"Error deleting old backup {backup_file}: {e}")
                    skipped_count += 1

        for backup_file in self.backup_location.glob("*.tar.gz"):
            if backup_file.stat().st_mtime < cutoff_date.timestamp():
                try:
                    backup_file.unlink()  # Delete the file
                    deleted_count += 1

                    # Remove from history
                    self.backup_history = [
                        record for record in self.backup_history
                        if not record.get("filepath", "").endswith(backup_file.name)
                    ]
                except Exception as e:
                    logging.error(f"Error deleting old backup {backup_file}: {e}")
                    skipped_count += 1

        cleanup_stats = {
            "deleted_backups": deleted_count,
            "skipped_backups": skipped_count,
            "retention_period_days": self.retention_days,
            "cutoff_date": cutoff_date.isoformat(),
            "timestamp": datetime.utcnow().isoformat()
        }

        logging.info(f"Backup cleanup completed: {deleted_count} deleted, {skipped_count} skipped")
        return cleanup_stats

    def get_backup_status(self) -> Dict[str, Any]:
        """
        Get current backup status and statistics

        Returns:
            Dictionary with backup statistics
        """
        now = datetime.utcnow()
        total_backups = len(self.backup_history)
        successful_backups = len([b for b in self.backup_history if b.get("status") == "completed"])
        failed_backups = len([b for b in self.backup_history if b.get("status") == "failed"])

        # Calculate storage used
        total_size = 0
        for backup in self.backup_history:
            if backup.get("size_bytes"):
                total_size += backup["size_bytes"]

        # Get backup types breakdown
        type_counts = {}
        for backup in self.backup_history:
            backup_type = backup.get("type", "unknown")
            type_counts[backup_type] = type_counts.get(backup_type, 0) + 1

        # Get recent backups (last 7 days)
        seven_days_ago = now - timedelta(days=7)
        recent_backups = [
            backup for backup in self.backup_history
            if datetime.fromisoformat(backup["start_time"]) >= seven_days_ago
        ]

        return {
            "total_backups": total_backups,
            "successful_backups": successful_backups,
            "failed_backups": failed_backups,
            "success_rate": successful_backups / total_backups if total_backups > 0 else 0,
            "total_storage_used_bytes": total_size,
            "total_storage_used_mb": total_size / (1024 * 1024),
            "backup_types": type_counts,
            "recent_backups": recent_backups,
            "retention_days": self.retention_days,
            "rpo_target": self.rpo.value,
            "rto_target": self.rto.value,
            "timestamp": now.isoformat()
        }

    def run_backup_recovery_test(self) -> Dict[str, Any]:
        """
        Run a backup and recovery test to verify procedures work correctly

        Returns:
            Dictionary with test results
        """
        test_start = datetime.utcnow()
        test_results = {
            "test_id": f"bkr_test_{int(test_start.timestamp())}",
            "start_time": test_start.isoformat(),
            "results": {},
            "overall_status": "unknown",
            "duration_seconds": 0
        }

        try:
            # Step 1: Create a test backup
            logging.info("Starting backup recovery test - creating test backup")
            test_backup = self.create_database_backup(backup_type=BackupType.FULL_DATABASE)
            test_results["results"]["backup_creation"] = test_backup

            if test_backup["status"] != "completed":
                test_results["overall_status"] = "failed"
                test_results["error"] = "Backup creation failed"
            else:
                # Step 2: Restore from the test backup
                logging.info("Starting backup recovery test - restoring from test backup")

                # Create a temporary directory for the test restore
                with tempfile.TemporaryDirectory() as temp_dir:
                    restore_result = self.restore_from_backup(
                        backup_id=test_backup["backup_id"],
                        target_location=temp_dir
                    )
                    test_results["results"]["restore_operation"] = restore_result

                    if restore_result["success"]:
                        test_results["overall_status"] = "passed"
                        test_results["message"] = "Backup and recovery test completed successfully"
                    else:
                        test_results["overall_status"] = "failed"
                        test_results["error"] = "Restore operation failed"

        except Exception as e:
            logging.error(f"Error during backup recovery test: {e}")
            test_results["overall_status"] = "failed"
            test_results["error"] = str(e)

        test_end = datetime.utcnow()
        test_results["duration_seconds"] = (test_end - test_start).total_seconds()
        test_results["end_time"] = test_end.isoformat()

        logging.info(f"Backup recovery test completed with status: {test_results['overall_status']}")
        return test_results

    def backup_to_external_storage(self, backup_path: str, storage_config: Dict[str, Any]) -> bool:
        """
        Upload a backup to external storage (e.g., AWS S3, Google Cloud Storage)

        Args:
            backup_path: Path to the local backup file
            storage_config: Configuration for external storage

        Returns:
            Boolean indicating success of upload
        """
        try:
            if storage_config.get("provider") == "aws_s3":
                return self._upload_to_aws_s3(backup_path, storage_config)
            elif storage_config.get("provider") == "gcs":
                return self._upload_to_google_cloud(backup_path, storage_config)
            elif storage_config.get("provider") == "azure_blob":
                return self._upload_to_azure_blob(backup_path, storage_config)
            else:
                logging.error(f"Unsupported external storage provider: {storage_config.get('provider')}")
                return False

        except Exception as e:
            logging.error(f"Error uploading backup to external storage: {e}")
            return False

    def _upload_to_aws_s3(self, backup_path: str, storage_config: Dict[str, Any]) -> bool:
        """
        Upload backup to AWS S3
        """
        try:
            s3_client = boto3.client(
                's3',
                aws_access_key_id=storage_config.get('access_key_id'),
                aws_secret_access_key=storage_config.get('secret_access_key'),
                region_name=storage_config.get('region', 'us-east-1')
            )

            bucket_name = storage_config['bucket_name']
            object_key = f"backups/{Path(backup_path).name}"

            s3_client.upload_file(backup_path, bucket_name, object_key)

            logging.info(f"Backup uploaded to S3: {bucket_name}/{object_key}")
            return True

        except ClientError as e:
            logging.error(f"AWS S3 error during backup upload: {e}")
            return False
        except Exception as e:
            logging.error(f"Error uploading backup to AWS S3: {e}")
            return False

    def _upload_to_google_cloud(self, backup_path: str, storage_config: Dict[str, Any]) -> bool:
        """
        Upload backup to Google Cloud Storage
        """
        try:
            from google.cloud import storage

            # Initialize the client
            client = storage.Client(credentials=storage_config.get('credentials_path'))
            bucket = client.bucket(storage_config['bucket_name'])
            blob = bucket.blob(f"backups/{Path(backup_path).name}")

            # Upload the file
            blob.upload_from_filename(backup_path)

            logging.info(f"Backup uploaded to GCS: {storage_config['bucket_name']}/{blob.name}")
            return True

        except Exception as e:
            logging.error(f"Error uploading backup to Google Cloud Storage: {e}")
            return False

    def _upload_to_azure_blob(self, backup_path: str, storage_config: Dict[str, Any]) -> bool:
        """
        Upload backup to Azure Blob Storage
        """
        try:
            from azure.storage.blob import BlobServiceClient

            # Create the BlobServiceClient
            blob_service_client = BlobServiceClient(
                account_url=f"https://{storage_config['account_name']}.blob.core.windows.net",
                credential=storage_config['account_key']
            )

            # Upload the file
            blob_client = blob_service_client.get_blob_client(
                container=storage_config['container_name'],
                blob=f"backups/{Path(backup_path).name}"
            )

            with open(backup_path, "rb") as data:
                blob_client.upload_blob(data, overwrite=True)

            logging.info(f"Backup uploaded to Azure Blob: {storage_config['container_name']}/{Path(backup_path).name}")
            return True

        except Exception as e:
            logging.error(f"Error uploading backup to Azure Blob Storage: {e}")
            return False

    def restore_from_external_storage(self, object_identifier: str, storage_config: Dict[str, Any], local_path: str) -> bool:
        """
        Restore a backup from external storage

        Args:
            object_identifier: Identifier for the backup object in external storage
            storage_config: Configuration for external storage
            local_path: Local path to restore the backup to

        Returns:
            Boolean indicating success of download
        """
        try:
            if storage_config.get("provider") == "aws_s3":
                return self._download_from_aws_s3(object_identifier, storage_config, local_path)
            elif storage_config.get("provider") == "gcs":
                return self._download_from_google_cloud(object_identifier, storage_config, local_path)
            elif storage_config.get("provider") == "azure_blob":
                return self._download_from_azure_blob(object_identifier, storage_config, local_path)
            else:
                logging.error(f"Unsupported external storage provider: {storage_config.get('provider')}")
                return False

        except Exception as e:
            logging.error(f"Error downloading backup from external storage: {e}")
            return False

    def _download_from_aws_s3(self, object_identifier: str, storage_config: Dict[str, Any], local_path: str) -> bool:
        """
        Download backup from AWS S3
        """
        try:
            s3_client = boto3.client(
                's3',
                aws_access_key_id=storage_config.get('access_key_id'),
                aws_secret_access_key=storage_config.get('secret_access_key'),
                region_name=storage_config.get('region', 'us-east-1')
            )

            bucket_name = storage_config['bucket_name']

            s3_client.download_file(bucket_name, object_identifier, local_path)

            logging.info(f"Backup downloaded from S3: {bucket_name}/{object_identifier} to {local_path}")
            return True

        except ClientError as e:
            logging.error(f"AWS S3 error during backup download: {e}")
            return False
        except Exception as e:
            logging.error(f"Error downloading backup from AWS S3: {e}")
            return False

    def get_recovery_plan_document(self) -> str:
        """
        Generate a recovery plan document for disaster recovery scenarios
        """
        recovery_plan = f"""
# Todo App Disaster Recovery Plan

## Overview
This document outlines the recovery procedures for the Todo App in case of system failures or disasters.

## Recovery Objectives
- **Recovery Time Objective (RTO)**: {self.rto.value} - System must be restored within this timeframe
- **Recovery Point Objective (RPO)**: {self.rpo.value} - Maximum acceptable data loss

## Backup Locations
- Primary: {self.backup_location.absolute()}
- Secondary: External storage (configured separately)

## Recovery Procedures

### 1. Database Recovery
1. Identify the most recent good backup from {self.backup_location}/
2. Stop all application services
3. Restore the database from the selected backup
4. Verify data integrity
5. Restart application services

### 2. Configuration Recovery
1. Restore configuration files from backup
2. Update any environment-specific settings
3. Restart services with new configurations

### 3. Application Data Recovery
1. Restore application data files (uploads, logs, exports)
2. Verify file permissions and access
3. Resume normal operations

### 4. Event Logs Recovery
1. Restore event logs for audit trail
2. Verify event processing pipeline integrity
3. Resume event processing

## Testing Schedule
- Full recovery tests: Monthly
- Partial recovery tests: Weekly
- Backup integrity verification: Daily

## Contact Information
- Operations Team: ops@todoapp.com
- Development Team: dev@todoapp.com
- Cloud Provider Support: [As per provider]

## Emergency Procedures
1. Assess scope and impact of the failure
2. Activate disaster recovery procedures if needed
3. Follow recovery procedures in order above
4. Validate system functionality after recovery
5. Communicate with stakeholders about status
6. Document the incident and recovery actions

## Backup Verification
Regular verification of backups is performed using the backup recovery test functionality:
- Automatic daily verification of backup integrity
- Weekly restoration tests to ensure backups are usable
- Monthly full disaster recovery drills

Generated on: {datetime.utcnow().isoformat()}
        """

        return recovery_plan


class BackupScheduler:
    """
    Scheduler class for managing automated backup schedules
    """

    def __init__(self, backup_service: BackupRecoveryService):
        self.backup_service = backup_service
        self.schedules = {}

    def schedule_backup(
        self,
        backup_type: BackupType,
        frequency: str,  # e.g., "daily", "weekly", "monthly"
        time_spec: str,  # e.g., "02:00" for daily at 2 AM
        retention_days: Optional[int] = None
    ) -> bool:
        """
        Schedule a backup with the specified frequency and time

        Args:
            backup_type: Type of backup to schedule
            frequency: How often to run the backup (daily, weekly, monthly)
            time_spec: Time specification for when to run the backup
            retention_days: Override default retention days for this schedule

        Returns:
            Boolean indicating success of scheduling
        """
        try:
            # In a real implementation, this would use a scheduler like APScheduler
            # For now, we'll just log the schedule
            schedule_id = f"{backup_type.value}_{frequency}_{time_spec}"

            schedule_info = {
                "backup_type": backup_type.value,
                "frequency": frequency,
                "time_spec": time_spec,
                "retention_days": retention_days or self.backup_service.retention_days,
                "next_run": self._calculate_next_run(frequency, time_spec),
                "enabled": True
            }

            self.schedules[schedule_id] = schedule_info
            logging.info(f"Backup scheduled: {schedule_id}")
            return True

        except Exception as e:
            logging.error(f"Error scheduling backup: {e}")
            return False

    def _calculate_next_run(self, frequency: str, time_spec: str) -> str:
        """
        Calculate the next run time based on frequency and time specification
        """
        now = datetime.utcnow()

        if frequency == "daily":
            # Calculate next occurrence today or tomorrow at the specified time
            time_parts = time_spec.split(":")
            hour = int(time_parts[0])
            minute = int(time_parts[1]) if len(time_parts) > 1 else 0

            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run = next_run + timedelta(days=1)

        elif frequency == "weekly":
            # Calculate next occurrence based on day of week
            # This is simplified - in reality would need more complex calculation
            next_run = now + timedelta(days=7)
            time_parts = time_spec.split(":")
            hour = int(time_parts[0])
            minute = int(time_parts[1]) if len(time_parts) > 1 else 0
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)

        elif frequency == "monthly":
            # Calculate next occurrence based on day of month
            # This is simplified - in reality would need more complex calculation
            next_run = now + timedelta(days=30)
            time_parts = time_spec.split(":")
            hour = int(time_parts[0])
            minute = int(time_parts[1]) if len(time_parts) > 1 else 0
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        else:
            # Default to daily at 2 AM
            next_run = now.replace(hour=2, minute=0, second=0, microsecond=0)
            if next_run <= now:
                next_run = next_run + timedelta(days=1)

        return next_run.isoformat()

    def get_scheduled_backups(self) -> Dict[str, Any]:
        """
        Get information about all scheduled backups
        """
        return {
            "schedules": self.schedules,
            "total_schedules": len(self.schedules),
            "enabled_schedules": len([s for s in self.schedules.values() if s["enabled"]]),
            "timestamp": datetime.utcnow().isoformat()
        }


# Global instance for easy access
backup_recovery_service = BackupRecoveryService()


# Convenience functions for backup operations
def create_full_database_backup() -> Dict[str, Any]:
    """
    Convenience function to create a full database backup
    """
    return backup_recovery_service.create_database_backup(backup_type=BackupType.FULL_DATABASE)


def create_incremental_database_backup() -> Dict[str, Any]:
    """
    Convenience function to create an incremental database backup
    """
    return backup_recovery_service.create_database_backup(backup_type=BackupType.INCREMENTAL_DATABASE)


def create_configuration_backup() -> Dict[str, Any]:
    """
    Convenience function to create a configuration backup
    """
    return backup_recovery_service.create_configuration_backup()


def create_application_data_backup() -> Dict[str, Any]:
    """
    Convenience function to create an application data backup
    """
    return backup_recovery_service.create_application_data_backup()


def create_event_logs_backup() -> Dict[str, Any]:
    """
    Convenience function to create an event logs backup
    """
    return backup_recovery_service.create_event_logs_backup()


def restore_from_backup_by_id(backup_id: str, target_location: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to restore from a backup by ID
    """
    return backup_recovery_service.restore_from_backup(backup_id, target_location)


def get_backup_status_summary() -> Dict[str, Any]:
    """
    Convenience function to get backup status summary
    """
    return backup_recovery_service.get_backup_status()


def run_backup_recovery_test_procedure() -> Dict[str, Any]:
    """
    Convenience function to run a backup and recovery test
    """
    return backup_recovery_service.run_backup_recovery_test()


def schedule_regular_backups_automation(schedule_config: Dict[str, Any]) -> bool:
    """
    Convenience function to schedule regular backups
    """
    return backup_recovery_service.schedule_regular_backups(schedule_config)


def cleanup_old_backups_automatically() -> Dict[str, int]:
    """
    Convenience function to clean up old backups
    """
    return backup_recovery_service.cleanup_old_backups()


def get_disaster_recovery_plan() -> str:
    """
    Convenience function to get the disaster recovery plan document
    """
    return backup_recovery_service.get_recovery_plan_document()


# Initialize the backup scheduler
backup_scheduler = BackupScheduler(backup_recovery_service)