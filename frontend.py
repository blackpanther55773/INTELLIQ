import streamlit as st
from pathlib import Path

from database import create_conversation, save_message, get_history, get_conversations
from pipeline import run_research_pipeline
from checker import stream_followup


st.set_page_config(page_title="INTELLIQ | AI Research Workspace", page_icon="✦",
                   layout="wide", initial_sidebar_state="expanded")

DEVELOPER_IMAGE = Path(__file__).resolve().parent / "assets" / "harsh-kumar.png"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Grotesk:wght@500;700&display=swap');
html, body, .stApp, .stMarkdown, button, textarea, input { font-family: 'DM Sans', sans-serif; }
.stApp {
    background: radial-gradient(ellipse at 50% -10%, rgba(255,122,24,.28), transparent 55%),
                radial-gradient(ellipse at 100% 100%, rgba(255,160,50,.12), transparent 45%), #08080c;
    background-attachment: fixed;
}
.stApp, .stMarkdown p, .stMarkdown li, .stMarkdown td, .stMarkdown th { color: #f7f4ef; }
.stMarkdown h1, .stMarkdown h4, .stMarkdown h5 { color: #ffffff !important; }
.stMarkdown h2, .stMarkdown h3 { color: #ffa04d !important; }
.stMarkdown a { color: #ffb366; }
[data-testid="stHeader"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent; }
[data-testid="stSidebar"] { background: #0e0d12; border-right: 1px solid rgba(255,138,31,.3); }
.block-container { max-width: 960px; position: relative; z-index: 1; }
.brand { font: 700 32px 'Space Grotesk', sans-serif; letter-spacing: -1px; color: #fff; }
.brand em { font-style: normal; color: #ff8a1f; }
.hero { text-align: center; padding: 40px 0 26px; }
.hero .title { font: 700 clamp(38px, 6vw, 68px)/1.08 'Space Grotesk', sans-serif; letter-spacing: -2px; color: #fff; }
.grad { background: linear-gradient(90deg, #ff7a18, #ffc46b, #ff7a18); background-size: 200% 100%;
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
    animation: shine 5s linear infinite; }
@keyframes shine { to { background-position: 200% 0; } }
.hero .stMarkdown p, .hero p { color: #cfc9c0; font-size: 17px; margin-top: 14px; }
.flow { display: flex; gap: 12px; flex-wrap: wrap; margin: 8px 0 20px; }
.node { flex: 1; min-width: 150px; padding: 16px; border-radius: 16px; background: #131218;
    border: 1px solid rgba(255,255,255,.1); transition: transform .25s, border-color .25s; }
.node b { display: block; font: 700 16px 'Space Grotesk', sans-serif; color: #fff; }
.node span { font-size: 12px; color: #bdb7ae; }
.node.idle:hover { transform: translateY(-4px); border-color: #ff8a1f; }
.node.active { border-color: #ff8a1f; animation: pulse 1.2s ease-in-out infinite; }
.node.done { border-color: #ff8a1f; background: rgba(255,138,31,.18); }
@keyframes pulse { 0%,100% {box-shadow: 0 0 6px #ff8a1f55} 50% {box-shadow: 0 0 26px #ff8a1fcc} }
.stButton > button, .stDownloadButton > button { width: 100%; border-radius: 12px; color: #fff;
    background: #15141a; border: 1px solid rgba(255,138,31,.45); transition: transform .2s; }
.stButton > button:hover, .stDownloadButton > button:hover { color: #111; border-color: #ff8a1f;
    background: #ff9a33; transform: translateY(-2px); }
.stButton > button:hover p, .stDownloadButton > button:hover p { color: #111; }
[data-testid="stChatMessage"] { background: rgba(19,18,24,.92); border: 1px solid rgba(255,255,255,.1);
    border-radius: 18px; padding: 20px; }
[data-testid="stChatMessage"] h1 { font-size: 1.7rem; }
[data-testid="stChatMessage"] h2 { font-size: 1.35rem; }
[data-testid="stChatMessage"] h3 { font-size: 1.1rem; }
[data-testid="stChatInput"] > div { background: #15141a; border: 1px solid rgba(255,138,31,.6); border-radius: 16px; }
[data-testid="stChatInput"] > div:focus-within { border-color: #ff8a1f; box-shadow: 0 0 20px #ff8a1f55; }
[data-testid="stChatInput"] textarea { color: #fff; }
[data-testid="stExpander"] { background: #131218; border-radius: 12px; }
#MainMenu, footer { visibility: hidden; }
.space { position: fixed; inset: 0; overflow: hidden; pointer-events: none; z-index: -1; }
.space i { position: absolute; bottom: -160px; border-radius: 50%;
    background: radial-gradient(circle at 30% 28%, rgba(255,255,255,.6), rgba(255,138,31,.22) 35%, transparent 70%);
    border: 1px solid rgba(255,170,90,.3); animation: rise linear infinite; }
@keyframes rise { from {transform: translate(0,0)} 50% {transform: translate(40px,-60vh)} to {transform: translate(-20px,-125vh)} }
.stars { position: absolute; inset: 0; animation: twinkle 3s ease-in-out infinite alternate;
    background-image: radial-gradient(1.5px 1.5px at 20px 30px, #fff, transparent),
        radial-gradient(1px 1px at 90px 120px, #ffd9a8, transparent),
        radial-gradient(1px 1px at 160px 60px, #fff, transparent);
    background-size: 200px 180px; }
@keyframes twinkle { from {opacity: .2} to {opacity: .6} }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
""", unsafe_allow_html=True)

# (left %, size px, seconds per trip, start delay)
BUBBLES = [(6, 70, 22, 0), (18, 30, 17, -9), (32, 110, 30, -15), (47, 24, 15, -4),
           (61, 55, 21, -12), (73, 130, 34, -6), (85, 40, 18, -2), (93, 85, 26, -18)]
bubbles = "".join(
    f'<i style="left:{x}%;width:{d}px;height:{d}px;animation-duration:{t}s;animation-delay:{w}s"></i>'
    for x, d, t, w in BUBBLES)
st.markdown(f'<div class="space"><div class="stars"></div>{bubbles}</div>', unsafe_allow_html=True)

st.session_state.setdefault("conversation_id", None)

AGENTS = [("🔎 Search", "Finds sources on the web"),
          ("📖 Reader", "Reads the best pages"),
          ("✍️ Writer", "Writes your report"),
          ("✅ Checker", "Verifies the claims")]

EXAMPLES = ["Latest breakthroughs in AI agents",
            "India's semiconductor mission progress",
            "Future of solid-state batteries"]


def agent_flow(active=None):
    """active=None: idle. 0-3: that agent is working. 4: all done."""
    cards = ""
    for i, (name, job) in enumerate(AGENTS):
        if active is None:
            state = "idle"
        else:
            state = "done" if i < active else "active" if i == active else ""
        cards += f'<div class="node {state}"><b>{name}</b><span>{job}</span></div>'
    return f'<div class="flow">{cards}</div>'


def pick_example(text):
    st.session_state.pending_topic = text


def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="brand">✦ INTELLI<em>Q</em></div>', unsafe_allow_html=True)

        if st.button("＋ New research"):
            st.session_state.conversation_id = None
            st.rerun()

        search = st.text_input("Search history", placeholder="Search your research...",
                               label_visibility="collapsed")
        conversations = get_conversations()

        if not conversations:
            st.caption("Your research history will appear here.")

        for conversation in conversations:
            title = conversation["title"]
            cid = conversation["conversation_id"]
            if search.lower() not in title.lower():
                continue
            label = title[:30] + ("..." if len(title) > 30 else "")
            if st.button(f"💬 {label}", key=f"history_{cid}"):
                st.session_state.conversation_id = cid
                st.rerun()

        st.markdown("---")
        if DEVELOPER_IMAGE.exists():
            st.image(str(DEVELOPER_IMAGE), width=90)
        st.markdown("**Built by Harsh Kumar**")
        st.caption("Birla Institute of Technology, Mesra")


def render_home():
    st.markdown('<div class="hero"><div class="title">Research beyond<br>'
                '<span class="grad">the obvious.</span></div>'
                '<p>Turn complex questions into structured research. INTELLIQ searches, reads, '
                'analyzes and writes using an intelligent multi-agent workflow.</p></div>',
                unsafe_allow_html=True)
    st.markdown(agent_flow(), unsafe_allow_html=True)
    st.markdown("##### Try one of these")
    for column, example in zip(st.columns(3), EXAMPLES):
        column.button(example, key=example, on_click=pick_example, args=(example,))


def download_report(report, key):
    st.download_button("⬇ Download report", report, file_name="intelliq_report.md",
                       mime="text/markdown", key=key)


def render_messages():
    report_shown = False
    for index, message in enumerate(get_history(st.session_state.conversation_id)):
        role = message["role"]
        if role not in ("user", "assistant"):
            continue
        with st.chat_message(role):
            st.markdown(message["content"])
            if role == "assistant" and not report_shown:
                report_shown = True
                download_report(message["content"], f"download_{index}")


def run_followup(question, history):
    conversation_id = st.session_state.conversation_id
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            answer = st.write_stream(stream_followup(history, question))
        except Exception as error:
            st.error(f"Could not answer: {error}")
            return
    save_message(conversation_id, "user", question)
    save_message(conversation_id, "assistant", answer)


def run_research(topic):
    conversation_id = st.session_state.conversation_id
    if not conversation_id:
        conversation_id = create_conversation(topic[:60])
        st.session_state.conversation_id = conversation_id

    save_message(conversation_id, "user", topic)

    with st.chat_message("user"):
        st.markdown(topic)

    with st.chat_message("assistant"):
        tracker = st.empty()
        tracker.markdown(agent_flow(0), unsafe_allow_html=True)
        report_placeholder = st.empty()
        tokens = []
        details = []

        def handle_event(event):
            kind = event.get("type")
            content = event.get("content", "")

            if kind == "search_complete":
                details.append(("Search results", content))
                tracker.markdown(agent_flow(1), unsafe_allow_html=True)
            elif kind == "reader_complete":
                details.append(("Reader findings", content))
                tracker.markdown(agent_flow(2), unsafe_allow_html=True)
            elif kind == "writer_complete":
                tracker.markdown(agent_flow(3), unsafe_allow_html=True)
            elif kind == "token":
                tokens.append(content)
                report_placeholder.markdown("".join(tokens))
            elif kind == "complete":
                tracker.markdown(agent_flow(4), unsafe_allow_html=True)

        try:
            result = run_research_pipeline(topic, on_event=handle_event)
            report = result.get("final_report", "")

            if result.get("error"):
                st.error(result["error"])
            elif report:
                report_placeholder.markdown(report)
                save_message(conversation_id, "assistant", report)
                download_report(report, "download_new")
                for title, content in details:
                    with st.expander(title):
                        st.markdown(content)
            else:
                st.warning("No report was produced. Try rephrasing your question.")
        except Exception as error:
            st.error(f"Something went wrong: {error}")


render_sidebar()
home = st.empty()

history = []
if st.session_state.conversation_id:
    history = list(get_history(st.session_state.conversation_id))
has_report = any(m["role"] == "assistant" for m in history)

typed = st.chat_input("Ask a follow-up about this report..." if has_report
                      else "What would you like INTELLIQ to research?")
topic = typed or st.session_state.pop("pending_topic", None)

if st.session_state.conversation_id:
    render_messages()

# clear the old home screen before research starts
if not st.session_state.conversation_id and not topic:
    with home.container():
        render_home()
else:
    home.empty()

if topic:
    if has_report:
        run_followup(topic, history)
    else:
        run_research(topic)