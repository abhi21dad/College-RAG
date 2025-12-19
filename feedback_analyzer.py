
import csv
import os
import logging
from typing import List, Dict, Any, Optional
from collections import Counter
import re

LOG_FILE = "feedback_log.csv"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class FeedbackAnalyzer:
    """Analyzes feedback to extract insights for improving RAG responses."""
    
    def __init__(self):
        self.feedback_data = []
        self.load_feedback()
    
    def load_feedback(self):
        """Loads feedback data from CSV file."""
        if not os.path.exists(LOG_FILE):
            logging.warning(f"Feedback log file not found: {LOG_FILE}")
            return
        
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.feedback_data.append(row)
            logging.info(f"Loaded {len(self.feedback_data)} feedback entries")
        except Exception as e:
            logging.error(f"Error loading feedback: {e}")
    
    def get_similar_negative_feedback(self, question: str, threshold: int = 2) -> List[Dict[str, Any]]:
        """
        Finds negative feedback for similar questions.
        Returns feedback entries that might be relevant to the current question.
        """
        if not self.feedback_data:
            return []
        
        
        question_lower = question.lower()
        question_words = set(re.findall(r'\b\w+\b', question_lower))
        
        similar_feedback = []
        for entry in self.feedback_data:
            if entry.get('rating', '').lower() == 'negative':
                entry_question = entry.get('question', '').lower()
                entry_words = set(re.findall(r'\b\w+\b', entry_question))
                
                
                common_words = question_words.intersection(entry_words)
                if len(common_words) >= threshold:
                    similar_feedback.append(entry)
        
        return similar_feedback[:5]  
    
    def get_positive_examples(self, question: str, limit: int = 3) -> List[Dict[str, Any]]:
        """
        Gets positive feedback examples that might be relevant to the current question.
        These can be used as few-shot examples.
        """
        if not self.feedback_data:
            return []
        
        question_lower = question.lower()
        question_words = set(re.findall(r'\b\w+\b', question_lower))
        
        positive_examples = []
        for entry in self.feedback_data:
            if entry.get('rating', '').lower() == 'positive':
                entry_question = entry.get('question', '').lower()
                entry_words = set(re.findall(r'\b\w+\b', entry_question))
                
                common_words = question_words.intersection(entry_words)
                if len(common_words) >= 2:  # At least 2 common words
                    positive_examples.append(entry)
        
        
        positive_examples.sort(
            key=lambda x: len(set(re.findall(r'\b\w+\b', x.get('question', '').lower())).intersection(question_words)),
            reverse=True
        )
        
        return positive_examples[:limit]
    
    def extract_common_issues(self) -> List[str]:
        """Extracts common issues mentioned in negative feedback."""
        if not self.feedback_data:
            return []
        
        negative_feedback = [entry for entry in self.feedback_data if entry.get('rating', '').lower() == 'negative']
        if not negative_feedback:
            return []
        
        
        text_feedbacks = [entry.get('text_feedback', '') for entry in negative_feedback if entry.get('text_feedback', '')]
        
        
        issue_patterns = {
            'incomplete': ['incomplete', 'missing', 'not enough', 'lacks'],
            'inaccurate': ['wrong', 'incorrect', 'inaccurate', 'error', 'mistake'],
            'unclear': ['unclear', 'confusing', 'hard to understand', 'vague'],
            'irrelevant': ['irrelevant', 'not related', 'doesn\'t answer', 'off topic'],
            'too verbose': ['too long', 'verbose', 'wordy', 'repetitive'],
            'too brief': ['too short', 'brief', 'not detailed', 'needs more']
        }
        
        issues_found = []
        for pattern, keywords in issue_patterns.items():
            count = sum(1 for feedback in text_feedbacks 
                        if any(keyword in feedback.lower() for keyword in keywords))
            if count > 0:
                issues_found.append(f"{pattern} ({count} mentions)")
        
        return issues_found
    
    def get_feedback_insights(self, question: str) -> Dict[str, Any]:
        """
        Gets comprehensive feedback insights for a given question.
        Returns insights that can be used to improve the response.
        """
        insights = {
            'similar_negative_feedback': self.get_similar_negative_feedback(question),
            'positive_examples': self.get_positive_examples(question),
            'common_issues': self.extract_common_issues(),
            'has_negative_history': len(self.get_similar_negative_feedback(question)) > 0,
            'has_positive_history': len(self.get_positive_examples(question)) > 0
        }
        
        return insights
    
    def get_improvement_suggestions(self, question: str) -> str:
        """
        Generates improvement suggestions based on past feedback.
        Returns a string with suggestions for the LLM prompt.
        """
        insights = self.get_feedback_insights(question)
        suggestions = []
        
        if insights['has_negative_history']:
            negative_count = len(insights['similar_negative_feedback'])
            suggestions.append(
                f"⚠️ Note: {negative_count} similar question(s) received negative feedback. "
                f"Be extra careful to provide accurate and complete answers."
            )
            
            
            text_feedbacks = [
                entry.get('text_feedback', '') 
                for entry in insights['similar_negative_feedback'] 
                if entry.get('text_feedback', '')
            ]
            if text_feedbacks:
                common_issues = ', '.join(text_feedbacks[:2])  # Top 2 issues
                suggestions.append(f"Previous feedback mentioned: {common_issues}")
        
        if insights['has_positive_history']:
            positive_count = len(insights['positive_examples'])
            suggestions.append(
                f"✅ {positive_count} similar question(s) received positive feedback. "
                f"Consider using a similar approach."
            )
        
        if insights['common_issues']:
            suggestions.append(
                f"Common issues to avoid: {', '.join(insights['common_issues'])}"
            )
        
        return " ".join(suggestions) if suggestions else ""


_feedback_analyzer = None

def get_feedback_analyzer() -> FeedbackAnalyzer:
    """Returns a singleton instance of FeedbackAnalyzer."""
    global _feedback_analyzer
    if _feedback_analyzer is None:
        _feedback_analyzer = FeedbackAnalyzer()
    return _feedback_analyzer


