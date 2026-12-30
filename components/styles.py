"""Load and apply the reusable PromptLab AI theme styles."""

from pathlib import Path

import streamlit as st


_STYLESHEET = Path(__file__).resolve().parents[1] / "assets" / "styles.css"
_DARK_SIDEBAR_TOGGLE_STYLES = """
.stApp [data-testid="stSidebarCollapseButton"] button[data-testid="stBaseButton-headerNoPadding"],
.stApp button[data-testid="stExpandSidebarButton"] {
    border: 1px solid var(--border) !important;
    border-radius: 0.55rem !important;
    background: var(--surface) !important;
    color: var(--text) !important;
    transition: background-color 140ms ease, border-color 140ms ease;
}

.stApp [data-testid="stSidebarCollapseButton"] button[data-testid="stBaseButton-headerNoPadding"] [data-testid="stIconMaterial"],
.stApp button[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {
    color: var(--text) !important;
}

.stApp [data-testid="stSidebarCollapseButton"] button[data-testid="stBaseButton-headerNoPadding"]:hover,
.stApp button[data-testid="stExpandSidebarButton"]:hover {
    border-color: var(--accent) !important;
    background: var(--surface-soft) !important;
}

.stApp [data-testid="stSidebarCollapseButton"] button[data-testid="stBaseButton-headerNoPadding"]:focus-visible,
.stApp button[data-testid="stExpandSidebarButton"]:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
}
"""
_THEMES = {
    "Light": {
        "page": "#fdf9f8",
        "page-background": (
            "radial-gradient(ellipse at 12% 3%, rgba(229, 216, 244, 0.38), transparent 36%), "
            "radial-gradient(ellipse at 87% 18%, rgba(248, 223, 221, 0.30), transparent 34%), "
            "radial-gradient(ellipse at 56% 96%, rgba(224, 234, 223, 0.18), transparent 40%), "
            "linear-gradient(135deg, #fffdfb 0%, #faf7fb 52%, #fcf7f2 100%)"
        ),
        "app-layer-background": "transparent",
        "ambient-display": "block",
        "ambient-isolation": "isolate",
        "ambient-opacity": "0.46",
        "ambient-gradient-one": (
            "radial-gradient(ellipse at 32% 42%, rgba(214, 198, 235, 0.48) 0%, "
            "rgba(214, 198, 235, 0) 68%), "
            "radial-gradient(ellipse at 76% 64%, rgba(248, 215, 221, 0.36) 0%, "
            "rgba(248, 215, 221, 0) 72%)"
        ),
        "ambient-gradient-two": (
            "radial-gradient(ellipse at 56% 42%, rgba(215, 230, 216, 0.42) 0%, "
            "rgba(215, 230, 216, 0) 68%), "
            "radial-gradient(ellipse at 42% 62%, rgba(249, 225, 204, 0.38) 0%, "
            "rgba(249, 225, 204, 0) 72%)"
        ),
        "ambient-animation-one": (
            "promptlab-ambient-drift-one 82s ease-in-out infinite alternate"
        ),
        "ambient-animation-two": (
            "promptlab-ambient-drift-two 96s ease-in-out infinite alternate"
        ),
        "sidebar": "#fdfbfd",
        "sidebar-background": (
            "linear-gradient(165deg, rgba(244, 236, 249, 0.62) 0%, "
            "rgba(255, 253, 252, 0.96) 45%, rgba(251, 244, 238, 0.92) 100%)"
        ),
        "surface": "#fffefd",
        "surface-background": (
            "linear-gradient(130deg, rgba(255, 254, 253, 0.92) 0%, "
            "rgba(250, 245, 252, 0.88) 62%, rgba(255, 248, 244, 0.92) 100%)"
        ),
        "surface-backdrop-filter": "blur(10px)",
        "surface-soft": "#f7f2f8",
        "surface-soft-background": (
            "linear-gradient(135deg, #f3edf8 0%, #faf2f3 100%)"
        ),
        "text": "#352d3b",
        "muted": "#706675",
        "border": "#e7dfe9",
        "history-active": "#f0e8f6",
        "history-active-background": (
            "linear-gradient(130deg, #efe7f7 0%, #f7edf3 100%)"
        ),
        "history-active-hover": "#f0e8f6",
        "history-active-hover-background": (
            "linear-gradient(130deg, #efe7f7 0%, #f7edf3 100%)"
        ),
        "history-active-hover-text": "#352d3b",
        "history-hover": "#f8ecef",
        "history-hover-background": (
            "linear-gradient(130deg, #faf4fb 0%, #fbeeed 58%, #f6f8f3 100%)"
        ),
        "accent": "#726080",
        "accent-hover": "#665574",
        "accent-contrast": "#ffffff",
        "accent-soft": "#f0e8f6",
        "button-accent": "#d8c6e5",
        "button-accent-hover": "#c8b2d8",
        "button-accent-background": (
            "linear-gradient(135deg, #d8c6e5 0%, #edcbd5 58%, #f0d9c2 100%)"
        ),
        "button-accent-hover-background": (
            "linear-gradient(135deg, #c8b2d8 0%, #e6bacb 58%, #e8c8ac 100%)"
        ),
        "button-accent-text": "#3b2f43",
        "input": "#fffefd",
        "input-background": (
            "linear-gradient(125deg, rgba(255, 254, 253, 0.96) 0%, "
            "rgba(252, 248, 253, 0.94) 68%, rgba(254, 249, 245, 0.96) 100%)"
        ),
        "input-bottom": "#faf4f6",
        "input-bottom-background": (
            "linear-gradient(120deg, rgba(246, 240, 250, 0.86) 0%, "
            "rgba(251, 245, 242, 0.86) 52%, rgba(244, 247, 241, 0.86) 100%)"
        ),
        "disabled-bg": "#eee9ef",
        "disabled-text": "#625b68",
        "assistant-avatar": "#f0e8f6",
        "user-avatar": "#f8e7e9",
        "shadow": "rgba(94, 70, 100, 0.085)",
        "history-transition": (
            "background 160ms ease, border-color 160ms ease"
        ),
        "new-chat-transition": (
            "background 160ms ease, border-color 160ms ease"
        ),
        "send-transition": (
            "background 160ms ease, border-color 160ms ease"
        ),
        "color-scheme": "light",
    },
    "Dark": {
        "page": "#0e1119",
        "page-background": "#0e1119",
        "app-layer-background": "#0e1119",
        "ambient-display": "none",
        "ambient-isolation": "auto",
        "ambient-opacity": "0",
        "ambient-gradient-one": "transparent",
        "ambient-gradient-two": "transparent",
        "ambient-animation-one": "none",
        "ambient-animation-two": "none",
        "sidebar": "#121622",
        "sidebar-background": "#121622",
        "surface": "#181d2a",
        "surface-background": "#181d2a",
        "surface-backdrop-filter": "none",
        "surface-soft": "#1c2231",
        "surface-soft-background": "#1c2231",
        "text": "#eef0f8",
        "muted": "#a1a8ba",
        "border": "#2a3040",
        "history-active": "#202538",
        "history-active-background": "#202538",
        "history-active-hover": "#aa9fff",
        "history-active-hover-background": "#aa9fff",
        "history-active-hover-text": "#17142a",
        "history-hover": "#1c2230",
        "history-hover-background": "#1c2230",
        "accent": "#9a8cff",
        "accent-hover": "#aa9fff",
        "accent-contrast": "#17142a",
        "accent-soft": "#282441",
        "button-accent": "#9a8cff",
        "button-accent-hover": "#aa9fff",
        "button-accent-background": "#9a8cff",
        "button-accent-hover-background": "#aa9fff",
        "button-accent-text": "#17142a",
        "input": "#171c29",
        "input-background": "#171c29",
        "input-bottom": "#0e1119",
        "input-bottom-background": "#0e1119",
        "disabled-bg": "#303047",
        "disabled-text": "#aaa8c2",
        "assistant-avatar": "#252a3c",
        "user-avatar": "#302b4e",
        "shadow": "rgba(0, 0, 0, 0.2)",
        "history-transition": "none",
        "new-chat-transition": (
            "background-color 120ms ease, border-color 120ms ease"
        ),
        "send-transition": "background-color 0.2s",
        "color-scheme": "dark",
    },
}


def apply_styles(theme: str) -> None:
    """Inject the shared stylesheet with the selected color palette."""
    palette = _THEMES.get(theme, _THEMES["Light"])
    variables = "\n".join(
        f"    --{name}: {value};" for name, value in palette.items()
    )
    stylesheet = _STYLESHEET.read_text(encoding="utf-8")
    theme_styles = _DARK_SIDEBAR_TOGGLE_STYLES if theme == "Dark" else ""
    st.markdown(
        f"<style>\n:root {{\n{variables}\n}}\n{stylesheet}\n{theme_styles}\n</style>",
        unsafe_allow_html=True,
    )
