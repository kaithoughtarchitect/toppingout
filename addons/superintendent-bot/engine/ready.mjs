#!/usr/bin/env node
// The Superintendent runs this as the last thing before it asks the owner for their go:
//
//   node ready.mjs <commission>
//
// It says whether the charter can be granted as it stands, and prints what the owner has to see. It grants nothing and
// writes nothing. The guard notes which charter the question is about, and the owner's go in that chat grants that one, as
// long as it hasn't changed since (engine/hook.mjs).
import { grantable, homeOf, hosted, loadConfig, mergingReads, readRecord } from './crew.mjs'

const at = process.argv.indexOf('--home'), words = process.argv.slice(2).filter((_, n) => at < 0 || (n + 2 !== at && n + 2 !== at + 1))
try {
  const cfg = loadConfig(homeOf(process.argv, import.meta.url)), g = grantable(cfg, words[0])
  if (!g.ok) throw new Error(`Not ready, so don't ask yet: ${g.why}`)
  const c = readRecord(cfg, g.slug), merging = mergingReads(cfg, g.slug), { extras, testing } = c.budgets
  const line = (k, v) => `  ${k.padEnd(12)}${v}`
  console.log(['Ready. Nothing is granted yet. Show the owner this in plain words, with who builds each job and any step left out, as the charter has them:', '',
    line('Commission', `${c.name} (${c.slug}): ${c.outcome}`),
    ...c.goals.map((x, n) => line(n ? '' : 'Goals', `${x.id}. ${x.name}: ${x.start} -> ${x.target} ${x.unit} (${x.how})`)),
    line('Budgets', `spend cap ${extras.limit}, rehearsals ${testing.limit}`),
    line('Merging', !hosted(cfg) ? 'not possible here: this project has no repository on GitHub, and code lands only through a pull request there. Branches can be built and pushed'
      : merging === 'covered by the grant' ? 'by itself, once every check has passed' : merging.replace(/^for the owner/, 'yours')),
    line('Charter', `${g.charter} @ ${g.commit}`), '',
    'The goals and budgets are the record\'s. If the charter has other figures, put the record right and run this again.',
    'Then end your message with this line, word for word, and end your turn. It is all they have to answer, so give them no grant line to paste:', '', g.line].join('\n'))
} catch (e) { console.error(e.message.split('\n')[0]); process.exitCode = 1 }
