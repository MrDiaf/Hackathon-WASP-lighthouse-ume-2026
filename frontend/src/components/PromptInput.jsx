import { KeyRound, Sparkles } from "lucide-react";

export function PromptInput({ apiKey, model, prompt, onApiKeyChange, onModelChange, onPromptChange }) {
  return (
    <section className="panel">
      <div className="fieldGroup">
        <label htmlFor="api-key">
          <KeyRound size={16} aria-hidden="true" />
          API key
        </label>
        <input
          id="api-key"
          type="password"
          value={apiKey}
          onChange={(event) => onApiKeyChange(event.target.value)}
          placeholder="Optional for local heuristic"
          autoComplete="off"
        />
      </div>

      <div className="fieldGroup">
        <label htmlFor="model">
          <Sparkles size={16} aria-hidden="true" />
          Model
        </label>
        <input
          id="model"
          type="text"
          value={model}
          onChange={(event) => onModelChange(event.target.value)}
        />
      </div>

      <div className="fieldGroup">
        <label htmlFor="prompt">Prompt</label>
        <textarea
          id="prompt"
          value={prompt}
          onChange={(event) => onPromptChange(event.target.value)}
          rows={8}
          placeholder="Find the tests or files with the highest impact on authentication behavior."
        />
      </div>
    </section>
  );
}
