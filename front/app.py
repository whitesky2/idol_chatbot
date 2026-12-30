"""버추얼 아이돌 팬·매니저 Streamlit 앱입니다."""

import streamlit as st

st.set_page_config(page_title="버추얼 아이돌", page_icon="🌙", layout="wide")

st.html(
    """
    <style>
    [data-testid="stSidebar"] > div:first-child {
        background:
            radial-gradient(ellipse at 18% 4%, rgba(255, 255, 255, 0.72), transparent 34%),
            radial-gradient(ellipse at 88% 100%, rgba(73, 211, 235, 0.2), transparent 42%),
            rgba(94, 198, 218, 0.38) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.62);
        backdrop-filter: blur(16px) saturate(145%);
    }
    .st-key-account-panel {
        background:
            radial-gradient(ellipse at 18% 4%, rgba(255, 255, 255, 0.8), transparent 34%),
            radial-gradient(ellipse at 88% 100%, rgba(73, 211, 235, 0.22), transparent 42%),
            rgba(173, 237, 247, 0.5) !important;
        border: 1px solid rgba(255, 255, 255, 0.76) !important;
        border-radius: 1.5rem;
        padding: 0.8rem 1rem;
        box-shadow:
            0 0.5rem 1.4rem rgba(5, 66, 87, 0.14),
            inset 0 1px 2px rgba(255, 255, 255, 0.82);
        backdrop-filter: blur(15px) saturate(145%);
    }
    .st-key-account-panel p {
        color: #073B55;
        font-weight: 650;
    }
    .st-key-account-panel button {
        border: 1px solid rgba(255, 255, 255, 0.6) !important;
        border-radius: 999px;
        background: #F47C68 !important;
        color: #ffffff !important;
        font-weight: 700;
    }
    .st-key-account-panel button:hover {
        background: #25BFC4 !important;
        color: #073B55 !important;
    }
    </style>
    """
)

st.session_state.setdefault("access_token", None)
st.session_state.setdefault("current_user", None)

current_user = st.session_state.current_user
login_page = st.Page("login.py", title="로그인·가입", icon=":material/login:")
fan_page = st.Page("fan.py", title="팬 페이지", icon=":material/chat:")
manager_page = st.Page("manager.py", title="매니저 페이지", icon=":material/event:")

if current_user is None:
    page = st.navigation([login_page], position="hidden")
else:
    with st.sidebar.container(key="account-panel"):
        st.markdown(f"**{current_user['nickname']}** · {current_user['role']}")
        if st.button("로그아웃", use_container_width=True):
            st.session_state.pop("access_token", None)
            st.session_state.pop("current_user", None)
            st.rerun()
    pages = {"팬": [fan_page]}
    if current_user["role"] == "manager":
        pages["관리"] = [manager_page]
    page = st.navigation(pages)

page.run()
