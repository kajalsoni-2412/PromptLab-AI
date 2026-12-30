"""Chat transcript rendering helpers."""

from collections.abc import Mapping, Sequence
from typing import Any

import streamlit as st


_CHAT_INPUT_SPELLCHECK_COMPONENT = st.components.v2.component(
    "promptlab_chat_input_spellcheck",
    js="""
    export default function() {
        const disableSpellcheck = () => {
            document
                .querySelectorAll('[data-testid="stChatInputTextArea"]')
                .forEach((input) => {
                    if (input.getAttribute("spellcheck") !== "false") {
                        input.setAttribute("spellcheck", "false");
                        input.spellcheck = false;
                    }
                });
        };

        disableSpellcheck();

        const observer = new MutationObserver(disableSpellcheck);
        observer.observe(document.body, {
            attributes: true,
            attributeFilter: ["spellcheck"],
            childList: true,
            subtree: true,
        });

        return () => observer.disconnect();
    };
    """,
)

_COPY_MESSAGE_COMPONENT = st.components.v2.component(
    "promptlab_copy_message",
    html="""
        <button type="button" aria-label="Copy message">
            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <rect x="8" y="8" width="12" height="12" rx="2"></rect>
                <path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"></path>
            </svg>
            <span>Copy</span>
        </button>
    """,
    css="""
        button {
            display: inline-flex;
            align-items: center;
            gap: 0.375rem;
            min-height: 1.9rem;
            padding: 0.28rem 0.58rem;
            border: 1px solid var(--border, var(--st-border-color));
            border-radius: 0.58rem;
            background: var(--surface, var(--st-secondary-background-color));
            color: var(--text, var(--st-text-color));
            font: inherit;
            font-size: 0.75rem;
            font-weight: 500;
            line-height: 1.2;
            white-space: nowrap;
            cursor: pointer;
            transition:
                background-color 150ms ease,
                border-color 150ms ease,
                color 150ms ease,
                box-shadow 150ms ease;
        }

        button:hover {
            border-color: var(--accent, var(--st-primary-color));
            background: var(--surface-soft, var(--st-secondary-background-color));
        }

        button:active {
            background: var(--accent-soft, var(--st-secondary-background-color));
            transform: translateY(1px);
        }

        button:focus-visible {
            outline: 2px solid var(--accent, var(--st-primary-color));
            outline-offset: 2px;
        }

        button:disabled {
            opacity: 0.78;
            cursor: wait;
        }

        svg {
            flex: 0 0 1rem;
            width: 1rem;
            height: 1rem;
            fill: none;
            stroke: currentColor;
            stroke-linecap: round;
            stroke-linejoin: round;
            stroke-width: 1.7;
        }
    """,
    js="""
    export default function(component) {
        const { data, parentElement } = component;
        const button = parentElement.querySelector("button");
        const label = button && button.querySelector("span");
        if (!button) return;

        let resetTimer;
        button.onclick = async () => {
            button.disabled = true;
            try {
                if (!navigator.clipboard || !navigator.clipboard.writeText) {
                    throw new Error("Clipboard access is unavailable.");
                }
                await navigator.clipboard.writeText(data.text);
                label.textContent = "Copied!";
                button.setAttribute("aria-label", "Copied!");
            } catch {
                label.textContent = "Copy failed";
                button.setAttribute("aria-label", "Copy failed");
            } finally {
                button.disabled = false;
                window.clearTimeout(resetTimer);
                resetTimer = window.setTimeout(() => {
                    label.textContent = "Copy";
                    button.setAttribute("aria-label", "Copy message");
                }, 1400);
            }
        };

        return () => window.clearTimeout(resetTimer);
    }
    """,
)

EXAMPLE_PROMPTS = (
    "Explain a complex idea simply",
    "Help me refine a prompt",
    "Compare two concepts",
)


def disable_chat_input_spellcheck() -> None:
    """Disable browser spell-checking on Streamlit's chat textarea."""
    _CHAT_INPUT_SPELLCHECK_COMPONENT(
        key="chat_input_spellcheck",
        height=0,
    )


def render_messages(messages: Sequence[Mapping[str, Any]]) -> None:
    """Render saved user and assistant turns as Streamlit chat messages."""
    conversation_id = st.session_state.get("active_conversation_id") or "active"
    for index, message in enumerate(messages):
        render_message(message, conversation_id, index)


def render_message(
    message: Mapping[str, Any],
    conversation_id: str,
    message_index: int,
) -> None:
    """Render one message and its compact actions."""
    role = message.get("role")
    content = message.get("content")
    if role not in ("user", "assistant") or not isinstance(content, str) or not content:
        return

    editor_key = f"message_edit_draft_{conversation_id}_{message_index}"
    is_editing = (
        role == "user"
        and st.session_state.get("editing_message_index") == message_index
        and st.session_state.get("editing_conversation_id") == conversation_id
    )

    with st.chat_message(role):
        if is_editing:
            st.text_area(
                "Edit message",
                key=editor_key,
                height=120,
                label_visibility="collapsed",
            )
            if st.session_state.get("message_edit_error"):
                st.error(st.session_state["message_edit_error"])
            save_column, cancel_column = st.columns(2, gap="small")
            with save_column:
                st.button(
                    "Save",
                    key=f"save_user_message_{conversation_id}_{message_index}",
                    type="tertiary",
                    icon=":material/check:",
                    on_click=_queue_message_edit,
                    args=(conversation_id, message_index),
                )
            with cancel_column:
                st.button(
                    "Cancel",
                    key=f"cancel_user_message_{conversation_id}_{message_index}",
                    type="tertiary",
                    icon=":material/close:",
                    on_click=_cancel_message_edit,
                )
        else:
            st.markdown(content)

        with st.container(
            horizontal=True,
            horizontal_alignment="right" if role == "user" else "left",
            gap="xsmall",
            key=f"message_actions_{conversation_id}_{message_index}",
        ):
            _COPY_MESSAGE_COMPONENT(
                data={"text": content},
                key=f"copy_message_{conversation_id}_{message_index}",
                width="content",
                height="content",
            )
            if role == "user" and not is_editing:
                st.button(
                    "Edit",
                    key=f"edit_user_message_{conversation_id}_{message_index}",
                    type="secondary",
                    icon=":material/edit:",
                    on_click=_begin_message_edit,
                    args=(conversation_id, message_index, content),
                )


def _begin_message_edit(
    conversation_id: str,
    message_index: int,
    content: str,
) -> None:
    st.session_state["editing_conversation_id"] = conversation_id
    st.session_state["editing_message_index"] = message_index
    st.session_state[f"message_edit_draft_{conversation_id}_{message_index}"] = content
    st.session_state.pop("message_edit_error", None)


def _queue_message_edit(conversation_id: str, message_index: int) -> None:
    content = st.session_state[f"message_edit_draft_{conversation_id}_{message_index}"]
    if not isinstance(content, str) or not content.strip():
        st.session_state["message_edit_error"] = "Message cannot be empty."
        return

    st.session_state["pending_message_edit"] = {
        "conversation_id": conversation_id,
        "message_index": message_index,
        "content": content,
    }
    st.session_state["editing_conversation_id"] = None
    st.session_state["editing_message_index"] = None
    st.session_state.pop("message_edit_error", None)


def _cancel_message_edit() -> None:
    st.session_state["editing_conversation_id"] = None
    st.session_state["editing_message_index"] = None
    st.session_state.pop("message_edit_error", None)


def render_example_prompts() -> str | None:
    """Render welcome suggestions and return a selected prompt, if any."""
    selected_prompt = None
    with st.container(key="example_prompts"):
        columns = st.columns(len(EXAMPLE_PROMPTS), gap="small")
        for index, (column, prompt) in enumerate(zip(columns, EXAMPLE_PROMPTS)):
            with column:
                if st.button(
                    prompt,
                    key=f"example_prompt_{index}",
                    use_container_width=True,
                ):
                    selected_prompt = prompt
    return selected_prompt
