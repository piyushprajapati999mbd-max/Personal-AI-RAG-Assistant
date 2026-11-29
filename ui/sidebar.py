"""Modern SaaS Sidebar Navigation, User Profile, AI Mode Toggle, and Chat Controls."""

import streamlit as st
from core.rag_pipeline import RAGPipeline

NAV_ITEMS = [
    ("Dashboard", "🏠  Dashboard"),
    ("My Documents", "📁  My Documents"),
    ("AI Chat", "💬  AI Chat"),
    ("Exam Preparation", "🎓  Exam Preparation"),
    ("Study History", "🕒  Study History"),
    ("Settings", "⚙️  Settings"),
]


def render_sidebar(pipeline: RAGPipeline) -> None:
    """Render the SaaS navigation sidebar while preserving user & AI controls."""
    with st.sidebar:
        user = st.session_state.get("user")
        if user:
            full_name = user.get("full_name", "User")
            initials = "".join(part[0].upper() for part in full_name.split()[:2]) or "U"
            profile_html = (
                '<div class="sidebar-profile">'
                f'<div class="avatar-circle">{initials}</div>'
                f'<div class="profile-name">{full_name}</div>'
                "</div>"
            )
            st.markdown(profile_html, unsafe_allow_html=True)

            if st.button("🚪 Logout", use_container_width=True, key="sidebar_logout"):
                st.session_state.pop("user", None)
                st.session_state["messages"] = []
                st.session_state["current_page"] = "Dashboard"
                st.rerun()

        st.divider()
        st.markdown('<div class="sidebar-section-label">WORKSPACE</div>', unsafe_allow_html=True)

        current_page = st.session_state.get("current_page", "Dashboard")
        for page_key, label in NAV_ITEMS:
            is_active = current_page == page_key
            btn_type = "primary" if is_active else "secondary"
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type=btn_type,
            ):
                st.session_state["current_page"] = page_key
                st.rerun()

        st.divider()
        indexed_count = len(pipeline.get_indexed_documents())
        st.caption(f"📚 Indexed PDFs: **{indexed_count}**")

        def _sync_sidebar_ai() -> None:
            st.session_state["allow_general_ai"] = st.session_state["sidebar_ai_toggle"]

        st.toggle(
            "🌐 General AI Mode",
            value=st.session_state.get("allow_general_ai", True),
            key="sidebar_ai_toggle",
            on_change=_sync_sidebar_ai,
            help="ON: Answer both PDF & general topics. OFF: Uploaded PDFs only.",
        )

        if st.button("🔄 Clear Chat History", use_container_width=True, key="sidebar_clear_chat"):
            st.session_state["messages"] = []
            st.rerun()