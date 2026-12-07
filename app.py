import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API (`openai/gpt-oss-20b` on the free tier)")

# Retrieve API key from environment or sidebar input
api_key = os.getenv("GROQ_API_KEY", "").strip()
with st.sidebar:
    st.header("Configuration")
    user_key = st.text_input(
        "Groq API Key",
        value=api_key,
        type="password",
        help="Get a free key at console.groq.com",
    )
    if user_key:
        api_key = user_key.strip()

    model_name = st.selectbox(
        "Model",
        options=["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
        index=0,
    )

if not api_key:
    st.warning("Enter your `GROQ_API_KEY` in the sidebar or a `.env` file to generate quizzes.")
    st.stop()

client = Groq(api_key=api_key)


def generate_quiz(topic: str, difficulty: str, num_questions: int, model: str) -> list[dict]:
    prompt = f"""Create a {difficulty.lower()} multiple-choice quiz about "{topic}" with {num_questions} questions.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Exact text of the correct option",
      "explanation": "Brief reason why the answer is correct."
    }}
  ]
}}
Do not wrap the response in markdown code fences or add extra text."""

    response = client.chat.completions.create(
        model=model,
        temperature=0.4,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
    )

    raw_content = (response.choices[0].message.content or "").strip()
    if raw_content.startswith("```"):
        lines = [line for line in raw_content.splitlines() if not line.strip().startswith("```")]
        raw_content = "\n".join(lines).strip()

    data = json.loads(raw_content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("No valid questions returned by the model.")
    return questions


with st.form("quiz_form"):
    topic = st.text_input("Quiz Topic", placeholder="e.g., AWS IAM & Security, Python Decorators, World History")
    col1, col2 = st.columns(2)
    with col1:
        difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
    with col2:
        num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    submitted = st.form_submit_button("Generate Quiz")

if submitted:
    if not topic.strip():
        st.error("Please enter a topic first.")
    else:
        with st.spinner("Generating quiz..."):
            try:
                st.session_state["quiz"] = generate_quiz(
                    topic=topic.strip(),
                    difficulty=difficulty,
                    num_questions=num_questions,
                    model=model_name,
                )
                st.session_state["submitted_answers"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

quiz = st.session_state.get("quiz")
if quiz:
    st.divider()
    with st.form("answer_form"):
        selected = {}
        for idx, item in enumerate(quiz):
            st.markdown(f"**Q{idx + 1}. {item['question']}**")
            selected[idx] = st.radio(
                label=f"Select answer for question {idx + 1}",
                options=item["options"],
                key=f"q_{idx}",
                label_visibility="collapsed",
            )
        grade_clicked = st.form_submit_button("Submit Answers")

    if grade_clicked:
        score = 0
        st.divider()
        st.subheader("Results")
        for idx, item in enumerate(quiz):
            chosen = selected.get(idx)
            correct = item["answer"]
            if chosen == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct — {correct}")
            else:
                st.error(f"Q{idx + 1}: You picked **{chosen}** | Correct answer: **{correct}**")
            if item.get("explanation"):
                st.caption(f"Explanation: {item['explanation']}")
        st.info(f"**Final Score:** {score} / {len(quiz)}")