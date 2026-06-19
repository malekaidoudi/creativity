"""Prompt data model."""
from dataclasses import dataclass


@dataclass
class Prompt:
    """Represents a single orchestrated prompt."""

    id: str
    title: str
    phase: str
    task: str
    template: str
    depends_on: list[str] | None = None

    def render(self, context: dict[str, str] | None = None) -> str:
        text = self.template
        if context:
            for key, value in context.items():
                text = text.replace(f"{{{key}}}", value)
        return text
