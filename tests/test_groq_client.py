import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.groq_client import (
    DEFAULT_MODEL,
    GenerationSettings,
    GroqClientError,
    generate_response,
)


class GroqClientSettingsTests(unittest.TestCase):
    def test_generation_settings_are_passed_to_fixed_model_request(self):
        client = MagicMock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="A focused response.")
                )
            ]
        )
        history = [
            {"role": "user", "content": "Explain this."},
            {"role": "assistant", "content": "Earlier answer."},
        ]
        settings = GenerationSettings(
            system_instruction="Respond as a concise tutor.",
            temperature=1.3,
            top_p=0.7,
            max_completion_tokens=4096,
        )

        with patch("core.groq_client._create_client", return_value=client):
            response = generate_response(history, settings)

        self.assertEqual(response, "A focused response.")
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], DEFAULT_MODEL)
        self.assertEqual(
            request["messages"],
            [
                {
                    "role": "system",
                    "content": "Respond as a concise tutor.",
                },
                *history,
            ],
        )
        self.assertEqual(request["temperature"], 1.3)
        self.assertEqual(request["top_p"], 0.7)
        self.assertEqual(request["max_completion_tokens"], 4096)

    def test_invalid_settings_are_rejected_before_client_creation(self):
        invalid_settings = (
            GenerationSettings(temperature=-0.1),
            GenerationSettings(temperature=2.1),
            GenerationSettings(temperature=float("nan")),
            GenerationSettings(top_p=-0.01),
            GenerationSettings(top_p=1.01),
            GenerationSettings(max_completion_tokens=0),
            GenerationSettings(max_completion_tokens=65_537),
            GenerationSettings(max_completion_tokens=True),
            GenerationSettings(system_instruction=123),
        )

        for settings in invalid_settings:
            with self.subTest(settings=settings):
                with patch("core.groq_client._create_client") as create_client:
                    with self.assertRaises(GroqClientError):
                        generate_response([], settings)
                    create_client.assert_not_called()

    def test_empty_system_instruction_is_not_added_to_api_messages(self):
        client = MagicMock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Done."))]
        )

        with patch("core.groq_client._create_client", return_value=client):
            generate_response(
                [{"role": "user", "content": "Hello."}],
                GenerationSettings(system_instruction="   "),
            )

        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["messages"],
            [{"role": "user", "content": "Hello."}],
        )


if __name__ == "__main__":
    unittest.main()
