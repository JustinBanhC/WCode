function confidenceLabel(value) {
  if (value >= 0.7) return 'High'
  if (value >= 0.4) return 'Moderate'
  return 'Low'
}

export default function FindingCard({ finding, rank }) {
  const pct = Math.round(finding.confidence * 100)
  const label = confidenceLabel(finding.confidence)

  return (
    <article className="finding">
      <header className="finding-head">
        <h3>
          <span className="rank">{rank}</span>
          {finding.condition}
        </h3>
        <span className={`confidence ${label.toLowerCase()}`}>
          {label} · {pct}%
        </span>
      </header>

      <div
        className="meter"
        role="meter"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Confidence for ${finding.condition}`}
      >
        <div className={`meter-fill ${label.toLowerCase()}`} style={{ width: `${pct}%` }} />
      </div>

      <p className="finding-summary">{finding.summary}</p>

      {finding.why_it_fits && (
        <p className="finding-detail">
          <strong>Why it fits this photo:</strong> {finding.why_it_fits}
        </p>
      )}
      {finding.typical_treatment && (
        <p className="finding-detail">
          <strong>Usually managed with:</strong> {finding.typical_treatment}
        </p>
      )}
    </article>
  )
}
