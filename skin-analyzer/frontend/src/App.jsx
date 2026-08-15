import { useEffect, useRef, useState } from 'react'
import Uploader from './components/Uploader.jsx'
import Results from './components/Results.jsx'
import { analyzeImage, fetchHealth } from './api.js'

const MAX_BYTES = 10 * 1024 * 1024

export default function App() {
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [note, setNote] = useState('')
  const [status, setStatus] = useState('idle') // idle | loading | done | error
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [health, setHealth] = useState(null)
  const abortRef = useRef(null)

  useEffect(() => {
    const controller = new AbortController()
    fetchHealth(controller.signal)
      .then(setHealth)
      .catch(() => setHealth({ status: 'down' }))
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!file) {
      setPreviewUrl('')
      return undefined
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const selectFile = (picked) => {
    if (picked.size > MAX_BYTES) {
      setError('That image is over 10 MB. Try a smaller photo.')
      setStatus('error')
      return
    }
    setFile(picked)
    setResult(null)
    setError('')
    setStatus('idle')
  }

  const reset = () => {
    abortRef.current?.abort()
    setFile(null)
    setResult(null)
    setError('')
    setNote('')
    setStatus('idle')
  }

  const submit = async (event) => {
    event.preventDefault()
    if (!file || status === 'loading') return

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setStatus('loading')
    setError('')
    setResult(null)

    try {
      const data = await analyzeImage(file, note, controller.signal)
      setResult(data)
      setStatus('done')
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message)
      setStatus('error')
    }
  }

  const backendDown = health && health.status === 'down'
  const keyMissing = health && health.status === 'ok' && !health.gemini_key_configured

  return (
    <div className="app">
      <header className="masthead">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            🔬
          </span>
          <div>
            <h1>SkinCheck</h1>
            <p>Photo in, plain-language read out. A triage aid, never a diagnosis.</p>
          </div>
        </div>
      </header>

      {backendDown && (
        <div className="callout danger">
          Can't reach the API. Start the Flask server on port 5001 and reload.
        </div>
      )}
      {keyMissing && (
        <div className="callout warn">
          The API is running but <code>GEMINI_API_KEY</code> is not set, so analysis will fail.
        </div>
      )}

      <div className="callout info disclaimer">
        <strong>Read this first.</strong> This tool uses an AI model to describe what a photo looks
        like. It cannot diagnose you, it can be wrong, and it cannot rule anything out — including
        skin cancer. If something is changing, bleeding, painful, spreading, or you feel unwell, see
        a clinician rather than a web page.
      </div>

      <form className="card" onSubmit={submit}>
        <Uploader
          file={file}
          previewUrl={previewUrl}
          onSelect={selectFile}
          onClear={reset}
          disabled={status === 'loading'}
        />

        <label className="field">
          <span>Anything you'd add? (optional)</span>
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={500}
            rows={3}
            placeholder="e.g. itchy for two weeks, appeared after a hike, no new products"
          />
        </label>

        <div className="actions">
          <button type="submit" className="primary" disabled={!file || status === 'loading'}>
            {status === 'loading' ? 'Analyzing…' : 'Analyze photo'}
          </button>
          {(file || result) && (
            <button type="button" className="secondary" onClick={reset}>
              Start over
            </button>
          )}
        </div>

        {status === 'loading' && (
          <div className="progress" role="status">
            <div className="progress-bar" />
            <span>Sending the photo to Gemini…</span>
          </div>
        )}

        {status === 'error' && error && <div className="callout danger">{error}</div>}
      </form>

      {status === 'done' && result && <Results result={result} />}

      <footer className="footer">
        <p>{result?.disclaimer || 'Not medical advice. No images are stored on the server.'}</p>
      </footer>
    </div>
  )
}
