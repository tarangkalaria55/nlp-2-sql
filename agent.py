import logging
from pathlib import Path
from typing import TypedDict, List, Dict, Any, Literal

import streamlit as st
from openai import OpenAI
from langgraph.graph import StateGraph, END

from config import _WRITE_GUARD, _SQL_FENCE
from db import execute_sqlite

OKF_NORTHWIND_SCHEMA = (Path(__file__).parent / "northwind_schema.txt").read_text(
    encoding="utf-8"
)


class AgentState(TypedDict):
    user_query: str
    generated_sql: str
    execution_error: str
    retry_count: int
    db_columns: List[str]
    db_rows: List[Any]


class LangGraphNorthwindEngine:
    def __init__(self, endpoint: str, model: str, api_key: str):
        self.client = OpenAI(base_url=endpoint, api_key=api_key)
        self.model = model

    def generate_sql_node(self, state: AgentState) -> Dict[str, Any]:
        st.write(
            "🤖 *Graph Node: Consulting OKF schema & generating raw SQL execution strings...*"
        )

        system_rules = (
            "You are an expert SQL DBA. Reply ONLY with functional SQL.\n"
            "CRITICAL SCHEMA RULES:\n"
            "1. You can only use SELECT statements. Never issue INSERT/UPDATE/DELETE.\n"
            "2. 'CategoryName' lives ONLY in the 'Categories' table. It does not exist in 'Products'.\n"
            "3. If you need to filter by a category name, you MUST perform an INNER JOIN with the 'Categories' table using 'CategoryID' to link them.\n"
            "   (e.g. INNER JOIN Categories C ON P.CategoryID = C.CategoryID WHERE C.CategoryName = 'Beverages')\n"
            "4. NEVER use 'P.CategoryName', 'p.CategoryName', or 'Products.CategoryName'. This is a fatal schema error.\n"
            "5. Prefix every column with its table shortcut to guarantee precision.\n"
            "6. Return raw text syntax without using markdown block tick formatting wrappers."
        )
        user_message = f"CONTEXT SCHEMA:\n{OKF_NORTHWIND_SCHEMA}\n\nUSER PROMPT REQUEST: {state['user_query']}\n\n"
        if state["execution_error"]:
            user_message += (
                f"⚠️ RECOVERY DIRECTIVE:\n"
                f"Your previous attempt threw an internal database syntax exception:\n"
                f"'{state['execution_error']}'\n\n"
                f"Check if you tried to query 'P.CategoryName' or 'Products.CategoryName'. "
                f"Remember, 'CategoryName' exists ONLY inside the 'Categories' table! "
                f"You MUST JOIN the 'Categories' table on 'CategoryID' to filter or select 'CategoryName'.\n"
                f"Please correct this schema mapping error and output the patched SQL now.\n"
            )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_rules},
                {"role": "user", "content": f"{user_message}SQL:"},
            ],
            temperature=0.0,
        )
        raw = response.choices[0].message.content.strip()
        fence_match = _SQL_FENCE.search(raw)
        sql = fence_match.group(1).strip() if fence_match else raw
        logging.debug("Generated SQL: %s", sql)
        return {"generated_sql": sql, "retry_count": state["retry_count"] + 1}

    def validate_and_execute_node(self, state: AgentState) -> Dict[str, Any]:
        st.write(
            "💾 *Graph Node: Validating read-only constraints in execution sandbox...*"
        )
        sql = state["generated_sql"].strip()

        if _WRITE_GUARD.search(sql):
            return {
                "execution_error": "Security Guardrail Exception: Modification statements are blocked."
            }

        try:
            columns, rows = execute_sqlite(sql)
            return {"db_columns": columns, "db_rows": rows, "execution_error": ""}
        except Exception as e:
            return {"execution_error": str(e)}

    @staticmethod
    def router_conditional_edge(state: AgentState) -> Literal["generate_sql", "end"]:
        if state["execution_error"] and state["retry_count"] < 3:
            return "generate_sql"
        return "end"

    def build_graph(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("generate_sql", self.generate_sql_node)
        workflow.add_node("validate_execute", self.validate_and_execute_node)
        workflow.set_entry_point("generate_sql")
        workflow.add_edge("generate_sql", "validate_execute")
        workflow.add_conditional_edges(
            "validate_execute",
            self.router_conditional_edge,
            {"generate_sql": "generate_sql", "end": END},
        )
        return workflow.compile()
