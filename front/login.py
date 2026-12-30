"""회원 가입과 로그인을 보여 줍니다."""

import base64
from pathlib import Path

import api_client
import streamlit as st

background_path = Path(__file__).resolve().parents[1] / "data" / "underwater_ui_background.png"
background_data = base64.b64encode(background_path.read_bytes()).decode("ascii")
style_slot = st.empty()
style_slot.html(
    f"""
    <style>
    :root {{
        --login-ocean: #087D91;
        --login-accent: #25BFC4;
        --login-coral: #F47C68;
    }}
    [data-testid="stAppViewContainer"] {{
        background-image:
            linear-gradient(rgba(5, 46, 66, 0.18), rgba(5, 46, 66, 0.18)),
            url("data:image/png;base64,{background_data}") !important;
        background-position: center !important;
        background-repeat: no-repeat !important;
        background-size: cover !important;
        background-attachment: fixed !important;
    }}
    [data-testid="stHeader"],
    [data-testid="stMain"] {{
        background: transparent !important;
    }}
    [data-testid="stMainBlockContainer"] {{
        max-width: 52rem;
        padding-top: 4rem;
    }}
    .st-key-login-hero,
    .st-key-login-panel {{
        background:
            radial-gradient(ellipse at 18% 4%, rgba(255, 255, 255, 0.8), transparent 34%),
            radial-gradient(ellipse at 88% 100%, rgba(73, 211, 235, 0.2), transparent 42%),
            rgba(173, 237, 247, 0.52) !important;
        border: 1px solid rgba(255, 255, 255, 0.76) !important;
        border-radius: 1.6rem;
        padding: 1.35rem 1.6rem;
        box-shadow:
            0 0.65rem 1.8rem rgba(5, 66, 87, 0.16),
            inset 0 1px 2px rgba(255, 255, 255, 0.84);
        backdrop-filter: blur(15px) saturate(145%);
    }}
    .st-key-login-hero {{
        margin-bottom: 1rem;
        border-top: 0.35rem solid var(--login-accent);
    }}
    .st-key-login-hero h1,
    .st-key-login-panel label {{
        color: #073B55;
    }}
    .st-key-login-hero p {{
        color: #245C6C;
    }}
    .st-key-login-panel [data-testid="stTabs"] [role="tablist"] {{
        gap: 0.35rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.64);
    }}
    .st-key-login-panel [data-testid="stTabs"] [role="tab"] {{
        border-radius: 1rem 1rem 0 0;
        color: #245C6C;
    }}
    .st-key-login-panel [data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
        color: #073B55;
        background: rgba(255, 255, 255, 0.35);
    }}
    .st-key-login-panel [data-testid="stForm"] {{
        border: 1px solid rgba(255, 255, 255, 0.62);
        border-radius: 1.2rem;
        background: rgba(166, 231, 244, 0.24);
        padding: 1rem 1.1rem;
        backdrop-filter: blur(12px);
    }}
    .st-key-login-panel [data-testid="stTextInput"] input {{
        border: 1px solid rgba(255, 255, 255, 0.84) !important;
        border-radius: 1rem;
        background:
            radial-gradient(ellipse at 18% 0%, rgba(255, 255, 255, 0.88), transparent 40%),
            rgba(170, 233, 246, 0.58) !important;
        box-shadow: inset 0 1px 2px rgba(255, 255, 255, 0.86);
        backdrop-filter: blur(12px);
    }}
    .st-key-login-panel button[kind="primary"],
    .st-key-login-panel [data-testid="stFormSubmitButton"] button {{
        border: 1px solid rgba(255, 255, 255, 0.6) !important;
        border-radius: 999px;
        background: var(--login-coral) !important;
        color: #ffffff !important;
        font-weight: 700;
    }}
    </style>
    """
)

with st.container(key="login-hero"):
    st.title("버추얼 아이돌")
    st.caption("아이돌과 이야기하고, 일정을 확인해 보세요.")

with st.container(key="login-panel"):
    login_tab, signup_tab = st.tabs(["로그인", "회원 가입"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("아이디", key="login_username")
            password = st.text_input("비밀번호", type="password", key="login_password")
            submitted = st.form_submit_button("로그인", type="primary")
        if submitted:
            try:
                login_result = api_client.request(
                    "POST",
                    "/auth/login",
                    body={"username": username, "password": password},
                )
                user = api_client.request("GET", "/users/me", token=login_result["access_token"])
                st.session_state.access_token = login_result["access_token"]
                st.session_state.current_user = user
                st.rerun()
            except api_client.ApiError as error:
                if error.status_code == 401:
                    st.error("아이디나 비밀번호를 확인해 주세요.")
                else:
                    api_client.show_error(error)

    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("아이디", key="signup_username")
            new_password = st.text_input("비밀번호", type="password", key="signup_password")
            nickname = st.text_input("닉네임", key="signup_nickname")
            signup = st.form_submit_button("가입하기")
        if signup:
            try:
                api_client.request(
                    "POST",
                    "/auth/signup",
                    body={
                        "username": new_username,
                        "password": new_password,
                        "nickname": nickname,
                    },
                )
                st.success("가입했어요. 로그인 탭에서 로그인해 주세요.")
            except api_client.ApiError as error:
                if error.status_code == 409:
                    st.error("이미 사용 중인 아이디입니다.")
                else:
                    api_client.show_error(error)
