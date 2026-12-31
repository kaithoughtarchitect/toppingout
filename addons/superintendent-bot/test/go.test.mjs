// The owner starts, changes and moves a commission by saying go, with no line to paste: Topping Out's real hook and tool.
import { after, beforeEach, test } from 'node:test'
import assert from 'node:assert/strict'
import { appendFileSync, cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { asksForGo, isGo, standing } from '../engine/message.mjs'
import { project, script, slash } from './helpers.mjs'

const p = project({ grant: false })
after(() => p.done())
const CHAT = 'chat-1', RUN = '[Orca sent this automation run. No person sent a new message.]'
const hook = (use, input, { session = 's1', chat = CHAT } = {}) => { const r = script('engine/hook.mjs', [...use, '--home', p.home], { input: { session_id: session, cwd: p.bot, transcript_path: 'none', ...input }, env: { ORCA_AGENT_SESSION_ID: chat } }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out.trim() }
const say = (prompt, o, more) => hook(['prompt'], { prompt, ...more }, o)
const bash = (command, o, more) => { const out = hook(['guard'], { tool_name: 'Bash', tool_input: { command }, ...more }, o); return out ? JSON.parse(out).hookSpecificOutput.permissionDecisionReason : null }
const ends = (last, o, more) => hook(['state', 'Stop'], { background_tasks: [], last_assistant_message: last, ...more }, o)
const ready = (slug = 'demo') => script('engine/ready.mjs', [...(slug ? [slug] : []), '--home', p.home])
const READY = `node "${slash(p.home)}/engine/ready.mjs" demo`
/** What the Superintendent does to ask: it runs ready.mjs (the guard sees that, and then it runs), shows the plan, and its turn ends. */
const check = (o) => { assert.equal(bash(READY, o), null); return ready() }
const ask = (o) => { check(o); ends('Here is the plan. Say "go" to start.', o) }
const bound = () => (existsSync(p.active) ? p.json(p.active) : null)
const known = (s = 's1') => p.json(join(p.home, 'state', `${s}.json`))
const words = () => (existsSync(p.words) ? readFileSync(p.words, 'utf8').split('\n').filter((l) => l.startsWith('- ')) : [])
const push = `cd "${slash(p.records)}" && git push origin HEAD:refs/heads/job-1`
const start = readFileSync(p.record, 'utf8'), CHARTER = join(p.records, p.charter), charter = readFileSync(CHARTER, 'utf8')
const fresh = () => { for (const f of [p.active, p.words, join(p.home, 'state'), join(p.home, 'open.json'), join(p.home, 'shown.json'), join(p.home, 'HOLD'), join(p.records, 'foreman', 'jobs')]) rmSync(f, { recursive: true, force: true }); writeFileSync(p.record, start); writeFileSync(CHARTER, charter) }
const set = (more) => writeFileSync(p.record, JSON.stringify({ ...p.json(p.record), ...more }))

beforeEach(fresh)

test('what counts as a go, and what doesn\'t', () => {
  for (const t of ['go', 'Go!', 'GO', 'yes', 'yes, go', 'ok start it', 'yeah go ahead', 'go for it please', 'yh lets do it', 'sure, begin', 'go 👍', 'yes.\n', 'good to go']) assert.ok(isGo(t), t)
  for (const t of ['', '  ', undefined, 'no', 'no go', 'don\'t go', 'don’t start', 'do not start', 'yes but hold the merges', 'go?', 'go\uff1f', 'yes\uff1f', '\u00bfgo', 'go\u061f', 'yes, with 20 dollars', 'go with job 5 first', 'not yet', 'go back', 'stop', 'when do you start', 'ok what is the budget', 'yes and no', '👍', 'looks good', 'go go go go go go go go go']) assert.ok(!isGo(t), String(t))
  for (const t of ['The plan. Say "go" to start.', 'Say **go** to start', 'Type `go` and I begin.', 'Reply with “go”.', 'Say go to start.', `${'x'.repeat(3000)} Say "go" to start.`]) assert.ok(asksForGo(t), t.slice(-40))
  for (const t of ['Done. Should I delete the branch?', 'Let us go through the list.', 'I will go on with job 5.', 'Say "go" to start.' + ' x'.repeat(700), '', undefined]) assert.ok(!asksForGo(t), String(t).slice(0, 40))
})
test('how long a plan stands once it was shown', () => {
  const after = (ask, ...said) => said.reduce((a, s) => a && standing(a, s), ask)?.last ?? null
  assert.equal(after({}, 'The plan. Say "go" to start.'), 'go'); assert.equal(after({}, `**Ready. Say "go" to start.**\n${'the plan '.repeat(200)}`), 'go', 'the line counts wherever it stands'); assert.equal(after({}, undefined), null, 'what can\'t be read showed them nothing'); assert.equal(after({}, 'Di "go" para empezar.'), 'go'); assert.equal(after({}, 'Shall I use job 5?'), null, 'it wasn\'t shown')
  // from then on: asked again with the same line, asked something else, or nothing asked at all
  const next = (s) => after({}, 'Say "go" to start.', s)
  for (const s of ['Nothing. Say "go" to start.', '**Say "go" to start.**', 'Say **go** to start', 'Fixed. Say "go" to carry on with the change.', 'It is at https://example.org/a?b=1. Say "go" to start.']) assert.equal(next(s), 'go', s)
  // another question beside it, on either side and however far off: a yes could mean either, a go only one
  const both = ['Say "go" to start. Or shall I delete the old branch first?', 'Should I hold every merge for you? Say "go" to start.', `Should I hold every merge for you? ${'The plan. '.repeat(200)}Say "go" to start.`, '\u00bfGuardo cada merge para ti? Di "go" para empezar.', '\u53ef\u4ee5\u5417\uff1f Say "go" to start.']
  for (const s of both) assert.equal(after({}, s), 'none', s.slice(0, 60)); for (const s of both.filter((s) => s.includes('Say "go"'))) assert.equal(next(s), 'none', s.slice(0, 60))
  for (const s of ['Shall I delete the old branch?', 'Say "go" and I\'ll delete the old branch.', '\u53ef\u4ee5\u5417\uff1f']) assert.equal(next(s), 'question', s)
  for (const s of ['Paris.', 'It costs nothing.']) assert.equal(next(s), 'none', s)
  assert.equal(next(undefined), 'unread')
})
test('ready.mjs prints what the owner has to see, and writes down only which plan that was', () => {
  const folder = p.cfg.repos; assert.match(ready().out, /Merging +not possible here: this project has no repository on GitHub, and code lands only through a pull request there/); p.configure({ repos: ['o/app'] })
  const r = ready(); assert.equal(r.err, ''); assert.equal(r.code, 0)
  assert.match(r.out, /^Ready\. Nothing is granted yet\./); assert.match(r.out, /Commission +Demo \(demo\): it works/); assert.match(r.out, /Goals +1\. g: 0 -> 3 u \(h\)/); assert.match(r.out, /Budgets +spend cap 5, rehearsals 5/)
  assert.match(r.out, /Merging +by itself, once every check has passed/); assert.ok(r.out.includes(`${p.charter} @ ${p.commit}`)); assert.match(r.out, /\nSay "go" to start\.\s*$/)
  assert.equal(readFileSync(p.record, 'utf8'), start); assert.equal(bound(), null); assert.equal(existsSync(join(p.home, 'state')), false)
  const noted = p.json(join(p.home, 'shown.json')); assert.deepEqual([noted.slug, noted.commit, /^[0-9a-f]{16}$/.test(noted.mark)], ['demo', p.commit, true]); ready(); assert.equal(p.json(join(p.home, 'shown.json')).mark, noted.mark, 'the same plan reads the same')
  writeFileSync(CHARTER, charter.replace(/covered: .*? \|/, 'for the owner, each one |')); p.git('add', '-A'); p.git('commit', '-qm', 'narrowed'); const at = p.git('rev-parse', '--short=9', 'HEAD'); set({ charter: { ...p.json(p.record).charter, commit: at } })
  assert.match(ready().out, /Merging +yours, PR by PR \("for the owner, each one"\)/); p.configure({ repos: folder }); p.git('reset', '-q', '--hard', p.commit); fresh()
})
test('a changed plan is printed with what is different from their last go', () => {
  const folder = p.cfg.repos; p.configure({ repos: ['o/app'] }); p.commission(['grant']); assert.doesNotMatch(ready().out, /different/, 'nothing changed: it only goes on in another chat')
  const change = (text) => { writeFileSync(CHARTER, text); p.git('add', '-A'); p.git('commit', '-qm', 'changed'); const at = p.git('rev-parse', '--short=9', 'HEAD'); p.commission(['amend', '--commit', at]); return at }
  const goal = (id, target) => ['goal', '--id', String(id), '--name', `n${id}`, '--how', 'h', '--unit', 'u', '--better', 'higher', '--start', '0', '--target', String(target)]
  const at = change(charter.replace(/covered: .*? \|/, 'for the owner, each one |')); p.commission(['take-out', '--goal', '1', '--why', 'later'], goal(2, 4), ['budget', 'extras', '--limit', '50'])
  const out = ready().out, part = out.slice(out.indexOf('Different from'), out.indexOf('The goals and budgets are'))
  assert.equal(part, ['Different from what they last said go to (- as it was, + as it is now). Begin with this, in plain words:', '',
    '  - Goals: 1. g: 0 -> 3 u (h)', '  - Budgets: spend cap 5, rehearsals 5', '  - Merging: by itself, once every check has passed',
    '  + Goals: 2. n2: 0 -> 4 u (h)', '  + Budgets: spend cap 50, rehearsals 5', '  + Merging: yours, PR by PR ("for the owner, each one")', '',
    `The rest of the charter's text (who builds, what they keep): \`git diff ${p.commit} ${at} -- ${p.charter}\``, '',
    'A change of who merges, or of a step left out, that doesn\'t show here isn\'t in the line the guard reads: a note beside that line changes nothing. Put it into the line itself, commit, record that commit, and run this again.', '', ''].join('\n'))
  const mark = p.json(join(p.home, 'shown.json')).mark; ready(); assert.equal(p.json(join(p.home, 'shown.json')).mark, mark)
  // only the text: said as well, so that nobody looks for a goal that moved
  p.commission(['amend', '--cancel']); change(`${charter}\nMore about who builds.\n`); assert.match(ready().out, /now\)\. Begin with this, in plain words:\n\n  Nothing in the goals, the money, who merges and what each merge waits for\.\n\nThe rest of the charter/)
  const c = p.json(p.record); set({ amend: { ...c.amend, from: 'abcdef1' } }); assert.match(ready().out, /Different from what they last said go to: the charter of that go \(abcdef1\) can't be read here, so tell them from the words log what changed\.\n/); assert.equal(ready().code, 0)
  p.configure({ repos: folder }); p.git('reset', '-q', '--hard', p.commit); fresh()
})
test('what can\'t be granted as it stands, and why', () => {
  const no = (why, slug) => { const r = ready(slug); assert.equal(r.code, 1, r.out); assert.match(r.err, why); assert.equal(r.out, '') }
  const c = p.json(p.record), { extras, testing } = c.budgets
  no(/is missing or can't be read/, 'nope'); for (const bad of ['', '../demo', 'a b']) no(/Name the commission/, bad)
  set({ closed: { met: true } }); no(/closed/); fresh(); set({ goals: [] }); no(/no goals yet/); fresh(); set({ budgets: { extras, testing: { ...testing, limit: 0 } } }); no(/both budgets need a limit/); fresh()
  // nothing may be spent: that is an answer too
  set({ budgets: { extras: { ...extras, limit: 0, none: true }, testing } }); assert.match(ready().out, /Budgets +spend cap none \(anything that costs extra stops and asks them\), rehearsals \d+/); fresh()
  writeFileSync(CHARTER, `${charter}more\n`); no(/differs from the commit in its record \(\w+\)\. Commit it, and put that commit in the record: its "commit" under "charter", in foreman\/commissions\/demo\/COMMISSION\.json/); p.commission(['grant']); no(/record it: `commission\.py foreman\/commissions\/demo\/COMMISSION\.json amend --commit <commit> --approved <today>`/); fresh(); set({ charter: { ...c.charter, commit: 'abcdef123' } }); no(/couldn't compare/); fresh()
  // a go is to one charter as it stood: not to a branch, which moves, and not to some other file
  for (const more of [{ commit: 'main' }, { commit: 'HEAD' }, { path: 'notes.md' }, { path: 'foreman/commissions/other/CHARTER.md' }]) { set({ charter: { ...c.charter, ...more } }); no(/Its record names no charter in foreman\/commissions\/demo\/ with the commit it is at/); fresh() }
  // one commission at a time: another that is still open holds the project, a closed one doesn't
  const other = join(p.records, 'foreman/commissions/other'); mkdirSync(other); cpSync(p.record, join(other, 'COMMISSION.json')); writeFileSync(p.active, JSON.stringify({ slug: 'other', tool: 'claude', session: 'x', charter: 'y', commit: 'abcdef1' }))
  no(/The commission other is still open in this project/); writeFileSync(join(other, 'COMMISSION.json'), JSON.stringify({ ...c, closed: { met: true } })); assert.equal(ready().code, 0); rmSync(other, { recursive: true }); assert.equal(ready().code, 0, 'or one whose record is gone'); fresh()
})
test('the owner\'s go grants the charter they were shown', () => {
  p.configure({ python: 'py9' }); assert.equal(say('what will it cost?'), ''); ask(); assert.deepEqual([known().ask.slug, known().ask.commit, bound()], ['demo', p.commit, null], 'asking grants nothing')
  const told = say('Go!'); assert.deepEqual([bound().slug, bound().tool, bound().session, bound().charter, bound().commit], ['demo', 'claude', 's1', p.charter, p.commit])
  assert.match(told, /^\[crew\] The owner's go is the grant: this chat runs the commission demo now, on .*COMMISSION-CHARTER-demo\.md @ \w+\. Record it first \(`py9 \.claude\/skills\/f-commission\/commission\.py foreman\/commissions\/demo\/COMMISSION\.json grant`\), then /)
  assert.equal(words().length, 1); assert.ok(words()[0].includes(`[typed] /goal commission: ${p.charter} @ ${p.commit}, until done or stopped [the bot's hook wrote this line out: `), words()[0]); assert.ok(words()[0].endsWith('] Go!'), 'the log keeps what they typed')
  assert.equal(known().ask, null); assert.ok(known().typed_at)
  assert.match(bash(push), /Record the owner's grant first/); p.commission(['grant']); assert.equal(bash(push), null)
  assert.equal(say('yes'), '', 'a yes to something else, later'); assert.ok(words().at(-1).endsWith('[typed] yes')); fresh()
})
test('a question of theirs, or a yes that may be to something else, starts nothing', () => {
  for (const t of ['go?', 'go\uff1f', 'shall we start?']) { ask(); assert.match(say(t), /^\[crew\] The owner has not said go, so the commission demo has not started\./, t); assert.equal(bound(), null, t); fresh() }
  // two questions in one message, the other one first: a yes grants nothing, a go does
  const two = 'Should I hold every merge for you? Say "go" to start.'
  check(); ends(two); assert.match(say('yes'), /^\[crew\] The owner's yes may answer something else in your last message, and only a plain go is clear, so the commission demo has not started\. .*end your message with its line: Say "go" to start\.$/); assert.equal(bound(), null)
  ends(two); say('go'); assert.equal(bound().session, 's1'); fresh()
})
test('a message the hook can\'t read asked them for nothing', () => {
  // the first one: nobody can say that they saw the plan
  check(); const out = JSON.parse(ends(undefined)); assert.match(out.reason, /Your message can't be read here, so their go to it would start nothing\. If the plan is ready, run `node ".*ready\.mjs" demo`/); ends(undefined)
  assert.match(say('yes'), /^$|started nothing/); assert.match(say('go'), /^\[crew\] This go started nothing/); assert.equal(bound(), null); fresh()
  // a later one: they saw it, and what they were asked since isn't known
  ask(); say('what will it cost?'); ends(undefined); for (const t of ['yes', 'go']) assert.match(say(t), /^\[crew\] The owner said go, and your last message can't be read here, so nobody can say what it answers, so the commission demo has not started\./, t); assert.equal(bound(), null)
  ends('Nothing. Say "go" to start.'); say('yes'); assert.equal(bound().session, 's1'); fresh()
})
test('a go is to the goals and the money they were shown, and not to other ones', () => {
  const zero = () => p.commission(['budget', 'extras', '--limit', '0']), raise = () => p.commission(['budget', 'extras', '--limit', '40']), refused = /^\[crew\] The owner said go, and nothing was granted: the goals, the money or who merges have changed in the record since you asked\. Tell them/
  // shown with nothing to spend, then raised in the record alone: the charter and its commit are as they were
  zero(); assert.match(check().out, /spend cap none/); ends('Nothing may be spent. Say "go" to start.'); raise(); assert.match(say('go'), refused); assert.equal(bound(), null); assert.equal(known().ask, null)
  assert.match(check().out, /spend cap 40/); ends('Up to 40. Say "go" to start.'); say('go'); assert.equal(bound().session, 's1'); fresh()
  // raised after the check printed it and before the message went out
  zero(); check(); raise(); const sent = JSON.parse(ends('Nothing may be spent. Say "go" to start.')).reason; assert.match(sent, /Your message asks for that, and it would start nothing: something in the plan was changed after the check printed it\. If the plan is ready, run /); assert.equal(known().ask, null); assert.match(say('go'), /started nothing/); assert.equal(bound(), null); fresh()
  // a goal, by hand as a draft may be, and who merges
  ask(); set({ goals: p.json(p.record).goals.map((g) => ({ ...g, target: 1 })) }); assert.match(say('go'), refused); fresh()
  const folder = p.cfg.repos; ask(); p.configure({ repos: ['o/app'] }); assert.match(say('go'), refused); p.configure({ repos: folder }); assert.equal(bound(), null); fresh()
  // what was spent since doesn't change what they were shown
  p.commission(['grant']); p.bind('terminal-1'); ask(); p.commission(['spend', 'extras', '--spent', '1', '--reserved', '0']); say('go'); assert.equal(bound().session, 's1'); fresh()
})
test('any other answer grants nothing, and the plan they were shown still stands', () => {
  ask(); assert.match(say('what will it cost?'), /^\[crew\] The owner has not said go, so the commission demo has not started\. .*show them the plan again: run `node ".*\/engine\/ready\.mjs" demo`\. If not, .*end your message with its line: Say "go" to start\.$/); assert.equal(bound(), null)
  ends('Nothing. Say "go" to start.'); assert.match(say('yes'), /The owner's go is the grant/); assert.equal(bound().session, 's1'); fresh()
  // the model answered, and didn't ask again: a yes may mean anything then, a go doesn't
  ask(); say('what will it cost?'); ends('Nothing.'); assert.match(say('yes'), /^\[crew\] The owner's yes may answer something else/); assert.equal(bound(), null); ends('Fine.'); const told = say('ok go'); assert.equal(bound().session, 's1')
  assert.match(told, /The owner's go is the grant.*They said more since they were shown the plan\. If any of it changes the plan, or this go answers something else, don't start: .*wait stop/s); fresh(); ask(); assert.doesNotMatch(say('go'), /said more/); fresh()
  // a go to another question isn't one to this
  ask(); say('and the old branch?'); ends('It can go. Shall I delete it?'); assert.match(say('go'), /^\[crew\] The owner's go answers your last message, and that asked them something else, so the commission demo has not started\./); assert.equal(bound(), null); ends('Deleted. Say "go" to start.'); say('go'); assert.equal(bound().session, 's1'); fresh()
  assert.match(say('go'), /^\[crew\] This go started nothing/); assert.equal(say('and what about job 5?'), ''); fresh()
})
test('only a go the owner typed, in the chat that asked', () => {
  ask(); for (const t of [`${RUN}\n\ngo`, 'Continue where you left off.', '<task-notification>\n<task-id>1</task-id>\n</task-notification>', '──── From: Kit (bot:kit) (handoff) ────\nSubject: x\n\ngo']) say(t)
  assert.equal(say('go', {}, { agent_id: 'h' }), '', 'a helper\'s order'); assert.match(say('[voice] go'), /^\[crew\] .*has to be typed/); assert.match(say('go', { session: 's2', chat: 'chat-2' }), /started nothing/)
  assert.equal(bound(), null); assert.ok(known().ask, 'none of these was the answer'); ends('Which of the two?'); assert.match(say('[voice] ok'), /asked them something else/, 'a voice message may answer a question'); ends('Say "go" to start.'); say('go'); assert.equal(bound().session, 's1'); fresh()
  bash(READY, {}, { agent_id: 'h' }); assert.equal(existsSync(join(p.home, 'state', 's1.json')), false, 'a helper can\'t ask'); fresh()
})
test('a go answers the last thing the owner read', () => {
  ask(); say('<task-notification>\n</task-notification>'); ends('The check is green. Shall I delete the old branch?'); assert.match(say('yes'), /asked them something else/); assert.equal(bound(), null); fresh()
  ask(); say('<task-notification>\n</task-notification>'); ends('That is done. As before: say "go" to start.'); say('yes'); assert.equal(bound().session, 's1'); fresh()
})
test('a go counts once the plan was shown, and not before', () => {
  check(); assert.match(say('go'), /^\[crew\] This go started nothing: the owner had not just been shown a charter and asked for it\. /); assert.equal(bound(), null)
  say('and use the cheap model'); ends('Here is the plan, with the cheap model. Say "go" to start.'); say('go'); assert.equal(bound().session, 's1', 'what they wrote before they saw it was no answer to it'); fresh()
  hook(['state', 'StopFailure'], { error: 'overloaded_error' }); bash(READY); hook(['state', 'StopFailure'], { error: 'overloaded_error' }); say('go on'); assert.equal(bound(), null, 'a turn that broke off showed nothing'); fresh()
})
test('a turn that leaves them with nothing their go would count for is sent on, once', () => {
  const nudge = (...a) => { const out = ends(...a); return out ? JSON.parse(out).reason : null }, wants = /^\[crew\] The owner starts a commission, and a change to one, by typing go\. Your message .*run `node ".*\/engine\/ready\.mjs" demo`.* end your message with its line.*If you need something else from them first, just end your turn\.$/
  bash(READY); assert.match(nudge('The plan is ready, and waits for your word.'), wants); assert.equal(nudge('It waits for your word.'), null, 'once'); say('ok?'); bash(READY); assert.match(nudge('Ready.'), wants, 'and again after their next message'); fresh()
  assert.match(nudge(`Paste this: /goal commission: ${p.charter} @ ${p.commit}, until done or stopped`), wants); fresh(); assert.equal(nudge('Which job first?'), null); assert.equal(nudge(undefined), null); check(); assert.equal(nudge('Say "go" to start.'), null); fresh()
  // a changed charter they weren't asked about
  ask(); say('go'); p.commission(['grant']); p.git('commit', '-q', '--allow-empty', '-m', 'x'); p.commission(['amend', '--commit', p.git('rev-parse', '--short=9', 'HEAD'), '--approved', '2026-01-11']); assert.match(nudge('The cap is raised.'), wants); say('fine'); writeFileSync(join(p.home, 'HOLD'), ''); assert.equal(nudge('x'), null, 'on hold'); rmSync(join(p.home, 'HOLD'))
  assert.equal(nudge('x', {}, { background_tasks: [{ id: 'b', status: 'running' }] }), null); assert.match(nudge('x'), wants); say('one more thing'); ask(); assert.equal(nudge('Paris.'), null, 'the plan they were shown stands'); p.git('reset', '-q', '--hard', p.commit)
})
test('the plan is the one the owner read, whatever was done to it before that message', () => {
  const change = (n) => { writeFileSync(CHARTER, `${charter}\nSpend cap ${n}.\n`); p.git('add', p.charter); p.git('commit', '-qm', `cap ${n}`); const at = p.git('rev-parse', '--short=9', 'HEAD'); set({ charter: { ...p.json(p.record).charter, commit: at } }); return at }
  const back = () => { p.git('reset', '-q', '--hard', p.commit); fresh() }, sent = (text) => { const out = ends(text); return out ? JSON.parse(out).reason : null }
  // changed, committed, recorded and checked in one command: the guard sees it before any of that has run
  bash(`git commit -qm cap -- ${p.charter} && ${READY}`); let at = change(3); ready(); assert.equal(sent('The cap is 3. Say "go" to start.'), null); assert.equal(known().ask.commit, at); say('go'); assert.equal(bound().commit, at); back()
  // changed after they were shown it, and asked for again: only once the check has printed the new one
  ask(); say('make it 4'); at = change(4); assert.match(sent('The cap is 4 now. Say "go" to start.'), /something in the plan was changed after the check printed it/); check(); assert.equal(sent('The cap is 4 now. Say "go" to start.'), null); say('go'); assert.equal(bound().commit, at); back()
  // changed, and they aren't told: the one they were shown is what they said go to
  ask(); say('make it 4'); at = change(4); assert.match(sent('Done.'), /Your message doesn't tell them that the plan was changed since they were shown it\./); assert.match(say('go'), new RegExp(`the charter was at ${p.commit} when you asked, and is at ${at} now`)); assert.equal(bound(), null); back()
  // asked for, and it would start nothing
  bash(READY); writeFileSync(CHARTER, `${charter}more\n`); assert.match(sent('Say "go" to start.'), /Your message asks for that, and it would start nothing\. The charter file differs from the commit in its record .*Put that right, run `node ".*ready\.mjs" demo`/); assert.equal(known().ask, null); back()
  assert.match(sent('The plan. Say "go" to start.'), /Your message asks for that, and it would start nothing: the check didn't run\. .*run `node ".*ready\.mjs" <commission>`/); assert.equal(sent('Say "go" to start.'), null, 'once'); fresh()
  bash(READY); set({ goals: [] }); assert.equal(sent('How many lines do you want?'), null, 'not ready, and not asked for'); fresh()
})
test('only the real check asks, not a command that names it', () => {
  for (const c of [`cat "${slash(p.home)}/engine/ready.mjs" demo`, 'node ready.mjs demo', `grep -n x "${slash(p.home)}/engine/ready.mjs" && echo demo`]) { bash(c); assert.equal(known().ask ?? null, null, c); fresh() }
  for (const c of [READY, `cd "${slash(p.records)}" && ${READY}`, `node ${slash(p.home).replace(/ /g, '\\ ')}/engine/ready.mjs demo`, `node "${p.home}\\engine\\ready.mjs" "demo"`]) { assert.equal(bash(c), null, c); assert.equal(known().ask?.slug, 'demo', c); fresh() }
})
test('not a charter that changed since they were shown it', () => {
  ask(); writeFileSync(CHARTER, `${charter}more\n`); assert.match(say('go'), /^\[crew\] The owner said go, and nothing was granted: The charter file differs/); assert.deepEqual([bound(), known().ask], [null, null])
  ask(); assert.equal(known().ask, null, 'nothing to ask for'); writeFileSync(CHARTER, charter); ask()
  p.git('commit', '-q', '--allow-empty', '-m', 'x'); const later = p.git('rev-parse', '--short=9', 'HEAD'); set({ charter: { ...p.json(p.record).charter, commit: later } })
  assert.match(say('go'), new RegExp(`nothing was granted: the charter was at ${p.commit} when you asked, and is at ${later} now`)); assert.equal(bound(), null); p.git('reset', '-q', '--hard', p.commit); fresh()
})
test('a change before the first go: the record may be put right by hand until it is granted', () => {
  const edit = (f) => { const out = hook(['guard'], { tool_name: 'Edit', tool_input: { file_path: f } }); return out ? JSON.parse(out).hookSpecificOutput.permissionDecisionReason : null }, rm = `cd "${slash(p.records)}" && rm foreman/commissions/demo/COMMISSION.json`
  assert.equal(edit(p.record), null); assert.equal(bash(rm), null); assert.match(edit(p.words), /written only by the hook/); assert.match(edit(join(p.records, 'foreman/commissions/other/COMMISSION.json')), /only through commission\.py/, 'one that isn\'t there yet')
  ask(); writeFileSync(CHARTER, `${charter}\nSpend cap 3.\n`); p.git('add', p.charter); p.git('commit', '-qm', 'cap'); const next = p.git('rev-parse', '--short=9', 'HEAD'); p.commission(['budget', 'extras', '--limit', '3']); set({ charter: { ...p.json(p.record).charter, commit: next } })
  assert.match(ready().out, new RegExp(`spend cap 3.*@ ${next}`, 's')); assert.match(say('go'), /nothing was granted: the charter was at/, 'they were shown the old one'); ask(); say('go'); assert.equal(bound().commit, next)
  // from the go on it is what they granted
  assert.match(edit(p.record), /only through commission\.py/); assert.match(bash(rm), /only through commission\.py/); p.commission(['grant']); assert.match(edit(p.record), /only through commission\.py/); rmSync(p.active); assert.match(edit(p.record), /only through commission\.py/, 'granted, and bound nowhere'); p.git('reset', '-q', '--hard', p.commit)
})
test('a changed charter takes a new go', () => {
  ask(); say('go'); p.commission(['grant']); writeFileSync(CHARTER, `${charter}\nA higher cap.\n`); p.git('add', p.charter); p.git('commit', '-qm', 'amended'); const next = p.git('rev-parse', '--short=9', 'HEAD'); p.commission(['amend', '--commit', next, '--approved', '2026-01-11'])
  assert.match(bash(push), /charter was changed, and waits for the owner's go/); assert.match(ready().out, /\nSay "go" to carry on with the change\.\s*$/)
  ask(); assert.match(say('ok go'), /The owner's go is the grant: this chat runs the commission demo now, on .*Record it first/); assert.equal(bound().commit, next); p.commission(['grant']); assert.equal(bash(push), null); p.git('reset', '-q', '--hard', p.commit); fresh()
})
test('a commission that runs somewhere else is taken over with a go', () => {
  p.commission(['grant']); p.bind('terminal-1'); assert.equal(say('hello'), '', 'left in peace until then'); assert.match(ready().out, /\nSay "go" to carry on with it in this chat\.\s*$/)
  ask(); const told = say('go'); assert.deepEqual([bound().session, bound().previous], ['s1', 'claude session terminal-1']); assert.match(told, /The owner's go is the grant.*\n\n\[Topping Out · commission demo · recovery after a new session\]/s); assert.doesNotMatch(told, /Record it first/); assert.equal(bash(push), null); fresh()
})
test('the same on Codex and on agy', () => {
  writeFileSync(join(p.home, 'receipt.json'), JSON.stringify({ codex: { hooks: [], waiting: 0 } }))
  const run = (tool, args, input) => { const r = script('engine/hook.mjs', [...args, '--tool', tool, '--home', p.home], { input }); assert.equal(r.err, ''); assert.equal(r.code, 0); return r.out }
  const cx = (more) => ({ session_id: 'cx-1', cwd: p.bot, transcript_path: 'none', ...more })
  run('codex', ['guard'], cx({ tool_name: 'Bash', tool_input: { command: READY } })); ready(); run('codex', ['state', 'Stop'], cx({ last_assistant_message: 'Say "go" to start.' }))
  const told = JSON.parse(run('codex', ['prompt'], cx({ prompt: 'go' }))).hookSpecificOutput.additionalContext; assert.match(told, /^\[crew\] The guard is on\.\n\n\[crew\] The owner's go is the grant/); assert.deepEqual([bound().tool, bound().session], ['codex', 'cx-1']); assert.ok(words()[0].endsWith('] go'))
  // while Codex may be skipping the guard, a go starts nothing
  fresh(); writeFileSync(join(p.home, 'receipt.json'), '{}'); run('codex', ['guard'], cx({ tool_name: 'Bash', tool_input: { command: READY } })); assert.match(JSON.parse(run('codex', ['prompt'], cx({ prompt: 'go' }))).hookSpecificOutput.additionalContext, /^\[crew\] Codex may be skipping the guard[^\n]*$/); assert.equal(bound(), null); rmSync(join(p.home, 'receipt.json'))
  fresh(); const t = join(p.top, 'agy.jsonl'); writeFileSync(t, ''); let last = ''
  const ag = (more) => ({ conversationId: 'ag-1', rootConversationId: 'ag-1', cwd: p.bot, transcriptPath: t, lastUserInput: last, ...more }), agy = (text) => { last = text; appendFileSync(t, JSON.stringify({ type: 'USER_INPUT', content: text }) + '\n'); return (JSON.parse(run('agy', ['invocation'], ag({}))).injectSteps ?? []).map((s) => s.systemMessage.systemMessage).join('\n\n') }
  // agy doesn't say what the last message was, and its transcript does
  const ends = (text) => { appendFileSync(t, JSON.stringify({ type: 'PLANNER_RESPONSE', content: text }) + '\n'); run('agy', ['state', 'Stop'], ag({ fullyIdle: true, terminationReason: 'NO_TOOL_CALL' })) }, asks = () => { run('agy', ['guard'], ag({ toolCall: { name: 'run_command', args: { CommandLine: READY } } })); ready() }
  agy('hello'); asks(); ends('The plan. Say "go" to start.'); ends('Shall I delete the old branch?'); assert.match(agy('yes'), /asked them something else/); assert.equal(bound(), null)
  asks(); ends('The plan. Say "go" to start.'); assert.match(agy('go'), /^\[crew\] The guard is on\.\n\n\[crew\] The owner's go is the grant/); assert.deepEqual([bound().tool, bound().session, words().length], ['agy', 'ag-1', 1]); fresh()
})
