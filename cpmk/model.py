
"""Memuat model embedding dan meng-encode teks (format E5)."""

import numpy as np
from sentence_transformers import SentenceTransformer, models

MAX_SEQ_LENGTH = 256


def load_model(model_path: str):
    """Muat model dengan Transformer dan Mean Pooling."""

    # Muat komponen Transformer
    word = models.Transformer(
        model_path,
        max_seq_length=MAX_SEQ_LENGTH,
    )

    # Ambil dimensi embedding secara kompatibel
    get_dim = (
        getattr(word, "get_word_embedding_dimension", None)
        or word.get_embedding_dimension
    )
    embedding_dimension = get_dim()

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
