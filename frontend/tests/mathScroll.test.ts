// Guard for security-math 4.2: the rule that makes long display formulas scroll inside their own box.
// The real-browser measurement (375 px viewport) is reports/ui/run-measure.sh -> math-375 / math-control-375.
import {readFileSync} from 'node:fs'
import {expect,it} from 'vitest'
const css=readFileSync(new URL('../src/math.css',import.meta.url),'utf8')
it('keeps .katex-display horizontally scrollable and bounded by its container',()=>{
  const rule=css.match(/\.markdown-body\s+\.katex-display\s*\{([^}]*)\}/)?.[1]??''
  expect(rule).toMatch(/overflow-x:\s*auto/)
  expect(rule).toMatch(/max-width:\s*100%/)
  expect(css).toMatch(/\.markdown-body\s*\{[^}]*min-width:\s*0/)
})
