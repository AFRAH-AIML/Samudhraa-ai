# Samudhraa AI — Oceanographic RAG

Local-first RAG over Argo-style `ocean_data` in PostgreSQL, with **Chroma** vector retrieval, **Mistral / Llama** instruct models for SQL and natural-language answers (CUDA when available), and a **web UI** with charts when the query is visual or analytical.

## What runs

- **`python start_app.py`** or **`python main.py`** — FastAPI app in `backend.py` (chat API + static UI).
- **Retrieval**: Chroma collection `CHROMA_COLLECTION` (default `data_insights`) with `sentence-transformers/all-MiniLM-L6-v2` embeddings.
- **Generation**: First successfully loaded model from `RAG_MODEL_CANDIDATES` (default Mistral 7B Instruct v0.3, then Llama 3.2 3B, then Mistral v0.2). Set `HF_TOKEN` for gated models.

## Step-by-step setup

### 1. Python environment

**PyTorch + NVIDIA (e.g. RTX 4070 laptop, ~8 GB VRAM):** install CUDA-enabled **torch first**, then the rest. A plain `pip install torch` uses the CPU build and will not use your GPU.

```powershell
cd "c:\Users\Afrah M\Desktop\Extras\SAMUDHRAA-AI"
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
# Pick the CUDA wheel line that matches https://pytorch.org/get-started/locally/ (example: cu124)
py -3 -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
py -3 -m pip install -r requirements.txt
```

With **8 GB VRAM**, prefer a **3B** model first so the app starts reliably, e.g. in `.env`:

`RAG_MODEL_CANDIDATES=meta-llama/Llama-3.2-3B-Instruct,mistralai/Mistral-7B-Instruct-v0.3`

(Mistral 7B in FP16 often needs more than 8 GB unless quantized.)

### 2. Configure `.env`

Copy `.env.example` to `.env` and fill in:

| Variable | Purpose |
|----------|---------|
| `DB_*` | PostgreSQL database containing table `ocean_data` |
| `CHROMA_API_KEY` + `CHROMA_TENANT` | Chroma **Cloud** (from [Chroma dashboard](https://www.trychroma.com/)); omit both to use local `./chroma_db` |
| `CHROMA_DATABASE` / `CHROMA_COLLECTION` | Cloud database name and collection (defaults: `samudhraa`, `data_insights`) |
| `HF_TOKEN` | Hugging Face token (accept model licenses on the model pages) |
| `RAG_MODEL_CANDIDATES` | Comma-separated model ids (optional override) |

### 3. PostgreSQL database and table

The repo does **not** ship a running database. You create the DB and user in PostgreSQL yourself, then create the table. Example:

```sql
CREATE DATABASE argo_db;
```

Then apply the schema:

```powershell
psql -U postgres -d argo_db -f scripts/schema_ocean_data.sql
```

(or run the SQL in pgAdmin / another client). Point `.env` `DB_*` at that database.

### 4. Load or refresh data

- **Migrate CSV files already in `pipelines/data/`** (Postgres + Chroma, no FTP):

  ```powershell
  py -3 -m pipelines.migrate_local_data
  ```

  Other folder / pattern: `py -3 -m pipelines.migrate_local_data --data-dir "C:\path\to\csvs" --pattern "*.csv"`

- **From NetCDF over FTP** (optional): `python pipelines/data_db_process_pipeline.py` (uses `nc_csv_pipeline`).

- **Rebuild Chroma vectors from Postgres** (recommended after bulk SQL loads):

  ```powershell
  python postgres_to_chromadb.py
  ```

### 5. Run the app

```powershell
python start_app.py
```

Open **http://localhost:8000** — chat uses `/api/chat`. API docs: **http://localhost:8000/docs**.

### 6. GPU

Install a CUDA-enabled PyTorch build matching your GPU from [pytorch.org](https://pytorch.org/). With CUDA available, models and embeddings load on GPU automatically. Optional: `RAG_GPU_MAX_MEMORY=10GiB` to cap VRAM.

## Behavior

- **Text answers** are grounded on retrieved Chroma snippets and a **safe** `SELECT` on `ocean_data` (validated by `support/sql_guard.py`).
- **Charts** appear when the query is analytical (e.g. trends, compare, plot) and there are data points; the UI shows an LLM **text summary** plus a Chart.js visualization when applicable.

## Optional components

- **`pipelines/sql_query_generator_pipeline.py`** — Gemini or local HF for SQL (separate from the main chat RAG).
- **`pipelines/result_processing_pipeline.py`** — Summaries + extra Chroma collections for experiments.

## License

MIT (add or adjust a `LICENSE` file if you distribute the project).
