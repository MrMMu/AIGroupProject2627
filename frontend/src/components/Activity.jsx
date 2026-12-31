// A plain list of everything the agent did, in order.
//
// Each event has a "type" and some details. The types are:
//   user_message        the person sent a message                 { text }
//   model_call          the back end called the model             { step, prompt_tokens, completion_tokens }
//   tool_call           a tool is about to run                    { tool, arguments }
//   tool_result         what the model is told about a tool call: { tool, result }
//                       its result, an error, or that the person said no
//   approval_requested  a tool is waiting for a yes or no         { tool, arguments }
//   approval_given / approval_refused                             { tool }
//   reply               the model answered in words               { text }
//   stopped             the agent gave up after too many steps    { reason }
//
// DESIGN: this is a developer's view. Decide from your research how much of the
// agent's working your users want to see, and how to say it in their language.

function describe(event) {
  switch (event.type) {
    case 'user_message':
      return `You: ${event.text}`
    case 'model_call':
      return `Model called (step ${event.step}): ${event.prompt_tokens} tokens in, ${event.completion_tokens} out`
    case 'tool_call':
      return `Tool started: ${event.tool} ${JSON.stringify(event.arguments)}`
    case 'tool_result':
      return `Told the model: ${event.tool} → ${event.result}`
    case 'approval_requested':
      return `Waiting for approval: ${event.tool} ${JSON.stringify(event.arguments)}`
    case 'approval_given':
      return `Approved: ${event.tool}`
    case 'approval_refused':
      return `Declined: ${event.tool}`
    case 'reply':
      return `Agent: ${event.text}`
    case 'stopped':
      return `Stopped: ${event.reason}`
    default:
      return JSON.stringify(event)
  }
}

export default function Activity({ events }) {
  return (
    <section aria-label="Agent activity">
      <h2>Agent activity</h2>
      {events.length === 0 ? (
        <p className="hint">Nothing yet.</p>
      ) : (
        <ol className="activity">
          {events.map((event, index) => (
            <li key={index} className={event.type}>
              {describe(event)}
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
