// A learning and debugging aid: shows the messages that would be sent to the
// model on the next call. Use it to check that your instructions, the uploaded
// CV and the conversation so far are what you think they are. (The model is
// also sent the description of every tool, which is not shown here.)
//
// DESIGN: this is for you, not for your users. Remove it, or hide it behind a
// setting, before your user study.

import { useEffect, useState } from 'react'
import { getModelView } from '../api.js'

export default function ModelView({ sessionId, refreshKey }) {
  const [open, setOpen] = useState(false)
  const [sent, setSent] = useState(null)
  const [error, setError] = useState('')

  // Fetch again whenever the panel is open and something new has happened.
  useEffect(() => {
    if (!open || !sessionId) {
      setSent(null)
      return
    }
    let cancelled = false
    getModelView(sessionId)
      .then((result) => {
        if (!cancelled) {
          setSent(result.messages)
          setError('')
        }
      })
      .catch((problem) => {
        if (!cancelled) setError(problem.message)
      })
    return () => {
      cancelled = true
    }
  }, [open, sessionId, refreshKey])

  return (
    <section aria-label="What the model sees">
      <h2>What the model sees</h2>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? 'Hide' : 'Show'}
      </button>
      {open && !sessionId && <p className="hint">Send a message first.</p>}
      {open && error && <p className="error">{error}</p>}
      {open && sent && (
        <ol className="modelview">
          {sent.map((message, index) => (
            <li key={index}>
              <strong>{message.role}</strong>
              <pre>
                {message.content ||
                  (message.tool_calls
                    ? `asks for: ${message.tool_calls.map((call) => `${call.function.name} ${call.function.arguments}`).join(', ')}`
                    : '')}
              </pre>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
