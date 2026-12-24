"""In-process embedder for the pinned Qwen/Qwen3-Embedding-0.6B (pinned revision). GPU if torch sees one, else CPU (env CTXLAYER_EMBED_DEVICE / CTXLAYER_EMBED_DTYPE override; default bfloat16 on cuda, float32 on cpu).
No HTTP port is opened. Every text (stored questions and probes) uses the model's query prompt (`prompt_name="query"`), last-token pooling, L2 normalised."""
import time


class LocalEmbedder:
    dim = 1024

    def __init__(self, snapshot_dir, device=None, dtype=None):
        import os
        import torch
        from sentence_transformers import SentenceTransformer
        device = device or os.environ.get("CTXLAYER_EMBED_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = dtype or os.environ.get("CTXLAYER_EMBED_DTYPE") or ("bfloat16" if device.startswith("cuda") else "float32")
        self.device, self.dtype = device, dtype
        self.name = f"Qwen/Qwen3-Embedding-0.6B@{snapshot_dir.rstrip('/').split('/')[-1]}"
        self.m = SentenceTransformer(snapshot_dir, device=device, model_kwargs={"torch_dtype": getattr(torch, dtype)}, local_files_only=True)
        self.last_ms = 0.0

    def embed(self, text):
        t0 = time.perf_counter()
        v = self.m.encode([text], prompt_name="query", normalize_embeddings=True, convert_to_numpy=True)[0]
        self.last_ms = (time.perf_counter() - t0) * 1000
        return [float(x) for x in v]
