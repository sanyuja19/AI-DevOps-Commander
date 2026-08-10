"""
frontend/pages/1_Chat.py

Chat interface calling POST /agents/{repo_name}/route — the LangGraph
master router built in Milestones 6-11. Handles all five intents
(repository_qa, docker, cicd, infrastructure, logs) through one box,
exactly as the router was designed to.
"""

import streamlit as st
from api_client import BackendError, route_question

st.set_page_config(page_title="Chat — AI DevOps Commander", page_icon="💬", layout="wide")
st.title("💬 Chat")

active_repo = st.session_state.get("repo_name")
if not active_repo:
    st.info("Go to the Home page and clone or select a repository first.")
    st.stop()

st.caption(f"Chatting about: **{active_repo}**")

st.session_state.setdefault("chat_history", [])

for message in st.session_state["chat_history"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("intent"):
            st.caption(f"intent: `{message['intent']}`" + (f" / `{message['sub_intent']}`" if message.get("sub_intent") else ""))
        if message.get("sources"):
            st.caption("Sources: " + ", ".join(message["sources"]))

question = st.chat_input("Ask about the repo, or request Docker/CI-CD/infra/log help...")
if question:
    st.session_state["chat_history"].append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                result = route_question(active_repo, question)
            st.markdown(result["answer"])
            caption = f"intent: `{result['intent']}`"
            if result.get("sub_intent"):
                caption += f" / `{result['sub_intent']}`"
            st.caption(caption)
            if result.get("sources"):
                st.caption("Sources: " + ", ".join(result["sources"]))

            st.session_state["chat_history"].append({
                "role": "assistant",
                "content": result["answer"],
                "intent": result["intent"],
                "sub_intent": result.get("sub_intent"),
                "sources": result.get("sources"),
            })
        except BackendError as exc:
            st.error(str(exc))
            st.session_state["chat_history"].append({"role": "assistant", "content": f"Error: {exc}"})

if st.session_state["chat_history"] and st.button("Clear chat"):
    st.session_state["chat_history"] = []
    st.rerun()
