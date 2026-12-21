#!/usr/bin/env bash
# Rebuilds the example's COMMISSION.json, every change an event of commission.py (synthetic data).
# Run from the package root: bash examples/example-commission/make-commission.sh <charter commit>
set -euo pipefail
E=examples/example-commission
C="python skills/f-commission/commission.py $E/COMMISSION.json"
rm -f "$E/COMMISSION.json"
$C init --slug shop-launch --name "shop launch" --charter "$E/COMMISSION-CHARTER-shop-launch.md" --commit "$1" --approved 2026-10-02 \
  --outcome "A customer can find, pay for and get a book online: stock stays right, refunds follow the shop's rule, and an order reaches packing within a minute." --stall-after 2
$C goal --id 1 --name "Find and keep books" --how "12 checks: search, sign-in, basket" --unit checks --better higher --start 3 --target 12
$C goal --id 2 --name "Pay and refund" --how "22 checks on the real app" --unit checks --better higher --start 9 --target 22
$C goal --id 3 --name "Stock stays right" --how "40 stock changes, every one exact" --unit changes --better higher --start 31 --target 40
$C goal --id 4 --name "Packing in a minute" --how "the slowest of 50 test orders" --unit s --better lower --start 95 --target 60
$C budget extras --limit 40
$C budget testing --limit 60
$C grant --at 2026-10-02T09:00:00+00:00
$C measure --goal 4 --job 02 --value 71 --branch --evidence foreman/jobs/J2/packing-times.json --at 2026-10-04T10:00:00+00:00
$C merged --job 02 --sha 8b14d07 --at 2026-10-04T11:00:00+00:00
$C measure --goal 1 --job 03 --value 8 --branch --evidence foreman/jobs/J3/exam.json --at 2026-10-06T10:00:00+00:00
$C measure --goal 4 --job 03 --value 71 --branch --evidence foreman/jobs/J3/packing-times.json --at 2026-10-06T10:05:00+00:00
$C merged --job 03 --sha c2e7f55 --at 2026-10-06T11:00:00+00:00
$C measure --goal 1 --job 04 --value 12 --branch --evidence foreman/jobs/J4/exam.json --at 2026-10-08T10:00:00+00:00
$C measure --goal 4 --job 04 --value 71 --branch --evidence foreman/jobs/J4/packing-times.json --at 2026-10-08T10:05:00+00:00
$C merged --job 04 --sha a90b3c6 --at 2026-10-08T11:00:00+00:00
$C measure --goal 2 --job 05 --value 18 --branch --evidence foreman/jobs/J5/exam.json --at 2026-10-12T12:00:00+00:00
$C waits-on --goal 2 --job 07 --text "4 refund checks wait on it"
$C add-job --job 11 --serves 4 --why "the delay can't be traced without each order's timeline"
$C wait held --job 05 --pr 41 --deferral "a declined card shows a generic message" --deferral "the receipt email has no plain-text part" \
  --answer-in "the Superintendent's session" --compact "/compact keep the commission and job 06; drop job 05's detail"
$C wait call --topic "Packing time" --goal 4 --text "An order still takes 71 s to reach packing, unchanged after jobs 03 and 04" \
  --recommendation "do job 11, order history, next, so the delay can be traced before more tuning" \
  --answer-in "the Superintendent's session" --meanwhile "Nothing else starts until 05 is merged."
$C spend extras --spent 12.40 --reserved 3.00
$C spend testing --spent 23.10 --reserved 4.20
$C drift --job 05 --text "an order noted as sent when it was only prepared"
for _ in 1 2 3 4; do $C reset --recovered; done
$C audit --unguarded 0
$C words --count 37
$C heard --at 2026-10-12T14:02:00+00:00
