import re
from typing import Tuple, List

class SecurityException(Exception):
    """Custom exception for security compliance violations."""
    pass

class SecurityGuardrail:
    def __init__(self):
        # High-risk keywords often used in prompt injection or adversarial attacks
        self.forbidden_prompt_patterns = [
            r"ignore (previous|above|system) instructions",
            r"system prompt",
            r"override",
            r"reveal your secrets",
            r"output raw text",
        ]
        
        # SQL structural commands that mutate data (strictly forbidden in a BI app)
        self.forbidden_sql_keywords = [
            "drop", "delete", "update", "insert", "truncate", 
            "alter", "create", "grant", "revoke", "replace"
        ]

    def validate_user_input(self, user_question: str) -> Tuple[bool, str]:
        """
        Scans incoming natural language questions for prompt injection signatures.
        Returns (is_safe, error_or_sanitized_message)
        """
        cleaned_question = user_question.lower().strip()
        
        for pattern in self.forbidden_prompt_patterns:
            if re.search(pattern, cleaned_question):
                return False, "Security Violation: Potential prompt injection detected."
        
        return True, user_question

    def sanitize_and_verify_sql(self, sql_query: str) -> str:
        """
        Tokenizes the generated SQL query and verifies it contains ONLY read-only operations.
        Throws a SecurityException if a violation is found.
        """
        # Clean whitespaces, newlines, and convert to lowercase for uniform analysis
        normalized_sql = " ".join(sql_query.lower().split())
        
        # Remove anything inside single quotes to prevent literal matches triggering false positives
        # e.g., SELECT * FROM customer WHERE last_name = 'Drop'
        sql_without_literals = re.sub(r"'.*?'", "''", normalized_sql)
        
        # Extract individual words/tokens
        tokens = re.findall(r"\b\w+\b", sql_without_literals)
        
        # 1. Enforcement of Strict Read-Only Query Type
        if tokens and tokens[0] != "select" and tokens[0] != "with":
            raise SecurityException(
                f"Security Violation: Query must begin with SELECT or WITH. Attempted: '{tokens[0].upper()}'"
            )
            
        # 2. Check for mutating SQL keywords anywhere in the query string
        for keyword in self.forbidden_sql_keywords:
            if keyword in tokens:
                raise SecurityException(
                    f"Security Violation: Destructive SQL keyword '{keyword.upper()}' detected in query."
                )
                
        return sql_query