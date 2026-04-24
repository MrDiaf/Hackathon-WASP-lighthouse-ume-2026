import { FileCode2, Trash2, Upload } from "lucide-react";

export function FileUpload({ files, onFilesChange }) {
  function handleSelect(event) {
    const selected = Array.from(event.target.files || []);
    onFilesChange([...files, ...selected]);
    // Reset the native input so selecting the same file again still fires.
    event.target.value = "";
  }

  function removeFile(indexToRemove) {
    onFilesChange(files.filter((_, index) => index !== indexToRemove));
  }

  return (
    <section className="panel">
      <div className="panelHeader">
        <h2>Files</h2>
        <label className="iconButton" title="Upload files">
          <Upload size={18} aria-hidden="true" />
          <input
            type="file"
            multiple
            accept=".py,.js,.jsx,.ts,.tsx,.txt,.md,.json,.yaml,.yml,.toml,.css,.html,.go,.rs,.rb,.java,.php,.sh,.sql,.ini,.cfg"
            onChange={handleSelect}
          />
        </label>
      </div>

      <div className="fileList" aria-live="polite">
        {files.length === 0 ? (
          <div className="emptyState">No files selected</div>
        ) : (
          files.map((file, index) => (
            <div className="fileRow" key={`${file.name}-${index}`}>
              <FileCode2 size={18} aria-hidden="true" />
              <div className="fileMeta">
                <span>{file.name}</span>
                <small>{formatBytes(file.size)}</small>
              </div>
              <button
                className="iconButton muted"
                type="button"
                title={`Remove ${file.name}`}
                onClick={() => removeFile(index)}
              >
                <Trash2 size={16} aria-hidden="true" />
              </button>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}
