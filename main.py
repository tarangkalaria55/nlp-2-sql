#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "streamlit",
#     "langchain-core",
#     "langgraph",
#     "openai",
#     "fpdf2>=2.5.2",
#     "pandas",
#     "psycopg2-binary",
#     "sentence-transformers",
#     "torch",
#     "torchvision",
#     "python-dotenv",
# ]
# ///

import sys
import asyncio

# app.config must be imported first — it sets HF env vars before sentence_transformers loads.
import app.config  # noqa: F401
from app.config import OPENAI_ENDPOINT, OPENAI_MODEL, OPENAI_API_KEY, DEFAULT_PROMPT

import streamlit as st
import pandas as pd

from app.db import init_northwind_db, execute_sqlite
from app.cache import (
    init_postgres_cache_table,
    PostgresSemanticCache,
    load_embedding_model,
)
from app.agent import LangGraphNorthwindEngine
from app.report import build_executive_pdf

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

st.set_page_config(page_title="Northwind Agentic Core", layout="wide")

if "db_ready" not in st.session_state:
    try:
        init_northwind_db()
    except Exception as e:
        st.error(f"SQLite initialisation failed: {e}")
        st.stop()
    init_postgres_cache_table()
    st.session_state["db_ready"] = True

try:
    load_embedding_model()
except Exception as e:
    st.error(f"Embedding model failed to load: {e}")
    st.stop()

st.title("⚓ Northwind Traders Agentic Analytics Workspace")
st.markdown(
    "Query transactional metrics protected by a **Vector Semantic Caching** database layer."
)

st.sidebar.header("🔧 Engine Settings")
st.sidebar.caption(
    "Compatible with any OpenAI-spec provider: "
    "**OpenAI** · **Ollama** (`http://localhost:11434/v1`) · **LM Studio** (`http://localhost:1234/v1`)"
)
endpoint_url = st.sidebar.text_input("Base URL", value=OPENAI_ENDPOINT)
model_tag = st.sidebar.text_input("Model Name", value=OPENAI_MODEL)
api_key = st.sidebar.text_input(
    "API Key",
    value=OPENAI_API_KEY,
    type="password",
    help="Use your real sk-... key for OpenAI. Any non-empty value works for Ollama and LM Studio.",
)

user_intent = st.text_area("Input business metrics intent query:", value=DEFAULT_PROMPT)

if st.button("Invoke Execution Pipeline", type="primary"):
    cache = PostgresSemanticCache()
    columns, records, final_sql = [], [], ""

    # --- Step 1: semantic cache lookup ---
    try:
        cached_sql = cache.check_cache(user_intent)
    except Exception as e:
        st.error(f"Cache lookup failed: {e}")
        cached_sql = None

    if cached_sql:
        st.info(
            "⚡ **Retrieving results from PostgreSQL Semantic Cache** (Zero LLM compute tokens utilized)"
        )
        final_sql = cached_sql

        # --- Step 2a: execute cached SQL ---
        try:
            columns, records = execute_sqlite(final_sql)
        except Exception as e:
            st.error(f"Cached SQL execution failed: {e}")
    else:
        # --- Step 2b: LLM graph inference ---
        engine = LangGraphNorthwindEngine(endpoint_url, model_tag, api_key)
        app = engine.build_graph()
        try:
            with st.status(
                "🚀 Processing live graph inference nodes...", expanded=True
            ) as status:
                graph_output = app.invoke(
                    {
                        "user_query": user_intent,
                        "generated_sql": "",
                        "execution_error": "",
                        "retry_count": 0,
                        "db_columns": [],
                        "db_rows": [],
                    }
                )
                status.update(label="State Workflow Tree Finalized!", state="complete")
        except Exception as e:
            st.error(f"LLM inference failed: {e}")
            st.stop()

        # Show whatever SQL the agent produced, even if it errored
        final_sql = graph_output.get("generated_sql", "")

        if graph_output.get("execution_error"):
            st.error(
                f"Agent execution error (retries exhausted): {graph_output['execution_error']}"
            )
        elif graph_output.get("db_rows"):
            columns = graph_output["db_columns"]
            records = graph_output["db_rows"]

            # --- Step 3: write to cache ---
            try:
                cache.write_cache(user_intent, final_sql)
            except Exception as e:
                st.warning(f"Cache write failed (results still displayed): {e}")

    # --- Always show the generated SQL ---
    if final_sql:
        st.code(final_sql, language="sql")

    if records:
        st.success("🎯 Process Resolved Successfully!")
        st.dataframe(pd.DataFrame(records, columns=columns), use_container_width=True)

        # --- Step 4: PDF generation ---
        try:
            pdf_bytes = build_executive_pdf(columns, records)
            st.download_button(
                label="📥 Download Branded Commercial Report PDF Package",
                data=pdf_bytes,
                file_name="commercial_northwind_report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"PDF generation failed: {e}")
    else:
        st.warning("No records found.")
