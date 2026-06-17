import psycopg2
import streamlit as st
from sentence_transformers import SentenceTransformer

from config import PG_URI, MODELS_DIR


def init_postgres_cache_table():
    try:
        conn = psycopg2.connect(PG_URI)
        cursor = conn.cursor()
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS llm_semantic_cache (
                cache_id BIGSERIAL PRIMARY KEY,
                raw_prompt TEXT NOT NULL,
                cached_response TEXT NOT NULL,
                prompt_embedding VECTOR(384) NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
        """)
        # HNSW index for cosine similarity search at scale
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cache_embedding ON llm_semantic_cache USING hnsw (prompt_embedding vector_cosine_ops);"
        )
        conn.commit()
        cursor.close()
        conn.close()
        st.sidebar.success("🔗 Connected to PostgreSQL (pgvector Cache Active)")
    except Exception as e:
        print(e)
        st.sidebar.warning(
            "⚠️ PostgreSQL Cache Offline. Falling back to active real-time generation."
        )
        st.sidebar.info(
            "Run `docker compose up -d` with pgvector configuration to resolve."
        )


@st.cache_resource(show_spinner="Loading embedding model...")
def _load_embedding_model():
    return SentenceTransformer("all-MiniLM-L6-v2", cache_folder=MODELS_DIR)


class PostgresSemanticCache:
    def __init__(self):
        try:
            self.embedding_model = _load_embedding_model()
            self.enabled = True
        except Exception as e:
            self.enabled = False
            st.error(f"Error loading local SentenceTransformer model: {e}")

    def check_cache(self, user_prompt: str, threshold=0.88) -> str | None:
        """Returns a cached SQL response if a semantically similar prompt exists."""
        if not self.enabled:
            return None
        try:
            vector_embedding = self.embedding_model.encode(user_prompt).tolist()
            conn = psycopg2.connect(PG_URI)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT cached_response, 1 - (prompt_embedding <=> %s::vector) AS similarity
                FROM llm_semantic_cache
                WHERE 1 - (prompt_embedding <=> %s::vector) >= %s
                ORDER BY similarity DESC LIMIT 1;
                """,
                (vector_embedding, vector_embedding, threshold),
            )
            match = cursor.fetchone()
            cursor.close()
            conn.close()
            if match:
                st.toast(
                    f"🎯 Cache Hit! Match Similarity Score: {match[1]:.2%}", icon="🔥"
                )
                return match[0]
        except Exception:
            pass
        return None

    def write_cache(self, user_prompt: str, sql_response: str):
        if not self.enabled:
            return
        try:
            vector_embedding = self.embedding_model.encode(user_prompt).tolist()
            conn = psycopg2.connect(PG_URI)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO llm_semantic_cache (raw_prompt, cached_response, prompt_embedding) VALUES (%s, %s, %s);",
                (user_prompt, sql_response, vector_embedding),
            )
            conn.commit()
            cursor.close()
            conn.close()
            st.toast("💾 Query written to vector cache successfully.", icon="📁")
        except Exception:
            pass
