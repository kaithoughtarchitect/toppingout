# Contributing

Thanks for looking. Anything is welcome: a fix, an idea, a report, a question. Bring whatever you think would help.

By taking part you agree to the [code of conduct](.github/CODE_OF_CONDUCT.md).

## Before you start

- **Something small:** go ahead and open a pull request.
- **Something big:** an issue first lets us talk about it before you spend the time.

## Where things live

| What | Where |
|---|---|
| The method's rules and stages | `RULES.md`, `METHOD.md`, the playbooks |
| The skills (`/f-…`) | `skills/<name>/SKILL.md`, with their scripts beside them |
| Templates the foreman fills in | `templates/` |
| Small scripts a project copies (gate runner, parallel proof, site-walk grader…) | `snippets/` |
| The board tool | `skills/f-board/render_board.py` (and its test) |
| The installer and updater | `skills/f-setup/install.mjs` |
| The website and generated pages | the texts in `site/`, made into `docs/` by `scripts/build_docs.py` (its look: `scripts/docs_look.py`; its drawings: `scripts/docs_parts.py` and `scripts/build_site.py`). It copies in pages built by the others: `flow.html` (`scripts/build_flow.py`), the two playbook pages (`scripts/build_foreman_playbook.py`), the skill pages (`scripts/build_skills_wiki.py`, checked by `scripts/skills_wiki_sync.py`) and the Skill Atlas (`scripts/wiki_graph_html.py skills-wiki`) |
| What changed, for people updating | `CHANGELOG.md` |

## Changing the package

1. Fork, branch, and keep one change per pull request.
2. Run the checks. The full list is the CI workflow, `.github/workflows/ci.yml`, which runs every one on every pull request (the installer, the end game, the names check, the board, the Logbook archive, the snippets' tests and more). Each is one command, for example `node skills/f-setup/install.mjs --self-test` or `python skills/f-board/test_render_board.py`.
3. `docs/` and the other HTML pages are generated. Edit the sources, never the pages, then rebuild in this order: `python scripts/build_foreman_playbook.py`, `python scripts/build_flow.py`, `python scripts/build_skills_wiki.py`, `python scripts/skills_wiki_sync.py`, `python scripts/wiki_graph_html.py skills-wiki`, and last `python scripts/build_docs.py --live` (it copies the others in, so it goes last). To look at a change first: `python scripts/build_docs.py --out <new folder>`.
4. A change people will notice adds a line to `CHANGELOG.md`: `/f-setup` shows those lines to everyone who updates.
5. House style: plain language, no em dashes, and every claim backed by a file, a command or a commit. Never name a builder's model or vendor in records (`RULES.md`).

## How a pull request gets in

This public repository is a copy of the maintainer's working repository, synced from it. So a pull request is reviewed here, and once it's agreed, the maintainer applies it to the working repository and it arrives in the next sync, **with credit to you** (a co-author line on the commit and a mention in `CHANGELOG.md`). Your pull request is then closed with a link to the commit that carries it. If that ever changes, this file will say so.

## Security

Please report security problems privately, through the repo's Security tab (`.github/SECURITY.md`), not in an issue.
