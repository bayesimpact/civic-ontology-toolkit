// Runs scenarios through the JavaScript engine and prints what it answers. Used by test_conformance.py.
import { readFileSync } from 'node:fs'
import { compile, copies, gather, observe, on, plan, publish, sync, turns } from '../view/engine.mjs'
import { model } from '../view/markdown.mjs'

const attempt = (f) => { try { return f() } catch { return { failed: true } } }
const out = JSON.parse(readFileSync(0, 'utf8')).map(({ files, pages, day, later, lock, observations }) => attempt(() => {
  const m = model(files, pages), r = compile(m, { day, lock }), s = attempt(() => sync(m, { day, lock })), p = publish(r)
  return { report: r, sync: s, publish: p, plan: plan(r, { within: 20 }), turns: turns(r, { within: 60 }), copies: copies(m, r).map(({ pattern, ...x }) => x), observe: attempt(() => observe(r, observations)), later: compile(m, { day: later, lock }), aged: on(p, later).counts, gather: gather([p, { ...p, scope: 'other' }], { name: 'All', scope: 'all', day }) }
}))
console.log(JSON.stringify(out))
