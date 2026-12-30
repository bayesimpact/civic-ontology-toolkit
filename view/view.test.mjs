// Civic Ontology. Bayes Impact, MIT License. node --test view/
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import test from 'node:test'
import { compile, copies, gather, observe, on, plan, publish, sync } from './engine.mjs'
import { days, edit, model, read, render } from './markdown.mjs'
import { html, links, rows, view } from './view.mjs'

const ROOT = new URL('..', import.meta.url).pathname, V = join(ROOT, 'examples/valombre'), day = '2026-12-23'
const texts = (d) => Object.fromEntries(readdirSync(join(V, d)).map((f) => [`${d}/${f}`, readFileSync(join(V, d, f), 'utf8')]))
const files = { 'ONTOLOGY.md': readFileSync(join(V, 'ONTOLOGY.md'), 'utf8'), ...texts('facts') }, pages = texts('pages')
const town = (change = {}) => model({ ...files, ...change }, pages), by = (r, id) => r.facts.find((f) => f.id === id)
const swap = (path, a, b) => ({ [path]: files[path].replace(a, b) })
const HALL = 'facts/town-hall.md', start = () => sync(town(), { day }).lock

test('every fact carries its source, dates, frequency and next reading', () => {
  const f = by(compile(town(), { day }), 'place/town-hall#hours')
  assert.deepEqual([f.source, f.collected, f.checked, f.every, f.next, f.state, f.pages.length], ['https://town.example/town-hall', '2026-12-10', '2026-12-12', 30, '2027-01-11', 'current', 1])
  assert.equal(by(compile(town(), { day: '2027-01-12' }), 'place/town-hall#hours').state, 'due')
})

test('a published report ages with the calendar', () => {
  const r = publish(compile(town(), { day })), later = on(r, '2027-01-12')
  assert.equal(by(r, 'place/town-hall#hours').state, 'current')
  assert.equal(by(later, 'place/town-hall#hours').state, 'due')
  assert.deepEqual(later.counts, publish(compile(town(), { day: '2027-01-12' })).counts) // the contact line is made from the phone number, so it ages with it
  assert.equal(on(r, '2020-01-01'), r)
})

test('the frequency comes from the fact, else its entity, its type, the ontology', () => {
  const r = compile(town(), { day })
  assert.deepEqual(['place/town-hall#address', 'service/registry#passport-delay', 'person/registrar#title'].map((x) => by(r, x).every), [365, 30, 90])
  assert.equal(days('never'), null)
  assert.throws(() => days('often'))
})

test('a value changed by hand reaches made facts, pages and dependents', () => {
  const lock = start(), phone = sync(town(swap(HALL, '01 99 00 12 34', '01 99 00 55 55')), { day, lock })
  assert.deepEqual(phone.changed.sort(), ['place/town-hall#phone', 'service/registry#contact'])
  assert.equal(by(phone.report, 'service/registry#contact').value, 'Registry office, 01 99 00 55 55')
  const hours = sync(town(swap(HALL, '9:00 to 17:00', '9:00 to 16:00')), { day, lock })
  assert.deepEqual(hours.impact, { recomputed: [], check: ['service/registry#last-ticket'], pages: ['pages/passport.md'] })
  assert.equal(by(hours.report, 'service/registry#last-ticket').state, 'dependency')
  // The mark stays through later syncs and leaves when someone checks the fact.
  const later = sync(town(swap(HALL, '9:00 to 17:00', '9:00 to 16:00')), { day, lock: hours.lock })
  assert.equal(by(later.report, 'service/registry#last-ticket').state, 'dependency')
  const both = { ...swap(HALL, '9:00 to 17:00', '9:00 to 16:00'), ...swap('facts/registry.md', '| 2026-12-10 | 2026-12-12 | place', '| 2026-12-10 | 2026-12-23 | place') }
  assert.equal(by(sync(town(both), { day, lock: later.lock }).report, 'service/registry#last-ticket').state, 'current')
})

test('a changed link also reopens what depends on the entity', () => {
  const dep = (to) => ({ 'facts/registry.md': files['facts/registry.md'].replace('| located in | place/town-hall |', `| located in | ${to} |`), 'facts/annex.md': '---\nid: place/annex\ntype: place\nname: Annex\n---\n## Facts\n| Fact | Value | Collected | Depends on |\n|---|---|---|---|\n| sign | Registry this way | 2026-12-20 | service/registry |\n' })
  const { lock } = sync(town(dep('place/town-hall')), { day }), r = sync(town(dep('place/annex')), { day, lock })
  assert.equal(by(r.report, 'place/annex#sign').state, 'dependency')
})

test('a new collection renews the date, and a different value waits for a decision', () => {
  const r = sync(town(), { day }).report, o = (fact, value, source = 'https://town.example/x') => ({ fact, value, source, collected: '2026-12-22' })
  const x = observe(r, [o('place/town-hall#phone', '01 99 00 12 34'), o('place/town-hall#hours', '10:00 to 17:00'), o('place/none#phone', '1')])
  assert.deepEqual(x.edits, [{ fact: 'place/town-hall#phone', patch: { collected: '2026-12-22' } }])
  assert.equal(x.proposed['place/town-hall#hours'].value, '10:00 to 17:00')
  assert.equal(x.unknown.length, 1)
  assert.equal(observe(r, [o('place/town-hall#hours', 'a'), o('place/town-hall#hours', 'b', 'https://other.example/')], { accept: () => true }).conflicts.length, 1)
  assert.throws(() => observe(r, [{ fact: 'place/town-hall#hours', value: 'x' }]))
})

test('broken references, loops, duplicates and unreadable dates are refused', () => {
  const errors = (c) => compile(town(c), { day }).errors.join('\n')
  assert.match(errors(swap('facts/registry.md', 'place/town-hall#phone', 'place/town-hall#fax')), /does not exist/)
  assert.match(errors({ 'facts/loop.md': '---\nid: place/loop\n---\n## Facts\n| Fact | Value |\n|---|---|\n| a | {{place/loop#b}} |\n| b | {{place/loop#a}} |\n' }), /Loop/)
  assert.match(errors({ 'facts/copy.md': files[HALL] }), /Two entities/)
  assert.match(errors(swap(HALL, '2026-12-10', '2026-02-31')), /not a past date/)
  assert.throws(() => render('{{a/b#c}}', () => undefined))
})

test('an edit changes one row and nothing else', () => {
  const t = edit(files[HALL], 'phone', { value: 'a | b', source: 'https://x.example/' })
  assert.match(t, /\| phone \| a \\\| b \|/)
  assert.equal(read(t).tables.facts[1].value, 'a | b')
  assert.equal(read(t).tables.facts[1].source, 'https://x.example/')
  assert.match(t, /Only the one on the square has a ramp\./)
  assert.equal(read(t).tables.facts[2].value, '9:00 to 17:00')
})

test('copies of a value are found in the pages', () => {
  const m = town()
  assert.deepEqual(copies(m, compile(m, { day })).map((x) => [x.page, x.facts]), [['pages/contact.md', ['place/town-hall#phone']]])
})

test('nothing personal, internal or pending is published', () => {
  const lock = start(); lock.facts['place/town-hall#hours'].proposed = { value: 'secret' }
  const text = JSON.stringify(publish(compile(town(), { day, lock })))
  for (const x of ['registrar', 'Registrar', 'secret', 'Front desk', 'Human resources']) assert.ok(!text.includes(x), x)
})

test('a fact is held once, at the level that knows it, and seen from below', () => {
  const nation = publish(compile(model({ 'ONTOLOGY.md': '---\ncivic_ontology: 1\nname: Country\nscope: country\n---\n', 'f.md': '---\nid: number/emergency\n---\n## Facts\n| Fact | Value | Collected | Every |\n|---|---|---|---|\n| phone | 112 | 2026-12-01 | 90 |\n' }), { day }))
  const local = model(files, { ...pages, 'pages/sos.md': 'Call {{number/emergency#phone}}' }), r = compile(local, { day, parents: [nation] })
  assert.deepEqual(r.errors, [])
  assert.deepEqual([by(r, 'number/emergency#phone').shared, by(r, 'number/emergency#phone').scope], [true, 'country'])
  assert.ok(!plan(r).some((x) => x.facts.includes('number/emergency#phone')))
  const g = gather([{ ...publish(r), scope: 'a', name: 'A' }, { ...publish(r), scope: 'b', name: 'B' }], { name: 'All', scope: 'all', day })
  assert.equal(g.counts.facts, 2 * r.facts.filter((f) => !f.internal).length)
  assert.ok(g.repeated.some((x) => x.value === '01 99 00 12 34'))
  assert.equal(on(g, '2027-01-12').counts.due, g.counts.due + 8)
  assert.match(view(g), /Tenues à plusieurs endroits/)
})

test('two portals that read the same page are told so', () => {
  const portal = (scope) => compile({ name: scope, scope, types: {}, relations: {}, labels: { value: 'Editor <b>' }, entities: [{ id: 'page/1', type: 'page', name: `Exams ${scope}`, facts: [{ name: 'page', value: scope, same: 'https://x.example/exams', source: 'https://x.example/exams', collected: day }], relations: [] }] }, { day })
  const g = gather([portal('a'), portal('b')], { name: 'All', scope: 'all', day })
  assert.deepEqual([g.repeated.length, g.repeated[0].value, g.repeated[0].levels.length], [1, 'Exams a', 2])
  assert.match(view(portal('a')), /Editor &#60;b&#62;</)
})

test('views escape every text and never link to a script', () => {
  const r = compile(town({ [HALL]: files[HALL].replace('9:00 to 17:00', '<img src=x onerror=alert(1)>').replace('https://town.example/town-hall', 'javascript:alert(1)') }), { day })
  const all = view(r) + html(links(r, 'place/town-hall#hours')) + html(rows(r, { lang: 'en' }).nodes)
  assert.ok(!all.includes('<img') && !all.includes('href="javascript'))
  assert.match(view(r, { lang: 'en' }), /Next reading/)
})

test('in a page, a view is made of elements and never parses HTML', () => {
  assert.doesNotMatch(readFileSync(new URL('./view.mjs', import.meta.url), 'utf8'), /innerHTML|outerHTML|insertAdjacentHTML|DOMParser|document\.write/)
})

test('a fact shows when it applies and the words that prove it', () => {
  const m = model({ 'ONTOLOGY.md': '---\ncivic_ontology: 1\nname: T\nscope: t\n---\n', 'facts/a.md': '---\nid: aid/home\n---\n\n## Facts\n\n| Fact | Value | Condition | Quote | Source | Collected |\n|---|---|---|---|---|---|\n| limit | 30 h | alone <b> | at most 30 h | https://a.example/x | 2026-01-01 |\n| limit-2 | 48 h | couple | or 48 h | https://a.example/x | 2026-01-01 |\n' })
  const out = html(rows(compile(m, { day: '2026-01-02' }), { lang: 'en' }).nodes)
  assert.match(out, /When : alone &#60;b&#62;/)
  assert.match(out, /<blockquote>or 48 h<\/blockquote>/)
  assert.doesNotMatch(out, /limit 2/)
})

test('readers see the label of a term, and a preview says that nobody checked it', () => {
  const m = model({ 'ONTOLOGY.md': '---\ncivic_ontology: 1\nname: T\nscope: t\n---\n\n## Relations\n\n| Relation | Label |\n|---|---|\n| s_adresse_a | où s\'adresser |\n', 'facts/a.md': '---\nid: aid/home\n---\n\n## Facts\n\n| Fact | Value | Collected |\n|---|---|---|\n| s_adresse_a-2 | mairie | 2026-01-01 |\n' })
  const out = view({ ...compile(m, { day: '2026-01-02' }), notice: 'Private <preview>' })
  assert.match(out, /où s&#39;adresser/)
  assert.match(out, /Private &#60;preview&#62;/)
})

test('a fact made from a private one ages with it once published', () => {
  const m = model({ 'ONTOLOGY.md': '---\ncivic_ontology: 1\nname: T\nscope: t\n---\n', 'facts/a.md': '---\nid: place/hall\n---\n\n## Facts\n\n| Fact | Value | Collected | Every | Visibility |\n|---|---|---|---|---|\n| line | 01 99 | 2026-01-01 | 10 | internal |\n| contact | Call {{place/hall#line}} | | | |\n' })
  const p = publish(compile(m, { day: '2026-01-02' }))
  assert.deepEqual(p.facts.map((f) => [f.id, f.state, f.next]), [['place/hall#contact', 'current', '2026-01-11']])
  assert.equal(on(p, '2026-01-11').facts[0].state, 'current')
  assert.equal(on(p, '2026-01-12').facts[0].state, 'due')
})

test('a coming value shows its first day, and an ended one stops by itself', () => {
  const m = model({ 'ONTOLOGY.md': '---\ncivic_ontology: 1\nname: T\nscope: t\nevery: 90\n---\n', 'facts/a.md': '---\nid: place/pool\n---\n\n## Faits\n\n| Fait | Valeur | Applicable du | Applicable jusqu’au | Source | Collecté le |\n|---|---|---|---|---|---|\n| tarif | 4 € | | 2026-12-31 | https://a.example/ | 2026-12-10 |\n| tarif-2 | 5 € | 2027-01-01 | | https://a.example/ | 2026-12-10 |\n' })
  const p = publish(compile(m, { day: '2026-12-26' })), states = (r) => r.facts.map((f) => f.state)
  assert.deepEqual(states(p), ['current', 'coming'])
  assert.deepEqual(states(on(p, '2027-01-01')), ['ended', 'due'])
  const out = html(rows(p).nodes)
  assert.match(out, /À partir du 1 janv\. 2027/)
  assert.match(out, /À venir/)
  assert.match(out, /Jusqu’au 31 déc\. 2026/)
})
