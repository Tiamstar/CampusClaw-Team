// @vitest-environment jsdom
import {it,expect,vi} from 'vitest'
import {api,ApiError} from '../src/api'
import {authenticatedFetch} from '../src/auth'
vi.mock('../src/auth',()=>({authenticatedFetch:vi.fn()}))
it('preserves safe HTTP status without exposing server error bodies',async()=>{
 vi.mocked(authenticatedFetch).mockResolvedValueOnce(new Response(JSON.stringify({error:'无权访问'}),{status:403}))
 await expect(api('private/')).rejects.toMatchObject({name:'ApiError',status:403,message:'无权访问'})
 vi.mocked(authenticatedFetch).mockResolvedValueOnce(new Response('secret traceback',{status:500}))
 try{await api('private/');throw new Error('expected failure')}catch(e){expect(e).toBeInstanceOf(ApiError);expect((e as ApiError).status).toBe(500);expect((e as Error).message).not.toContain('secret')}
})
it('shows the fixed Chinese text of the unified error contract for 401, 404 and legacy detail bodies',async()=>{
 for(const [status,body,text] of [[404,{error:'资源不存在或无权访问'},'资源不存在或无权访问'],[401,{error:'登录状态无效或已过期，请重新登录'},'登录状态无效或已过期，请重新登录'],[403,{detail:'旧版接口'},'旧版接口']] as const){
  vi.mocked(authenticatedFetch).mockResolvedValueOnce(new Response(JSON.stringify(body),{status}))
  await expect(api('private/')).rejects.toMatchObject({status,message:text})
 }
})
