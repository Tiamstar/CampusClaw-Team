export type DueInfo = { due_at: string; allow_late: boolean; is_past_due?: boolean; is_closed?: boolean }

// The server's is_past_due / is_closed are authoritative; the local clock only moves a still-open assignment to
// closed while the page stays open (it never reopens one the server reports as closed).
export function assignmentDueState(a: DueInfo, nowMs = Date.now()) {
  const passed = !!a.is_past_due || nowMs >= new Date(a.due_at).getTime()
  const closed = !!a.is_closed || (passed && !a.allow_late)
  if (!passed) return { passed, closed, text: '进行中', cls: 'open' }
  return closed ? { passed, closed, text: '已截止', cls: 'closed' } : { passed, closed, text: '可迟交', cls: 'late' }
}
