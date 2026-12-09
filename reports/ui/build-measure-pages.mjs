// Generates the measurement pages for ux-foundation 1.2 / 1.6 and security-math 4.2.
// Usage (from repo root): node reports/ui/build-measure-pages.mjs
// The component DOM comes from server-side rendering the real SFCs; the CSS is the real <style> block of the SFC
// (scoped attribute dropped) or the real src/*.css files, so a rule edit in src/ changes the measurement.
import {createRequire} from 'node:module'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import path from 'node:path'
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..')
const fe=path.join(root,'frontend')
const require=createRequire(path.join(fe,'package.json'))
const {createServer}=await import(pathToFileURL(require.resolve('vite')).href)
const {createSSRApp,h}=require('vue')
const {renderToString}=require('vue/server-renderer')
const katex=require('katex')
const vite=await createServer({root:fe,logLevel:'error',server:{middlewareMode:true},appType:'custom',optimizeDeps:{noDiscovery:true,include:[]}})
const out=path.join(root,'reports/ui/pages'); mkdirSync(out,{recursive:true})
const style=f=>[...readFileSync(path.join(fe,'src',f),'utf8').matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map(m=>m[1]).join('\n')
const css=f=>readFileSync(path.join(fe,'src',f),'utf8')
async function render(file,props){const mod=await vite.ssrLoadModule('/src/'+file);return renderToString(createSSRApp({render:()=>h(mod.default,props)}))}
const probe=(body)=>`<script>
addEventListener('load',()=>{const r={innerWidth:innerWidth,...(${body})()};const p=document.createElement('pre');p.id='result';p.textContent=JSON.stringify(r);document.body.appendChild(p)})
</script>`

// 1.2 course navigation, teacher (8 primary entries) with a secondary group expanded, inside the real app shell
const nav=await render('CourseNavigation.vue',{active:'exams',isTeacher:true})
writeFileSync(path.join(out,'nav.html'),`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>${css('style.css')}\n${style('CourseNavigation.vue')}</style>
<div><main class="main">${nav}</main></div>
${probe(`()=>{const de=document.documentElement,pb=[...document.querySelectorAll('.primary-navigation button')],sb=[...document.querySelectorAll('.secondary-navigation button')]
const rows=new Set(pb.map(b=>Math.round(b.getBoundingClientRect().top))),nv=document.querySelector('.course-navigation').getBoundingClientRect()
const spill=[...pb,...sb].filter(b=>{const r=b.getBoundingClientRect();return r.left<nv.left-0.5||r.right>nv.right+0.5}).length
return {primary:pb.length,secondary:sb.length,primaryRows:rows.size,buttonsOutsideNav:spill,docScrollWidth:de.scrollWidth,docClientWidth:de.clientWidth,bodyScrollWidth:document.body.scrollWidth,horizontalScroll:de.scrollWidth>de.clientWidth}}`)}`)

// 1.6 skeleton (table kind has the three-column grid)
const sk=await render('WorkspaceSkeleton.vue',{kind:'table'})
writeFileSync(path.join(out,'skeleton.html'),`<!doctype html><meta charset=utf-8><style>${css('style.css')}\n${style('WorkspaceSkeleton.vue')}</style>
<div><main class="main">${sk}</main></div>
${probe(`()=>{const g=document.querySelector('.workspace-skeleton'),i=g.querySelector('i'),gs=getComputedStyle(g),is=getComputedStyle(i)
return {reducedMotionMatches:matchMedia('(prefers-reduced-motion: reduce)').matches,animationName:is.animationName,animationDuration:is.animationDuration,columns:gs.gridTemplateColumns.split(' ').length,gridTemplateColumns:gs.gridTemplateColumns}}`)}`)

// 4.2 long display formula; "withRule" uses real math.css, "control" omits it to prove the probe can detect page overflow
const tex=String.raw`\mathrm{f}(x)=a_0+\sum_{n=1}^{\infty}\left(a_n\cos\frac{n\pi x}{L}+b_n\sin\frac{n\pi x}{L}\right)=1+2+3+4+5+6+7+8+9+10+11+12+13+14+15+16+17+18+19+20+21+22+23+24+25+26+27+28+29+30`
const math=katex.renderToString(tex,{displayMode:true,throwOnError:false})
const katexCss='../../../frontend/node_modules/katex/dist/katex.min.css' // relative so it resolves inside the container mount
for(const [name,rule] of [['math','<style>'+css('math.css')+'</style>'],['math-control','']]){
 writeFileSync(path.join(out,name+'.html'),`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><link rel=stylesheet href="${katexCss}"><style>${css('style.css')}</style>${rule}
<div><main class="main"><p>前文</p><div class="markdown-body">${math}</div><p>后文</p></main></div>
${probe(`()=>{const de=document.documentElement,d=document.querySelector('.katex-display'),c=d.getBoundingClientRect(),s=getComputedStyle(d);const before=d.scrollLeft;d.scrollLeft=120
return {overflowX:s.overflowX,displayClientWidth:d.clientWidth,displayScrollWidth:d.scrollWidth,displayRight:Math.round(c.right),canScrollInsideFormula:d.scrollLeft>0,docScrollWidth:de.scrollWidth,docClientWidth:de.clientWidth,pageHorizontalScroll:de.scrollWidth>de.clientWidth}}`)}`)
}
// Headless Chromium will not go below a 500 px window, so each page is measured inside an iframe whose CSS width is the
// real viewport width for its media queries (width comes from ?w=). The wrapper copies the page's #result into itself.
writeFileSync(path.join(out,'wrap.html'),`<!doctype html><meta charset=utf-8><body style="margin:0;background:#888"><iframe id=f style="border:0;background:#fff;display:block;height:812px"></iframe>
<script>const q=new URLSearchParams(location.search),f=document.getElementById('f');f.style.width=q.get('w')+'px';f.src=q.get('page')
f.addEventListener('load',()=>setTimeout(()=>{const p=document.createElement('pre');p.id='result';const r=f.contentDocument.getElementById('result');p.textContent=r?r.textContent:'{"error":"no result"}';document.body.appendChild(p)},300))</script>`)
await vite.close()
console.log('pages written to',out)
