# Ghost Test Catcher Wiki

This document explains how the whole system works: what each part owns, how data moves through the app, and how llmSHAP is used as an analyzer around the AI output.

## Project Goal

Ghost Test Catcher lets a user upload project files, write a prompt, and receive two things:

1. The AI answer to the prompt using the uploaded files as context.
2. llmSHAP statistics showing how strongly each input affected that answer.

The important design rule is:

> llmSHAP should analyze the output, not change what the user asked the model to produce.

That means the user-facing AI output should be a normal answer to the prompt. The weights and statistics are separate metadata explaining which input features mattered.

## System Overview

```text
React frontend
    |
    | multipart/form-data
    v
FastAPI backend
    |
    | validate and parse files
    v
Analysis service
    |
    | prompt + files as llmSHAP features
    v
llmSHAP ShapleyAttribution
    |
    | repeated sampled model calls
    v
AI/local model backend
    |
    | output + attribution scores
    v
Frontend results view
```

## Main Runtime Components

### Frontend

The frontend lives in `frontend/` and is built with React and Vite.

- `frontend/src/App.jsx`: top-level state and form submission.
- `frontend/src/api/backend.js`: sends `multipart/form-data` requests to the backend.
- `frontend/src/components/FileUpload.jsx`: handles selecting and listing files.
- `frontend/src/components/PromptInput.jsx`: handles API key, model, and prompt input.
- `frontend/src/components/ResultsView.jsx`: displays statistics, input weights, rendered Markdown AI output, and raw JSON.
- `frontend/src/styles.css`: visual styling for the app.

The frontend does not run llmSHAP. It only collects inputs and displays the structured backend response.

### Backend

The backend lives in `backend/` and is built with FastAPI.

- `backend/app.py`: FastAPI app, CORS, `/health`, and `/analyze`.
- `backend/services/file_parser.py`: upload validation, filename cleanup, duplicate filename handling, UTF-8 text extraction.
- `backend/services/ai_client.py`: OpenAI-backed LLM interface and local heuristic fallback.
- `backend/services/shap_analyzer.py`: builds llmSHAP features, runs attribution, normalizes weights, and creates the API response.
- `backend/tests/test_analyze.py`: backend behavior tests.

## Request Flow

1. The user enters a prompt and optionally an API key.
2. The user uploads one or more supported text/code files.
3. The frontend sends a `POST /analyze` request as `multipart/form-data`.
4. `backend/app.py` receives `prompt`, `api_key`, `model`, and `files`.
5. `file_parser.py` validates uploaded files:
   - at least one file
   - at most 12 files
   - allowed extension
   - non-empty
   - 512 KB or smaller
   - readable text, not binary
6. `shap_analyzer.py` creates analysis features:
   - one feature for the prompt
   - one feature for each uploaded file
7. llmSHAP runs repeated model calls with different feature coalitions.
8. The final full-context model output becomes `ai_output`.
9. llmSHAP attribution scores are normalized into `weights`.
10. The frontend displays the AI output and attribution statistics.

## llmSHAP Integration

The integration is in `backend/services/shap_analyzer.py`.

The backend uses:

- `DataHandler`: receives a dictionary of input features.
- `PromptCodec`: turns selected feature coalitions into normal model prompts.
- `ShapleyAttribution`: computes attribution scores.
- `CounterfactualSampler`: used for larger inputs to reduce model calls.

### Feature Model

Each analysis request becomes a feature dictionary like this:

```python
{
    "__user_prompt__": "Make a recipe for pancakes.",
    "calculator.py": "...file contents...",
    "todo_list.py": "...file contents..."
}
```

The prompt feature is labeled as `Prompt` in the response. File features keep their filenames.

### Why The Prompt Is A Feature

The prompt can dominate the output. For example, if the user uploads Python files but asks for a pancake recipe, the model may ignore the files. In that case the `Prompt` weight should be high and file weights should be low.

This is intentional. It shows whether the model used the uploaded files or mostly followed the prompt.

### Output Separation

`PromptAndFilesCodec` builds a normal user prompt:

```text
User prompt:
<the user's prompt>

Files:
--- FILE: example.py ---
<file contents>

Answer the user prompt directly.
```

It does not ask the model to produce attribution analysis. Attribution is calculated by llmSHAP around the model outputs.

## AI Backends

### OpenAI Mode

If `api_key` is supplied, `OpenAIAPIKeyLLM` sends requests to the OpenAI Responses API using the selected model.

The API key is sent from frontend to backend as a form field. It is not stored by this app.

### Local Heuristic Mode

If `api_key` is blank, `LocalHeuristicLLM` is used.

This mode exists so the app and tests can run without paid API calls. It is deterministic and useful for development, but it is not a replacement for real LLM behavior.

## Analysis Modes

The backend chooses between two llmSHAP modes:

- `exact_shapley`: used when the number of inputs is small enough.
- `counterfactual_fast`: used when there are more inputs than the configured exact limit.

The default exact limit is 4 inputs. Since the prompt counts as one input, that means prompt plus up to 3 files use exact enumeration by default.

## API Reference

### `GET /health`

Returns:

```json
{
  "status": "ok"
}
```

### `POST /analyze`

Request type: `multipart/form-data`

Fields:

- `prompt`: required string.
- `files`: one or more uploaded text/code files.
- `api_key`: optional string. Blank means local heuristic mode.
- `model`: optional string, defaults to `gpt-4o-mini`.
- `max_exact_files`: optional integer, defaults to `4`.
- `num_threads`: optional integer, defaults to `4`.

Response shape:

```json
{
  "ai_output": "...",
  "statistics": {
    "total_inputs_analyzed": 3,
    "total_files_analyzed": 2,
    "total_lines_analyzed": 42,
    "most_important_input": "Prompt",
    "most_important_file": "test_auth.py",
    "prompt_weight": 0.66,
    "analysis_mode": "exact_shapley",
    "model": "gpt-4o-mini",
    "used_api_key": true,
    "grand_coalition_value": 1.0,
    "empty_baseline_value": 0.12
  },
  "weights": [
    {
      "key": "__user_prompt__",
      "label": "Prompt",
      "file": "Prompt",
      "kind": "prompt",
      "weight": 0.66,
      "signed_score": 0.31
    }
  ],
  "files": [],
  "raw_attribution": {}
}
```

## Docker Workflow

Build:

```bash
make docker-build
```

Run:

```bash
make docker-run
```

Stop:

```bash
make docker-stop
```

Refresh stale containers or old `node_modules` volumes:

```bash
make docker-refresh
```

The refresh command is useful after frontend dependency changes.

## Testing

Run backend tests through Docker:

```bash
make backend-test
```

The tests cover:

- successful analysis without an API key
- prompt attribution when the prompt ignores files
- unsupported file rejection
- prompt validation

## Troubleshooting

### Frontend Cannot Resolve A New Dependency

Run:

```bash
make docker-refresh
```

The frontend service uses a Docker volume for `/app/node_modules`. If dependencies change, the old volume can hide newly installed packages.

### Port 8000 Or 5173 Is Already In Use

Run:

```bash
make docker-stop
```

If local fallback dev servers were started outside Docker, run:

```bash
make local-stop
```

### Docker Mentions Orphan Containers

The Makefile uses `--remove-orphans` for normal run/stop commands. If the warning remains, run:

```bash
make docker-refresh
```

