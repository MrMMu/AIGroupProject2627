// Shown when the agent wants to do something that needs a yes or a no first.
//
// "request" looks like this:  { tool: "save_note", arguments: { text: "..." } }
//
// DESIGN: this box shows the raw tool name and arguments, which suits a developer.
// Your users need something better. What is about to happen, in their words?
// What will change? Can it be undone? Your week 5 design work answers these.

import { useEffect, useRef } from 'react'

export default function Approval({ request, busy, onDecide }) {
  const box = useRef(null)

  // Move the keyboard to this box when it appears, so that someone who cannot see
  // the screen is told about it, and Tab then goes to the two buttons. The box
  // itself takes the focus, not a button: a stray press of Enter must not approve.
  useEffect(() => {
    box.current?.focus()
  }, [])

  return (
    <section
      className="approval"
      role="group"
      aria-label="The agent is asking for approval"
      tabIndex={-1}
      ref={box}
    >
      <p>
        <strong>The agent wants to run:</strong> <code>{request.tool}</code>
      </p>
      <pre>{JSON.stringify(request.arguments, null, 2)}</pre>
      <div className="row">
        <button type="button" onClick={() => onDecide(true)} disabled={busy}>
          Approve
        </button>
        <button type="button" onClick={() => onDecide(false)} disabled={busy}>
          Decline
        </button>
      </div>
    </section>
  )
}
