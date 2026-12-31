// Every call the web page makes to the Python back end is in this one file.
// The page never talks to the model provider and never sees your key.

async function request(path, options) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw new Error('The back end cannot be reached. Is it running? See the README.')
  }
  let body = null
  try {
    body = await response.json()
  } catch {
    // no JSON in the reply (for example the back end is not running behind the proxy)
  }
  if (!response.ok) {
    // The back end's own errors carry a sentence. When the DATA sent was not what an
    // address expects (status 422), FastAPI sends a list of problems instead.
    let detail = null
    if (body && typeof body.detail === 'string') detail = body.detail
    else if (body && Array.isArray(body.detail)) {
      detail =
        'The back end did not accept what the page sent: ' +
        body.detail.map((item) => `${(item.loc || []).slice(1).join('.')}: ${item.msg}`).join('; ')
    }
    const error = new Error(
      detail ||
        (response.status >= 500
          ? 'The back end is not running, or it has crashed. Start it in its own terminal (see the README) and read what that terminal says.'
          : `The back end answered with an error (${response.status}).`),
    )
    error.status = response.status
    throw error
  }
  return body
}

function post(path, data) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export const getHealth = () => request('/api/health')

export const startSession = (participantCode) =>
  post('/api/session', { participant_code: participantCode })

export const sendMessage = (sessionId, message) =>
  post('/api/chat', { session_id: sessionId, message })

export const sendApproval = (sessionId, approved) =>
  post('/api/approval', { session_id: sessionId, approved })

export const getModelView = (sessionId) =>
  request(`/api/session/${sessionId}/messages`)

export function uploadCv(sessionId, file) {
  const form = new FormData()
  form.append('session_id', sessionId)
  form.append('file', file)
  return request('/api/cv', { method: 'POST', body: form })
}
