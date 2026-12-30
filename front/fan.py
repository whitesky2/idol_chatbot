"""팬에게 아이돌 대화·일정·메모를 보여 줍니다."""

import base64
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import api_client
import streamlit as st

THEMES = {
    "기본": {
        "accent": "#25BFC4",
        "highlight": "#FFD66B",
        "coral": "#F47C68",
    },
    "스폰지밥": {
        "accent": "#F4C842",
        "highlight": "#FFDA58",
        "coral": "#F47C68",
    },
    "집게사장": {
        "accent": "#E74B4B",
        "highlight": "#F4C842",
        "coral": "#E8795E",
    },
    "뚱이": {
        "accent": "#E987AE",
        "highlight": "#FFD66B",
        "coral": "#F47C68",
    },
    "징징이": {
        "accent": "#45AEB0",
        "highlight": "#E6C978",
        "coral": "#E8795E",
    },
}


def apply_theme(theme: dict[str, str], background_slot: st.delta_generator.DeltaGenerator) -> None:
    image_path = Path(__file__).resolve().parents[1] / "data" / "underwater_ui_background.png"
    image_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    image_type = "image/png"
    background_slot.html(
        f"""
        <style>
        :root {{
            --fan-accent: {theme["accent"]};
            --fan-highlight: {theme["highlight"]};
            --fan-coral: {theme["coral"]};
        }}
        [data-testid="stAppViewContainer"] {{
            background-image:
                linear-gradient(rgba(5, 46, 66, 0.18), rgba(5, 46, 66, 0.18)),
                url("data:{image_type};base64,{image_data}") !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            background-size: cover !important;
            background-attachment: fixed !important;
        }}
        [data-testid="stHeader"] {{
            background-color: transparent !important;
        }}
        [data-testid="stMain"] {{
            background: transparent;
        }}
        .st-key-fan-hero,
        .st-key-idol-selector-card,
        .st-key-profile-card,
        .st-key-schedule-card,
        .st-key-conversation-card {{
            background:
                radial-gradient(ellipse at 18% 4%, rgba(255, 255, 255, 0.78), transparent 34%),
                radial-gradient(ellipse at 88% 100%, rgba(73, 211, 235, 0.22), transparent 42%),
                rgba(173, 237, 247, 0.48) !important;
            border: 1px solid rgba(255, 255, 255, 0.72) !important;
            border-radius: 1.6rem;
            padding: 1.1rem 1.35rem;
            box-shadow:
                0 0.65rem 1.8rem rgba(5, 66, 87, 0.16),
                inset 0 1px 2px rgba(255, 255, 255, 0.82),
                inset 0 -1px 0 rgba(34, 154, 182, 0.12);
            backdrop-filter: blur(15px) saturate(145%);
        }}
        .st-key-fan-hero {{
            border-top: 0.35rem solid var(--fan-accent);
            margin-bottom: 1rem;
        }}
        .st-key-fan-hero h1,
        .st-key-profile-card h2,
        .st-key-schedule-card h2,
        .st-key-conversation-card h2 {{
            color: #073B55;
        }}
        .st-key-fan-hero p {{
            color: #245C6C;
        }}
        .st-key-idol-selector-card {{
            border-left: 0.35rem solid var(--fan-highlight);
            margin-bottom: 1.25rem;
        }}
        .st-key-profile-card,
        .st-key-schedule-card {{
            min-height: 14rem;
        }}
        [data-testid="stSelectbox"] label {{
            color: #073B55;
            font-weight: 700;
        }}
        [data-testid="stSelectbox"] [role="combobox"] {{
            border: 1px solid rgba(255, 255, 255, 0.82) !important;
            border-radius: 1.15rem;
            background:
                radial-gradient(ellipse at 20% 0%, rgba(255, 255, 255, 0.9), transparent 42%),
                rgba(170, 233, 246, 0.58) !important;
            box-shadow:
                inset 0 1px 2px rgba(255, 255, 255, 0.88),
                0 0.25rem 0.8rem rgba(5, 66, 87, 0.1);
            backdrop-filter: blur(12px) saturate(140%);
        }}
        [data-testid="stChatMessage"] {{
            background:
                radial-gradient(ellipse at 15% 0%, rgba(255, 255, 255, 0.72), transparent 38%),
                rgba(174, 237, 247, 0.58) !important;
            border: 1px solid rgba(255, 255, 255, 0.7) !important;
            border-radius: 1.5rem;
            padding: 0.8rem 1rem;
            box-shadow:
                0 0.35rem 1rem rgba(5, 66, 87, 0.12),
                inset 0 1px 2px rgba(255, 255, 255, 0.8);
            backdrop-filter: blur(14px) saturate(145%);
        }}
        [data-testid="stChatInput"] {{
            border: 1px solid rgba(255, 255, 255, 0.82) !important;
            border-radius: 1.4rem;
            background:
                radial-gradient(ellipse at 16% 0%, rgba(255, 255, 255, 0.86), transparent 42%),
                rgba(170, 233, 246, 0.62) !important;
            box-shadow:
                0 0.4rem 1.2rem rgba(5, 66, 87, 0.14),
                inset 0 1px 2px rgba(255, 255, 255, 0.82);
            backdrop-filter: blur(14px) saturate(145%);
        }}
        [data-testid="stButton"] button,
        [data-testid="stChatInput"] button {{
            border: 0;
            border-radius: 999px;
            background: var(--fan-coral);
            color: #ffffff;
            font-weight: 700;
        }}
        [data-testid="stButton"] button:hover,
        [data-testid="stChatInput"] button:hover {{
            background: var(--fan-accent);
            color: #073B55;
        }}
        [data-testid="stExpander"] {{
            border: 1px solid rgba(255, 255, 255, 0.72) !important;
            border-radius: 1.4rem;
            background:
                radial-gradient(ellipse at 18% 0%, rgba(255, 255, 255, 0.7), transparent 38%),
                rgba(173, 237, 247, 0.48) !important;
            box-shadow: 0 0.35rem 1rem rgba(5, 66, 87, 0.12);
            backdrop-filter: blur(14px) saturate(145%);
        }}
        </style>
        """
    )


def load(path: str):
    try:
        return api_client.request("GET", path)
    except api_client.ApiError as error:
        api_client.show_error(error)
        return None


background_slot = st.empty()
with st.container(key="fan-hero"):
    st.title("오늘은 어떤 이야기 나눌까요?")
    st.caption("따뜻한 하루처럼, 편하게 말을 걸어 보세요.")

idols = load("/idols")
if not idols:
    apply_theme(THEMES["기본"], background_slot)
    if idols == []:
        st.info("아직 등록된 아이돌이 없습니다.")
    st.stop()

with st.container(key="idol-selector-card"):
    idol = st.selectbox(
        "아이돌 선택",
        idols,
        format_func=lambda item: item["name"],
        index=None,
        placeholder="아이돌을 선택해 주세요",
        key="fan_selected_idol",
    )
theme = THEMES.get(idol["name"], THEMES["기본"]) if idol is not None else THEMES["기본"]
apply_theme(theme, background_slot)

if idol is None:
    st.stop()

idol_id = idol["idol_id"]

profile, schedule_column = st.columns([1, 2])
with profile, st.container(key="profile-card"):
    detail = load(f"/idols/{idol_id}")
    if detail:
        st.image(api_client.absolute_url(detail["image_url"]), width=220)
        st.subheader(detail["name"])
        st.caption(detail["personality"])
        st.write(detail["look"])

with schedule_column, st.container(key="schedule-card"):
    st.subheader("다가오는 일정")
    schedules = load(f"/schedules?idol_id={idol_id}")
    if schedules is not None:
        now = datetime.now(ZoneInfo("Asia/Seoul")).replace(tzinfo=None)
        upcoming = [item for item in schedules if datetime.fromisoformat(item["starts_at"]).replace(tzinfo=None) >= now]
        if upcoming:
            for item in upcoming[:5]:
                starts_at = datetime.fromisoformat(item["starts_at"])
                st.write(f"**{starts_at:%m월 %d일 %H:%M}** · {item['title']} · {item['kind']}")
        else:
            st.caption("예정된 일정이 아직 없어요.")

st.divider()
with st.container(key="conversation-card"):
    st.subheader(f"{idol['name']}와 대화")
    history = load(f"/idols/{idol_id}/messages")
    if history is not None:
        for item in history:
            with st.chat_message("user"):
                st.write(item["user_message"])
            with st.chat_message("assistant", avatar=api_client.absolute_url(idol["image_url"])):
                st.write(item["idol_reply"])
                if item["photo_url"]:
                    st.image(api_client.absolute_url(item["photo_url"]))

message = st.chat_input("아이돌에게 말을 걸어 보세요", key=f"chat_input_{idol_id}")
if message:
    with st.chat_message("user"):
        st.write(message)

    status = None
    try:
        with st.chat_message("assistant", avatar=api_client.absolute_url(idol["image_url"])):
            status = st.status("아이돌이 답하고 있어요", expanded=True)
            stream_state: dict[str, str | None | bool] = {
                "done": False,
                "photo_url": None,
            }

            def text_chunks():
                for event_name, data in api_client.stream_request(
                    f"/idols/{idol_id}/messages/stream",
                    body={"message": message},
                    timeout=api_client.CHAT_TIMEOUT_SECONDS,
                ):
                    if not isinstance(data, dict):
                        raise api_client.ApiError(None, "실시간 응답을 읽지 못했습니다.")
                    if event_name == "status":
                        label = data.get("message")
                        if not isinstance(label, str):
                            raise api_client.ApiError(None, "진행 안내를 읽지 못했습니다.")
                        if "사진" in label:
                            label = f"{label}. 보통 1분 정도 걸려요. 완료되면 사진을 보여 드릴게요."
                        status.update(label=label, state="running", expanded=True)
                    elif event_name == "text":
                        text = data.get("text")
                        if isinstance(text, str) and text:
                            yield text
                    elif event_name == "done":
                        photo_url = data.get("photo_url")
                        if photo_url is not None and not isinstance(photo_url, str):
                            raise api_client.ApiError(None, "사진 주소를 읽지 못했습니다.")
                        stream_state["photo_url"] = photo_url
                        stream_state["done"] = True

                if not stream_state["done"]:
                    raise api_client.ApiError(None, "답이 끝나기 전에 실시간 연결이 종료되었습니다.")

            st.write_stream(text_chunks())
            status.update(label="답변 완료", state="complete", expanded=False)
            photo_url = stream_state["photo_url"]
            if isinstance(photo_url, str):
                st.image(api_client.absolute_url(photo_url))
        st.rerun()
    except api_client.ApiError as error:
        if status is not None:
            status.update(label="답변을 완료하지 못했습니다", state="error", expanded=True)
        api_client.show_error(error)

with st.expander("내가 알려 준 것"):
    memories = load(f"/idols/{idol_id}/memories")
    if memories is not None:
        if not memories:
            st.caption("아직 저장된 메모가 없어요.")
        for memory in memories:
            left, right = st.columns([5, 1])
            left.write(memory["content"])
            if right.button("삭제", key=f"delete-memory-{memory['memory_id']}"):
                try:
                    api_client.request(
                        "DELETE",
                        f"/idols/{idol_id}/memories/{memory['memory_id']}",
                    )
                    st.rerun()
                except api_client.ApiError as error:
                    api_client.show_error(error)
