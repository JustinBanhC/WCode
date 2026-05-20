import { TicketAnalyzer } from "./ticket-analyzer";

export default function Home() {
  return (
    <main className="flex-1 flex flex-col">
      <header className="border-b border-card-border px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-accent flex items-center justify-center text-sm font-bold">
            W
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-tight">WCode</h1>
            <p className="text-xs text-muted">
              SVN &middot; Trac &middot; RAG Analyzer
            </p>
          </div>
        </div>
      </header>

      <div className="flex-1 max-w-5xl mx-auto w-full px-6 py-8">
        <TicketAnalyzer />
      </div>
    </main>
  );
}
