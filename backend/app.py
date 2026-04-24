from __future__ import annotations

import os
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from services.file_parser import parse_uploads
from services.shap_analyzer import AnalysisConfig, DEFAULT_MODEL, analyze_files


app = FastAPI(title="Ghost Test Catcher API", version="0.1.0")

# Keep CORS configurable so Docker, local dev, and future hosted frontends can
# use the same application code.
allowed_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(
    prompt: Annotated[str, Form(...)],
    files: Annotated[list[UploadFile], File(...)],
    api_key: Annotated[str, Form()] = "",
    model: Annotated[str, Form()] = DEFAULT_MODEL,
    max_exact_files: Annotated[int, Form()] = 4,
    num_threads: Annotated[int, Form()] = 4,
) -> dict:
    """Analyze one prompt plus uploaded files and return output + weights."""
    try:
        parsed_files = await parse_uploads(files)
        return analyze_files(
            files=parsed_files,
            prompt=prompt,
            api_key=api_key,
            config=AnalysisConfig(
                model=model or DEFAULT_MODEL,
                max_exact_files=max_exact_files,
                num_threads=num_threads,
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
