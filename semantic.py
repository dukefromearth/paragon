"""Pinned local text encoder. Searching never initializes a download."""

import os
from functools import cache

import library

MODEL = "google/embeddinggemma-2"
REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
PATH = library.ROOT / ".models" / REVISION
DIM = 768


def fetch_model():
    from huggingface_hub import snapshot_download

    snapshot_download(
        MODEL,
        revision=REVISION,
        local_dir=PATH,
        allow_patterns=["*.json", "*.safetensors", "*.model", "*.jinja"],
    )


@cache
def tokenizer():
    from tokenizers import Tokenizer

    if not (PATH / "tokenizer.json").exists():
        raise ValueError("Missing local tokenizer. Run paragon fetch.")
    return Tokenizer.from_file(str(PATH / "tokenizer.json"))


def tokens(text):
    return len(tokenizer().encode(text).ids)


@cache
def model():
    if not (PATH / "model.safetensors").exists():
        raise ValueError("Missing local encoder. Run paragon fetch.")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        HF_HUB_DISABLE_PROGRESS_BARS="1",
        TOKENIZERS_PARALLELISM="false",
        TRANSFORMERS_VERBOSITY="error",
    )
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(6, os.cpu_count() or 1))
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    # GOTCHA: ST still loads the multi-modal processor (torchvision) in text-only mode.
    return SentenceTransformer(
        str(PATH),
        local_files_only=True,
        trust_remote_code=False,
        device=device,
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"dtype": torch.bfloat16 if device == "mps" else torch.float32},
    )


def encode(texts, *, query=False):
    if any(tokens(t) > 8192 for t in texts):
        raise ValueError("Text exceeds the encoder context")
    import numpy as np

    matrix = (
        model()
        .encode(
            texts,
            prompt_name="SearchQuery" if query else None,
            normalize_embeddings=False,
            show_progress_bar=False,
            batch_size=24,
        )
        .astype("<f4")
    )
    # GOTCHA: normalizing on MPS in BF16 produced norms outside the index tolerance.
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or not (norms > 0).all():
        raise ValueError("Invalid embedding")
    return matrix / norms


def index(db):
    db.execute("INSERT INTO encoder VALUES(?,?)", (REVISION, DIM))
    rows = db.execute("SELECT id,heading,text FROM passages ORDER BY length(text) DESC")
    while batch := rows.fetchmany(384):
        texts = [
            f"title: {heading or 'none'} | text: {text}" for _, heading, text in batch
        ]
        matrix = encode(texts)
        db.executemany(
            "INSERT INTO vectors VALUES(?,?)",
            ((row[0], v.tobytes()) for row, v in zip(batch, matrix, strict=True)),
        )


class Ranking:
    def __init__(self, db, domain=None):
        import numpy as np

        if db.execute("SELECT * FROM encoder").fetchone() != (REVISION, DIM):
            raise ValueError("Missing or incompatible semantic index. Rebuild locally.")
        where, args = library.scope(domain)
        rows = db.execute(
            "SELECT id,embedding FROM vectors JOIN passages USING(id)" + where, args
        )
        keys, values = zip(*rows)
        self.ids = np.array(keys)
        self.matrix = np.frombuffer(b"".join(values), dtype="<f4").reshape(-1, DIM)

    def closest(self, vector, limit=80):
        return self.ids[(-(self.matrix @ vector)).argsort()[:limit]].tolist()

    def search(self, query, limit=80):
        return self.closest(encode([query], query=True)[0], limit)
