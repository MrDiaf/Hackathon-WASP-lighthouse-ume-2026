const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function analyzeFiles({ apiKey, files, prompt, model }) {
  const body = new FormData();
  body.append("api_key", apiKey);
  body.append("prompt", prompt);
  body.append("model", model || "gpt-4o-mini");
  files.forEach((file) => body.append("files", file));

  const response = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    body,
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || "Analysis failed.");
  }
  return payload;
}
