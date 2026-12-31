// Lets the person add a CV to the conversation.
// The file goes to the back end, which pulls the text out of it.
//
// DESIGN: think about what you tell people before they upload. Where does the
// text go? Who can see it? Your consent form and this screen should agree.

import { useRef } from 'react'

export default function CvUpload({ busy, onUpload }) {
  const input = useRef(null)

  async function handleChange(event) {
    const file = event.target.files[0]
    if (!file) return
    await onUpload(file)
    if (input.current) input.current.value = '' // so the same file can be chosen again
  }

  return (
    <section className="row" aria-label="Add a CV">
      <label>
        Add a CV (.txt, .md, .pdf or .docx){' '}
        <input ref={input} type="file" accept=".txt,.md,.pdf,.docx" onChange={handleChange} disabled={busy} />
      </label>
    </section>
  )
}
