### project/sql_generator.py
import os
import json
import logging
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Import our isolated prompt templates
from prompts.templates import (
    DECOMPOSE_SYSTEM_PROMPT,
    GENERATION_SYSTEM_PROMPT,
    SELF_CORRECTION_SYSTEM_PROMPT
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
load_dotenv()

# Strict validation schema matching Task 2 guidelines
class QueryDecompositionModel(BaseModel):
    intent: str = Field(description="What is being asked / action verb + target subject statement.")
    tables: str = Field(description="Comma-separated list of database tables involved. Case-sensitive.")
    columns: str = Field(description="Comma-separated list of exact case-sensitive column attributes needed.")
    filters: str = Field(description="The logical constraint condition. Use double quotes for camelCase headers. Write 'None' if empty.")
    joins: str = Field(description="Primary-key to Foreign-key join paths if multi-table. Write 'None' if empty.")

class SQLGenerator:
    def __init__(self):
        gemini_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("MODEL_NAME", "gemini-3.1-flash-lite")
        
        if not gemini_key:
            raise ValueError("CRITICAL API ERROR: GEMINI_API_KEY is missing from the environment configuration.")
            
        # Initialize the official Google GenAI Client wrapper
        self.client = genai.Client(api_key=gemini_key)

    def decompose_query(self, natural_language_question: str) -> dict:
        """Call 1: Breaks down natural language into structured JSON elements."""
        logging.info(f"LLM Call 1 - Decomposing query input: '{natural_language_question}'")
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=f"Decompose this question:\n{natural_language_question}",
                config=types.GenerateContentConfig(
                    system_instruction=DECOMPOSE_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=QueryDecompositionModel,
                    temperature=0.0  # Force maximum deterministic extraction accuracy
                ),
            )
            return json.loads(response.text)
        except Exception as e:
            logging.error(f"Decomposition LLM call aborted: {e}")
            return {
                "intent": "ERROR", "tables": "ERROR", "columns": "ERROR",
                "filters": "None", "joins": "None"
            }

    def generate_sql(self, decomposed_json: dict) -> str:
        """Call 2: Translates the structured JSON blueprint into case-sensitive PostgreSQL SELECT code."""
        logging.info("LLM Call 2 - Generating PostgreSQL SELECT statement...")
        
        user_content = f"Decomposed Structural Metadata:\n{json.dumps(decomposed_json, indent=2)}"
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=user_content,
                config=types.GenerateContentConfig(
                    system_instruction=GENERATION_SYSTEM_PROMPT,
                    temperature=0.0  # Keep logic strictly locked to schema parameters
                ),
            )
            # Standardize and clean up response text output boundaries
            sql_query = response.text.strip()
            
            # Defensive post-cleaning to remove markdown wrappers if the model ignores system parameters
            if sql_query.startswith("```sql"):
                sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
            elif sql_query.startswith("```"):
                sql_query = sql_query.split("```")[1].split("```")[0].strip()
                
            return sql_query.replace(";", "")  # Strip trailing semicolons for cleaner runner execution
        except Exception as e:
            logging.error(f"SQL Generation LLM call aborted: {e}")
            return ""

    def self_correct_sql(self, original_sql: str, database_error_message: str) -> str:
        """Call 3: Self-Correction step. Analyzes the runtime error and writes a fixed SQL string."""
        logging.info("LLM Call 3 - Execution failure registered. Running auto-repair cycle...")
        
        user_content = (
            f"Broken SQL Query executed:\n{original_sql}\n\n"
            f"PostgreSQL Database Engine Runtime Error Context:\n{database_error_message}"
        )
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=user_content,
                config=types.GenerateContentConfig(
                    system_instruction=SELF_CORRECTION_SYSTEM_PROMPT,
                    temperature=0.0
                ),
            )
            fixed_sql = response.text.strip()
            
            if fixed_sql.startswith("```sql"):
                fixed_sql = fixed_sql.split("```sql")[1].split("```")[0].strip()
            elif fixed_sql.startswith("```"):
                fixed_sql = fixed_sql.split("```")[1].split("```")[0].strip()
                
            return fixed_sql.replace(";", "")
        except Exception as e:
            logging.error(f"Self-Correction LLM call aborted: {e}")
            return original_sql

# Simple verification unit run context
if __name__ == "__main__":
    generator = SQLGenerator()
    test_json = generator.decompose_query("List all productNames and their buyPrice metrics")
    print("Decomposed Blueprint Output:\n", json.dumps(test_json, indent=2))
    
    test_sql = generator.generate_sql(test_json)
    print("\nGenerated Case-Sensitive SQL output:\n", test_sql)