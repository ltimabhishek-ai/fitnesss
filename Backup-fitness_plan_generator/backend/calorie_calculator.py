# Simple MET-based calorie estimation
# kcal = MET * 3.5 * weight_kg / 200 * minutes

MET_TABLE = {
    # workout_type -> baseline MET for moderate intensity
    "cardio": 7.0,      # e.g., steady-state running ~ 7-10, cycling ~ 6-8
    "strength": 6.0,    # weight training moderate
    "hiit": 8.0,
    "yoga": 3.0,
    "pilates": 3.5,
    "walking": 3.3
}

INTENSITY_MULT = {
    "easy": 0.8,
    "moderate": 1.0,
    "hard": 1.2
}

def estimate_calories(workout_type: str, weight_kg: float, duration_min: int, intensity: str = "moderate") -> float:
    base_met = MET_TABLE.get(workout_type.lower(), 5.0)
    mult = INTENSITY_MULT.get(intensity.lower(), 1.0)
    met = base_met * mult
    kcal = met * 3.5 * weight_kg / 200.0 * float(duration_min)
    return round(kcal, 1)
