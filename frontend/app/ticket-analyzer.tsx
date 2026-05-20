"use client";

import { useState } from "react";

interface MatchedFile {
  file: string;
  name: string;
  kind: string;
  start_line: number;
  end_line: number;
}

interface AnalysisResult {
  ticket_description: string;
  root_cause: string;
  proposed_diff: string;
  matched_files: MatchedFile[];
}

function DiffBlock({ diff }: { diff: string }) {
  const raw = diff.replace(/^```diff\n?/, "").replace(/\n?```$/, "");

  return (
    <pre className="text-sm font-mono leading-relaxed overflow-x-auto">
      {raw.split("\n").map((line, i) => {
        let cls = "";
        if (line.startsWith("+")) cls = "diff-add";
        else if (line.startsWith("-")) cls = "diff-remove";
        else if (line.startsWith("@@") || line.startsWith("diff")) cls = "diff-header";

        return (
          <div key={i} className={cls}>
            {line}
          </div>
        );
      })}
    </pre>
  );
}

const SAMPLE_TICKETS = [
  "TypeError when parsing date fields in the CSV import handler — traceback points to bulk_upload.py line 42",
  "NoneType error in user authentication middleware when session cookie is missing",
  "IndexError in report generator when query returns empty result set from the analytics module",
];

export function TicketAnalyzer() {
  const [description, setDescription] = useState("");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!description.trim()) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const res = await fetch("/api/analyze-ticket", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticket_description: description }),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.error || data?.detail || `Request failed (${res.status})`);
      }

      setResult(await res.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      {/* Input Section */}
      <section>
        <h2 className="text-xl font-semibold mb-1">Analyze a Trac Ticket</h2>
        <p className="text-sm text-muted mb-4">
          Paste a bug report description and WCode will locate the relevant code
          and generate a root cause analysis with a proposed fix.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Paste your Trac ticket description here..."
            rows={5}
            className="w-full rounded-lg border border-card-border bg-card px-4 py-3 text-sm
                       placeholder:text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent
                       resize-y font-mono"
          />

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={loading || !description.trim()}
              className="px-5 py-2.5 rounded-lg bg-accent hover:bg-accent-light text-white
                         text-sm font-medium transition-colors disabled:opacity-40
                         disabled:cursor-not-allowed"
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Analyzing...
                </span>
              ) : (
                "Analyze Ticket"
              )}
            </button>

            {!description && (
              <span className="text-xs text-muted">
                or try a{" "}
                <button
                  type="button"
                  onClick={() =>
                    setDescription(
                      SAMPLE_TICKETS[Math.floor(Math.random() * SAMPLE_TICKETS.length)]
                    )
                  }
                  className="text-accent-light hover:underline"
                >
                  sample ticket
                </button>
              </span>
            )}
          </div>
        </form>
      </section>

      {/* Error */}
      {error && (
        <div className="rounded-lg border border-error/30 bg-error/5 px-4 py-3 text-sm text-error">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <section className="space-y-6">
          {/* Matched files */}
          <div>
            <h3 className="text-sm font-semibold text-muted uppercase tracking-wider mb-3">
              Matched Code Locations
            </h3>
            <div className="grid gap-2 sm:grid-cols-3">
              {result.matched_files.map((f, i) => (
                <div
                  key={i}
                  className="rounded-lg border border-card-border bg-card px-4 py-3"
                >
                  <p className="text-sm font-mono truncate">{f.file}</p>
                  <p className="text-xs text-muted mt-1">
                    <span className="inline-block rounded bg-accent/20 text-accent-light px-1.5 py-0.5 mr-1">
                      {f.kind}
                    </span>
                    {f.name}{" "}
                    <span className="text-muted/60">
                      L{f.start_line}–{f.end_line}
                    </span>
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Root cause */}
          <div>
            <h3 className="text-sm font-semibold text-muted uppercase tracking-wider mb-3">
              Root Cause Analysis
            </h3>
            <div className="rounded-lg border border-card-border bg-card px-5 py-4 text-sm leading-relaxed whitespace-pre-wrap">
              {result.root_cause}
            </div>
          </div>

          {/* Proposed diff */}
          <div>
            <h3 className="text-sm font-semibold text-muted uppercase tracking-wider mb-3">
              Proposed Fix
            </h3>
            <div className="rounded-lg border border-card-border bg-card px-5 py-4 overflow-x-auto">
              <DiffBlock diff={result.proposed_diff} />
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
