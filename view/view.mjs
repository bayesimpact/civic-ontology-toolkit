// Civic Ontology. Bayes Impact, MIT License.
// The default views of a report: the summary, what each fact touches, what to do. One file, no dependency.
// In a page: <civic-ontology src="/civic.json"></civic-ontology> and this file as a module. No text from a report is ever read as HTML.
import { OPEN, STATES, on } from './engine.mjs'

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`)
const flat = (s) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()

// A view is a tree of plain nodes. html() writes it for a server, dom() makes elements in a page. A text stays a text in both.
const h = (tag, attrs, ...kids) => ({ tag, attrs: Object.entries(attrs || {}).filter(([, v]) => v !== undefined && v !== false), kids: kids.flat(9).filter((k) => k || k === 0) })
/** A node, or a list of nodes, as escaped HTML. */
export const html = (n) => (Array.isArray(n) ? n.map(html).join('') : !n?.tag ? esc(n) : `<${n.tag}${n.attrs.map(([k, v]) => (v === true ? ` ${k}` : ` ${k}="${esc(v)}"`)).join('')}>${n.tag === 'input' ? '' : `${html(n.kids)}</${n.tag}>`}`)
/** A node as an element of the page. */
export function dom(n) {
  if (!n.tag) return document.createTextNode(String(n))
  const e = ['svg', 'path'].includes(n.tag) ? document.createElementNS('http://www.w3.org/2000/svg', n.tag) : document.createElement(n.tag)
  for (const [k, v] of n.attrs) e.setAttribute(k, v === true ? '' : v)
  e.append(...n.kids.map(dom))
  return e
}
const link = (u, t) => (/^(https?:\/\/|\/(?!\/))/.test(u) ? h('a', { href: u }, t) : t)
const parts = (u) => { try { const x = new URL(u), p = decodeURIComponent(x.pathname).replace(/\/$/, ''); return [x.hostname.replace(/^www\./, ''), p.split('/').pop().replace(/[-_]+/g, ' ')] } catch { return [u, ''] } }
const one = (n, unit) => (n > 1 ? unit : unit.replace(/s\b/g, ''))
const said = (name) => name.replace(/-\d+$/, '').replace(/[-_]/g, ' ') // delay-2 is the second value of delay
const short = (u) => parts(u).filter(Boolean).join(', ')

export const WORDS = {
  fr: {
    locale: 'fr-FR', states: { missing: 'Manquante', conflict: 'Contradictoire', differs: 'La source a changé', dependency: 'Fait lié modifié', ended: 'Terminée', due: 'À mettre à jour', undated: 'Sans date', coming: 'À venir', current: 'À jour', archive: 'Archive' },
    act: { missing: 'Trouver la valeur et sa source.', conflict: 'Deux sources disent autre chose. Choisir la bonne.', differs: 'Comparer avec la source, puis accepter ou refuser.', dependency: 'Un fait dont celui-ci dépend a changé. Le relire.', due: 'Relire la source.', undated: 'Donner une date de collecte ou un rythme.' },
    tabs: ['Récapitulatif', 'Liens', 'À faire'], info: 'Information', value: 'Valeur', source: 'Source', collected: 'Collectée le', checked: 'Vérifiée le', every: 'Surveillance', next: 'Prochaine lecture', state: 'État', shown: 'Affichée sur',
    days: (n) => (n === 1 ? 'Tous les jours' : `Tous les ${n} jours`), never: 'Non surveillée', none: 'Non renseignée', never_checked: 'Pas encore', now: 'Maintenant', pages: (n) => (n ? `${n.toLocaleString('fr-FR')} page${n > 1 ? 's' : ''}` : 'Aucune page'), facts: (n, u) => `${n.toLocaleString('fr-FR')} ${one(n, u)}`,
    search: 'Chercher une information', all: 'Tous les états', more: 'Afficher la suite', shared: 'Tenue au niveau', stands: 'Dépend de', made: 'Composée depuis', then: 'Si elle change', recomputed: 'Recalculée seule', recheck: 'À relire', rebuilt: 'Page refaite', others: (n) => `et ${n.toLocaleString('fr-FR')} autres`,
    choose: 'Information', nothing: 'Rien n’en dépend pour l’instant.', done: 'Rien à faire aujourd’hui.', empty: 'Aucune information ne correspond.', changed: 'Modifiée le', unit: 'informations', summary: (c, d, u) => `${c.facts.toLocaleString('fr-FR')} ${one(c.facts, u)} au ${d}. ${c.open ? `${c.open.toLocaleString('fr-FR')} à traiter.` : 'Rien à traiter aujourd’hui.'}`,
    levels: 'Portails', level: 'Portail', open: 'À traiter', last: 'Dernière collecte', repeated: 'Tenues à plusieurs endroits', repeatedNote: 'La même information est tenue dans plusieurs portails. La garder une seule fois au niveau commun évite les oublis.', held: (n) => `Dans ${n} portails :`, made_by: 'Fait avec Civic Ontology, Bayes Impact. Code sous licence MIT.', detail: 'Détail', source_says: 'La source dit', when: 'Quand', starts: 'À partir du', ends: 'Jusqu’au', proof: 'Extrait de la page',
  },
  en: {
    locale: 'en-GB', states: { missing: 'Missing', conflict: 'Conflicting', differs: 'Source changed', dependency: 'Linked fact changed', ended: 'Ended', due: 'Due for update', undated: 'No date', coming: 'Coming', current: 'Up to date', archive: 'Archive' },
    act: { missing: 'Find the value and its source.', conflict: 'Two sources disagree. Choose the right one.', differs: 'Compare with the source, then accept or refuse.', dependency: 'A fact this one depends on has changed. Review it.', due: 'Read the source again.', undated: 'Add a collection date or a frequency.' },
    tabs: ['Summary', 'Links', 'To do'], info: 'Information', value: 'Value', source: 'Source', collected: 'Collected', checked: 'Checked', every: 'Monitoring', next: 'Next reading', state: 'State', shown: 'Shown on',
    days: (n) => (n === 1 ? 'Every day' : `Every ${n} days`), never: 'Not monitored', none: 'Not recorded', never_checked: 'Not yet', now: 'Now', pages: (n) => (n ? `${n.toLocaleString('en-GB')} page${n > 1 ? 's' : ''}` : 'No page'), facts: (n, u) => `${n.toLocaleString('en-GB')} ${one(n, u)}`,
    search: 'Search for a fact', all: 'All states', more: 'Show more', shared: 'Held at level', stands: 'Depends on', made: 'Made from', then: 'If it changes', recomputed: 'Recomputed', recheck: 'To review', rebuilt: 'Page rebuilt', others: (n) => `and ${n.toLocaleString('en-GB')} more`,
    choose: 'Fact', nothing: 'Nothing depends on it yet.', done: 'Nothing to do today.', empty: 'No fact matches.', changed: 'Changed', unit: 'facts', summary: (c, d, u) => `${c.facts.toLocaleString('en-GB')} ${one(c.facts, u)} on ${d}. ${c.open ? `${c.open.toLocaleString('en-GB')} to handle.` : 'Nothing to handle today.'}`,
    levels: 'Portals', level: 'Portal', open: 'To handle', last: 'Last collection', repeated: 'Held in several places', repeatedNote: 'The same value is written in several portals. Holding it once at the shared level avoids missed updates.', held: (n) => `In ${n} portals:`, made_by: 'Made with Civic Ontology, Bayes Impact. Code under the MIT License.', detail: 'Details', source_says: 'The source says', when: 'When', starts: 'From', ends: 'Until', proof: 'Passage of the page',
  },
}

const TONE = { missing: 'bad', conflict: 'bad', differs: 'bad', dependency: 'warn', ended: 'mute', due: 'warn', undated: 'mute', coming: 'mute', current: 'good', archive: 'mute' }
const tools = (report, lang) => {
  const w = { ...(WORDS[lang] || WORDS.fr), ...report.labels }, names = new Map((report.entities || []).map((e) => [e.id, e.name])), by = new Map((report.facts || []).map((f) => [f.id, f]))
  const day = (d) => (d ? new Date(`${d}T00:00:00Z`).toLocaleDateString(w.locale, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }) : '')
  const entity = (id) => names.get(id) || by.get(id)?.entity_name || id.split('/').pop().replace(/-/g, ' ')
  const term = (n) => report.words?.[n.replace(/-\d+$/, '')]?.label || said(n)
  const label = (id) => { const [e, f] = id.split('#'); return f ? `${entity(e)}, ${term(f)}` : entity(e) }
  const badge = (s) => h('span', { class: `co-state co-${TONE[s]}` }, w.states[s])
  const num = (n) => n.toLocaleString(w.locale)
  return { w, by, day, entity, term, label, badge, num }
}
const applies = (f, w, day) => [f.condition && `${w.when} : ${f.condition}`, f.starts && `${w.starts} ${day(f.starts)}`, f.ends && `${w.ends} ${day(f.ends)}`].filter(Boolean).join('. ')
const between = (l, sep) => l.flatMap((x, i) => (i ? [sep, x] : [x]))
const cell = (t, kids, cls) => h('td', { 'data-t': t, class: cls }, kids)
const table = (heads, body) => h('div', { class: 'co-scroll' }, h('table', { class: 'co-table' }, h('thead', null, h('tr', null, heads.map((t) => h('th', { scope: 'col' }, t)))), h('tbody', null, body)))

/** The bar of states, the same everywhere. */
const bar = (counts, { w, num }) => h('ul', { class: 'co-bar' }, STATES.filter((s) => counts[s]).map((s) => h('li', { class: `co-${TONE[s]}` }, `${w.states[s]} `, h('strong', null, num(counts[s])))))

/** The rows of the summary: { nodes, total, shown }. */
export function rows(report, { lang = 'fr', query = '', state = '', limit = 50 } = {}) {
  const { w, day, entity, term, label, badge } = tools(report, lang), q = flat(query), em = (t) => h('em', null, t)
  const l = report.facts.filter((f) => (!state || f.state === state) && (!q || flat(`${label(f.id)} ${f.value} ${f.condition || ''} ${f.source}`).includes(q))).sort((a, b) => STATES.indexOf(a.state) - STATES.indexOf(b.state) || b.pages.length - a.pages.length)
  const nodes = l.slice(0, limit).map((f) => {
    const more = [
      f.shared && `${w.shared} ${f.scope}`, f.proposed && [`${w.source_says} : `, h('strong', null, f.proposed.value || w.none)], f.changed && `${w.changed} ${day(f.changed)}`,
      f.from.length && `${w.made} ${f.from.map(label).join(', ')}`, f.depends.length && `${w.stands} ${f.depends.map(label).join(', ')}`, f.holder,
    ].filter(Boolean)
    const [host, page] = f.source ? parts(f.source) : []
    return h('tr', null,
      h('th', { scope: 'row' }, h('span', null, entity(f.entity)), !f.entity.startsWith(`${f.name}/`) && h('small', null, term(f.name))),
      cell(w.value, [f.value || em(w.none), applies(f, w, day) && h('small', { class: 'co-when' }, applies(f, w, day)), f.quote && h('details', null, h('summary', null, w.proof), h('blockquote', null, f.quote)), more.length > 0 && h('small', null, between(more, '. '))]),
      cell(w.source, f.source ? [link(f.source, host), h('small', null, page)] : em(w.none), 'co-url'),
      cell(w.collected, day(f.collected) || em(w.none)), cell(w.checked, day(f.checked) || em(w.never_checked)), cell(w.every, f.every ? w.days(f.every) : w.never),
      cell(w.next, !f.next ? '–' : f.next <= report.day ? w.now : day(f.next)), cell(w.shown, w.pages(f.pages.length)), cell(w.state, badge(f.state)))
  })
  return { nodes, total: l.length, shown: nodes.length }
}

/** One fact, what it stands on, and what follows if it changes. */
export function links(report, id, { lang = 'fr', max = 7 } = {}) {
  const { w, by, day, label, badge } = tools(report, lang), f = by.get(id)
  if (!f) return h('p', null, w.empty)
  const left = [...new Set([...f.from, ...f.depends])].map((x) => [label(x), f.from.includes(x) ? w.made : w.stands, 'fact'])
  if (f.source) left.unshift([short(f.source), w.source, 'source', f.source])
  const all = [...f.impacts.map((x) => [label(x), by.get(x)?.from.includes(id) ? w.recomputed : w.recheck, 'fact']), ...f.pages.map((p) => [report.pages[p].title, w.rebuilt, 'page', report.pages[p].url])]
  const right = all.slice(0, max)
  if (all.length > max) right.push([w.others(all.length - max), '', 'rest'])
  const height = Math.max(left.length, right.length, 1) * 58, mid = height / 2, y = (i, n) => (height - n * 58) / 2 + i * 58 + 29
  const curves = (n, after) => h('svg', { viewBox: `0 0 100 ${height}`, height, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, Array.from({ length: n }, (_, i) => h('path', { d: after ? `M0 ${mid}C50 ${mid} 50 ${y(i, n)} 100 ${y(i, n)}` : `M0 ${y(i, n)}C50 ${y(i, n)} 50 ${mid} 100 ${mid}` })))
  const list = (l, title) => h('ul', { 'aria-label': title }, l.map(([t, s, k, u]) => h('li', { class: `co-${k}` }, h('span', null, u ? link(u, t) : t), s && h('small', null, s))))
  return h('div', { class: 'co-links' }, list(left, w.stands), curves(left.length, false), h('div', { class: 'co-heart' }, h('strong', null, f.value || w.none), h('span', null, label(id)), applies(f, w, day) && h('small', null, applies(f, w, day)), badge(f.state)), curves(right.length, true), right.length ? list(right, w.then) : h('p', null, w.nothing))
}

/** What to do, by state. A list of nodes. */
export function todo(report, { lang = 'fr', max = 12 } = {}) {
  const { w, label } = tools(report, lang), l = STATES.filter((s) => OPEN.has(s)).map((s) => [s, report.facts.filter((f) => f.state === s && !f.shared)]).filter(([, x]) => x.length)
  if (!l.length) return [h('p', null, w.done)]
  return l.map(([s, x]) => h('section', { class: `co-todo co-${TONE[s]}` }, h('h3', null, `${w.states[s]} `, h('span', null, w.facts(x.length, w.unit))), h('p', null, w.act[s]),
    h('ul', null, x.sort((a, b) => b.pages.length - a.pages.length).slice(0, max).map((f) => h('li', null, h('strong', null, label(f.id)), ' ', f.source && link(f.source, short(f.source)),
      h('small', null, f.proposed && `${f.value} → ${f.proposed.value || w.none}. `, w.pages(f.pages.length), f.holder && `. ${f.holder}`)))),
    x.length > max && h('p', null, w.others(x.length - max))))
}

/** The level above: one line per portal, then what several of them hold separately. A list of nodes. */
export function gathered(report, { lang = 'fr', max = 30 } = {}) {
  const { w, day, num } = tools(report, lang), names = new Map(report.levels.map((l) => [l.scope, l.name]))
  const line = (l) => h('tr', null, h('th', { scope: 'row' }, l.url ? link(l.url, l.name) : l.name), cell(w.info, num(l.counts.facts)), cell(w.last, day(l.collected) || w.none), cell(w.next, !l.next ? '–' : l.next <= report.day ? w.now : day(l.next)), cell(w.open, h('span', { class: `co-state co-${l.counts.open ? 'warn' : 'good'}` }, num(l.counts.open))))
  return [
    table([w.level, w.info, w.last, w.next, w.open], report.levels.map(line)),
    report.note && h('p', null, report.note),
    report.repeated.length > 0 && h('section', { class: 'co-todo' }, h('h3', null, `${w.repeated} `, h('span', null, w.facts(report.repeated.length, w.unit))), h('p', null, w.repeatedNote),
      h('ul', null, report.repeated.slice(0, max).map((r) => h('li', null, h('strong', null, r.source ? link(r.source, r.value) : r.value), h('small', null, `${w.held(r.levels.length)} ${r.levels.slice(0, 4).map((x) => names.get(x.scope) || x.scope).join(', ')}${r.levels.length > 4 ? ` ${w.others(r.levels.length - 4)}` : ''}`))))),
  ].filter(Boolean)
}

function whole(report, { lang = 'fr' } = {}) {
  const t = tools(report, lang), { w, day, label } = t, head = [report.notice && h('p', { class: 'co-notice', role: 'note' }, report.notice), h('p', { class: 'co-sum' }, w.summary(report.counts, day(report.day), w.unit)), bar(report.counts, t)], foot = h('p', { class: 'co-foot' }, w.made_by)
  if (report.levels) return h('div', { class: 'co' }, head, gathered(report, { lang }), foot)
  const r = rows(report, { lang }), panel = (i, ...kids) => h('section', { 'data-panel': i, role: 'tabpanel', 'aria-label': w.tabs[i] }, kids), option = (value, name) => h('option', { value }, name)
  const pick = report.facts.filter((f) => f.impacts.length || f.pages.length).sort((a, b) => b.pages.length + b.impacts.length * 3 - a.pages.length - a.impacts.length * 3)
  return h('div', { class: 'co' }, head,
    h('div', { class: 'co-tabs', role: 'tablist', hidden: true }, w.tabs.map((name, i) => h('button', { type: 'button', role: 'tab', 'aria-selected': String(!i), 'data-tab': i, tabindex: i ? -1 : 0 }, name))),
    panel(0,
      h('div', { class: 'co-tools', hidden: true }, h('label', null, w.search, h('input', { type: 'search', 'data-q': '' })), h('label', null, w.state, h('select', { 'data-s': '' }, option('', w.all), STATES.filter((s) => report.counts[s]).map((s) => option(s, w.states[s])))), h('span', { role: 'status', 'data-n': '' }, w.facts(r.total, w.unit))),
      table([w.info, w.value, w.source, w.collected, w.checked, w.every, w.next, w.shown, w.state], r.nodes),
      h('button', { type: 'button', class: 'co-more', 'data-more': '', hidden: r.shown >= r.total }, w.more)),
    panel(1, pick.length ? [h('div', { class: 'co-tools', hidden: true }, h('label', null, w.choose, h('select', { 'data-f': '' }, pick.slice(0, 400).map((f) => option(f.id, label(f.id)))))), h('div', { 'data-links': '' }, links(report, pick[0].id, { lang }))] : h('p', null, w.nothing)),
    panel(2, todo(report, { lang })), foot)
}

/** The whole view as HTML, for a server or a build. Everything can be read without a script. */
export const view = (report, o) => html(whole(report, o))

/** The whole view as elements, in a page. No HTML is parsed. */
export function mount(root, report, o) { root.replaceChildren(dom(whole(report, o))); wake(root, report, o) }

/** Makes a written view interactive: search, filter, tabs. */
export function wake(root, report, { lang = 'fr' } = {}) {
  if (report.levels) return
  const $ = (s) => root.querySelector(s), tabs = [...root.querySelectorAll('[data-tab]')], panels = [...root.querySelectorAll('[data-panel]')], { w } = tools(report, lang)
  let limit = 50
  const open = (i, focus) => { tabs.forEach((t, k) => { t.setAttribute('aria-selected', k === i); t.tabIndex = k === i ? 0 : -1 }); panels.forEach((p, k) => { p.hidden = k !== i }); if (focus) tabs[i].focus() }
  tabs.forEach((t, i) => { t.onclick = () => open(i); t.onkeydown = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); open((i + d + tabs.length) % tabs.length, true) } } })
  const draw = () => { const r = rows(report, { lang, query: $('[data-q]').value, state: $('[data-s]').value, limit }); $('tbody').replaceChildren(...(r.total ? r.nodes : [h('tr', null, h('td', { colspan: 9 }, w.empty))]).map(dom)); $('[data-n]').textContent = w.facts(r.total, w.unit); $('[data-more]').hidden = r.shown >= r.total }
  $('[data-q]').oninput = $('[data-s]').onchange = () => { limit = 50; draw() }
  $('[data-more]').onclick = () => { limit += 100; draw() }
  if ($('[data-f]')) $('[data-f]').onchange = (e) => { $('[data-links]').replaceChildren(dom(links(report, e.target.value, { lang }))) }
  for (const x of root.querySelectorAll('.co-tabs, .co-tools')) x.hidden = false
  open(0)
}

if (typeof customElements !== 'undefined' && !customElements.get('civic-ontology')) {
  customElements.define('civic-ontology', class extends HTMLElement {
    async connectedCallback() {
      const lang = WORDS[this.lang || document.documentElement.lang] ? this.lang || document.documentElement.lang : 'fr'
      try {
        const r = await fetch(this.getAttribute('src'))
        if (!r.ok) throw new Error(r.status)
        mount(this, on(await r.json(), new Date().toISOString().slice(0, 10)), { lang })
      } catch { this.textContent = lang === 'en' ? 'This summary is not available right now.' : 'Ce récapitulatif n’est pas disponible pour le moment.' }
    }
  })
}
