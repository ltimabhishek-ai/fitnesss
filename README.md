# Fitness Plan Generator

Fast retrieval with a lightweight FAISS index ("Mistral-style retrieval") + plan generation via **Ollama**. Backend is **FastAPI**; UI is **Streamlit**. Redis caches plans & tracks progress.

> Built for Windows VM with Ollama + Mistral naming (retrieval) + FAISS.

## Project Structure

```
fitness_plan_generator/
├── backend/
│   ├── app.py
│   ├── workout_data_loader.py
│   ├── workout_plans/
│   │   ├── cardio.txt
│   │   └── strength.txt
│   ├── redis_cache.py
│   └── calorie_calculator.py
├── ui/
│   ├── app.py
│   ├── static/
│   │   └── logo.png
│   └── templates/
│       └── home.html
├── requirements.txt
├── README.md
└── data/
    └── workout_data.txt
```

## 1) Windows VM Setup

### Prereqs
- Python 3.8+ (recommend 3.10/3.11)
- (Optional) Git
- Admin rights to install Redis or Docker Desktop

### Create & Activate a Virtual Environment
```powershell
py -m venv .venv
.\.venv\Scripts\activate
```

### Install Dependencies
```powershell
pip install -r requirements.txt
```

## 2) Redis (Windows)

**Option A – Native (legacy build):**
- Download from: https://github.com/microsoftarchive/redis/releases
- Extract and run `redis-server.exe` (defaults to port 6379).

**Option B – Docker (recommended):**
- Install Docker Desktop for Windows.
- Start Redis:
  ```powershell
  docker run -p 6379:6379 --name redis -d redis:7-alpine
  ```

## 3) Ollama (Local LLM for Generation)

- Install Ollama for Windows (official builds available).
- Pull a model for generation, e.g.:
  ```powershell
  ollama pull llama3
  ```
  You can swap models via `OLLAMA_MODEL` env var (e.g., `llama3.1`, `mistral`, `qwen2`, etc.).

- Ensure Ollama is running (port `11434`).

## 4) FAISS Retrieval ("Mistral Integration")

This project uses a **hash-based embedding** to keep dependencies lean and reproducible, indexed with **FAISS**. On first API start, the index is built from:
- `data/workout_data.txt`
- `backend/workout_plans/*.txt`

You can extend these files to improve retrieval quality.

> If you prefer true Mistral embeddings or a Mistral model for RAG, you can modify `workout_data_loader.py` to call an embedding endpoint and swap `_hash_embed` with your call. The rest of the pipeline remains unchanged.

## 5) Run the Backend (FastAPI)

From repo root:
```powershell
uvicorn backend.app:app --reload
```

Environment variables (optional):
- `OLLAMA_URL` (default `http://localhost:11434`)
- `OLLAMA_MODEL` (default `llama3`)
- `REDIS_HOST` (default `localhost`)
- `REDIS_PORT` (default `6379`)

## 6) Run the UI (Streamlit)

From repo root:
```powershell
streamlit run ui/app.py
```

Open: http://localhost:8501

## 7) Workflow

1. Choose your level, type, duration, intensity, and (optional) goals.
2. Click **Generate My Plan**.
   - Backend retrieves relevant snippets (FAISS).
   - Ollama generates a personalized plan.
   - Calories are estimated (MET-based).
   - The plan is cached in Redis for repeated queries.
3. Click **Mark Session as Complete** after you finish.
   - Progress is saved in Redis (total sessions, minutes, calories).
   - You get a nutrition suggestion and motivational message.

## 8) Testing Scenarios

- Level: *Beginner*, Type: *cardio*, Duration: *20–40 min*
- Level: *Intermediate*, Type: *strength*, Duration: *45–60 min*
- Level: *Advanced*, Type: *hiit*, Intensity: *hard*

Check that:
- Plans are generated.
- Cache hits occur on repeated, identical queries.
- Progress accumulates across sessions.

## 9) Notes & Tips

- If Ollama is not reachable, backend returns a fallback message containing the instruction prompt (for debugging).
- Extend `workout_data.txt` and the files in `backend/workout_plans` to improve RAG quality.
- For production, secure the API and consider authentication for user IDs.

## 10) Troubleshooting

- **FAISS errors** on Windows: ensure `faiss-cpu` installed from `requirements.txt`. If issues persist, try Python 3.10 + latest VC++ runtime.
- **Redis connection errors**: verify Redis is running on `localhost:6379` or set env vars.
- **Ollama timeouts**: confirm the model is downloaded and the service is running on port `11434`.

---

Made with ❤️ for fast, local fitness planning.
