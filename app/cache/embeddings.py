import streamlit as st
from sentence_transformers import SentenceTransformer

from app.config import MODELS_DIR


@st.cache_resource(show_spinner="Loading embedding model...")
def load_embedding_model():
    return SentenceTransformer("all-MiniLM-L6-v2", cache_folder=MODELS_DIR)
