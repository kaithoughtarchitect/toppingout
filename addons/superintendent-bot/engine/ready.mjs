#!/usr/bin/env node
// The Superintendent runs this as the last thing before it asks the owner for their go:
//
//   node ready.mjs <commission>
//
// It says whether the charter can be granted as it stands, and prints what the owner has to see. It grants nothing, and
// writes down only which plan it printed (shown.json). The guard notes that it ran, and the owner's go in that chat grants
// the plan that was printed, as long as nothing in it has changed since (engine/hook.mjs).
import { join } from 'node:path'
import { grantable, homeOf, loadConfig, nowIso, writeJson } from './crew.mjs'

const at = process.argv.indexOf('--home'), words = process.argv.slice(2).filter((_, n) => at < 0 || (n + 2 !== at && n + 2 !== at + 1))
try {
  const cfg = loadConfig(homeOf(process.argv, import.meta.url)), g = grantable(cfg, words[0])
  if (!g.ok) throw new Error(`Not ready, so don't ask yet: ${g.why}`)
  writeJson(join(cfg.home, 'shown.json'), { slug: g.slug, at: nowIso(), commit: g.commit, mark: g.mark })
  const { from, was, is } = g.again ?? {}, text = `git diff ${from} ${g.commit} -- ${g.charter}`
  const changed = !from ? [] : !was ? [`Different from what they last said go to: the charter of that go (${from}) can't be read here, so tell them from the words log what changed.`, '']
    : ['Different from what they last said go to (- as it was, + as it is now). Begin with this, in plain words:', '', ...(was.length + is.length ? [...was.map((l) => `  - ${l}`), ...is.map((l) => `  + ${l}`)] : ['  Nothing in the goals, the money, who merges and what each merge waits for.']), '', `The rest of the charter's text (who builds, what they keep): \`${text}\``, '',
      'A change of who merges, or of a step left out, that doesn\'t show here isn\'t in the line the guard reads: a note beside that line changes nothing. Put it into the line itself, commit, record that commit, and run this again.', '']
  console.log(['Ready. Nothing is granted yet. Show the owner this in plain words, with who builds each job and any step left out, as the charter has them:', '',
    ...g.plan, '', ...changed,
    'The goals and budgets are the record\'s. If the charter has other figures, put the record right and run this again.',
    'Then end your message with this line, word for word, and end your turn. It is all they have to answer, so give them no grant line to paste:', '', g.line].join('\n'))
} catch (e) { console.error(e.message.split('\n')[0]); process.exitCode = 1 }
