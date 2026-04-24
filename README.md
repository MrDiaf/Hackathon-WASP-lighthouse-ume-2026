# Ghost Test Catcher

Ghost Test Catcher is a Docker-first React + Python prototype for finding which uploaded prompts, tests, or code files have the largest effect on the model output. The backend uses the local `llmSHAP` checkout as the analysis foundation: the prompt and each uploaded file become `DataHandler` features, and `ShapleyAttribution` estimates input importance from model outputs.

## What Is Included

- React/Vite frontend with API key, model, prompt, file upload, ranked weights, chart, AI output, and raw JSON.
- FastAPI backend with `POST /analyze` multipart upload support.
- llmSHAP integration using `DataHandler`, a prompt/files codec, and `ShapleyAttribution`.
- Prompt influence is measured alongside file influence, so unrelated prompts can dominate the attribution.
- Local heuristic model fallback when no API key is supplied, so the app and tests work offline.
- Docker, `docker-compose`, Makefile helpers, and backend tests.

## llmSHAP Notes

The local `llmSHAP` README and tutorial show four moving parts:

- `DataHandler`: stores features. Dict input is the useful mode here because filenames can be feature keys.
- `PromptCodec`: builds prompts for each coalition and parses model output.
- `LLMInterface`: supplies the model backend.
- `ShapleyAttribution`: runs the coalition analysis and returns `output` plus an attribution map.

For small uploads the backend uses exact Shapley enumeration. For larger uploads it switches to llmSHAP's counterfactual sampler to avoid an expensive number of LLM calls. The AI output itself is just the answer to the user prompt with the uploaded files; llmSHAP only provides the statistics and weights around that output.

## Run With Docker

```bash
make docker-build
make docker-run
```

Open:

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/health

Stop:

```bash
make docker-stop
```

If frontend dependencies change and Docker still uses an old `node_modules` volume:

```bash
make docker-refresh
```

If you started the fallback local dev servers outside Docker, stop those with:

```bash
make local-stop
```

## Usage

1. Open the frontend.
2. Add an API key for live OpenAI-backed analysis, or leave it blank for local heuristic analysis.
3. Upload one or more text/code files.
4. Write the analysis prompt.
5. Run the analysis and review prompt/file weights, statistics, AI output, and raw JSON.

Supported files include `.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.md`, `.txt`, `.json`, `.yaml`, `.yml`, `.toml`, `.css`, `.html`, `.go`, `.rs`, `.rb`, `.java`, `.php`, `.sh`, `.sql`, `.ini`, and `.cfg`.

## API

`POST /analyze`

Request type: `multipart/form-data`

Fields:

- `api_key`: optional. Blank uses the local heuristic model.
- `prompt`: required.
- `model`: optional, defaults to `gpt-4o-mini`.
- `files`: one or more uploaded files.

Example response:

```json
{
  "ai_output": "...",
  "statistics": {
    "total_inputs_analyzed": 3,
    "total_files_analyzed": 2,
    "most_important_input": "Prompt",
    "most_important_file": "test_auth.py",
    "prompt_weight": 0.41,
    "analysis_mode": "exact_shapley"
  },
  "weights": [
    { "label": "Prompt", "kind": "prompt", "weight": 0.41, "signed_score": 0.22 },
    { "label": "test_auth.py", "kind": "file", "weight": 0.37, "signed_score": 0.2 },
    { "label": "utils.py", "kind": "file", "weight": 0.22, "signed_score": 0.12 }
  ]
}
```

## Tests

```bash
make backend-test
```

The tests exercise the backend without an API key, using the deterministic local model.
