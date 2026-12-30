"""Advanced model settings controls."""

import streamlit as st

from core.groq_client import (
    DEFAULT_MAX_COMPLETION_TOKENS,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_P,
    MAX_COMPLETION_TOKENS,
    MODEL_CONTEXT_WINDOW_TOKENS,
)
from core.prompts import DEFAULT_SYSTEM_PROMPT


_SETTING_WIDGET_KEYS = {
    "system_instruction": "setting_system_instruction",
    "temperature": "setting_temperature",
    "top_p": "setting_top_p",
    "max_completion_tokens": "setting_max_completion_tokens",
}


def _persist_setting(widget_key: str, setting_key: str) -> None:
    st.session_state[setting_key] = st.session_state[widget_key]


def initialize_settings_state() -> None:
    """Initialize settings once so their values survive Streamlit reruns."""
    st.session_state.setdefault("system_instruction", DEFAULT_SYSTEM_PROMPT)
    st.session_state.setdefault("temperature", DEFAULT_TEMPERATURE)
    st.session_state.setdefault("top_p", DEFAULT_TOP_P)
    st.session_state.setdefault(
        "max_completion_tokens",
        DEFAULT_MAX_COMPLETION_TOKENS,
    )


def render_advanced_settings() -> None:
    """Render the system instruction and supported Groq generation controls."""
    for setting_key, widget_key in _SETTING_WIDGET_KEYS.items():
        st.session_state.setdefault(
            widget_key,
            st.session_state[setting_key],
        )

    with st.container(key="advanced_settings"):
        st.subheader("System Instructions")
        st.caption(
            "This instruction is sent with each request, but is not added to "
            "your saved conversation messages."
        )

        if st.button(
            "Reset system instructions",
            key="reset_system_instruction",
            help="Restore the default PromptLab AI system instruction.",
        ):
            st.session_state["system_instruction"] = DEFAULT_SYSTEM_PROMPT
            st.session_state["setting_system_instruction"] = DEFAULT_SYSTEM_PROMPT
            st.rerun()

        st.text_area(
            "System instruction",
            key="setting_system_instruction",
            height=160,
            help="Guidance for the assistant. It is sent as a system message to Groq.",
            on_change=_persist_setting,
            args=("setting_system_instruction", "system_instruction"),
        )

        st.divider()
        st.subheader("Generation parameters")
        temperature_columns = st.columns(2)
        with temperature_columns[0]:
            temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=2.0,
                step=0.1,
                format="%.1f",
                key="setting_temperature",
                help=(
                    "Lower values produce more focused responses; higher values "
                    "produce more varied responses."
                ),
                on_change=_persist_setting,
                args=("setting_temperature", "temperature"),
            )
            st.caption(f"Selected temperature: {temperature:.1f}")
        with temperature_columns[1]:
            top_p = st.slider(
                "Top-P",
                min_value=0.0,
                max_value=1.0,
                step=0.01,
                format="%.2f",
                key="setting_top_p",
                help=(
                    "Limits token selection to the most likely tokens whose "
                    "cumulative probability reaches this value. Groq recommends "
                    "tuning Top-P or Temperature, rather than both at once."
                ),
                on_change=_persist_setting,
                args=("setting_top_p", "top_p"),
            )
            st.caption(f"Selected Top-P: {top_p:.2f}")

        max_completion_tokens = st.number_input(
            "Maximum completion tokens",
            min_value=1,
            max_value=MAX_COMPLETION_TOKENS,
            step=256,
            format="%d",
            key="setting_max_completion_tokens",
            help=(
                "Caps generated output, including reasoning tokens. "
                f"This model supports up to {MAX_COMPLETION_TOKENS:,} output "
                f"tokens and has a {MODEL_CONTEXT_WINDOW_TOKENS:,}-token context "
                "window, including input and output."
            ),
            on_change=_persist_setting,
            args=("setting_max_completion_tokens", "max_completion_tokens"),
        )
        st.caption(
            f"Selected maximum: {max_completion_tokens:,} tokens. "
            "Larger limits allow longer responses."
        )
