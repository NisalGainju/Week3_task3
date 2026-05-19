### project/executor.py
import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv
import time

from database import DatabaseManager
from sql_generator import SQLGenerator
from validator import SQLValidator

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
load_dotenv()

class PipelineExecutor:
    def __init__(self):
        self.db = DatabaseManager()
        self.generator = SQLGenerator()
        self.validator = SQLValidator()
        self.log_filepath = os.path.join("logs", "query_logs.json")
        os.makedirs(os.path.dirname(self.log_filepath), exist_ok=True)

    def _append_to_logs(self, log_entry: dict):
        """Appends the structured pipeline metric record safely to the JSON log file."""
        log_records = []
        if os.path.exists(self.log_filepath):
            try:
                with open(self.log_filepath, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        log_records = json.loads(content)
            except Exception as e:
                logging.error(f"Failed to read log file: {e}")

        log_records.append(log_entry)
        try:
            with open(self.log_filepath, "w", encoding="utf-8") as f:
                json.dump(log_records, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logging.error(f"Failed writing payload to logs/query_logs.json: {e}")

    def run_pipeline(self, natural_language_question: str, ground_truth_data: list = None) -> dict:
        """Executes the prompt chaining sequence logic with up to 3 self-correction retries.
           Retries if the query crashes OR if the result doesn't match the ground truth.
        """
        start_time = datetime.utcnow().isoformat() + "Z"
        status = "failed"
        retry_count = 0
        retry_loop_triggered = False
        execution_results = []
        error_notes = "None"
        
        # Step 1: Decomposition Call
        decomposed_blueprint = self.generator.decompose_query(natural_language_question)
        
        # Step 2: Generation Call
        current_sql = self.generator.generate_sql(decomposed_blueprint)
        initial_generated_sql = current_sql 

        max_retries = 3
        
        for attempt in range(1, max_retries + 1):
            # Run security firewall checks
            is_safe, validation_error = self.validator.validate_select_only(current_sql)
            if not is_safe:
                error_notes = f"Validation Rejected on Attempt {attempt}: {validation_error}"
                break 
            
            try:
                logging.info(f"Execution Attempt {attempt}/{max_retries} against database...")
                execution_results = self.db.execute_query(current_sql)
                
                # 🚀 CRITICAL CORRECTION: If ground truth is provided, verify data matching right here!
                if ground_truth_data is not None:
                    # Deep compare the two JSON structures
                    str_generated = json.dumps(execution_results, sort_keys=True)
                    str_ground = json.dumps(ground_truth_data, sort_keys=True)
                    
                    if str_generated != str_ground:
                        # Force a mismatch exception to kick the execution into the retry block!
                        raise ValueError("Generated query results do not match expected ground-truth dataset layout.")

                # If it passes matching or no ground truth is provided, it's a true success
                status = "success"
                error_notes = "None" if attempt == 1 else f"Resolved on retry attempt {attempt-1}"
                break  
                
            except Exception as current_error:
                retry_loop_triggered = True
                retry_count = attempt
                error_msg = str(current_error)
                logging.warning(f"Attempt {attempt} failed evaluation: {error_msg}")
                
                if attempt < max_retries:
                    logging.info(f"🔄 Initiating auto-repair iteration {attempt}/{max_retries}...")
                    # Pass the error back to the LLM self-correction prompt to adjust columns/sorting
                    current_sql = self.generator.self_correct_sql(current_sql, error_msg)
                    time.sleep(2.0)
                else:
                    error_notes = f"Failed final data calibration after {max_retries} retries. Error: {error_msg}"

        # Step 6: Format Output Structure
        pipeline_output = {
            "question": natural_language_question,
            "sql": current_sql,
            "result": execution_results,
            "status": status
        }

        # Log entry creation...
        log_payload = {
            "timestamp": start_time,
            "question": natural_language_question,
            "initial_generated_sql": initial_generated_sql,
            "final_executed_sql": current_sql,
            "retry_loop_triggered": retry_loop_triggered,
            "total_retries_attempted": retry_count,
            "pipeline_status_outcome": status,
            "runtime_error_logs": error_notes,
            "returned_rows_count": len(execution_results)
        }
        self._append_to_logs(log_payload)
        return pipeline_output