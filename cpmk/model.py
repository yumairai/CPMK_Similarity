
"""Memuat model (bi-encoder E5 atau cross-encoder) dan menghitung kemiripan."""

import threading

import numpy as np
import torch
from sentence_transformers import CrossEncoder, SentenceTransformer, models
from transformers import AutoConfig

import streamlit as st

MAX_SEQ_LENGTH = 256


# from_pretrained tidak aman dijalankan paralel, jadi pemuatan bergantian
_LOAD_LOCK = threading.Lock()

def get_hf_token():
    try:
        return st.secrets.get("HF_TOKEN", None)
    except Exception:
        return None

def load_model(model_path: str):
    hf_token = get_hf_token()
    with _LOAD_LOCK:
        return _load_model(model_path, hf_token)


def _load_model(model_path: str, hf_token: str):
    """Cross-encoder dikenali dari arsitekturnya; selain itu bi-encoder dengan Mean Pooling."""
    architectures = AutoConfig.from_pretrained(
        model_path,
        token=hf_token,
    ).architectures or []
    if any(a.endswith("ForSequenceClassification") for a in architectures):
        # skor mentah (tanpa sigmoid) dan max_length 192, sama seperti saat training di notebook
        return CrossEncoder(model_path, max_length=192, activation_fn=torch.nn.Identity())

    # Muat komponen Transformer
    word = models.Transformer(
        model_path,
        max_seq_length=MAX_SEQ_LENGTH,
        model_args={"token": hf_token},
    )

    embedding_dimension = word.get_embedding_dimension()

    # Buat Mean Pooling secara manual
    pool = models.Pooling(
        embedding_dimension,
        pooling_mode="mean",
        include_prompt=True,
    )

    # Gabungkan menjadi SentenceTransformer
    model = SentenceTransformer(modules=[word, pool])
    model.max_seq_length = MAX_SEQ_LENGTH

    return model


def encode_texts(model, texts, batch_size: int = 32) -> np.ndarray:
    """Encode teks menggunakan format query E5."""

    inputs = ["query: " + str(text).strip() for text in texts]

    embeddings = model.encode(
        inputs,
        normalize_embeddings=True,
        batch_size=batch_size,
        show_progress_bar=False,
    )

    return np.asarray(embeddings, dtype=np.float32)


def similarity(model, texts_a, texts_b) -> np.ndarray:
    """Matriks skor len(texts_a) x len(texts_b)."""
    if not isinstance(model, CrossEncoder):
        return encode_texts(model, texts_a) @ encode_texts(model, texts_b).T
    # shortcut: menilai semua A x B pasangan, lambat untuk ratusan item; saring dulu pakai bi-encoder kalau perlu
    pairs = [(str(a).strip(), str(b).strip()) for a in texts_a for b in texts_b]
    scores = np.asarray(model.predict(pairs, show_progress_bar=False), dtype=np.float32)
    return np.clip(scores, 0.0, 1.0).reshape(len(texts_a), len(texts_b))
