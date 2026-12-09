# Real embeddings for the pgvector baseline: run checklist

The default harness uses a 64-dim hashed bag of tokens, so its ranking is not semantic. This checklist swaps in a real open-weight embedding
model without changing anything else: every fact and every question the harness can embed is listed once, embedded once on a GPU machine,
copied to the database host, and looked up by content hash. The database and all 54 jobs run exactly as before.

Pinned for the rebuild: model `Qwen/Qwen3-Embedding-0.6B`, Hugging Face revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`,
native 1024 dimensions, no truncation, bfloat16 compute (the 7 Dec run; fp16 is an override), last token pooling, left padding, vectors L2 normalised in float32.
Questions carry the model's own instruction prefix (read from the snapshot); stored facts carry none.

## 1. List the inputs (database host, no GPU)
    python tools/build_embed_inputs.py --out embed-inputs/inputs.jsonl
Prints distinct documents, distinct queries, total and occurrences before dedup; writes inputs.jsonl.counts.json with the split by source.
Same command twice gives the same file (compare sha256).

## 2. Fetch the pinned snapshot (embedding machine)
    python -c "from huggingface_hub import snapshot_download as s; print(s('Qwen/Qwen3-Embedding-0.6B', revision='97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3'))"
The printed folder name is the commit sha. If it is not exactly the pin above, STOP. Do not embed and do not change the pin.

## 3. Embed once (embedding machine)
    python tools/embed.py --inputs inputs.jsonl --model-dir <printed folder> --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --out embed-cache/qwen3-0.6b-bf16 --dtype bfloat16
embed.py refuses to start if the folder name differs from --revision. It writes vectors.f32, keys.txt and manifest.json (model, revision, dim, n,
prompts, dtype, library versions, sha256 of inputs, keys and vectors, wall time, peak RSS, peak GPU memory, and the float16 versus bfloat16 cosine
cross check on a sample). Optional repeat: run it into a second folder and compare vectors_sha256 (same inputs, same machine should match).

## 4. Bring it to the database host and verify
    python -m ctxlayer.embedder verify --cache embed-cache/qwen3-0.6b-bf16 --inputs embed-inputs/inputs.jsonl --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --dim 1024
Checks the manifest hashes, that the inputs file is the one embedded, that the keys equal the inputs exactly, no non finite values, unit length.

## 5. Run the batch with the cache (MODE=dsn only)
    CTXLAYER_EMBEDDER=cache CTXLAYER_EMBED_CACHE=$PWD/embed-cache/qwen3-0.6b-bf16 CTXLAYER_PG_DSN=... MODE=dsn tools/repro_pgvector_batch.sh
The schema's vector column is resized to the manifest's dimension at setup. A text that is not in the cache stops that job with MissingEmbedding;
nothing falls back to the hash embedder. meta.txt records the embedder, model, revision, dimension and hashes. Copy manifest.json next to the batch.

## Column type
Up to 2000 dimensions the table uses `vector` (float32). Above that (for example a 2560-dim model) it switches to `halfvec` with `halfvec_cosine_ops`,
because pgvector 0.8.0 indexes `vector` to 2000 dimensions and `halfvec` to 4000. `halfvec` stores float16, so the database holds rounded values while the
manifest keeps float32. `CTXLAYER_PG_VECTOR_TYPE=vector|halfvec` forces one. The type is recorded in meta.txt and the scale JSON.

## What changes in the numbers
Everything that depends on ranking can move: with real embeddings the top 5 (or 20) facts of a person are chosen by meaning, not by token hash.
Storage per row grows with the dimension (1024 float32 values is about 4 KB per vector versus about 0.3 KB at 64 dimensions). The HNSW
index build is far more expensive at 1024 dimensions. Compare with the hash batch only by saying which embedder each one used.
