"""Modern AI Chat interface with welcome screen, suggested prompts, citations, and copy widget."""

from datetime import datetime
from typing import Any, Dict, List, Optional

import streamlit as st
from core.rag_pipeline import RAGPipeline

QUICK_PROMPTS = [
    (
        "📝 Summarize PDF",
        "Provide a clear, structured summary of the key points from the uploaded document.",
    ),
    (
        "🎯 5 Important Questions",
        "Generate 5 important exam or interview questions with brief answers based on the uploaded document.",
    ),
    (
        "💡 Key Concepts",
        "List and explain the main concepts, topics, and definitions covered in the uploaded document.",
    ),
    (
        "📘 Exam Notes",
        "Generate concise, structured exam revision notes with key takeaways from the uploaded document.",
    ),
]

SUGGESTED_PDF_QUESTIONS = [
    "Summarize this PDF in simple Hinglish",
    "What are the 5 most important topics in this document?",
    "List all key definitions and technical terms from this PDF",
]

SUGGESTED_GENERAL_QUESTIONS = [
    "Explain Retrieval-Augmented Generation (RAG) in simple Hinglish",
    "What is the difference between SQL and NoSQL databases?",
    "Give me 5 important Python interview questions with short answers",
]


def _execute_query(pipeline: RAGPipeline, display_prompt: str) -> None:
    """Send a query to the RAG pipeline, render the response, and update session history."""
    with st.chat_message("user"):
        st.markdown(display_prompt)

    prior_history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages
    ]
    st.session_state.messages.append({"role": "user", "content": display_prompt})

    preferred_lang = st.session_state.get("preferred_language", "Auto (Match My Question)")
    actual_query = display_prompt
    if preferred_lang != "Auto (Match My Question)":
        actual_query = f"{display_prompt}\n\n(Respond clearly in {preferred_lang}.)"

    allow_general_ai = st.session_state.get("allow_general_ai", True)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents and generating answer..."):
            try:
                result = pipeline.ask(
                    question=actual_query,
                    chat_history=prior_history,
                    allow_general_ai=allow_general_ai,
                )
                answer = result["answer"]
                sources = result.get("sources", [])
                mode = result.get("mode", "pdf")

                st.markdown(answer)
                _render_message_footer(answer, sources, mode)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "mode": mode,
                    }
                )
                st.session_state["questions_asked"] = (
                    st.session_state.get("questions_asked", 0) + 1
                )
                st.session_state.setdefault("study_history", []).append(
                    {
                        "timestamp": datetime.now().strftime("%I:%M %p"),
                        "category": "AI Chat",
                        "question": display_prompt,
                        "answer": answer,
                        "sources": sources,
                        "mode": mode,
                    }
                )
            except Exception as exc:
                st.error(f"**Error:** {exc}")


def render_chat_interface(pipeline: RAGPipeline) -> None:
    """Render the full AI Chat workspace."""
    has_docs = bool(pipeline.get_indexed_documents())

    head_col, clear_col = st.columns([4.5, 1])
    with head_col:
        st.markdown(
            '<div class="chat-top-title">💬 AI Study Chat</div>'
            '<div class="chat-top-sub">Ask questions from your uploaded PDFs or explore general topics in English, Hinglish, or Hindi.</div>',
            unsafe_allow_html=True,
        )
    with clear_col:
        if st.button("🗑️ Clear Chat", use_container_width=True, disabled=not st.session_state.messages):
            st.session_state["messages"] = []
            st.rerun()

    # Empty-state Welcome Screen with Suggested Questions
    if not st.session_state.messages:
        welcome_html = (
            '<div class="chat-welcome">'
            '<div class="welcome-title">How can I help you study today?</div>'
            '<div class="welcome-sub">Try one of the suggested questions below or type your own question at the bottom.</div>'
            "</div>"
        )
        st.markdown(welcome_html, unsafe_allow_html=True)

        suggestions = SUGGESTED_PDF_QUESTIONS if has_docs else SUGGESTED_GENERAL_QUESTIONS
        s_cols = st.columns(len(suggestions))
        for idx, suggestion in enumerate(suggestions):
            with s_cols[idx]:
                if st.button(f"✨ {suggestion}", key=f"suggest_{idx}", use_container_width=True):
                    st.session_state["pending_prompt"] = suggestion
                    st.rerun()
    else:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
                if message["role"] == "assistant":
                    _render_message_footer(
                        message["content"],
                        message.get("sources", []),
                        message.get("mode", "pdf"),
                    )

    # Compact Quick Actions Bar for Uploaded PDFs
    st.markdown('<div class="quick-bar-label">⚡ Quick PDF Actions</div>', unsafe_allow_html=True)
    q_cols = st.columns(len(QUICK_PROMPTS))
    for idx, (label, full_prompt) in enumerate(QUICK_PROMPTS):
        with q_cols[idx]:
            if st.button(
                label,
                key=f"chat_quick_{idx}",
                use_container_width=True,
                disabled=not has_docs,
            ):
                st.session_state["pending_prompt"] = full_prompt
                st.rerun()

    # Fixed bottom chat input
    chat_prompt = st.chat_input("Ask a question about your PDFs or any general topic...")
    pending_prompt: Optional[str] = st.session_state.pop("pending_prompt", None)
    prompt = pending_prompt or chat_prompt

    if prompt:
        _execute_query(pipeline, prompt)


def _render_message_footer(
    answer: str, sources: List[Dict[str, Any]], mode: str
) -> None:
    """Render PDF page citations, AI mode badge, and a 1-click Copy Answer box."""
    if sources:
        with st.expander("📌 Sources (PDF & Page Numbers)", expanded=False):
            for item in sources:
                pages = ", ".join(str(p) for p in item["pages"])
                st.markdown(f"- **{item['source']}** — Page(s): `{pages}`")
    elif mode == "general":
        st.caption("🌐 Answered using General AI Knowledge")

    with st.expander("📋 Copy Answer", expanded=False):
        st.code(answer, language="markdown")