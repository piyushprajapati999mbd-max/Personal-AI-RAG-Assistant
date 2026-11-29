"""Modern SaaS-style Glassmorphism Login & Create Account page for Personal AI RAG Assistant."""

import re
import streamlit as st
from core.auth import AuthManager


def _validate_signup_inputs(
    full_name: str,
    email: str,
    phone: str,
    password: str,
    confirm_password: str,
) -> list[str]:
    """Validate sign-up fields and return clear, user-friendly error messages."""
    errors: list[str] = []
    if len(full_name.strip()) < 2:
        errors.append("Full name must be at least 2 characters.")
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$", email.strip().lower()):
        errors.append("Enter a valid email address (e.g. name@gmail.com).")
    digits = re.sub(r"\D", "", phone.strip())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not re.match(r"^[6-9]\d{9}$", digits):
        errors.append("Enter a valid 10-digit Indian mobile number.")
    if len(password) < 6:
        errors.append("Password must be at least 6 characters long.")
    if password != confirm_password:
        errors.append("Passwords do not match.")
    return errors


def render_auth_page(auth: AuthManager) -> None:
    """Render a responsive, animated SaaS Login / Create Account screen."""
    st.markdown(
        """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Hide sidebar and default Streamlit chrome on auth screen */
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
.stDeployButton,
[data-testid="stAppDeployButton"],
#MainMenu,
footer {
    display: none !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
    height: 0 !important;
}

/* Deep Midnight SaaS Background with subtle dot-grid + radial glow */
[data-testid="stAppViewContainer"] {
    background-color: #050816 !important;
    background-image:
        radial-gradient(circle at 12% 18%, rgba(59, 130, 246, 0.16), transparent 38%),
        radial-gradient(circle at 88% 82%, rgba(139, 92, 246, 0.18), transparent 42%),
        radial-gradient(rgba(148, 163, 184, 0.08) 1px, transparent 1px) !important;
    background-size: 100% 100%, 100% 100%, 28px 28px !important;
    overflow-x: hidden;
}

.block-container {
    padding: 2.2rem 2rem 2rem 2rem !important;
    max-width: 1140px !important;
}

/* Floating Aurora Orbs */
.aurora-orb-1, .aurora-orb-2 {
    position: fixed;
    border-radius: 50%;
    filter: blur(110px);
    z-index: 0;
    pointer-events: none;
    opacity: 0.35;
}
.aurora-orb-1 {
    width: 400px; height: 400px;
    background: #4F46E5;
    top: -120px; left: -100px;
    animation: floatOrb1 11s ease-in-out infinite alternate;
}
.aurora-orb-2 {
    width: 360px; height: 360px;
    background: #9333EA;
    bottom: -110px; right: -90px;
    animation: floatOrb2 13s ease-in-out infinite alternate;
}

@keyframes floatOrb1 {
    0%   { transform: translate(0, 0) scale(1); }
    100% { transform: translate(55px, 40px) scale(1.1); }
}
@keyframes floatOrb2 {
    0%   { transform: translate(0, 0) scale(1); }
    100% { transform: translate(-50px, -35px) scale(1.12); }
}
@keyframes fadeSlideUp {
    0%   { opacity: 0; transform: translateY(16px); }
    100% { opacity: 1; transform: translateY(0); }
}
@keyframes shimmerGradient {
    0%   { background-position: 0% 50%; }
    100% { background-position: 200% 50%; }
}

/* Left Hero Section */
.hero-panel {
    position: relative;
    z-index: 2;
    padding: 0.4rem 1.2rem 0.5rem 0;
    animation: fadeSlideUp 0.65s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.brand-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.36rem 0.9rem;
    border-radius: 999px;
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(129, 140, 248, 0.34);
    color: #C7D2FE;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.25px;
    margin-bottom: 1rem;
}
.badge-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #60A5FA;
    box-shadow: 0 0 10px #60A5FA;
}
.hero-heading {
    font-size: 2.75rem;
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -1px;
    margin-bottom: 0.85rem;
    color: #F8FAFC;
}
.hero-heading span {
    background: linear-gradient(90deg, #60A5FA, #818CF8, #C084FC, #60A5FA);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmerGradient 6s linear infinite;
}
.hero-desc {
    color: #94A3B8;
    font-size: 0.96rem;
    line-height: 1.6;
    margin-bottom: 1.4rem;
    max-width: 480px;
}

/* Feature Cards with SVG Icon Badges */
.feature-card {
    display: flex;
    align-items: flex-start;
    gap: 0.9rem;
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 14px;
    padding: 0.88rem 1.05rem;
    margin-bottom: 0.78rem;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}
.feature-card:hover {
    transform: translateY(-2px);
    border-color: rgba(129, 140, 248, 0.5);
    box-shadow: 0 10px 26px rgba(15, 23, 42, 0.55);
}
.icon-badge {
    flex-shrink: 0;
    width: 38px; height: 38px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.2), rgba(147, 51, 234, 0.24));
    border: 1px solid rgba(129, 140, 248, 0.34);
    color: #A5B4FC;
}
.feature-title {
    color: #F1F5F9;
    font-weight: 700;
    font-size: 0.93rem;
    margin-bottom: 0.16rem;
}
.feature-sub {
    color: #94A3B8;
    font-size: 0.83rem;
    line-height: 1.42;
}

/* Right Auth Panel Header */
.auth-card-header {
    margin-bottom: 0.85rem;
    animation: fadeSlideUp 0.6s ease forwards;
}
.auth-card-title {
    font-size: 1.55rem;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: -0.4px;
    margin-bottom: 0.18rem;
}
.auth-card-sub {
    font-size: 0.87rem;
    color: #94A3B8;
}

/* Segmented Pill Tabs */
[data-baseweb="tab-list"] {
    background: rgba(15, 23, 42, 0.82) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 12px !important;
    padding: 4px !important;
    gap: 6px !important;
    margin-bottom: 0.9rem !important;
}
[data-baseweb="tab"] {
    flex: 1 !important;
    justify-content: center !important;
    border-radius: 9px !important;
    color: #94A3B8 !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.55rem 0.8rem !important;
    transition: all 0.22s ease !important;
}
[data-baseweb="tab"]:hover {
    color: #E2E8F0 !important;
}
[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(90deg, #4F46E5, #7C3AED) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.4) !important;
}
[data-baseweb="tab-highlight"],
[data-baseweb="tab-border"] {
    display: none !important;
}

/* Glassmorphism Form Card */
[data-testid="stForm"] {
    background: rgba(15, 23, 42, 0.76) !important;
    backdrop-filter: blur(22px) !important;
    -webkit-backdrop-filter: blur(22px) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-top: 1px solid rgba(165, 180, 252, 0.34) !important;
    border-radius: 18px !important;
    padding: 1.5rem 1.5rem 1.35rem 1.5rem !important;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.48),
                0 0 32px rgba(79, 70, 229, 0.12) !important;
    animation: fadeSlideUp 0.72s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

/* Clean Input Styling */
[data-testid="stTextInput"] label {
    color: #CBD5E1 !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    margin-bottom: 0.2rem !important;
}
[data-testid="stTextInput"] input {
    background-color: rgba(2, 6, 23, 0.72) !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 11px !important;
    color: #F8FAFC !important;
    font-size: 0.92rem !important;
    padding: 0.62rem 0.9rem !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease !important;
}
[data-testid="stTextInput"] input::placeholder {
    color: #64748B !important;
}
[data-testid="stTextInput"] input:focus {
    border-color: #818CF8 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.26) !important;
    background-color: rgba(15, 23, 42, 0.96) !important;
}

/* Gradient Primary Submit Button */
[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(90deg, #3B82F6, #6366F1, #9333EA) !important;
    background-size: 200% auto !important;
    color: #FFFFFF !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    border: none !important;
    border-radius: 11px !important;
    padding: 0.65rem 1rem !important;
    margin-top: 0.5rem !important;
    box-shadow: 0 8px 24px rgba(99, 102, 241, 0.36) !important;
    transition: all 0.25s ease !important;
}
[data-testid="stFormSubmitButton"] button:hover {
    background-position: right center !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 12px 28px rgba(139, 92, 246, 0.5) !important;
}
[data-testid="stFormSubmitButton"] button:active {
    transform: translateY(0) !important;
}

.auth-footer {
    text-align: center;
    color: #64748B;
    font-size: 0.78rem;
    margin-top: 0.9rem;
    letter-spacing: 0.15px;
}

@media (max-width: 1024px) {
    .block-container { padding: 1.8rem 1.4rem !important; }
    .hero-heading { font-size: 2.25rem; }
}
@media (max-width: 768px) {
    .block-container { padding: 1.2rem 1rem !important; }
    .hero-panel { padding: 0 0 1rem 0; }
    .hero-heading { font-size: 1.95rem; }
    .hero-desc { font-size: 0.92rem; margin-bottom: 1.15rem; }
    [data-testid="stForm"] { padding: 1.2rem 1.1rem !important; }
}
</style>
<div class="aurora-orb-1"></div>
<div class="aurora-orb-2"></div>""",
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.12, 1], gap="large")

    with left_col:
        hero_html = (
            '<div class="hero-panel">'
            '<div class="brand-badge"><span class="badge-dot"></span>Powered by Google Gemini &amp; FAISS</div>'
            '<div class="hero-heading">Personal AI<br><span>RAG Assistant</span></div>'
            '<div class="hero-desc">Turn your PDF notes, textbooks, and research papers into an interactive knowledge workspace with instant summaries, page-level citations, and multilingual AI answers.</div>'
            '<div class="feature-card">'
            '<div class="icon-badge"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg></div>'
            '<div><div class="feature-title">Grounded PDF Intelligence</div><div class="feature-sub">Semantic FAISS vector search with verified PDF filenames and page citations.</div></div>'
            '</div>'
            '<div class="feature-card">'
            '<div class="icon-badge"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg></div>'
            '<div><div class="feature-title">Hinglish, Hindi &amp; English Support</div><div class="feature-sub">Ask naturally in your preferred language across both uploaded PDFs and general topics.</div></div>'
            '</div>'
            '<div class="feature-card">'
            '<div class="icon-badge"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg></div>'
            '<div><div class="feature-title">One-Click Study &amp; Exam Prep</div><div class="feature-sub">Generate structured PDF summaries, key concepts, and 5 important questions instantly.</div></div>'
            '</div>'
            '</div>'
        )
        st.markdown(hero_html, unsafe_allow_html=True)

    with right_col:
        st.markdown(
            '<div class="auth-card-header">'
            '<div class="auth-card-title">Welcome back</div>'
            '<div class="auth-card-sub">Sign in with your Gmail or mobile number to continue.</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        login_tab, signup_tab = st.tabs(["Sign In", "Create Account"])

        with login_tab:
            with st.form("login_form", clear_on_submit=False):
                identifier = st.text_input(
                    "Gmail or Mobile Number",
                    placeholder="name@gmail.com or 9876543210",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                )
                submitted = st.form_submit_button("Sign In →", use_container_width=True)

            if submitted:
                if not identifier.strip() or not password:
                    st.error("Please enter both your Gmail/Mobile Number and password.")
                else:
                    user = auth.authenticate_user(identifier, password)
                    if user:
                        st.session_state["user"] = user
                        st.session_state["messages"] = []
                        st.rerun()
                    else:
                        st.error("Invalid credentials. Please check your Gmail/Mobile Number and password.")

        with signup_tab:
            with st.form("signup_form", clear_on_submit=False):
                full_name = st.text_input("Full Name", placeholder="e.g. Piyush Kumar")
                email = st.text_input("Gmail / Email Address", placeholder="e.g. name@gmail.com")
                phone = st.text_input("Mobile Number", placeholder="10-digit number (e.g. 9876543210)")
                new_password = st.text_input(
                    "Password", type="password", placeholder="Minimum 6 characters"
                )
                confirm_password = st.text_input(
                    "Confirm Password", type="password", placeholder="Re-enter your password"
                )
                reg_submitted = st.form_submit_button(
                    "Create Account →", use_container_width=True
                )

            if reg_submitted:
                validation_errors = _validate_signup_inputs(
                    full_name, email, phone, new_password, confirm_password
                )
                if validation_errors:
                    st.error("\n".join(f"• {err}" for err in validation_errors))
                else:
                    ok, msg = auth.register_user(full_name, email, phone, new_password)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

        st.markdown(
            '<div class="auth-footer">Protected by local SQLite storage &amp; salted PBKDF2-SHA256 encryption</div>',
            unsafe_allow_html=True,
        )