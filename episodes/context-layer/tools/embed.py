"""Embed every text of an inputs file ONCE with a pinned model and write the vectors plus a manifest. Runs on any machine with a GPU
(or CPU with --device cpu); the database host only reads the result.

    python tools/embed.py --inputs inputs.jsonl --model-dir <snapshot folder> --revision <40 hex commit sha> --out embed-cache/<name> \\
        [--model Qwen/Qwen3-Embedding-0.6B] [--dtype float16] [--device cuda] [--batch-size 128] [--dim N] [--check-native 256]

Inputs (from tools/build_embed_inputs.py): one JSON object per line {key, role, text}. role "query" gets the model's own query instruction
(read from the snapshot's config_sentence_transformers.json prompts.query, so it comes from the pinned revision); role "document" gets none.
The model is a sentence-transformers model (last token pooling, left padding, L2 normalised). The snapshot folder name MUST equal --revision
(a Hugging Face snapshot folder is named by its commit sha); a mismatch stops the run before any text is embedded. Nothing is downloaded here:
fetch the snapshot first (see tools/EMBED_CHECKLIST.md), so the download and the run are separate, checkable steps.

--dim N truncates to the first N values and re-normalises (Matryoshka). Default: no truncation, the model's native size. The manifest says which.
--check-native N re-embeds N sampled texts in the model's native dtype (bfloat16) after the main pass and records the worst cosine against the
float16 vectors, so the dtype choice is measured rather than assumed.

Output folder: vectors.f32 (row major little endian float32, one row per key in keys.txt order), keys.txt, manifest.json with model, revision,
dim, n, dtype, prompts, sha256 of the inputs file, keys.txt and vectors.f32, wall time, peak RSS, peak GPU memory, library versions."""
import argparse
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from ctxlayer.embedder import KEYS, MANIFEST, VECTORS, read_inputs, sha256_file, text_key  # noqa: E402


def peak_rss_bytes():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024   # Linux reports KiB


def cgroup_peak_bytes():
    """Peak memory of the cgroup this process runs in, if the kernel exposes it (best effort; None when it does not)."""
    try:
        rel = next(l.split("::", 1)[1] for l in Path("/proc/self/cgroup").read_text().splitlines() if l.startswith("0::")).strip()
        return int(Path("/sys/fs/cgroup" + rel + "/memory.peak").read_text())
    except (OSError, StopIteration, ValueError):
        return None


def write_cache(out, rows, vecs, meta):
    """vecs: numpy float32 array (n, dim). Writes the three files, then the manifest with their hashes."""
    import numpy as np
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    assert vecs.shape[0] == len(rows)
    if not np.isfinite(vecs).all():
        raise SystemExit("non finite values in the vectors; stopping, nothing written")
    norms = np.linalg.norm(vecs, axis=1)
    if np.abs(norms - 1.0).max() > 1e-3:
        raise SystemExit(f"vectors are not unit length (worst norm error {float(np.abs(norms - 1.0).max()):.4g}); stopping, nothing written")
    (out / KEYS).write_text("".join(r["key"] + "\n" for r in rows))
    (out / VECTORS).write_bytes(np.ascontiguousarray(vecs, dtype="<f4").tobytes())
    meta = dict(meta, n=len(rows), dim=int(vecs.shape[1]), keys_sha256=sha256_file(out / KEYS), vectors_sha256=sha256_file(out / VECTORS))
    (out / MANIFEST).write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model-dir", help="snapshot folder of the pinned revision (its name must equal --revision)")
    ap.add_argument("--model", default="Qwen/Qwen3-Embedding-0.6B")
    ap.add_argument("--revision", required=True, help="the pinned 40 hex commit sha")
    ap.add_argument("--dtype", default="float16", choices=["float16", "bfloat16", "float32"])
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--batch-size", type=int, default=128)
    ap.add_argument("--dim", type=int, default=None, help="truncate to this many values and re-normalise; default none")
    ap.add_argument("--check-native", type=int, default=256, help="0 turns the bfloat16 cross check off")
    ap.add_argument("--fake-dim", type=int, default=None, help="TESTS ONLY: hash vectors of this size, no model; the manifest says fake-test")
    a = ap.parse_args(argv)

    t_start = time.perf_counter()
    rows = read_inputs(a.inputs)
    if len({r["key"] for r in rows}) != len(rows):
        raise SystemExit("duplicate keys in the inputs file")
    inputs_sha = sha256_file(a.inputs)
    import numpy as np

    if a.fake_dim:
        def encode(texts, role):
            out = np.zeros((len(texts), a.fake_dim), dtype="float32")
            for i, t in enumerate(texts):
                d = hashlib.sha256((role + "\n" + t).encode()).digest()
                rng = np.random.default_rng(int.from_bytes(d[:8], "big"))
                v = rng.standard_normal(a.fake_dim).astype("float32")
                out[i] = v / np.linalg.norm(v)
            return out
        meta = {"model": "fake-test", "revision": "none", "prompts": {"query": "", "document": ""}, "compute_dtype": "float32", "device": "none"}
    else:
        if not a.model_dir:
            raise SystemExit("--model-dir is required")
        snap = Path(a.model_dir).resolve()
        if snap.name != a.revision:
            raise SystemExit(f"STOP: snapshot folder is named {snap.name}, the pin is {a.revision}. Not embedding. Report it; do not repin.")
        import torch
        import sentence_transformers
        import transformers
        from sentence_transformers import SentenceTransformer
        prompts = json.loads((snap / "config_sentence_transformers.json").read_text())["prompts"]
        qprompt, dprompt = prompts["query"], prompts.get("document", "")
        dtype = getattr(torch, a.dtype)

        def load(dt):
            m = SentenceTransformer(str(snap), device=a.device, model_kwargs={"torch_dtype": dt}, local_files_only=True)
            m.tokenizer.padding_side = "left"      # last token pooling needs the real last token at the end of every row
            if m.tokenizer.padding_side != "left":
                raise SystemExit("tokenizer is not left padded; last token pooling would be wrong. Stopping.")
            return m

        model = load(dtype)
        if a.device.startswith("cuda"):
            torch.cuda.reset_peak_memory_stats()

        def make_encode(m):
            def enc(texts, role):
                v = m.encode(texts, prompt=(qprompt if role == "query" else dprompt), batch_size=a.batch_size, normalize_embeddings=True,
                             convert_to_numpy=True, show_progress_bar=False)
                v = v.astype("float32")        # the model normalises in its own (half) precision; redo it in float32 so rows are unit length
                return v / np.linalg.norm(v, axis=1, keepdims=True)
            return enc
        encode = make_encode(model)
        meta = {"model": a.model, "revision": a.revision, "prompts": {"query": qprompt, "document": dprompt}, "compute_dtype": a.dtype,
                "device": torch.cuda.get_device_name(0) if a.device.startswith("cuda") else a.device,
                "torch": torch.__version__, "transformers": transformers.__version__, "sentence_transformers": sentence_transformers.__version__,
                "cuda": torch.version.cuda, "pooling": "last token", "padding_side": "left", "normalize": "L2 (float32, redone after the model)"}

    t_embed = time.perf_counter()
    parts = []
    for role in ("document", "query"):
        idx = [i for i, r in enumerate(rows) if r["role"] == role]
        if idx:
            parts.append((idx, encode([rows[i]["text"] for i in idx], role)))
    dim = parts[0][1].shape[1]
    vecs = np.zeros((len(rows), dim), dtype="float32")
    for idx, v in parts:
        vecs[idx] = v
    embed_s = time.perf_counter() - t_embed
    native_dim = dim
    peak_vram = None
    if not a.fake_dim and a.device.startswith("cuda"):
        peak_vram = {"max_allocated_bytes": int(torch.cuda.max_memory_allocated()), "max_reserved_bytes": int(torch.cuda.max_memory_reserved())}
    rss_main = peak_rss_bytes()

    native_check = None
    if not a.fake_dim and a.check_native and a.dtype != "bfloat16":
        del model, encode
        import gc
        gc.collect()
        if a.device.startswith("cuda"):
            torch.cuda.empty_cache()
        ref = load(torch.bfloat16)
        renc = make_encode(ref)
        rng = np.random.default_rng(0)
        pick = sorted(rng.choice(len(rows), size=min(a.check_native, len(rows)), replace=False).tolist())
        worst = 1.0
        for role in ("document", "query"):
            sel = [i for i in pick if rows[i]["role"] == role]
            if sel:
                r = renc([rows[i]["text"] for i in sel], role)
                worst = min(worst, float((r * vecs[sel]).sum(axis=1).min()))
        native_check = {"native_dtype": "bfloat16", "sampled": len(pick), "worst_cosine_vs_" + a.dtype: round(worst, 6)}

    truncated = None
    if a.dim:
        if a.dim > dim:
            raise SystemExit(f"--dim {a.dim} is larger than the model's {dim}")
        if a.dim < dim:
            vecs = vecs[:, :a.dim]
            vecs = (vecs / np.linalg.norm(vecs, axis=1, keepdims=True)).astype("float32")
            truncated = a.dim
    meta.update(native_dim=native_dim, truncated_dim=truncated, inputs_sha256=inputs_sha, inputs_file=Path(a.inputs).name,
                n_documents=sum(r["role"] == "document" for r in rows), n_queries=sum(r["role"] == "query" for r in rows),
                batch_size=a.batch_size, embed_wall_s=round(embed_s, 3), total_wall_s=round(time.perf_counter() - t_start, 3),
                peak_rss_bytes_after_main_pass=rss_main, peak_rss_bytes_process=peak_rss_bytes(), cgroup_memory_peak_bytes=cgroup_peak_bytes(),
                peak_gpu_memory=peak_vram, native_dtype_check=native_check, argv_dim=a.dim)
    final = write_cache(a.out, rows, vecs, meta)
    print(json.dumps({k: final[k] for k in ("model", "revision", "dim", "native_dim", "truncated_dim", "n", "embed_wall_s", "total_wall_s",
                                            "peak_rss_bytes_process", "peak_gpu_memory", "native_dtype_check", "vectors_sha256")}, sort_keys=True))


if __name__ == "__main__":
    main()
