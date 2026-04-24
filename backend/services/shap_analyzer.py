from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from llmSHAP import DataHandler
from llmSHAP.attribution_methods.coalition_sampler import CounterfactualSampler
from llmSHAP.attribution_methods.shapley_attribution import ShapleyAttribution
from llmSHAP.generation import Generation
from llmSHAP.prompt_codec import PromptCodec
from llmSHAP.value_functions import ValueFunction

from services.ai_client import create_llm, score_file
from services.file_parser import ParsedFile


DEFAULT_MODEL = "gpt-4o-mini"


@dataclass(frozen=True)
class AnalysisConfig:
    model: str = DEFAULT_MODEL
    max_exact_files: int = 4
    num_threads: int = 4


class FilePromptCodec(PromptCodec):
    def __init__(self, instruction: str) -> None:
        self.instruction = instruction

    def build_prompt(self, data_handler: DataHandler, indexes: Any) -> list[dict[str, str]]:
        files = data_handler.get_data(indexes, mask=False)
        file_blocks = "\n\n".join(
            f"--- FILE: {name} ---\n{content}" for name, content in files.items()
        )
        if not file_blocks:
            file_blocks = "No files selected for this coalition."

        return [
            {
                "role": "system",
                "content": (
                    "You are Ghost Test Catcher, an assistant that identifies which "
                    "tests, files, or code sections most influence a system's behavior. "
                    "Be specific and rank evidence by file."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Instruction:\n{self.instruction}\n\n"
                    f"Project files:\n{file_blocks}\n\n"
                    "Return a concise analysis of the most behaviorally important files."
                ),
            },
        ]

    def parse_generation(self, model_output: str) -> Generation:
        return Generation(output=model_output)


class LocalHeuristicValueFunction(ValueFunction):
    def __call__(self, base_generation: Generation, coalition_generation: Generation) -> float:
        scores = [
            float(match.group("score"))
            for match in re.finditer(r"^\d+\.\s+.+?:\s+(?P<score>\d+(?:\.\d+)?)$", coalition_generation.output, re.MULTILINE)
        ]
        return sum(scores)


def analyze_files(
    files: list[ParsedFile],
    prompt: str,
    api_key: str | None = None,
    config: AnalysisConfig | None = None,
) -> dict[str, Any]:
    if not files:
        raise ValueError("Upload at least one file to analyze.")
    if not prompt.strip():
        raise ValueError("Prompt is required.")

    resolved_config = config or AnalysisConfig()
    exact_limit = max(1, min(resolved_config.max_exact_files, 6))
    num_threads = max(1, min(resolved_config.num_threads, 8))
    file_data = {file.name: file.content for file in files}

    data_handler = DataHandler(file_data)
    prompt_codec = FilePromptCodec(prompt.strip())
    sampler = None if len(files) <= exact_limit else CounterfactualSampler()
    analysis_mode = "exact_shapley" if sampler is None else "counterfactual_fast"
    uses_api_key = bool(api_key and api_key.strip())
    llm = create_llm(api_key=api_key, model_name=resolved_config.model)

    attribution = ShapleyAttribution(
        model=llm,
        data_handler=data_handler,
        prompt_codec=prompt_codec,
        sampler=sampler,
        use_cache=True,
        verbose=False,
        logging=False,
        num_threads=num_threads,
        value_function=None if uses_api_key else LocalHeuristicValueFunction(),
    ).attribution()

    raw_scores = {
        file.name: float(attribution.attribution.get(file.name, {}).get("score", 0.0))
        for file in files
    }
    weights = _normalize_scores(files, raw_scores)
    weights.sort(key=lambda item: item["weight"], reverse=True)
    most_important_file = weights[0]["file"] if weights else None

    return {
        "ai_output": attribution.output,
        "statistics": {
            "total_files_analyzed": len(files),
            "total_lines_analyzed": sum(file.line_count for file in files),
            "most_important_file": most_important_file,
            "analysis_mode": analysis_mode,
            "model": resolved_config.model if uses_api_key else "local-heuristic",
            "used_api_key": uses_api_key,
            "grand_coalition_value": attribution.grand_coalition_value,
            "empty_baseline_value": attribution.empty_baseline,
        },
        "weights": weights,
        "files": [asdict(file) for file in files],
        "raw_attribution": attribution.attribution,
    }


def _normalize_scores(files: list[ParsedFile], raw_scores: dict[str, float]) -> list[dict[str, float | str]]:
    total = sum(abs(score) for score in raw_scores.values())
    if total > 0:
        return [
            {
                "file": file.name,
                "weight": round(abs(raw_scores[file.name]) / total, 6),
                "signed_score": round(raw_scores[file.name], 6),
            }
            for file in files
        ]

    fallback_scores = {file.name: score_file(file.name, file.content) for file in files}
    fallback_total = sum(fallback_scores.values()) or 1.0
    return [
        {
            "file": file.name,
            "weight": round(fallback_scores[file.name] / fallback_total, 6),
            "signed_score": 0.0,
        }
        for file in files
    ]
