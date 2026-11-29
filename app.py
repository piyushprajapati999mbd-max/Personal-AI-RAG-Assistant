"""Main entry point for the Personal AI RAG Assistant - AI SaaS Workspace."""

import streamlit as st

from config.settings import settings
from core.auth import AuthManager
from core.rag_pipeline import RAGPipeline
from ui.auth_page import render_auth_page
from ui.chat import render_chat_interface
from ui.pages import (
    render_dashboard,
    render_documents_page,
    render_exam_prep_page,
    render_settings_page,
    render_study_history_page,
)
from ui.sidebar import render_sidebar
from utils.exceptions import ConfigurationError, RAGBaseError
from utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(
    page_title="Personal AI RAG Assistant",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_workspace_css() -> None:
    """Inject consistent Midnight AI SaaS styling across all workspace pages."""
    st.markdown(
        """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

.stDeployButton, [data-testid="stAppDeployButton"], #MainMenu, footer {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Deep Midnight Background */
[data-testid="stAppViewContainer"] {
    background-color: #050816 !important;
    background-image:
        radial-gradient(circle at 12% 10%, rgba(59, 130, 246, 0.14), transparent 36%),
        radial-gradient(circle at 88% 88%, rgba(139, 92, 246, 0.14), transparent 40%) !important;
}

[data-testid="stSidebar"] {
    background: rgba(10, 15, 30, 0.96) !important;
    border-right: 1px solid rgba(148, 163, 184, 0.14) !important;
}

.block-container {
    padding-top: 1.8rem !important;
    padding-bottom: 2.2rem !important;
    max-width: 1200px !important;
}

/* Sidebar User Profile */
.sidebar-profile {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.65rem 0.75rem;
    border-radius: 12px;
    background: rgba(30, 41, 59, 0.55);
    border: 1px solid rgba(129, 140, 248, 0.24);
    margin-bottom: 0.7rem;
}
.avatar-circle {
    width: 36px; height: 36px;
    border-radius: 50%;
    background: linear-gradient(135deg, #3B82F6, #9333EA);
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.88rem;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.profile-name {
    color: #F8FAFC;
    font-weight: 700;
    font-size: 0.95rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.sidebar-section-label {
    color: #64748B;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 1px;
    margin-bottom: 0.45rem;
}

/* Hero Headers */
.dash-hero {
    margin-bottom: 1.4rem;
}
.dash-greeting {
    color: #A5B4FC;
    font-size: 0.88rem;
    font-weight: 600;
    margin-bottom: 0.2rem;
}
.dash-title {
    font-size: 2.25rem;
    font-weight: 800;
    letter-spacing: -0.6px;
    line-height: 1.18;
    background: linear-gradient(90deg, #60A5FA, #818CF8, #C084FC);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.25rem;
}
.dash-subtitle {
    color: #94A3B8;
    font-size: 0.92rem;
}

.section-heading {
    color: #E2E8F0;
    font-size: 1.08rem;
    font-weight: 700;
    margin-top: 1.4rem;
    margin-bottom: 0.75rem;
}

/* Stat Cards */
.stat-card {
    background: rgba(15, 23, 42, 0.72);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-top: 1px solid rgba(129, 140, 248, 0.34);
    border-radius: 16px;
    padding: 1.1rem 1.2rem;
    margin-bottom: 0.85rem;
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.stat-card:hover {
    transform: translateY(-2px);
    border-color: rgba(129, 140, 248, 0.5);
}
.stat-top {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    margin-bottom: 0.45rem;
}
.stat-icon { font-size: 1.05rem; }
.stat-label { color: #94A3B8; font-size: 0.82rem; font-weight: 600; }
.stat-value { color: #F8FAFC; font-size: 1.65rem; font-weight: 800; line-height: 1.2; }
.stat-sub { color: #64748B; font-size: 0.78rem; margin-top: 0.25rem; }

/* Action Cards */
.action-card {
    background: rgba(15, 23, 42, 0.68);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 14px;
    padding: 1rem 1.1rem;
    margin-bottom: 0.5rem;
    min-height: 92px;
}
.action-title { color: #F1F5F9; font-weight: 700; font-size: 0.96rem; margin-bottom: 0.3rem; }
.action-desc { color: #94A3B8; font-size: 0.82rem; line-height: 1.45; }

/* File & History Cards */
.file-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 12px;
    padding: 0.68rem 0.95rem;
    margin-bottom: 0.55rem;
}
.file-name { color: #E2E8F0; font-weight: 600; font-size: 0.88rem; word-break: break-word; }
.file-meta { color: #94A3B8; font-size: 0.8rem; }
.pill-badge {
    background: rgba(99, 102, 241, 0.18);
    border: 1px solid rgba(129, 140, 248, 0.35);
    color: #C7D2FE;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    white-space: nowrap;
}

.history-card {
    background: rgba(15, 23, 42, 0.65);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 12px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.6rem;
}
.history-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #64748B;
    font-size: 0.78rem;
    margin-bottom: 0.35rem;
}
.history-q { color: #E2E8F0; font-size: 0.9rem; font-weight: 600; }

.empty-card {
    text-align: center;
    background: rgba(15, 23, 42, 0.55);
    border: 1px dashed rgba(148, 163, 184, 0.26);
    border-radius: 16px;
    padding: 2.2rem 1.4rem;
}
.empty-title { color: #E2E8F0; font-size: 1.05rem; font-weight: 700; margin-bottom: 0.35rem; }
.empty-sub { color: #94A3B8; font-size: 0.86rem; max-width: 460px; margin: 0 auto; }

/* Chat Workspace */
.chat-top-title {
    font-size: 1.85rem;
    font-weight: 800;
    background: linear-gradient(90deg, #60A5FA, #818CF8, #C084FC);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.15rem;
}
.chat-top-sub { color: #94A3B8; font-size: 0.88rem; margin-bottom: 1.1rem; }
.chat-welcome {
    text-align: center;
    background: rgba(15, 23, 42, 0.62);
    border: 1px solid rgba(129, 140, 248, 0.22);
    border-radius: 18px;
    padding: 2rem 1.4rem;
    margin-bottom: 1rem;
}
.welcome-title { color: #F8FAFC; font-size: 1.35rem; font-weight: 800; margin-bottom: 0.3rem; }
.welcome-sub { color: #94A3B8; font-size: 0.9rem; }
.quick-bar-label {
    color: #94A3B8;
    font-size: 0.8rem;
    font-weight: 600;
    margin-top: 1rem;
    margin-bottom: 0.45rem;
}

[data-testid="stChatMessage"] {
    background: rgba(15, 23, 42, 0.76) !important;
    backdrop-filter: blur(12px);
    border: 1px solid rgba(148, 163, 184, 0.16) !important;
    border-radius: 14px !important;
    padding: 1rem 1.2rem !important;
    margin-bottom: 0.85rem !important;
}

/* System Status Rows */
.sys-row {
    display: flex;
    justify-content: space-between;
    padding: 0.5rem 0;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
    font-size: 0.86rem;
    color: #94A3B8;
}
.sys-row:last-child { border-bottom: none; }
.sys-row strong { color: #F1F5F9; }

/* Buttons */
.stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}
.stButton > button[kind="secondary"] {
    border: 1px solid rgba(129, 140, 248, 0.28) !important;
    background: rgba(15, 23, 42, 0.72) !important;
    color: #E2E8F0 !important;
}
.stButton > button[kind="secondary"]:hover {
    border-color: #818CF8 !important;
    background: rgba(30, 41, 59, 0.92) !important;
    box-shadow: 0 0 14px rgba(99, 102, 241, 0.28) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #4F46E5, #7C3AED) !important;
    border: none !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.35) !important;
}

@media (max-width: 768px) {
    .dash-title { font-size: 1.7rem; }
    .chat-top-title { font-size: 1.5rem; }
}
</style>""",
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner="Initializing AI models and vector store...")
def load_rag_pipeline() -> RAGPipeline:
    settings.validate()
    return RAGPipeline()


@st.cache_resource
def load_auth_manager() -> AuthManager:
    return AuthManager()


def init_session_state() -> None:
    defaults = {
        "messages": [],
        "user": None,
        "current_page": "Dashboard",
        "allow_general_ai": True,
        "preferred_language": "Auto (Match My Question)",
        "questions_asked": 0,
        "study_history": [],
        "last_exam_output": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def main() -> None:
    init_session_state()
    auth = load_auth_manager()

    if not st.session_state.user:
        render_auth_page(auth)
        return

    inject_workspace_css()

    try:
        pipeline = load_rag_pipeline()
    except (ConfigurationError, RAGBaseError) as exc:
        st.error(f"**Startup Error:** {exc}")
        st.stop()

    render_sidebar(pipeline)

    page = st.session_state.get("current_page", "Dashboard")
    if page == "Dashboard":
        render_dashboard(pipeline)
    elif page == "My Documents":
        render_documents_page(pipeline)
    elif page == "AI Chat":
        render_chat_interface(pipeline)
    elif page == "Exam Preparation":
        render_exam_prep_page(pipeline)
    elif page == "Study History":
        render_study_history_page()
    elif page == "Settings":
        render_settings_page(pipeline)
    else:
        render_dashboard(pipeline)


if __name__ == "__main__":
    main()