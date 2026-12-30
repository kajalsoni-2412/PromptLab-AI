import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import components.chat as chat
import core.conversation_store as conversation_store
import core.groq_client as groq_client


class PromptLabAppTests(unittest.TestCase):
    def test_copy_actions_receive_complete_original_markdown(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = conversation_store.ConversationStore(
                Path(temporary_directory) / "conversations.json"
            )
            conversation = store.create_conversation()
            user_message = "Line one\n\n```python\nprint('hello')\n```\n"
            assistant_message = "# Answer\n\n- First item\n- Second item\n"
            store.add_message(conversation["id"], "user", user_message)
            store.add_message(conversation["id"], "assistant", assistant_message)
            copied_messages = []

            def capture_copy_action(*, data, **kwargs):
                copied_messages.append(data["text"])

            with (
                patch.object(conversation_store, "STORE", store),
                patch.object(chat, "_COPY_MESSAGE_COMPONENT", capture_copy_action),
            ):
                app_path = str(Path(__file__).resolve().parents[1] / "app.py")
                app = AppTest.from_file(app_path).run()

            self.assertFalse(app.exception)
            self.assertEqual(copied_messages, [user_message, assistant_message])
            self.assertIn(
                f"edit_user_message_{conversation['id']}_0",
                {button.key for button in app.button},
            )
            self.assertNotIn(
                f"edit_user_message_{conversation['id']}_1",
                {button.key for button in app.button},
            )

    def test_editing_message_regenerates_and_persists_without_stale_turns(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = conversation_store.ConversationStore(
                Path(temporary_directory) / "conversations.json"
            )
            request_histories = []

            def mock_generate_response(history, settings):
                request_histories.append(
                    [(message["role"], message["content"]) for message in history]
                )
                return f"Mock answer {len(request_histories)}"

            with (
                patch.object(conversation_store, "STORE", store),
                patch.object(groq_client, "generate_response", mock_generate_response),
            ):
                app_path = str(Path(__file__).resolve().parents[1] / "app.py")
                app = AppTest.from_file(app_path).run()
                app.chat_input[0].set_value("First question").run()
                app.chat_input[0].set_value("Old second question").run()
                app.chat_input[0].set_value("A later question").run()
                conversation_id = app.session_state["active_conversation_id"]

                app.button(key=f"edit_user_message_{conversation_id}_2").click().run()
                editor_key = f"message_edit_draft_{conversation_id}_2"
                app.text_area(key=editor_key).set_value("Revised second question").run()
                app.button(key=f"save_user_message_{conversation_id}_2").click().run()

                self.assertFalse(app.exception)
                self.assertEqual(
                    request_histories[-1],
                    [
                        ("user", "First question"),
                        ("assistant", "Mock answer 1"),
                        ("user", "Revised second question"),
                    ],
                )
                expected_history = [
                    ("user", "First question"),
                    ("assistant", "Mock answer 1"),
                    ("user", "Revised second question"),
                    ("assistant", "Mock answer 4"),
                ]
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in app.session_state["messages"]
                    ],
                    expected_history,
                )
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in store.load()["conversations"][0]["messages"]
                    ],
                    expected_history,
                )

                reopened_app = AppTest.from_file(app_path).run()
                self.assertFalse(reopened_app.exception)
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in reopened_app.session_state["messages"]
                    ],
                    expected_history,
                )

    def test_conversation_context_isolation_scenarios_a_through_d(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = conversation_store.ConversationStore(
                Path(temporary_directory) / "conversations.json"
            )
            request_histories = []
            request_settings = []

            def mock_generate_response(history, settings):
                request_settings.append(settings)
                request_histories.append(
                    [(message["role"], message["content"]) for message in history]
                )
                return f"Mock answer {len(request_histories)}"

            with (
                patch.object(conversation_store, "STORE", store),
                patch.object(groq_client, "generate_response", mock_generate_response),
            ):
                app_path = str(Path(__file__).resolve().parents[1] / "app.py")
                app = AppTest.from_file(app_path).run()
                self.assertFalse(app.exception)

                app.chat_input[0].set_value("My favourite subject is AI.").run()
                first_id = app.session_state["active_conversation_id"]
                self.assertEqual(
                    request_histories[0],
                    [("user", "My favourite subject is AI.")],
                )
                self.assertEqual(request_settings[0], groq_client.GenerationSettings())
                self.assertEqual(len(app.session_state["messages"]), 2)

                app.chat_input[0].set_value("What is my favourite subject?").run()
                self.assertEqual(
                    request_histories[1],
                    [
                        ("user", "My favourite subject is AI."),
                        ("assistant", "Mock answer 1"),
                        ("user", "What is my favourite subject?"),
                    ],
                )

                app.button(key="new_chat").click().run()
                second_id = app.session_state["active_conversation_id"]
                self.assertNotEqual(first_id, second_id)
                self.assertEqual(app.session_state["messages"], [])
                self.assertEqual(len(store.load()["conversations"]), 2)

                app.chat_input[0].set_value("What is my favourite subject?").run()
                self.assertEqual(
                    request_histories[2],
                    [("user", "What is my favourite subject?")],
                )

                app.button(key=f"open_conversation_{first_id}").click().run()
                self.assertEqual(app.session_state["active_conversation_id"], first_id)
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in app.session_state["messages"]
                    ],
                    [
                        ("user", "My favourite subject is AI."),
                        ("assistant", "Mock answer 1"),
                        ("user", "What is my favourite subject?"),
                        ("assistant", "Mock answer 2"),
                    ],
                )
                app.chat_input[0].set_value("What is my favourite subject?").run()
                self.assertEqual(
                    request_histories[3],
                    [
                        ("user", "My favourite subject is AI."),
                        ("assistant", "Mock answer 1"),
                        ("user", "What is my favourite subject?"),
                        ("assistant", "Mock answer 2"),
                        ("user", "What is my favourite subject?"),
                    ],
                )

                app.button(key=f"open_conversation_{second_id}").click().run()
                self.assertEqual(app.session_state["active_conversation_id"], second_id)
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in app.session_state["messages"]
                    ],
                    [
                        ("user", "What is my favourite subject?"),
                        ("assistant", "Mock answer 3"),
                    ],
                )
                app.chat_input[0].set_value("Keep this chat separate").run()
                self.assertEqual(
                    request_histories[4],
                    [
                        ("user", "What is my favourite subject?"),
                        ("assistant", "Mock answer 3"),
                        ("user", "Keep this chat separate"),
                    ],
                )
                self.assertNotIn(
                    ("user", "My favourite subject is AI."),
                    request_histories[4],
                )

                app.button(key=f"open_conversation_{first_id}").click().run()
                self.assertEqual(app.session_state["active_conversation_id"], first_id)
                self.assertEqual(len(app.session_state["messages"]), 6)
                self.assertNotIn(
                    "Keep this chat separate",
                    [message["content"] for message in app.session_state["messages"]],
                )

                restarted_app = AppTest.from_file(app_path).run()
                self.assertFalse(restarted_app.exception)
                self.assertEqual(
                    restarted_app.session_state["active_conversation_id"],
                    first_id,
                )
                self.assertEqual(len(restarted_app.session_state["messages"]), 6)

                restarted_app.button(
                    key=f"delete_conversation_{second_id}"
                ).click().run()
                restarted_app.button(key="confirm_conversation_delete").click().run()
                remaining = store.load()["conversations"]
                self.assertEqual(
                    [conversation["id"] for conversation in remaining],
                    [first_id],
                )
                self.assertFalse(restarted_app.exception)

                restarted_app.selectbox(key="theme").select("Dark").run()
                self.assertEqual(restarted_app.session_state["theme"], "Dark")
                restarted_app.selectbox(key="theme").select("Light").run()
                self.assertEqual(restarted_app.session_state["theme"], "Light")

    def test_advanced_settings_reach_api_without_changing_history(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            store = conversation_store.ConversationStore(
                Path(temporary_directory) / "conversations.json"
            )
            request_settings = []
            request_histories = []

            def mock_generate_response(history, settings):
                request_settings.append(settings)
                request_histories.append(list(history))
                return f"Mock answer {len(request_histories)}"

            with (
                patch.object(conversation_store, "STORE", store),
                patch.object(groq_client, "generate_response", mock_generate_response),
            ):
                app_path = str(Path(__file__).resolve().parents[1] / "app.py")
                app = AppTest.from_file(app_path).run()
                app.chat_input[0].set_value("Preserve this chat.").run()
                conversation_before_settings = store.load()["conversations"]

                app.radio(key="navigation").set_value("Settings").run()
                self.assertEqual(app.session_state["temperature"], 0.7)
                self.assertEqual(app.session_state["top_p"], 1.0)
                self.assertEqual(app.session_state["max_completion_tokens"], 1024)
                self.assertNotIn(
                    "selected_model",
                    {selectbox.key for selectbox in app.selectbox},
                )

                custom_instruction = "Answer as a concise science tutor."
                app.text_area(key="setting_system_instruction").set_value(
                    custom_instruction
                ).run()
                app.slider(key="setting_temperature").set_value(1.4).run()
                app.slider(key="setting_top_p").set_value(0.65).run()
                app.number_input(key="setting_max_completion_tokens").set_value(
                    2048
                ).run()

                self.assertEqual(
                    store.load()["conversations"],
                    conversation_before_settings,
                )
                app.radio(key="navigation").set_value("Chat").run()
                app.chat_input[0].set_value("What can you explain?").run()

                settings = request_settings[-1]
                self.assertEqual(settings.system_instruction, custom_instruction)
                self.assertEqual(settings.temperature, 1.4)
                self.assertEqual(settings.top_p, 0.65)
                self.assertEqual(settings.max_completion_tokens, 2048)
                self.assertEqual(
                    [
                        (message["role"], message["content"])
                        for message in request_histories[-1]
                    ],
                    [
                        ("user", "Preserve this chat."),
                        ("assistant", "Mock answer 1"),
                        ("user", "What can you explain?"),
                    ],
                )

                saved_conversation = store.load()["conversations"][0]
                saved_contents = [
                    message["content"] for message in saved_conversation["messages"]
                ]
                self.assertNotIn(custom_instruction, saved_contents)

                app.radio(key="navigation").set_value("Settings").run()
                app.button(key="reset_system_instruction").click().run()
                self.assertEqual(
                    app.session_state["system_instruction"],
                    groq_client.DEFAULT_SYSTEM_PROMPT,
                )
                self.assertEqual(
                    store.load()["conversations"],
                    [saved_conversation],
                )


if __name__ == "__main__":
    unittest.main()
