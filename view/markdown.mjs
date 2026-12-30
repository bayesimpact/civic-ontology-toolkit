// Civic Ontology. Bayes Impact, MIT License.
// Reads and edits the Markdown files described in SPEC.md. No dependency, no network.

const COLUMNS = {
  fact: 'name', fait: 'name', value: 'value', valeur: 'value', source: 'source', collected: 'collected', 'collecté le': 'collected',
  checked: 'checked', 'vérifié le': 'checked', every: 'every', 'tous les': 'every', holder: 'holder', 'tenu par': 'holder',
  'depends on': 'depends', 'dépend de': 'depends', visibility: 'visibility', visibilité: 'visibility',
  relation: 'relation', to: 'to', vers: 'to', type: 'type', meaning: 'meaning', sens: 'meaning', inverse: 'inverse', label: 'label', libellé: 'label', personal: 'personal', personnel: 'personal',
  'applies from': 'starts', 'applicable du': 'starts', 'applies until': 'ends', 'applicable jusqu’au': 'ends', "applicable jusqu'au": 'ends',
  condition: 'condition', quote: 'quote', extrait: 'quote', status: 'status', statut: 'status', parent: 'parent', on: 'on', sur: 'on',
}
const SECTIONS = { facts: 'facts', faits: 'facts', relations: 'relations', types: 'types' }
export const REF = /\{\{\s*([\p{L}\p{N}_./-]+#[\p{L}\p{N}_.-]+)\s*\}\}/gu

const cells = (line) => line.trim().replace(/^\||(?<!\\)\|$/g, '').split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, '|'))
const cell = (v) => String(v ?? '').replace(/\s*\n\s*/g, ' ').replace(/\|/g, '\\|')
const list = (s) => (s ? s.split(',').map((x) => x.trim()).filter(Boolean) : [])

/** "30", "30 days" or "never" → 30, 30, null. Absent → undefined, so that the level above decides. */
export function days(s) {
  if (s === undefined || s === '') return undefined
  if (/^(never|jamais|archive)$/i.test(s)) return null
  const n = Number(String(s).match(/^(\d+)(?:\s*(?:days?|jours?|d|j))?$/i)?.[1])
  if (!(n > 0)) throw new Error(`Unreadable frequency: ${s}`)
  return n
}

/** A file → its header, its body and its known tables, each row with its line number. */
export function read(text) {
  const lines = text.replace(/\r\n/g, '\n').split('\n'), head = {}, tables = {}
  let i = 0
  if (lines[0] === '---') {
    for (i = 1; i < lines.length && lines[i] !== '---'; i++) {
      const m = lines[i].match(/^([\w-]+):\s*(.*)$/)
      if (m) head[m[1]] = m[2].replace(/^(["'])(.*)\1$/, '$2').trim()
      else if (lines[i].trim() && !lines[i].startsWith('#')) throw new Error(`Unreadable header line: ${lines[i]}`)
    }
    if (i === lines.length) throw new Error('Header is not closed')
    i++
  }
  const start = i
  for (let section = null, columns = null; i < lines.length; i++) {
    const title = lines[i].match(/^#{1,6}\s+(.*)$/)
    if (title) { section = SECTIONS[title[1].trim().toLowerCase()] || null; columns = null; continue }
    if (!section || !lines[i].trim().startsWith('|')) { columns = null; continue }
    if (!columns) {
      columns = cells(lines[i]).map((c) => COLUMNS[c.toLowerCase()])
      const unknown = cells(lines[i]).filter((_, k) => !columns[k])
      if (unknown.length) throw new Error(`Unknown column: ${unknown.join(', ')}`)
      if (!/^[\s|:-]+$/.test(lines[i + 1] || '')) throw new Error(`Table without a separator under ${section}`)
      i++
      continue
    }
    const values = cells(lines[i])
    if (values.length !== columns.length) throw new Error(`Line ${i + 1}: ${values.length} cells for ${columns.length} columns`)
    ;(tables[section] ||= []).push({ line: i, columns, ...Object.fromEntries(columns.map((c, k) => [c, values[k]])) })
  }
  return { head, tables, body: lines.slice(start).join('\n') }
}

/** Markdown files → the model the engine reads. `files` and `pages` map a path to its text. */
export function model(files, pages = {}) {
  const out = { name: '', scope: '', types: {}, relations: {}, entities: [], pages: [] }
  for (const [path, text] of Object.entries(files)) {
    let f
    try { f = read(text) } catch (e) { throw new Error(`${path}: ${e.message}`) }
    if (f.head.civic_ontology) {
      Object.assign(out, { name: f.head.name || '', scope: f.head.scope || '', url: f.head.url, language: f.head.language, every: days(f.head.every), root: path })
      for (const t of f.tables.types || []) out.types[t.type] = { meaning: t.meaning || '', every: days(t.every), holder: t.holder || undefined, personal: /^(yes|oui)$/i.test(t.personal || '') }
      for (const r of f.tables.relations || []) out.relations[r.relation] = { inverse: r.inverse || '', meaning: r.meaning || '', ...(r.label ? { label: r.label } : {}) }
      continue
    }
    if (!f.head.id) continue
    const h = f.head
    out.entities.push({
      id: h.id, type: h.type || h.id.split('/')[0], name: h.name || h.id, holder: h.holder || undefined, every: days(h.every), source: h.source || undefined, visibility: h.visibility || undefined, draft: h.status === 'draft', path,
      facts: (f.tables.facts || []).map((r) => ({ name: r.name, value: r.value, source: r.source || undefined, collected: r.collected || undefined, checked: r.checked || undefined, every: days(r.every), holder: r.holder || undefined, visibility: r.visibility || undefined, condition: r.condition || undefined, starts: r.starts || undefined, ends: r.ends || undefined, quote: r.quote || undefined, status: r.status || undefined, depends: list(r.depends) })),
      relations: (f.tables.relations || []).map((r) => ({ word: r.relation, to: r.to })),
    })
  }
  for (const [path, text] of Object.entries(pages)) out.pages.push({ url: path, title: (text.match(/^title:\s*(.+)$/m) || text.match(/^#\s+(.+)$/m))?.[1] || path, text })
  return out
}

/** Changes cells of one fact and leaves every other character of the file as it was. A missing column is added. */
export function edit(text, name, patch) {
  const row = read(text).tables.facts?.find((r) => r.name === name)
  if (!row) throw new Error(`No fact named ${name}`)
  const lines = text.replace(/\r\n/g, '\n').split('\n')
  const LABEL = { value: 'Value', source: 'Source', collected: 'Collected', checked: 'Checked', every: 'Every', depends: 'Depends on' }
  const write = (i, values) => { lines[i] = `| ${values.join(' | ')} |` }
  let top = row.line
  while (lines[top - 1]?.trim().startsWith('|')) top--
  const columns = [...row.columns]
  for (const k of Object.keys(patch)) if (!columns.includes(k)) {
    if (!LABEL[k]) throw new Error(`Unknown column: ${k}`)
    columns.push(k)
    for (let i = top; lines[i]?.trim().startsWith('|'); i++) write(i, [...cells(lines[i]).map(cell), i === top ? LABEL[k] : i === top + 1 ? '---' : ''])
  }
  const now = cells(lines[row.line])
  write(row.line, columns.map((c, k) => cell(c in patch ? patch[c] : now[k])))
  return lines.join('\n')
}

/** Replaces {{entity#fact}} in a page by the current value. An unknown reference stops the build. */
export function render(text, valueOf) {
  return text.replace(REF, (_, id) => {
    const v = valueOf(id)
    if (v === undefined || v === '') throw new Error(`Unknown or empty fact: ${id}`)
    return v
  })
}
