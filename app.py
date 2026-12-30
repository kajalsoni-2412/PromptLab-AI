"""Streamlit entry point for PromptLab AI."""

from typing import Any

import streamlit as st

from components.chat import (
    disable_chat_input_spellcheck,
    render_example_prompts,
    render_message,
    render_messages,
)
from components.sidebar import render_sidebar
from components.settings import initialize_settings_state, render_advanced_settings
from components.styles import apply_styles
from core.conversation_store import STORE, ConversationStoreError
from core.groq_client import (
    DEFAULT_MODEL,
    GenerationSettings,
    GroqClientError,
    generate_response,
)


st.set_page_config(
    page_title="PromptLab AI",
    page_icon="P",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _session_messages(conversation: dict[str, Any] | None) -> list[dict[str, str]]:
    if conversation is None:
        return []
    return [
        {"role": message["role"], "content": message["content"]}
        for message in conversation["messages"]
    ]


def _set_active_conversation(conversation: dict[str, Any] | None) -> None:
    st.session_state["active_conversation_id"] = (
        conversation["id"] if conversation is not None else None
    )
    st.session_state["messages"] = _session_messages(conversation)
    st.session_state["last_notice"] = None
    st.session_state["notice_level"] = "info"
    st.session_state["editing_conversation_id"] = None
    st.session_state["editing_message_index"] = None
    st.session_state.pop("pending_message_edit", None)
    st.session_state.pop("message_edit_error", None)


def _generation_settings() -> GenerationSettings:
    return GenerationSettings(
        system_instruction=st.session_state["system_instruction"],
        temperature=st.session_state["temperature"],
        top_p=st.session_state["top_p"],
        max_completion_tokens=st.session_state["max_completion_tokens"],
    )


def _process_pending_message_edit() -> None:
    pending = st.session_state.pop("pending_message_edit", None)
    if pending is None:
        return

    conversation_id = pending.get("conversation_id")
    if conversation_id != st.session_state["active_conversation_id"]:
        st.session_state["last_notice"] = (
            "The conversation changed before the message could be saved."
        )
        st.session_state["notice_level"] = "error"
        return

    try:
        conversation = STORE.edit_user_message(
            conversation_id,
            pending.get("message_index"),
            pending.get("content"),
        )
    except ConversationStoreError as error:
        st.session_state["last_notice"] = str(error)
        st.session_state["notice_level"] = "error"
        return

    st.session_state["messages"] = _session_messages(conversation)
    st.session_state["last_notice"] = None
    try:
        with st.spinner("Regenerating response..."):
            reply = generate_response(
                st.session_state["messages"],
                _generation_settings(),
            )
    except GroqClientError as error:
        st.session_state["last_notice"] = str(error)
        st.session_state["notice_level"] = "error"
        return

    if not reply:
        st.session_state["last_notice"] = (
            "The model returned an empty response. Please try again."
        )
        st.session_state["notice_level"] = "info"
        return

    try:
        conversation = STORE.add_message(conversation_id, "assistant", reply)
    except ConversationStoreError as error:
        st.session_state["last_notice"] = str(error)
        st.session_state["notice_level"] = "error"
        return

    st.session_state["messages"] = _session_messages(conversation)


st.session_state.setdefault("last_notice", None)
st.session_state.setdefault("notice_level", "info")
st.session_state.setdefault("theme", "Light")
st.session_state.setdefault("navigation", "Chat")
initialize_settings_state()

try:
    store_data = STORE.load()
except ConversationStoreError as error:
    st.error(str(error))
    st.stop()

if "active_conversation_id" not in st.session_state:
    active_id = store_data["active_conversation_id"]
    active_conversation = next(
        (
            conversation
            for conversation in store_data["conversations"]
            if conversation["id"] == active_id
        ),
        None,
    )
    _set_active_conversation(active_conversation)
else:
    st.session_state.setdefault("messages", [])

active_id = st.session_state["active_conversation_id"]
if active_id is not None:
    active_conversation = next(
        (
            conversation
            for conversation in store_data["conversations"]
            if conversation["id"] == active_id
        ),
        None,
    )
    if active_conversation is None:
        _set_active_conversation(None)
        st.session_state["last_notice"] = (
            "That conversation was removed or is no longer available."
        )
        st.session_state["notice_level"] = "info"

sidebar_action = render_sidebar(
    store_data["conversations"],
    st.session_state["active_conversation_id"],
)

conversation_action_performed = False
try:
    if sidebar_action.delete_conversation_id is not None:
        STORE.delete_conversation(sidebar_action.delete_conversation_id)
        conversation_action_performed = True
        if (
            st.session_state["active_conversation_id"]
            == sidebar_action.delete_conversation_id
        ):
            _set_active_conversation(None)
    if sidebar_action.new_chat_requested:
        _set_active_conversation(STORE.create_conversation())
        conversation_action_performed = True
    elif sidebar_action.opened_conversation_id is not None:
        _set_active_conversation(
            STORE.activate(sidebar_action.opened_conversation_id)
        )
        conversation_action_performed = True
    store_data = STORE.load()
except ConversationStoreError as error:
    st.error(str(error))
    st.stop()

if conversation_action_performed:
    st.rerun()

apply_styles(sidebar_action.theme)

_process_pending_message_edit()

if sidebar_action.page == "Settings":
    st.markdown(
        """
        <div class="workspace-header">
            <div>
                <p class="eyebrow">Workspace preferences</p>
                <h1>Advanced Model Settings</h1>
                <p>Configure instructions and response generation for your chats.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="settings-card">
            <span class="settings-label">Fixed model</span>
            <strong>{DEFAULT_MODEL}</strong>
            <p>Model selection is disabled; these settings apply to this model.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_advanced_settings()
    st.stop()

st.markdown(
    f"""
    <div class="workspace-header">
        <div>
            <p class="eyebrow">YOUR AI WORKSPACE</p>
            <h1>PromptLab AI</h1>
            <p>Explore. Prompt. Experiment.</p>
        </div>
        <div class="model-badge">
            <span class="model-indicator"></span>
            <span class="model-label">MODEL</span>
            <span>{DEFAULT_MODEL}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

messages = st.session_state["messages"]
if not messages:
    st.markdown(
        """
        <div class="welcome-panel">
            <div class="welcome-mark">P</div>
            <p class="eyebrow">A SPACE TO EXPERIMENT</p>
            <h2>What would you like to explore?</h2>
            <p>Ask a question, untangle a complex idea, or try a new way to prompt.</p>
            <span class="welcome-hint">Choose an idea or type a message below</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    example_prompt = render_example_prompts()
else:
    example_prompt = None

typed_prompt = st.chat_input("Message PromptLab AI...")
disable_chat_input_spellcheck()
prompt = (typed_prompt or example_prompt or "").strip()

if prompt:
    try:
        if st.session_state["active_conversation_id"] is None:
            conversation = STORE.create_conversation()
            st.session_state["active_conversation_id"] = conversation["id"]
        conversation_id = st.session_state["active_conversation_id"]
        conversation = STORE.add_message(conversation_id, "user", prompt)
    except ConversationStoreError as error:
        st.error(str(error))
        st.stop()

    st.session_state["messages"] = _session_messages(conversation)
    st.session_state["last_notice"] = None
    render_messages(st.session_state["messages"])

    try:
        with st.spinner("Thinking..."):
            reply = generate_response(
                st.session_state["messages"],
                _generation_settings(),
            )
    except GroqClientError as error:
        st.session_state["last_notice"] = str(error)
        st.session_state["notice_level"] = "error"
    else:
        if reply:
            try:
                conversation = STORE.add_message(
                    conversation_id,
                    "assistant",
                    reply,
                )
            except ConversationStoreError as error:
                st.session_state["last_notice"] = str(error)
                st.session_state["notice_level"] = "error"
            else:
                st.session_state["messages"] = _session_messages(conversation)
                render_message(
                    st.session_state["messages"][-1],
                    conversation_id,
                    len(st.session_state["messages"]) - 1,
                )
        else:
            st.session_state["last_notice"] = (
                "The model returned an empty response. Please try again."
            )
            st.session_state["notice_level"] = "info"
else:
    render_messages(messages)

if st.session_state["last_notice"]:
    if st.session_state["notice_level"] == "error":
        st.error(st.session_state["last_notice"])
    else:
        st.info(st.session_state["last_notice"])
