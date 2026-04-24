# Ghost Test Catcher

Ghost Test Catcher is a Docker-first React + Python prototype for finding which uploaded tests or code files have the largest behavioral impact. The backend uses the local `llmSHAP` checkout as the analysis foundation: each uploaded file becomes one `DataHandler` feature, and `ShapleyAttribution` estimates file importance from model outputs.

## What Is Included

- React/Vite frontend with API key, model, prompt, file upload, ranked weights, chart, AI output, and raw JSON.
- FastAPI backend with `POST /analyze` multipart upload support.
- llmSHAP integration using `DataHandler`, a custom file prompt codec, and `ShapleyAttribution`.
- Local heuristic model fallback when no API key is supplied, so the app and tests work offline.
- Docker, `docker-compose`, Makefile helpers, and backend tests.

## llmSHAP Notes

The local `llmSHAP` README and tutorial show four moving parts:

- `DataHandler`: stores features. Dict input is the useful mode here because filenames can be feature keys.
- `PromptCodec`: builds prompts for each coalition and parses model output.
- `LLMInterface`: supplies the model backend.
- `ShapleyAttribution`: runs the coalition analysis and returns `output` plus an attribution map.

For small uploads the backend uses exact Shapley enumeration. For larger uploads it switches to llmSHAP's counterfactual sampler to avoid an expensive number of LLM calls.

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

If you started the fallback local dev servers outside Docker, stop those with:

```bash
make local-stop
```

## Usage

1. Open the frontend.
2. Add an API key for live OpenAI-backed analysis, or leave it blank for local heuristic analysis.
3. Upload one or more text/code files.
4. Write the analysis prompt.
5. Run the analysis and review weights, statistics, AI output, and raw JSON.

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
    "total_files_analyzed": 2,
    "most_important_file": "test_auth.py",
    "analysis_mode": "exact_shapley"
  },
  "weights": [
    { "file": "test_auth.py", "weight": 0.72, "signed_score": 0.33 },
    { "file": "utils.py", "weight": 0.28, "signed_score": 0.13 }
  ]
}
```

## Tests

```bash
make backend-test
```

The tests exercise the backend without an API key, using the deterministic local model.
