// Guards for ux-foundation 1.2 and 1.6: the CSS rules exist. Rendered behaviour at 375 px and under
// prefers-reduced-motion was measured in real Chromium: reports/ui/run-measure.sh (nav-375, skeleton-375*).
import {readFileSync} from 'node:fs'
import {expect,it} from 'vitest'
const sfc=(f:string)=>readFileSync(new URL('../src/'+f,import.meta.url),'utf8')
it('course navigation wraps entries and collapses to a 3-column grid on phones',()=>{
  const s=sfc('CourseNavigation.vue')
  expect(s).toMatch(/\.primary-navigation,\.secondary-navigation\{[^}]*display:flex;flex-wrap:wrap/)
  expect(s).toMatch(/@media\(max-width:600px\)\{\.primary-navigation\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/)
})
it('skeleton disables its animation under reduced motion and is single-column on phones',()=>{
  const s=sfc('WorkspaceSkeleton.vue')
  expect(s).toMatch(/@media\(prefers-reduced-motion:reduce\)\{\.workspace-skeleton i\{animation:none\}\}/)
  expect(s).toMatch(/@media\(max-width:600px\)\{\.skeleton-table\{grid-template-columns:1fr\}/)
})
