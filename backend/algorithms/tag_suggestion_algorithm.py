from typing import List, Dict, Any, Tuple, Optional
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import math
from enum import Enum


class SuggestionStrategy(Enum):
    """
    Different strategies for suggesting tags
    """
    FREQUENCY_BASED = "frequency_based"
    CO_OCCURRENCE = "co_occurrence"
    CONTENT_SIMILARITY = "content_similarity"
    HYBRID = "hybrid"


class TagSuggestionAlgorithm:
    """
    Algorithm class for suggesting tags based on various strategies
    """

    def __init__(self, strategy: SuggestionStrategy = SuggestionStrategy.HYBRID):
        self.strategy = strategy
        self.frequency_weights = {
            'task_title': 0.3,
            'task_description': 0.2,
            'existing_tags': 0.4,
            'user_history': 0.1
        }

    def suggest_tags(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str],
        all_available_tags: List[str],
        top_k: int = 5,
        min_similarity_threshold: float = 0.3
    ) -> List[Tuple[str, float]]:
        """
        Suggest tags based on the selected strategy

        Args:
            task_title: Title of the task
            task_description: Description of the task
            existing_tags: Tags already assigned to the task
            user_tag_history: Tags frequently used by the user
            all_available_tags: All tags available in the system
            top_k: Number of top suggestions to return
            min_similarity_threshold: Minimum similarity threshold for suggestions

        Returns:
            List of tuples (tag_name, similarity_score) sorted by score
        """
        if self.strategy == SuggestionStrategy.FREQUENCY_BASED:
            return self._frequency_based_suggestion(
                task_title, task_description, existing_tags, user_tag_history,
                all_available_tags, top_k, min_similarity_threshold
            )
        elif self.strategy == SuggestionStrategy.CO_OCCURRENCE:
            return self._co_occurrence_based_suggestion(
                task_title, task_description, existing_tags, user_tag_history,
                all_available_tags, top_k, min_similarity_threshold
            )
        elif self.strategy == SuggestionStrategy.CONTENT_SIMILARITY:
            return self._content_similarity_suggestion(
                task_title, task_description, existing_tags, user_tag_history,
                all_available_tags, top_k, min_similarity_threshold
            )
        elif self.strategy == SuggestionStrategy.HYBRID:
            return self._hybrid_suggestion(
                task_title, task_description, existing_tags, user_tag_history,
                all_available_tags, top_k, min_similarity_threshold
            )
        else:
            # Default to hybrid
            return self._hybrid_suggestion(
                task_title, task_description, existing_tags, user_tag_history,
                all_available_tags, top_k, min_similarity_threshold
            )

    def _frequency_based_suggestion(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str],
        all_available_tags: List[str],
        top_k: int,
        min_similarity_threshold: float
    ) -> List[Tuple[str, float]]:
        """
        Suggest tags based on frequency of use
        """
        # Count frequencies of user's historically used tags
        user_tag_freq = Counter(user_tag_history)

        # Calculate scores based on frequency
        tag_scores = {}
        for tag in all_available_tags:
            if tag in existing_tags:
                continue  # Don't suggest tags already assigned

            # Use user's historical frequency as the score
            score = user_tag_freq.get(tag, 0)

            # Normalize the score
            if len(user_tag_history) > 0:
                score = score / len(user_tag_history)

            if score >= min_similarity_threshold:
                tag_scores[tag] = score

        # Sort by score and return top_k
        sorted_tags = sorted(tag_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_tags[:top_k]

    def _co_occurrence_based_suggestion(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str],
        all_available_tags: List[str],
        top_k: int,
        min_similarity_threshold: float
    ) -> List[Tuple[str, float]]:
        """
        Suggest tags based on co-occurrence with existing tags
        """
        # This would normally require access to a co-occurrence matrix
        # For demonstration, we'll simulate a simple co-occurrence logic
        co_occurrence_matrix = self._build_co_occurrence_matrix(existing_tags, user_tag_history)

        tag_scores = {}
        for tag in all_available_tags:
            if tag in existing_tags:
                continue  # Don't suggest tags already assigned

            # Calculate co-occurrence score with existing tags
            score = 0.0
            for existing_tag in existing_tags:
                score += co_occurrence_matrix.get((existing_tag, tag), 0)

            # Normalize the score
            if len(existing_tags) > 0:
                score = score / len(existing_tags)

            if score >= min_similarity_threshold:
                tag_scores[tag] = score

        # Sort by score and return top_k
        sorted_tags = sorted(tag_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_tags[:top_k]

    def _content_similarity_suggestion(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str],
        all_available_tags: List[str],
        top_k: int,
        min_similarity_threshold: float
    ) -> List[Tuple[str, float]]:
        """
        Suggest tags based on content similarity with task title/description
        """
        combined_content = f"{task_title} {task_description}".lower()

        tag_scores = {}
        for tag in all_available_tags:
            if tag in existing_tags:
                continue  # Don't suggest tags already assigned

            # Calculate similarity based on word overlap
            score = self._calculate_content_similarity(combined_content, tag)

            if score >= min_similarity_threshold:
                tag_scores[tag] = score

        # Sort by score and return top_k
        sorted_tags = sorted(tag_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_tags[:top_k]

    def _hybrid_suggestion(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str],
        all_available_tags: List[str],
        top_k: int,
        min_similarity_threshold: float
    ) -> List[Tuple[str, float]]:
        """
        Suggest tags using a hybrid approach combining multiple strategies
        """
        # Get suggestions from each strategy
        freq_suggestions = self._frequency_based_suggestion(
            task_title, task_description, existing_tags, user_tag_history,
            all_available_tags, len(all_available_tags), 0
        )

        content_suggestions = self._content_similarity_suggestion(
            task_title, task_description, existing_tags, user_tag_history,
            all_available_tags, len(all_available_tags), 0
        )

        co_occurrence_suggestions = self._co_occurrence_based_suggestion(
            task_title, task_description, existing_tags, user_tag_history,
            all_available_tags, len(all_available_tags), 0
        )

        # Combine scores with weights
        combined_scores = defaultdict(float)

        # Add frequency-based scores
        for tag, score in freq_suggestions:
            combined_scores[tag] += score * self.frequency_weights['user_history']

        # Add content similarity scores
        for tag, score in content_suggestions:
            combined_scores[tag] += score * self.frequency_weights['task_title']

        # Add co-occurrence scores
        for tag, score in co_occurrence_suggestions:
            combined_scores[tag] += score * self.frequency_weights['existing_tags']

        # Filter by minimum threshold and sort
        filtered_scores = {
            tag: score for tag, score in combined_scores.items()
            if score >= min_similarity_threshold
        }

        sorted_tags = sorted(filtered_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_tags[:top_k]

    def _build_co_occurrence_matrix(self, existing_tags: List[str], user_tag_history: List[str]) -> Dict[Tuple[str, str], float]:
        """
        Build a simple co-occurrence matrix based on user history
        """
        matrix = defaultdict(float)

        # This is a simplified version - in reality, you'd have access to actual co-occurrence data
        # For now, we'll simulate based on user history
        if len(user_tag_history) > 1:
            for i in range(len(user_tag_history)):
                for j in range(i + 1, len(user_tag_history)):
                    tag1 = user_tag_history[i]
                    tag2 = user_tag_history[j]
                    if tag1 != tag2:
                        matrix[(tag1, tag2)] += 1.0
                        matrix[(tag2, tag1)] += 1.0

        # Normalize the matrix values
        max_val = max(matrix.values()) if matrix else 1.0
        if max_val > 0:
            for key in matrix:
                matrix[key] /= max_val

        return matrix

    def _calculate_content_similarity(self, content: str, tag: str) -> float:
        """
        Calculate similarity between content and tag
        """
        content_words = set(content.split())
        tag_words = set(tag.lower().split())

        # Calculate Jaccard similarity
        intersection = len(content_words.intersection(tag_words))
        union = len(content_words.union(tag_words))

        if union == 0:
            return 0.0

        return intersection / union

    def update_strategy_weights(self, new_weights: Dict[str, float]):
        """
        Update the weights for different strategies in hybrid approach
        """
        if self.strategy == SuggestionStrategy.HYBRID:
            self.frequency_weights.update(new_weights)

    def get_suggestion_explanation(self, tag: str, score: float, strategy_used: str) -> str:
        """
        Get an explanation for why a tag was suggested
        """
        explanations = {
            SuggestionStrategy.FREQUENCY_BASED.value: f"The tag '{tag}' was suggested because you frequently use it.",
            SuggestionStrategy.CONTENT_SIMILARITY.value: f"The tag '{tag}' was suggested because it relates to the content of your task.",
            SuggestionStrategy.CO_OCCURRENCE.value: f"The tag '{tag}' was suggested because it often appears with tags you're already using.",
            SuggestionStrategy.HYBRID.value: f"The tag '{tag}' was suggested based on a combination of factors including your usage patterns and task content."
        }

        return explanations.get(strategy_used, f"The tag '{tag}' was suggested with score {score:.2f}.")


class AdvancedTagSuggestionEngine:
    """
    Advanced engine that incorporates temporal aspects, personalization, and learning
    """

    def __init__(self):
        self.algorithms = {
            SuggestionStrategy.FREQUENCY_BASED: TagSuggestionAlgorithm(SuggestionStrategy.FREQUENCY_BASED),
            SuggestionStrategy.CO_OCCURRENCE: TagSuggestionAlgorithm(SuggestionStrategy.CO_OCCURRENCE),
            SuggestionStrategy.CONTENT_SIMILARITY: TagSuggestionAlgorithm(SuggestionStrategy.CONTENT_SIMILARITY),
            SuggestionStrategy.HYBRID: TagSuggestionAlgorithm(SuggestionStrategy.HYBRID)
        }
        self.user_preferences = {}  # Would store per-user preferences
        self.feedback_log = []  # Would store user feedback

    def suggest_tags_with_context(
        self,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_id: str,
        all_available_tags: List[str],
        top_k: int = 5,
        context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Suggest tags with additional context and metadata

        Args:
            task_title: Title of the task
            task_description: Description of the task
            existing_tags: Tags already assigned to the task
            user_id: ID of the user
            all_available_tags: All tags available in the system
            top_k: Number of top suggestions to return
            context: Additional context like due date, project, etc.

        Returns:
            List of dictionaries with tag suggestions and metadata
        """
        # Get user-specific tag history
        user_tag_history = self._get_user_tag_history(user_id)

        # Use hybrid algorithm by default
        suggestions = self.algorithms[SuggestionStrategy.HYBRID].suggest_tags(
            task_title,
            task_description,
            existing_tags,
            user_tag_history,
            all_available_tags,
            top_k
        )

        # Add metadata to each suggestion
        result = []
        for tag, score in suggestions:
            suggestion_data = {
                "tag": tag,
                "score": score,
                "strategy_used": SuggestionStrategy.HYBRID.value,
                "explanation": self.algorithms[SuggestionStrategy.HYBRID].get_suggestion_explanation(
                    tag, score, SuggestionStrategy.HYBRID.value
                ),
                "confidence_level": self._get_confidence_level(score),
                "relevance_factors": self._analyze_relevance_factors(
                    tag, task_title, task_description, existing_tags, user_tag_history
                )
            }
            result.append(suggestion_data)

        return result

    def _get_user_tag_history(self, user_id: str) -> List[str]:
        """
        Get the user's tag usage history
        In a real implementation, this would query the database
        """
        # Placeholder implementation
        # In a real system, this would fetch the user's tag history from the database
        return ["work", "personal", "urgent", "follow-up", "meeting"]

    def _get_confidence_level(self, score: float) -> str:
        """
        Convert score to confidence level
        """
        if score >= 0.8:
            return "very_high"
        elif score >= 0.6:
            return "high"
        elif score >= 0.4:
            return "medium"
        elif score >= 0.2:
            return "low"
        else:
            return "very_low"

    def _analyze_relevance_factors(
        self,
        tag: str,
        task_title: str,
        task_description: str,
        existing_tags: List[str],
        user_tag_history: List[str]
    ) -> Dict[str, float]:
        """
        Analyze different factors contributing to the tag's relevance
        """
        factors = {}

        # Content relevance
        content_relevance = self.algorithms[SuggestionStrategy.CONTENT_SIMILARITY]._calculate_content_similarity(
            f"{task_title} {task_description}".lower(), tag
        )
        factors["content_relevance"] = content_relevance

        # Historical usage
        hist_usage = user_tag_history.count(tag) / len(user_tag_history) if user_tag_history else 0
        factors["historical_usage"] = hist_usage

        # Co-occurrence potential
        co_occurrence_score = 0.0
        for existing_tag in existing_tags:
            if existing_tag != tag:
                # Simulate co-occurrence score
                co_occurrence_score += 0.1  # Placeholder
        co_occurrence_score = min(co_occurrence_score / len(existing_tags) if existing_tags else 0, 1.0)
        factors["co_occurrence_potential"] = co_occurrence_score

        return factors

    def learn_from_feedback(self, user_id: str, task_id: str, selected_tags: List[str], rejected_tags: List[str]):
        """
        Learn from user feedback to improve future suggestions
        """
        feedback_record = {
            "user_id": user_id,
            "task_id": task_id,
            "selected_tags": selected_tags,
            "rejected_tags": rejected_tags,
            "timestamp": datetime.utcnow()
        }

        self.feedback_log.append(feedback_record)

        # In a real implementation, this would update user preferences
        # and adjust the suggestion algorithm based on feedback
        print(f"Learned from user {user_id}'s feedback on task {task_id}")

    def get_personalized_strategy(self, user_id: str) -> SuggestionStrategy:
        """
        Get the best suggestion strategy for a specific user based on their history
        """
        # In a real implementation, this would analyze user's past interactions
        # and determine which strategy works best for them
        return SuggestionStrategy.HYBRID


# Utility functions
def suggest_tags_for_task(
    task_title: str,
    task_description: str,
    existing_tags: List[str],
    user_id: str,
    all_available_tags: List[str],
    top_k: int = 5
) -> List[Dict[str, Any]]:
    """
    Convenience function to suggest tags for a task
    """
    engine = AdvancedTagSuggestionEngine()
    return engine.suggest_tags_with_context(
        task_title,
        task_description,
        existing_tags,
        user_id,
        all_available_tags,
        top_k
    )


def get_smart_tag_suggestions(
    task_title: str,
    task_description: str,
    existing_tags: List[str],
    user_tag_history: List[str],
    all_available_tags: List[str],
    strategy: SuggestionStrategy = SuggestionStrategy.HYBRID,
    top_k: int = 5
) -> List[Tuple[str, float]]:
    """
    Get smart tag suggestions using the specified strategy
    """
    algorithm = TagSuggestionAlgorithm(strategy)
    return algorithm.suggest_tags(
        task_title,
        task_description,
        existing_tags,
        user_tag_history,
        all_available_tags,
        top_k
    )


def calculate_tag_relevance_score(tag: str, task_content: str, user_history: List[str] = None) -> float:
    """
    Calculate a simple relevance score for a tag given task content
    """
    if user_history is None:
        user_history = []

    algorithm = TagSuggestionAlgorithm(SuggestionStrategy.CONTENT_SIMILARITY)
    content_score = algorithm._calculate_content_similarity(task_content.lower(), tag)

    # Factor in user history
    history_score = user_history.count(tag) / len(user_history) if user_history else 0

    # Weighted combination
    final_score = 0.7 * content_score + 0.3 * history_score
    return min(final_score, 1.0)  # Ensure score is between 0 and 1