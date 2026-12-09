// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import AssignmentWorkspace from '../src/AssignmentWorkspace.vue'
import { assignmentDueState } from '../src/assignmentState'
import { api } from '../src/api'
vi.mock('../src/api', () => ({ api: vi.fn(), download: vi.fn(), protectedText: vi.fn(), protectedObjectUrl: vi.fn() }))
afterEach(() => vi.resetAllMocks())
const base = { id: 1, title: 'Homework', description: 'Task', max_score: '100', due_at: '2099-01-01T00:00:00Z', allow_late: false, allowed_extensions: [], max_file_size_mb: 50, submission_limits: { max_files: 10, max_total_bytes: 52428800, max_text_length: 50000 }, my_versions: [], submission_status: 'unsubmitted' }

it('trusts the server closed flag over a local clock that still says open', () => {
  const state = assignmentDueState({ due_at: '2099-01-01T00:00:00Z', allow_late: false, is_past_due: true, is_closed: true })
  expect(state).toMatchObject({ closed: true, text: '已截止', cls: 'closed' })
})
it('keeps late-allowed assignments open and falls back to the clock for older responses', () => {
  expect(assignmentDueState({ due_at: '2000-01-01T00:00:00Z', allow_late: true, is_past_due: true, is_closed: false })).toMatchObject({ closed: false, text: '可迟交' })
  expect(assignmentDueState({ due_at: '2000-01-01T00:00:00Z', allow_late: false })).toMatchObject({ closed: true, text: '已截止' })
  expect(assignmentDueState({ due_at: '2099-01-01T00:00:00Z', allow_late: false })).toMatchObject({ closed: false, text: '进行中' })
})
it('shows 已截止 and disables every submit control when the server reports the assignment closed', async () => {
  vi.mocked(api).mockResolvedValue({ ...base, is_past_due: true, is_closed: true } as any)
  const view = mount(AssignmentWorkspace, { props: { assignmentId: 1, isTeacher: false } }); await flushPromises()
  expect(view.get('.chips').text()).toContain('已截止')
  expect(view.text()).toContain('作业已截止，当前不允许继续提交')
  expect(view.get('button.primary').attributes('disabled')).toBeDefined()
  expect(view.get('textarea').attributes('disabled')).toBeDefined()
  expect(view.get('input[type=file]').attributes('disabled')).toBeDefined(); view.unmount()
})
it('keeps submission enabled for a past-due assignment that allows late work', async () => {
  vi.mocked(api).mockResolvedValue({ ...base, due_at: '2000-01-01T00:00:00Z', allow_late: true, is_past_due: true, is_closed: false } as any)
  const view = mount(AssignmentWorkspace, { props: { assignmentId: 1, isTeacher: false } }); await flushPromises()
  expect(view.get('.chips').text()).toContain('允许迟交')
  expect(view.get('button.primary').attributes('disabled')).toBeUndefined(); view.unmount()
})
it('lists the formats an attachment may use when the teacher restricted them', async () => {
  vi.mocked(api).mockResolvedValue({ ...base, allowed_extensions: ['pdf', 'docx'], effective_extensions: ['docx', 'pdf'], extensions_restricted: true } as any)
  const view = mount(AssignmentWorkspace, { props: { assignmentId: 1, isTeacher: false } }); await flushPromises()
  expect(view.text()).toContain('支持格式：docx、pdf'); view.unmount()
})
it('does not claim a restriction when the assignment accepts every system format', async () => {
  vi.mocked(api).mockResolvedValue({ ...base, effective_extensions: ['pdf', 'txt'], extensions_restricted: false } as any)
  const view = mount(AssignmentWorkspace, { props: { assignmentId: 1, isTeacher: false } }); await flushPromises()
  expect(view.text()).not.toContain('支持格式'); view.unmount()
})
