### project/streamlit_app.py
import streamlit as tf
import pandas as pd
import json
import os
from executor import PipelineExecutor

# Configure Page Blueprint
tf.set_page_config(
    page_title="Text-to-SQL Prompt Chain Pipeline",
    page_icon="🧬",
    layout="wide"
)

tf.title("🧬 Text-to-SQL Prompt Chain Engine")
tf.markdown(
    "A pure vanilla Python Text-to-SQL execution engine built with a strict sequential "
    "**Prompt Chaining Flow** using **Gemini 3.1 Flash-Lite**."
)
tf.divider()

# Initialize the persistent pipeline executor session state object
if "pipeline" not in tf.session_state:
    with tf.spinner("Booting database links and initializing engine state..."):
        tf.session_state.pipeline = PipelineExecutor()

# Initialize Chat Message History Cache States
if "messages" not in tf.session_state:
    tf.session_state.messages = []


# Sidebar panel layout for auditing the system metrics log
tf.sidebar.header("📋 Pipeline Audit Trail Logs")
if tf.sidebar.button("Refresh Execution Metrics Log"):
    log_file_path = os.path.join("logs", "query_logs.json")
    if os.path.exists(log_file_path):
        try:
            with open(log_file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    logs = json.loads(content)
                    tf.sidebar.success(f"Loaded {len(logs)} historic executions!")
                    tf.sidebar.json(logs[::-1][:5])  # Show the 5 most recent records
                else:
                    tf.sidebar.warning("Log file exists but it is currently empty.")
        except json.JSONDecodeError:
            tf.sidebar.error("Could not parse logs. The file contains invalid or incomplete JSON data.")
    else:
        tf.sidebar.warning("No metrics logged yet. Fire a query to begin auditing.")







# Display historical chat strings
for message in tf.session_state.messages:
    with tf.chat_message(message["role"]):
        tf.markdown(f"**{message['content']}**" if message["role"] == "user" else message["content"])
        if "sql" in message:
            tf.code(message["sql"], language="sql")
        if "df" in message and not message["df"].empty:
            tf.dataframe(message["df"], use_container_width=True)

# Ingest new live user query entries
if user_input := tf.chat_input("Ask a question about ClassicModels data (e.g., 'List all products'):"):
    
    # 1. Append and render the user's inquiry string
    tf.session_state.messages.append({"role": "user", "content": user_input})
    with tf.chat_message("user"):
        tf.markdown(user_input)

    # 2. Process query through our Prompt Chain Orchestrator
    with tf.chat_message("assistant"):
        sql_display_placeholder = tf.empty()
        status_placeholder = tf.empty()
        table_placeholder = tf.empty()
        
        with tf.spinner("Executing pipeline prompt chains (Decompose -> Generate -> Validate -> Run)..."):
            response = tf.session_state.pipeline.run_pipeline(user_input)
        
       # 3. Read status flags safely from logs to check if a retry occurred under the hood
        retry_triggered = False
        log_file_path = os.path.join("logs", "query_logs.json")
        if os.path.exists(log_file_path):
            try:
                with open(log_file_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        logs = json.loads(content)
                        if logs:
                            retry_triggered = logs[-1].get("retry_loop_triggered", False)
            except json.JSONDecodeError:
                # Fallback gracefully without crashing the UI if a race condition makes the file temporarily unreadable
                retry_triggered = False

        # 4. Render outputs dynamically to the front-end layout
        sql_display_placeholder.markdown("#### 🛠️ Generated Case-Sensitive SQL:")
        sql_display_placeholder.code(response["sql"], language="sql")
        
        if response["status"] == "success":
            status_text = "✅ **Success!** Execution finalized cleanly."
            if retry_triggered:
                status_text += " *(Self-Correction Retry Loop was triggered to patch a database error)*"
            status_placeholder.info(status_text)
            
            # Convert raw rows output into an interactive dataframe object
            if response["result"]:
                df_results = pd.DataFrame(response["result"])
                table_placeholder.dataframe(df_results, use_container_width=True)
            else:
                df_results = pd.DataFrame()
                table_placeholder.warning("Query executed successfully but returned 0 rows.")
        else:
            df_results = pd.DataFrame()
            status_placeholder.error("❌ **Pipeline Aborted:** The generated query violated security policies or failed final database compilation.")

        # 5. Cache whole response block structures into history trace variables
        tf.session_state.messages.append({
            "role": "assistant",
            "content": f"Pipeline status outcome: **{response['status'].upper()}**",
            "sql": response["sql"],
            "df": df_results
        })