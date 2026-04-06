"""Shared response and error models for service layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ServiceResponse:
    """Unified response model for handlers."""

    success: bool = True
    notice: str | None = None
    text: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def response(self) -> str:
        return self.text or ""

    @property
    def title(self) -> str:
        return self.text or ""

    @property
    def result(self):
        return self.metadata.get("result")

    @property
    def display_name(self):
        return self.metadata.get("display_name")

    @property
    def image_path(self) -> str | None:
        return self.metadata.get("image_path")

    @property
    def image_paths(self) -> list[str] | None:
        return self.metadata.get("image_paths")

    @property
    def structured_content(self) -> list[dict[str, Any]] | None:
        return self.metadata.get("structured_content")

    @classmethod
    def from_text(
        cls,
        text: str,
        *,
        notice: str | None = None,
        success: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> "ServiceResponse":
        return cls(
            success=success,
            notice=notice,
            text=text,
            metadata=metadata or {},
        )

    @classmethod
    def from_image_text(
        cls,
        text: str,
        *,
        notice: str | None = None,
        success: bool = True,
        structured_content: list[dict[str, Any]] | None = None,
        image_name: str | None = None,
        render_config: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> "ServiceResponse":
        payload_metadata = metadata.copy() if metadata else {}
        payload_metadata["render_text_image"] = True
        if structured_content is not None:
            payload_metadata["structured_content"] = structured_content
        if image_name is not None:
            payload_metadata["image_name"] = image_name
        if render_config is not None:
            payload_metadata["render_config"] = render_config
        return cls(
            success=success,
            notice=notice,
            text=text,
            metadata=payload_metadata,
        )


class ServiceError(Exception):
    """User-facing service error."""

    def __init__(self, user_message: str, *, cause: Exception | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.cause = cause
