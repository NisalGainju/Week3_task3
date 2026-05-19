### project/validator.py
import re
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

class SQLValidator:
    @staticmethod
    def validate_select_only(sql_string: str) -> tuple[bool, str]:
        """Scans the SQL query to guarantee it is read-only and free of destructive statements.
        
        Returns:
            tuple: (is_valid: bool, error_message: str)
        """
        if not sql_string or not sql_string.strip():
            return False, "Query verification failed: SQL string block is completely empty."

        # Normalize casing and clean up structural whitespace spacing boundaries
        clean_sql = sql_string.strip().upper()

        # Rule 1: Guard rule ensuring the extraction starts strictly with a read-only SELECT verb
        if not clean_sql.startswith("SELECT"):
            return False, "Security Violation: Query expression must begin strictly with a 'SELECT' statement."

        # Rule 2: Blacklisted destructive command keyword configurations
        forbidden_keywords = [
            r"\bDELETE\b", 
            r"\bDROP\b", 
            r"\bUPDATE\b", 
            r"\bINSERT\b", 
            r"\bALTER\b", 
            r"\bTRUNCATE\b", 
            r"\bGRANT\b", 
            r"\bREVOKE\b"
        ]

        # Scan the entire query string block for any forbidden keyword matches
        for pattern in forbidden_keywords:
            if re.search(pattern, clean_sql):
                keyword_match = pattern.replace(r"\b", "")
                logging.warning(f"Security Alert: Blocked unauthorized DML/DDL keyword token: '{keyword_match}'")
                return False, f"Security Violation: Unauthorized SQL command token structure discovered ('{keyword_match}'). Execution aborted."

        # If it passes both criteria, approve the query string
        return True, ""

# Verification code block to manually run test scenarios
if __name__ == "__main__":
    validator = SQLValidator()
    
    # Test Scenario 1: Expected Valid select path
    valid_test = 'SELECT "productName" FROM "products" WHERE "buyPrice" > 50'
    is_ok, msg = validator.validate_select_only(valid_test)
    print(f"Test 1 - Is Valid: {is_ok} | Log Message: '{msg}'")

    # Test Scenario 2: Unauthorized Destructive injection path
    malicious_test = 'SELECT "customerName" FROM "customers"; DROP TABLE "orders";'
    is_ok, msg = validator.validate_select_only(malicious_test)
    print(f"Test 2 - Is Valid: {is_ok} | Log Message: '{msg}'")