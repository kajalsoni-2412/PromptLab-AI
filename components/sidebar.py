"""Sidebar branding, conversation history, navigation, and controls."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Sequence

import streamlit as st


@dataclass(frozen=True)
class SidebarAction:
    page: str
    theme: str
    opened_conversation_id: str | None
    new_chat_requested: bool
    delete_conversation_id: str | None


def _local_datetime(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return None


def _history_date_entries(
    conversations: Sequence[dict[str, Any]],
) -> Iterator[tuple[str | None, dict[str, Any]]]:
    previous_date = None
    for conversation in conversations:
        local_date = _local_datetime(conversation["updated_at"])
        current_date = local_date.date() if local_date else None
        date_heading = (
            local_date.strftime("%b %d")
            if local_date and current_date != previous_date
            else None
        )
        yield date_heading, conversation
        previous_date = current_date


def _matches_search(conversation: dict[str, Any], query: str) -> bool:
    if not query:
        return True
    query = query.casefold()
    if query in conversation["title"].casefold():
        return True
    return any(
        query in message["content"].casefold()
        for message in conversation["messages"]
    )


def render_sidebar(
    conversations: Sequence[dict[str, Any]],
    active_conversation_id: str | None,
) -> SidebarAction:
    """Render the sidebar and return any conversation action requested."""
    opened_conversation_id = None
    delete_conversation_id = None

    with st.sidebar:
        st.markdown(
            """
            <div class="brand">
                <span class="brand-mark">P</span>
                <span class="brand-name">PromptLab AI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("Explore. Prompt. Experiment.")
        new_chat_requested = st.button(
            "New chat",
            key="new_chat",
            use_container_width=True,
        )
        st.divider()

        page = st.radio(
            "Workspace",
            ("Chat", "Settings"),
            key="navigation",
            horizontal=True,
            label_visibility="collapsed",
        )
        theme = st.selectbox(
            "Appearance",
            ("Light", "Dark"),
            key="theme",
        )

        st.divider()
        st.markdown('<p class="history-heading">CHAT HISTORY</p>', unsafe_allow_html=True)
        query = st.text_input(
            "Search conversations",
            key="conversation_search",
            placeholder="Search conversations...",
            label_visibility="collapsed",
        )
        sorted_conversations = sorted(
            conversations,
            key=lambda conversation: conversation["updated_at"],
            reverse=True,
        )
        visible_conversations = [
            conversation
            for conversation in sorted_conversations
            if _matches_search(conversation, query.strip())
        ]

        if not visible_conversations:
            empty_text = "No matching conversations." if query else "Your chats will appear here."
            st.caption(empty_text)
        else:
            with st.container(key="history_list"):
                for date_heading, conversation in _history_date_entries(
                    visible_conversations
                ):
                    if date_heading:
                        st.markdown(
                            f'<p class="history-date-heading">{date_heading}</p>',
                            unsafe_allow_html=True,
                        )
                    identifier = conversation["id"]
                    title = conversation["title"]
                    with st.container(key=f"history_row_{identifier}"):
                        title_column, delete_column = st.columns(
                            (0.84, 0.16), gap="small"
                        )
                        with title_column:
                            if st.button(
                                title,
                                key=f"open_conversation_{identifier}",
                                type=(
                                    "primary"
                                    if identifier == active_conversation_id
                                    else "secondary"
                                ),
                                use_container_width=True,
                                help=f"Open: {title}",
                            ):
                                opened_conversation_id = identifier
                        with delete_column:
                            if st.button(
                                "×",
                                key=f"delete_conversation_{identifier}",
                                help=f"Delete: {title}",
                            ):
                                st.session_state["delete_confirmation_id"] = identifier

        pending_id = st.session_state.get("delete_confirmation_id")
        pending = next(
            (
                conversation
                for conversation in conversations
                if conversation["id"] == pending_id
            ),
            None,
        )
        if pending is None:
            st.session_state["delete_confirmation_id"] = None
        else:
            st.markdown(
                '<div class="delete-confirmation">Delete this conversation?</div>',
                unsafe_allow_html=True,
            )
            confirm_column, cancel_column = st.columns(2, gap="small")
            with confirm_column:
                if st.button("Delete", key="confirm_conversation_delete"):
                    delete_conversation_id = pending_id
                    st.session_state["delete_confirmation_id"] = None
            with cancel_column:
                if st.button("Cancel", key="cancel_conversation_delete"):
                    st.session_state["delete_confirmation_id"] = None
                    st.rerun()

    return SidebarAction(
        page=page,
        theme=theme,
        opened_conversation_id=opened_conversation_id,
        new_chat_requested=new_chat_requested,
        delete_conversation_id=delete_conversation_id,
    )
