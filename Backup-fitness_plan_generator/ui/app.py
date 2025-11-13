import streamlit as st
import requests
import uuid
import os

API_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Fitness Plan Generator", page_icon="🏋️", layout="centered")

# Sidebar / Header
st.title("🏋️ Fitness Plan Generator")
st.caption("Fast retrieval with FAISS (Mistral-style) + generation via Ollama")

with st.sidebar:
    st.header("User Profile")
    user_id = st.text_input("User ID", value="user_001")
    weight_kg = st.number_input("Weight (kg)", min_value=30.0, max_value=200.0, value=70.0, step=0.5)
    st.markdown("---")
    st.image("ui/static/logo.png", caption="Your Gym", use_container_width=True)  # Replaced use_column_width with use_container_width

st.subheader("Tell us about your workout today")
col1, col2 = st.columns(2)
with col1:
    level = st.selectbox("Fitness Level", ["Beginner", "Intermediate", "Advanced"])
    workout_type = st.selectbox("Workout Type", ["cardio", "strength", "hiit", "yoga", "walking"])
with col2:
    duration_min = st.slider("Duration (minutes)", min_value=10, max_value=120, value=30, step=5)
    intensity = st.selectbox("Intensity", ["easy", "moderate", "hard"])

goals = st.text_input("Goals (optional)", value="Build endurance and stay consistent")

if st.button("Generate My Plan"):
    with st.spinner("Creating your personalized plan..."):
        payload = {
            "user_id": user_id,
            "level": level,
            "workout_type": workout_type,
            "goals": goals,
            "duration_min": duration_min,
            "weight_kg": float(weight_kg),
            "intensity": intensity
        }
        try:
            res = requests.post(f"{API_URL}/generate_plan", json=payload, timeout=120)
            res.raise_for_status()
            data = res.json()
            st.success(f"Estimated calories burned: {data['calories_burned']} kcal")
            with st.expander("📚 Retrieved Context", expanded=False):
                for i, ctx in enumerate(data["retrieved_context"], 1):
                    st.markdown(f"**Snippet {i}:** {ctx}")
            st.markdown("### Today's Plan")
            st.write(data["plan"])
            if data.get("cached"):
                st.info("Served from cache for speed ⚡")
            st.session_state["last_plan"] = data
        except Exception as e:
            st.error(f"Failed to generate plan: {e}")

# Progress Section
st.markdown("---")
st.subheader("Progress & Feedback")
if "last_plan" in st.session_state:
    session_id = str(uuid.uuid4())
    st.caption("Mark your session complete to update progress and get feedback.")
    if st.button("✅ Mark Session as Complete"):
        data = st.session_state["last_plan"]
        payload = {
            "user_id": user_id,
            "session_id": session_id,
            "workout_type": data.get("retrieved_context", ["cardio"])[0].split()[0] if data else "cardio",
            "duration_min": duration_min,
            "weight_kg": float(weight_kg),
            "intensity": intensity
        }
        try:
            res = requests.post(f"{API_URL}/mark_complete", json=payload, timeout=60)
            res.raise_for_status()
            out = res.json()
            st.success(f"Nice! You've logged {out['total_sessions']} sessions.")
            st.write(f"**Total minutes:** {out['total_minutes']}")
            st.write(f"**Total calories:** {round(out['total_calories'],1)} kcal")
            st.progress(min(1.0, out['total_minutes']/600.0))
            st.info(f"🍽️ Post-workout: {out['nutrition_suggestion']}")
            st.success(f"💬 {out['motivational_message']}")
        except Exception as e:
            st.error(f"Failed to mark complete: {e}")
else:
    st.caption("Generate a plan first to enable progress tracking.")
