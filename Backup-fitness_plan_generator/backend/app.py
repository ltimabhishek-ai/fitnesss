from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import requests
import json

from .workout_data_loader import ensure_faiss_ready, search_workouts
from .redis_cache import get_cached_plan, cache_plan, update_progress, get_progress
from .calorie_calculator import estimate_calories

app = FastAPI(title="Fitness Plan Generator API")

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")  # You can switch to another local model via env
TOP_K = int(os.environ.get("RETRIEVAL_TOP_K", "4"))

class GenerateRequest(BaseModel):
    user_id: str
    level: str
    workout_type: str  # e.g., cardio, strength
    goals: Optional[str] = ""
    duration_min: int = 30
    weight_kg: Optional[float] = 70.0
    intensity: Optional[str] = "moderate"  # easy|moderate|hard

class GenerateResponse(BaseModel):
    plan: str
    calories_burned: float
    retrieved_context: List[str]
    cached: bool = False

class CompleteRequest(BaseModel):
    user_id: str
    session_id: str
    workout_type: str
    duration_min: int
    weight_kg: float
    intensity: str

class CompleteResponse(BaseModel):
    total_sessions: int
    total_minutes: int
    total_calories: float
    last_session: Dict[str, Any]
    nutrition_suggestion: str
    motivational_message: str


def _ollama_generate(prompt: str) -> str:
    """
    Calls a local Ollama server to generate a response.
    """
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }
        print(f"Sending prompt to Ollama: {prompt}")  # Debugging line
        resp = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        print(f"Ollama response: {data}")  # Debugging line
        return data.get("response", "").strip()
    except Exception as e:
        print(f"Error with Ollama request: {str(e)}")  # Debugging line
        return f"(Local generation unavailable. Fallback message.)\n{prompt[:800]}"


def _build_prompt(user: GenerateRequest, retrieved: List[str]) -> str:
    ctx = "\n\n--- Retrieved Workout Snippets ---\n" + "\n\n".join(retrieved)
    instr = f"""
You are a certified fitness coach. Using the retrieved snippets and your knowledge,
write a clear, step-by-step workout plan for TODAY.

Constraints:
- Tailor to a {user.level.lower()} user focused on {user.workout_type}.
- Duration: ~{user.duration_min} minutes.
- Goals: {user.goals or "general fitness"}.
- Intensity: {user.intensity}.
- Include warm-up (5 min), main sets (intervals/rounds), and cool-down (5 min).
- Add concise coaching cues and rest intervals.
- Give 2 modifications (easier & harder).
- End with a short, positive summary line.

Output format:
Title
Warm-up
Main Workout
Cool-down
Modifications
Summary
""".strip()
    return ctx + "\n\n--- Instruction ---\n" + instr


@app.on_event("startup")
def _startup():
    ensure_faiss_ready()


@app.post("/generate_plan", response_model=GenerateResponse)
def generate_plan(req: GenerateRequest):
    # Try cache first
    cache_key = json.dumps({
        "user_id": req.user_id,
        "level": req.level,
        "workout_type": req.workout_type,
        "goals": req.goals,
        "duration_min": req.duration_min,
        "intensity": req.intensity
    }, sort_keys=True)

    cached = get_cached_plan(cache_key)
    if cached:
        calories = estimate_calories(req.workout_type, req.weight_kg or 70.0, req.duration_min, req.intensity)
        return GenerateResponse(
            plan=cached.get("plan", ""),
            calories_burned=calories,
            retrieved_context=cached.get("retrieved_context", []),
            cached=True
        )

    # "Mistral retrieval" over FAISS (fast vector search)
    retrieved = search_workouts(
        query=f"{req.level} {req.workout_type} {req.goals} {req.intensity}".strip(),
        top_k=TOP_K
    )

    # Generate personalized plan with Ollama
    prompt = _build_prompt(req, retrieved)
    plan = _ollama_generate(prompt)

    # Calories
    calories = estimate_calories(req.workout_type, req.weight_kg or 70.0, req.duration_min, req.intensity)

    # Cache it
    cache_plan(cache_key, {"plan": plan, "retrieved_context": retrieved})

    return GenerateResponse(plan=plan, calories_burned=calories, retrieved_context=retrieved, cached=False)


def _nutrition_suggestion(calories: float) -> str:
    # super simple mock/federated suggestion system
    if calories < 200:
        return "Light refuel: Greek yogurt with berries and a handful of nuts."
    elif calories < 400:
        return "Balanced plate: chicken salad wrap + fruit + water."
    else:
        return "High-protein smoothie: milk/yogurt, banana, peanut butter, oats, and a scoop of protein."


def _motivational_message(sessions: int) -> str:
    if sessions == 1:
        return "Day one done! Small steps add up—great start."
    elif sessions < 5:
        return "Consistency wins—keep showing up!"
    else:
        return "You're on a roll! Strong body, stronger habits."


@app.post("/mark_complete", response_model=CompleteResponse)
def mark_complete(req: CompleteRequest):
    calories = estimate_calories(req.workout_type, req.weight_kg, req.duration_min, req.intensity)
    entry = {
        "session_id": req.session_id,
        "workout_type": req.workout_type,
        "duration_min": req.duration_min,
        "intensity": req.intensity,
        "calories": calories,
    }
    prog = update_progress(req.user_id, entry)
    suggestion = _nutrition_suggestion(calories)
    message = _motivational_message(prog["total_sessions"])
    return CompleteResponse(
        total_sessions=prog["total_sessions"],
        total_minutes=prog["total_minutes"],
        total_calories=prog["total_calories"],
        last_session=entry,
        nutrition_suggestion=suggestion,
        motivational_message=message
    )