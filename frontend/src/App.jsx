// The whole page. It holds the state (what the page currently knows) and passes
// pieces of it down to the components in the components folder.
//
// This display is deliberately bare. It shows everything the back end can tell
// you, with no design decisions made. Deciding what your users should see, when,
// and in what words is your team's job, and your research should justify it.
// Look for comments that start with DESIGN.

import { useEffect, useRef, useState } from 'react'
import * as api from './api.js'
import Chat from './components/Chat.jsx'
import Activity from './components/Activity.jsx'
import Approval from './components/Approval.jsx'
import CvUpload from './components/CvUpload.jsx'
import ModelView from './components/ModelView.jsx'

export default function App() {
  const [health, setHealth] = useState(null) // which model is in use, which tools exist
  const [sessionId, setSessionId] = useState(null) // the current conversation
  const [participantCode, setParticipantCode] = useState('')
  const [messages, setMessages] = useState([]) // what is shown in the chat
  const [events, setEvents] = useState([]) // what the agent did, step by step
  const [pending, setPending] = useState(null) // an action waiting for a yes or no
  const [busy, setBusy] = useState(false) // true while waiting for the back end
  const [changes, setChanges] = useState(0) // goes up after every call, so panels know to refresh
  const [error, setError] = useState('')
  const sessionRef = useRef(null) // the same id, readable straight away inside functions

  // When the page first opens, ask the back end whether it is running.
  useEffect(() => {
    api
      .getHealth()
      .then(setHealth)
      .catch((problem) => {
        setHealth(false)
        setError(problem.message)
      })
  }, [])

  // A conversation is started the first time one is needed.
  async function ensureSession() {
    if (sessionRef.current) return sessionRef.current
    const { session_id: id } = await api.startSession(participantCode)
    sessionRef.current = id
    setSessionId(id)
    return id
  }

  // Add what came back from the back end to what the page shows.
  function show(result) {
    setEvents((before) => [...before, ...result.events])
    if (result.reply) {
      setMessages((before) => [...before, { role: 'assistant', text: result.reply }])
    } else if (!result.pending_approval) {
      // A model can answer with nothing at all. Say so: silence looks like a fault.
      setMessages((before) => [...before, { role: 'note', text: 'The agent gave no answer. Try asking again.' }])
    }
    setPending(result.pending_approval)
  }

  // After an error the page can be out of step with the back end. For example,
  // an approved action was carried out but the model then failed, so nothing is
  // waiting any more. Ask the back end what is really waiting.
  async function resync() {
    if (!sessionRef.current) return
    try {
      const state = await api.getModelView(sessionRef.current)
      setPending(state.pending_approval)
    } catch {
      // The back end cannot be reached either: leave the page as it is.
    }
  }

  const RESTARTED = 'The back end was restarted and has forgotten the conversation above this line. '

  // Run one call to the back end, with the same handling for busy state and errors.
  // If the back end turns out to have been restarted, the person is told, and with
  // again=true the call is repeated once in a new conversation. restartNote says
  // what that second attempt did; it is only left on the page if the attempt worked.
  async function run(action, restartNote, again = false) {
    setBusy(true)
    setError('')
    try {
      try {
        await action()
      } catch (problem) {
        if (problem.status !== 404) throw problem
        // The back end was restarted (it restarts whenever a back-end file is saved).
        // Conversations live in its memory, so this one is gone.
        sessionRef.current = null
        setSessionId(null)
        setPending(null)
        const note = { role: 'note', text: RESTARTED + restartNote }
        setMessages((before) => [...before, note])
        if (again) {
          try {
            await action()
          } catch (secondProblem) {
            // The second attempt failed as well, so the note must not say that it worked.
            const honest = { role: 'note', text: RESTARTED + 'Your next message starts a new conversation.' }
            setMessages((before) => before.map((message) => (message === note ? honest : message)))
            throw secondProblem
          }
        }
      }
    } catch (problem) {
      setError(problem.message)
      await resync()
    } finally {
      setBusy(false)
      setChanges((count) => count + 1)
    }
  }

  function handleSend(text) {
    setMessages((before) => [...before, { role: 'user', text }])
    run(
      async () => show(await api.sendMessage(await ensureSession(), text)),
      'Your last message was sent again, as the start of a new conversation.',
      true,
    )
  }

  function handleApproval(approved) {
    run(
      async () => show(await api.sendApproval(await ensureSession(), approved)),
      'The action that was waiting is gone too. Your next message starts a new conversation.',
    )
  }

  function handleCv(file) {
    return run(
      async () => {
        const result = await api.uploadCv(await ensureSession(), file)
        setMessages((before) => [
          ...before,
          { role: 'note', text: `CV added (${result.characters} characters). The agent can now refer to it.` },
        ])
      },
      'Your CV was added to a new conversation.',
      true,
    )
  }

  function handleNewConversation() {
    sessionRef.current = null
    setSessionId(null)
    setMessages([])
    setEvents([])
    // The next person in a study must not be logged under the last person's code.
    setParticipantCode('')
    setPending(null)
    setError('')
  }

  return (
    <div className="page">
      <header className="top">
        <h1>Career agent</h1>
        <p className="status">
          {health
            ? `Model: ${health.model} · Tools: ${health.tools.map((tool) => tool.name).join(', ') || 'none'}`
            : health === false
              ? 'Back end not reachable. Start it, then reload this page.'
              : 'Checking the back end…'}
        </p>
      </header>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      <div className="columns">
        <main className="left">
          <Chat messages={messages} busy={busy} locked={Boolean(pending)} onSend={handleSend} />

          {/* DESIGN: this is the moment your agent asks permission before acting.
              What does your user need to see to make a good decision? */}
          {pending && <Approval request={pending} busy={busy} onDecide={handleApproval} />}

          <CvUpload busy={busy} onUpload={handleCv} />

          <div className="row">
            <label>
              Participant code (user studies only){' '}
              <input
                value={participantCode}
                onChange={(event) => setParticipantCode(event.target.value)}
                placeholder="P01"
                maxLength={20}
                disabled={Boolean(sessionId)}
              />
            </label>
            <button type="button" onClick={handleNewConversation} disabled={busy}>
              New conversation
            </button>
          </div>
        </main>

        <aside className="right">
          {/* DESIGN: should your users see any of this? All of it? In these words? */}
          <Activity events={events} />
          <ModelView sessionId={sessionId} refreshKey={changes} />
        </aside>
      </div>
    </div>
  )
}
