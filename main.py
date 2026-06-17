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

# config must be imported first — it sets HF env vars before sentence_transformers loads.
import config  # noqa: F401
from config import OPENAI_ENDPOINT, OPENAI_MODEL, OPENAI_API_KEY, DEFAULT_PROMPT

import streamlit as st
import pandas as pd

from db import init_northwind_db, execute_sqlite
from cache import (
    init_postgres_cache_table,
    PostgresSemanticCache,
    _load_embedding_model,
)
from agent import LangGraphNorthwindEngine
from pdf import build_executive_pdf

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

st.set_page_config(page_title="Northwind Agentic Core", layout="wide")

if "db_ready" not in st.session_state:
    init_northwind_db()
    init_postgres_cache_table()
    st.session_state["db_ready"] = True

_load_embedding_model()  # warm the cache_resource on every page load (no-op after first run)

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
    cached_sql = cache.check_cache(user_intent)

    columns, records, final_sql = [], [], ""

    if cached_sql:
        st.info(
            "⚡ **Retrieving results from PostgreSQL Semantic Cache** (Zero LLM compute tokens utilized)"
        )
        final_sql = cached_sql
        try:
            columns, records = execute_sqlite(final_sql)
        except Exception as e:
            st.error(f"Failed to execute cached query structure: {e}")
    else:
        engine = LangGraphNorthwindEngine(endpoint_url, model_tag, api_key)
        app = engine.build_graph()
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

        if not graph_output["execution_error"] and graph_output["db_rows"]:
            final_sql = graph_output["generated_sql"]
            columns = graph_output["db_columns"]
            records = graph_output["db_rows"]
            cache.write_cache(user_intent, final_sql)

    if records:
        st.success("🎯 Process Resolved Successfully!")
        st.code(final_sql, language="sql")
        st.dataframe(pd.DataFrame(records, columns=columns), width="stretch")
        pdf_bytes = build_executive_pdf(columns, records)
        st.download_button(
            label="📥 Download Branded Commercial Report PDF Package",
            data=pdf_bytes,
            file_name="commercial_northwind_report.pdf",
            mime="application/pdf",
            width="stretch",
        )
    else:
        st.warning("No records matched the request parameters.")
