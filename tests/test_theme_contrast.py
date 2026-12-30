import unittest

from components.styles import _THEMES


def _relative_luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92
        if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return sum(
        channel * weight
        for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722))
    )


def _contrast_ratio(foreground: str, background: str) -> float:
    light, dark = sorted(
        (
            _relative_luminance(foreground),
            _relative_luminance(background),
        ),
        reverse=True,
    )
    return (light + 0.05) / (dark + 0.05)


class ThemeContrastTests(unittest.TestCase):
    def test_text_and_control_pairs_meet_normal_text_contrast(self):
        for theme_name, theme in _THEMES.items():
            pairs = {
                "body text": (theme["text"], theme["page"]),
                "secondary button": (theme["text"], theme["surface"]),
                "primary button": (
                    theme["accent-contrast"],
                    theme["accent"],
                ),
                "primary button hover": (
                    theme["accent-contrast"],
                    theme["accent-hover"],
                ),
                "soft button": (
                    theme["button-accent-text"],
                    theme["button-accent"],
                ),
                "soft button hover": (
                    theme["button-accent-text"],
                    theme["button-accent-hover"],
                ),
                "disabled button": (
                    theme["disabled-text"],
                    theme["disabled-bg"],
                ),
                "input text": (theme["text"], theme["input"]),
                "placeholder": (theme["muted"], theme["input"]),
                "muted text on soft surface": (
                    theme["muted"],
                    theme["surface-soft"],
                ),
                "accent on soft surface": (
                    theme["accent"],
                    theme["accent-soft"],
                ),
                "selected history": (
                    theme["text"],
                    theme["history-active"],
                ),
                "selected history hover": (
                    theme["history-active-hover-text"],
                    theme["history-active-hover"],
                ),
                "history hover": (
                    theme["text"],
                    theme["history-hover"],
                ),
            }
            for component, (foreground, background) in pairs.items():
                with self.subTest(theme=theme_name, component=component):
                    self.assertGreaterEqual(
                        _contrast_ratio(foreground, background),
                        4.5,
                    )


if __name__ == "__main__":
    unittest.main()
