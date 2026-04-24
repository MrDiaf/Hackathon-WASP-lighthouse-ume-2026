import { BarChart3, Braces, CheckCircle2, FileSearch } from "lucide-react";

export function ResultsView({ result, loading, error }) {
  if (loading) {
    return (
      <section className="resultsPane centered">
        <div className="loader" />
        <p>Analyzing coalitions</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="resultsPane centered">
        <div className="errorBadge">{error}</div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="resultsPane centered">
        <FileSearch size={34} aria-hidden="true" />
        <p>Results appear here</p>
      </section>
    );
  }

  const weights = result.weights || [];
  const statistics = result.statistics || {};

  return (
    <section className="resultsPane">
      <div className="resultHeader">
        <div>
          <h2>Results</h2>
          <p>{statistics.analysis_mode}</p>
        </div>
        <span className="statusPill">
          <CheckCircle2 size={16} aria-hidden="true" />
          {statistics.total_files_analyzed} files
        </span>
      </div>

      <div className="statsGrid">
        <Metric label="Top file" value={statistics.most_important_file || "-"} />
        <Metric label="Lines" value={statistics.total_lines_analyzed || 0} />
        <Metric label="Model" value={statistics.model || "-"} />
      </div>

      <div className="sectionHeader">
        <BarChart3 size={18} aria-hidden="true" />
        <h3>File weights</h3>
      </div>
      <div className="bars">
        {weights.map((item) => (
          <div className="barRow" key={item.file}>
            <div className="barLabel">
              <span>{item.file}</span>
              <strong>{Math.round(item.weight * 100)}%</strong>
            </div>
            <div className="barTrack">
              <div className="barFill" style={{ width: `${Math.max(4, item.weight * 100)}%` }} />
            </div>
          </div>
        ))}
      </div>

      <div className="sectionHeader">
        <FileSearch size={18} aria-hidden="true" />
        <h3>AI output</h3>
      </div>
      <pre className="aiOutput">{result.ai_output}</pre>

      <details className="rawJson">
        <summary>
          <Braces size={16} aria-hidden="true" />
          Raw JSON
        </summary>
        <pre>{JSON.stringify(result, null, 2)}</pre>
      </details>
    </section>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <small>{label}</small>
      <strong>{value}</strong>
    </div>
  );
}
