// The conversation and the box you type in.

import { useEffect, useRef, useState } from 'react'

export default function Chat({ messages, busy, locked, onSend }) {
  const [draft, setDraft] = useState('')
  const end = useRef(null)

  // Keep the newest message in view.
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' })
  }, [messages, busy])

  function handleSubmit(event) {
    event.preventDefault() // stop the browser reloading the page
    const text = draft.trim()
    if (!text || busy || locked) return
    onSend(text)
    setDraft('')
  }

  return (
    <section aria-label="Conversation">
      <div className="chat" role="log" aria-live="polite">
        {messages.length === 0 && <p className="hint">Say hello to your agent.</p>}
        {messages.map((message, index) => (
          <p key={index} className={`bubble ${message.role}`}>
            <span className="who">
              {message.role === 'user' ? 'You' : message.role === 'assistant' ? 'Agent' : 'Note'}
            </span>
            {message.text}
          </p>
        ))}
        {/* DESIGN: what should people see while they wait? */}
        {busy && <p className="hint">Working…</p>}
        <span ref={end} />
      </div>

      <form className="row" onSubmit={handleSubmit}>
        <label className="grow">
          <span className="visually-hidden">Your message</span>
          <input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder={locked ? 'Answer the request below first' : 'Type a message'}
            disabled={busy || locked}
            maxLength={8000}
          />
        </label>
        <button type="submit" disabled={busy || locked || !draft.trim()}>
          Send
        </button>
      </form>
    </section>
  )
}
