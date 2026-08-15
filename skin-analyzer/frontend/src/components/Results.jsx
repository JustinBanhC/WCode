import FindingCard from './FindingCard.jsx'

const URGENCY = {
  self_care: { label: 'Self-care is reasonable', tone: 'ok' },
  routine: { label: 'Book a routine appointment', tone: 'ok' },
  soon: { label: 'See a clinician soon', tone: 'warn' },
  urgent: { label: 'Seek care urgently', tone: 'danger' },
}

const SEVERITY_TONE = {
  minimal: 'ok',
  mild: 'ok',
  moderate: 'warn',
  severe: 'danger',
  unclear: 'muted',
}

function List({ title, items }) {
  if (!items || items.length === 0) return null
  return (
    <section className="panel">
      <h2>{title}</h2>
      <ul className="bullets">
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </section>
  )
}

export default function Results({ result }) {
  const urgency = URGENCY[result.urgency?.level] || { label: 'Reviewed', tone: 'muted' }
  const severityTone = SEVERITY_TONE[result.severity] || 'muted'
  const quality = result.image_quality || {}

  return (
    <div className="results">
      <div className="badges">
        <span className={`badge ${urgency.tone}`}>{urgency.label}</span>
        <span className={`badge ${severityTone}`}>Severity: {result.severity}</span>
        <span className={`badge muted quality-${quality.rating}`}>
          Photo quality: {quality.rating || 'unknown'}
        </span>
      </div>

      {result.urgency?.rationale && <p className="rationale">{result.urgency.rationale}</p>}

      {result.is_skin_image === false && (
        <div className="callout warn">
          This does not look like a photo of skin, so treat anything below as unreliable.
        </div>
      )}

      {quality.rating === 'poor' && quality.notes && (
        <div className="callout warn">
          <strong>Retake suggested.</strong> {quality.notes}
        </div>
      )}

      {result.red_flags?.length > 0 && (
        <div className="callout danger">
          <strong>Features worth showing a clinician promptly:</strong>
          <ul className="bullets">
            {result.red_flags.map((flag, i) => (
              <li key={i}>{flag}</li>
            ))}
          </ul>
        </div>
      )}

      <section className="panel">
        <h2>Possible matches</h2>
        {result.findings?.length ? (
          <div className="findings">
            {result.findings.map((finding, i) => (
              <FindingCard key={finding.condition + i} finding={finding} rank={i + 1} />
            ))}
          </div>
        ) : (
          <p className="empty">
            No conditions could be identified from this photo. A closer, better-lit shot may help.
          </p>
        )}
      </section>

      <List title="What the photo shows" items={result.observations} />
      <List title="Reasonable steps meanwhile" items={result.self_care} />
      <List title="Ask your clinician" items={result.questions_for_clinician} />

      <p className="meta">
        {result.model} · {result.elapsed_ms} ms · request {result.request_id}
      </p>
    </div>
  )
}
