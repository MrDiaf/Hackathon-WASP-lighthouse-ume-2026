# Ghost Test Catcher

A project for analyzing which tests or test-related files have the largest impact on a system by using an AI-assisted workflow together with **llmSHAP**.

---

## 1. Basics

The project should be built with a simple and maintainable setup.

### Required
- React
- Python
- Docker
- `README.md`
- Basic documentation for setup and usage

### Optional

- Makefile for common commands

Example optional commands:

```bash
make install
make run
make test
make docker-build
make docker-run
```

---

## 2. Context and Preparation

Before implementation, the following should be done:

- Read the documentation for the selected llmSHAP tool.
- Check whether the repository provides a minimal working example, also called an MWE.
- Run the MWE locally to understand:
  - Required inputs
  - Expected outputs
  - How file analysis is performed
  - How weighting/statistics are generated
- Use the repository as the foundation for the analysis logic.

---

## 3. Objective

The objective of **Ghost Test Catcher** is to identify which tests, files, or code sections have the greatest influence on the behavior of the system.

The system should allow a user to:

1. Upload files.
2. Provide an AI prompt or instruction.
3. Send the uploaded files and prompt to the backend.
4. Use llmSHAP to analyze the importance or weight of the files.
5. Display statistics and AI-generated output in the frontend.

---

## 4. Main Use Case

The user provides:

1. Instructions for the AI.
2. Context files from the project.
3. A prompt describing what should be analyzed.

The system returns:

1. A distribution or weighting from llmSHAP.
2. Statistics showing which tests or files have the highest impact.
3. AI-generated output based on the prompt and provided files.

---

## 5. Example Workflow

```text
User uploads files
        |
        v
User writes prompt
        |
        v
Frontend sends files + prompt + API key to backend
        |
        v
Backend sends prompt and file context to AI
        |
        v
Backend runs llmSHAP analysis
        |
        v
Backend returns:
    - File weights
    - Statistics
    - AI response
        |
        v
Frontend displays results
```

---

## 6. Frontend Requirements

The frontend should be built with **React**.

### Inputs

The frontend should include:

- API key input field
- File upload component
- Display area for uploaded files
- Prompt input field
- Submit/analyze button

### Outputs

The frontend should display:

- Statistics based on weighted file usage
- File or test importance scores
- Output from the AI prompt
- Optional visualizations, such as:
  - Bar chart of file weights
  - Ranked list of most important files
  - Raw JSON output for debugging

---

## 7. Backend Requirements

The backend should receive the following from the frontend:

- API key
- Uploaded files
- Prompt
- Optional configuration for the analysis

The backend should:

1. Validate uploaded files.
2. Extract readable text from files.
3. Combine the prompt with file context.
4. Send the prepared input to the AI model.
5. Use llmSHAP to analyze weighted usage.
6. Return structured output to the frontend.

---

## 8. Backend Output Format

The backend should return a structured response.

Example:

```json
{
  "ai_output": "The most important test appears to be test_auth.py because...",
  "statistics": {
    "total_files_analyzed": 4,
    "most_important_file": "test_auth.py"
  },
  "weights": [
    {
      "file": "test_auth.py",
      "weight": 0.42
    },
    {
      "file": "test_database.py",
      "weight": 0.31
    },
    {
      "file": "test_api.py",
      "weight": 0.18
    },
    {
      "file": "utils.py",
      "weight": 0.09
    }
  ]
}
```

---

## 9. Suggested Project Structure

```text
ghost-test-catcher/
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── services/
│   │   ├── ai_client.py
│   │   ├── file_parser.py
│   │   └── shap_analyzer.py
│   └── tests/
│
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── FileUpload.jsx
│   │   │   ├── PromptInput.jsx
│   │   │   └── ResultsView.jsx
│   │   └── api/
│   │       └── backend.js
│
├── docker-compose.yml
├── Dockerfile
├── Makefile
└── README.md
```

---

## 10. API Design

### `POST /analyze`

Analyzes uploaded files using the given prompt.

#### Request

The request should contain:

- API key
- Prompt
- Uploaded files

Possible request type:

```text
multipart/form-data
```

#### Response

```json
{
  "ai_output": "...",
  "statistics": {},
  "weights": []
}
```

---

## 11. Possible Minimum Working Example

A small first version could do the following:

1. Upload one or more `.py` files.
2. Write a prompt.
3. Send files and prompt to the backend.
4. Return a fake/static weight distribution.
5. Display the result in React.

After that works, replace the fake distribution with real llmSHAP output.

---

## 12. Development Roadmap

### Step 1: Research

- Read llmSHAP documentation.
- Run the provided example.
- Identify what input format the tool expects.

### Step 2: Backend Prototype

- Create Python backend.
- Add one `/analyze` endpoint.
- Accept uploaded files and prompt.
- Return mock statistics.

### Step 3: Frontend Prototype

- Create React frontend.
- Add API key input.
- Add file upload.
- Add prompt field.
- Display backend response.

### Step 4: Connect Real Analysis

- Connect backend to llmSHAP.
- Generate real file weights.
- Return statistics to frontend.

### Step 5: Improve Output

- Add charts.
- Add ranked impact list.
- Add raw output/debug view.
- Improve error messages.

