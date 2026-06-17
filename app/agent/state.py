from typing import TypedDict, List, Any


class AgentState(TypedDict):
    user_query: str
    generated_sql: str
    execution_error: str
    retry_count: int
    db_columns: List[str]
    db_rows: List[Any]
