# Example commission

The package's example board, run by a Superintendent (`Superintendent-Playbook.md`). Every job, number, quote and commit is invented.

- `COMMISSION-CHARTER-shop-launch.md`: the charter, pinned by the commit that added it.
- `COMMISSION.json`: written only by `skills/f-commission/commission.py` events; `make-commission.sh <charter commit>` rebuilds it.
- `BOARD.json`: the example board, with `project.commission` and the goal each job serves.
- `board.html`: rendered with `FOREMAN_BOARD_NOW=2026-10-12T14:30:00+00:00 python skills/f-board/render_board.py examples/example-commission/BOARD.json render --standalone`.

The plan pin is checked against the charter's commit. In a copy of the package without that commit in its history, a fresh render reads "Your plan: not checked".
