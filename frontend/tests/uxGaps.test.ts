// @vitest-environment jsdom
// Behaviour tests closing the "补测试" items of openspec/changes/archive/2026-12-08-ux-foundation (1.4, 1.8, 2.6, 3.5, 4.3).
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest'
import {flushPromises,mount} from '@vue/test-utils'
import {defineComponent,h} from 'vue'
import {useToasts} from '../src/useToasts'
import {asyncWorkspace} from '../src/asyncWorkspace'
import ForumWorkspace from '../src/ForumWorkspace.vue'
import AssignmentWorkspace from '../src/AssignmentWorkspace.vue'
import QuizWorkspace from '../src/QuizWorkspace.vue'
import {api} from '../src/api'
vi.mock('../src/api',()=>({api:vi.fn(),openProtected:vi.fn(),protectedObjectUrl:vi.fn(),protectedText:vi.fn(),download:vi.fn()}))

afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();sessionStorage.clear()})

describe('UX-002 toast bound (1.4)',()=>{
  it('removes the earliest notice when more than 5 are visible at once',()=>{
    let state!:ReturnType<typeof useToasts>
    const w=mount(defineComponent({setup(){state=useToasts();return ()=>null}}))
    // errors never auto-dismiss, so only the cap can remove them
    for(let i=1;i<=5;i++)state.notify(`错误${i}`,'error')
    expect(state.toasts.value.map(t=>t.text)).toEqual(['错误1','错误2','错误3','错误4','错误5'])
    state.notify('错误6','error')
    expect(state.toasts.value).toHaveLength(5)
    expect(state.toasts.value.map(t=>t.text)).toEqual(['错误2','错误3','错误4','错误5','错误6'])
    state.notify('提示7','info')
    expect(state.toasts.value.map(t=>t.text)).toEqual(['错误3','错误4','错误5','错误6','提示7'])
    w.unmount()
  })
})

describe('UX-012 async workspace timeout (1.8)',()=>{
  it('shows the failure page only after 30 seconds without a loaded module',async()=>{
    vi.useFakeTimers()
    vi.spyOn(console,'warn').mockImplementation(()=>{})
    const component=asyncWorkspace(()=>new Promise(()=>{}))
    const w=mount(defineComponent({setup:()=>()=>h(component)}))
    vi.advanceTimersByTime(1000);await flushPromises()
    expect(w.find('.workspace-skeleton').exists()).toBe(true)
    expect(w.find('[role=alert]').exists()).toBe(false)
    vi.advanceTimersByTime(28999);await flushPromises()
    expect(w.find('[role=alert]').exists()).toBe(false)
    vi.advanceTimersByTime(1);await flushPromises()
    expect(w.get('[role=alert]').text()).toContain('功能页面未能加载')
    expect(w.text()).toContain('刷新重试')
    expect(w.find('.workspace-skeleton').exists()).toBe(false)
    w.unmount()
  })
})

describe('UX-009 forum draft storage (2.6)',()=>{
  const post={id:1,title:'积分问题',body:'问题正文',author:{name:'同学'},anonymous:false,points:[],mentions:[],pinned:false,featured:false,reply_count:0,created_at:'2026-11-15T12:00:00Z',revision:1}
  const editKey='campusclaw.forum.22.1.edits'
  function serve(serverBody:string){
    vi.mocked(api).mockImplementation(async(path:string)=>{
      if(path.includes('settings/'))return {draft_enabled:true,wait_hours:24,timezone:'Asia/Shanghai',revision:0}
      if(path.includes('/members/'))return []
      if(path.includes('/points/'))return []
      if(path.includes('/posts/?'))return {items:[post],next_page:null}
      if(path==='forum/posts/1/')return post
      if(path.includes('drafts/'))return {items:[{id:3,status:'awaiting_review',body:serverBody,citations:[],model:'mock',skill_version:'v1'}],next_page:null}
      return {items:[],next_page:null}
    })
  }
  async function openDraft(){
    const w=mount(ForumWorkspace,{props:{courseId:1,isTeacher:true,ownerId:22}});await flushPromises()
    await w.get('.forum-post').trigger('click');await flushPromises()
    return w
  }
  beforeEach(()=>{vi.mocked(api).mockReset();sessionStorage.clear()})

  it('restores a saved edit only while the server draft is unchanged',async()=>{
    serve('服务器原稿')
    sessionStorage.setItem(editKey,JSON.stringify({3:{original:'服务器原稿',text:'我的修改'}}))
    const w=await openDraft()
    expect((w.get('.forum-drafts textarea').element as HTMLTextAreaElement).value).toBe('我的修改')
    w.unmount()
  })
  it('does not overwrite the server draft with a stale local edit when the original changed',async()=>{
    serve('服务器新原稿')
    sessionStorage.setItem(editKey,JSON.stringify({3:{original:'服务器旧原稿',text:'基于旧稿的修改'}}))
    const w=await openDraft()
    expect((w.get('.forum-drafts textarea').element as HTMLTextAreaElement).value).toBe('服务器新原稿')
    expect(w.text()).not.toContain('基于旧稿的修改')
    expect(sessionStorage.getItem(editKey)??'').not.toContain('基于旧稿的修改')
    w.unmount()
  })
  it('tells the user when session storage cannot save the question draft',async()=>{
    serve('x')
    const w=mount(ForumWorkspace,{props:{courseId:1,isTeacher:false,ownerId:22}});await flushPromises()
    vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw new DOMException('quota','QuotaExceededError')})
    await w.findAll('button').find(b=>b.text()==='发布问题')!.trigger('click')
    await w.get('.forum-form input:not([type])').setValue('未保存的问题');await flushPromises()
    expect(w.get('[role=status]').text()).toContain('浏览器无法保存问题草稿，请勿刷新')
    w.unmount()
  })
  it('tells the teacher when session storage cannot save a reply edit',async()=>{
    serve('服务器原稿')
    const w=await openDraft()
    vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw new DOMException('quota','QuotaExceededError')})
    await w.get('.forum-drafts textarea').setValue('改动');await flushPromises()
    expect(w.text()).toContain('浏览器无法保存回复编辑，请复制内容后再刷新')
    w.unmount()
  })
  it('clears every campusclaw.forum. key on logout and leaves unrelated keys',async()=>{
    const auth=await import('../src/auth')
    sessionStorage.setItem('campusclaw.forum.22.1.question','{"title":"a","body":"b"}')
    sessionStorage.setItem(editKey,'{}')
    sessionStorage.setItem('campusclaw.forum.23.2.edits','{}')
    sessionStorage.setItem('unrelated','keep')
    await auth.logoutAuth() // no refresh token stored: only local cleanup runs
    expect(Object.keys(sessionStorage).filter(k=>k.startsWith('campusclaw.forum.'))).toEqual([])
    expect(sessionStorage.getItem('unrelated')).toBe('keep')
  })
})

describe('UX-019 grading leave guard on every entry (3.5)',()=>{
  const assignment={id:1,title:'Homework',description:'Task',max_score:'100',due_at:'2099-01-01T00:00:00Z',allow_late:false,allowed_extensions:[],max_file_size_mb:50,submission_limits:{max_files:10,max_total_bytes:52428800,max_text_length:50000},my_versions:[],submission_status:'unsubmitted'}
  function serve(version:Record<string,unknown>){
    vi.mocked(api).mockImplementation(async(path:string,method?:string)=>{
      if(method==='POST')return {} as any
      if(path.endsWith('submissions/'))return [{student:{id:2,name:'学生2',email:''},status:version.status,versions:[{id:12,number:1,text_content:'答案',files:[],grading_revision:0,...version}]}] as any
      if(path.includes('settings'))return {grading_enabled:true,explanation_enabled:true}
      if(path.includes('ai-tasks'))return []
      return assignment as any
    })
  }
  const posts=()=>vi.mocked(api).mock.calls.filter(c=>c[1]==='POST')
  beforeEach(()=>{vi.mocked(api).mockReset()})

  it('"开始批改" asks before discarding an unsaved grade and does nothing when refused',async()=>{
    serve({status:'submitted',grade:null})
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false)
    const w=mount(AssignmentWorkspace,{props:{assignmentId:1,isTeacher:true}});await flushPromises()
    const button=()=>w.findAll('button').find(b=>b.text()==='开始批改')!
    await button().trigger('click');await flushPromises()
    expect(confirm).not.toHaveBeenCalled()            // clean form: no prompt
    expect(posts().map(c=>c[0])).toEqual(['submission-versions/12/review/'])
    vi.mocked(api).mockClear()
    await w.get('[aria-label="作业分数"]').setValue('70')
    await button().trigger('click');await flushPromises()
    expect(confirm).toHaveBeenLastCalledWith(expect.stringContaining('批改尚未保存'))
    expect(posts()).toHaveLength(0)
    confirm.mockReturnValue(true)
    await button().trigger('click');await flushPromises()
    expect(posts().map(c=>c[0])).toEqual(['submission-versions/12/review/'])
    w.unmount()
  })
  it('the publication toggle asks before discarding an unsaved edit and does nothing when refused',async()=>{
    serve({status:'graded',grade:{score:'80',feedback:'原评语'},grade_published:false})
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false)
    const w=mount(AssignmentWorkspace,{props:{assignmentId:1,isTeacher:true}});await flushPromises()
    const button=()=>w.findAll('button').find(b=>b.text().includes('公开成绩'))!
    await w.get('.homework-grade-form textarea').setValue('改了评语但未保存')
    await button().trigger('click');await flushPromises()
    expect(confirm).toHaveBeenLastCalledWith(expect.stringContaining('批改尚未保存'))
    expect(posts()).toHaveLength(0)
    confirm.mockReturnValue(true)
    await button().trigger('click');await flushPromises()
    expect(posts().map(c=>c[0])).toEqual(['submission-versions/12/publication/'])
    expect(posts()[0][2]).toMatchObject({published:true})
    w.unmount()
  })
})

describe('UX-004 assembly draft storage failure (4.3)',()=>{
  it('shows the unsaved-draft warning when session storage rejects the write, and clears it after a successful save',async()=>{
    vi.mocked(api).mockReset()
    vi.mocked(api).mockImplementation(async(path:string)=>{
      if(path==='courses/1/quizzes/')return []
      if(path.includes('forum/points/'))return []
      if(path.includes('/questions/?')||path.includes('/question-groups/?'))return {items:[],next_page:null}
      if(path.includes('attempts/?'))return {items:[],next_page:null}
      return {}
    })
    const w=mount(QuizWorkspace,{props:{courseId:1,isTeacher:true,ownerId:22}});await flushPromises()
    await w.findAll('button').find(b=>b.text()==='创建测验')!.trigger('click');await flushPromises()
    expect(w.text()).not.toContain('浏览器暂时无法保存组卷草稿')
    const setItem=vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw new DOMException('quota','QuotaExceededError')})
    await w.get('input[maxlength="200"]').setValue('未保存的测验')
    await flushPromises()
    expect(w.get('[aria-label="恢复组卷草稿"] [role=status]').text()).toBe('浏览器暂时无法保存组卷草稿，请勿刷新页面')
    setItem.mockRestore()
    await w.get('input[maxlength="200"]').setValue('未保存的测验2');await flushPromises()
    expect(w.text()).not.toContain('浏览器暂时无法保存组卷草稿')
    expect(sessionStorage.getItem('campusclaw.assembly.22.1')).toContain('未保存的测验2')
    w.unmount()
  })
})
