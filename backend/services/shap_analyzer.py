from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from llmSHAP import DataHandler
from llmSHAP.attribution_methods.coalition_sampler import CounterfactualSampler
from llmSHAP.attribution_methods.shapley_attribution import ShapleyAttribution
from llmSHAP.generation import Generation
from llmSHAP.prompt_codec import PromptCodec

from services.ai_client import create_llm, score_file
from services.file_parser import ParsedFile


DEFAULT_MODEL = "gpt-4o-mini"
PROMPT_FEATURE_KEY = "__user_prompt__"


@dataclass(frozen=True)
class AnalysisConfig:
    """Runtime knobs accepted by the /analyze endpoint."""

    model: str = DEFAULT_MODEL
    max_exact_files: int = 4
    num_threads: int = 4


@dataclass(frozen=True)
class AnalysisFeature:
    """One llmSHAP feature: either the user prompt or one uploaded file."""

    key: str
    label: str
    kind: str
    content: str


class PromptAndFilesCodec(PromptCodec):
    """Build normal task prompts while llmSHAP samples prompt/file features.

    The model is asked to answer the user's task directly. Attribution remains
    outside the answer and is computed by llmSHAP from repeated sampled calls.
    """

    def build_prompt(self, data_handler: DataHandler, indexes: Any) -> list[dict[str, str]]:
        selected = data_handler.get_data(indexes, mask=False)
        user_prompt = selected.get(PROMPT_FEATURE_KEY, "").strip()
        files = {
            name: content
            for name, content in selected.items()
            if name != PROMPT_FEATURE_KEY
        }
        file_blocks = "\n\n".join(
            f"--- FILE: {name} ---\n{content}" for name, content in files.items()
        )
        if not file_blocks:
            file_blocks = "[No uploaded files included in this attribution sample.]"
        if not user_prompt:
            user_prompt = "[No user prompt included in this attribution sample.]"

        # These placeholder strings make missing sampled features visible to
        # the model without telling it to explain the attribution process.
        return [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. Follow the user prompt using the "
                    "available uploaded file context when it is relevant. Do not mention "
                    "llmSHAP, attribution, weights, or sampling unless the user asks."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"User prompt:\n{user_prompt}\n\n"
                    f"Files:\n{file_blocks}\n\n"
                    "Answer the user prompt directly."
                ),
            },
        ]

    def parse_generation(self, model_output: str) -> Generation:
        return Generation(output=model_output)


def analyze_files(
    files: list[ParsedFile],
    prompt: str,
    api_key: str | None = None,
    config: AnalysisConfig | None = None,
) -> dict[str, Any]:
    """Run the AI request and llmSHAP attribution for prompt + file inputs."""
    if not files:
        raise ValueError("Upload at least one file to analyze.")
    if not prompt.strip():
        raise ValueError("Prompt is required.")

    resolved_config = config or AnalysisConfig()
    exact_limit = max(1, min(resolved_config.max_exact_files, 6))
    num_threads = max(1, min(resolved_config.num_threads, 8))
    features = _build_features(files, prompt.strip())
    feature_data = {feature.key: feature.content for feature in features}

    data_handler = DataHandler(feature_data)
    prompt_codec = PromptAndFilesCodec()
    # Exact Shapley grows quickly with each extra feature. For larger uploads,
    # switch to llmSHAP's faster counterfactual sampler.
    sampler = None if len(features) <= exact_limit else CounterfactualSampler()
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
    ).attribution()

    # llmSHAP returns scores by feature key; the frontend needs stable labels
    # and kinds so it can show prompt-vs-file influence clearly.
    raw_scores = {
        feature.key: float(attribution.attribution.get(feature.key, {}).get("score", 0.0))
        for feature in features
    }
    weights = _normalize_scores(features, raw_scores)
    weights.sort(key=lambda item: item["weight"], reverse=True)
    most_important_input = weights[0]["label"] if weights else None
    most_important_file = next(
        (item["label"] for item in weights if item["kind"] == "file"),
        None,
    )
    prompt_weight = next(
        (item["weight"] for item in weights if item["kind"] == "prompt"),
        0.0,
    )

    return {
        "ai_output": attribution.output,
        "statistics": {
            "total_inputs_analyzed": len(features),
            "total_files_analyzed": len(files),
            "total_lines_analyzed": sum(file.line_count for file in files),
            "most_important_input": most_important_input,
            "most_important_file": most_important_file,
            "prompt_weight": prompt_weight,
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


def _build_features(files: list[ParsedFile], prompt: str) -> list[AnalysisFeature]:
    """Represent the prompt and every uploaded file as llmSHAP features."""
    return [
        AnalysisFeature(
            key=PROMPT_FEATURE_KEY,
            label="Prompt",
            kind="prompt",
            content=prompt,
        ),
        *[
            AnalysisFeature(
                key=file.name,
                label=file.name,
                kind="file",
                content=file.content,
            )
            for file in files
        ],
    ]


def _normalize_scores(features: list[AnalysisFeature], raw_scores: dict[str, float]) -> list[dict[str, float | str]]:
    """Convert signed attribution scores into display-friendly weights."""
    total = sum(abs(score) for score in raw_scores.values())
    if total > 0:
        return [
            {
                "key": feature.key,
                "label": feature.label,
                "file": feature.label,
                "kind": feature.kind,
                "weight": round(abs(raw_scores[feature.key]) / total, 6),
                "signed_score": round(raw_scores[feature.key], 6),
            }
            for feature in features
        ]

    fallback_scores = {
        feature.key: _fallback_feature_score(feature)
        for feature in features
    }
    fallback_total = sum(fallback_scores.values()) or 1.0
    return [
        {
            "key": feature.key,
            "label": feature.label,
            "file": feature.label,
            "kind": feature.kind,
            "weight": round(fallback_scores[feature.key] / fallback_total, 6),
            "signed_score": 0.0,
        }
        for feature in features
    ]


def _fallback_feature_score(feature: AnalysisFeature) -> float:
    """Fallback weights for the rare case where llmSHAP scores sum to zero."""
    if feature.kind == "prompt":
        word_count = len(feature.content.split())
        return max(1.0, min(word_count, 100) * 0.5)
    return score_file(feature.label, feature.content)
