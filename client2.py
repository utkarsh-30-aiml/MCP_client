
import os
import json
import asyncio
import streamlit as st
from dotenv import load_dotenv

from langchain_ollama import ChatOllama
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage,
    SystemMessage,
)

# ─────────────────────────────
# MCP Servers
# ─────────────────────────────

SERVERS= {
    "Demo Server": {
      "transport": "stdio",
      "command": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\python.exe",
      "args": [
        
        "D:\\TY-sem-2\\MCP\\Expense-tracker-mcp-server\\main.py"
      ]
    },
    # "expense": {

    #     "transport":"streamable_http",
    #     "url":"https://expense-remote-server-30.fastmcp.app/mcp"
    # },
    "manim-server": {
        "transport": "stdio",
      "command": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\python.exe",
      "args": [
        "D:/TY-sem-2/MCP/manim-mcp-server/src/manim_server.py"
      ],
      "env": {
        "MANIM_EXECUTABLE": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\Scripts\\manim.exe"
      }
    }
}

SYSTEM_PROMPT = (
    "You have access to tools. "
    "When you decide to use a tool, call it directly. "
    "Do not narrate tool execution. "
    "After receiving tool results, provide only the final answer."
)

# ─────────────────────────────
# Streamlit UI
# ─────────────────────────────

st.set_page_config(
    page_title="MCP Chat",
    page_icon="🧰",
    layout="centered"
)

st.title("🧰 MCP Chat")

load_dotenv()

# ─────────────────────────────
# Persistent Event Loop
# ─────────────────────────────

if "loop" not in st.session_state:
    st.session_state.loop = asyncio.new_event_loop()

loop = st.session_state.loop


def run_async(coro):
    return loop.run_until_complete(coro)


# ─────────────────────────────
# Initialization
# ─────────────────────────────

if "initialized" not in st.session_state:

    st.session_state.llm = ChatOllama(
        model="llama3.2:3b"
    )

    st.session_state.client = MultiServerMCPClient(SERVERS)

    tools = run_async(
        st.session_state.client.get_tools()
    )

    st.session_state.tools = tools

    st.session_state.tool_by_name = {
        tool.name: tool
        for tool in tools
    }

    st.session_state.llm_with_tools = (
        st.session_state.llm.bind_tools(tools)
    )

    st.session_state.history = [
        SystemMessage(content=SYSTEM_PROMPT)
    ]

    st.session_state.initialized = True

# ─────────────────────────────
# Render Chat History
# ─────────────────────────────

for msg in st.session_state.history:

    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)

    elif isinstance(msg, AIMessage):

        if getattr(msg, "tool_calls", None):
            continue

        with st.chat_message("assistant"):
            st.markdown(msg.content)

# ─────────────────────────────
# User Input
# ─────────────────────────────

user_text = st.chat_input("Type a message...")

if user_text:

    with st.chat_message("user"):
        st.markdown(user_text)

    st.session_state.history.append(
        HumanMessage(content=user_text)
    )

    try:

        # -------------------------------------------------
        # First LLM call
        # -------------------------------------------------

        first_response = run_async(
            st.session_state.llm_with_tools.ainvoke(
                st.session_state.history
            )
        )

        tool_calls = getattr(
            first_response,
            "tool_calls",
            None
        )

        # -------------------------------------------------
        # No Tool Call
        # -------------------------------------------------

        if not tool_calls:

            with st.chat_message("assistant"):
                st.markdown(first_response.content or "")

            st.session_state.history.append(
                first_response
            )

        # -------------------------------------------------
        # Tool Call Path
        # -------------------------------------------------

        else:

            st.session_state.history.append(
                first_response
            )

            tool_messages = []

            for tc in tool_calls:

                tool_name = tc["name"]

                tool_args = tc.get("args", {})

                if isinstance(tool_args, str):
                    try:
                        tool_args = json.loads(tool_args)
                    except Exception:
                        pass

                tool = st.session_state.tool_by_name[
                    tool_name
                ]

                result = run_async(
                    tool.ainvoke(tool_args)
                )

                tool_messages.append(
                    ToolMessage(
                        tool_call_id=tc["id"],
                        content=json.dumps(
                            result,
                            default=str
                        )
                    )
                )

            st.session_state.history.extend(
                tool_messages
            )

            # -------------------------------------------------
            # Final LLM response
            # -------------------------------------------------

            # final_response = run_async(
            #     st.session_state.llm.ainvoke(
            #         st.session_state.history
            #     )
            # )
            

            with st.chat_message("assistant"):
                st.markdown(
                    final_response.content or ""
                )

            st.session_state.history.append(
                AIMessage(
                    content=final_response.content or ""
                )
            )

    except Exception as e:

        st.error(
            f"Error: {str(e)}"
        )

