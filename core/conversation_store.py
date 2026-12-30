"""Local JSON persistence for PromptLab AI conversations."""

import copy
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


DEFAULT_STORAGE_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "conversations.json"
)
_STORAGE_VERSION = 1
_STORE_LOCK = threading.RLock()
_TOKEN_PATTERN = re.compile(
    r"\b(?:gsk_[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{16,})\b"
    r"|\bBearer\s+[A-Za-z0-9._~+/=-]{16,}",
    re.IGNORECASE,
)
_ASSIGNMENT_PATTERN = re.compile(
    r"(?i)(\b(?:GROQ_API_KEY|API[_-]?KEY|ACCESS[_-]?TOKEN|SECRET[_-]?KEY|PASSWORD)"
    r"\s*[:=]\s*)([^\s,;]+)"
)


class ConversationStoreError(Exception):
    """A safe error raised when local conversation storage fails."""


class ConversationNotFoundError(ConversationStoreError):
    """Raised when an operation references a missing conversation."""


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


def _sanitize_content(content: str) -> str:
    sanitized = _TOKEN_PATTERN.sub("[REDACTED]", content)
    return _ASSIGNMENT_PATTERN.sub(r"\1[REDACTED]", sanitized)


def _make_title(content: str) -> str:
    title = re.sub(r"\s+", " ", _sanitize_content(content)).strip()
    title = re.sub(r"[`*_~#]+", "", title).strip(" -")
    if not title or title == "[REDACTED]":
        return "New chat"
    if len(title) > 56:
        return title[:53].rstrip() + "..."
    return title


class ConversationStore:
    """Read and update conversations in an atomic, versioned JSON file."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else DEFAULT_STORAGE_PATH

    def load(self) -> dict[str, Any]:
        with _STORE_LOCK:
            return copy.deepcopy(self._read_unlocked())

    def create_conversation(self) -> dict[str, Any]:
        with _STORE_LOCK:
            data = self._read_unlocked()
            now = _timestamp()
            conversation = {
                "id": uuid4().hex,
                "title": "New chat",
                "created_at": now,
                "updated_at": now,
                "messages": [],
            }
            data["conversations"].append(conversation)
            data["active_conversation_id"] = conversation["id"]
            self._write_unlocked(data)
            return copy.deepcopy(conversation)

    def activate(self, conversation_id: str) -> dict[str, Any]:
        with _STORE_LOCK:
            data = self._read_unlocked()
            conversation = self._find(data, conversation_id)
            data["active_conversation_id"] = conversation_id
            self._write_unlocked(data)
            return copy.deepcopy(conversation)

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
    ) -> dict[str, Any]:
        if role not in ("user", "assistant"):
            raise ConversationStoreError("Unsupported conversation message role.")
        if not isinstance(content, str) or not content.strip():
            raise ConversationStoreError("Conversation messages cannot be empty.")

        safe_content = _sanitize_content(content)
        with _STORE_LOCK:
            data = self._read_unlocked()
            conversation = self._find(data, conversation_id)
            if role == "user" and not any(
                message["role"] == "user" for message in conversation["messages"]
            ):
                conversation["title"] = _make_title(safe_content)

            now = _timestamp()
            conversation["messages"].append(
                {"role": role, "content": safe_content, "created_at": now}
            )
            conversation["updated_at"] = now
            data["active_conversation_id"] = conversation_id
            self._write_unlocked(data)
            return copy.deepcopy(conversation)

    def edit_user_message(
        self,
        conversation_id: str,
        message_index: int,
        content: str,
    ) -> dict[str, Any]:
        if (
            isinstance(message_index, bool)
            or not isinstance(message_index, int)
            or message_index < 0
        ):
            raise ConversationStoreError("The message to edit is invalid.")
        if not isinstance(content, str) or not content.strip():
            raise ConversationStoreError("Conversation messages cannot be empty.")

        safe_content = _sanitize_content(content)
        with _STORE_LOCK:
            data = self._read_unlocked()
            conversation = self._find(data, conversation_id)
            messages = conversation["messages"]
            if message_index >= len(messages):
                raise ConversationStoreError("That message is no longer available.")
            if messages[message_index]["role"] != "user":
                raise ConversationStoreError("Only user messages can be edited.")

            now = _timestamp()
            messages[message_index] = {
                **messages[message_index],
                "content": safe_content,
                "created_at": now,
            }
            conversation["messages"] = messages[: message_index + 1]
            if not any(
                message["role"] == "user"
                for message in conversation["messages"][:message_index]
            ):
                conversation["title"] = _make_title(safe_content)
            conversation["updated_at"] = now
            data["active_conversation_id"] = conversation_id
            self._write_unlocked(data)
            return copy.deepcopy(conversation)

    def delete_conversation(self, conversation_id: str) -> None:
        with _STORE_LOCK:
            data = self._read_unlocked()
            self._find(data, conversation_id)
            data["conversations"] = [
                conversation
                for conversation in data["conversations"]
                if conversation["id"] != conversation_id
            ]
            if data["active_conversation_id"] == conversation_id:
                data["active_conversation_id"] = None
            self._write_unlocked(data)

    def _read_unlocked(self) -> dict[str, Any]:
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                data = json.load(stream)
        except FileNotFoundError:
            return {
                "version": _STORAGE_VERSION,
                "active_conversation_id": None,
                "conversations": [],
            }
        except json.JSONDecodeError:
            raise ConversationStoreError(
                "Conversation history contains invalid JSON and was left untouched."
            ) from None
        except (OSError, UnicodeError):
            raise ConversationStoreError(
                "Conversation history could not be read and was left untouched."
            ) from None

        self._validate(data)
        return data

    @staticmethod
    def _validate(data: Any) -> None:
        if (
            not isinstance(data, dict)
            or data.get("version") != _STORAGE_VERSION
            or not isinstance(data.get("conversations"), list)
        ):
            raise ConversationStoreError(
                "Conversation history has an unsupported format and was left untouched."
            )

        identifiers: set[str] = set()
        for conversation in data["conversations"]:
            if not isinstance(conversation, dict):
                raise ConversationStoreError(
                    "Conversation history has an unsupported format and was left untouched."
                )

            identifier = conversation.get("id")
            title = conversation.get("title")
            messages = conversation.get("messages")
            if (
                not isinstance(identifier, str)
                or not identifier
                or identifier in identifiers
                or not isinstance(title, str)
                or not isinstance(conversation.get("created_at"), str)
                or not isinstance(conversation.get("updated_at"), str)
                or not isinstance(messages, list)
            ):
                raise ConversationStoreError(
                    "Conversation history has an unsupported format and was left untouched."
                )
            identifiers.add(identifier)

            for message in messages:
                if (
                    not isinstance(message, dict)
                    or message.get("role") not in ("user", "assistant")
                    or not isinstance(message.get("content"), str)
                    or not isinstance(message.get("created_at"), str)
                ):
                    raise ConversationStoreError(
                        "Conversation history has an unsupported format and was left untouched."
                    )

        active_id = data.get("active_conversation_id")
        if (
            "active_conversation_id" not in data
            or (
                active_id is not None
                and (
                    not isinstance(active_id, str)
                    or active_id not in identifiers
                )
            )
        ):
            raise ConversationStoreError(
                "Conversation history has an unsupported active conversation and was left untouched."
            )

    @staticmethod
    def _find(data: dict[str, Any], conversation_id: str) -> dict[str, Any]:
        for conversation in data["conversations"]:
            if conversation["id"] == conversation_id:
                return conversation
        raise ConversationNotFoundError("That conversation no longer exists.")

    def _write_unlocked(self, data: dict[str, Any]) -> None:
        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as stream:
                temporary_path = Path(stream.name)
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_path, self.path)
            temporary_path = None
        except (OSError, TypeError, ValueError):
            raise ConversationStoreError(
                "Conversation history could not be saved; the existing file was preserved."
            ) from None
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass
                except OSError:
                    raise ConversationStoreError(
                        "Conversation history could not be saved and a temporary file could not be cleaned."
                    ) from None


STORE = ConversationStore()
