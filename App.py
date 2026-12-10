import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz generator", page_icon="📝", layout="centered")
st.title("AI Quiz generator")
st.caption(f"Powered by Groq (`{MODEL_NAME}`)")

api_key = os.getenv("GROQ_API_KEY") or st.text_input(
    "Enter your Groq API Key", type="password", help="Get a key from console.groq.com"
)

topic = st.text_input("Quiz Topic", placeholder="e.g., World Geography, Photosynthesis, Python Basics")
num_questions = st.slider("Number of Questions", min_value=2, max_value=10, value=5)
difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
    st.session_state.submitted = False


def generate_quiz(key: str, quiz_topic: str, count: int, level: str) -> list[dict]:
    client = Groq(api_key=key)
    prompt = (
        f"Create {count} multiple-choice quiz questions about '{quiz_topic}' "
        f"at a '{level}' difficulty level.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "questions": [\n'
        "    {\n"
        '      "question": "Question text",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer": "Option A",\n'
        '      "explanation": "Brief explanation"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        'Ensure "answer" matches one of the strings in "options" exactly.'
    )

    completion = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )

    content = completion.choices[0].message.content
    parsed = json.loads(content)
    return parsed.get("questions", [])


if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please provide a Groq API key first.")
    elif not topic.strip():
        st.error("Please enter a quiz topic.")
    else:
        with st.spinner("Generating questions..."):
            try:
                questions = generate_quiz(api_key, topic.strip(), num_questions, difficulty)
                if not questions:
                    st.error("No questions were returned. Try a different topic.")
                else:
                    st.session_state.quiz_data = questions
                    st.session_state.submitted = False
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz_data:
    st.divider()
    user_answers = {}

    for idx, item in enumerate(st.session_state.quiz_data):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        user_answers[idx] = st.radio(
            f"**Q{idx + 1}. {q_text}**",
            options,
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Answers"):
        st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        total = len(st.session_state.quiz_data)
        st.divider()
        st.subheader("Results")

        for idx, item in enumerate(st.session_state.quiz_data):
            correct = item.get("answer")
            chosen = user_answers.get(idx)
            is_correct = chosen == correct
            if is_correct:
                score += 1

            status = "✅ Correct" if is_correct else f"❌ Incorrect (Answer: {correct})"
            st.markdown(f"**Q{idx + 1}:** {status}")
            if item.get("explanation"):
                st.caption(item["explanation"])

        st.success(f"Your Score: {score} / {total}")
