// Civic Ontology. Bayes Impact, MIT License.
// A model in, a report out: every fact with its source, its dates, its state, the pages that show it and what depends on it.
// Same input, same output. No model, no network, no clock: the caller gives the day. Runs in Node and in the browser.
import { REF } from './markdown.mjs'

export const STATES = ['missing', 'conflict', 'differs', 'dependency', 'ended', 'due', 'undated', 'coming', 'current', 'archive']
/** The states that ask someone or something to act. */
export const OPEN = new Set(['missing', 'conflict', 'differs', 'dependency', 'due', 'undated'])

const DAY = /^\d{4}-\d\d-\d\d$/
const real = (d) => DAY.test(d) && new Date(`${d}T00:00:00Z`).toISOString().slice(0, 10) === d
const isDay = (d) => { try { return real(d) } catch { return false } }
const plus = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10)
const refs = (s) => [...String(s ?? '').matchAll(REF)].map((m) => m[1])
const first = (...l) => l.find((x) => x !== undefined)

/** Short, stable and not a security feature: it only tells whether a set of values moved. */
export function fingerprint(s) {
  let a = 0x811c9dc5, b = 0x1000193
  for (const c of s) { const k = c.codePointAt(0); a = Math.imul(a ^ k, 16777619) >>> 0; b = Math.imul(b + k, 2246822519) >>> 0 }
  return a.toString(16).padStart(8, '0') + b.toString(16).padStart(8, '0')
}

function index(model, parents) {
  const entities = new Map(), facts = new Map(), above = new Map(), errors = []
  for (const p of parents) for (const f of p.facts) if (!above.has(f.id)) above.set(f.id, { ...f, scope: f.scope || p.scope })
  for (const e of model.entities) {
    if (entities.has(e.id)) errors.push(`Two entities named ${e.id}`)
    entities.set(e.id, e)
    if (Object.keys(model.types).length && !model.types[e.type]) errors.push(`${e.id}: unknown type ${e.type}`)
    for (const f of e.facts) {
      const id = `${e.id}#${f.name}`
      if (!/^[\p{L}\p{N}_./-]+#[\p{L}\p{N}_.-]+$/u.test(id)) errors.push(`Unreadable name: ${id}`)
      if (facts.has(id)) errors.push(`Two facts named ${id}`)
      facts.set(id, { ...f, id, entity: e })
    }
  }
  const aboveEntities = new Set([...above.keys()].map((k) => k.split('#')[0]))
  return { entities, facts, above, aboveEntities, errors }
}

function resolver({ facts, above }, errors) {
  const done = new Map()
  const value = (id, path = []) => {
    if (done.has(id)) return done.get(id)
    if (!facts.has(id)) return above.get(id)?.value
    if (path.includes(id)) { errors.push(`Loop: ${[...path, id].join(' > ')}`); return '' }
    const v = String(facts.get(id).value ?? '').replace(REF, (_, r) => value(r, [...path, id]) ?? '')
    done.set(id, v)
    return v
  }
  return value
}

/**
 * The report. `lock` is what the last sync recorded, `parents` the published reports of the levels above.
 * A reference that is not held here is looked up above, so each fact is held once, at the level that knows it.
 */
export function compile(model, { day, lock = { facts: {} }, parents = [] }) {
  if (!isDay(day)) throw new Error('The day is required, as YYYY-MM-DD')
  const ix = index(model, parents), { entities, facts, above, aboveEntities, errors } = ix
  const value = resolver(ix, errors), known = (id) => facts.has(id) || above.has(id)
  const used = new Map(), impacts = new Map(), pages = []
  const add = (m, k, v) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(v) }

  for (const p of model.pages || []) {
    const cites = [...new Set([...(p.cites || []), ...refs(p.text)])]
    for (const id of cites) if (known(id)) add(used, id, pages.length); else errors.push(`${p.url} cites ${id}, which does not exist`)
    pages.push({ url: p.url, title: p.title || p.url, cites, ...(p.collected ? { collected: p.collected } : {}) })
  }
  const relations = []
  for (const e of model.entities) for (const r of e.relations || []) {
    if (!entities.has(r.to) && !aboveEntities.has(r.to)) errors.push(`${e.id} is linked to ${r.to}, which does not exist`)
    if (Object.keys(model.relations || {}).length && !model.relations[r.word]) errors.push(`${e.id}: unknown relation ${r.word}`)
    relations.push({ from: e.id, word: r.word, to: r.to })
  }

  // What a fact stood on when it was last checked. An entity stands for all its facts and links.
  const basisOf = (f) => {
    if (!f.depends?.length) return ''
    return fingerprint(f.depends.map((d) => {
      if (d.includes('#')) return `${d}=${value(d) ?? ''}`
      const own = [...facts.values()].filter((x) => x.entity.id === d && x.id !== f.id).map((x) => `${x.id}=${value(x.id)}`)
      const up = [...above.values()].filter((x) => x.id.startsWith(`${d}#`)).map((x) => `${x.id}=${x.value}`)
      return [...own, ...up, ...relations.filter((r) => r.from === d).map((r) => `${r.word}>${r.to}`)].sort().join('\n')
    }).join('\n\n'))
  }

  const out = []
  for (const f of facts.values()) {
    const e = f.entity, t = model.types[e.type] || {}, v = value(f.id), from = refs(f.value)
    for (const r of from) if (!known(r)) errors.push(`${f.id} uses ${r}, which does not exist`)
    for (const d of f.depends || []) if (!(d.includes('#') ? known(d) : entities.has(d) || aboveEntities.has(d))) errors.push(`${f.id} depends on ${d}, which does not exist`)
    for (const [k, d] of [['collected', f.collected], ['checked', f.checked]]) if (d && (!isDay(d) || d > day)) errors.push(`${f.id}: ${k} is not a past date (${d})`)
    for (const k of ['starts', 'ends']) if (f[k] && !isDay(f[k])) errors.push(`${f.id}: ${k} is not a date (${f[k]})`)
    const starts = isDay(f.starts || '') ? f.starts : '', ends = isDay(f.ends || '') ? f.ends : ''
    if (starts && ends && ends < starts) errors.push(`${f.id} ends before it starts`)
    for (const d of from) add(impacts, d, f.id)
    for (const d of f.depends || []) for (const x of d.includes('#') ? [d] : [...facts.keys()].filter((k) => k.startsWith(`${d}#`) && k !== f.id)) add(impacts, x, f.id)
    const every = first(f.every, e.every, t.every, model.every), last = [f.collected, f.checked].filter(Boolean).sort().at(-1)
    // A rule can be postponed until the last day: read it again on the eve of its start, and before it ends.
    const next = every && last && isDay(last) ? [plus(last, every), starts && last < plus(starts, -1) && plus(starts, -1), ends && last < ends && ends].filter(Boolean).sort()[0] : null, was = lock.facts[f.id], basis = basisOf(f)
    // A value made only of references has no source of its own: it is as fresh as what it cites.
    const made = from.length > 0 && !f.source && !last
    const state = !v ? 'missing' : f.conflict ? 'conflict' : was?.proposed || f.moved ? 'differs' : was && basis && was.basis !== basis ? 'dependency'
      : ends && ends < day ? 'ended' : made || (next && next >= day) ? (starts > day ? 'coming' : 'current') : every === null ? 'archive' : next ? 'due' : 'undated'
    out.push({
      id: f.id, entity: e.id, name: f.name, value: v, source: f.source || e.source || '', collected: f.collected || '', checked: f.checked || '', every: every ?? null, next: state === 'dependency' || state === 'differs' ? day : next,
      state, changed: was?.changed || '', holder: first(f.holder, e.holder, t.holder) || '', from, depends: f.depends || [], basis, made,
      ...(was?.proposed ? { proposed: was.proposed } : {}), ...(f.same ? { same: f.same } : {}), ...(f.condition ? { condition: f.condition } : {}), ...(starts ? { starts } : {}), ...(ends ? { ends } : {}), ...(f.quote ? { quote: f.quote } : {}), ...(e.draft || f.status === 'draft' ? { draft: true } : {}), ...((f.visibility || e.visibility) === 'internal' || t.personal ? { internal: true } : {}),
    })
  }
  // A fact made from others is never fresher than they are.
  const rank = new Map(out.map((f) => [f.id, f]))
  // It applies while everything it is made of applies.
  const within = (f) => { for (const [k, i] of [['starts', -1], ['ends', 0]]) { const d = [f[k], ...f.from.map((r) => (rank.get(r) || above.get(r))?.[k])].filter(Boolean).sort().at(i); if (d) f[k] = d } }
  const settle = (f, seen = new Set()) => { if (f.made && !seen.has(f.id)) { seen.add(f.id); for (const r of f.from) { const s = rank.get(r) ? settle(rank.get(r), seen) : above.get(r)?.state; if (s && STATES.indexOf(s) < STATES.indexOf(f.state)) f.state = s } f.next = f.from.map((r) => (rank.get(r) || above.get(r))?.next).filter(Boolean).sort()[0] || null; within(f) } return f.state }
  for (const f of out) settle(f)

  const shared = [...above.values()].filter((f) => used.has(f.id) || impacts.has(f.id)).map((f) => ({ ...f, shared: true }))
  const all = [...out, ...shared].map(({ made, ...f }) => ({ ...f, pages: [...(used.get(f.id) || [])], impacts: [...(impacts.get(f.id) || [])].sort() }))
  for (const f of out) if (above.has(f.id)) errors.push(`${f.id} is held here and at the level above (${above.get(f.id).scope})`)
  return {
    civic_ontology: 1, scope: model.scope, name: model.name, ...(model.url ? { url: model.url } : {}), ...(model.labels ? { labels: model.labels } : {}), day, errors: [...new Set(errors)], counts: count(all),
    entities: model.entities.map(({ id, type, name }) => ({ id, type, name })), types: model.types, words: model.relations || {}, facts: all, relations, pages,
  }
}

const total = (levels) => Object.fromEntries(['facts', 'open', ...STATES].map((k) => [k, levels.reduce((n, l) => n + (l.counts[k] || 0), 0)]))

export function count(facts) {
  const c = Object.fromEntries(STATES.map((s) => [s, 0]))
  for (const f of facts) c[f.state]++
  return { facts: facts.length, open: facts.filter((f) => OPEN.has(f.state)).length, ...c }
}

/** The same report on a later day: what was up to date when it was written may be due now. */
export function on(report, day) {
  if (!isDay(day) || day <= report.day) return report
  if (report.levels) {
    const levels = report.levels.map((l) => {
      const past = Object.entries(l.due || {}).filter(([d]) => d < day), n = past.reduce((s, [, k]) => s + k, 0), c = l.counts
      return n ? { ...l, due: Object.fromEntries(Object.entries(l.due).filter(([d]) => d >= day)), counts: { ...c, open: c.open + n, due: c.due + n, current: c.current - n } } : l
    })
    return { ...report, day, levels, counts: total(levels) }
  }
  const later = (f) => (STATES.indexOf(f.state) <= STATES.indexOf('ended') ? f.state : f.ends && f.ends < day ? 'ended' : f.state === 'archive' ? 'archive' : f.next && f.next < day ? 'due'
    : f.state === 'coming' && f.starts <= day ? 'current' : f.state)
  const facts = report.facts.map((f) => { const state = later(f); return state === f.state ? f : { ...f, state } })
  return { ...report, day, facts, counts: count(facts) }
}

/** Everything a set of changed facts reaches: facts made from them, facts to check again, pages to rebuild. */
export function impactOf(report, ids) {
  const by = new Map(report.facts.map((f) => [f.id, f])), recomputed = new Set(), check = new Set(), pages = new Set(), queue = [...ids], seen = new Set()
  while (queue.length) {
    const id = queue.shift(), f = by.get(id)
    if (!f || seen.has(id)) continue
    seen.add(id)
    for (const p of f.pages) pages.add(p)
    // A made fact changes with its source, so its own dependents follow. A dependent fact waits for someone to look.
    for (const x of f.impacts) if (by.get(x)?.from.includes(id)) { recomputed.add(x); queue.push(x) } else check.add(x)
  }
  for (const id of ids) { recomputed.delete(id); check.delete(id) }
  return { recomputed: [...recomputed].sort(), check: [...check].sort(), pages: [...pages].map((p) => report.pages[p].url).sort() }
}

/**
 * Compares the facts with the last recorded state, records the new one and says what the changes trigger.
 * It works from the values themselves, so an edit made by hand in a Markdown file counts like any other.
 */
export function sync(model, { day, lock = { facts: {} }, parents = [] }) {
  const now = compile(model, { day, lock, parents }), next = { civic_ontology: 1, facts: {} }, changed = [], added = []
  if (now.errors.length) throw new Error(now.errors.join('\n'))
  for (const f of now.facts) {
    const was = lock.facts[f.id], moved = was && was.value !== f.value
    if (!was) added.push(f.id)
    if (moved) changed.push(f.id)
    // A new value, a new check or a new list of dependencies means that someone looked at this fact again.
    const looked = !was || moved || f.checked > (was.checked || '') || f.depends.join() !== (was.depends || []).join()
    next.facts[f.id] = {
      value: f.value, ...(f.checked ? { checked: f.checked } : {}), ...(f.depends.length ? { depends: f.depends, basis: looked ? f.basis : was.basis } : {}),
      ...(moved ? { changed: day } : was?.changed ? { changed: was.changed } : {}), ...(was?.proposed && !moved && !(f.checked > (was.checked || '')) ? { proposed: was.proposed } : {}),
    }
  }
  const removed = Object.keys(lock.facts).filter((id) => !next.facts[id]), report = compile(model, { day, lock: next, parents })
  return { report, lock: next, changed, added, removed, impact: impactOf(report, changed) }
}

/**
 * What a new collection says about known facts. A same value renews the reading date. Another value waits for a decision,
 * unless `accept(fact, observation)` says it can be taken as is. Returns the edits to make in the files.
 */
export function observe(report, observations, { accept = () => false } = {}) {
  const by = new Map(report.facts.map((f) => [f.id, f])), edits = [], proposed = {}, unknown = [], seen = new Map()
  for (const o of observations) {
    const f = by.get(o.fact)
    if (!f || f.shared) { unknown.push(o); continue }
    if (!isDay(o.collected) || !o.source) throw new Error(`An observation needs a source and a date: ${o.fact}`)
    if (!seen.has(o.fact)) seen.set(o.fact, [])
    seen.get(o.fact).push(o)
  }
  const conflicts = []
  for (const [id, l] of seen) {
    const f = by.get(id), values = [...new Set(l.map((o) => o.value))], o = l.toSorted((a, b) => (a.collected < b.collected ? 1 : -1))[0]
    if (values.length > 1) { conflicts.push({ fact: id, values: l.map(({ value, source, collected }) => ({ value, source, collected })) }); proposed[id] = { value: values.join(' / '), source: l.map((x) => x.source).join(' '), collected: o.collected } }
    else if (o.value === f.value) edits.push({ fact: id, patch: { collected: o.collected, ...(f.source ? {} : { source: o.source }) } })
    else if (o.value && accept(f, o)) edits.push({ fact: id, patch: { value: o.value, source: o.source, collected: o.collected } })
    else proposed[id] = { value: o.value || '', source: o.source, collected: o.collected }
  }
  return { edits, proposed, conflicts, unknown }
}

/** What to read again now, by source. This is what a crawler takes as its work list. */
export function plan(report, { within = 0 } = {}) {
  const limit = plus(report.day, within), out = new Map()
  for (const f of report.facts) {
    if (f.shared || (!OPEN.has(f.state) && !(f.next && f.next <= limit))) continue
    const k = f.source || ''
    if (!out.has(k)) out.set(k, { source: k, facts: [], reasons: new Set() })
    out.get(k).facts.push(f.id); out.get(k).reasons.add(OPEN.has(f.state) ? f.state : 'soon')
  }
  return [...out.values()].map((x) => ({ ...x, reasons: [...x.reasons].sort((a, b) => STATES.indexOf(a) - STATES.indexOf(b)) })).sort((a, b) => STATES.indexOf(a.reasons[0]) - STATES.indexOf(b.reasons[0]) || b.facts.length - a.facts.length)
}

/** What the calendar changes: the values that end, those that start, the facts to look at and the pages to rebuild, by day.
 * A value that has already ended is listed as long as a page or another fact still uses it. */
export function turns(report, { within = 0 } = {}) {
  const limit = plus(report.day, within), out = new Map()
  for (const f of report.facts) for (const [k, d] of [['starts', f.starts], ['ends', f.ends && plus(f.ends, 1)]]) {
    if (!d || !((report.day < d && d <= limit) || (k === 'ends' && d <= report.day && (f.pages.length || f.impacts.length)))) continue
    if (!out.has(d)) out.set(d, { starts: [], ends: [] })
    out.get(d)[k].push(f.id)
  }
  return [...out].sort(([a], [b]) => (a < b ? -1 : 1)).map(([day, x]) => ({ day, starts: x.starts.sort(), ends: x.ends.sort(), ...impactOf(report, [...x.starts, ...x.ends]) }))
}

/** Pages that spell a value out instead of citing it. These copies are the ones a change would miss. */
export function copies(model, report) {
  const digits = (v) => /^[\d\s.+()-]{8,}$/.test(v), values = Map.groupBy(report.facts.filter((f) => f.value.length > 5 && !f.from.length), (f) => f.value), out = []
  for (const [v, l] of values) {
    const body = digits(v) ? v.replace(/\D/g, '').split('').join('[ .\\u00a0-]?') : v.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const re = new RegExp(`(?<![\\w/=:+])${body}(?!\\w)`, 'g')
    for (const p of model.pages || []) { const n = (p.text || '').match(re)?.length; if (n) out.push({ value: v, facts: l.map((f) => f.id), page: p.url, times: n, pattern: re }) }
  }
  return out
}

/** What can leave the team: no draft, no internal or personal fact, no holder, no pending proposal. */
export function publish(report) {
  const facts = report.facts.filter((f) => !f.internal && !f.draft), kept = new Set(facts.map((f) => f.id)), entities = new Set(facts.map((f) => f.entity))
  const clean = facts.map(({ holder, proposed, basis, internal, draft, ...f }) => ({ ...f, state: f.state === 'differs' ? 'due' : f.state, impacts: f.impacts.filter((x) => kept.has(x)), depends: f.depends.filter((x) => (x.includes('#') ? kept.has(x) : entities.has(x))), from: f.from.filter((x) => kept.has(x)) }))
  const types = Object.fromEntries(Object.entries(report.types).filter(([, t]) => !t.personal).map(([k, { holder, ...t }]) => [k, t]))
  return {
    ...report, errors: [], types, facts: clean, counts: count(clean), entities: report.entities.filter((e) => entities.has(e.id)),
    relations: report.relations.filter((r) => entities.has(r.from) && entities.has(r.to)), pages: report.pages.map((p) => ({ ...p, cites: p.cites.filter((c) => kept.has(c)) })),
  }
}

/**
 * Several published reports → the level above them: one line per level, and the facts that two of them hold separately.
 * Two facts are the same when their name and value agree, or their `same` key when an adapter gives one, such as a page address.
 */
export function gather(reports, { name, scope, day }) {
  const held = new Map()
  for (const r of reports) { const names = new Map(r.entities.map((e) => [e.id, e.name])); for (const f of r.facts) if (!f.shared && (f.same || f.value.length > 5)) { const k = `${f.name}\n${f.same || f.value}`; if (!held.has(k)) held.set(k, { name: f.name, value: f.same ? names.get(f.entity) : f.value, source: f.same ? f.source : '', at: new Map() }); held.get(k).at.set(r.scope, f.id) } }
  const levels = reports.map((r) => {
    const due = {}
    for (const f of r.facts) if (f.state === 'current' && f.next) due[f.next] = (due[f.next] || 0) + 1
    return { scope: r.scope, name: r.name, url: r.url || '', day: r.day, pages: r.pages.length, collected: r.facts.map((f) => f.collected).filter(Boolean).sort().at(-1) || '', next: r.facts.map((f) => f.next).filter(Boolean).sort()[0] || '', due, counts: r.counts }
  })
  return {
    civic_ontology: 1, name, scope, day, counts: total(levels), levels,
    repeated: [...held.values()].filter((x) => x.at.size > 1).map(({ at, ...x }) => ({ ...x, levels: [...at].map(([s, id]) => ({ scope: s, id })) })).sort((a, b) => b.levels.length - a.levels.length),
  }
}
