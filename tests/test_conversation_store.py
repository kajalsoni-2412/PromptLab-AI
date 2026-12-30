import json
import tempfile
import unittest
from pathlib import Path

from core.conversation_store import (
    ConversationStore,
    ConversationStoreError,
)


class ConversationStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary_directory.name) / "conversations.json"
        self.store = ConversationStore(self.path)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_conversations_have_distinct_ids_and_restore_isolated_messages(self):
        first = self.store.create_conversation()
        self.store.add_message(first["id"], "user", "How do language models work?")
        self.store.add_message(first["id"], "assistant", "They predict text.")

        second = self.store.create_conversation()
        self.store.add_message(second["id"], "user", "Help me write a prompt.")

        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(first["created_at"], first["updated_at"])
        restored_first = self.store.activate(first["id"])
        self.assertEqual(
            [
                (message["role"], message["content"])
                for message in restored_first["messages"]
            ],
            [
                ("user", "How do language models work?"),
                ("assistant", "They predict text."),
            ],
        )
        self.assertTrue(all(message["created_at"] for message in restored_first["messages"]))

        restarted_store = ConversationStore(self.path)
        restored = restarted_store.load()
        self.assertEqual(restored["active_conversation_id"], first["id"])
        self.assertEqual(
            [message["content"] for message in restored["conversations"][0]["messages"]],
            ["How do language models work?", "They predict text."],
        )
        self.assertEqual(
            [message["content"] for message in restored["conversations"][1]["messages"]],
            ["Help me write a prompt."],
        )
        self.assertEqual(
            restored["conversations"][0]["title"],
            "How do language models work?",
        )

    def test_editing_user_message_truncates_later_turns_and_persists(self):
        conversation = self.store.create_conversation()
        self.store.add_message(conversation["id"], "user", "First question")
        self.store.add_message(conversation["id"], "assistant", "First answer")
        self.store.add_message(conversation["id"], "user", "Old second question")
        self.store.add_message(conversation["id"], "assistant", "Outdated answer")
        before_edit = self.store.load()["conversations"][0]["messages"]

        edited = self.store.edit_user_message(
            conversation["id"],
            2,
            "Revised second question",
        )

        self.assertEqual(
            [(message["role"], message["content"]) for message in edited["messages"]],
            [
                ("user", "First question"),
                ("assistant", "First answer"),
                ("user", "Revised second question"),
            ],
        )
        self.assertEqual(edited["messages"][:2], before_edit[:2])
        self.assertEqual(edited["title"], "First question")
        self.assertEqual(
            [
                message["content"]
                for message in ConversationStore(self.path)
                .load()["conversations"][0]["messages"]
            ],
            ["First question", "First answer", "Revised second question"],
        )

        with self.assertRaises(ConversationStoreError):
            self.store.edit_user_message(conversation["id"], 1, "Not a user message")
        with self.assertRaises(ConversationStoreError):
            self.store.edit_user_message(conversation["id"], 2, "   ")

    def test_deleting_one_conversation_preserves_the_others(self):
        first = self.store.create_conversation()
        second = self.store.create_conversation()
        self.store.delete_conversation(second["id"])

        data = self.store.load()
        self.assertEqual(
            [conversation["id"] for conversation in data["conversations"]],
            [first["id"]],
        )
        self.assertIsNone(data["active_conversation_id"])

    def test_message_credentials_are_redacted_before_persistence(self):
        conversation = self.store.create_conversation()
        fake_token = "gsk_" + "A" * 40
        self.store.add_message(
            conversation["id"],
            "user",
            f"GROQ_API_KEY=local-placeholder {fake_token}",
        )

        stored_text = self.path.read_text(encoding="utf-8")
        self.assertNotIn(fake_token, stored_text)
        self.assertNotIn("local-placeholder", stored_text)
        self.assertIn("[REDACTED]", stored_text)

    def test_invalid_json_is_not_overwritten(self):
        original = "{broken json"
        self.path.write_text(original, encoding="utf-8")

        with self.assertRaises(ConversationStoreError):
            self.store.load()

        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_unhashable_active_id_is_reported_without_changing_file(self):
        malformed = {
            "version": 1,
            "active_conversation_id": {},
            "conversations": [],
        }
        original = json.dumps(malformed)
        self.path.write_text(original, encoding="utf-8")

        with self.assertRaises(ConversationStoreError):
            self.store.load()

        self.assertEqual(self.path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
