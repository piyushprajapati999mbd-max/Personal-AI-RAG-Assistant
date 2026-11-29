"""Modular SaaS workspace pages: Dashboard, My Documents, Exam Prep, Study History, Settings."""

from datetime import datetime
from typing import Any, Dict, List

import streamlit as st
from config.settings import settings
from core.rag_pipeline import RAGPipeline


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _render_sources_expander(sources: List[Dict[str, Any]]) -> None:
    if not sources:
        return
    with st.expander("📌 Sources (PDF & Page Numbers)", expanded=False):
        for item in sources:
            pages = ", ".join(str(p) for p in item["pages"])
            st.markdown(f"- **{item['source']}** — Page(s): `{pages}`")


def _trigger_chat_prompt(prompt_text: str) -> None:
    """Navigate to AI Chat and immediately execute the selected prompt."""
    st.session_state["pending_prompt"] = prompt_text
    st.session_state["current_page"] = "AI Chat"
    st.rerun()


# =====================================================================
# 1. DASHBOARD PAGE
# =====================================================================
def render_dashboard(pipeline: RAGPipeline) -> None:
    """Render the overview dashboard with metrics, quick actions, and recent activity."""
    user = st.session_state.get("user") or {}
    full_name = user.get("full_name", "Student")

    indexed_docs = pipeline.get_indexed_documents()
    total_pdfs = len(indexed_docs)
    total_chunks = sum(indexed_docs.values())
    questions_asked = st.session_state.get("questions_asked", 0)
    ai_mode_label = (
        "Hybrid AI" if st.session_state.get("allow_general_ai", True) else "Strict PDF"
    )
    ai_mode_sub = (
        "PDF + General Knowledge"
        if st.session_state.get("allow_general_ai", True)
        else "Uploaded PDFs Only"
    )

    hero_html = (
        '<div class="dash-hero">'
        f'<div class="dash-greeting">Welcome back, {full_name}</div>'
        '<div class="dash-title">Personal AI RAG Assistant</div>'
        '<div class="dash-subtitle">Document Intelligence &amp; Exam Prep Workspace • Powered by Google Gemini, LangChain, Hugging Face &amp; FAISS</div>'
        "</div>"
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    # 4 Statistics Cards
    c1, c2, c3, c4 = st.columns(4)
    stats = [
        (c1, "📄", "Uploaded PDFs", str(total_pdfs), "Ready in Document Hub"),
        (c2, "🧩", "Indexed Chunks", str(total_chunks), "Stored in FAISS vectors"),
        (c3, "💬", "Questions Asked", str(questions_asked), "This study session"),
        (c4, "🤖", "AI Mode Status", ai_mode_label, ai_mode_sub),
    ]
    for col, icon, label, val, sub in stats:
        with col:
            card_html = (
                '<div class="stat-card">'
                f'<div class="stat-top"><span class="stat-icon">{icon}</span><span class="stat-label">{label}</span></div>'
                f'<div class="stat-value">{val}</div>'
                f'<div class="stat-sub">{sub}</div>'
                "</div>"
            )
            st.markdown(card_html, unsafe_allow_html=True)

    st.markdown('<div class="section-heading">⚡ Quick Actions</div>', unsafe_allow_html=True)

    has_docs = total_pdfs > 0
    if not has_docs:
        st.info("Upload and index at least one PDF in **My Documents** to unlock PDF Quick Actions, or jump into **AI Chat** for General AI questions.")

    quick_actions = [
        (
            "📝 Summarize PDF",
            "Structured overview of key points from your uploaded notes.",
            "Provide a clear, structured summary of the key points from the uploaded document.",
            True,
        ),
        (
            "🎯 5 Important Questions",
            "High-probability exam and viva questions with brief answers.",
            "Generate 5 important exam or interview questions with brief answers based on the uploaded document.",
            True,
        ),
        (
            "💡 Extract Key Concepts",
            "Core definitions, terms, and main topics explained clearly.",
            "List and explain the main concepts, topics, and definitions covered in the uploaded document.",
            True,
        ),
        (
            "📘 Generate Exam Notes",
            "Concise bullet-point revision notes ready for exams.",
            "Generate clean, well-structured exam revision notes with headings and key takeaways from the uploaded document.",
            True,
        ),
        (
            "💬 Ask Questions from PDF",
            "Open the interactive AI Chat with citations and Hinglish support.",
            None,
            False,
        ),
    ]

    row1 = st.columns(3)
    row2 = st.columns(2)
    slots = list(row1) + list(row2)

    for idx, (title, desc, prompt_text, needs_pdf) in enumerate(quick_actions):
        with slots[idx]:
            action_html = (
                '<div class="action-card">'
                f'<div class="action-title">{title}</div>'
                f'<div class="action-desc">{desc}</div>'
                "</div>"
            )
            st.markdown(action_html, unsafe_allow_html=True)
            btn_label = "Launch Action →" if prompt_text else "Open AI Chat →"
            if st.button(
                btn_label,
                key=f"dash_qa_{idx}",
                use_container_width=True,
                disabled=(needs_pdf and not has_docs),
            ):
                if prompt_text:
                    _trigger_chat_prompt(prompt_text)
                else:
                    st.session_state["current_page"] = "AI Chat"
                    st.rerun()

    # Recent Study Activity Preview
    history = st.session_state.get("study_history", [])
    st.markdown('<div class="section-heading">🕒 Recent Activity</div>', unsafe_allow_html=True)
    if not history:
        st.caption("No study activity yet. Start a conversation in AI Chat or generate revision material in Exam Preparation.")
    else:
        for entry in reversed(history[-3:]):
            badge = entry.get("category", "AI Chat")
            ts = entry.get("timestamp", "")
            q_preview = entry.get("question", "")[:110]
            preview_html = (
                '<div class="history-card">'
                f'<div class="history-meta"><span class="pill-badge">{badge}</span><span>{ts}</span></div>'
                f'<div class="history-q">{q_preview}</div>'
                "</div>"
            )
            st.markdown(preview_html, unsafe_allow_html=True)


# =====================================================================
# 2. MY DOCUMENTS PAGE
# =====================================================================
def render_documents_page(pipeline: RAGPipeline) -> None:
    """Render the dedicated PDF upload, indexing progress, and document management page."""
    st.markdown(
        '<div class="dash-hero">'
        '<div class="dash-title">📁 My Documents</div>'
        '<div class="dash-subtitle">Upload PDF notes, monitor indexing progress, and manage your FAISS vector knowledge base.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    upload_col, list_col = st.columns([1.1, 1], gap="large")

    with upload_col:
        st.markdown('<div class="section-heading">Upload &amp; Index PDFs</div>', unsafe_allow_html=True)
        uploaded_files = st.file_uploader(
            "Drag and drop PDF files here or click Browse files",
            type=["pdf"],
            accept_multiple_files=True,
            key="doc_page_uploader",
        )

        if uploaded_files:
            st.caption(f"Selected {len(uploaded_files)} file(s) ready for indexing:")
            for f in uploaded_files:
                file_card = (
                    '<div class="file-row">'
                    f'<span class="file-name">📄 {f.name}</span>'
                    f'<span class="file-meta">{_format_size(f.size)}</span>'
                    "</div>"
                )
                st.markdown(file_card, unsafe_allow_html=True)

        if st.button(
            "⚡ Process & Index Documents",
            use_container_width=True,
            disabled=not uploaded_files,
            key="doc_page_process_btn",
        ):
            progress_bar = st.progress(0, text="Starting PDF processing...")
            status_box = st.empty()
            total = len(uploaded_files)
            success_count = 0

            for idx, file in enumerate(uploaded_files, start=1):
                status_box.info(f"Processing ({idx}/{total}): **{file.name}** ...")
                try:
                    info = pipeline.ingest_uploaded_file(file)
                    success_count += 1
                    st.success(f"Indexed **{info['filename']}** — {info['chunks']} vector chunks created.")
                except Exception as exc:
                    st.error(f"Failed to index **{file.name}**: {exc}")
                progress_bar.progress(int((idx / total) * 100), text=f"Completed {idx}/{total}")

            if success_count > 0:
                status_box.success(f"Successfully indexed {success_count} of {total} PDF(s) into FAISS.")
                st.rerun()

    with list_col:
        st.markdown('<div class="section-heading">📚 Indexed Knowledge Base</div>', unsafe_allow_html=True)
        indexed_docs = pipeline.get_indexed_documents()

        if not indexed_docs:
            st.markdown(
                '<div class="empty-card">'
                '<div class="empty-title">No PDFs Indexed Yet</div>'
                '<div class="empty-sub">Upload your lecture notes, textbooks, or project reports on the left to build your searchable vector store.</div>'
                "</div>",
                unsafe_allow_html=True,
            )
        else:
            total_chunks = sum(indexed_docs.values())
            st.caption(f"{len(indexed_docs)} document(s) • {total_chunks} total searchable chunks")

            for fname, count in indexed_docs.items():
                c_info, c_del = st.columns([4.2, 1])
                with c_info:
                    doc_html = (
                        '<div class="file-row">'
                        f'<span class="file-name">📄 {fname}</span>'
                        f'<span class="pill-badge">{count} chunks</span>'
                        "</div>"
                    )
                    st.markdown(doc_html, unsafe_allow_html=True)
                with c_del:
                    if st.button("🗑️", key=f"doc_page_del_{fname}", help=f"Remove {fname}", use_container_width=True):
                        pipeline.delete_document(fname)
                        st.rerun()

            st.markdown("")
            if st.button("🧹 Clear All Indexed Documents", use_container_width=True, key="doc_page_clear_all"):
                pipeline.clear_all_documents()
                st.rerun()


# =====================================================================
# 3. EXAM PREPARATION PAGE
# =====================================================================
def render_exam_prep_page(pipeline: RAGPipeline) -> None:
    """Render the Exam Preparation studio backed directly by the RAGPipeline."""
    st.markdown(
        '<div class="dash-hero">'
        '<div class="dash-title">🎓 Exam Preparation Studio</div>'
        '<div class="dash-subtitle">Generate chapter-wise summaries, MCQs, and university-style 2, 5, and 10-mark answers in Simple English or Hinglish.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    indexed_docs = pipeline.get_indexed_documents()
    has_docs = bool(indexed_docs)

    if not has_docs:
        st.warning("No PDFs are currently indexed. Upload your study notes in **My Documents** first (or keep General AI Mode ON to generate exam material by topic).")

    col1, col2 = st.columns(2)
    with col1:
        prep_mode = st.selectbox(
            "Select Study Material Type",
            [
                "Chapter-wise Summary",
                "Important Exam Questions",
                "Multiple Choice Questions (MCQs)",
                "2-Mark Short Answers",
                "5-Mark Medium Answers",
                "10-Mark Long Detailed Answers",
            ],
        )
    with col2:
        explanation_lang = st.radio(
            "Explanation Language",
            ["Simple English", "Hinglish (Hindi + English)"],
            horizontal=True,
        )

    topic_focus = st.text_input(
        "Optional: Specific Chapter or Topic Focus",
        placeholder="Leave blank to cover the entire uploaded PDF, or enter e.g. 'Normalization', 'Unit 3', 'FAISS'",
    )

    if st.button("✨ Generate Exam Material", use_container_width=True, key="exam_gen_btn"):
        lang_instruction = (
            "Write the entire response in clear, easy-to-understand Simple English."
            if explanation_lang == "Simple English"
            else "Write the entire response in clear, natural Hinglish (Hindi written in Roman script) while keeping technical terms in English."
        )
        scope_text = (
            f"focusing specifically on the topic/chapter: '{topic_focus.strip()}'"
            if topic_focus.strip()
            else "covering the uploaded document thoroughly"
        )

        prompt_map = {
            "Chapter-wise Summary": (
                f"Create a structured chapter-wise / section-wise summary {scope_text}. "
                f"Use clear headings, bullet points, and highlight key definitions. {lang_instruction}"
            ),
            "Important Exam Questions": (
                f"Generate 8 most important university exam and viva questions with concise, accurate answers {scope_text}. {lang_instruction}"
            ),
            "Multiple Choice Questions (MCQs)": (
                f"Generate 10 Multiple Choice Questions (MCQs) with 4 options (A, B, C, D) {scope_text}. "
                f"Provide the correct answer key with a 1-line explanation at the bottom. {lang_instruction}"
            ),
            "2-Mark Short Answers": (
                f"Generate 6 university exam 2-mark short questions and crisp 2–3 line answers {scope_text}. {lang_instruction}"
            ),
            "5-Mark Medium Answers": (
                f"Generate 4 university exam 5-mark questions with well-structured answers (definition, key points, and example) {scope_text}. {lang_instruction}"
            ),
            "10-Mark Long Detailed Answers": (
                f"Generate 2 comprehensive university exam 10-mark questions with detailed, structured long answers "
                f"(introduction, architecture/working, advantages, and conclusion) {scope_text}. {lang_instruction}"
            ),
        }

        final_prompt = prompt_map[prep_mode]
        allow_general_ai = st.session_state.get("allow_general_ai", True)

        with st.spinner(f"Generating {prep_mode} in {explanation_lang}..."):
            try:
                result = pipeline.ask(
                    question=final_prompt,
                    chat_history=[],
                    allow_general_ai=allow_general_ai,
                )
                st.session_state["last_exam_output"] = {
                    "title": f"{prep_mode} ({explanation_lang})",
                    "topic": topic_focus.strip() or "Full Uploaded PDF",
                    "answer": result["answer"],
                    "sources": result.get("sources", []),
                    "mode": result.get("mode", "pdf"),
                }
                st.session_state["questions_asked"] = (
                    st.session_state.get("questions_asked", 0) + 1
                )
                st.session_state.setdefault("study_history", []).append(
                    {
                        "timestamp": datetime.now().strftime("%I:%M %p"),
                        "category": f"Exam Prep • {prep_mode}",
                        "question": f"{prep_mode} — {topic_focus.strip() or 'Uploaded PDF'} ({explanation_lang})",
                        "answer": result["answer"],
                        "sources": result.get("sources", []),
                        "mode": result.get("mode", "pdf"),
                    }
                )
            except Exception as exc:
                st.error(f"**Generation Error:** {exc}")

    output = st.session_state.get("last_exam_output")
    if output:
        st.divider()
        st.markdown(f"### 📘 {output['title']}")
        st.caption(f"Scope: {output['topic']}")
        st.markdown(output["answer"])

        if output.get("sources"):
            _render_sources_expander(output["sources"])
        elif output.get("mode") == "general":
            st.caption("🌐 Generated using General AI Knowledge")

        dl_col, copy_col = st.columns([1, 1])
        with dl_col:
            st.download_button(
                "⬇️ Download as Markdown (.md)",
                data=f"# {output['title']}\n\n{output['answer']}",
                file_name=f"{output['title'].lower().replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with copy_col:
            with st.expander("📋 Copy Generated Material"):
                st.code(output["answer"], language="markdown")


# =====================================================================
# 4. STUDY HISTORY PAGE
# =====================================================================
def render_study_history_page() -> None:
    """Display session Q&A and Exam Prep history with filtering and Markdown export."""
    st.markdown(
        '<div class="dash-hero">'
        '<div class="dash-title">🕒 Study History</div>'
        '<div class="dash-subtitle">Review your past questions, cited PDF answers, and generated exam prep notes from this session.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    history = st.session_state.get("study_history", [])
    if not history:
        st.markdown(
            '<div class="empty-card">'
            '<div class="empty-title">Your Study History is Empty</div>'
            '<div class="empty-sub">Ask questions in AI Chat or generate summaries and MCQs in Exam Preparation — everything will be saved here for easy revision.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    filter_col, export_col, clear_col = st.columns([2, 1.2, 1])
    with filter_col:
        filter_choice = st.selectbox(
            "Filter by Category",
            ["All Activity", "AI Chat", "Exam Prep"],
            label_visibility="collapsed",
        )

    filtered = [
        item
        for item in history
        if filter_choice == "All Activity"
        or (filter_choice == "AI Chat" and item.get("category") == "AI Chat")
        or (filter_choice == "Exam Prep" and str(item.get("category", "")).startswith("Exam Prep"))
    ]

    export_lines = ["# Personal AI RAG Assistant — Study History\n"]
    for idx, item in enumerate(filtered, start=1):
        export_lines.append(f"## {idx}. {item['question']} ({item['timestamp']})\n\n{item['answer']}\n\n---\n")
    export_md = "\n".join(export_lines)

    with export_col:
        st.download_button(
            "⬇️ Export Notes (.md)",
            data=export_md,
            file_name="study_history_notes.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with clear_col:
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state["study_history"] = []
            st.rerun()

    st.caption(f"Showing {len(filtered)} item(s)")
    for item in reversed(filtered):
        with st.expander(f"[{item['timestamp']}] {item['category']} — {item['question'][:85]}", expanded=False):
            st.markdown(item["answer"])
            if item.get("sources"):
                _render_sources_expander(item["sources"])
            elif item.get("mode") == "general":
                st.caption("🌐 Answered using General AI Knowledge")


# =====================================================================
# 5. SETTINGS PAGE
# =====================================================================
def render_settings_page(pipeline: RAGPipeline) -> None:
    """Render working application preferences, system diagnostics, and reset controls."""
    st.markdown(
        '<div class="dash-hero">'
        '<div class="dash-title">⚙️ Settings</div>'
        '<div class="dash-subtitle">Configure AI answer behavior, default explanation language, and manage your local workspace data.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    col_pref, col_sys = st.columns([1.15, 1], gap="large")

    with col_pref:
        st.markdown('<div class="section-heading">🤖 AI Preferences</div>', unsafe_allow_html=True)

        def _sync_ai_mode() -> None:
            st.session_state["allow_general_ai"] = st.session_state["settings_ai_toggle"]

        st.toggle(
            "🌐 Allow General AI Knowledge",
            value=st.session_state.get("allow_general_ai", True),
            key="settings_ai_toggle",
            on_change=_sync_ai_mode,
            help="ON: Answers both PDF and general knowledge topics. OFF: Strict RAG mode (uploaded PDFs only).",
        )

        lang_options = ["Auto (Match My Question)", "Simple English", "Hinglish", "Hindi"]
        current_lang = st.session_state.get("preferred_language", "Auto (Match My Question)")
        selected_lang = st.selectbox(
            "Preferred AI Chat Response Language",
            lang_options,
            index=lang_options.index(current_lang) if current_lang in lang_options else 0,
        )
        st.session_state["preferred_language"] = selected_lang

        st.markdown('<div class="section-heading">🧹 Workspace Controls</div>', unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        with b1:
            if st.button("🔄 Clear Chat History", use_container_width=True, key="settings_clear_chat"):
                st.session_state["messages"] = []
                st.success("Chat history cleared.")
        with b2:
            if st.button("🗑️ Clear All Indexed PDFs", use_container_width=True, key="settings_clear_docs"):
                pipeline.clear_all_documents()
                st.success("All indexed PDFs removed.")
                st.rerun()

    with col_sys:
        st.markdown('<div class="section-heading">📊 System Status</div>', unsafe_allow_html=True)
        indexed_docs = pipeline.get_indexed_documents()
        sys_html = (
            '<div class="stat-card">'
            '<div class="sys-row"><span>LLM Engine</span><strong>Google Gemini (' + settings.gemini_model + ')</strong></div>'
            '<div class="sys-row"><span>Embeddings</span><strong>all-MiniLM-L6-v2 (384-dim)</strong></div>'
            '<div class="sys-row"><span>Vector Store</span><strong>Local FAISS (L2 &le; ' + str(settings.max_l2_distance) + ')</strong></div>'
            '<div class="sys-row"><span>Indexed PDFs</span><strong>' + str(len(indexed_docs)) + ' document(s)</strong></div>'
            '<div class="sys-row"><span>Total Chunks</span><strong>' + str(sum(indexed_docs.values())) + ' chunks</strong></div>'
            '<div class="sys-row"><span>Auth Database</span><strong>SQLite (PBKDF2-SHA256)</strong></div>'
            "</div>"
        )
        st.markdown(sys_html, unsafe_allow_html=True)