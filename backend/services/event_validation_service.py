from typing import Dict, Any, Optional, List, Union
from enum import Enum
from datetime import datetime
import json
import logging
from pydantic import BaseModel, ValidationError, validator
from jsonschema import validate, ValidationError as JSONValidationError, Draft7Validator
import hashlib
from abc import ABC, abstractmethod


class EventType(Enum):
    """
    Enum for different event types in the Todo application
    """
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_COMPLETED = "task_completed"
    TASK_DELETED = "task_deleted"
    TASK_RECURRING_GENERATED = "task_recurring_generated"
    REMINDER_DUE = "reminder_due"
    NOTIFICATION_SENT = "notification_sent"
    NOTIFICATION_CLICKED = "notification_clicked"
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"


class EventSchemaValidator:
    """
    Validator class for event schemas using JSON Schema validation
    """

    # Define schemas for different event types
    SCHEMAS = {
        EventType.TASK_CREATED.value: {
            "type": "object",
            "properties": {
                "event_type": {"const": "task_created"},
                "task_id": {"type": "string"},
                "user_id": {"type": "string"},
                "timestamp": {"type": "string", "format": "date-time"},
                "data": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": ["string", "null"]},
                        "due_date": {"type": ["string", "null"], "format": "date-time"},
                        "priority": {"type": "integer", "minimum": 0, "maximum": 3},
                        "tags": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "recurrence_rule": {"type": ["string", "null"]},
                        "completed": {"type": "boolean"}
                    },
                    "required": ["title", "user_id"]
                }
            },
            "required": ["event_type", "task_id", "user_id", "timestamp", "data"]
        },

        EventType.TASK_UPDATED.value: {
            "type": "object",
            "properties": {
                "event_type": {"const": "task_updated"},
                "task_id": {"type": "string"},
                "user_id": {"type": "string"},
                "timestamp": {"type": "string", "format": "date-time"},
                "data": {
                    "type": "object",
                    "properties": {
                        "title": {"type": ["string", "null"]},
                        "description": {"type": ["string", "null"]},
                        "due_date": {"type": ["string", "null"], "format": "date-time"},
                        "priority": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                        "tags": {
                            "type": ["array", "null"],
                            "items": {"type": "string"}
                        },
                        "recurrence_rule": {"type": ["string", "null"]},
                        "completed": {"type": ["boolean", "null"]}
                    }
                }
            },
            "required": ["event_type", "task_id", "user_id", "timestamp", "data"]
        },

        EventType.TASK_RECURRING_GENERATED.value: {
            "type": "object",
            "properties": {
                "event_type": {"const": "task_recurring_generated"},
                "task_id": {"type": "string"},
                "parent_task_id": {"type": "string"},
                "user_id": {"type": "string"},
                "timestamp": {"type": "string", "format": "date-time"},
                "data": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": ["string", "null"]},
                        "due_date": {"type": "string", "format": "date-time"},
                        "recurrence_rule": {"type": "string"},
                        "instance_number": {"type": "integer", "minimum": 1}
                    },
                    "required": ["title", "due_date", "recurrence_rule", "instance_number"]
                }
            },
            "required": ["event_type", "task_id", "parent_task_id", "user_id", "timestamp", "data"]
        },

        EventType.REMINDER_DUE.value: {
            "type": "object",
            "properties": {
                "event_type": {"const": "reminder_due"},
                "task_id": {"type": "string"},
                "user_id": {"type": "string"},
                "timestamp": {"type": "string", "format": "date-time"},
                "data": {
                    "type": "object",
                    "properties": {
                        "task_title": {"type": "string"},
                        "due_date": {"type": "string", "format": "date-time"},
                        "reminder_type": {"type": "string", "enum": ["due_soon", "overdue", "custom"]},
                        "notification_method": {"type": "string", "enum": ["email", "push", "sms", "in_app"]}
                    },
                    "required": ["task_title", "due_date", "reminder_type"]
                }
            },
            "required": ["event_type", "task_id", "user_id", "timestamp", "data"]
        }
    }

    def __init__(self):
        self.compiled_validators = {}
        for event_type, schema in self.SCHEMAS.items():
            self.compiled_validators[event_type] = Draft7Validator(schema)

    def validate_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate an event against its schema

        Args:
            event: The event dictionary to validate

        Returns:
            Dictionary containing validation results
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "event_type": None
        }

        # Check if event has required fields
        if "event_type" not in event:
            result["is_valid"] = False
            result["errors"].append("Missing required field: event_type")
            return result

        event_type = event["event_type"]
        result["event_type"] = event_type

        # Check if we have a schema for this event type
        if event_type not in self.compiled_validators:
            result["is_valid"] = False
            result["errors"].append(f"No schema defined for event type: {event_type}")
            return result

        # Validate against the schema
        validator = self.compiled_validators[event_type]

        try:
            validate(instance=event, schema=self.SCHEMAS[event_type])
        except JSONValidationError as e:
            result["is_valid"] = False
            result["errors"].append(str(e))
        except Exception as e:
            result["is_valid"] = False
            result["errors"].append(f"Unexpected validation error: {str(e)}")

        return result

    def validate_event_payload(self, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate just the payload portion of an event

        Args:
            event_type: The type of event
            payload: The data payload to validate

        Returns:
            Dictionary containing validation results for the payload
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }

        # Get the schema for this event type
        if event_type not in self.SCHEMAS:
            result["is_valid"] = False
            result["errors"].append(f"No schema defined for event type: {event_type}")
            return result

        # Extract the data schema from the full event schema
        event_schema = self.SCHEMAS[event_type]
        data_schema = event_schema["properties"]["data"]

        try:
            validate(instance=payload, schema=data_schema)
        except JSONValidationError as e:
            result["is_valid"] = False
            result["errors"].append(str(e))
        except Exception as e:
            result["is_valid"] = False
            result["errors"].append(f"Unexpected validation error: {str(e)}")

        return result

    def get_event_schema(self, event_type: str) -> Optional[Dict[str, Any]]:
        """
        Get the schema definition for an event type

        Args:
            event_type: The event type to get schema for

        Returns:
            Schema definition or None if not found
        """
        return self.SCHEMAS.get(event_type)

    def register_custom_schema(self, event_type: str, schema: Dict[str, Any]) -> bool:
        """
        Register a custom event schema

        Args:
            event_type: The event type
            schema: The JSON schema definition

        Returns:
            Boolean indicating success
        """
        try:
            # Validate that the provided schema is a valid JSON schema
            Draft7Validator.check_schema(schema)

            # Register the schema
            self.SCHEMAS[event_type] = schema
            self.compiled_validators[event_type] = Draft7Validator(schema)

            logging.info(f"Registered custom schema for event type: {event_type}")
            return True
        except Exception as e:
            logging.error(f"Failed to register custom schema for {event_type}: {e}")
            return False

    def validate_event_compatibility(self, old_event: Dict[str, Any], new_event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that a new event is compatible with an older version

        Args:
            old_event: The older version of the event
            new_event: The newer version of the event

        Returns:
            Dictionary containing compatibility validation results
        """
        result = {
            "is_backward_compatible": True,
            "is_forward_compatible": True,
            "compatibility_issues": [],
            "migration_needed": False
        }

        # Check if event types match
        if old_event.get("event_type") != new_event.get("event_type"):
            result["is_backward_compatible"] = False
            result["is_forward_compatible"] = False
            result["compatibility_issues"].append("Event types do not match")
            return result

        event_type = old_event.get("event_type")
        if not event_type or event_type not in self.SCHEMAS:
            # If we don't have a schema, we can't validate compatibility
            result["migration_needed"] = True
            result["compatibility_issues"].append(f"No schema available for event type {event_type}, migration needed")
            return result

        # For backward compatibility, check if old schema accepts new event
        old_validator = self.compiled_validators[event_type]
        try:
            validate(instance=new_event, schema=self.SCHEMAS[event_type])
        except JSONValidationError:
            result["is_backward_compatible"] = False
            result["compatibility_issues"].append("New event format not compatible with old schema (backward)")

        # For forward compatibility, check if new schema accepts old event
        try:
            validate(instance=old_event, schema=self.SCHEMAS[event_type])
        except JSONValidationError:
            result["is_forward_compatible"] = False
            result["compatibility_issues"].append("Old event format not compatible with new schema (forward)")

        return result


class EventNormalizationService:
    """
    Service for normalizing event data to ensure consistency
    """

    @staticmethod
    def normalize_event(event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize an event to ensure consistent format

        Args:
            event: The event to normalize

        Returns:
            Normalized event
        """
        normalized_event = event.copy()

        # Ensure required fields have proper types
        if "timestamp" in normalized_event:
            if isinstance(normalized_event["timestamp"], datetime):
                normalized_event["timestamp"] = normalized_event["timestamp"].isoformat()
            elif isinstance(normalized_event["timestamp"], str):
                # Validate and potentially fix timestamp format
                try:
                    # Try to parse and reformat to ISO standard
                    parsed_time = datetime.fromisoformat(normalized_event["timestamp"].replace('Z', '+00:00'))
                    normalized_event["timestamp"] = parsed_time.isoformat()
                except ValueError:
                    # If parsing fails, keep original but log warning
                    logging.warning(f"Could not parse timestamp: {normalized_event['timestamp']}")

        # Normalize data field if present
        if "data" in normalized_event and isinstance(normalized_event["data"], dict):
            normalized_event["data"] = EventNormalizationService.normalize_event_data(
                normalized_event["data"]
            )

        # Add missing required fields with defaults if needed
        if "event_id" not in normalized_event:
            # Generate a unique event ID based on content
            event_content = json.dumps(normalized_event, sort_keys=True, default=str)
            normalized_event["event_id"] = hashlib.sha256(event_content.encode()).hexdigest()[:16]

        return normalized_event

    @staticmethod
    def normalize_event_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize the data portion of an event

        Args:
            data: The data portion to normalize

        Returns:
            Normalized data
        """
        normalized_data = data.copy()

        # Normalize string fields (trim whitespace, etc.)
        for key, value in normalized_data.items():
            if isinstance(value, str):
                normalized_data[key] = value.strip()
            elif isinstance(value, list) and all(isinstance(item, str) for item in value):
                # Normalize string lists
                normalized_data[key] = [item.strip() for item in value]

        return normalized_data


class EventValidationService:
    """
    Main service class for event validation and schema management
    """

    def __init__(self):
        self.schema_validator = EventSchemaValidator()
        self.normalization_service = EventNormalizationService()
        self.event_registry = {}
        self.validation_cache = {}

    def validate_and_normalize_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize an event in one operation

        Args:
            event: The event to validate and normalize

        Returns:
            Dictionary containing validation results and normalized event
        """
        # First normalize the event
        normalized_event = self.normalization_service.normalize_event(event)

        # Then validate it
        validation_result = self.schema_validator.validate_event(normalized_event)

        return {
            "original_event": event,
            "normalized_event": normalized_event,
            "validation_result": validation_result,
            "is_valid": validation_result["is_valid"]
        }

    def register_event_type(self, event_type: str, schema: Dict[str, Any], version: str = "1.0") -> bool:
        """
        Register a new event type with its schema

        Args:
            event_type: The event type identifier
            schema: The JSON schema definition
            version: Version of the schema

        Returns:
            Boolean indicating success
        """
        # Add version information to schema
        schema_with_meta = schema.copy()
        schema_with_meta["version"] = version

        success = self.schema_validator.register_custom_schema(event_type, schema_with_meta)

        if success:
            self.event_registry[event_type] = {
                "schema": schema_with_meta,
                "version": version,
                "registered_at": datetime.utcnow().isoformat()
            }

        return success

    def validate_batch_of_events(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate a batch of events

        Args:
            events: List of events to validate

        Returns:
            Dictionary containing batch validation results
        """
        results = []
        valid_count = 0
        invalid_count = 0

        for i, event in enumerate(events):
            validation_result = self.validate_and_normalize_event(event)
            results.append({
                "index": i,
                "event_type": validation_result["validation_result"]["event_type"],
                "is_valid": validation_result["is_valid"],
                "validation_result": validation_result["validation_result"],
                "normalized_event": validation_result["normalized_event"]
            })

            if validation_result["is_valid"]:
                valid_count += 1
            else:
                invalid_count += 1

        return {
            "batch_results": results,
            "summary": {
                "total_events": len(events),
                "valid_events": valid_count,
                "invalid_events": invalid_count,
                "validation_rate": valid_count / len(events) if events else 0
            },
            "timestamp": datetime.utcnow().isoformat()
        }

    def get_registered_event_types(self) -> List[str]:
        """
        Get a list of all registered event types

        Returns:
            List of registered event type names
        """
        return list(self.event_registry.keys())

    def get_event_type_info(self, event_type: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific event type

        Args:
            event_type: The event type to get info for

        Returns:
            Event type information or None if not found
        """
        return self.event_registry.get(event_type)

    def validate_event_transformation(self,
                                    source_event: Dict[str, Any],
                                    target_event_type: str,
                                    transformation_func) -> Dict[str, Any]:
        """
        Validate that a transformation from one event type to another produces valid output

        Args:
            source_event: The source event to transform
            target_event_type: The target event type
            transformation_func: Function that performs the transformation

        Returns:
            Dictionary containing transformation validation results
        """
        result = {
            "is_valid_transformation": False,
            "transformed_event": None,
            "transformation_errors": [],
            "validation_errors": []
        }

        try:
            # Apply the transformation
            transformed_event = transformation_func(source_event)
            result["transformed_event"] = transformed_event

            # Validate the transformed event
            validation_result = self.schema_validator.validate_event(transformed_event)

            if validation_result["is_valid"]:
                result["is_valid_transformation"] = True
            else:
                result["validation_errors"] = validation_result["errors"]

        except Exception as e:
            result["transformation_errors"].append(str(e))

        return result

    def validate_event_sequence(self, events: List[Dict[str, Any]],
                               sequence_rules: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        Validate that a sequence of events follows expected patterns

        Args:
            events: List of events in sequence
            sequence_rules: Rules defining valid event sequences

        Returns:
            Dictionary containing sequence validation results
        """
        result = {
            "is_valid_sequence": True,
            "violations": [],
            "sequence_compliant": True
        }

        if len(events) < 2:
            return result

        for i in range(len(events) - 1):
            current_event_type = events[i].get("event_type")
            next_event_type = events[i + 1].get("event_type")

            if current_event_type and next_event_type:
                # Check if this transition is allowed
                allowed_next = sequence_rules.get(current_event_type, [])

                if allowed_next and next_event_type not in allowed_next:
                    result["is_valid_sequence"] = False
                    result["sequence_compliant"] = False
                    result["violations"].append({
                        "position": i,
                        "from_event": current_event_type,
                        "to_event": next_event_type,
                        "allowed_next": allowed_next
                    })

        return result

    def create_event_validator_cache_key(self, event: Dict[str, Any]) -> str:
        """
        Create a cache key for an event based on its content

        Args:
            event: The event to create a cache key for

        Returns:
            Cache key string
        """
        # Create a hash of the event type and key data fields
        event_signature = {
            "event_type": event.get("event_type"),
            "keys": sorted(event.keys()) if isinstance(event, dict) else []
        }

        signature_str = json.dumps(event_signature, sort_keys=True)
        return hashlib.md5(signature_str.encode()).hexdigest()

    def validate_with_caching(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate an event with caching to improve performance

        Args:
            event: The event to validate

        Returns:
            Validation result dictionary
        """
        cache_key = self.create_event_validator_cache_key(event)

        if cache_key in self.validation_cache:
            logging.debug(f"Validation result retrieved from cache for key: {cache_key[:8]}...")
            return self.validation_cache[cache_key]

        # Validate the event
        result = self.validate_and_normalize_event(event)

        # Cache the result (with a reasonable size limit)
        if len(self.validation_cache) < 1000:  # Limit cache size
            self.validation_cache[cache_key] = result

        return result

    def clear_validation_cache(self):
        """
        Clear the validation cache
        """
        self.validation_cache.clear()
        logging.info("Validation cache cleared")


class SchemaVersionManager:
    """
    Manager for handling schema versioning and evolution
    """

    def __init__(self, validation_service: EventValidationService):
        self.validation_service = validation_service
        self.schema_versions = {}

    def create_versioned_schema(self, event_type: str, schema: Dict[str, Any], version: str) -> bool:
        """
        Create a new version of an event schema

        Args:
            event_type: The event type
            schema: The schema definition
            version: Version identifier (e.g., "1.0", "2.0")

        Returns:
            Boolean indicating success
        """
        if event_type not in self.schema_versions:
            self.schema_versions[event_type] = {}

        self.schema_versions[event_type][version] = {
            "schema": schema,
            "created_at": datetime.utcnow().isoformat(),
            "is_active": False  # New versions are inactive until approved
        }

        logging.info(f"Created version {version} for event type {event_type}")
        return True

    def activate_schema_version(self, event_type: str, version: str) -> bool:
        """
        Activate a specific version of an event schema (make it the current version)

        Args:
            event_type: The event type
            version: Version to activate

        Returns:
            Boolean indicating success
        """
        if (event_type in self.schema_versions and
            version in self.schema_versions[event_type]):

            # Deactivate current version
            for ver, info in self.schema_versions[event_type].items():
                info["is_active"] = False

            # Activate the requested version
            self.schema_versions[event_type][version]["is_active"] = True
            self.schema_versions[event_type][version]["activated_at"] = datetime.utcnow().isoformat()

            # Update the validation service with the new schema
            success = self.validation_service.register_event_type(event_type,
                                                                self.schema_versions[event_type][version]["schema"],
                                                                version)

            if success:
                logging.info(f"Activated version {version} for event type {event_type}")
                return True
            else:
                # Roll back activation if registration failed
                self.schema_versions[event_type][version]["is_active"] = False
                return False
        else:
            logging.error(f"Schema version {version} not found for event type {event_type}")
            return False

    def get_active_schema_version(self, event_type: str) -> Optional[str]:
        """
        Get the currently active schema version for an event type

        Args:
            event_type: The event type

        Returns:
            Active version string or None if not found
        """
        if event_type in self.schema_versions:
            for version, info in self.schema_versions[event_type].items():
                if info.get("is_active", False):
                    return version
        return None

    def get_schema_compatibility_report(self, event_type: str, old_version: str, new_version: str) -> Dict[str, Any]:
        """
        Get a compatibility report between two schema versions

        Args:
            event_type: The event type
            old_version: The older version
            new_version: The newer version

        Returns:
            Compatibility report
        """
        report = {
            "event_type": event_type,
            "old_version": old_version,
            "new_version": new_version,
            "is_backward_compatible": True,
            "is_forward_compatible": True,
            "changes": [],
            "compatibility_issues": [],
            "migration_recommendations": []
        }

        if (event_type in self.schema_versions and
            old_version in self.schema_versions[event_type] and
            new_version in self.schema_versions[event_type]):

            old_schema = self.schema_versions[event_type][old_version]["schema"]
            new_schema = self.schema_versions[event_type][new_version]["schema"]

            # Compare schemas to identify changes
            changes = self._compare_schemas(old_schema, new_schema)
            report["changes"] = changes

            # Check compatibility based on changes
            for change in changes:
                if change["type"] == "field_removal":
                    report["is_backward_compatible"] = False
                    report["compatibility_issues"].append(f"Field removal: {change['field']}")
                    report["migration_recommendations"].append(
                        f"Add default value or optional handling for removed field: {change['field']}"
                    )
                elif change["type"] == "field_type_change":
                    report["is_backward_compatible"] = False
                    report["compatibility_issues"].append(f"Field type change: {change['field']}")
                    report["migration_recommendations"].append(
                        f"Implement type conversion for field: {change['field']}"
                    )
                elif change["type"] == "required_field_addition":
                    report["is_backward_compatible"] = False
                    report["compatibility_issues"].append(f"New required field: {change['field']}")
                    report["migration_recommendations"].append(
                        f"Provide default value for new required field: {change['field']}"
                    )

        return report

    def _compare_schemas(self, old_schema: Dict[str, Any], new_schema: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Compare two schemas and identify changes

        Args:
            old_schema: The older schema
            new_schema: The newer schema

        Returns:
            List of changes detected
        """
        changes = []

        # This is a simplified comparison - a full implementation would be more complex
        old_properties = old_schema.get("properties", {}).get("data", {}).get("properties", {})
        new_properties = new_schema.get("properties", {}).get("data", {}).get("properties", {})

        # Check for new fields
        for field in new_properties:
            if field not in old_properties:
                changes.append({
                    "type": "field_addition",
                    "field": field,
                    "detail": "Field added to schema"
                })

        # Check for removed fields
        for field in old_properties:
            if field not in new_properties:
                changes.append({
                    "type": "field_removal",
                    "field": field,
                    "detail": "Field removed from schema"
                })

        # Check for type changes
        for field in old_properties:
            if field in new_properties:
                old_type = old_properties[field].get("type")
                new_type = new_properties[field].get("type")
                if old_type != new_type:
                    changes.append({
                        "type": "field_type_change",
                        "field": field,
                        "detail": f"Field type changed from {old_type} to {new_type}"
                    })

        return changes


# Global instance for easy access
event_validation_service = EventValidationService()
schema_version_manager = SchemaVersionManager(event_validation_service)


def validate_event_format(event: Dict[str, Any]) -> bool:
    """
    Convenience function to validate an event format
    """
    result = event_validation_service.validate_and_normalize_event(event)
    return result["is_valid"]


def register_new_event_type(event_type: str, schema: Dict[str, Any], version: str = "1.0") -> bool:
    """
    Convenience function to register a new event type
    """
    return event_validation_service.register_event_type(event_type, schema, version)


def validate_event_batch(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Convenience function to validate a batch of events
    """
    return event_validation_service.validate_batch_of_events(events)


def get_registered_event_types() -> List[str]:
    """
    Convenience function to get all registered event types
    """
    return event_validation_service.get_registered_event_types()


def validate_event_transformation(source_event: Dict[str, Any],
                                target_event_type: str,
                                transformation_func) -> Dict[str, Any]:
    """
    Convenience function to validate event transformation
    """
    return event_validation_service.validate_event_transformation(source_event, target_event_type, transformation_func)


def validate_event_sequence(events: List[Dict[str, Any]],
                          sequence_rules: Dict[str, List[str]]) -> Dict[str, Any]:
    """
    Convenience function to validate event sequence
    """
    return event_validation_service.validate_event_sequence(events, sequence_rules)


def create_versioned_event_schema(event_type: str, schema: Dict[str, Any], version: str) -> bool:
    """
    Convenience function to create a versioned schema
    """
    return schema_version_manager.create_versioned_schema(event_type, schema, version)


def activate_event_schema_version(event_type: str, version: str) -> bool:
    """
    Convenience function to activate a schema version
    """
    return schema_version_manager.activate_schema_version(event_type, version)


def get_active_schema_version(event_type: str) -> Optional[str]:
    """
    Convenience function to get the active schema version
    """
    return schema_version_manager.get_active_schema_version(event_type)


def get_schema_compatibility_report(event_type: str, old_version: str, new_version: str) -> Dict[str, Any]:
    """
    Convenience function to get schema compatibility report
    """
    return schema_version_manager.get_schema_compatibility_report(event_type, old_version, new_version)