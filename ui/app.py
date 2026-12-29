import os
import time
import uuid

import logfire
import requests
import streamlit as st
from dotenv import load_dotenv

# Load environment variables explicitly from the root directory
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=env_path)


# Initialize Logfire when a token is available. Keep observability optional
# for local and public UI deployments.
token = os.getenv("LOGFIRE_TOKEN")
if token:
    try:
        logfire.configure(token=token)
    except Exception:  # noqa: BLE001
        os.environ["LOGFIRE_IGNORE_NO_CONFIG"] = "1"
else:
    os.environ["LOGFIRE_IGNORE_NO_CONFIG"] = "1"


BASE_URL = os.getenv("BACKEND_URL") or "http://localhost:8010"
DOMAINS = [
    "All domains",
    "Demand Planning",
    "Inventory",
    "Supply Chain",
    "Quality & Safety",
    "Packaging",
    "Pricing & Promotions",
    "SKU & NPI",
    "Manufacturing",
    "Retail Execution",
]
AI_AVATAR = "🤖"
USER_AVATAR = "👤"


def api_get(path: str, default=None):
    try:
        response = requests.get(f"{BASE_URL}{path}", timeout=15)
        response.raise_for_status()
        return response.json()
    except Exception as e:  # noqa: BLE001
        logfire.error(f"GET {path} failed: {e}")
        return default


def api_post(path: str, payload: dict, default=None):
    try:
        response = requests.post(f"{BASE_URL}{path}", json=payload, timeout=120)
        response.raise_for_status()
        return response.json()
    except Exception as e:  # noqa: BLE001
        logfire.error(f"POST {path} failed: {e}")
        return default


def new_chat():
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.last_answer = None
    st.session_state.feedback_saved = False


if "session_id" not in st.session_state:
    new_chat()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_answer" not in st.session_state:
    st.session_state.last_answer = None
if "feedback_saved" not in st.session_state:
    st.session_state.feedback_saved = False


st.set_page_config(
    page_title="CPG Knowledge Assistant",
    page_icon="📦",
    layout="wide",
)

# --- SIDEBAR ---
with st.sidebar:
    st.title("📦 CPG Agent OS")
    st.markdown("---")

    if st.button("➕ New Chat", width="stretch", type="primary"):
        new_chat()
        st.rerun()

    st.subheader("🎯 Domain Filter")
    domain = st.selectbox("Restrict retrieval to", DOMAINS, label_visibility="collapsed")

    st.markdown("---")
    st.subheader("🕘 Past Conversations")
    conversations = api_get("/history", default={"conversations": []}).get("conversations", [])
    if not conversations:
        st.caption("No saved chats yet.")
    for conv in conversations[:10]:
        col_load, col_del = st.columns([5, 1])
        with col_load:
            marker = "**" if conv["thread_id"] == st.session_state.session_id else ""
            if st.button(f"{marker}{conv['title'][:34]}", key=f"load_{conv['thread_id']}", width="stretch"):
                data = api_get(f"/history/{conv['thread_id']}", default={"messages": []})
                st.session_state.session_id = conv["thread_id"]
                st.session_state.messages = [
                    {"role": m["role"], "content": m["content"]}
                    for m in data.get("messages", [])
                    if m["role"] in ("user", "assistant")
                ]
                st.session_state.last_answer = None
                st.session_state.feedback_saved = False
                st.rerun()
        with col_del:
            if st.button("✕", key=f"del_{conv['thread_id']}", help="Delete conversation"):
                requests.delete(f"{BASE_URL}/history/{conv['thread_id']}", timeout=15)
                if conv["thread_id"] == st.session_state.session_id:
                    new_chat()
                st.rerun()

    st.markdown("---")
    st.caption(f"Memory ID: {st.session_state.session_id[:8]}")

# --- MAIN CHAT ---
st.title("📦 CPG Knowledge Assistant")
st.caption("Ask about demand planning, inventory, supply chain, quality, packaging, trade promotions, and retail execution.")

for message in st.session_state.messages:
    avatar = AI_AVATAR if message["role"] == "assistant" else USER_AVATAR
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

if st.session_state.last_answer and not st.session_state.feedback_saved:
    st.markdown("**Was this answer helpful?**")
    col_up, col_down, _ = st.columns([1, 1, 6])
    with col_up:
        if st.button("👍 Yes", key="fb_up"):
            api_post("/feedback", {
                "thread_id": st.session_state.session_id,
                "question": st.session_state.last_answer["question"],
                "answer": st.session_state.last_answer["answer"],
                "rating": 1,
            })
            st.session_state.feedback_saved = True
            st.rerun()
    with col_down:
        if st.button("👎 No", key="fb_down"):
            api_post("/feedback", {
                "thread_id": st.session_state.session_id,
                "question": st.session_state.last_answer["question"],
                "answer": st.session_state.last_answer["answer"],
                "rating": 0,
            })
            st.session_state.feedback_saved = True
            st.rerun()
elif st.session_state.feedback_saved:
    st.caption("Thanks for the feedback!")

# Chat Input
if prompt := st.chat_input("Ask about CPG operations..."):
    with logfire.span("💬 User Chat Interaction", user_query=prompt, session_id=st.session_state.session_id):
        history_payload = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
            if m["role"] in ("user", "assistant")
        ]
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.feedback_saved = False
        st.session_state.last_answer = None
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar=AI_AVATAR):
            with st.status("🔍 Agent is thinking...", expanded=True) as status:
                try:
                    with logfire.span("📡 Calling RAG Backend"):
                        data = api_post("/query", {
                            "q": prompt,
                            "thread_id": st.session_state.session_id,
                            "domain": domain,
                            "history": history_payload,
                        })
                        if data is None:
                            raise ConnectionError("Backend request failed")

                    steps = data.get("thought_process", [])
                    for step in steps:
                        st.write(f"⚙️ {step}")

                    status.update(label="✅ Answer Synthesized", state="complete", expanded=False)

                    sources = data.get("sources", [])
                    if sources:
                        with st.expander("📄 View Retrieved Context (Sources)"):
                            for i, source in enumerate(sources):
                                preview = source[:100].replace("\n", " ") + "..."
                                with st.expander(f"Chunk {i+1}: {preview}"):
                                    st.info(source)
                except Exception as e:  # noqa: BLE001
                    logfire.error(f"❌ UI-Backend Connection Failed: {e}")
                    status.update(label="❌ Connection Failed", state="error")
                    st.error("Backend Offline.")
                    st.stop()

            answer_placeholder = st.empty()
            full_answer = data.get("answer") or "No response."
            if full_answer == "No response.":
                st.error(f"Backend returned no answer: {data}")
                st.stop()

            curr_text = ""
            for char in full_answer:
                curr_text += char
                answer_placeholder.markdown(curr_text + "▌")
                time.sleep(0.002)

            answer_placeholder.markdown(full_answer)
            st.session_state.messages.append({"role": "assistant", "content": full_answer})
            st.session_state.last_answer = {"question": prompt, "answer": full_answer}
            logfire.info("✅ Chat cycle completed successfully.")
        st.rerun()
