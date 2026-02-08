from typing import Optional, Dict, Any, List
from enum import Enum
import re
import unicodedata


class TagValidationError(Exception):
    """Custom exception for tag validation errors"""
    pass


class TagRule(Enum):
    """Enumeration of tag validation rules"""
    NAME_TOO_SHORT = "Tag name must be at least 1 character long"
    NAME_TOO_LONG = "Tag name cannot exceed 50 characters"
    NAME_INVALID_CHARS = "Tag name contains invalid characters"
    NAME_DUPLICATE = "Tag name already exists for this user"
    COLOR_INVALID_FORMAT = "Color must be a valid hex code (#RGB or #RRGGBB)"
    DESCRIPTION_TOO_LONG = "Tag description cannot exceed 200 characters"


class TagValidator:
    """
    Validator class for tag configurations and operations
    """

    # Constants for validation
    MIN_TAG_NAME_LENGTH = 1
    MAX_TAG_NAME_LENGTH = 50
    MAX_TAG_DESCRIPTION_LENGTH = 200
    MAX_TAGS_PER_TASK = 10

    # Regex patterns
    TAG_NAME_PATTERN = re.compile(r'^[a-zA-Z0-9\s\-_]+$')  # Alphanumeric, spaces, hyphens, underscores
    COLOR_HEX_PATTERN = re.compile(r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$')  # Hex color code

    @classmethod
    def validate_tag_name(cls, name: str) -> Dict[str, Any]:
        """
        Validate a tag name against business rules

        Args:
            name: The tag name to validate

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if not name:
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.NAME_TOO_SHORT.value)
            return validation_result

        # Check length
        if len(name) < cls.MIN_TAG_NAME_LENGTH:
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.NAME_TOO_SHORT.value)

        if len(name) > cls.MAX_TAG_NAME_LENGTH:
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.NAME_TOO_LONG.value)

        # Check for invalid characters
        if not cls.TAG_NAME_PATTERN.match(name):
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.NAME_INVALID_CHARS.value)

        # Check for common issues that might warrant warnings
        if name.strip() != name:
            validation_result['warnings'].append("Tag name contains leading/trailing whitespace")

        if '  ' in name:  # Multiple consecutive spaces
            validation_result['warnings'].append("Tag name contains multiple consecutive spaces")

        # Check for case variations that might indicate duplicates
        normalized_name = cls.normalize_tag_name(name)
        if normalized_name.lower() != name.lower():
            validation_result['suggestions'].append(f"Consider using normalized form: {normalized_name}")

        return validation_result

    @classmethod
    def validate_tag_color(cls, color: Optional[str]) -> Dict[str, Any]:
        """
        Validate a tag color code

        Args:
            color: The color code to validate (optional)

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if color is None:
            return validation_result

        if not cls.COLOR_HEX_PATTERN.match(color):
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.COLOR_INVALID_FORMAT.value)

        return validation_result

    @classmethod
    def validate_tag_description(cls, description: Optional[str]) -> Dict[str, Any]:
        """
        Validate a tag description

        Args:
            description: The description to validate (optional)

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if description is None:
            return validation_result

        if len(description) > cls.MAX_TAG_DESCRIPTION_LENGTH:
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.DESCRIPTION_TOO_LONG.value)

        return validation_result

    @classmethod
    def validate_tag_creation(
        cls,
        name: str,
        color: Optional[str] = None,
        description: Optional[str] = None,
        user_id: Optional[str] = None,
        existing_tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Validate a complete tag creation request

        Args:
            name: Tag name
            color: Tag color (optional)
            description: Tag description (optional)
            user_id: User ID (optional, for duplicate checking)
            existing_tags: List of existing tag names for this user (optional)

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # Validate name
        name_validation = cls.validate_tag_name(name)
        if not name_validation['is_valid']:
            validation_result.update(name_validation)

        # Validate color
        color_validation = cls.validate_tag_color(color)
        if not color_validation['is_valid']:
            validation_result['is_valid'] = False
            validation_result['errors'].extend(color_validation['errors'])

        # Validate description
        desc_validation = cls.validate_tag_description(description)
        if not desc_validation['is_valid']:
            validation_result['is_valid'] = False
            validation_result['errors'].extend(desc_validation['errors'])

        # Check for duplicates if existing tags are provided
        if existing_tags and name.lower() in [tag.lower() for tag in existing_tags]:
            validation_result['is_valid'] = False
            validation_result['errors'].append(TagRule.NAME_DUPLICATE.value)

        return validation_result

    @classmethod
    def validate_tag_assignment(
        cls,
        tag_ids: List[int],
        task_id: int,
        max_tags_per_task: int = None
    ) -> Dict[str, Any]:
        """
        Validate assignment of tags to a task

        Args:
            tag_ids: List of tag IDs to assign
            task_id: Task ID to assign tags to
            max_tags_per_task: Maximum number of tags allowed per task

        Returns:
            Dictionary containing validation results
        """
        if max_tags_per_task is None:
            max_tags_per_task = cls.MAX_TAGS_PER_TASK

        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # Check if too many tags are being assigned
        if len(tag_ids) > max_tags_per_task:
            validation_result['is_valid'] = False
            validation_result['errors'].append(
                f"Cannot assign more than {max_tags_per_task} tags to a single task"
            )

        # Check for duplicate tag IDs
        if len(tag_ids) != len(set(tag_ids)):
            validation_result['warnings'].append("Duplicate tag IDs detected in assignment")

        # Validate tag IDs are valid integers
        for tag_id in tag_ids:
            if not isinstance(tag_id, int) or tag_id <= 0:
                validation_result['is_valid'] = False
                validation_result['errors'].append(f"Invalid tag ID: {tag_id}")

        return validation_result

    @classmethod
    def normalize_tag_name(cls, name: str) -> str:
        """
        Normalize a tag name for consistent storage and retrieval

        Args:
            name: The tag name to normalize

        Returns:
            Normalized tag name
        """
        if not name:
            return ""

        # Convert to lowercase
        normalized = name.lower()

        # Strip leading/trailing whitespace
        normalized = normalized.strip()

        # Replace multiple consecutive spaces with a single space
        normalized = re.sub(r'\s+', ' ', normalized)

        # Remove accents and other diacritics
        normalized = ''.join(
            c for c in unicodedata.normalize('NFD', normalized)
            if unicodedata.category(c) != 'Mn'
        )

        # Limit length to max allowed
        if len(normalized) > cls.MAX_TAG_NAME_LENGTH:
            normalized = normalized[:cls.MAX_TAG_NAME_LENGTH]

        return normalized

    @classmethod
    def normalize_tag_list(cls, tags: List[str]) -> List[str]:
        """
        Normalize a list of tag names

        Args:
            tags: List of tag names to normalize

        Returns:
            List of normalized tag names
        """
        return [cls.normalize_tag_name(tag) for tag in tags]

    @classmethod
    def suggest_alternative_tags(cls, input_name: str, existing_tags: List[str], threshold: float = 0.8) -> List[str]:
        """
        Suggest existing tags that are similar to the input name

        Args:
            input_name: The input tag name
            existing_tags: List of existing tag names
            threshold: Similarity threshold (0.0 to 1.0)

        Returns:
            List of suggested tag names
        """
        if not input_name or not existing_tags:
            return []

        input_normalized = cls.normalize_tag_name(input_name)
        suggestions = []

        for tag in existing_tags:
            tag_normalized = cls.normalize_tag_name(tag)

            # Calculate similarity (using a simple approach)
            similarity = cls._calculate_similarity(input_normalized, tag_normalized)

            if similarity >= threshold:
                suggestions.append((tag, similarity))

        # Sort by similarity score (descending)
        suggestions.sort(key=lambda x: x[1], reverse=True)

        # Return just the tag names, not the similarity scores
        return [tag for tag, score in suggestions]

    @classmethod
    def _calculate_similarity(cls, str1: str, str2: str) -> float:
        """
        Calculate similarity between two strings using a simple approach

        Args:
            str1: First string
            str2: Second string

        Returns:
            Similarity score between 0.0 and 1.0
        """
        # Convert to sets of characters
        set1 = set(str1)
        set2 = set(str2)

        # Calculate Jaccard similarity
        intersection = set1.intersection(set2)
        union = set1.union(set2)

        if len(union) == 0:
            return 1.0  # Both strings are empty

        return len(intersection) / len(union)

    @classmethod
    def validate_tag_combination(cls, tags: List[str]) -> Dict[str, Any]:
        """
        Validate a combination of tags for potential issues

        Args:
            tags: List of tag names

        Returns:
            Dictionary containing validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        if not tags:
            return validation_result

        # Check for duplicate tags
        seen_tags = set()
        duplicate_tags = set()
        for tag in tags:
            normalized_tag = cls.normalize_tag_name(tag)
            if normalized_tag in seen_tags:
                duplicate_tags.add(tag)
            else:
                seen_tags.add(normalized_tag)

        if duplicate_tags:
            validation_result['warnings'].append(f"Duplicate tags detected: {', '.join(duplicate_tags)}")

        # Check for tags that are too similar
        for i, tag1 in enumerate(tags):
            for j, tag2 in enumerate(tags[i+1:], i+1):
                similarity = cls._calculate_similarity(
                    cls.normalize_tag_name(tag1),
                    cls.normalize_tag_name(tag2)
                )
                if similarity > 0.9:  # Very high similarity
                    validation_result['warnings'].append(
                        f"Tags '{tag1}' and '{tag2}' are very similar (similarity: {similarity:.2f})"
                    )

        return validation_result

    @classmethod
    def get_tag_naming_guidelines(cls) -> Dict[str, Any]:
        """
        Get tag naming guidelines as a reference
        """
        return {
            'name_requirements': {
                'length': f'Minimum {cls.MIN_TAG_NAME_LENGTH}, Maximum {cls.MAX_TAG_NAME_LENGTH} characters',
                'allowed_characters': 'Alphanumeric, spaces, hyphens, underscores',
                'case_sensitivity': 'Case-insensitive (normalized to lowercase)',
                'whitespace_handling': 'Leading/trailing whitespace removed, multiple spaces collapsed'
            },
            'color_requirements': {
                'format': 'Hex color code (#RGB or #RRGGBB)',
                'example': ['#FF0000', '#00FF00', '#0000FF', '#ABC', '#123456']
            },
            'description_requirements': {
                'length': f'Maximum {cls.MAX_TAG_DESCRIPTION_LENGTH} characters'
            },
            'tag_assignment': {
                'max_per_task': f'Maximum {cls.MAX_TAGS_PER_TASK} tags per task'
            },
            'validation_rules': {
                'duplicate_prevention': 'System prevents duplicate tag names per user',
                'normalization': 'Automatic normalization for consistent storage'
            }
        }


class TagNormalizationService:
    """
    Service class for tag normalization operations
    """

    @staticmethod
    def clean_and_normalize_tags(tags: List[str]) -> List[str]:
        """
        Clean and normalize a list of tags

        Args:
            tags: List of tag names to clean

        Returns:
            List of cleaned and normalized tag names
        """
        cleaned_tags = []

        for tag in tags:
            # Validate the tag
            validation = TagValidator.validate_tag_name(tag)
            if not validation['is_valid']:
                # Skip invalid tags but log the issue
                continue

            # Normalize the tag
            normalized = TagValidator.normalize_tag_name(tag)

            # Add to list if not already present (case-insensitive)
            if normalized.lower() not in [t.lower() for t in cleaned_tags]:
                cleaned_tags.append(normalized)

        return cleaned_tags

    @staticmethod
    def extract_tags_from_text(text: str, tag_pattern: str = r'#(\w+)') -> List[str]:
        """
        Extract tags from text using a pattern

        Args:
            text: Text to extract tags from
            tag_pattern: Regex pattern to identify tags (default matches #word)

        Returns:
            List of extracted tag names
        """
        import re

        # Find all matches
        matches = re.findall(tag_pattern, text)

        # Normalize the extracted tags
        normalized_matches = [TagValidator.normalize_tag_name(tag) for tag in matches]

        # Remove duplicates while preserving order
        unique_tags = []
        seen = set()
        for tag in normalized_matches:
            if tag.lower() not in seen:
                unique_tags.append(tag)
                seen.add(tag.lower())

        return unique_tags

    @staticmethod
    def merge_similar_tags(tags: List[str], threshold: float = 0.9) -> List[str]:
        """
        Merge tags that are very similar based on the threshold

        Args:
            tags: List of tag names to potentially merge
            threshold: Similarity threshold for merging

        Returns:
            List of tag names with similar ones merged
        """
        if len(tags) <= 1:
            return tags

        # Create clusters of similar tags
        clusters = []
        for tag in tags:
            placed = False
            for cluster in clusters:
                # Check similarity with any tag in the cluster
                for cluster_tag in cluster:
                    similarity = TagValidator._calculate_similarity(
                        TagValidator.normalize_tag_name(tag),
                        TagValidator.normalize_tag_name(cluster_tag)
                    )
                    if similarity >= threshold:
                        cluster.append(tag)
                        placed = True
                        break
                if placed:
                    break

            if not placed:
                clusters.append([tag])

        # For each cluster, select the most common representation
        merged_tags = []
        for cluster in clusters:
            # For simplicity, we'll take the first tag in each cluster
            # In a more sophisticated implementation, we might choose the most common one
            merged_tags.append(cluster[0])

        return merged_tags


# Convenience functions
def validate_tag_name(name: str) -> bool:
    """
    Validate a tag name, returning True if valid, False otherwise
    """
    try:
        result = TagValidator.validate_tag_name(name)
        return result['is_valid']
    except Exception:
        return False


def validate_tag_color(color: Optional[str]) -> bool:
    """
    Validate a tag color, returning True if valid, False otherwise
    """
    try:
        result = TagValidator.validate_tag_color(color)
        return result['is_valid']
    except Exception:
        return False


def normalize_tag_name(name: str) -> str:
    """
    Normalize a tag name
    """
    return TagValidator.normalize_tag_name(name)


def normalize_tag_list(tags: List[str]) -> List[str]:
    """
    Normalize a list of tag names
    """
    return TagValidator.normalize_tag_list(tags)


def validate_tag_creation(name: str, **kwargs) -> bool:
    """
    Validate tag creation, returning True if valid, False otherwise
    """
    try:
        result = TagValidator.validate_tag_creation(name, **kwargs)
        return result['is_valid']
    except Exception:
        return False


def suggest_alternative_tags(input_name: str, existing_tags: List[str], threshold: float = 0.8) -> List[str]:
    """
    Suggest alternative tags similar to the input name
    """
    return TagValidator.suggest_alternative_tags(input_name, existing_tags, threshold)


def validate_tag_combination(tags: List[str]) -> bool:
    """
    Validate a combination of tags, returning True if valid, False otherwise
    """
    try:
        result = TagValidator.validate_tag_combination(tags)
        return result['is_valid']
    except Exception:
        return False