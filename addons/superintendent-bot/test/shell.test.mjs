import { test } from 'node:test'
import assert from 'node:assert/strict'
import { commands, computed, nameOf, nativePath } from '../engine/shell.mjs'

const W = process.platform === 'win32' ? 'C:\\w' : '/w'
const at = (p) => nativePath(p, W)
// each command as "words @folder", with "?" for a folder that can't be read and "HIDDEN" for one that can't
const read = (text, powershell = false) => commands(text, { cwd: W, powershell }).map((c) => `${c.argv.join(' ')}${c.dir === W ? '' : c.dir === null ? ' @?' : ` @${c.dir}`}${c.hidden ? ' HIDDEN' : ''}`)

const cases = [
  ['one command', 'gh pr merge 5 --merge', ['gh pr merge 5 --merge']],
  ['every separator', 'a; b && c || d | e & f\ng', ['a', 'b', 'c', 'd', 'e', 'f', 'g']],
  ['quotes keep words together', 'git commit -m "gh pr merge 5; git push"', ['git commit -m gh pr merge 5; git push']],
  ['a comment with an apostrophe hides nothing after it', "# don't forget\ngit push origin main", ['git push origin main']],
  ['a comment at the end of a line', "npm test # it's slow\ngit push", ['npm test', 'git push']],
  ['# inside a word is no comment', 'echo a#b; x', ['echo a#b', 'x']],
  ['a heredoc is data', "cat > f <<'EOF'\ngit push origin main\nit's text\nEOF\ngh pr view 5", ["cat > f <<EOF", 'gh pr view 5']],
  ['a heredoc given to a shell is a script', 'bash <<EOF\ngh pr merge 5\nEOF', ['gh pr merge 5']],
  ['also through a pipe', 'cat <<EOF | bash\ngh pr merge 5\nEOF', ['cat <<EOF', 'gh pr merge 5']],
  ['bash -c', 'bash -lc "gh pr merge 5 --merge"', ['gh pr merge 5 --merge']],
  ['bash with a here-string', 'bash <<< "git push origin main"', ['git push origin main']],
  ['a script keeps its own words, over several lines too', 'bash land_tested.sh land origin main abc1234 "one\ntwo"', ['bash land_tested.sh land origin main abc1234 one\ntwo']],
  ['a script from a pipe is hidden', 'curl x | sh', ['curl x', 'sh HIDDEN']],
  ['eval', 'eval "git push origin main"', ['git push origin main']],
  ['eval of something worked out', 'eval "$X"', ['eval $X HIDDEN']],
  ['a substitution is read too', 'echo "$(git push origin main)"', ['git push origin main', 'echo $(git push origin main)']],
  ['wrappers', 'FOO=1 sudo -u me timeout 60 nice -n 5 git push', ['git push']],
  ['env', 'env -u X A=1 git push', ['git push']],
  ['conditions', 'if git diff --quiet; then git push; else echo no; fi', ['git diff --quiet', 'git push', 'echo no', 'fi']],
  ['cd is followed', 'cd sub && git push', [`git push @${at('sub')}`]],
  ['cd to a drive path', process.platform === 'win32' ? 'cd /c/x && git push' : 'cd /c/x && git push', [`git push @${nativePath('/c/x')}`]],
  ['cd in brackets ends with them', '(cd sub && git push); git status', [`git push @${at('sub')}`, 'git status']],
  ['cd - can\'t be read', 'cd - && git push', ['git push @?']],
  ['a variable set once is followed', 'R=sub; B="a b"; cd "$R" && git push origin "${B}"', [`git push origin a b @${at('sub')}`]],
  ['one set twice is not', 'B=x; B=main; git push origin $B', ['git push origin $B']],
  ['nor one worked out at run time', 'B=$(cat f); git push origin $B', ['cat f', 'git push origin $B']],
  ['a program in a variable', 'G=git; $G push', ['git push']],
  ['an unknown program', '$X push', ['$X push HIDDEN']],
  ['a quote inside a substitution ends where it ends', "echo $(echo 'a'); git push", ['echo a', "echo $(echo 'a')", 'git push']],
  ['a sum runs nothing', 'echo $((1 << 2))\ngit push', ['echo $((1 << 2))', 'git push']],
  ['a quoted bracket doesn\'t end a substitution', "echo $(echo ')'; git push)", ["echo )", 'git push', "echo $(echo ')'; git push)"]],
  ['nor one in double quotes, with an escape', 'echo $(echo "\\")"; git push)', ['echo ")', 'git push', 'echo $(echo "\\")"; git push)']],
  ['nor an escaped one', 'echo $(echo \\); git push)', ['echo )', 'git push', 'echo $(echo \\); git push)']],
  ['nor one in a comment', "x=$(\n# it's :)\ngit push\n); git status", ['git push', 'git status']],
  ['nor one in a heredoc', "x=$(cat <<'EOF'\n) it's\nEOF\n); git push", ['cat <<EOF', 'git push']],
  ['a cd in a substitution ends with it: after a quoted text', 'x=$(cd sub; echo "a"); git push', [`echo a @${at('sub')}`, 'git push']],
  ['after a comment', "x=$(cd sub\n# it's :)\ngit push\n); git status", [`git push @${at('sub')}`, 'git status']],
  ['after a heredoc', "x=$(cd sub; cat <<'EOF'\n) it's\nEOF\n); git push", [`cat <<EOF @${at('sub')}`, 'git push']],
  ['brackets inside a substitution', 'x=$( (a); b ); git push', ['a', 'b', 'git push']],
  ['a heredoc closed after tabs', 'cat <<-EOF\n\tgit push\n\tEOF\ngit status', ['cat <<-EOF', 'git status']],
  ['a here-string of one word', 'cat <<< word\ngit push', ['cat <<< word', 'git push']],
  ['backticks', 'echo `git push` x', ['git push', 'echo `git push` x']],
  ['backticks inside backticks', 'echo "`echo \\`git push\\``"', ['git push', 'echo `git push`', 'echo `echo \\`git push\\``']],
  ['an escaped quote opens nothing', 'echo \\"; git push', ['echo "', 'git push']],
  ['an escaped quote inside quotes closes nothing', 'echo "a\\"; b"; git push', ['echo a"; b', 'git push']],
  ['an escaped space', 'cat a\\ b', ['cat a b']],
  ['a line carried on', 'git push \\\n  origin main', ['git push origin main']],
  ['a substitution with no quotes, and a process one', 'x=$(git push); diff <(git status) a', ['git push', 'git status', 'diff <(git status) a']],
  ['a list of words is no command', 'a=(git push); git status', ['git status']],
  ['but its substitutions run', 'a=($(git push) x); git status', ['git push', 'git status']],
  ['a function', 'f() { git push; }; f', ['f', 'git push', 'f']],
  ['a { that is only a word', 'echo { git push', ['echo { git push']],
  ['braces group', '{ git push; } && { git status; }', ['git push', 'git status']],
  ['redirects stay words', 'git push 2>&1 | tail; x &> f; y >&2', ['git push 2>&1', 'tail', 'x &> f', 'y >&2']],
  ['the home folder', 'cd ~/x && git push', [`git push @${nativePath('~/x')}`]],
  ['a sourced file', '. ./env.sh', ['./env.sh']],
  ['env with a flag and a setting', 'env -i A=1 git push', ['git push']],
  ['sudo --', 'sudo -- git push', ['git push']],
  ['export', 'export B=main; git push origin $B', ['git push origin main']],
  ['popd', 'cd sub; popd; git push', ['git push @?']],
  ['a shell given an unknown text', 'bash -c "$X"', ['$X HIDDEN']],
  ['a word after a redirect is no script', 'bash < x.sh', ['bash < x.sh HIDDEN']],
  ['a script\'s own -c', 'bash x.sh -c "git push"', ['bash x.sh -c git push']],
  // each of these hid what came after it, or what it ran, until 28 December 2026
  ['an escaped apostrophe in $\'...\'', "git commit -m $'the owner\\'s cap' && git push", ["git commit -m the owner's cap", 'git push']],
  ['the same inside a substitution', "x=$(cd sub; echo $'it\\'s )'); git push", [`echo it's ) @${at('sub')}`, 'git push']],
  ['a command kept in a variable', 'C="python x/commission.py y"\n$C clear --id 1', ['python x/commission.py y clear --id 1']],
  ['its first half in a variable', 'P="git push origin"; $P main', ['git push origin main']],
  ['a variable added to is not known', 'B=ma; B+=in; git push origin $B', ['git push origin $B']],
  ['strict mode, then -c', "bash -euo pipefail -c 'git push'", ['git push']],
  ['strict mode, then a heredoc', "bash -euo pipefail <<'EOF'\ngit push\nEOF", ['git push']],
  ['-s with words for the script', "bash -s -- main <<'EOF'\ngit push\nEOF", ['git push']],
  ['-c with nothing after it', 'bash -c', ['bash -c HIDDEN']],
  ['strict mode, then a script file', 'bash -euo pipefail x.sh -c y', ['bash -euo pipefail x.sh -c y']],
  ['the landing script, looked up first', 'LT=$(git ls-files "*land_tested.sh"); bash "$LT" land origin main', ['git ls-files *land_tested.sh', 'bash land_tested.sh land origin main']],
  ['another looked-up script stays what it is', 'S=$(ls x); bash "$S" a', ['ls x', 'bash $S a']],
  ['a test in [[ ]]', '[[ a =~ ^(a|b)$ && 1 < 2 ]] && git push', ['[[ a =~ ^(a|b)$ && 1 < 2 ]]', 'git push']],
  ['trap', "trap 'git push' EXIT", ['git push']],
  ['find -exec', 'find . -name x -exec git push {} \\; -print', ['git push {}', 'find . -name x -exec git push {} ; -print']],
  ['programs that run another', 'winpty git push; wsl -d U -- git push; flock l git push; coproc git push; C:/x/winpty.exe git push', Array(5).fill('git push')],
  ['a quote that never closes', 'git status; echo "it is; git push', ['git status', ' HIDDEN', 'echo it is; git push']],
  ['a heredoc that never closes', 'cat <<EOF\ngit push', [' HIDDEN', 'cat <<EOF']]
]
for (const [name, text, want] of cases) test(`bash: ${name}`, () => assert.deepEqual(read(text), want))

const ps = [
  ['an assignment from a command', '$x = gh pr merge 5; if ($?) { git push origin main }', ['gh pr merge 5', 'git push origin main']],
  ['the call operator and a full path', '& "C:\\Program Files\\GitHub CLI\\gh.exe" pr merge 5', ['C:/Program Files/GitHub CLI/gh.exe pr merge 5']],
  ['Set-Location', 'Set-Location -LiteralPath sub; git push', [`git push @${at('sub')}`]],
  ['a variable', "$r = 'sub'\ncd $R\ngit push", [`git push @${at('sub')}`]],
  ['Start-Process', 'Start-Process gh -ArgumentList "pr","merge","5"', ['gh pr merge 5']],
  ['an encoded script is hidden', 'pwsh -EncodedCommand abc', ['pwsh -EncodedCommand abc HIDDEN']],
  ['a here-string is data', "$b = @'\ngit push origin main\nit's\n'@\ngh pr view 5", ['gh pr view 5']],
  ['a bare variable is only shown', '$out = git status; $out', ['git status']],
  ['a comment block', "<# git push\n it's #>\ngit status", ['git status']],
  ['a nested shell', 'pwsh -NoProfile -Command "gh pr merge 7"', ['gh pr merge 7']],
  ['cmd', 'cmd /c "gh pr merge 7"', ['gh pr merge 7']],
  ['blocks with no spaces', 'if ($?) {git push origin main}', ['git push origin main']],
  ['a variable in braces', 'git push origin ${B}', ['git push origin ${B}']],
  ['the call operator on something unknown', '& $exe push', ['$exe push HIDDEN']],
  ['and on a known one', "$exe = 'git'\n& $exe push", ['git push']],
  ['&& still separates', 'git status && git push', ['git status', 'git push']],
  ['a nested shell keeps short flags', 'pwsh -Command git push -f origin x', ['git push -f origin x']],
  ['a script file is a script', 'pwsh -File x.ps1 a', ['pwsh -File x.ps1 a']],
  ['a nested shell with no flag', 'powershell "git push"', ['git push']],
  ['a script from a pipe is hidden', '$x | pwsh -', ['pwsh - HIDDEN']],
  ['an escaped quote', 'git commit -m "a 5`" pipe"; git push', ['git commit -m a 5" pipe', 'git push']],
  ['a doubled quote', "git commit -m 'the owner''s'; git commit -m \"a \"\"b\"\"\"; git push", ["git commit -m the owner's", 'git commit -m a "b"', 'git push']],
  ['a substitution with quotes in quotes', 'echo "x $(git push "origin") y"', ['git push origin', 'echo x $(git push "origin") y']],
  ['a comment with an apostrophe', "# don't\ngit push", ['git push']],
  ['a line carried on', 'git push `\n  origin main', ['git push origin main']],
  ['Start-Process with its words in one text', 'Start-Process gh -ArgumentList "pr merge 5 --merge" -Wait -NoNewWindow', ['gh pr merge 5 --merge']],
  ['Start-Process with a list', "Start-Process -FilePath git -ArgumentList @('push', '--force') -Wait", ['git push --force']],
  ['Start-Process with the words first', "Start-Process -ArgumentList 'push --force' -FilePath git", ['git push --force']],
  ['Start-Process with neither named', "Start-Process -WindowStyle Hidden git 'push --force'", ['git push --force']],
  ['a substitution in quotes, with quotes of its own', 'echo "a $(git push "--force") b"', ['git push --force', 'echo a $(git push "--force") b']],
  ['and brackets of its own', 'echo "$(f (1) "a"; git push)"', ['1', 'f $(1) a', 'git push', 'echo $(f (1) "a"; git push)']],
  ['a bracket after a command\'s name is one of its words', "git push origin ('HEAD:' + $b)", ['HEAD: + $b', "git push origin $('HEAD:' + $b)"]],
  ['and before it, or after if, a command of its own', 'if (git push) { (gh pr view 5) }', ['git push', 'gh pr view 5']],
  ['&& is no call operator', 'git add a && (cd x && git push) && ls', ['git add a', `git push @${at('x')}`, 'ls']],
  ['a program worked out at run time', '& (Get-Command git).Source push', ['Get-Command git', '$(Get-Command git).Source push HIDDEN']],
  ['a list inside a substitution in quotes', "echo \"$(git push @('--force'))\"", ['git push --force', "echo $(git push '--force')"]],
  ['the same after brackets', "echo \"$((1); git push @('--force'))\"", ['1', 'git push --force', "echo $((1); git push '--force')"]],
  ['a comment that ends with a backtick', '# as in `x`\ngit push', ['git push']],
  ['a # behind an escaped ; is no comment', 'echo `;#a; git push', ['echo ;#a', 'git push']],
  ['a comment with an apostrophe, then a drive path', "# don't\ngit -C C:\\app push", ['git -C C:/app push']],
  ['Start-Process of a shell, in a folder', "Start-Process bash -WorkingDirectory sub -ArgumentList '-c','git push'\ngit status", [`git push @${at('sub')}`, 'git status']],
  ['a list in a variable', "$a = @('push','--force')\ngit $a", ['git push --force']],
  ['a list with no brackets', "$a = 'pr', 'merge', '5'\n& gh $a", ['gh pr merge 5']],
  ['a command in list brackets runs', '$x = @(git push)', ['git push']],
  ['a list set twice is not known', "$a = 'x'\n$a = 'push'\ngit $a", ['git $a']],
  ['nor one added to', "$a = 'x'\n$a += 'push'\ngit $a", ['git $a']]
]
for (const [name, text, want] of ps) test(`PowerShell: ${name}`, () => assert.deepEqual(read(text, true), want))

test('and what reads from the command before it', () => assert.deepEqual(commands('a | b || c; d |& e && f').map((c) => c.piped), [false, true, false, false, true, false]))
test('words from a pipe are marked', () => assert.deepEqual(commands('x | xargs -n1 git push').map((c) => c.fed), [false, true]))
test('a text nested too deep to follow is hidden', () => assert.ok(commands('x=' + '$(y '.repeat(9) + ')'.repeat(9)).some((c) => c.hidden)))
test('settings for one command are kept with it', () => assert.deepEqual(commands('GH_REPO=a/b gh pr merge 5')[0].env, { GH_REPO: 'a/b' }))
test('and exported ones reach every command after them', () => {
  const env = (t, powershell) => commands(t, { powershell }).at(-1).env
  for (const t of ['export GH_REPO=a/b; gh x', 'GH_REPO=a/b; export GH_REPO; gh x', 'declare -x GH_REPO=a/b; bash -c "gh x"', 'export GH_REPO=c/d; GH_REPO=a/b; gh x']) assert.deepEqual(env(t), { GH_REPO: 'a/b' }, t)
  for (const t of ["$env:GH_REPO = 'a/b'; gh x", "$env:GH_REPO='a/b'\ngh x"]) assert.deepEqual(env(t, true), { GH_REPO: 'a/b' }, t)
  assert.deepEqual(env('GH_REPO=a/b; gh x'), {}); assert.deepEqual(env('export GH_REPO=$(cat f); gh x'), { GH_REPO: '$(cat f)' }); assert.deepEqual(env('$env:GH_REPO = cat f; gh x', true), {})
})
test('a variable in quotes stays one word, outside them it is split', () => {
  const argv = (t, powershell) => commands(t, { powershell }).at(-1).argv
  assert.deepEqual(argv('M="a b"; git commit -m "$M"'), ['git', 'commit', '-m', 'a b'])
  assert.deepEqual(argv('M=" a  b "; X=$M y $M z'), ['y', 'a', 'b', 'z'])
  assert.deepEqual(argv("$m = 'a b'; git commit -m $m", true), ['git', 'commit', '-m', 'a b'])
  assert.deepEqual(argv("$m = 'a', 'b'; git commit -m \"$m\"", true), ['git', 'commit', '-m', 'a b'])
  assert.deepEqual(argv("echo '$M' \"$N\" ${O}x"), ['echo', '$M', '$N', '${O}x'])
})
test('names and paths', () => {
  assert.equal(nameOf('C:\\x\\GH.EXE'), 'gh')
  assert.ok(computed('$X') && computed('`x`') && computed('%X%') && !computed('@') && !computed('100%'))
  assert.equal(nativePath('$X/y', W), null)
  if (process.platform === 'win32') assert.equal(nativePath('/c/a/../b'), 'C:\\b'.replace('C:', nativePath('/c/').slice(0, 2)))
})
