from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from llmSHAP.llm.llm_interface import LLMInterface


FILE_BLOCK_PATTERN = re.compile(
    r"--- FILE: (?P<name>.+?) ---\n(?P<content>.*?)(?=\n--- FILE: |\Z)",
    re.DOTALL,
)
# The local fallback reads the same prompt format produced by
# PromptAndFilesCodec. Real OpenAI calls do not depend on these regexes.
INSTRUCTION_PATTERN = re.compile(
    r"(?:User prompt|Instruction):\n(?P<instruction>.*?)(?:\n\n(?:Files|Project files):|\Z)",
    re.DOTALL,
)


@dataclass(frozen=True)
class PromptFile:
    name: str
    content: str


class OpenAIAPIKeyLLM(LLMInterface):
    """llmSHAP-compatible wrapper around the OpenAI Responses API."""

    def __init__(self, api_key: str, model_name: str, max_tokens: int = 700) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("The OpenAI client is not installed in this backend image.") from exc

        self.client = OpenAI(api_key=api_key, max_retries=1, timeout=90.0)
        self.model_name = model_name
        self.max_tokens = max_tokens

    def generate(
        self,
        prompt: Any,
        tools: list[Any] | None = None,
        images: list[Any] | None = None,
    ) -> str:
        response = self.client.responses.create(
            model=self.model_name,
            input=prompt,
            max_output_tokens=self.max_tokens,
        )
        return response.output_text or ""


class LocalHeuristicLLM(LLMInterface):
    """Deterministic local backend for demos, tests, and blank API-key runs.

    This is intentionally simple. It lets the app demonstrate attribution
    behavior without paid model calls, but it should not be read as real LLM
    behavior.
    """

    def __init__(self, model_name: str = "local-heuristic") -> None:
        self.model_name = model_name

    def generate(
        self,
        prompt: Any,
        tools: list[Any] | None = None,
        images: list[Any] | None = None,
    ) -> str:
        content = _prompt_to_text(prompt)
        files = extract_prompt_files(content)
        instruction = extract_instruction(content)
        if _is_missing_prompt(instruction):
            if not files:
                return "No user prompt or uploaded files were available for this sampled input."
            filenames = ", ".join(file.name for file in files)
            return f"No user prompt was available. Uploaded files included: {filenames}."

        recipe_subject = _recipe_subject(instruction)
        if recipe_subject:
            # A recipe prompt is useful for testing that prompt influence can
            # dominate unrelated code files.
            return (
                f"Here is a simple {recipe_subject} recipe:\n"
                "1. Whisk 1 cup flour, 2 tablespoons sugar, 2 teaspoons baking powder, and a pinch of salt.\n"
                "2. Add 1 cup milk, 1 egg, and 2 tablespoons melted butter, then stir until just combined.\n"
                "3. Cook small rounds on a lightly buttered pan over medium heat until bubbles form.\n"
                "4. Flip once, cook until golden, and serve with syrup or fruit."
            )

        if not files:
            return f"I can answer the prompt, but no uploaded files were included.\n\nPrompt: {instruction}"

        ranked = sorted(
            ((file.name, score_file(file.name, file.content)) for file in files),
            key=lambda item: item[1],
            reverse=True,
        )
        top_file, top_score = ranked[0]
        lines = [
            f"Prompt: {instruction}",
            f"The strongest file signal is {top_file} with score {top_score:.1f}.",
            "Files considered:",
        ]
        for index, (name, score) in enumerate(ranked, start=1):
            lines.append(f"{index}. {name}: {score:.1f}")
        return "\n".join(lines)


def create_llm(api_key: str | None, model_name: str) -> LLMInterface:
    """Use a real model when possible, otherwise fall back to local mode."""
    if api_key and api_key.strip():
        return OpenAIAPIKeyLLM(api_key=api_key.strip(), model_name=model_name)
    return LocalHeuristicLLM()


def extract_prompt_files(prompt_text: str) -> list[PromptFile]:
    return [
        PromptFile(name=match.group("name").strip(), content=match.group("content").strip())
        for match in FILE_BLOCK_PATTERN.finditer(prompt_text)
    ]


def extract_instruction(prompt_text: str) -> str:
    match = INSTRUCTION_PATTERN.search(prompt_text)
    if not match:
        return ""
    return " ".join(match.group("instruction").split())


def _is_missing_prompt(instruction: str) -> bool:
    return not instruction or instruction.startswith("[No user prompt included")


def _recipe_subject(instruction: str) -> str:
    lowered = instruction.lower()
    if "recipe" not in lowered:
        return ""
    if "pancake" in lowered:
        return "pancake"
    return "dish"


def score_file(filename: str, content: str) -> float:
    """Small deterministic signal used only by the local fallback model."""
    lower_name = filename.lower()
    lower_content = content.lower()
    lines = max(1, content.count("\n") + 1)

    score = min(lines, 80) * 0.25
    if "test" in lower_name or "spec" in lower_name:
        score += 16
    if lower_name.startswith(("test_", "spec_")):
        score += 8
    score += 5 * len(re.findall(r"\bdef\s+test_", content))
    score += 4 * len(re.findall(r"\bassert\b", content))
    score += 3 * len(re.findall(r"\b(describe|it|test)\s*\(", content))
    score += 3 * sum(lower_content.count(term) for term in ("fixture", "mock", "monkeypatch"))
    score += 2 * sum(lower_content.count(term) for term in ("client", "api", "auth", "database", "db"))
    score += 1.5 * sum(lower_content.count(term) for term in ("failure", "edge", "regression", "integration"))
    return max(score, 1.0)


def _prompt_to_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, list):
        chunks: list[str] = []
        for message in prompt:
            if isinstance(message, dict):
                value = message.get("content", "")
                if isinstance(value, str):
                    chunks.append(value)
        return "\n\n".join(chunks)
    return str(prompt)
