import { useCallback, useRef, useState } from 'react'

const ACCEPT = 'image/jpeg,image/png,image/webp,image/heic,image/heif'

function formatSize(bytes) {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  return `${Math.max(1, Math.round(bytes / 1024))} KB`
}

export default function Uploader({ file, previewUrl, onSelect, onClear, disabled }) {
  const [dragging, setDragging] = useState(false)
  const fileInput = useRef(null)
  const cameraInput = useRef(null)

  const handleFiles = useCallback(
    (list) => {
      const picked = list && list[0]
      if (picked) onSelect(picked)
    },
    [onSelect],
  )

  const onDrop = (event) => {
    event.preventDefault()
    setDragging(false)
    if (disabled) return
    handleFiles(event.dataTransfer.files)
  }

  const onPaste = (event) => {
    const item = [...(event.clipboardData?.items || [])].find((i) => i.type.startsWith('image/'))
    if (item) handleFiles([item.getAsFile()])
  }

  if (previewUrl) {
    return (
      <div className="preview">
        <img src={previewUrl} alt="Selected skin photo preview" />
        <div className="preview-bar">
          <span className="preview-name" title={file?.name}>
            {file?.name || 'photo'}
            {file ? ` · ${formatSize(file.size)}` : ''}
          </span>
          <button type="button" className="link-button" onClick={onClear} disabled={disabled}>
            Choose a different photo
          </button>
        </div>
      </div>
    )
  }

  return (
    <div
      className={`dropzone${dragging ? ' dragging' : ''}`}
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      onPaste={onPaste}
      tabIndex={0}
      role="button"
      aria-label="Upload a skin photo"
      onClick={() => fileInput.current?.click()}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          fileInput.current?.click()
        }
      }}
    >
      <div className="dropzone-icon" aria-hidden="true">
        📷
      </div>
      <p className="dropzone-title">Drop a photo, paste it, or click to browse</p>
      <p className="dropzone-hint">
        JPEG, PNG, or WebP up to 10 MB. Get close, fill the frame, use even light.
      </p>
      <button
        type="button"
        className="secondary"
        onClick={(e) => {
          e.stopPropagation()
          cameraInput.current?.click()
        }}
        disabled={disabled}
      >
        Use camera
      </button>

      <input
        ref={fileInput}
        type="file"
        accept={ACCEPT}
        hidden
        onChange={(e) => handleFiles(e.target.files)}
      />
      <input
        ref={cameraInput}
        type="file"
        accept="image/*"
        capture="environment"
        hidden
        onChange={(e) => handleFiles(e.target.files)}
      />
    </div>
  )
}
