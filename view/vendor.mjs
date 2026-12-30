#!/usr/bin/env node
// Civic Ontology. Bayes Impact, MIT License.
// Copies the toolkit into a project that cannot install it, with its license and the fingerprint of each file.
//   node view/vendor.mjs <project>/civic          copy
//   node view/vendor.mjs <project>/civic --check  exit 1 if a copy was edited there, or is behind this version
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const HERE = join(import.meta.dirname, '..'), [out, flag] = process.argv.slice(2), FILES = { 'markdown.mjs': 'view/markdown.mjs', 'engine.mjs': 'view/engine.mjs', 'view.mjs': 'view/view.mjs', 'view.css': 'view/view.css', LICENSE: 'LICENSE' }
if (!out) { console.error('vendor.mjs needs an output folder'); process.exit(2) }
const sha = (b) => createHash('sha256').update(b).digest('hex'), { version } = JSON.parse(readFileSync(join(HERE, 'package.json'), 'utf8'))
if (flag === '--check') {
  const origin = JSON.parse(readFileSync(join(out, 'origin.json'), 'utf8')), wrong = Object.entries(FILES).filter(([f, s]) => !existsSync(join(out, f)) || sha(readFileSync(join(out, f))) !== sha(readFileSync(join(HERE, s)))).map(([f]) => f)
  console.log(wrong.length ? `Different from version ${version}: ${wrong.join(', ')}` : `Same as version ${origin.version}`)
  process.exitCode = wrong.length ? 1 : 0
} else {
  mkdirSync(out, { recursive: true })
  for (const [f, s] of Object.entries(FILES)) writeFileSync(join(out, f), readFileSync(join(HERE, s)))
  writeFileSync(join(out, 'origin.json'), JSON.stringify({ name: 'Civic Ontology', publisher: 'Bayes Impact', license: 'MIT', version, note: 'Copied by view/vendor.mjs. Edit the source repository, never this copy.', files: Object.fromEntries(Object.entries(FILES).map(([f, s]) => [f, sha(readFileSync(join(HERE, s)))])) }, null, 1) + '\n')
  console.log(`Version ${version} copied to ${out}`)
}
