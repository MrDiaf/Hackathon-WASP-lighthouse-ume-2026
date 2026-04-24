import { useMemo, useState } from "react";
import { Ghost, Play } from "lucide-react";

import { analyzeFiles } from "./api/backend";
import { FileUpload } from "./components/FileUpload";
import { PromptInput } from "./components/PromptInput";
import { ResultsView } from "./components/ResultsView";

const DEFAULT_PROMPT =
  "Identify which tests or files have the largest impact on system behavior. Rank the evidence and explain the top file.";

export default function App() {
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("gpt-4o-mini");
  const [files, setFiles] = useState([]);
  const [prompt, setPrompt] = useState(DEFAULT_PROMPT);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const canAnalyze = useMemo(() => files.length > 0 && prompt.trim().length > 0 && !loading, [files, prompt, loading]);

  async function handleAnalyze(event) {
    event.preventDefault();
    if (!canAnalyze) return;
    setLoading(true);
    setError("");
    try {
      // The backend returns both the normal AI answer and the llmSHAP metadata
      // that explains which inputs influenced that answer.
      const payload = await analyzeFiles({ apiKey, files, prompt, model });
      setResult(payload);
    } catch (analysisError) {
      setError(analysisError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="appShell">
      <form className="workspace" onSubmit={handleAnalyze}>
        <aside className="controlPane">
          <header className="appHeader">
            <div className="brandMark">
              <Ghost size={24} aria-hidden="true" />
            </div>
            <div>
              <h1>Ghost Test Catcher</h1>
              <p>llmSHAP file impact analysis</p>
            </div>
          </header>

          <PromptInput
            apiKey={apiKey}
            model={model}
            prompt={prompt}
            onApiKeyChange={setApiKey}
            onModelChange={setModel}
            onPromptChange={setPrompt}
          />
          <FileUpload files={files} onFilesChange={setFiles} />

          <button className="primaryButton" type="submit" disabled={!canAnalyze}>
            <Play size={18} aria-hidden="true" />
            Analyze
          </button>
        </aside>

        <ResultsView result={result} loading={loading} error={error} />
      </form>
    </main>
  );
}
