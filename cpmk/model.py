"""Pemuatan model dan encoding teks (E5). Tanpa dependensi Streamlit."""
import numpy as np
from sentence_transformers import SentenceTransformer


def load_model(model_path: str) -> SentenceTransformer:
    return SentenceTransformer(model_path)


def encode_texts(model, texts) -> np.ndarray:
    """Encode dengan prefix "query: " (format E5); hasil ternormalisasi -> dot product = cosine."""
    inputs = ["query: " + t.strip() for t in texts]
    return np.asarray(model.encode(inputs, normalize_embeddings=True, batch_size=32))
