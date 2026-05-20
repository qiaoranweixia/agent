# generic_agent_v2/stapp_v2.py
# (Please paste the code here)
import os, sys, asyncio, json
import streamlit as st
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    import mykey
except ImportError:
    st.error("❌ 找不到 mykey.py"); st.stop()

from core.registry import ToolRegistry
from core.memory import MemoryEngine
from core.llm_client import OpenAILLMClient
from core.engine import run_agent_loop

st.set_page_config(page_title="Generic Agent V2", layout="wide")

ANTHROPIC_CSS = """
<style>
:root { --anthropic-primary: #D4A27F; --anthropic-bg: #FAF9F6; --anthropic-text: #1A1714; }
body, [data-testid="stAppViewContainer"] { background-color: var(--anthropic-bg) !important; color: var(--anthropic-text) !important; }
[data-testid="stChatMessage"] { background-color: var(--anthropic-bg) !important; border: 1px solid #D5CEC5 !important; border-radius: 12px !important; margin-bottom: 0.5rem !important; }
[data-testid="stChatInput"] > div { border: 1px solid #D5CEC5 !important; border-radius: 12px !important; }
[data-testid="stChatInput"] button { background-color: var(--anthropic-primary) !important; color: white !important; border-radius: 12px !important; }
</style>
"""
st.markdown(ANTHROPIC_CSS, unsafe_allow_html=True)


@st.cache_resource
def init_agent_core():
    workspace_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "workspace"))
    os.makedirs(workspace_dir, exist_ok=True)
    cfg = getattr(mykey, 'oai_config', None)

    llm_client = OpenAILLMClient(api_key=cfg['apikey'], base_url=cfg['apibase'], model=cfg['model'])
    memory = MemoryEngine(memory_dir="./memory_data")
    registry = ToolRegistry()
    registry.auto_discover()
    return llm_client, registry, memory, workspace_dir


llm_client, registry, memory, WORKSPACE_DIR = init_agent_core()

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": memory.build_system_prompt()}]


def _trim_history_if_needed():
    """滑动窗口截断，防止大模型上下文爆炸"""
    if len(st.session_state.messages) > 30:
        cut_idx = 1
        for i in range(len(st.session_state.messages) - 15, 1, -1):
            if st.session_state.messages[i]["role"] == "user":
                cut_idx = i;
                break
        st.session_state.messages = [st.session_state.messages[0]] + st.session_state.messages[cut_idx:]


for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
    elif msg["role"] == "assistant" and "content" in msg and msg["content"].strip():
        with st.chat_message("assistant"):
            st.markdown(msg["content"])

if prompt := st.chat_input(f"请输入指令 (临时文件限定在 {WORKSPACE_DIR} 目录下)..."):
    st.session_state.messages[0]["content"] = memory.build_system_prompt(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    _trim_history_if_needed()

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        text_placeholder = st.empty()
        status_placeholder = st.container()

        # 将 state 对象传入避免 nonlocal
        state = {"current_text": ""}


        async def process_stream():
            async for event in run_agent_loop(
                    messages=st.session_state.messages,
                    llm_client=llm_client, registry=registry, memory=memory, max_turns=15
            ):
                if event.type == "text":
                    state["current_text"] += event.content
                    text_placeholder.markdown(state["current_text"] + "▌")
                elif event.type == "tool_start":
                    with status_placeholder:
                        st.info(f"🛠️ **调用工具**: `{event.tool_name}`\n\n```json\n{event.tool_args}\n```")
                elif event.type == "tool_result":
                    with status_placeholder:
                        display_res = str(event.content)
                        if len(display_res) > 200: display_res = display_res[:200] + "..."
                        st.success(f"✅ **返回**: \n```text\n{display_res}\n```")
                elif event.type == "error":
                    with status_placeholder:
                        st.warning(event.content)
                elif event.type == "finish":
                    text_placeholder.markdown(state["current_text"])


        if os.name == 'nt': asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(process_stream())