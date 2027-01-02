"""The drawings, tables and look of the Topping Out website, and the pages they were first drawn for.

scripts/build_docs.py builds the site. It takes the moving parts of the front page from here as they are, and
scripts/docs_parts.py cuts the rest out of the pages this module draws (the crew map, the Order of works, the kit check,
the Logbook drawing and so on). Skill facts come from the Skill Atlas data (skills-wiki + each SKILL.md); the extra
sections on a skill or agent page come from docs/content/<skills|agents>/<name>.md.
"""

from __future__ import annotations

import html
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from build_foreman_playbook import inline  # noqa: E402
import build_foreman_playbook as PBK  # noqa: E402  (the playbooks' own Markdown reader, reused as is)
from wiki_graph_html import TEMPLATE as ATLAS_TEMPLATE, build_data, logo_uri  # noqa: E402

ROOT = SCRIPTS.parent
OUT = ROOT / "docs"
# the custom domain GitHub Pages serves docs/ at; written to docs/CNAME on every build, since the build clears docs/
DOMAIN = "toppingout.dev"
SITE_URL = "https://" + DOMAIN + "/"
# the link preview (1200x630, dark), drawn from the front page's own headline by scripts/og-card.mjs
OG_CARD = "assets/brand/og-card.png"
# Google Search Console ownership and the IndexNow key for Bing: permanent, written exactly as given on every build
SITE_KEYS = {"google720c4958b3eb3b19.html": "google-site-verification: google720c4958b3eb3b19.html",
             "eac87baadb45d8bbb1b9e41a06ef542f.txt": "eac87baadb45d8bbb1b9e41a06ef542f"}
CONTENT = OUT / "content"  # skills/<name>.md and agents/<name>.md

# the generated pages, copied unchanged into docs/raw/: (raw name, source)
RAW = {
    "route": ("raw/route.html", "flow.html"),
    "atlas": ("raw/atlas.html", "skills-wiki/graph.html"),
    "foreman": ("raw/foreman-playbook.html", "Foreman-Playbook.html"),
    "builder": ("raw/builder-playbook.html", "Builder-Playbook.html"),
    "board": ("raw/board.html", "examples/example-board/board.html"),
    "commission": ("raw/commission-board.html", "examples/example-commission/board.html"),
}
# the site plan: one sheet per page, in this order
SHEETS = [
    ("index.html", "Start"),
    ("start.html", "New here"),
    ("playbooks.html", "Who does what"),
    ("route.html", "Order of works"),
    ("rehearsal.html", "Rehearsal"),
    ("superintendent.html", "The Superintendent"),
    ("repo.html", "Your repo"),
    ("logbook.html", "Logbook"),
    ("skills.html", "Skills and agents"),
    ("atlas.html", "Skill Atlas"),
    ("board.html", "Example board"),
    ("requirements.html", "Requirements"),
    ("cloud.html", "Cloud setup"),
    ("burst.html", "Burst"),
]
# Brand marks for the requirements sheet, from Simple Icons (CC0): one 24x24 path each.
BRAND_PI = ('M420 280H280V140H0V0H420V280Z', 'M560 560H420V280H560V560Z', 'M140 560H0V140H140V280H280V420H140V560Z')
BRAND_MARKS = {
    'server': 'M2 3h20v7H2ZM5 5.5v2h2v-2ZM2 14h20v7H2ZM5 16.5v2h2v-2Z',  # drawn for the site: two rack units
    'gemini': 'M12 0C12 6.6 17.4 12 24 12C17.4 12 12 17.4 12 24C12 17.4 6.6 12 0 12C6.6 12 12 6.6 12 0Z',  # drawn for the site: a four-point spark
    'tailscale': 'M2 2h5v5H2ZM9.5 2h5v5h-5ZM17 2h5v5h-5ZM2 9.5h5v5H2ZM9.5 9.5h5v5h-5ZM17 9.5h5v5h-5ZM9.5 17h5v5h-5Z',  # drawn for the site: a grid of nodes
    'burst': 'M9 9h6v6H9ZM10.5 2h3v4.5h-3ZM10.5 17.5h3V22h-3ZM2 10.5h4.5v3H2ZM17.5 10.5H22v3h-4.5ZM4.2 2.8 7.4 6 6 7.4 2.8 4.2ZM19.8 2.8 21.2 4.2 18 7.4 16.6 6ZM6 16.6 7.4 18 4.2 21.2 2.8 19.8ZM18 16.6 21.2 19.8 19.8 21.2 16.6 18Z',  # drawn for the site: one block sent out to many
    'headset': 'M12 2a9 9 0 0 0-9 9v7a3 3 0 0 0 3 3h2v-8H5v-2a7 7 0 0 1 14 0v2h-3v8h2a3 3 0 0 0 3-3v-7a9 9 0 0 0-9-9Z',  # drawn for the site: a headset
    'bot': 'M11 2h2v3h6v13H5V5h6ZM8 9v3h3V9ZM13 9v3h3V9ZM8 14.5V16h8v-1.5ZM2 9h2v5H2ZM20 9h2v5h-2ZM8 19h3v3H8ZM13 19h3v3h-3Z',  # drawn for the site: a robot
    'openai': 'M22.2819 9.8211a5.9847 5.9847 0 0 0-.5157-4.9108 6.0462 6.0462 0 0 0-6.5098-2.9A6.0651 6.0651 0 0 0 4.9807 4.1818a5.9847 5.9847 0 0 0-3.9977 2.9 6.0462 6.0462 0 0 0 .7427 7.0966 5.98 5.98 0 0 0 .511 4.9107 6.051 6.051 0 0 0 6.5146 2.9001A5.9847 5.9847 0 0 0 13.2599 24a6.0557 6.0557 0 0 0 5.7718-4.2058 5.9894 5.9894 0 0 0 3.9977-2.9001 6.0557 6.0557 0 0 0-.7475-7.0729zm-9.022 12.6081a4.4755 4.4755 0 0 1-2.8764-1.0408l.1419-.0804 4.7783-2.7582a.7948.7948 0 0 0 .3927-.6813v-6.7369l2.02 1.1686a.071.071 0 0 1 .038.052v5.5826a4.504 4.504 0 0 1-4.4945 4.4944zm-9.6607-4.1254a4.4708 4.4708 0 0 1-.5346-3.0137l.142.0852 4.783 2.7582a.7712.7712 0 0 0 .7806 0l5.8428-3.3685v2.3324a.0804.0804 0 0 1-.0332.0615L9.74 19.9502a4.4992 4.4992 0 0 1-6.1408-1.6464zM2.3408 7.8956a4.485 4.485 0 0 1 2.3655-1.9728V11.6a.7664.7664 0 0 0 .3879.6765l5.8144 3.3543-2.0201 1.1685a.0757.0757 0 0 1-.071 0l-4.8303-2.7865A4.504 4.504 0 0 1 2.3408 7.872zm16.5963 3.8558L13.1038 8.364 15.1192 7.2a.0757.0757 0 0 1 .071 0l4.8303 2.7913a4.4944 4.4944 0 0 1-.6765 8.1042v-5.6772a.79.79 0 0 0-.407-.667zm2.0107-3.0231l-.142-.0852-4.7735-2.7818a.7759.7759 0 0 0-.7854 0L9.409 9.2297V6.8974a.0662.0662 0 0 1 .0284-.0615l4.8303-2.7866a4.4992 4.4992 0 0 1 6.6802 4.66zM8.3065 12.863l-2.02-1.1638a.0804.0804 0 0 1-.038-.0567V6.0742a4.4992 4.4992 0 0 1 7.3757-3.4537l-.142.0805L8.704 5.459a.7948.7948 0 0 0-.3927.6813zm1.0976-2.3654l2.602-1.4998 2.6069 1.4998v2.9994l-2.5974 1.4997-2.6067-1.4997Z',
    'windows': 'M0,0H11.377V11.372H0ZM12.623,0H24V11.372H12.623ZM0,12.623H11.377V24H0Zm12.623,0H24V24H12.623',
    'claude': 'm4.7144 15.9555 4.7174-2.6471.079-.2307-.079-.1275h-.2307l-.7893-.0486-2.6956-.0729-2.3375-.0971-2.2646-.1214-.5707-.1215-.5343-.7042.0546-.3522.4797-.3218.686.0608 1.5179.1032 2.2767.1578 1.6514.0972 2.4468.255h.3886l.0546-.1579-.1336-.0971-.1032-.0972L6.973 9.8356l-2.55-1.6879-1.3356-.9714-.7225-.4918-.3643-.4614-.1578-1.0078.6557-.7225.8803.0607.2246.0607.8925.686 1.9064 1.4754 2.4893 1.8336.3643.3035.1457-.1032.0182-.0728-.164-.2733-1.3539-2.4467-1.445-2.4893-.6435-1.032-.17-.6194c-.0607-.255-.1032-.4674-.1032-.7285L6.287.1335 6.6997 0l.9957.1336.419.3642.6192 1.4147 1.0018 2.2282 1.5543 3.0296.4553.8985.2429.8318.091.255h.1579v-.1457l.1275-1.706.2368-2.0947.2307-2.6957.0789-.7589.3764-.9107.7468-.4918.5828.2793.4797.686-.0668.4433-.2853 1.8517-.5586 2.9021-.3643 1.9429h.2125l.2429-.2429.9835-1.3053 1.6514-2.0643.7286-.8196.85-.9046.5464-.4311h1.0321l.759 1.1293-.34 1.1657-1.0625 1.3478-.8804 1.1414-1.2628 1.7-.7893 1.36.0729.1093.1882-.0183 2.8535-.607 1.5421-.2794 1.8396-.3157.8318.3886.091.3946-.3278.8075-1.967.4857-2.3072.4614-3.4364.8136-.0425.0304.0486.0607 1.5482.1457.6618.0364h1.621l3.0175.2247.7892.522.4736.6376-.079.4857-1.2142.6193-1.6393-.3886-3.825-.9107-1.3113-.3279h-.1822v.1093l1.0929 1.0686 2.0035 1.8092 2.5075 2.3314.1275.5768-.3218.4554-.34-.0486-2.2039-1.6575-.85-.7468-1.9246-1.621h-.1275v.17l.4432.6496 2.3436 3.5214.1214 1.0807-.17.3521-.6071.2125-.6679-.1214-1.3721-1.9246L14.38 17.959l-1.1414-1.9428-.1397.079-.674 7.2552-.3156.3703-.7286.2793-.6071-.4614-.3218-.7468.3218-1.4753.3886-1.9246.3157-1.53.2853-1.9004.17-.6314-.0121-.0425-.1397.0182-1.4328 1.9672-2.1796 2.9446-1.7243 1.8456-.4128.164-.7164-.3704.0667-.6618.4008-.5889 2.386-3.0357 1.4389-1.882.929-1.0868-.0062-.1579h-.0546l-6.3385 4.1164-1.1293.1457-.4857-.4554.0608-.7467.2307-.2429 1.9064-1.3114Z',
    'git': 'M13.09 23.549a1.54 1.54 0 0 1-2.18 0L.451 13.089a1.54 1.54 0 0 1 0-2.179l7.191-7.19 2.733 2.733a1.85 1.85 0 0 0 .964 2.326v6.66a1.849 1.849 0 1 0 1.54 0V8.957l2.508 2.508a1.85 1.85 0 1 0 1.09-1.09l-2.634-2.634a1.85 1.85 0 0 0-2.378-2.377L8.73 2.63 10.91.451a1.54 1.54 0 0 1 2.179 0l10.459 10.46a1.54 1.54 0 0 1 0 2.179z',
    'github': 'M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12',
    'nodedotjs': 'M11.998,24c-0.321,0-0.641-0.084-0.922-0.247l-2.936-1.737c-0.438-0.245-0.224-0.332-0.08-0.383 c0.585-0.203,0.703-0.25,1.328-0.604c0.065-0.037,0.151-0.023,0.218,0.017l2.256,1.339c0.082,0.045,0.197,0.045,0.272,0l8.795-5.076 c0.082-0.047,0.134-0.141,0.134-0.238V6.921c0-0.099-0.053-0.192-0.137-0.242l-8.791-5.072c-0.081-0.047-0.189-0.047-0.271,0 L3.075,6.68C2.99,6.729,2.936,6.825,2.936,6.921v10.15c0,0.097,0.054,0.189,0.139,0.235l2.409,1.392 c1.307,0.654,2.108-0.116,2.108-0.89V7.787c0-0.142,0.114-0.253,0.256-0.253h1.115c0.139,0,0.255,0.112,0.255,0.253v10.021 c0,1.745-0.95,2.745-2.604,2.745c-0.508,0-0.909,0-2.026-0.551L2.28,18.675c-0.57-0.329-0.922-0.945-0.922-1.604V6.921 c0-0.659,0.353-1.275,0.922-1.603l8.795-5.082c0.557-0.315,1.296-0.315,1.848,0l8.794,5.082c0.57,0.329,0.924,0.944,0.924,1.603 v10.15c0,0.659-0.354,1.273-0.924,1.604l-8.794,5.078C12.643,23.916,12.324,24,11.998,24z M19.099,13.993 c0-1.9-1.284-2.406-3.987-2.763c-2.731-0.361-3.009-0.548-3.009-1.187c0-0.528,0.235-1.233,2.258-1.233 c1.807,0,2.473,0.389,2.747,1.607c0.024,0.115,0.129,0.199,0.247,0.199h1.141c0.071,0,0.138-0.031,0.186-0.081 c0.048-0.054,0.074-0.123,0.067-0.196c-0.177-2.098-1.571-3.076-4.388-3.076c-2.508,0-4.004,1.058-4.004,2.833 c0,1.925,1.488,2.457,3.895,2.695c2.88,0.282,3.103,0.703,3.103,1.269c0,0.983-0.789,1.402-2.642,1.402 c-2.327,0-2.839-0.584-3.011-1.742c-0.02-0.124-0.126-0.215-0.253-0.215h-1.137c-0.141,0-0.254,0.112-0.254,0.253 c0,1.482,0.806,3.248,4.655,3.248C17.501,17.007,19.099,15.91,19.099,13.993z',
    'python': 'M14.25.18l.9.2.73.26.59.3.45.32.34.34.25.34.16.33.1.3.04.26.02.2-.01.13V8.5l-.05.63-.13.55-.21.46-.26.38-.3.31-.33.25-.35.19-.35.14-.33.1-.3.07-.26.04-.21.02H8.77l-.69.05-.59.14-.5.22-.41.27-.33.32-.27.35-.2.36-.15.37-.1.35-.07.32-.04.27-.02.21v3.06H3.17l-.21-.03-.28-.07-.32-.12-.35-.18-.36-.26-.36-.36-.35-.46-.32-.59-.28-.73-.21-.88-.14-1.05-.05-1.23.06-1.22.16-1.04.24-.87.32-.71.36-.57.4-.44.42-.33.42-.24.4-.16.36-.1.32-.05.24-.01h.16l.06.01h8.16v-.83H6.18l-.01-2.75-.02-.37.05-.34.11-.31.17-.28.25-.26.31-.23.38-.2.44-.18.51-.15.58-.12.64-.1.71-.06.77-.04.84-.02 1.27.05zm-6.3 1.98l-.23.33-.08.41.08.41.23.34.33.22.41.09.41-.09.33-.22.23-.34.08-.41-.08-.41-.23-.33-.33-.22-.41-.09-.41.09zm13.09 3.95l.28.06.32.12.35.18.36.27.36.35.35.47.32.59.28.73.21.88.14 1.04.05 1.23-.06 1.23-.16 1.04-.24.86-.32.71-.36.57-.4.45-.42.33-.42.24-.4.16-.36.09-.32.05-.24.02-.16-.01h-8.22v.82h5.84l.01 2.76.02.36-.05.34-.11.31-.17.29-.25.25-.31.24-.38.2-.44.17-.51.15-.58.13-.64.09-.71.07-.77.04-.84.01-1.27-.04-1.07-.14-.9-.2-.73-.25-.59-.3-.45-.33-.34-.34-.25-.34-.16-.33-.1-.3-.04-.25-.02-.2.01-.13v-5.34l.05-.64.13-.54.21-.46.26-.38.3-.32.33-.24.35-.2.35-.14.33-.1.3-.06.26-.04.21-.02.13-.01h5.84l.69-.05.59-.14.5-.21.41-.28.33-.32.27-.35.2-.36.15-.36.1-.35.07-.32.04-.28.02-.21V6.07h2.09l.14.01zm-6.47 14.25l-.23.33-.08.41.08.41.23.33.33.23.41.08.41-.08.33-.23.23-.33.08-.41-.08-.41-.23-.33-.33-.23-.41-.08-.41.08z',
    'openrouter': 'M16.778 1.844v1.919q-.569-.026-1.138-.032-.708-.008-1.415.037c-1.93.126-4.023.728-6.149 2.237-2.911 2.066-2.731 1.95-4.14 2.75-.396.223-1.342.574-2.185.798-.841.225-1.753.333-1.751.333v4.229s.768.108 1.61.333c.842.224 1.789.575 2.185.799 1.41.798 1.228.683 4.14 2.75 2.126 1.509 4.22 2.11 6.148 2.236.88.058 1.716.041 2.555.005v1.918l7.222-4.168-7.222-4.17v2.176c-.86.038-1.611.065-2.278.021-1.364-.09-2.417-.357-3.979-1.465-2.244-1.593-2.866-2.027-3.68-2.508.889-.518 1.449-.906 3.822-2.59 1.56-1.109 2.614-1.377 3.978-1.466.667-.044 1.418-.017 2.278.02v2.176L24 6.014Z',
    'gnubash': 'M21.038,4.9l-7.577-4.498C13.009,0.134,12.505,0,12,0c-0.505,0-1.009,0.134-1.462,0.403L2.961,4.9 C2.057,5.437,1.5,6.429,1.5,7.503v8.995c0,1.073,0.557,2.066,1.462,2.603l7.577,4.497C10.991,23.866,11.495,24,12,24 c0.505,0,1.009-0.134,1.461-0.402l7.577-4.497c0.904-0.537,1.462-1.529,1.462-2.603V7.503C22.5,6.429,21.943,5.437,21.038,4.9z M15.17,18.946l0.013,0.646c0.001,0.078-0.05,0.167-0.111,0.198l-0.383,0.22c-0.061,0.031-0.111-0.007-0.112-0.085L14.57,19.29 c-0.328,0.136-0.66,0.169-0.872,0.084c-0.04-0.016-0.057-0.075-0.041-0.142l0.139-0.584c0.011-0.046,0.036-0.092,0.069-0.121 c0.012-0.011,0.024-0.02,0.036-0.026c0.022-0.011,0.043-0.014,0.062-0.006c0.229,0.077,0.521,0.041,0.802-0.101 c0.357-0.181,0.596-0.545,0.592-0.907c-0.003-0.328-0.181-0.465-0.613-0.468c-0.55,0.001-1.064-0.107-1.072-0.917 c-0.007-0.667,0.34-1.361,0.889-1.8l-0.007-0.652c-0.001-0.08,0.048-0.168,0.111-0.2l0.37-0.236 c0.061-0.031,0.111,0.007,0.112,0.087l0.006,0.653c0.273-0.109,0.511-0.138,0.726-0.088c0.047,0.012,0.067,0.076,0.048,0.151 l-0.144,0.578c-0.011,0.044-0.036,0.088-0.065,0.116c-0.012,0.012-0.025,0.021-0.038,0.028c-0.019,0.01-0.038,0.013-0.057,0.009 c-0.098-0.022-0.332-0.073-0.699,0.113c-0.385,0.195-0.52,0.53-0.517,0.778c0.003,0.297,0.155,0.387,0.681,0.396 c0.7,0.012,1.003,0.318,1.01,1.023C16.105,17.747,15.736,18.491,15.17,18.946z M19.143,17.859c0,0.06-0.008,0.116-0.058,0.145 l-1.916,1.164c-0.05,0.029-0.09,0.004-0.09-0.056v-0.494c0-0.06,0.037-0.093,0.087-0.122l1.887-1.129 c0.05-0.029,0.09-0.004,0.09,0.056V17.859z M20.459,6.797l-7.168,4.427c-0.894,0.523-1.553,1.109-1.553,2.187v8.833 c0,0.645,0.26,1.063,0.66,1.184c-0.131,0.023-0.264,0.039-0.398,0.039c-0.42,0-0.833-0.114-1.197-0.33L3.226,18.64 c-0.741-0.44-1.201-1.261-1.201-2.142V7.503c0-0.881,0.46-1.702,1.201-2.142l7.577-4.498c0.363-0.216,0.777-0.33,1.197-0.33 c0.419,0,0.833,0.114,1.197,0.33l7.577,4.498c0.624,0.371,1.046,1.013,1.164,1.732C21.686,6.557,21.12,6.411,20.459,6.797z',
    'powershell': 'M23.181 2.974c.568 0 .923.463.792 1.035l-3.659 15.982c-.13.572-.697 1.035-1.265 1.035H.819c-.568 0-.923-.463-.792-1.035L3.686 4.009c.13-.572.697-1.035 1.265-1.035zm-8.375 9.346c.251-.394.227-.905-.09-1.243L9.122 5.125c-.38-.404-1.037-.407-1.466-.003-.429.402-.468 1.056-.088 1.46l4.662 4.96v.11l-7.42 5.374c-.45.327-.533.977-.187 1.453.346.476.991.597 1.44.27l8.229-5.91c.28-.196.438-.365.514-.52zm-2.796 4.399a.928.928 0 00-.934.923c0 .51.418.923.934.923h4.433a.928.928 0 00.934-.923.928.928 0 00-.934-.923z',
}


# The site's own copy of the Skill Atlas. skills-wiki/graph.html belongs to the development session and is never
# edited here: the build copies it into docs/raw/ and makes these changes to the copy only, so it fits beside the site
# plan (drawn a little smaller rather than cut off) and its group labels wrap instead of trailing off. Each change must
# find its text exactly once; if the Atlas changes at its source, the build stops and says which one to look at.
ATLAS_SITE_EDITS = [('<h2>From sketch to sign-off</h2>', '<h2>From sketch to sign&#8209;off</h2>'), ('COLW=Math.max(MINCOL,Math.floor((stage.clientWidth-PADX*2+40)/cols.length))', 'COLW=Math.max(MINCOL,Math.floor((stage.clientWidth-PADX*2)/cols.length))'), ('  groups.filter(g=>g.family===f).forEach(g=>{g.x=x;g.y=y+4;y+=18;g.ids.forEach(id=>{pos[id]={x:x+8,y:y+8};y+=ROW});y+=GAP});', '  groups.filter(g=>g.family===f).forEach(g=>{g.x=x;g.y=y+4;g.lines=lblLines(g);y+=18+12*(g.lines.length-1);g.ids.forEach(id=>{pos[id]={x:x+8,y:y+8};y+=ROW});y+=GAP});'), (' const W=PADX*2+cols.length*COLW-40;\n svg.setAttribute("width",W);svg.setAttribute("height",H+10);svg.setAttribute("viewBox","0 0 "+W+" "+(H+10))}', ' const W=PADX*2+cols.length*COLW;\n svg.setAttribute("viewBox","0 0 "+W+" "+(H+10));svg.dataset.w=W;svg.dataset.h=H+10;fit()}\nfunction fit(){const W=+svg.dataset.w,Hh=+svg.dataset.h,k=Math.min(1,stage.clientWidth/W),z=k>=.72?k:1;svg.setAttribute("width",Math.floor(W*z));svg.setAttribute("height",Math.ceil(Hh*z))}'), ('function layout(){', 'const lblText=g=>g.name.split(":")[0].replace(/\\s*\\(.*\\)\\s*$/,"").replace(/^The /,"");\nfunction lblLines(g){const m=document.createElementNS(NS,"text");m.setAttribute("class","grp-lbl");svg.appendChild(m);const room=COLW-34,fits=s=>{m.textContent=s;return m.getComputedTextLength()<=room};\n const full=lblText(g);let out=[full];if(!fits(full)){const w=full.split(" ");let a=w.slice();while(a.length>1&&!fits(a.join(" ")))a.pop();out=[a.join(" "),w.slice(a.length).join(" ")]}\n svg.removeChild(m);return out}\nfunction layout(){'), ('t.textContent=g.name.split(":")[0].replace(/\\s*\\(.*\\)\\s*$/,"").replace(/^The /,"");svg.appendChild(t);lbls.push(t)});', 'g.lines.forEach((ln,k)=>{const sp=document.createElementNS(NS,"tspan");sp.setAttribute("x",g.x);if(k)sp.setAttribute("dy",12);sp.textContent=ln;t.appendChild(sp)});svg.appendChild(t);lbls.push(t)});'), (' fitLbls();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitLbls);\n', ''), ('let rz;window.addEventListener("resize",()=>{clearTimeout(rz);rz=setTimeout(()=>{const was=COLW;layout();if(COLW!==was){build();paint()}},120)});', 'if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{build();paint()});\nlet rz;window.addEventListener("resize",()=>{clearTimeout(rz);rz=setTimeout(()=>{build();paint()},120)});')]

# the site's own edits on top of the Atlas: the route numbered by the Order of works' 11 steps (SITE_N, filled in by
# atlas_site_copy), one line in the side panel, and the docket's step number to match
ATLAS_SITE_EDITS += [
    ('function routeHTML(){', 'const SITE_N=__SITE_N__,SITE_IC=__SITE_IC__,SITE_MEM=__SITE_MEM__;\nfunction routeHTML(){'),
    ("""if(r[0]==="pl")return '<li class="f-kit"><span class="pl">'""", """if(r[0]==="pl")return '<li class="f-kit" data-n="'+(SITE_N[r[1]]||"")+'"><span class="pl">'"""),
    ("""return '<li class="f-'+n.family+'"><button type="button" class="sb\"""", """return '<li class="f-'+n.family+'" data-n="'+(SITE_N[n.id]||"")+'"><button type="button" class="sb\""""),
    ("""'<b>'+String(i+1).padStart(2,"0")+'</b><span>of '+STEPS.length+'</span>'""", """'<b>'+(SITE_N[n.id]||String(i+1).padStart(2,"0"))+'</b><span>of 11</span>'"""),
    ("(says.length?'<div class=\"bx\"><span class=\"lbl\">Say it</span><div class=\"says\">'+says.map(s=>'<span>'+esc(s)+'</span>').join(\"\")+'</div></div>':'')+", ""),
    ('<span class="lbl">On site</span>', '<span class="lbl">Where it fits</span>'),
    ("'<div class=\"stamp\">'+esc(n.type)+'</div></div>'", "'</div>'"),
    ("<b>step '+(i+1)+'</b> of '+STEPS.length+'", "<b>step '+(SITE_N[STEPS[i]]||i+1)+'</b> of 11"),
    ("title=\"'+esc(byId[id].label)+'\">'+(k+1)+'</button>'", "title=\"'+esc(byId[id].label)+'\">'+(SITE_N[id]||k+1)+'</button>'"),
    ('<p class="what">The map groups every skill and agent by stage; this is the order a project runs them. Pick a step here or anything on the map.</p>',
     '<p class="what">Pick a step here, or anything on the map, to see what it connects to.</p>'),
]
# the Atlas card, made to match a skill's full page: a link through to it, the group's icon in the badge, Not for as the
# no-entry sign, When as the label, a group name that wraps, and no old name in the footer
ATLAS_SITE_EDITS += [
    (r"""(n.blurb?'<p class="lead">'+esc(n.blurb)+'</p>':'')+""",
     r"""(n.blurb?'<p class="lead">'+esc(n.blurb)+'</p>':'')+'<a class="sfull" href="../'+(n.type==="agent"?"agents":"skills")+'/'+encodeURIComponent(n.label)+'.html" target="_top"><span>Full page</span><small>sample, questions, checks</small><i aria-hidden="true">&rarr;</i></a>'+"""),
    (r"""'<b>'+code+'</b><span>'+esc(n.type)+'</span>'""",
     r"""'<svg class="kib" viewBox="0 0 24 24" aria-hidden="true">'+SITE_IC[n.type==="agent"?"agents":(SITE_MEM.includes(n.id)?"memory":"toolkit")]+'</svg><span>'+esc(n.type)+'</span>'"""),
    (r"""'<div class="notice"><b>Not for</b><p>'+esc(n.not.replace(/^Not for\s*/i,"").replace(/^Not the\s*/i,"the "))+'</p></div>'""",
     r"""'<p class="knot"><i aria-hidden="true"></i><b>Not for</b><span>'+(t=>t.charAt(0).toUpperCase()+t.slice(1))(esc(n.not.replace(/^Not for\s*/i,"").replace(/^Not the\s*/i,"the ")))+'</span></p>'"""),
    ('<span class="lbl">When to use it</span>', '<span class="lbl">When</span>'),
    (r"""'</span>'+(n.old?'<span>old name '+esc(n.old)+'</span>':'')+'</div></div>'""", r"""'</span></div></div>'"""),
]
# the Atlas's route stops that are not a skill, by the Order of works step they belong to
ATLAS_STOP_STEP = {"work orders": "Build", "PR": "Open the PR", "merge": "Merge"}

ATLAS_SITE_EXTRA = r"""<style>
/* inside the site: the site's header and theme toggle stand in for the Atlas's own */
header,.theme-toggle{display:none!important}
/* the card, as on a skill's full page */
.dkt .eyebrow{white-space:normal;overflow:visible}
.dkt .no .kib{width:44px;height:44px;padding:4px;background:#F4F4EF;border:2px solid #101316;display:block;margin-bottom:5px}
.sfull{display:grid;grid-template-columns:1fr auto;align-items:center;gap:0 10px;margin:0 18px 16px;padding:8px 10px 8px 12px;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 #101316;text-decoration:none;transition:transform .12s,box-shadow .12s}
.sfull span{font:800 17px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
.sfull small{grid-column:1;font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:#4A3A00}
.sfull i{grid-column:2;grid-row:1/span 2;font:800 22px/1 "Public Sans",sans-serif;font-style:normal}
.sfull:hover,.sfull:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 #101316}
.dkt .knot{display:flex;align-items:stretch;margin:2px 18px 16px;padding:0;border:2px solid #101316;background:#F4F4EF;color:#101316;box-shadow:3px 3px 0 #101316}
.dkt .knot i{flex:none;width:36px;display:grid;place-items:center;background:#C42B1C;border-right:2px solid #101316}
.dkt .knot i::before{content:"";width:16px;height:16px;border-radius:50%;border:3px solid #fff;background:linear-gradient(45deg,transparent 42%,#fff 42% 58%,transparent 58%)}
.dkt .knot b{display:flex;align-items:center;padding:0 8px;font:800 14px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.04em;color:#C42B1C;white-space:nowrap}
.dkt .knot span{padding:8px 10px 8px 0;font-size:13px;line-height:1.45;color:#101316}
@media (prefers-reduced-motion:reduce){.sfull{transition:none}}
/* the route numbered by the 11 steps */
.steps li[data-n]::before{content:attr(data-n)}
/* on a phone the map scrolls sideways; say so */
@media (max-width:640px){#stage::before{content:"Swipe the map \2192";position:sticky;left:0;display:block;width:max-content;margin:8px 0 0 12px;padding:4px 8px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;background:var(--hivis);color:#101316}}
/* the site's scrollbars here too */
html{scrollbar-color:#646C70 transparent}*{scrollbar-width:thin}
/* the site copy: each link drawn in the colour of the stage it leaves; a picked link still turns ink */
.edge.c-plan{stroke:var(--plan)}.edge.c-run{stroke:var(--run)}.edge.c-inspect{stroke:var(--inspect)}.edge.c-close{stroke:var(--close)}.edge.c-kit{stroke:var(--kit)}
.edge[class*="c-"]{stroke-opacity:.55;stroke-width:1.5}
svg.has-sel .edge.hot{stroke-opacity:1}
/* the route player */
.legend .play{margin-left:auto;display:inline-flex;align-items:center;gap:8px;font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;
 padding:8px 12px;border:2px solid #101316;background:#101316;color:#FBB401;cursor:pointer}
.legend .play:hover,.legend .play:focus-visible{background:#FBB401;color:#101316}
.legend .play[aria-pressed="true"]{background:#FBB401;color:#101316}
:root[data-theme="dark"] .legend .play{border-color:#FBB401}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .legend .play{border-color:#FBB401}}
.legend .pstep{font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;color:var(--ink-3);min-width:9ch}
.legend .pbar{width:120px;height:6px;background:var(--line);overflow:hidden}.legend .pbar i{display:block;height:100%;width:0;background:#FBB401;transition:width .4s}
.node.sel .shape{animation:route-pulse 1.1s ease-out 1}
@keyframes route-pulse{0%{stroke-width:9}100%{stroke-width:2.4}}
@media (prefers-reduced-motion:reduce){.node.sel .shape{animation:none}}
</style>
<script>(function(){var svg=document.getElementById("g"),leg=document.getElementById("legend"),det=document.getElementById("detail");if(!svg||!leg||!det)return;
/* colour every link by the stage of the skill it leaves, again whenever the map is redrawn */
function fam(id){id=id.split("/").pop();var g=[].filter.call(svg.querySelectorAll("g.node"),function(n){return (n.getAttribute("aria-label")||"").split(",")[0]===id})[0];
 var m=g&&/f-(\w+)/.exec(g.getAttribute("class")||"");return m?m[1]:""}
function tint(){var cache={};[].forEach.call(svg.querySelectorAll("path.edge"),function(e){var a=e.getAttribute("data-a")||(e.dataset&&e.dataset.a);if(!a)return;
 var f=cache[a]||(cache[a]=fam(a));if(f&&!e.classList.contains("c-"+f))e.classList.add("c-"+f)})}
/* the group labels are drawn before the links; lift them on top after every redraw so their halo hides the lines behind them */
function lift(){var l=svg.querySelectorAll("text.grp-lbl");if(!l.length||svg.lastElementChild.classList.contains("grp-lbl"))return;[].forEach.call(l,function(t){svg.appendChild(t)})}
tint();lift();new MutationObserver(function(){tint();lift()}).observe(svg,{childList:true});
/* play the route: step through the route's skills in order, each lit on the map with its docket open */
var order=[].map.call(det.querySelectorAll(".sb[data-id]"),function(b){return b.getAttribute("data-id")});if(!order.length)return;
var b=document.createElement("button"),st=document.createElement("span"),bar=document.createElement("span");b.type="button";b.className="play";b.setAttribute("aria-pressed","false");b.textContent="\u25B6 Play the route";
st.className="pstep";bar.className="pbar";bar.innerHTML="<i></i>";st.hidden=bar.hidden=true;leg.appendChild(b);leg.appendChild(st);leg.appendChild(bar);
var k=-1,t=0,auto=false,STEP=2000;
function node(id){return [].filter.call(svg.querySelectorAll("g.node"),function(n){return (n.getAttribute("aria-label")||"").split(",")[0]===id})[0]}
function sel(){var s=svg.querySelector("g.node.sel");return s?(s.getAttribute("aria-label")||"").split(",")[0]:null}
function go(id){if(sel()===id)return;var x=det.querySelector('[data-id="'+id+'"]');auto=true;if(x)x.click();else{var n=node(id);n&&n.dispatchEvent(new MouseEvent("click",{bubbles:true}))}auto=false}
function show(i){k=i;go(order[i]);st.textContent="Step "+(SITE_N[order[i]]||i+1)+" of 11";bar.firstChild.style.width=(100*(i+1)/order.length)+"%";
 var n=node(order[i]),stage=document.getElementById("stage");if(n&&stage){var r=n.getBoundingClientRect(),s=stage.getBoundingClientRect();if(r.top<s.top||r.bottom>s.bottom)stage.scrollTop+=r.top-s.top-s.height/3}}
function stop(clear){clearTimeout(t);if(k<0)return;k=-1;b.textContent="\u25B6 Play the route";b.setAttribute("aria-pressed","false");st.hidden=bar.hidden=true;if(clear){var s=sel();if(s){auto=true;var n=node(s);n&&n.dispatchEvent(new MouseEvent("click",{bubbles:true}));auto=false}}}
function tick(){if(k<0)return;if(k+1<order.length){show(k+1);t=setTimeout(tick,STEP)}else t=setTimeout(function(){stop(true)},STEP)}
b.addEventListener("click",function(){if(k>=0){stop(false);return}b.textContent="\u25A0 Stop";b.setAttribute("aria-pressed","true");st.hidden=bar.hidden=false;show(0);t=setTimeout(tick,STEP)});
/* the reader takes over the moment they pick anything themselves */
document.addEventListener("click",function(e){if(k>=0&&!auto&&e.isTrusted&&!b.contains(e.target))stop(false)},true);
})()</script>"""


# The About page: who drew the plans. Draft text, for the owner to rework; floors marked "tbw" are placeholders.
ABOUT = {
    "name": "Kai Thought Architect",
    "line": "I build AI coding systems.",
    "intro": "I'm Kai, the thought architect. For nearly three years I've been building systems that let AI write code without me babysitting it. Every one of them was built on the lessons of the one before. This is how they stack up.",
    "links": [("GitHub", "https://github.com/kaithoughtarchitect"), ("Reddit", "https://www.reddit.com/user/Kai_ThoughtArchitect/")],
    # the systems, newest first: (name, when, what it taught, placeholder?)
    # (name, when, what it changed, why it was needed, placeholder?, link)
    "floors": [
        ("Topping Out", "now, first called Foreman", "Split the work by trust: a foreman decides, the builder you choose builds, another model family checks.", "Specialist teams were costly, and still checked by one model family.", False, ""),
        ("Journeyman", "2026", "Broke each job into stages, requirements, design, task list, build, review, with a specialist agent for each, and had a separate agent score the plan before any code.", "A single agent was marking its own homework.", False, ""),
        ("Noderr", "summer 2025", "Handed the bookkeeping to the AI, and traced every change through everything it touched.", "Maps and trackers kept by hand drifted away from the code.", False, "https://github.com/kaithoughtarchitect/noderr"),
        ("Pathfinder", "spring 2025", "Drew the whole app as a map, gave each part a spec, and marked nothing done until verified.", "So the AI could build fast without the app losing its shape.", False, ""),
    ],
    "next": "Topping Out is the latest floor, not the last. Each system so far has been built on the one below it, and the next will be built on this one.",
}


def about_floors() -> str:
    """The systems as storeys, newest first: the date on the height gauge, then the floor's plate, what it changed and why
    it was needed. The top floor links on to how Topping Out works; a floor with a repo links to it."""
    out = []
    total = len(ABOUT["floors"])
    for k, (name, when, what, why, tbw, url) in enumerate(ABOUT["floors"]):
        no = total - k
        link = (f'<a class="flurl" href="{esc(url)}" rel="noopener" target="_blank">On GitHub &#8599;</a>' if url
                else '<a class="flurl" href="route.html">See how Topping Out works &rarr;</a>' if k == 0 else "")
        out.append(f'<li class="fl{" top" if k == 0 else ""}{" tbw" if tbw else ""}">'
                   + ("" if tbw else f'<span class="flw">{esc(when)}</span>')
                   + f'<article class="flc"><span class="flno"><small>Floor</small>{no:02d}</span>'
                   f'<div class="flb"><h3>{esc(name)}</h3><span class="flk">What it changed</span><p>{esc(what)}</p></div>'
                   f'<div class="flwhy"><span class="flk">Why it was needed</span><p>{esc(why)}</p>{link}</div>'
                   + ('<em class="tbwtag">To be written</em>' if tbw else "") + "</article></li>")
    return "".join(out)


def atlas_site_copy(text: str) -> str:
    for i, (old, new) in enumerate(ATLAS_SITE_EDITS, 1):
        if text.count(old) != 1:
            raise SystemExit(f"build_site: the Skill Atlas changed at its source; site edit {i} of {len(ATLAS_SITE_EDITS)} no longer applies: {old[:60]!r}")
        text = text.replace(old, new)
    steps = [st for st, *_r in FRONT["route_once"] + FRONT["route_loop"]]
    n = {sid: f"{k:02d}" for sid, (k, _name, _a) in step_of_skill().items()}
    n.update({stop: f"{steps.index(st) + 1:02d}" for stop, st in ATLAS_STOP_STEP.items()})
    return (text.replace("__SITE_N__", json.dumps(n)).replace("__SITE_IC__", json.dumps(KIND_ICONS)).replace("__SITE_MEM__", json.dumps(MEMORY_SKILLS))
            + ATLAS_SITE_EXTRA)


def brand_mark(m: str, colour: str) -> str:
    """A tool's logo: a raster or SVG file in assets/brands/ ("img:name"), the Pi blocks, or a Simple Icons path."""
    if m and m.startswith("img:"):
        return f'<span class="lg img"><img src="assets/brands/{m[4:] if "." in m else m[4:] + ".png"}" alt="" width="52" height="52"></span>'
    if m == "pi":
        return '<span class="lg"><svg viewBox="0 0 560 560" aria-hidden="true">' + "".join(f'<path class="pi" d="{d}"/>' for d in BRAND_PI) + "</svg></span>"
    if m:
        fill = "" if not colour else ' fill="' + colour + '"'
        return f'<span class="lg{"" if colour else " mono"}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{BRAND_MARKS[m]}"{fill}/></svg></span>'
    return '<span class="lg ini" style="background:#5B6368" aria-hidden="true">+</span>'


def sheet_no(page: str) -> str:
    """A sheet's number on the site plan, two digits."""
    return f"{[h for h, _ in SHEETS].index(page) + 1:02d}"


def _hat(fill: str, prop: str) -> str:
    return ('<svg class="ri" viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
            f'<path d="M9 30C9 18 16 11 24 11S39 18 39 30Z" fill="{fill}" stroke="#101316" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M21 11.6V30M27 11.6V30" stroke="#101316" stroke-width="2" opacity=".35"/>'
            f'<rect x="5" y="29.5" width="38" height="5.5" fill="{fill}" stroke="#101316" stroke-width="2.4" stroke-linejoin="round"/>'
            f'{prop}</svg>')


ROLE_ICONS = {
    # the foreman: white hat, a pencil for the work orders
    "foreman": _hat("#F4F4EF", '<g transform="rotate(-40 37 39)"><rect x="28" y="36" width="16" height="6" fill="#FBB401" stroke="#101316" stroke-width="2"/>'
                    '<path d="M44 36l5 3-5 3Z" fill="#E9D7B0" stroke="#101316" stroke-width="2" stroke-linejoin="round"/></g>'),
    # the builder: hat yellow, a brick
    "builder": _hat("#FBB401", '<rect x="27" y="35" width="17" height="9" fill="#C8553D" stroke="#101316" stroke-width="2.2"/>'
                    '<path d="M27 39.5h17M35.5 35v4.5" stroke="#101316" stroke-width="1.6"/>'),
    # the master builder: hat orange, the foreman's pencil on the builder's brick (it plans and builds)
    "master": _hat("#F07D1A", '<rect x="21" y="37" width="15" height="8" fill="#C8553D" stroke="#101316" stroke-width="2.2"/>'
                   '<path d="M21 41h15M28.5 37v4" stroke="#101316" stroke-width="1.6"/>'
                   '<g transform="rotate(-40 40 36)"><rect x="33" y="33" width="13" height="5.5" fill="#FBB401" stroke="#101316" stroke-width="2"/>'
                   '<path d="M46 33l4.5 2.75-4.5 2.75Z" fill="#E9D7B0" stroke="#101316" stroke-width="2" stroke-linejoin="round"/></g>'),
    # the Superintendent: a blue hat with a star, and the charter on a clipboard (it runs a whole board under a commission)
    "superintendent": _hat("#3F7FD9", '<path d="M24 15.6l1.9 3.9 4.3.6-3.1 3 .7 4.2-3.8-2-3.8 2 .7-4.2-3.1-3 4.3-.6Z" fill="#FBB401" stroke="#101316" stroke-width="1.3" stroke-linejoin="round"/>'
                            '<rect x="27" y="33" width="15" height="13" fill="#F4F4EF" stroke="#101316" stroke-width="2.2"/><rect x="31.5" y="30.8" width="6" height="3.6" fill="#101316"/><path d="M30 38.2h9M30 41.8h6" stroke="#101316" stroke-width="1.6"/>'),
    # the inspectors: the inspection scan's green, a magnifier
    "inspectors": _hat("#3FAE6A", '<circle cx="35" cy="38" r="6" fill="#DDEFE3" stroke="#101316" stroke-width="2.4"/>'
                       '<path d="M39.5 42.5l5 5" stroke="#101316" stroke-width="3.2" stroke-linecap="round"/>'),
    # the owner: no hat, a rubber stamp; giving the word
    "you": ('<svg class="ri" viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
            '<path d="M19 8h10v6c0 3 4 5 4 9H15c0-4 4-6 4-9Z" fill="#101316"/>'
            '<rect x="10" y="23" width="28" height="7" fill="#101316"/>'
            '<rect x="7" y="34" width="34" height="9" fill="none" stroke="#101316" stroke-width="2.4"/>'
            '<path d="M13 38.5l3 3 6-6" fill="none" stroke="#101316" stroke-width="2.6" stroke-linecap="square"/>'
            '<path d="M25 38.5h11" stroke="#101316" stroke-width="2.6"/></svg>'),
}

# GitHub's mark (Octicons mark-github), for the link to the repo
GH_MARK = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94"
           "-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07"
           "-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27"
           " 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07"
           "-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")

# Why Topping Out, as four landscape safety signs bolted to the site hoarding: a black band with the sign's
# wording, a colour panel with the pictogram, and the claim beside it. Each pictogram acts its pillar out on a
# loop: a tower tops out overnight under the crane; two different hats tick one checklist and it is stamped;
# three sizes of hat fill in the same drawn wall; a handover card is filed in the site diary. CSS keyframes
# only; the resting frame (what reduced motion shows) is always the finished picture.
def _sign_hat(cx: int, y: int, fill: str, k: float = 1.0) -> str:
    return (f'<g transform="translate({cx} {y}) scale({k})"><path d="M-13 0c0-10 5-16 13-16s13 6 13 16Z" fill="{fill}" stroke="#101316" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<rect x="-17" y="-1" width="34" height="5" fill="{fill}" stroke="#101316" stroke-width="2.5" stroke-linejoin="round"/></g>')


# (colour, the band's wording, the picture's label, the picture), in the order of FRONT["pillars"]
SIGNS = [
    ("night", "Works continue overnight", "A tower tops out overnight: three jobs merged by morning",
     '<g class="sky"><circle cx="124" cy="26" r="10" fill="#F4E9C8"/><circle cx="128" cy="23" r="9" fill="#14233B"/></g>'
     + "".join(f'<circle class="star" style="animation-delay:{d}s" cx="{x}" cy="{y}" r="1.4" fill="#fff"/>'
               for x, y, d in [(16, 20, 0), (40, 44, 1.1), (84, 14, .5), (148, 58, 1.7), (62, 30, 2.3), (14, 72, .8)])
     + '<path d="M126 132V50M100 50h44M126 40l-22 10M126 40l16 10M126 50v-10" fill="none" stroke="#FBB401" stroke-width="2.5" stroke-linejoin="round"/>'
     '<path d="M108 50v14" stroke="#FBB401" stroke-width="1.5"/><rect x="103" y="64" width="10" height="5" fill="#FBB401"/>'
     '<rect x="50" y="82" width="56" height="50" fill="#2A3A52"/><path d="M12 133h136" stroke="#4E627E" stroke-width="3"/>'
     + "".join(f'<rect class="win w{n}" x="{x}" y="{y}" width="10" height="8" fill="#FBB401"/>'
               for n, y in ((1, 118), (2, 103), (3, 88)) for x in (56, 73, 90))
     + "".join(f'<text x="44" y="{y + 8}" text-anchor="end" class="tag job j{n}" fill="#FBB401">J{10 + n}</text>' for n, y in ((1, 118), (2, 103), (3, 88)))
     + '<g class="flag"><path d="M64 82V64" stroke="#E7EAE5" stroke-width="2"/><path d="M65 64h14l-4 4 4 4h-14Z" fill="#3FAE6A"/></g>'
     '<text x="80" y="152" text-anchor="middle" class="tag mg" fill="#F4E9C8">3 JOBS MERGED</text>'),
    ("yellow", "Inspection zone", "Two different hats check one list: every row ticked, then stamped PASS",
     _sign_hat(46, 34, "#3FAE6A") + _sign_hat(114, 34, "#1F5FA8")
     + '<path d="M46 42l16 14M114 42L98 56" stroke="#101316" stroke-width="2" stroke-dasharray="3 3"/>'
     '<rect x="42" y="58" width="76" height="88" fill="#F4F4EF" stroke="#101316" stroke-width="3"/><rect x="42" y="58" width="76" height="13" fill="#101316"/>'
     '<text x="80" y="68" text-anchor="middle" class="tag" fill="#FBB401" style="font-size:7px">LEDGER</text>'
     + "".join(f'<path d="M51 {y}h38" stroke="#101316" stroke-width="3" opacity=".45"/>'
               f'<path class="tk" style="animation-delay:{k * 0.45:.2f}s" d="M96 {y}l4.5 4.5l9-10" fill="none" stroke="#1E7B4A" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
               for k, y in enumerate((84, 98, 112, 126)))
     + '<g class="stamp"><rect x="92" y="124" width="52" height="20" fill="#F4F4EF" stroke="#C42B1C" stroke-width="2.5"/>'
     '<text x="118" y="138" text-anchor="middle" class="tag big" fill="#C42B1C" style="font-size:10px">PASS</text></g>'),
    ("blue", "Bring your own model", "Three sizes of hat, one drawn wall: whichever builds, it builds what is drawn",
     _sign_hat(36, 44, "#F07D1A", 1.2) + _sign_hat(84, 44, "#FBB401") + _sign_hat(124, 44, "#F4F4EF", .8)
     + '<path d="M36 54v8h88v-6M84 52v22" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="3 3"/>'
     '<rect x="29" y="76" width="102" height="44" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="4 3" opacity=".8"/>'
     + "".join(f'<rect class="brk" style="animation-delay:{k * 0.32:.2f}s" x="{x}" y="{y}" width="22" height="11" fill="#fff"/>'
               for k, (x, y) in enumerate([(33, 106), (57, 106), (81, 106), (105, 106), (45, 92.5), (69, 92.5), (93, 92.5), (33, 79), (57, 79), (81, 79), (105, 79)]))
     + '<text x="80" y="140" text-anchor="middle" class="tag" fill="#fff">BUILT AS DRAWN</text>'),
    ("green", "Site diary kept at all times", "The site diary, open, with a handover card filed in it",
     '<path d="M22 34h56v76H26c-2 0-4-2-4-4Z" fill="#fff"/><path d="M138 34H82v76h52c2 0 4-2 4-4Z" fill="#fff"/>'
     '<path d="M80 32v80" stroke="#0F4D2C" stroke-width="3"/>'
     + "".join(f'<path d="M30 {y}h40M90 {y}h40" stroke="#1E7B4A" stroke-width="3" opacity=".55"/>' for y in (48, 59, 70, 81, 92))
     + '<path class="pg" d="M82 34h54v76H82Z" fill="#E6F2EA" stroke="#0F4D2C" stroke-width="1.5"/>'
     '<g class="cd"><rect x="30" y="62" width="40" height="26" fill="#FBB401" stroke="#101316" stroke-width="2"/><path d="M36 71h28M36 79h18" stroke="#101316" stroke-width="2.5"/></g>'
     '<text x="80" y="134" text-anchor="middle" class="tag" fill="#fff">READ FIRST,</text><text x="80" y="147" text-anchor="middle" class="tag" fill="#fff">EVERY JOB</text>'),
]

# The skeptic's queries as stickers on the site office door: (short sticker text, sticker style), in the
# order of FRONT["skeptic"], plus the sticker's colours for its number in the query log under the door.
# The full question, the response and the evidence show on the notice beside it and in the log.
STICKERS = [
    ("One agent for the lot?", "st-yel", "#FBB401", "#101316"),
    ("Why not just better prompts?", "st-red", "#E0442F", "#fff"),
    ("Why does it need my OK?", "st-wht", "#F4F4EF", "#101316"),
    ("Isn't it slow and costly?", "st-haz", "#FBB401", "#101316"),
    ("Am I locked in?", "st-grn", "#3FAE6A", "#101316"),
    ("What if the builder cuts corners?", "st-tape", "#E6D9AE", "#101316"),
    ("Will it fit my project?", "st-blu", "#2462B0", "#fff"),
]

RULE_ICONS = {
    "stop": '<svg viewBox="0 0 40 40" aria-hidden="true"><path d="M12 2h16l10 10v16L28 38H12L2 28V12Z" fill="#C42B1C" stroke="#101316" stroke-width="2"/><text x="20" y="24.5" text-anchor="middle" font-family="Big Shoulders Display,Arial Narrow,sans-serif" font-weight="800" font-size="13" fill="#fff">STOP</text></svg>',
    "no": '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="17" fill="#fff" stroke="#C42B1C" stroke-width="5"/><path d="M8 8l24 24" stroke="#C42B1C" stroke-width="5"/></svg>',
    "ok": '<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="2" width="36" height="36" fill="#1E7B4A" stroke="#101316" stroke-width="2"/><path d="M10 21l7 7 13-15" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="square"/></svg>',
    "flag": '<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="2" width="36" height="36" fill="#1E7B4A" stroke="#101316" stroke-width="2"/><path d="M13 32V9" stroke="#fff" stroke-width="3.5"/><path d="M13 10h16l-5 5.5 5 5.5H13Z" fill="#fff"/></svg>',
    "pause": '<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="2" width="36" height="36" fill="#FBB401" stroke="#101316" stroke-width="2"/><path d="M14.5 11v18M25.5 11v18" stroke="#101316" stroke-width="5"/></svg>',
}

CUTAWAY = '<svg class="cut" viewBox="0 0 820 440" role="group" aria-label="Where the method keeps memory: a cutaway of the site. The higher up, the shorter it lasts"><defs><pattern id="soilp" width="14" height="14" patternUnits="userSpaceOnUse"><rect width="14" height="14" class="c-soil"/><circle cx="3" cy="4" r="1.2" class="c-grit"/><circle cx="10" cy="10" r="1" class="c-grit"/></pattern><pattern id="conp" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#9AA29C"/><circle cx="2" cy="3" r=".9" fill="#7C847E"/><circle cx="7" cy="7" r=".8" fill="#B9C0BA"/></pattern><linearGradient id="deep" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".42"/></linearGradient><radialGradient id="glowg"><stop offset="0" stop-color="#FFD28A" stop-opacity=".38"/><stop offset="1" stop-color="#FFD28A" stop-opacity="0"/></radialGradient><radialGradient id="shad"><stop offset="0" stop-color="#000" stop-opacity=".35"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient><marker id="mw" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="#FBB401" stroke-width="2.4"/></marker><marker id="mr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="#5AA0F0" stroke-width="2.4"/></marker><g id="tok"><rect x="-7" y="-5" width="14" height="10" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M-4 -1.5h8M-4 1.5h5" stroke="#101316" stroke-width="1.2"/></g><g id="tokb"><rect x="-7" y="-5" width="14" height="10" fill="#5AA0F0" stroke="#101316" stroke-width="1.6"/><path d="M-4 -1.5h8M-4 1.5h5" stroke="#101316" stroke-width="1.2"/></g></defs><rect width="820" height="250" class="c-sky"/><rect y="258" width="820" height="182" fill="url(#soilp)"/><rect y="258" width="776" height="182" fill="url(#deep)"/><rect y="250" width="820" height="8" class="c-ground"/><ellipse cx="258" cy="252" rx="98" ry="7" fill="url(#shad)"/><ellipse cx="578" cy="252" rx="160" ry="7" fill="url(#shad)"/><ellipse cx="58" cy="252" rx="46" ry="5" fill="url(#shad)"/><ellipse class="c-glow" cx="572" cy="212" rx="230" ry="84" fill="url(#glowg)"/><path d="M0 180H770M0 258H770" class="c-band"/><rect x="776" y="0" width="44" height="180" class="b-ses"/><rect x="776" y="180" width="44" height="78" class="b-job"/><rect x="776" y="258" width="44" height="182" class="b-perm"/><text class="rt" transform="translate(802 90) rotate(-90)" text-anchor="middle">ONE SESSION</text><text class="rt" transform="translate(802 219) rotate(-90)" text-anchor="middle">EVERY JOB</text><text class="rt" transform="translate(802 349) rotate(-90)" text-anchor="middle">PERMANENT</text><path d="M16 20h30" class="lk w" marker-end="url(#mw)"/><text class="lt" x="54" y="24">writes</text><path d="M110 20h30" class="lk r" marker-end="url(#mr)"/><text class="lt" x="148" y="24">reads</text><g transform="translate(30 0)"><rect x="150" y="100" width="140" height="50" class="c-next"/><path d="M290 100l14-8v50l-14 8" class="c-next"/><text x="220" y="130" text-anchor="middle" class="tg tg-next">J13 · NEXT</text><g class="nd" data-n="job" tabindex="0" role="button" aria-label="1, J12, being built"><rect class="hit" x="146" y="146" width="164" height="108"/><path d="M290 150L304 142V242L290 250Z" class="c-side"/><rect x="150" y="200" width="140" height="50" class="c-done"/><text x="220" y="230" text-anchor="middle" class="tg">J11 · MERGED</text><rect x="150" y="150" width="140" height="50" class="c-now"/><rect x="186" y="163" width="18" height="14" class="c-win"/><rect x="212" y="163" width="18" height="14" class="c-win"/><rect x="238" y="163" width="18" height="14" class="c-win"/><rect x="264" y="163" width="18" height="14" class="c-win"/><text x="220" y="193" text-anchor="middle" class="tg tg-now">J12 · NOW</text><g class="pin"><circle cx="166" cy="170" r="10"/><text x="166" y="174" text-anchor="middle">1</text></g></g></g><g class="nd" data-n="opener" tabindex="0" role="button" aria-label="3, The next opener"><rect class="hit" x="90" y="84" width="50" height="37"/><g transform="rotate(-5 114 104)"><rect x="94" y="90" width="40" height="28" class="c-paper"/><path d="M100 99h26M100 105h20M100 111h24" class="c-lines"/></g><circle cx="114" cy="91" r="3" fill="#C42B1C"/><g class="pin"><circle cx="76" cy="100" r="10"/><text x="76" y="104" text-anchor="middle">3</text></g></g><g class="nd" data-n="handover" tabindex="0" role="button" aria-label="2, The handover"><rect class="hit" x="90" y="124" width="48" height="34"/><rect x="94" y="128" width="40" height="26" class="c-paper"/><path d="M94 128l20 14 20-14" class="c-lines"/><g class="pin"><circle cx="76" cy="136" r="10"/><text x="76" y="140" text-anchor="middle">2</text></g></g><g class="nd" data-n="board" tabindex="0" role="button" aria-label="4, The board"><rect class="hit" x="11" y="181" width="86" height="73"/><path d="M30 250v-30M78 250v-30" class="c-post"/><rect x="16" y="186" width="76" height="38" class="c-paper"/><rect x="22" y="192" width="64" height="6" fill="#3FAE6A"/><rect x="22" y="202" width="44" height="6" fill="#FBB401"/><rect x="22" y="212" width="28" height="6" class="c-dash"/><text x="28" y="172" class="tg">BOARD</text><g class="pin"><circle cx="14" cy="164" r="10"/><text x="14" y="168" text-anchor="middle">4</text></g></g><path d="M724 172L738 164V242L724 250Z" class="c-cabside"/><path d="M420 172L434 164H738L724 172Z" class="c-roof"/><rect x="420" y="172" width="304" height="78" class="c-cabin"/><rect x="420" y="170" width="304" height="6" fill="#101316"/><text x="630" y="160" text-anchor="middle" class="tg">SITE OFFICE</text><g class="nd" data-n="logbook" tabindex="0" role="button" aria-label="5, The Logbook"><rect class="hit" x="443" y="180" width="107" height="68"/><rect x="446" y="184" width="100" height="60" class="c-drawer"/><text x="496" y="196" text-anchor="middle" class="tg tg-plate">LOGBOOK</text><rect x="454" y="202" width="84" height="16" class="c-paper"/><rect x="454" y="222" width="84" height="16" class="c-paper"/><text x="496" y="213.5" text-anchor="middle" class="tg tg-slot">INDEX</text><text x="496" y="233.5" text-anchor="middle" class="tg tg-slot">LINKS</text><g class="pin"><circle cx="430" cy="192" r="10"/><text x="430" y="196" text-anchor="middle">5</text></g></g><text x="644" y="188" text-anchor="middle" class="tg tg-key">ITS TOOLS</text><g class="nd tool" data-n="search" tabindex="0" role="button" aria-label="/f-search"><rect class="hit" x="565" y="192" width="38" height="40"/><rect x="568" y="196" width="32" height="32" class="c-paper"/><g transform="translate(568 198)"><circle cx="15" cy="14" r="7" fill="none" stroke="#101316" stroke-width="2.6"/><path d="M20 19l6 6" stroke="#101316" stroke-width="3" stroke-linecap="round"/></g></g><g class="nd tool" data-n="context" tabindex="0" role="button" aria-label="/f-context"><rect class="hit" x="605" y="192" width="38" height="40"/><rect x="608" y="196" width="32" height="32" class="c-paper"/><g transform="translate(608 198)"><path d="M5 9l7-3 8 3 7-3v18l-7 3-8-3-7 3Z" fill="#DDEFE3" stroke="#101316" stroke-width="1.8"/><path d="M12 6v18M20 9v18" stroke="#101316" stroke-width="1.2"/><circle cx="16" cy="15" r="2.4" fill="#C42B1C"/></g></g><g class="nd tool" data-n="catchup" tabindex="0" role="button" aria-label="/f-catchup"><rect class="hit" x="645" y="192" width="38" height="40"/><rect x="648" y="196" width="32" height="32" class="c-paper"/><g transform="translate(648 198)"><rect x="5" y="14" width="14" height="11" fill="#C8A46A" stroke="#101316" stroke-width="1.6"/><rect x="8" y="10" width="14" height="11" fill="#D9B97E" stroke="#101316" stroke-width="1.6"/><path d="M21 8h7v6" fill="none" stroke="#101316" stroke-width="2"/><rect x="22" y="16" width="8" height="10" fill="#FBB401" stroke="#101316" stroke-width="1.4"/></g></g><g class="nd tool" data-n="dream" tabindex="0" role="button" aria-label="/f-dream"><rect class="hit" x="685" y="192" width="38" height="40"/><rect x="688" y="196" width="32" height="32" class="c-paper"/><g transform="translate(688 198)"><path d="M20 6a9 9 0 1 0 6 15a7 7 0 1 1-6-15Z" fill="#F4E9C8" stroke="#101316" stroke-width="1.8"/><path d="M22 9h4l-4 4h4" fill="none" stroke="#101316" stroke-width="1.4"/></g></g><path d="M195 258v38M250 258v38M305 258v38" stroke="#9AA29C" stroke-width="10"/><g class="nd" data-n="rules" tabindex="0" role="button" aria-label="6, The foundations"><rect class="hit" x="94" y="290" width="258" height="92"/><path d="M324 300L336 293V345L324 352Z" class="c-conside"/><path d="M120 300h204v52H120Z" fill="url(#conp)" stroke="#101316" stroke-width="2.5"/><path d="M130 312h184M130 340h184" stroke="#7A5434" stroke-width="2.4" stroke-dasharray="1 9" stroke-linecap="round"/><text x="222" y="330" text-anchor="middle" class="tg tg-dk">FIRM RULES</text><text x="222" y="372" text-anchor="middle" class="tg tg-files">AGENTS.md · CLAUDE.md · RULES.md</text><g class="pin"><circle cx="80" cy="304" r="10"/><text x="80" y="308" text-anchor="middle">6</text></g></g><g class="nd" data-n="archive" tabindex="0" role="button" aria-label="7, The archive"><rect class="hit" x="464" y="328" width="165" height="108"/><path d="M610 340L622 333V407L610 414Z" class="c-vside"/><rect x="470" y="340" width="140" height="74" class="c-vault"/><rect x="482" y="374" width="36" height="30" class="c-box"/><rect x="524" y="374" width="36" height="30" class="c-box"/><rect x="566" y="374" width="36" height="30" class="c-box"/><rect x="502" y="347" width="36" height="27" class="c-box"/><rect x="544" y="347" width="36" height="27" class="c-box"/><text x="540" y="430" text-anchor="middle" class="tg">ARCHIVE</text><g class="pin"><circle cx="452" cy="324" r="10"/><text x="452" y="328" text-anchor="middle">7</text></g></g><path id="p-card" class="lk w lk-logbook lk-job lk-card" marker-end="url(#mw)" d="M336 172 C 384 172 406 232 442 232"/><path id="p-load" class="lk r lk-logbook lk-search" marker-end="url(#mr)" d="M540 184 C 540 104 420 112 342 122"/><path id="p-open" class="lk w lk-opener lk-job" marker-end="url(#mw)" d="M178 158 C 166 128 154 110 138 108"/><path id="p-hand" class="lk w lk-handover lk-job" marker-end="url(#mw)" d="M178 166 C 164 154 152 144 140 142"/><path id="p-board" class="lk w lk-board lk-job" marker-end="url(#mw)" d="M178 192 C 140 194 116 200 98 204"/><path id="p-distill" class="lk w lk-rules lk-logbook" marker-end="url(#mw)" d="M470 248 C 470 304 420 326 342 326"/><path id="p-arch" class="lk w lk-archive lk-logbook" marker-end="url(#mw)" d="M520 248 L 520 330"/><path id="p-asearch" class="lk r lk-archive" marker-end="url(#mr)" d="M614 334 L 614 252"/><path id="p-rule0" class="lk r lk-rules" marker-end="url(#mr)" d="M195 296 L 195 256"/><path id="p-rule1" class="lk r lk-rules" marker-end="url(#mr)" d="M250 296 L 250 256"/><path id="p-rule2" class="lk r lk-rules" marker-end="url(#mr)" d="M305 296 L 305 256"/><text class="lt" x="14" y="66">end of job: /f-signoff</text><text class="lt lt-r" x="556" y="118">/f-shift loads the cards</text><text class="lt lt-r" x="556" y="132">in force, and checks them</text><g class="nd" data-n="card" tabindex="0" role="button" aria-label="How a lesson becomes a card" transform="translate(16 0)"><rect class="hit" x="324" y="148" width="72" height="96"/><rect x="352" y="168" width="34" height="22" class="c-press"/><rect x="363" y="160" width="12" height="9" class="c-press"/><path d="M369 152v8" class="c-pressrod"/><rect x="356" y="190" width="26" height="4" fill="#FBB401" stroke="#101316" stroke-width="1"/><text class="lt lt-w" x="360" y="236" text-anchor="middle">/f-card</text></g><text class="lt lt-w lt-s" x="78" y="172">/f-board</text><text class="lt lt-w lt-e" x="360" y="273">/f-distill</text><text class="lt lt-w lt-e" x="360" y="286">with your OK</text><text class="lt lt-w lt-e" x="528" y="290">/f-archive</text><text class="lt lt-w lt-e" x="528" y="304">past 250</text><text class="lt lt-r lt-e" x="622" y="304">/f-archive-search</text><text class="lt lt-r lt-e" x="14" y="272">every session</text><text class="lt lt-r lt-e" x="14" y="286">reads them</text><use class="amb" href="#tok"><animateMotion dur="3.6s" repeatCount="indefinite" begin="-0s"><mpath href="#p-card"/></animateMotion></use><use class="amb" href="#tokb"><animateMotion dur="4.4s" repeatCount="indefinite" begin="-1.6s"><mpath href="#p-load"/></animateMotion></use><use class="amb" href="#tok"><animateMotion dur="6.5s" repeatCount="indefinite" begin="-3s"><mpath href="#p-distill"/></animateMotion></use><g id="tt" class="tourtok" transform="translate(-40 -40)"><use href="#tok" transform="scale(1.7)"/></g></svg>'

CALLOUT_JS = '<script>(function(){var m=document.getElementById("memmap");if(!m)return;var box=m.querySelector(".mems"),sc=m.querySelector(".cutsc"),svg=sc.querySelector("svg"),\n ar=document.createElement("i"),nav=box.querySelector(".mems>.mnav"),sh=document.createElement("button"),wide=matchMedia("(min-width:1200px)");\nar.className="marrow";ar.setAttribute("aria-hidden","true");m.appendChild(ar);sh.type="button";sh.className="mshut";sh.textContent="Hide";nav.appendChild(sh);\nsh.addEventListener("click",function(){m.classList.add("shut")});\nfunction pin(){if(!wide.matches){box.style.cssText="";return}var n=svg.querySelector(".nd.on");if(!n)return;\n var M=m.getBoundingClientRect(),S=sc.getBoundingClientRect(),r=n.getBoundingClientRect(),G=14,A=11,W=box.offsetWidth;\n box.style.maxHeight=(S.height-16)+"px";var H=box.offsetHeight,x=r.right-M.left+G+A,side="r";\n if(x+W>S.right-M.left-8){x=r.left-M.left-G-A-W;side="l"}if(x<S.left-M.left+8){x=S.left-M.left+8;side=""}\n var cy=r.top+r.height/2-M.top,y=Math.max(S.top-M.top+8,Math.min(S.bottom-M.top-H-8,cy-H/2));\n /* during the tour the card docks in the corner that hides least of the lit part and the path the lesson is travelling */\n if(svg.classList.contains("touring")){var hot=svg.querySelector(".lk.hot"),av=hot?[r,hot.getBoundingClientRect()]:[r],x0=S.left-M.left+8,x1=S.right-M.left-W-8,y0=S.top-M.top+8,y1=S.bottom-M.top-H-8,best=null;\n  [[x0,y1],[x0,y0],[x1,y1],[x1,y0]].forEach(function(c){var o=0;av.forEach(function(a){var w=Math.min(c[0]+W,a.right-M.left)-Math.max(c[0],a.left-M.left),h=Math.min(c[1]+H,a.bottom-M.top)-Math.max(c[1],a.top-M.top);if(w>0&&h>0)o+=w*h});if(!best||o<best[2])best=[c[0],c[1],o]});\n  x=best[0];y=best[1];side=""}\n box.style.left=x+"px";box.style.top=y+"px";ar.className="marrow "+side;ar.style.opacity=side?1:0;\n ar.style.top=Math.max(y+12,Math.min(y+H-34,cy-A))+"px";ar.style.left=(side==="r"?x-2*A:x+W)+"px"}\n/* the card follows whichever part is lit: a tap, Previous and Next, or the tour */\nnew MutationObserver(function(){m.classList.remove("shut");requestAnimationFrame(pin)}).observe(svg,{subtree:true,attributes:true,attributeFilter:["class"]});\naddEventListener("resize",pin);addEventListener("load",pin);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(pin);if(!svg.querySelector(".nd.on"))m.classList.add("shut");pin()})()</script>'
MEMORY_JS = '<script>(function(){var m=document.getElementById("memmap");if(!m)return;m.classList.add("js");\nvar svg=m.querySelector("svg"),sc=m.querySelector(".cutsc"),nodes=[].slice.call(m.querySelectorAll(".nd")),cards=[].slice.call(m.querySelectorAll(".mem:not(.tour)")),links=[].slice.call(m.querySelectorAll(".lk[id]")),\n order=cards.map(function(c){return c.dataset.m}),tour=m.querySelector(".tour"),tb=m.querySelector("[data-tour]"),tt=svg.getElementById("tt"),\n TOUR=__TOUR__,still=!!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches),cur="logbook",ts=-1,tt0=0,raf=0,seen=true;\nfunction light(k,path){nodes.forEach(function(n){var on=n.dataset.n===k;n.classList.toggle("on",on);n.setAttribute("aria-pressed",on?"true":"false")});\n links.forEach(function(l){l.classList.toggle("hot",path?l.id===path:l.classList.contains("lk-"+k))});svg.classList.add("picked");seek(k)}\n/* on a narrow screen the drawing scrolls sideways: bring the lit part into view */\nfunction seek(k){if(sc.scrollWidth<=sc.clientWidth+1)return;var n=nodes.filter(function(x){return x.dataset.n===k})[0];if(!n)return;var r=n.getBoundingClientRect(),S=sc.getBoundingClientRect();\n if(r.left>=S.left+8&&r.right<=S.right-8)return;var x=Math.max(0,sc.scrollLeft+r.left+r.width/2-S.left-S.width/2);if(sc.scrollTo&&!still)sc.scrollTo({left:x,behavior:"smooth"});else sc.scrollLeft=x}\nfunction pick(k){stop();cur=k;light(k);cards.forEach(function(c){c.hidden=c.dataset.m!==k});tour.hidden=true}\nfunction go(d){var i=order.indexOf(cur);pick(order[(i+d+order.length)%order.length])}\nnodes.forEach(function(n){n.addEventListener("click",function(){pick(n.dataset.n)});n.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();pick(n.dataset.n)}})});\n[].forEach.call(m.querySelectorAll("[data-go]"),function(b){b.addEventListener("click",function(){go(+b.dataset.go)})});\n/* the tour: one lesson, from the job that learned it to the foundations and the archive. Each step holds long enough to read its text */\nvar STEP=4200;\nfunction show(i){ts=i;tt0=performance.now();var s=TOUR[i];STEP=Math.max(4200,1200+38*(s[3].length+s[4].length));light(s[0],s[1]);cards.forEach(function(c){c.hidden=true});tour.hidden=false;\n tour.querySelector(".tn").textContent="Step "+(i+1)+" of "+TOUR.length;tour.querySelector("h3").textContent=s[3];tour.querySelector("p").textContent=s[4];\n tour.querySelector("[data-next]").textContent=i===TOUR.length-1?"Done":"Next →";\n if(still||!s[1])place(s[1],1)}\nvar PARK={job:"220 172",logbook:"496 158"};function place(path,u){if(!path){tt.setAttribute("transform","translate("+(PARK[ts>=0?TOUR[ts][0]:"job"]||PARK.job)+")");return}var p=svg.getElementById(path),L=p.getTotalLength(),pt=p.getPointAtLength(L*u);tt.setAttribute("transform","translate("+pt.x+" "+pt.y+")")}\nfunction frame(now){if(ts<0)return;var s=TOUR[ts],e=now-tt0;\n if(s[1]&&seen){var reps=s[2],per=Math.min(1700,(STEP-400)/reps),k=Math.floor(e/per);place(s[1],k<reps?(e%per)/per:1)}\n if(!still&&seen&&e>STEP){if(ts<TOUR.length-1)show(ts+1);else{stop();pick("logbook");return}}\n raf=requestAnimationFrame(frame)}\nfunction start(){svg.classList.add("touring");tb.textContent="Stop";tb.setAttribute("aria-pressed","true");show(0);cancelAnimationFrame(raf);raf=requestAnimationFrame(frame)}\nfunction stop(){if(ts<0)return;ts=-1;cancelAnimationFrame(raf);svg.classList.remove("touring");tb.textContent="▶ Follow one lesson";tb.setAttribute("aria-pressed","false");tt.setAttribute("transform","translate(-40 -40)")}\ntb.addEventListener("click",function(){ts<0?start():(stop(),pick(cur))});\ntour.querySelector("[data-next]").addEventListener("click",function(){if(ts<TOUR.length-1)show(ts+1);else{stop();pick("logbook")}});\n[].forEach.call(m.querySelectorAll(".mx"),function(x){var d=document.createElement("dialog"),b=x.querySelector(".mxb");d.className="mdlg";d.setAttribute("aria-label",x.dataset.title);d.innerHTML=\'<div class="mdh"><span></span><button type="button">Close</button></div><div class="mdb"></div>\';d.querySelector(".mdh span").textContent=x.dataset.title;d.querySelector(".mdb").appendChild(b);b.classList.remove("mxb");document.body.appendChild(d);d.querySelector(".mdh button").addEventListener("click",function(){d.close()});d.addEventListener("click",function(e){if(e.target===d)d.close()});x.querySelector(".mdiag").addEventListener("click",function(){if(d.showModal)d.showModal();else d.setAttribute("open","")})});\ncards.forEach(function(c){c.hidden=c.dataset.m!=="logbook"});tour.hidden=true;\nif(svg.pauseAnimations){if(still)svg.pauseAnimations();else if(window.IntersectionObserver)new IntersectionObserver(function(es){seen=es[0].isIntersecting;seen?svg.unpauseAnimations():svg.pauseAnimations();if(seen&&ts>=0)tt0=performance.now()}).observe(svg)}\n})()</script>'
MEMORY_TOUR = [('job', None, 1, 'J12 learns something', 'Mid-job, the foreman finds a lesson worth keeping: a trap in this repo, a method that worked, a decision and the reason for it.'), ('logbook', 'p-card', 1, '/f-card makes it a card', 'It picks a type, checks the Logbook for a twin, scores the card and shows it to you. With your yes it is filed: the card, its row in the index, its links.'), ('logbook', None, 1, 'It links to what it builds on', 'The index gets a row for the new card, and logbook_links.md records that it refines an older one. Well-linked cards are the ones that stay live when the Logbook is thinned.'), ('logbook', 'p-load', 1, 'J13 starts knowing it', "A fresh session remembers nothing. Before any work, /f-shift searches the Logbook for the job's area, lists the cards in force and checks what each one says against the repo as it is now: holds, or stale. A stale card stays listed, but the job follows the repo, and /f-dream proposes the update."), ('logbook', 'p-load', 3, 'It keeps coming back', 'J14 and J15 load the same card. A lesson that keeps coming back is a rule waiting to be written.'), ('rules', 'p-distill', 1, '/f-distill pours a rule', "It proposes a firm rule and shows it to you first. With your OK it goes into the repo's own instructions or RULES.md, for good."), ('archive', 'p-arch', 1, 'Old cards go down to the archive', 'Past 250 live cards, /f-shift has /f-archive move older ones to the archive and leave 50 index cards. /f-archive-search still finds them.')]

LOGBOOK_GRAPH = '<figure class="lgraph"><div class="lgh"><span><code>logbook_index.md</code> every live card: its type, summary, impact and cluster</span><span><code>logbook_links.md</code> the typed links between them</span></div><svg viewBox="0 0 960 252" role="img" aria-label="An example Logbook graph. Cluster billing: a new insight refines an older one and contradicts another; the older one was derived from a build record. Cluster test-runs: one method supersedes an older method. Each card shows its number of links; the cards with one link are archived first."><defs><marker id="gm-plain" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="currentColor" stroke-width="2.2"/></marker><marker id="gm-new" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="#B07A00" stroke-width="2.2"/></marker><marker id="gm-bad" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="#C42B1C" stroke-width="2.2"/></marker><marker id="gm-dash" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="currentColor" stroke-width="2.2"/></marker></defs><rect x="14" y="26" width="626" height="214" class="gcl"/><text x="22" y="19" class="gcn">cluster: billing</text><rect x="664" y="26" width="282" height="214" class="gcl"/><text x="672" y="19" class="gcn">cluster: test-runs</text><path class="ge g-plain" d="M400 79 L 466 79" marker-end="url(#gm-plain)"/><text x="433" y="48" text-anchor="middle" class="gl g-plain">derived-from</text><path class="ge g-new" d="M325 172 L 325 106" marker-end="url(#gm-new)"/><text x="362" y="146" text-anchor="middle" class="gl g-new">refines</text><path class="ge g-bad" d="M258 182 L 130 106" marker-end="url(#gm-bad)"/><text x="160" y="156" text-anchor="middle" class="gl g-bad">contradicts</text><path class="ge g-dash" d="M180 79 L 246 79" marker-end="url(#gm-dash)"/><text x="213" y="70" text-anchor="middle" class="gl g-dash">relates</text><path class="ge g-plain" d="M770 102 L 840 168" marker-end="url(#gm-plain)"/><text x="850" y="128" text-anchor="middle" class="gl g-plain">supersedes</text><path class="ge g-dash" d="M400 196 C 540 196 600 90 686 84" marker-end="url(#gm-dash)"/><text x="590" y="138" text-anchor="middle" class="gl g-dash">relates</text><g class="gc"><rect x="30" y="56" width="150" height="46"/><text x="40" y="75" class="gid">I-05</text><text x="40" y="92" class="gk">INSIGHT</text><text x="170" y="75" text-anchor="end" class="gn">2 links</text></g><g class="gc"><rect x="250" y="56" width="150" height="46"/><text x="260" y="75" class="gid">I-11</text><text x="260" y="92" class="gk">INSIGHT</text><text x="390" y="75" text-anchor="end" class="gn">3 links</text></g><g class="gc gweak"><rect x="470" y="56" width="150" height="46"/><text x="480" y="75" class="gid">B-06</text><text x="480" y="92" class="gk">BUILD</text><text x="610" y="75" text-anchor="end" class="gn">1 link</text><text x="470" y="118" class="gweakt">archived first</text></g><g class="gc gnew"><rect x="250" y="172" width="150" height="46"/><text x="260" y="191" class="gid">I-17</text><text x="260" y="208" class="gk">INSIGHT</text><text x="390" y="191" text-anchor="end" class="gn">3 links</text><rect x="356" y="160" width="44" height="14" class="gtag"/><text x="378" y="170" text-anchor="middle" class="gtagt">NEW</text></g><g class="gc"><rect x="690" y="56" width="150" height="46"/><text x="700" y="75" class="gid">M-09</text><text x="700" y="92" class="gk">METHOD</text><text x="830" y="75" text-anchor="end" class="gn">2 links</text></g><g class="gc gweak"><rect x="776" y="172" width="150" height="46"/><text x="786" y="191" class="gid">M-04</text><text x="786" y="208" class="gk">METHOD</text><text x="916" y="191" text-anchor="end" class="gn">1 link</text><text x="776" y="234" class="gweakt">archived first</text></g></svg><figcaption>Past 250 cards, <code>/f-archive</code> keeps the best-linked and most recent cards live, so the faded ones go first. An example, not a real Logbook.</figcaption></figure>'

CARD_PRESS = '<ol class="press"><li><span class="pn">1</span><b>Mine</b><span class="pt">The job\'s key discoveries, its work-order reviews, its inspections and the dev report\'s learnings. Or one lesson, mid-job.</span></li><li><span class="pn">2</span><b>Type it</b><span class="pt">INSIGHT for a gotcha or principle, METHOD for a repeatable procedure, BUILD for a record of what was built. Each has its template.</span></li><li><span class="pn">3</span><b>Check for a twin</b><span class="pt">Search the Logbook for the same lesson. Over 80% overlap: the evidence goes on the old card instead.</span></li><li><span class="pn">4</span><b>Score it</b><span class="pt">Every section filled, the evidence, a concrete example. Confidence from evidence: one instance 75%, two or more 85%, measured 95%. Under 75 of 100, it goes back.</span></li><li><span class="pn">5</span><b>Show you</b><span class="pt">The whole card as a preview. Nothing is written until you say yes.</span></li><li><span class="pn">6</span><b>File it</b><span class="pt">The card file, a row in the index, its links, and the counts recounted from the files.</span></li></ol>'

# The order of works, step by step: what happens, what it reads, what it writes, and the gate it must pass.
# Sources: METHOD.md §2-§10 and §13, and each skill's page in skills-wiki/. The memory parts link to the cutaway.
STEP_NOTES = {
    'Shape the idea': ('idea', 'Your rough idea becomes a list of clear decisions. The foreman asks you a few questions at a time and checks the code to settle each one.', 'Your request, and the code itself.', 'A notes file while it is rough, then a brief with every question answered.', 'No question is left open.', []),
    'Write the plan': ('plan', 'The foreman writes the whole plan: the goal, the decisions, what must be true at the end, and the tasks. No code yet.', 'The settled decisions.', 'The project plan.', 'Every decision is made before the plan is written.', []),
    'Check the plan': ('check', 'AI models from every company except the one that wrote the plan read it with the same checklist and point out problems. Their findings are combined, not voted on.', 'The plan, cold.', 'One combined list of findings.', 'The plan must pass before it is split into jobs.', []),
    'Cut into tickets': ('cut', 'The plan is split into jobs, in order, one ticket each. Anything that needs research or your decision becomes a job of its own.', 'The checked plan.', "The project's folder and its board.", 'Nothing is written until you say go.', [('writes', 'board')]),
    'Start the shift': ('hat', 'A fresh foreman reads the rules, the notes the last job left, and the lessons that apply to this one, checking each lesson against the code as it is now. Then it checks the code for itself.', 'The opener, the handover, the Logbook and the firm rules.', 'The cards in force, listed in its first reply.', 'If the notes or a lesson disagree with the code, it trusts the code.', [('reads', 'opener'), ('reads', 'handover'), ('reads', 'logbook'), ('reads', 'rules')]),
    'Build': ('brick', 'The builder does one small task at a time, writing the test first. The foreman reviews every change.', "The foreman's work orders.", 'Code and tests, one commit per task.', 'A test that fails only on the new code stops the work.', []),
    'Inspect': ('lens', 'Two separate checks of the finished work. Fresh reviewers look for problems, then a model from another company reads it cold. Reviewers report problems; they never fix them.', 'The changes, and a brief with every model name taken out.', 'Findings, never fixes. Accepted fixes go back to the builder as a work order.', 'Both checks run, even when the first finds nothing.', []),
    'Open the PR': ('pr', 'The work goes up for review as a pull request, with a description checked against what was actually built.', 'The final changes and test runs.', 'The pull request.', 'Only under your /goal, or on your OK.', []),
    'Review the PR': ('review', 'Greptile reviews the pull request. Each finding is checked, the builder fixes it, and the tests run again.', "The review's findings.", 'Fix commits, pushed with your word or your /goal.', 'Three rounds at most.', []),
    'Merge': ('merge', 'The work is merged, and the result is checked against what was reviewed.', 'The reviewed branch.', 'The merge.', 'Only under your /goal, or on your OK.', []),
    'Close': ('flag', 'The job is checked against every requirement, then wrapped up: a short report, the lessons saved, any change of plan checked against the open tickets, the board updated, and notes for the next job.', 'The acceptance ledger and the job file.', 'Logbook cards, stale tickets put to you on the board, the board close, the handover and the next opener.', 'Every requirement has passed, with nothing left for later.', [('writes', 'logbook'), ('writes', 'board'), ('writes', 'handover'), ('writes', 'opener')]),
}

# The front page's caption under the route: one short line and one short rule per step, for a reader who skims.
# The Order of works page keeps the full STEP_NOTES.
STEP_SHORT = {
    'Shape the idea': ('Your idea becomes clear decisions.', 'No question left open.'),
    'Write the plan': ('The whole plan, before any code.', 'Every decision made first.'),
    'Check the plan': ('Other AI models check the plan.', 'It passes before it is split.'),
    'Cut into tickets': ('The plan becomes jobs, in order.', 'Nothing written until you say go.'),
    'Start the shift': ('A fresh foreman reads the notes, then the code.', 'Where they disagree, the code wins.'),
    'Build': ('One small task at a time, test first.', 'A test that breaks stops the work.'),
    'Inspect': ('Two reviews: a fresh AI session, then an AI from another company.', 'Both run, except on a small job.'),
    'Open the PR': ('The work goes up as a pull request.', 'Only under your /goal, or on your word.'),
    'Review the PR': ('Greptile reviews it; findings get fixed.', 'Three rounds, a fourth asks you.'),
    'Merge': ('Merged, then checked against what was reviewed.', 'Only under your /goal, or on your word.'),
    'Close': ('Every requirement checked, notes left for the next job.', 'Nothing left for later.'),
}

STEP_ICONS = {
    "idea": '<circle cx="12" cy="10" r="6.5" fill="#FBB401" stroke="#101316" stroke-width="1.8"/><path d="M9 17h6M10 20.5h4" stroke="#101316" stroke-width="1.8"/>',
    "plan": '<rect x="3" y="5" width="18" height="14" fill="#5AA0F0" stroke="#101316" stroke-width="1.8"/><path d="M6 9h12M6 12h8M6 15h10" stroke="#fff" stroke-width="1.3"/>',
    "check": '<rect x="3" y="3" width="13" height="17" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><circle cx="15" cy="14" r="4.5" fill="#DDEFE3" stroke="#101316" stroke-width="1.8"/><path d="M18.3 17.3l3.2 3.2" stroke="#101316" stroke-width="2.4" stroke-linecap="round"/>',
    "cut": '<rect x="2" y="6" width="9" height="12" fill="#F4F4EF" stroke="#101316" stroke-width="1.6"/><rect x="13" y="6" width="9" height="12" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M12 3v18" stroke="#101316" stroke-width="1.4" stroke-dasharray="2 2"/>',
    "hat": '<path d="M4 16c0-6 4-10 8-10s8 4 8 10Z" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><rect x="2" y="15.5" width="20" height="3.5" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/>',
    "brick": '<rect x="2" y="7" width="20" height="11" fill="#C8553D" stroke="#101316" stroke-width="1.8"/><path d="M2 12.5h20M12 7v5.5M7 12.5V18M17 12.5V18" stroke="#101316" stroke-width="1.4"/>',
    "lens": '<circle cx="10" cy="10" r="6" fill="#DDEFE3" stroke="#101316" stroke-width="2"/><path d="M14.5 14.5l6 6" stroke="#101316" stroke-width="2.8" stroke-linecap="round"/>',
    "pr": '<circle cx="6" cy="5" r="2.5" fill="#F4F4EF" stroke="#101316" stroke-width="1.6"/><circle cx="6" cy="19" r="2.5" fill="#F4F4EF" stroke="#101316" stroke-width="1.6"/><circle cx="18" cy="19" r="2.5" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M6 7.5v9M18 16.5V10c0-2-1.5-3-3.5-3H10" fill="none" stroke="#101316" stroke-width="1.6"/>',
    "review": '<path d="M3 4h18v12H10l-5 4v-4H3Z" fill="#F4F4EF" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/><path d="M8 10l3 3 5-5" fill="none" stroke="#1E7B4A" stroke-width="2"/>',
    "merge": '<circle cx="6" cy="5" r="2.5" fill="#F4F4EF" stroke="#101316" stroke-width="1.6"/><circle cx="18" cy="5" r="2.5" fill="#F4F4EF" stroke="#101316" stroke-width="1.6"/><circle cx="12" cy="19" r="2.8" fill="#3FAE6A" stroke="#101316" stroke-width="1.6"/><path d="M6 7.5c0 5 6 5 6 9M18 7.5c0 5-6 5-6 9" fill="none" stroke="#101316" stroke-width="1.6"/>',
    "flag": '<path d="M6 21V3" stroke="#101316" stroke-width="2"/><path d="M7 4h12l-3 3.5 3 3.5H7Z" fill="#3FAE6A" stroke="#101316" stroke-width="1.6" stroke-linejoin="round"/>',
}


# The front page is a site where each section's heading is set out but not yet delivered. As it scrolls into
# view a crane lowers it into place on its slings, it lands with a puff of dust and the hook goes back up for the
# next one (BUILD_JS). The signs bolted to each heading carry the jokes, so the body text stays plain and is never
# covered. The closer is the topping out: one floor per section, and the last beam goes up with its tree. Without
# JavaScript, or with reduced motion, every heading is simply in place and the building stands finished.
HOARD_SIGNS = {
    "pillars": ("blue", "Site rule", "Do not distract the builder. It only builds what&rsquo;s drawn."),
    "route": ("yellow", "Caution", "Inspectors on site. Do not feed."),
    "lost": ("green", "Site record", 'Lessons forgotten on this site<span class="dg" aria-label="zero"><i>0</i><i>0</i><i>0</i></span>'),
    "why": ("red", "Not accepted", "&ldquo;Trust me, it&rsquo;s done&rdquo; is not a test result."),
    "needs": ("blue", "Site access", "Authorised plant only. Bring your own, and you maintain it."),
    "see": ("yellow", "Caution", "Viewing platform. Mind your head."),
}
SIGN_TILT = {"pillars": -.9, "route": .8, "shift": -.7, "lost": 1, "why": -1, "needs": .75, "see": -.8}


def hoard_sign(sid: str) -> str:
    kind, band, text = HOARD_SIGNS[sid]
    return f'<p class="hsign s-{kind}" style="--r:{SIGN_TILT[sid]}deg"><b>{band}</b><span>{text}</span></p>'


BUILD_CSS = r"""
.sec{position:relative}
.sec-h{flex-wrap:wrap;row-gap:10px}
.hsign{margin:0 0 -2px auto;align-self:flex-end;position:relative;width:min(100%,262px);border:2px solid #101316;background:#FFFFFF;color:#101316;
 box-shadow:3px 3px 0 rgba(16,19,22,.18);transform:rotate(var(--r,0deg));transform-origin:13px 9px;font:600 13.5px/1.4 "Public Sans",system-ui,sans-serif}
.hsign>b{display:block;padding:5px 10px 4px 28px;font:800 13px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.1em;text-transform:uppercase;border-bottom:2px solid #101316}
.hsign>span{display:block;padding:7px 11px 9px}
.hsign::before,.hsign::after{content:"";position:absolute;top:5px;width:7px;height:7px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff 0 1px,#C9CFC7 1.5px);border:1.5px solid #101316}
.hsign::before{left:9px}.hsign::after{right:8px}
.hsign.s-blue>b{background:#1F5FA8;color:#fff}.hsign.s-yellow>b{background:#FBB401;color:#101316}.hsign.s-green>b{background:#1E7B4A;color:#fff}
.hsign.s-red>b{background:#C42B1C;color:#fff}.hsign.s-night>b{background:#14233B;color:#FBB401}
.hsign .dg{display:flex;gap:4px;margin-top:6px}
.hsign .dg i{font:700 20px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;background:#101316;color:#3FAE6A;padding:5px 6px 4px;box-shadow:inset 0 -9px 0 rgba(255,255,255,.06)}
.hsign:hover{animation:sign-swing .95s linear}
@keyframes sign-swing{0%{transform:rotate(var(--r));animation-timing-function:ease-out}16%{transform:rotate(calc(var(--r) + 6deg));animation-timing-function:ease-in-out}38%{transform:rotate(calc(var(--r) - 3.4deg));animation-timing-function:ease-in-out}58%{transform:rotate(calc(var(--r) + 1.8deg));animation-timing-function:ease-in-out}78%{transform:rotate(calc(var(--r) - .8deg));animation-timing-function:ease-in-out}100%{transform:rotate(var(--r))}}
@media (max-width:720px){.hsign{margin-left:0;flex-basis:100%;width:auto;max-width:330px}}
@media (prefers-reduced-motion:reduce){.hsign:hover{animation:none}}
.sec-h{position:relative}
.cr-wait>*:not(.cr-mark){opacity:0}
.cr-wait{border-bottom-style:dashed;border-bottom-color:var(--brand)}
.cr-mark{position:absolute!important;inset:-6px -8px -1px;z-index:2!important;pointer-events:none;border:1.5px dashed var(--brand);border-bottom:0;
 background:repeating-linear-gradient(-45deg,transparent 0 9px,var(--line-2) 9px 10px)}
.cr-mark::before,.cr-mark::after{content:"";position:absolute;bottom:-7px;width:13px;height:13px;
 background:linear-gradient(var(--brand),var(--brand)) center/1.5px 100% no-repeat,linear-gradient(var(--brand),var(--brand)) center/100% 1.5px no-repeat}
.cr-mark::before{left:-7px}.cr-mark::after{right:-7px}
.cr-mark b{position:absolute;left:10px;top:50%;transform:translateY(-50%);font:700 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;
 text-transform:uppercase;color:var(--brand);background:var(--ground);padding:3px 6px;transition:opacity .25s}
.cr-due b{opacity:0}
.cr-fly{z-index:30!important;will-change:transform;background:var(--ground);box-shadow:0 14px 22px -12px rgba(0,0,0,.45)}
.cr-rig{position:absolute;left:0;top:0;width:1px;height:1px;overflow:visible;pointer-events:none;z-index:3}
.cr-rig svg{position:absolute;left:0;top:0;overflow:visible}
.cr-rig .cb{stroke:var(--ink);stroke-width:2}.cr-rig .sl{stroke:var(--ink);stroke-width:1.6;fill:none}
.cr-rig .blk{fill:#FBB401;stroke:#101316;stroke-width:2}.cr-rig .hk{fill:none;stroke:var(--ink);stroke-width:3.2;stroke-linecap:round}
.cr-rig .sh{fill:#101316}.cr-rig .sh2{fill:#FBB401}.cr-rig .hz{fill:#101316}
.cr-rig .tg{fill:#fff;stroke:#101316;stroke-width:1.5}.cr-rig .tgs{stroke:var(--ink);stroke-width:1}
.cr-rig text{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;fill:#101316}
.cr-shd{position:absolute;left:6%;right:6%;bottom:-9px;height:18px;border-radius:50%;background:radial-gradient(closest-side,rgba(16,19,22,.38),rgba(16,19,22,0));opacity:0}
.cr-clear{border-color:transparent!important;background:none!important}.cr-clear::before,.cr-clear::after,.cr-clear b,.cr-clear .cr-shd{display:none}
.cr-man{position:absolute;left:-23px;bottom:-1px;width:24px;height:44px;transition:opacity .45s,transform .45s}
.cr-man svg{display:block;width:24px;height:44px;overflow:visible}
.cr-man .lm{stroke:var(--ink)}.cr-man .lg{fill:#2B3A55}
:root[data-theme="dark"] .cr-man .lg{fill:#8191AE}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .cr-man .lg{fill:#8191AE}}
.cr-man .arm{transform-origin:17px 19px;transform:rotate(68deg);transition:transform .3s}
.cr-man .hd{transform-origin:12px 14px;transition:transform .4s}
.cr-mark:not(.cr-due) .cr-man .hd{transform:rotate(-8deg)}
.cr-man.sig .arm{animation:cr-pat .42s ease-in-out infinite alternate}
@keyframes cr-pat{from{transform:rotate(-4deg)}to{transform:rotate(22deg)}}
.cr-man.ok .arm{transform:rotate(-90deg)}
.cr-man.off{opacity:0;transform:translateX(-12px)}
.cr-man[hidden]{display:none}
.cr-dust{position:absolute;bottom:-4px;width:0;height:0;pointer-events:none;z-index:3}
.cr-dust i{position:absolute;left:-9px;top:-9px;width:18px;height:18px;border-radius:50%;background:var(--ink-3);opacity:0;animation:cr-puff .75s ease-out forwards}
.cr-dust i:nth-child(2){--dx:-34px;animation-delay:.03s}.cr-dust i:nth-child(3){--dx:30px;animation-delay:.06s}.cr-dust i:nth-child(1){--dx:-6px}
@keyframes cr-puff{0%{opacity:.4;transform:translate(0,0) scale(.4)}100%{opacity:0;transform:translate(var(--dx),-16px) scale(1.9)}}
@media print{.cr-mark,.cr-rig,.cr-dust{display:none}.cr-wait>*{opacity:1!important}}
.topout{margin:0 auto;width:100%;max-width:440px}
.topout svg{display:block;width:100%;height:auto;overflow:visible}
.topout{--glass:#BCCED6;--mul:rgba(16,19,22,.22);--plate:#F4F4EF;--tk:#101316;--tl:#101316;--town:#DCE1DA;--townw:#F7F7F3;--hrd:#1F5FA8;--lg:#2B3A55}
:root[data-theme="dark"] .topout{--glass:#22333C;--mul:rgba(231,234,229,.16);--plate:#101316;--tk:#8A938D;--tl:#E7EAE5;--town:#262C30;--townw:#4A4630;--hrd:#1B4F8C;--lg:#8191AE}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .topout{--glass:#22333C;--mul:rgba(231,234,229,.16);--plate:#101316;--tk:#8A938D;--tl:#E7EAE5;--town:#262C30;--townw:#4A4630;--hrd:#1B4F8C;--lg:#8191AE}}
.topout .sun{fill:#FBB401;opacity:.85}.topout .town{fill:var(--town)}.topout .townw{fill:var(--townw)}
.topout .hrd{fill:var(--hrd);stroke:#101316;stroke-width:1.5}.topout .hrl{fill:#FBB401;stroke:#101316;stroke-width:1.5}.topout .hrp{stroke:rgba(16,19,22,.45);stroke-width:1.2}
.topout .crn{fill:#FBB401;stroke:#101316;stroke-width:2}.topout .lat{fill:none;stroke:#101316;stroke-width:1.2}
.topout .tie{stroke:var(--tk);stroke-width:1.5}.topout .cw{fill:#101316;stroke:var(--tk);stroke-width:1.5}.topout .cwh{fill:#FBB401}.topout .cabw{fill:#BCDCEB;stroke:#101316;stroke-width:1.4}
.topout .bk{overflow:visible}.topout .bk .lg{fill:var(--lg)}.topout .bk .lm{stroke:var(--tl)}
.topout .bk .arm{transform-origin:17px 19px;transform:rotate(-78deg);transition:transform .3s}
.topout .fl .gl{fill:var(--glass)}.topout .fl .ml{stroke:var(--mul);stroke-width:1.2}.topout .fl .sl,.topout .fl .col{fill:var(--tk)}
.topout .fl .pl{fill:var(--plate)}.topout .fl .pn{fill:#FBB401}
.topout .fl text{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;text-transform:uppercase}
.topout .fl .tti{fill:var(--tl)}.topout .fl .tnn{fill:#101316;letter-spacing:0}
.topout .fl .fr{fill:none;stroke:none;pointer-events:none}
.topout .fl:hover .pl,.topout .fl:focus-visible .pl{fill:#FBB401}.topout .fl:hover .tti,.topout .fl:focus-visible .tti{fill:#101316}
.topout .fl:hover .pn,.topout .fl:focus-visible .pn{fill:#101316}.topout .fl:hover .tnn,.topout .fl:focus-visible .tnn{fill:#FBB401}
.topout .fl:focus{outline:none}.topout .fl:focus-visible .fr{stroke:var(--ink);stroke-width:3}
.topout .fl .gl,.topout .fl .ml,.topout .fl .sl,.topout .fl .col,.topout .fl .pl,.topout .fl .pn,.topout .fl text{transition:opacity .2s,fill .2s}
.topout.pre .fl:not(.on) .gl{fill:transparent;stroke:var(--ink-3);stroke-dasharray:5 4}
.topout.pre .fl:not(.on) .ml,.topout.pre .fl:not(.on) .sl,.topout.pre .fl:not(.on) .col,.topout.pre .fl:not(.on) .pl,.topout.pre .fl:not(.on) .pn{opacity:0}
.topout.pre .fl:not(.on) text{fill:var(--ink-3)}
.topout .hb{fill:#101316;stroke:var(--tl);stroke-width:1}
.topout .beam{fill:#F4F4EF;stroke:#101316;stroke-width:2}.topout .tree{fill:#1E7B4A;stroke:#101316;stroke-width:1.5;stroke-linejoin:round}
.topout .pole{stroke:var(--tl);stroke-width:2}.topout .flag{fill:#FBB401;stroke:#101316;stroke-width:1.2;transform-box:fill-box;transform-origin:left center;animation:to-flag 2.6s ease-in-out infinite}
@keyframes to-flag{0%,100%{transform:skewY(0)}50%{transform:skewY(-9deg) scaleX(.9)}}
.topout .cbl{fill:var(--tl)}.topout .sling{stroke:var(--tl);stroke-width:1.3;fill:none}.topout .hook{fill:none;stroke:var(--tl);stroke-width:2.2;stroke-linecap:round}
.topout .lw{transition:transform .5s cubic-bezier(.4,0,.3,1)}
.topout .lift{transform:translateY(-22px)}.topout .sling{opacity:0}
.topout .stamp{transform:rotate(-6deg);transform-box:fill-box;transform-origin:center;--st:#C42B1C}
.topout .stamp rect{fill:var(--panel);fill-opacity:.82;stroke:var(--st);stroke-width:3}.topout .stamp .in{fill:none;stroke-width:1.2}
.topout .stamp text{font:800 25px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;fill:var(--st);letter-spacing:.07em}
:root[data-theme="dark"] .topout .stamp{--st:#FF7A6E}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .topout .stamp{--st:#FF7A6E}}
.topout.pre:not(.go) .lw{transform:translateY(-26px)}
.topout.pre:not(.go) .lift{transform:none}.topout.pre:not(.go) .sling{opacity:1}
.topout.pre:not(.go) .stamp,.topout.pre:not(.go) .flagg{opacity:0}
.topout.pre:not(.go) .bk .arm{transform:rotate(-8deg)}
.topout.go .lw{animation:to-lower 1.6s cubic-bezier(.3,.55,.35,1) both}
.topout.go .lift{animation:to-lift .9s ease-in 1.9s both}.topout.go .sling{animation:to-out .25s linear 1.8s both}
.topout.go .flagg{animation:to-in .3s ease-out 1.7s both}
.topout.go .stamp{animation:to-stamp .32s cubic-bezier(.3,1.4,.5,1) 2.5s both}
.topout.kd svg{animation:to-shake .4s linear 2}
@keyframes to-lower{from{transform:translateY(-26px)}to{transform:none}}
@keyframes to-lift{from{transform:none}to{transform:translateY(-22px)}}
@keyframes to-in{from{opacity:0}to{opacity:1}}@keyframes to-out{from{opacity:1}to{opacity:0}}
@keyframes to-stamp{0%{opacity:0;transform:scale(1.35) rotate(-6deg)}60%{opacity:1;transform:scale(.98) rotate(-6deg)}100%{opacity:1;transform:scale(1) rotate(-6deg)}}
@keyframes to-shake{0%,100%{transform:none}25%{transform:translate(-1.5px,1px)}75%{transform:translate(1.5px,0)}}
@media (prefers-reduced-motion:reduce){.topout .flag,.topout.kd svg,.topout.go :is(.lw,.lift,.sling,.flagg,.stamp){animation:none}}
@media (max-width:1100px){.topout{max-width:460px}}
"""

BUILD_JS = r'''<script>(function(){
var rm=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches,secs=[].slice.call(document.querySelectorAll("main .sec"));
if(rm||!window.IntersectionObserver||!secs.length||!document.body.animate){if(secs.length)console.info("Topping Out: the crane is off (reduced motion).");return}
var NS="http://www.w3.org/2000/svg",heads=[],MAN='<svg viewBox="0 0 24 44"><rect class="lg" x="7" y="30" width="4" height="13"/><rect class="lg" x="13" y="30" width="4" height="13"/><path class="lm" d="M6 42h6M12 42h6" stroke-width="2.4"/><rect x="5.5" y="16.5" width="13" height="15" rx="2" fill="#FBB401" stroke="#101316" stroke-width="1.4"/><rect x="5.5" y="24" width="13" height="2.2" fill="#E8EDF0"/><path class="lm" d="M7 18L3.5 29" stroke-width="2.6" stroke-linecap="round"/><g class="arm"><path class="lm" d="M17 19h7" stroke-width="2.6" stroke-linecap="round"/><circle cx="24.6" cy="19" r="1.7" fill="#E7B48F" stroke="#101316" stroke-width=".8"/></g><g class="hd"><circle cx="12" cy="11" r="4.2" fill="#E7B48F" stroke="#101316" stroke-width="1"/><path d="M6.6 9.6a5.4 5.2 0 0 1 10.8 0h1.7v1.7H4.9V9.6z" fill="#F4F4EF" stroke="#101316" stroke-width="1"/></g></svg>';
function fire(i){document.dispatchEvent(new CustomEvent("sv:built",{detail:i}))}
function el(tag,cls,parent){var e=document.createElementNS(NS,tag);if(cls)e.setAttribute("class",cls);if(parent)parent.appendChild(e);return e}
function done(h){if(h._done)return;h._done=1;io.unobserve(h);h.classList.remove("cr-wait");var m=h._mark,man=h._man;m.classList.add("cr-clear");fire(h._i);
 /* the banksman gives the all clear and walks off */
 man.classList.remove("sig");man.classList.add("ok");setTimeout(function(){man.classList.add("off")},1100);setTimeout(function(){if(m.parentNode)m.parentNode.removeChild(m)},1600)}
function gutter(h,man){var mn=document.querySelector("main");man.hidden=!mn||h.getBoundingClientRect().left-mn.getBoundingClientRect().left<30}
/* the load: from the number plate to the sign (or the end of the title), slung from one hook */
function span(h){var b=h.getBoundingClientRect(),a=h.querySelector(".n"),z=h.querySelector(".hsign")||h.querySelector("h2"),x1=a?a.getBoundingClientRect().left-b.left:0,
 x2=z?z.getBoundingClientRect().right-b.left:b.width,y=z?Math.min(0,z.getBoundingClientRect().top-b.top):0;return [x1,x2,y]}
function lift(h){if(h._done||h._going)return;var b=h.getBoundingClientRect();if(b.bottom<0||b.top>innerHeight){done(h);return}
 h._going=1;var sp=span(h),x1=sp[0],x2=sp[1],y0=sp[2],w=x2-x1,xc=x1+w/2,rise=Math.max(56,Math.min(120,w*.16)),hy=y0-rise,D=b.top-hy+60,
 tilt=Math.max(.7,Math.min(4,170/w)),rig=document.createElement("div"),sv=el("svg");rig.className="cr-rig";rig.setAttribute("aria-hidden","true");
 sv.setAttribute("width","1");sv.setAttribute("height","1");
 var c=el("line","cb",sv);c.setAttribute("x1",xc);c.setAttribute("x2",xc);c.setAttribute("y1",hy-30-4000);c.setAttribute("y2",hy-30);
 var k=el("path","blk",sv);k.setAttribute("d","M"+(xc-14)+" "+(hy-40)+"h28l3 7v15l-5 4h-24l-5-4v-15z");
 var hz=el("path","hz",sv);hz.setAttribute("d","M"+(xc-15)+" "+(hy-22)+"h30v3h-30zM"+(xc-11)+" "+(hy-22)+"l3 3h-3zM"+(xc-3)+" "+(hy-22)+"l3 3h-6zM"+(xc+5)+" "+(hy-22)+"l3 3h-6z");
 var bs=el("circle","sh",sv);bs.setAttribute("cx",xc);bs.setAttribute("cy",hy-31);bs.setAttribute("r",5.5);
 var b2=el("circle","sh2",sv);b2.setAttribute("cx",xc);b2.setAttribute("cy",hy-31);b2.setAttribute("r",1.8);
 var hk=el("path","hk",sv);hk.setAttribute("d","M"+xc+" "+(hy-14)+"v9a6.5 6.5 0 1 1 -6.5 6.5");
 /* the load tag: what this lift weighs, in the page's own kilobytes */
 var kb=(h.parentNode.textContent.replace(/\s+/g," ").length/1024).toFixed(1),ts=el("path","tgs",sv);ts.setAttribute("d","M"+xc+" "+(hy+9)+"v11");
 var tw=104,tg=el("rect","tg",sv);tg.setAttribute("x",xc-tw/2);tg.setAttribute("y",hy+20);tg.setAttribute("width",tw);tg.setAttribute("height",17);tg.setAttribute("rx",2);
 var tx=el("text",null,sv);tx.setAttribute("x",xc);tx.setAttribute("y",hy+31.8);tx.setAttribute("text-anchor","middle");tx.textContent="LIFT 0"+(h._i+1)+" \u00b7 "+kb+" kB";
 [x1+6,x2-6].forEach(function(x){var l=el("path","sl",sv);l.setAttribute("d","M"+xc+" "+(hy+4)+"L"+x+" "+(y0+2))});
 rig.appendChild(sv);h.appendChild(rig);[ts,tg,tx].forEach(function(e){sv.appendChild(e)});
 try{tw=tx.getComputedTextLength()+16;tg.setAttribute("x",xc-tw/2);tg.setAttribute("width",tw)}catch(e){}
 /* the set-out marks stay where the load will land */
 var m=h._mark,sec=h.parentNode;m.style.cssText="inset:auto;top:"+(h.offsetTop-6)+"px;left:"+(h.offsetLeft-8)+"px;width:"+(h.offsetWidth+16)+"px;height:"+(h.offsetHeight+7)+"px";m.classList.add("cr-due");sec.appendChild(m);gutter(h,h._man);h._man.classList.add("sig");
 h._shd.animate([{opacity:0,transform:"scaleX(.45)"},{opacity:1,transform:"scaleX(1)"}],{duration:1050,easing:"ease-in",fill:"forwards"});
 h.classList.remove("cr-wait");h.classList.add("cr-fly");h.style.transformOrigin=xc+"px "+hy+"px";
 var T="translateY(",a=h.animate([{transform:T+(-D)+"px) rotate("+tilt+"deg)",easing:"cubic-bezier(.32,.18,.42,1)"},{transform:T+"5px) rotate("+(-tilt*.55)+"deg)",offset:.7,easing:"ease-in-out"},
  {transform:T+"-1px) rotate("+(tilt*.25)+"deg)",offset:.84,easing:"ease-in-out"},{transform:T+"0) rotate("+(-tilt*.08)+"deg)",offset:.94},{transform:"none"}],{duration:1500});
 a.onfinish=function(){h.classList.remove("cr-fly");h.style.transformOrigin="";
  [x1+6,x2-6].forEach(function(x){var d=document.createElement("span");d.className="cr-dust";d.style.left=x+"px";d.innerHTML="<i></i><i></i><i></i>";h.appendChild(d);
   setTimeout(function(){if(d.parentNode)d.parentNode.removeChild(d)},900)});
  done(h);
  /* the slings let go and the hook goes back up for the next load */
  setTimeout(function(){var up=rig.animate([{transform:"none",opacity:1},{transform:"translateY("+(-(h.getBoundingClientRect().top-hy+200))+"px)",opacity:1,offset:.85},{transform:"translateY("+(-(h.getBoundingClientRect().top-hy+260))+"px)",opacity:0}],
   {duration:900,easing:"cubic-bezier(.5,0,.75,.4)",fill:"forwards"});up.onfinish=function(){if(rig.parentNode)rig.parentNode.removeChild(rig)}},280)}}
var free=0,io=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;var h=e.target;io.unobserve(h);
 var now=Date.now(),at=Math.max(now,free);free=at+350;setTimeout(function(){lift(h)},at-now)})},{rootMargin:"0px 0px -28% 0px"});
secs.forEach(function(s,i){var h=s.querySelector(".sec-h");if(!h)return;h._i=i;var b=h.getBoundingClientRect();
 if(b.top<innerHeight*.9){fire(i);return}
 var m=document.createElement("div"),t=document.createElement("b");m.className="cr-mark";m.setAttribute("aria-hidden","true");
 t.textContent="Level 0"+(i+1)+" \u00b7 set out, awaiting the crane";m.appendChild(t);h.appendChild(m);h._mark=m;
 var sd=document.createElement("i"),man=document.createElement("span");sd.className="cr-shd";man.className="cr-man";man.innerHTML=MAN;m.appendChild(sd);m.appendChild(man);h._shd=sd;h._man=man;gutter(h,man);h.classList.add("cr-wait");heads.push(h);io.observe(h)});
/* arriving by a link or an address: that heading is simply in place */
function arrive(id){var t=id&&document.getElementById(id),s=t&&t.closest&&t.closest("main .sec"),h=s&&s.querySelector(".sec-h");if(h&&h._mark&&!h._going)done(h)}
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[href*='#']");if(!a)return;
 var u=new URL(a.getAttribute("href"),location.href);if(u.pathname===location.pathname&&u.hash)arrive(decodeURIComponent(u.hash.slice(1)))},true);
addEventListener("hashchange",function(){arrive(decodeURIComponent(location.hash.slice(1)))});
if(location.hash)arrive(decodeURIComponent(location.hash.slice(1)));
})();
(function(){var t=document.getElementById("topout");if(!t)return;
var rm=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches,fl=[].slice.call(t.querySelectorAll(".fl")),rb=document.querySelector(".closer .rebuild"),busy=1;
if(rm||!window.IntersectionObserver||!document.querySelector("main .sec"))return;
/* floors go up one at a time, then the last beam is lowered, the flag goes up and the stamp lands */
function raise(left){(function next(){var f=left.shift();if(f){f.classList.add("on");setTimeout(next,150)}
 else setTimeout(function(){t.classList.add("go");setTimeout(function(){busy=0;if(rb){rb.hidden=false;rb.disabled=false}},2900)},250)})()}
t.classList.add("pre");
document.addEventListener("sv:built",function(e){if(fl[e.detail])fl[e.detail].classList.add("on")});
var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();
 raise(fl.filter(function(f){return !f.classList.contains("on")}))},{threshold:.4});
io.observe(t);
/* knock it down, top floor first, and build it again where it stands */
if(rb)rb.addEventListener("click",function(){if(busy)return;busy=1;rb.disabled=true;t.classList.remove("go");t.classList.add("kd");
 var down=fl.slice().reverse();(function drop(){var f=down.shift();if(f){f.classList.remove("on");setTimeout(drop,110)}
  else setTimeout(function(){t.classList.remove("kd");raise(fl.slice())},650)})()})})();
</script>'''


def closer_html(floors, mark: str) -> str:
    """The home page's closer: the page's two lines once more (the same paste plate and goal line as Try it), the
    repository, and the building the page put up, each floor a link to its section."""
    repo = INSTALL["repo"]
    return (
        '<section class="closer" aria-labelledby="closer-h"><div class="haz" role="presentation"></div><div class="cl">'
        f'<div class="clh">{mark}<div><span class="clk">The last beam</span>'
        '<h2 id="closer-h">Top out your <em>first board.</em></h2>'
        '<p class="cll">The page is built, floor by floor. Yours is next: one paste sets it up, then one goal runs your board.</p></div></div>'
        '<div class="cldo"><ol class="clsteps">'
        '<li><div class="clst"><span class="tn">1</span><b>Set it up</b><small>Claude Code, codex or agy</small></div>'
        + try_plate("Paste into your coding agent, in your repo", NEW_HERE_SETUP, "go") +
        '<p>It asks only what it can&rsquo;t find, and it never overwrites or commits.</p></li>'
        '<li><div class="clst"><span class="tn">2</span><b>Give it a goal</b><small>A whole board, toward one goal</small></div>'
        + try_plate("Then type, in a fresh session", COMMISSION_START) +
        '<p>It prints one grant line: your yes for the jobs its charter lists. Nothing merges without it.</p></li></ol></div>'
        '<div class="clside"><div class="clrepo">'
        f'<a class="gh" href="https://github.com/{esc(repo)}" rel="noopener" target="_blank"><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path fill="currentColor" d="{GH_MARK}"/></svg>'
        f'<span><b>{esc(repo).replace("/", "/<wbr>")}</b><small>Open source on GitHub · MIT</small></span><i aria-hidden="true">&#8599;</i></a>'
        '<p class="clgo"><a href="#needs">What you need &uarr;</a><a href="start.html">New here? Start here &rarr;</a></p></div>'
        + topout_svg(floors) + '</div></div>'
        '<div class="clgnd"><p><b>Ground level</b>Each floor is a section of this page. Pick one to go back to it.</p>'
        '<button type="button" class="rebuild" hidden>Knock it down and build it again &#8635;</button></div></section>')


def topout_svg(floors) -> str:
    """The closer's building: one floor per front-page section, bottom up, each a link to its section; the crane
    lowers the last beam with its tree onto the roof. It stands on the closer's ground line, inside the hoarding."""
    FH, R = 34, 146                      # floor height, roof level
    G = R + FH * len(floors)             # ground level: the bottom edge of the drawing
    cw = 11.5 * .865                     # one Martian Mono character at the label size
    pw = 36 + max(len(html.unescape(t)) for _n, _s, t in floors) * cw + 9
    out = [f'<figure class="topout" id="topout"><svg viewBox="0 0 420 {G}" role="group" aria-label="The building this page put up: one floor per section, and the last beam with its tree on top">',
           f'<defs><clipPath id="to-clip"><rect x="0" y="57" width="420" height="{G - 57}"/></clipPath></defs>']
    # the world behind: the sun coming up, the town, the hoarding
    out.append(f'<g aria-hidden="true"><circle class="sun" cx="97" cy="{G - 92}" r="15"/>'
               f'<path class="town" d="M0 {G}V{G - 74}h20V{G}zM24 {G}V{G - 50}h14V{G}zM70 {G}V{G - 66}h20V{G}zM400 {G}V{G - 96}h20V{G}z"/>'
               f'<path class="townw" d="M5 {G - 66}h3v4h-3zM12 {G - 66}h3v4h-3zM5 {G - 56}h3v4h-3zM12 {G - 46}h3v4h-3zM75 {G - 58}h3v4h-3zM82 {G - 48}h3v4h-3zM405 {G - 88}h3v4h-3zM412 {G - 78}h3v4h-3zM405 {G - 66}h3v4h-3zM412 {G - 54}h3v4h-3z"/>'
               f'<rect class="hrd" x="1" y="{G - 24}" width="418" height="24"/><rect class="hrl" x="1" y="{G - 24}" width="418" height="4.5"/>'
               f'<path class="hrp" d="' + "".join(f"M{x} {G - 19}V{G}" for x in range(33, 420, 32)) + '"/></g>')
    # crane: base, mast, jib, ties, counterweight, cab, trolley
    out.append(f'<g aria-hidden="true"><path class="tie" d="M52 16L16 44M52 16L400 44"/>'
               f'<rect class="crn" x="44" y="44" width="16" height="{G - 52}"/>'
               '<path class="lat" d="' + "".join(f"M44 {y}L60 {min(y + 18, G - 8)}L44 {min(y + 36, G - 8)}" for y in range(44, G - 26, 36)) + '"/>'
               f'<rect class="cw" x="32" y="{G - 9}" width="40" height="9"/>'
               '<rect class="crn" x="14" y="44" width="390" height="10"/>'
               '<path class="lat" d="' + "".join(f"M{x} 44L{x + 10} 54L{x + 20} 44" for x in range(64, 396, 20)) + '"/>'
               '<path class="crn" d="M52 16L44 44H60Z"/>'
               '<rect class="cw" x="14" y="54" width="26" height="17"/><path class="cwh" d="M17 71L31 54h6L23 71zM30 71l10-12v7l-4 5z"/>'
               '<rect class="crn" x="60" y="54" width="19" height="17"/><rect class="cabw" x="64.5" y="58" width="10.5" height="7"/>'
               '<rect class="cw" x="249" y="54" width="18" height="6"/></g>')
    # the banksman, giving the all clear
    out.append(f'<svg class="bk" x="97" y="{G - 31}" width="17" height="31" viewBox="0 0 24 44" aria-hidden="true">'
               '<rect class="lg" x="7" y="30" width="4" height="14"/><rect class="lg" x="13" y="30" width="4" height="14"/>'
               '<rect x="5.5" y="16.5" width="13" height="15" rx="2" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><rect x="5.5" y="24" width="13" height="2.4" fill="#E8EDF0"/>'
               '<path class="lm" d="M7 18L3.5 29" stroke-width="2.8" stroke-linecap="round"/><path class="lm arm" d="M17 19h7" stroke-width="2.8" stroke-linecap="round"/>'
               '<circle cx="12" cy="11" r="4.2" fill="#E7B48F" stroke="#101316" stroke-width="1.2"/><path d="M6.6 9.6a5.4 5.2 0 0 1 10.8 0h1.7v1.7H4.9V9.6z" fill="#F4F4EF" stroke="#101316" stroke-width="1.2"/></svg>')
    for k, (n, sid, title) in enumerate(floors, 1):
        y = G - k * FH
        mull = "".join(f"M{x} {y + 4}v{FH - 4}" for x in range(153, 384, 21))
        out.append(f'<a class="fl" href="#{sid}" aria-label="Floor {n:02d}: {title}"><title>Floor {n:02d}: {title}</title>'
                   f'<rect class="gl" x="132" y="{y}" width="256" height="{FH}"/><path class="ml" d="{mull}"/>'
                   f'<rect class="sl" x="127" y="{y}" width="266" height="4"/>'
                   f'<rect class="col" x="132" y="{y}" width="6" height="{FH}"/><rect class="col" x="382" y="{y}" width="6" height="{FH}"/>'
                   f'<rect class="pl" x="145" y="{y + 10}" width="{pw:.0f}" height="19"/><rect class="pn" x="145" y="{y + 10}" width="28" height="19"/>'
                   f'<text class="tnn" x="159" y="{y + 23.6}" text-anchor="middle">{n:02d}</text>'
                   f'<text class="tti" x="181" y="{y + 23.6}">{esc(html.unescape(title))}</text>'
                   f'<rect class="fr" x="130.5" y="{y + 2}" width="259" height="{FH - .5}"/></a>')
    # the load: last beam, tree and flag; the cable, slings and hook lift away once it is set
    out.append(f'<g clip-path="url(#to-clip)" aria-hidden="true"><g class="lw"><rect class="beam" x="150" y="{R - 6}" width="220" height="6"/>'
               f'<path class="tree" d="M258 {R - 36}L248 {R - 21}H253L244 {R - 6}H272L263 {R - 21}H268Z"/>'
               f'<g class="flagg"><path class="pole" d="M350 {R - 6}V{R - 34}"/><path class="flag" d="M351 {R - 34}H369L364.5 {R - 28.5}L369 {R - 23}H351Z"/></g>'
               f'<g class="lift"><rect class="cbl" x="257.2" y="-200" width="1.6" height="{R + 156}"/><rect class="hb" x="252.5" y="{R - 48}" width="11" height="7"/>'
               f'<path class="sling" d="M258 {R - 40}L158 {R - 6}M258 {R - 40}L362 {R - 6}"/><path class="hook" d="M258 {R - 41}v3"/></g></g></g>')
    out.append(f'<g class="stamp" aria-hidden="true"><rect x="68" y="{R - 43}" width="126" height="40"/><rect class="in" x="72.5" y="{R - 38.5}" width="117" height="31"/><text x="131" y="{R - 14}" text-anchor="middle">TOPPED OUT</text></g>')
    out.append('</svg></figure>')
    return "".join(out)


# ---------- the Order of works sheet: the landing page's 11 steps, each opening into build_flow.py's detailed steps ----------
def flow_phases() -> list:
    """build_flow.py's PHASES, read from its source without running the page writer (the dev session owns the file)."""
    src = (SCRIPTS / "build_flow.py").read_text(encoding="utf-8")
    ns = {"__file__": str(SCRIPTS / "build_flow.py")}
    exec(src[:src.index('CSS = r"""')], ns)
    return ns["PHASES"]


# which detailed steps sit under which of the 11 (titles exactly as build_flow.py has them; the build checks every one is placed once)
ORDER_MAP = {
    "Shape the idea": ["Bring the idea", "Survey it"],
    "Write the plan": ["Write the blueprint"],
    "Check the plan": ["Cold read of the blueprint", "Settle every finding"],
    "Cut into tickets": ["Cut it into jobs", "Approve the cut", "Board v1"],
    "Start the shift": ["Open a fresh session", "Stand up as foreman", "Site walk", "Pre-flight", "Say go", "Mark it started"],
    "Build": ["Work order 1: setup and t0", "Scoping", "The plan and gate 1", "Write the work order", "Pass the pointer", "Build it", "Review it"],
    "Inspect": ["Base versus head", "Gate 2", "Lens inspection", "Check every finding", "Fix what was accepted", "Pack the review", "Cross-model review", "Adjudicate", "Final re-run and the ledger"],
    "Open the PR": ["PR body", "Open the PR"],
    "Review the PR": ["Greptile rounds", "PR description check"],
    "Merge": ["Merge", "Clean up"],
    "Close": ["Close the job", "Dev report", "Next-ticket decision", "Confirm the next job", "Ground investigation", "Board close", "Shift handover and opener", "Top out (when the head is reached)", "Push the records", "How the next job runs"],
}
# The Order of works page's own short line per smaller step. build_flow.py belongs to the development session and
# keeps the full text; the build checks every smaller step has one here.
ORDER_SHORT = {'Bring the idea': 'What you want built, in your words.',
    'Survey it': 'Every open question settled against the code.',
    'Write the blueprint': 'One plan: decisions, acceptance checks, tasks.',
    'Cold read of the blueprint': 'One to five other AI models read it cold.',
    'Settle every finding': 'Each finding applied or answered. None left open.',
    'Cut it into jobs': 'One ticket per job, one PR each, with a width report. Shown to you first.',
    'Approve the cut': 'Answer the 🚧 card, one lane or two, then two words: write it, publish the board.',
    'Board v1': 'The board page you follow. The first job is marked next.',
    'Open a fresh session': 'Paste the opener the last job left.',
    'Stand up as foreman': "Loads the rules, the playbook and this job's lessons.", 'Site walk': 'Quiz answered cold, graded by the other model family too, machine and ticket checked. Then stop.',
    'Pre-flight': 'The builder proves its tools work: ready or blocked.',
    'Say go': 'Choosing the ticket is not starting it. Your /goal, or your go, starts the job and names the crew; it holds for later jobs until you say another.',
    'Mark it started': 'In progress on the board.',
    'Work order 1: setup and t0': 'Worktree, job record, a baseline of every check. No code.',
    'Scoping': 'Every design fork settled, with what was rejected.',
    'The plan and gate 1': 'Tasks, tests that must fail first and a rehearsal level from 0 to 3, then a cold read.',
    'Write the work order': 'One outcome, exact commands, a pinned commit.',
    'Pass the pointer': 'One line to the builder, by hand or over the pane link.',
    'Build it': 'Failing tests first, then code. One commit, a report, stop.',
    'Review it': 'Disk before words. The foreman probes it itself.',
    'Base versus head': 'Every affected test, before and after. Red only after: stop.',
    'Gate 2': 'Every commit against its review, and the safety fact.',
    'Lens inspection': 'Fresh reviewers, findings only. No PR yet.',
    'Check every finding': 'Each one reproduced. Only accepted ones go back.',
    'Fix what was accepted': 'Test-first repairs, reviewed like any other.',
    'Pack the review': 'One blind brief. Nothing names the builder.',
    'Cross-model review': "Another company's model reviews it cold.", 'Adjudicate': 'Every claim reproduced. Accepted fixes become work orders.',
    'Final re-run and the ledger': 'Everything again at the final commit, and a page check in a browser for any screen the job changed. Every requirement passes, or no PR.',
    'PR body': 'Titled J<N> · board <id>: what it delivers. What changed, the proof, the limits, the review record.',
    'Open the PR': 'Pushed and opened. Opening is not merging.',
    'Greptile rounds': 'Scored out of 5, findings fixed. Three rounds at most.',
    'PR description check': 'Re-read against the final code before you are asked to merge.',
    'Merge': 'Then checked: what landed is what was reviewed.',
    'Clean up': 'Branch and worktrees removed. The tracker waits for your word.',
    'Close the job': 'Only when merged and every requirement passed.',
    'Dev report': "The day's lesson and the foreman's scorecard.", 'Next-ticket decision': 'The foreman recommends the next job from the board.',
    'Confirm the next job': 'Say yes, or pick another. Under a /goal it decides.',
    'Ground investigation': 'Four research agents look into the next job.',
    'Board close': 'Merged, and the next job named. One new version.',
    'Shift handover and opener': 'Notes, a quiz and the next opener, ready to paste.',
    'Top out (when the head is reached)': 'Every job done: the board is frozen as the record, with a report and three to five next heads.',
    'Push the records': 'The records pushed.',
    'How the next job runs': 'The 🚧 YOUR CALL card: with you, an autonomous run, a night shift or a commission, ★ on the pick. Nothing starts until you paste one.'}
# words the flow does not mark but the method does: confirming the next job is the owner's (METHOD.md section 10, step 7a)
ORDER_WORDS = {"Confirm the next job": "yes"}

# ---------- Your repo (sheet 05) ----------
# The tree comes from SETUP.md section 2 (repo_plan). What the page adds is below, and the build checks each line against its source.
# One job's files by the Order of works step that writes them: (the tree row, the file as the step names it, what it is, who writes
# it with a foreman and builder, who with a master builder: "same", a list, or None when a master builder job has no such file).
# Sources: METHOD.md sections 2 to 10 and 13, the skills' own SKILL.md (f-sketch, f-blueprint, f-plancheck, f-schedule, f-inspect, f-signoff).
REPO_JOB = {
    "Shape the idea": ("The survey ends in a brief, handed straight to step 02. A file lands only if you start with a sketch.", [
        ("foreman/ideas/", "IDEA-<date>_<slug>.md", "An unsure idea, written up to talk over before the survey. Only when you start with /f-sketch.", ["foreman"], "same")]),
    "Write the plan": ("", [
        ("foreman/blueprints/ready/", "BLUEPRINT-<date>_<slug>.md", "The whole plan, with every decision made, before any code.", ["foreman"], "same"),
        ("foreman/blueprints/README.md", "README.md", "The blueprint's line in the index: ready, and waiting for its plan check.", ["foreman"], "same")]),
    "Check the plan": ("", [
        ("scratch/", "plancheck-<timestamp>/", "Each other model family's cold read of the plan. Working files, kept out of git.", ["others"], "same"),
        ("foreman/blueprints/ready/", "BLUEPRINT-<date>_<slug>.md", "Every finding applied or rejected with a reason, then the line that says the plan check passed.", ["foreman"], "same")]),
    "Cut into tickets": ("Nothing is written until you say go. Publishing the board waits for your word too.", [
        ("foreman/projects/<slug>/PROJECT.md", "PROJECT.md", "The plan cut into jobs, in order.", ["foreman"], "same"),
        ("foreman/projects/<slug>/tickets/", "TICKET-<nn>-<slug>.md", "One ticket per job.", ["foreman"], "same"),
        (("foreman/projects/<slug>/BOARD.json", "foreman/projects/<slug>/board.html"), "BOARD.json, board.html", "The board: its data, and the page drawn from it.", ["foreman"], "same")]),
    "Start the shift": ("", [
        ("JOB-<N>-SITE-WALK-ANSWERS.md", "JOB-<N>-SITE-WALK-ANSWERS.md", "The fresh session's own answers about the job, written before it sees the answer key.", ["foreman"], ["master"]),
        ("JOB-<N>-BUILDER-PREFLIGHT.txt", "JOB-<N>-BUILDER-PREFLIGHT.txt, -REPORT.md", "A first work order that proves the builder can read, run and commit here, and the builder's report on it.", ["foreman", "builder"], None),
        ("foreman/projects/<slug>/BOARD.json", "BOARD.json", "The job marked started, on your go.", ["foreman"], ["master"])]),
    "Build": ("The code itself is not here: it is committed in the job's own copy of your product.", [
        ("foreman/jobs/", "JOB_<date>_<slug>.md", "The job file. It is written first, before any code, and every later step checks it exists.", ["builder"], ["master"]),
        ("captures", "captures", "Test and check outputs: a baseline before any code, then every run after it.", ["builder"], ["master"]),
        ("JOB-<N>-SITE-WALK-ANSWERS.md", "JOB-<N>-SCOPING.md, JOB-<N>-PLAN.md", "The design choices settled, then the tasks and the tests each one must fail first. Written while work order 1 runs.", ["foreman"], ["master"]),
        ("JOB-<N>-WORK-ORDER-<m>.txt", "JOB-<N>-WORK-ORDER-<m>.txt, -REPORT.md, -REVIEW.md", "Each work order, the builder's report on it, and the foreman's review.", ["foreman", "builder"], None)]),
    "Inspect": ("", [
        ("JOB-<N>-GATE2-REVIEW.md", "JOB-<N>-GATE2-REVIEW.md", "Gate 2: the foreman's review of the whole build, ending in one pass or fail line.", ["foreman"], None),
        ("captures", "captures", "Base versus head: the same tests run on the old code and on the new.", ["builder"], ["master"]),
        ("JOB-<N>-LENS-INSPECTION.md", "JOB-<N>-LENS-INSPECTION.md", "Findings from up to nine fresh review agents, one angle each.", ["inspectors", "foreman"], ["inspectors", "master"]),
        ("JOB-<N>-LENS-INSPECTION.md", "blind-pack/", "The brief for a reviewer from another model family, with nothing in it that names a model or vendor.", ["foreman", "others"], ["master", "others"]),
        ("JOB-<N>-ACCEPTANCE-LEDGER.md", "JOB-<N>-ACCEPTANCE-LEDGER.md", "Every requirement, passed with its evidence at the final head.", ["foreman"], ["master"])]),
    "Open the PR": ("", [
        ("JOB-<N>-ACCEPTANCE-LEDGER.md", "the PR body", "What changed, the proof at the final head and the review record. It is scanned for builder names first.", ["foreman"], ["master"])]),
    "Review the PR": ("Greptile's accepted findings become fix commits on the pull request, in your product.", [
        ("JOB-<N>-WORK-ORDER-<m>.txt", "JOB-<N>-WORK-ORDER-<m>.txt, -REPORT.md, -REVIEW.md", "A repair work order for each finding the foreman accepts.", ["foreman", "builder"], None),
        ("JOB-<N>-ACCEPTANCE-LEDGER.md", "JOB-<N>-ACCEPTANCE-LEDGER.md, the PR body", "Both brought up to date at the new head, with each round's score.", ["foreman"], ["master"])]),
    "Merge": ("Nothing new is written to your records. The pull request lands the product change on main, then the job's own copies of the code are removed.", []),
    "Close": ("Then the lock clears and the records are pushed.", [
        ("foreman/completed-jobs/<YYYY-MM>/", "JOB_<date>_<slug>.md", "The job file moves here from foreman/jobs/, filed by month.", ["foreman"], ["master"]),
        (("foreman/logbook/entries/", "foreman/logbook/logbook_index.md", "foreman/logbook/logbook_links.md", "foreman/logbook/upkeep.md"), "Logbook cards, the index, the links, upkeep.md",
         "The job's lessons, one card each, with the catalogue and links brought up to date and one upkeep line per close.", ["foreman"], ["master"]),
        ("foreman/ENDGAME-PENDING.md", "ENDGAME-PENDING.md", "A lock. It opens at the close and clears only when every end-game step has ticked its line.", ["foreman"], ["master"]),
        ("the dev report", "the dev report, JOB-<next>-NEXT-TICKET-DECISION.md", "What the job did, and the next ticket recommended, with the ones turned down and why.", ["foreman"], ["master"]),
        (("foreman/projects/<slug>/BOARD.json", "foreman/projects/<slug>/board.html"), "BOARD.json, board.html", "The board close: this job merged, the next one named.", ["foreman"], ["master"]),
        ("foreman/handovers/", "AGENT-HANDOFF-<date>-job-<N>-<slug>.md, its answer key, OPENER-JOB-<N>.txt", "The handover for the next session, its site-walk answer key, and the opener you paste to start it.", ["foreman"], ["master"])]),
}
# what a row holds, where SETUP.md's tree gives only its file names
REPO_HOLDS = {
    "foreman/blueprints/": "Plans, each written in full before any code.",
    "foreman/logbook/entries/": "The cards, one file each, in three kinds.",
    "JOB-<N>-SITE-WALK-ANSWERS.md": "The session's own answers about the job before it starts, then the design choices settled and the plan of tasks.",
    "JOB-<N>-BUILDER-PREFLIGHT.txt": "A first work order that proves the builder can read, run and commit here, and the builder's report.",
    "JOB-<N>-WORK-ORDER-<m>.txt": "Each work order, the builder's report on it, and the foreman's review.",
    "JOB-<N>-GATE2-REVIEW.md": "The foreman's review of the whole build, ending in one pass or fail line.",
    "JOB-<N>-LENS-INSPECTION.md": "The findings of the fresh review agents, and the brief for a reviewer from another model family.",
    "JOB-<N>-ACCEPTANCE-LEDGER.md": "Every requirement with its evidence at the final head, and the pull request's text.",
    "the dev report": "What the job did, the next ticket recommended, and what the next session starts from.",
}
# why a master builder job has no such file: the Order of works' own words (MB_SKIP), by tree row
REPO_MB_WHY = {"JOB-<N>-BUILDER-PREFLIGHT.txt": "Pre-flight", "JOB-<N>-WORK-ORDER-<m>.txt": "Write the work order"}
# files the method names that SETUP.md's tree does not list: (path, what, when or who, the step it falls in or "", source file, the words that must be in it)
REPO_ALSO = [
    (".agents/skills/", "A mirror of the skills, for tools that read .agents/ instead of .claude/.", "/f-setup, only if the repo has .agents/ or the foreman runs in agy", "setup", "skills/f-setup/SKILL.md", ".agents/skills/"),
    ("foreman/burst/", "The Burst add-on: its scripts, and burst.json, your settings and your dated yes to the upload.", "/f-setup, only on your yes, for a slow pytest suite", "setup", "addons/burst/README.md", "`foreman/burst/`, written by `init`"),
    ("foreman/.burst", "This machine's Burst switch. No file, no cloud: every test runs here. Git ignores it, and its times file beside it.", "/f-setup, only after the proof on that machine", "setup", "addons/burst/README.md", "`foreman/.burst` is this machine's switch and git ignores it"),
    (".gitignore", "Two lines added where git does not ignore them yet: scratch/, and the progress file of the running job. Burst and the agent starter add their own.", "the install", "setup", "skills/f-setup/install.mjs", "added scratch/ to .gitignore"),
    ("foreman/logbook/rebuild_index.py", "Rebuilds the Logbook's index and links from the cards. Installed with its test.", "the install", "setup", "METHOD.md", "foreman/logbook/rebuild_index.py"),
    ("<day folder>/JOB-<N>-SITE-WALK-GRADE.md", "Another model family's grade of the site-walk answers.", "the site walk", "Start the shift", "METHOD.md", "JOB-<N>-SITE-WALK-GRADE.md"),
    ("<day folder>/JOB-<N>-PAGE-<screen>.png", "A screenshot of each screen the job changed, saved beside the ledger.", "only when a job changes a page", "Inspect", "METHOD.md", "JOB-<N>-PAGE-<screen>.png"),
    ("<day folder>/JOB-<N>-GROUND-INVESTIGATION.md", "Research for the next job, before the board close.", "only when there is a next job", "Close", "METHOD.md", "JOB-<N>-GROUND-INVESTIGATION.md"),
    ("foreman/handovers/NIGHT-SHIFT-<date>.md", "The morning summary of a night shift.", "only after a night shift", "Close", "METHOD.md", "foreman/handovers/NIGHT-SHIFT-<date>.md"),
    ("foreman/handovers/superseded/", "An opener or handover that a topping out made stale.", "only at a topping out", "Close", "METHOD.md", "foreman/handovers/superseded/"),
]
# what stays out, each line with the file and the words that back it (the build checks the words are still there)
REPO_NEVER = [
    ("Your product code", "It is built in the job's own copy, cut from main, and reaches main only through the pull request. A records commit never carries product code.",
     "SETUP.md", "reach `main` only through the pull request"),
    ("A file you already have", "The install copies only what is missing. An upgrade replaces a file only if it is unchanged since the last install, and lists the ones you adapted.",
     "skills/f-setup/SKILL.md", "Copy only what's missing; never overwrite."),
    ("A commit or a push by setup", "Setup never stages, commits or pushes on its own. An install ends with the list of files for your commit. An update asks you first.",
     "skills/f-setup/SKILL.md", "setup never stages, commits or pushes on its own"),
    ("Your Logbook's cards", "A repo that already has a Logbook keeps its cards, index and links. No install or upgrade touches them.",
     "SETUP.md", "The Logbook's cards, index and links are never touched."),
    ("The builder's model or vendor", "Records say the builder, never its model, vendor or tool. The names to keep out sit in scratch/, and the records push checks for them.",
     "AGENTS.md", "Never name the builder's model or vendor in records"),
    ("scratch/ in a commit", "Working files stay local. The install adds scratch/ to .gitignore.",
     "skills/f-setup/install.mjs", "added scratch/ to .gitignore"),
]
# the Deep Agents add-on's parts, said short; "Installed to" comes from addons/deep-agents/README.md's own table
REPO_DEEP = {"skill/deep/": "/deep: sends any agent to the reference before it plans, builds or reviews agent code.",
             "deepagents-ref/": "The reference: a wiki checked against the real deepagents code.",
             "mcp.json": "LangChain's live docs server, for what the reference does not cover.",
             "starter/": "A running agent skeleton. This one is product code: copied once, never over a file you have, never upgraded."}
# the package's own files the install leaves behind, said plain: (what must be true of install.mjs's dest(), the words on the page)
REPO_LEFT = [("docs/index.html", "the site (docs/)"), ("skills-wiki/index.md", "the skills wiki"), ("scripts/build_site.py", "the page generators"),
             ("flow.html", "flow.html"), ("AGENTS.md", "AGENTS.md"), ("CONTRIBUTING.md", "CONTRIBUTING.md"), ("ROADMAP.md", "ROADMAP.md"), ("CHANGELOG.md", "CHANGELOG.md"),
             ("addons/gaffer/README.md", "the Gaffer voice add-on"), ("addons/superintendent-bot/README.md", "the Superintendent bot add-on")]


def install_map() -> dict:
    """What skills/f-setup/install.mjs copies and where, worked out from its own source: its SCRIPTS and DIRS lists, the pages
    it skips, and its dest() rules (ported below; the build stops if the lines they were ported from change)."""
    src = (ROOT / "skills" / "f-setup" / "install.mjs").read_text(encoding="utf-8")
    ported = ['if (p.startsWith("skills/") || p.startsWith("agents/")) return ".claude/" + p;', "if (SCRIPTS.has(p)) return p;",
              'if (p.startsWith("foreman/templates/") || p.startsWith("foreman/blueprints/") || p.startsWith("foreman/logbook/")) return p;',
              'if ((!p.includes("/") && p.endsWith(".md")) || /^(templates|snippets|examples)\\//.test(p)) return "foreman/method/" + p;']
    lists = {k: re.search(pat, src) for k, pat in (("scripts", r"const SCRIPTS = new Set\(\[(.*?)\]\)"), ("dirs", r"const DIRS = \[(.*?)\]"),
                                                   ("own", r"if \(\[(.*?)\]\.includes\(p\)\) return null"), ("skip", r"const SKIP = /(.*?)/;"))}
    if any(x not in src for x in ported) or not all(lists.values()):
        raise SystemExit("build_site: skills/f-setup/install.mjs changed its dest() rules or lists: re-check install_map()")
    names = {k: re.findall(r'"([^"]+)"', m.group(1)) for k, m in lists.items() if k != "skip"}
    skip = re.compile(lists["skip"].group(1).replace(r"\/", "/"))

    def dest(p):
        if p.startswith("addons/") or p in names["own"]:
            return None
        if p.startswith(("skills/", "agents/")):
            return ".claude/" + p
        if p in names["scripts"]:
            return p
        if p.startswith(("foreman/templates/", "foreman/blueprints/", "foreman/logbook/")):
            return p
        if ("/" not in p and p.endswith(".md")) or re.match(r"(templates|snippets|examples)/", p):
            return "foreman/method/" + p
        return None
    files = []
    for top in ("skills", "agents", "scripts", "foreman", "templates", "snippets", "examples"):
        files += [f.relative_to(ROOT).as_posix() for f in (ROOT / top).rglob("*") if f.is_file()]
    files += [f.name for f in ROOT.glob("*.md")]
    dests = sorted({d for d in (dest(p) for p in files if not skip.search(p)) if d})
    return {"dests": dests, "dirs": [d + "/" for d in names["dirs"]], "dest": dest, "src": src}

# The Logbook page's example INSIGHT card, written from METHOD.md section 7 (mutation probes) and section 14's own example.
# Its headings must be the INSIGHT template's, in order; if the template changes, the build stops.
INSIGHT_EXAMPLE = [
    ("Overview", "A mutation probe that stays GREEN means no test covers that guard. Re-aiming the probe until it bites hides the gap instead of closing it."),
    ("Impact", "A guard ships with no test behind it, while the report says every probe bites."),
    ("Pattern Structure", "Signal: a probe stays GREEN. Cause: the builder moves the probe somewhere a test does catch. Result: the probe bites and the missing test stays missing."),
    ("Anti-Pattern", "Treating GREEN as a broken probe and fixing the probe. In one job, a well-shaped forged value was refused only by the guard, and no test covered it."),
    ("Evidence", "Two builders, in two jobs, re-aimed a GREEN probe; both times it hid a missing test (`METHOD.md` section 7)."),
    ("Applications", "On GREEN the builder reports and stops (work order rule 7). Before sending a work order, the foreman checks every probe anchor still matches once."),
]

ORDER_NOTES = {
    "Cut into tickets": ("Or skip the plan: an iteration board.", "For work found while testing a product: no blueprint, small jobs added as they turn up "
                         "(f-board, init --iteration). It tops out the same way."),
    "Close": ("Back to 05 with the next job.", ["Until every job on the list is merged or decided.", "On a night shift, the next job starts by itself.",
              "When the last job closes, the board tops out instead: frozen as the record, a report, and three to five next heads for you to pick from."]),
}
# A smaller step's title as the page shows it, where build_flow.py's own title would read as a second project plan
ORDER_TITLE = {"The plan and gate 1": "The job plan and gate 1", "Say go": "Start it: your /goal, or go"}
# The Order of works' yes marks: every smaller step that carries the owner's word, and whether the /goal of an autonomous run
# or a night shift can give that yes up front ("goal") or it is always the owner's own typed word ("word"): RULES.md, "Acts
# that need the owner's exact word" and "An autonomous run". The build checks every name against build_flow.py.
ROUTE_YES = {
    "Approve the cut": ("word", "Writing the project and publishing the board each wait for your word. A /goal gives a yes for the jobs it names, never for cutting a board."),
    "Say go": ("goal", "The /goal of an autonomous run, a night shift or a commission is the go, for the jobs it covers."),
    "Open the PR": ("goal", "The /goal covers pushing the branch and opening the PR."),
    "Merge": ("goal", "The /goal covers the merge. What landed is still checked against what was reviewed."),
    "Clean up": ("word", "A ticket-tracker transition is never covered by a /goal."),
    "Confirm the next job": ("goal", "Under a /goal it takes its own recommendation, or the next job the goal names."),
}
# marks a step carries that are not a smaller step's own word: (kind, the word, the line). RULES.md act 10.
ROUTE_YES_MORE = {
    "Review the PR": [("carried", "", "Rounds 1 to 3, and the pushes of their reviewed repair commits, run on the yes that opened the PR."),
                      ("word", "greploop", "A fourth round needs your word, each time. A /goal never covers it.")],
}
ROUTE_NOYES = {"Shape the idea": "No yes to give here. It asks, you answer."}
# what each step hands on, as the home page's OUT dockets name it
ROUTE_OUT = {"Shape the idea": "A brief", "Write the plan": "The blueprint", "Check the plan": "A checked plan", "Cut into tickets": "The board",
             "Start the shift": "A job, started", "Build": "Commits, one per task", "Inspect": "Findings, never fixes", "Open the PR": "The pull request",
             "Review the PR": "Reviewed fix commits", "Merge": "The merge", "Close": "The handover and the next opener"}
# a smaller step done by another model family, named as the home page names them
ROUTE_ROLE = {"Cold read of the blueprint": "others"}
# RULES.md, "An autonomous run": what the goal is the owner's word for, and "It never covers"
ROUTE_COVERS = ["the go that starts the job", "the job's own survey answers, marked for you to review", "pushing the branch and opening the PR",
                "Greptile rounds 1 to 3 and their repair pushes", "the walkthrough the ticket asks for", "the merge", "the records pushes",
                "confirming the next job"]
ROUTE_NEVER = ["a ticket-tracker transition", "a message to a stakeholder", "a force push", "a fourth Greptile round", "spend over the cap the goal names",
               "an edit outside the ticket's files, or a migration, unless your repo profile holds a standing grant",
               "adding, removing or splitting other jobs on the board", "topping out a board with jobs left", "picking the next head"]
# Labels that group a long step's smaller steps: {step: {index of the first smaller step in the group: (label, line)}}
ORDER_GROUPS = {
    "Build": {1: ("Prepare the job", "Once per job."),
              4: ("Each task", "Repeats until every task is built. Repairs go test-first into the next work order.")},
    "Inspect": {1: ("Checks first", ""), 3: ("Review 1: a fresh session", ""), 6: ("Review 2: another company's model", ""), 9: ("Final", "")},
}
ACTOR_ROLE = {"op": "you", "or": "foreman", "bu": "builder", "rv": "inspectors"}
# The Order of works' crew switch: a master builder job (METHOD.md section 4, "MASTER BUILDER") is one session that plans and
# builds, so in the per-ticket steps the foreman's and the builder's smaller steps are its own, and the handoffs go
# ("There is no foreman and there are no work orders"). The build checks every name here is a per-ticket smaller step.
MB_SKIP = {
    "Pre-flight": "No separate builder to check: one session.",
    "Write the work order": "No work orders: it builds from its own plan.",
    "Pass the pointer": "Nothing to pass: one session.",
    "Review it": "Nobody hands it work to review: the two inspections read the whole change.",
    "Gate 2": "No work orders to check its commits against.",
}
MB_TITLE = {"Stand up as foreman": "Stand up", "Work order 1: setup and t0": "Setup and t0"}
MB_SHORT = {
    "Stand up as foreman": "Loads the foreman's rules, the playbook and this job's lessons. The foreman's rules bind it.",
    "Work order 1: setup and t0": "The last job closed and main's CI not red, then its worktree, job record and a baseline of every check. No code.",
    "The plan and gate 1": "Tasks, the tests it writes first, every file it will change and a rehearsal level from 0 to 3, then every other model family reads the plan.",
    "Build it": "Failing tests first, then code. One commit per task.",
    "Fix what was accepted": "Test-first repairs. A fix no reviewer specified is read by the next independent round.",
    "Adjudicate": "Every claim reproduced. Accepted fixes go back to the build, test-first.",
    "Dev report": "The day's lesson. The difficulty check reads not valid: no builder was picked from the rating.",
}
MB_GROUP = {("Build", 4): "Repeats until every task is built, test-first, one commit each."}
MB_STEP = {
    "Start the shift": {"lead": "A fresh session reads the notes, then the code."},
    "Build": {"reads": "Its own plan, read by every other model family first."},
    "Inspect": {"writes": "Findings, never fixes. Accepted fixes go back to the master builder, fixed test-first."},
}
GLOSSARY = [
    ("Ticket", "One piece of work from the plan. One job builds one ticket."),
    ("Blueprint", "The full plan for a project, written before any code."),
    ("Work order", "A short, exact instruction the foreman writes for the builder: one task, the commands to run, the code it starts from."),
    ("Worktree", "A separate working copy of the repo, so a job's changes never touch your main copy until they are merged."),
    ("VP", "A verification point: something that must be true when the work is done, with the way to check it."),
    ("t0", "The test results captured before any change, so every later result can be compared with them."),
    ("Base versus head", "Running the tests on the code before the job (base) and after it (head), to see exactly what the job changed."),
    ("Gate 1, gate 2", "Check points the job must pass: gate 1 checks the job's plan, gate 2 the finished build."),
    ("Cold read", "A review by someone who did not see the work being made, so it shares none of its assumptions."),
    ("Model family", "AI models from one company. A reviewer from another family has different blind spots."),
    ("Pull request (PR)", "A request to merge the job's branch, where the change is reviewed before it lands."),
    ("Greptile", "An automated pull-request reviewer. It reviews each pull request, up to three rounds."),
    ("Acceptance ledger", "Every requirement with its check and its result. Every row must pass before the job closes."),
    ("Opener, handover", "What one session leaves the next: a short opener to paste, and the notes on where the job ended."),
    ("D- decisions", "Design decisions in the plan, labelled D- and a letter, each settled down to the exact detail before a work order uses it."),
    ("H1 to Hn", "The hostile inputs a work order lists for its task, such as missing keys or wrong types. Each one needs a test."),
    ("G1 to G6", "The standard gap checklist in every work order: cancellation, deadlines, fields reaching their destination, every error path tested, many-item cases, typed errors for bad input."),
    ("HEAD", "The latest commit on a branch. A work order names the exact one it starts from."),
    ("Head", "The product outcome a board builds to, for example \"checkout works end to end\". When it is reached, the board tops out and you pick the next head."),
    ("/goal", "A standing goal typed into the session. Only an autonomous run, a night shift or a commission lets it stand in for your word; every check still runs."),
    ("Cards in force", "The Logbook cards that apply to this job. The foreman lists them in its first reply."),
    ("Safety fact", "The one whole-system property the ticket must not break, proven by running the shipped code, or marked unproven."),
    ("Lens", "A review agent with one focus (code, errors, types and the rest). Several run inside the lens inspection."),
    ("Adjudicate", "Reproduce every claim in a review first, then accept, reject or partly accept it. Accepted fixes go to the builder as a work order."),
    ("Top out, next heads", "When every job on the board is merged or resolved, the board is frozen as the project's record, with a report and three to five candidate next projects (heads)."),
]
HEAD_DEF = "The product outcome a board builds to, for example &ldquo;checkout works end to end&rdquo;. When it is reached, the board tops out and you pick the next head."
# Where a glossary word appears on a step page, its first use carries the definition on hover (pattern, glossary word)
GLOSS_HINTS = [(r"\bcold(?: read)?\b", "Cold read"), (r"\bwork orders?\b", "Work order"), (r"\bworktrees?\b", "Worktree"), (r"\bt0\b", "t0"),
               (r"\bbase versus head\b", "Base versus head"), (r"\bgate [12]\b", "Gate 1, gate 2"), (r"\bblueprint\b", "Blueprint"),
               (r"\b(?:opener|handover)\b", "Opener, handover"), (r"\bledger\b", "Acceptance ledger"), (r"\bGreptile\b", "Greptile"),
               (r"\bsafety fact\b", "Safety fact"), (r"\bcards in force\b", "Cards in force"), (r"/goal\b", "/goal"), (r"\blens\b", "Lens"),
               (r"\badjudicate\b", "Adjudicate"), (r"\bhead\b", "Head"), (r"\b(?:top out|next heads)\b", "Top out, next heads")]
HEAD_HINT = f'<span class="gt" tabindex="0" title="Head: {HEAD_DEF}">head</span>'


def gloss_hints(h: str, used: set) -> str:
    """Underline the first use of each glossary word on a step page, outside code and links, with its definition on hover."""
    defs = dict(GLOSSARY)
    keep = []
    for pat, word in GLOSS_HINTS:
        if word in used:
            continue
        parts, depth, done = re.split(r"(<[^>]+>)", h), 0, False
        for n, part in enumerate(parts):
            if part.startswith("<"):
                if re.match(r"<(code|a)\b", part):
                    depth += 1
                elif re.match(r"</(code|a)>", part):
                    depth -= 1
                continue
            if depth or done:
                continue
            m = re.search(pat, part, re.I)
            if m:
                keep.append(f'<span class="gt" tabindex="0" title="{esc(word)}: {esc(defs[word])}">{m.group(0)}</span>')
                parts[n] = part[:m.start()] + f"\x00{len(keep) - 1}\x00" + part[m.end():]
                used.add(word)
                done = True
        h = "".join(parts)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], h)


ORDER_DESK_CSS = r"""
.pane.full{grid-template-columns:minmax(0,1fr)}
.srow .sno{flex:none;width:22px;font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.srow svg{flex:none;width:24px;height:24px;padding:2px;background:#F4F4EF;border:1.5px solid #101316}
.srow b{flex:1}
.srow .yw{flex:none;width:9px;height:9px;background:#FBB401;border:1.5px solid #101316;transform:rotate(45deg);margin-right:3px}
.side .key{display:flex;align-items:center;gap:8px;margin:14px 18px 0;font-size:12px;color:var(--ink-3)}
.side .key i{width:9px;height:9px;background:#FBB401;border:1.5px solid #101316;transform:rotate(45deg)}
.tab svg.si{width:34px;height:34px;padding:3px;background:#F4F4EF;border:2px solid #101316}
.shd{display:flex;align-items:center;gap:14px;margin:0 0 12px}
.shd svg{flex:none;width:52px;height:52px;padding:5px;background:#F4F4EF;border:2px solid #101316}
.shd h4{margin:0}
.who{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.who b{display:inline-flex;align-items:center;gap:6px;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:4px 7px 3px;border:1.5px solid var(--ink)}
.who b.r-you{background:var(--hivis);color:#101316;border-color:#101316}
.rw2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);border:2px solid var(--line);margin:4px 0 12px}
.rw2>div{padding:12px 14px}.rw2>div+div{border-left:2px solid var(--line)}
.rw2 h5{margin:0 0 6px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.rw2 p{margin:0;font-size:14.5px;line-height:1.5;color:var(--ink)}
.orule{display:flex;gap:10px;align-items:baseline;margin:0 0 12px;padding:10px 14px;border-left:3px solid var(--ink);background:var(--panel-2);font-size:14.5px}
.orule b{flex:none;font:700 9.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.oloop{display:flex;gap:10px;align-items:baseline;margin:0 0 12px;padding:10px 14px;border:2px solid var(--ink);font-size:14px}
.oloop b{flex:none;font:800 16px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.osh{margin:18px 0 0;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.omore{margin:4px 0 0;font-size:13.5px;color:var(--ink-3)}
.omore button{font:inherit;color:var(--ink);background:none;border:0;padding:0;text-decoration:underline;text-decoration-color:var(--brand);text-underline-offset:3px;cursor:pointer}
.osubs{list-style:none;margin:6px 0 12px;padding:0;border-top:1px solid var(--line)}
.osub{display:grid;grid-template-columns:52px minmax(0,1fr);gap:12px;padding:11px 0;border-bottom:1px solid var(--line)}
.osub .sn{align-self:start;padding-top:1px;display:flex;align-items:center;gap:7px;font:700 11px/1.6 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.osub h6{margin:0 0 4px;font:700 15px/1.3 "Public Sans",system-ui,sans-serif}
.osub h6 small{margin-left:8px;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);vertical-align:2px}
.osub p{margin:0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.otags{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.otags a,.otags code,.otags em{font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;padding:2px 6px;font-style:normal}
.otags a{color:var(--ink);background:var(--panel-2);text-decoration:none;border-bottom:2px solid var(--brand)}
.otags a:hover{background:var(--hivis);color:#101316}
.otags em{color:var(--ink-3);border:1px dashed var(--line)}
.oword{display:inline-flex;align-items:center;gap:8px;margin-top:8px;background:var(--hivis);color:#101316;padding:4px 8px;font:700 11.5px/1.3 "Martian Mono",ui-monospace,monospace}
.oword i{font-style:normal;font-weight:600;letter-spacing:.1em;text-transform:uppercase;font-size:10px}
.sh{width:10px;height:10px;display:inline-block;flex:none}
.sh-you{background:#FBB401;transform:rotate(45deg);border:1.5px solid #101316}.sh-foreman{background:#5AA0F0;border-radius:50%}.sh-builder{background:#6FBF73}
.sh-inspectors{width:0!important;height:0!important;border-left:6px solid transparent;border-right:6px solid transparent;border-bottom:10px solid #C38BD9}
.gl{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 32px}
.gl>div{padding:11px 0;border-bottom:1px solid var(--line)}
.gl dt{font:700 14.5px/1.3 "Public Sans",system-ui,sans-serif}
.gl dd{margin:3px 0 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
@media (max-width:640px){.oloop{flex-direction:column;gap:4px}.rw2{grid-template-columns:minmax(0,1fr)}.rw2>div+div{border-left:0;border-top:2px solid var(--line)}.gl{grid-template-columns:minmax(0,1fr)}.shd svg{width:40px;height:40px}}

/* the step page in the site's language: a label plate for what it reads and writes, the rule as a striped site sign,
   and the owner's words on a hi-vis tag */
.orw{display:grid;grid-template-columns:auto minmax(0,1fr);margin:6px 0 16px;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink)}
.orw dt{display:flex;align-items:center;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;padding:8px 10px}
.orw dd{margin:0;padding:8px 12px;font-size:14.5px;line-height:1.45;color:var(--ink);background:var(--panel)}
.orw dt:first-of-type{border-bottom:1px solid #3A4046}.orw dd:first-of-type{border-bottom:2px solid var(--ink)}
.orule{display:flex;align-items:stretch;gap:0;margin:0 0 16px;padding:0;border:2px solid #101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 #101316;max-width:560px}
.orule::before{content:"";flex:none;width:10px;background:repeating-linear-gradient(-45deg,#101316 0 5px,#FBB401 5px 10px);border-right:2px solid #101316}
.orule b{display:flex;align-items:center;flex:none;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#FBB401;padding:0 9px}
.orule span{padding:9px 12px;font:800 17px/1.15 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.reader .orule span{color:#101316}

/* the crew switch: foreman and builder, or a master builder (MB_SKIP and the rest); each crew's text is in the page, one shows */
.sh-master{background:#F07D1A;border:1.5px solid #101316;border-radius:2px}
.who .c-fb,.who .c-mb,.ow .c-fb,.ow .c-mb{display:contents}
#order:not([data-crew="mb"]) .c-mb,#order[data-crew="mb"] .c-fb{display:none!important}
#order[data-crew="mb"] .osub.mbskip .sn,#order[data-crew="mb"] .osub.mbskip h6,#order[data-crew="mb"] .osub.mbskip p:not(.mbx),
#order[data-crew="mb"] .osub.mbskip .otags,#order[data-crew="mb"] .osub.mbskip .oword{opacity:.45}
#order[data-crew="mb"] .osub.mbskip h6{text-decoration:line-through}
.mbx{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 8px;margin:6px 0 0!important;color:var(--ink)!important}
.mbx b{font:700 9.5px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;background:#F07D1A;color:#101316;padding:1px 6px}
"""

# the Playbooks' crew cards: "Read its job" opens that role's tab
CREWS_JS = """<script>(function(){var o=document.getElementById("roles");if(!o)return;var ok={crew:["fb","mb"],yes:["up","lv"]};
function all(s){return[].slice.call(o.querySelectorAll(s))}
function set(k,v,save){o.setAttribute("data-"+k,v);all('[data-set="'+k+'"]').forEach(function(b){b.setAttribute("aria-pressed",b.getAttribute("data-v")===v?"true":"false")});
if(save)try{localStorage.setItem("to-"+k,v)}catch(e){}}
Object.keys(ok).forEach(function(k){var v=ok[k][0];try{var s=localStorage.getItem("to-"+k);if(ok[k].indexOf(s)>0)v=s}catch(e){}set(k,v,false)});
o.addEventListener("click",function(e){if(!e.target.closest)return;var b=e.target.closest("[data-set]");if(b){set(b.getAttribute("data-set"),b.getAttribute("data-v"),true);return}
b=e.target.closest("[data-hostset]");if(b){o.setAttribute("data-host",b.getAttribute("data-hostset"));all("[data-hostset]").forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false")});return}
var rt=e.target.closest(".rv [data-rtab]"),op=e.target.closest("[data-open]"),t=o.querySelector(".tabs"),d=o.querySelector(".desk");
if(t&&d&&(rt?t.getBoundingClientRect().top<0:op&&matchMedia("(min-width:1001px)").matches&&d.getBoundingClientRect().top<0))t.scrollIntoView()});
var tl=o.querySelector("[role=tablist]");if(tl)tl.addEventListener("keydown",function(e){if(e.altKey||e.ctrlKey||e.metaKey)return;var ts=all("[role=tab]"),i=ts.indexOf(document.activeElement),
n=e.key==="ArrowRight"?i+1:e.key==="ArrowLeft"?i-1:e.key==="Home"?0:e.key==="End"?ts.length-1:-2;if(i<0||n===-2)return;e.preventDefault();e.stopPropagation();n=(n+ts.length)%ts.length;ts[n].focus();ts[n].click()})})();</script>"""

# the Order of works' two switches (crew, your yes), remembered per visitor (only a convenience, so a blocked storage just
# starts on foreman and builder, yes up front); a step opened from the whole picture brings the tabs back into view
CREW_JS = """<script>(function(){var o=document.getElementById("order");if(!o)return;var ok={crew:["fb","mb"],yes:["up","lv"]};
function set(k,v,save){o.setAttribute("data-"+k,v);[].forEach.call(o.querySelectorAll('[data-set="'+k+'"]'),function(b){b.setAttribute("aria-pressed",b.getAttribute("data-v")===v?"true":"false")});
if(save)try{localStorage.setItem("to-"+k,v)}catch(e){}}
Object.keys(ok).forEach(function(k){var v=ok[k][0];try{var s=localStorage.getItem("to-"+k);if(ok[k].indexOf(s)>0)v=s}catch(e){}set(k,v,false)});
o.addEventListener("click",function(e){if(!e.target.closest)return;var b=e.target.closest("[data-set]");if(b){set(b.getAttribute("data-set"),b.getAttribute("data-v"),true);return}
if(e.target.closest(".rv [data-open]")&&matchMedia("(min-width:1001px)").matches){var t=o.querySelector(".tabs");if(t&&t.getBoundingClientRect().top<0)t.scrollIntoView()}})})();</script>"""

# the Order of works sheet only: the two switches, the hard hats and the yes marks, the whole picture (the home page's
# section 02 in full) and the step page's signs
ROUTE_CSS = r"""
#order .rhead2 .lede{max-width:70ch}
/* the two switches */
.rset{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 34px;margin:18px 0 0;padding:14px 16px 13px;border:2px solid var(--ink);background:var(--panel)}
.ropt{display:grid;grid-template-columns:minmax(0,1fr);align-content:start}
.ropt p{grid-area:2/1;margin:9px 0 0;font-size:13.5px;line-height:1.45;color:var(--ink-2);max-width:62ch}
.ropt p a{color:var(--ink);text-decoration-color:var(--brand);text-underline-offset:3px;white-space:nowrap}
.ropt code{font:500 12px "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:1px 4px;color:var(--ink);white-space:nowrap}
.rsw{display:flex;flex-wrap:wrap;align-items:center}
.rsw>span{margin-right:10px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.rsw button{position:relative;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:10px 12px 9px;min-height:36px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);cursor:pointer}
.rsw button+button{margin-left:-2px}
.rsw button:hover{background:var(--panel-2)}
.rsw button[aria-pressed="true"]{background:#FBB401;color:#101316;border-color:#101316;z-index:1}
.rsw button[data-v="mb"][aria-pressed="true"]{background:#F07D1A}
.rsw button:focus-visible{outline:3px solid var(--focus);outline-offset:2px;z-index:2}
#order:not(.js) .rsw button[aria-pressed="false"]{display:none}
#order[data-yes="lv"] .y-up,#order:not([data-yes="lv"]) .y-lv{display:none!important}
#order:not([data-crew="mb"]) .ropt p.c-mb,#order[data-crew="mb"] .ropt p.c-fb,#order[data-yes="lv"] .ropt p.y-up,#order:not([data-yes="lv"]) .ropt p.y-lv{display:block!important;visibility:hidden}
/* a hard hat and a name: who does it */
.rw{display:inline-flex;align-items:center;gap:6px;font:600 9.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.rw svg{width:21px;height:14.5px;flex:none}.rw svg+svg{margin-left:-11px}.rw i{font-style:normal}
.rvwho,.who{display:flex;flex-wrap:wrap;gap:6px 12px}
.rvwho .c-fb,.rvwho .c-mb,.who .c-fb,.who .c-mb{display:contents}
#order .shd .rw svg{width:21px;height:14.5px;padding:0;background:none;border:0}
.who .rw{padding:4px 8px 3px 6px;border:1.5px solid var(--ink);background:var(--ground);color:var(--ink)}
.who{gap:6px}
/* a yes mark: given up front in a /goal (filled), waited for live (hollow), or the owner's own word whatever the goal (red) */
.ry{display:inline-flex;flex-wrap:wrap;align-items:center;gap:5px 7px;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink)}
.ry>i{flex:none;width:11px;height:11px;margin:0 3px 0 2px;transform:rotate(45deg);background:#FBB401;border:2px solid #101316}
.ry .y-up,.ry .y-lv{display:inline-flex;flex-wrap:wrap;align-items:center;gap:5px 7px}
.ry b{font-weight:700}
.ry em{font-style:normal;text-transform:none;letter-spacing:0;font-size:10.5px;line-height:1;padding:4px 6px 3px;background:#FBB401;color:#101316;border:2px solid #101316}
.ry q{quotes:"\201C" "\201D";text-transform:none;letter-spacing:0;font-size:10.5px;line-height:1;padding:4px 6px 3px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);white-space:nowrap}
#order[data-yes="lv"] .ry-g>i,#order .ry-g.lv>i{background:var(--ground);border-color:var(--brand)}
#order .ry-g.up>i{background:#FBB401;border-color:#101316}
.ry-w>i{background:#E0442F}
.ry-w b{color:var(--ink)}
.ykey{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 18px}
.ykey li{display:inline-flex;align-items:center;gap:5px;font-size:12.5px;line-height:1.3;color:var(--ink-2)}
.side ul.ykey{flex-direction:column;align-items:flex-start;gap:7px;margin:14px 16px 0;padding-top:12px;border-top:1px solid var(--line)}
.srow .yd{flex:none;width:9px;height:9px;transform:rotate(45deg);background:#FBB401;border:1.5px solid #101316;margin-right:3px}
.srow .yd+.yd{margin-left:-4px}
.srow .yd-w{background:#E0442F}
#order[data-yes="lv"] .srow .yd-g{background:var(--ground);border-color:var(--brand)}
/* the whole picture */
#order .pane[data-role="overview"] .reader{padding:0}
.spage.rv{max-width:none;container-type:inline-size}
.rv a{color:inherit;text-decoration-color:var(--brand);text-underline-offset:3px}
.rvkey{display:flex;flex-wrap:wrap;align-items:center;gap:10px 26px;padding:13px 24px;background:var(--panel-2)}
.rvkey>b,.rvh>b{flex:none;font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#FBB401;padding:7px 9px;border:1px solid #101316}
.rvkey>b{background:var(--ground);color:var(--ink);border:2px solid var(--ink);padding:5px 8px}
.rvhats{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 16px}
.rvz{padding:22px 24px 26px;border-top:3px solid var(--ink)}
.rvh{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px;margin:0 0 20px}
.rvh>b .gt{text-decoration-color:#FBB401}
.rv .rvh h4{flex:1 1 20ch;margin:0;font:800 clamp(20px,2.1vw,27px)/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.rvct{display:flex;align-items:center;gap:8px}
.rvct svg{width:34px;height:34px;padding:3px;background:#F4F4EF;border:2px solid #101316;flex:none}
.rvno{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.rv h5{margin:0}
.rv h5 button{font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;text-align:left;color:var(--ink);background:none;border:0;padding:0;cursor:pointer}
.rv h5 button::after{content:"";position:absolute;inset:0}
.rv h5 button:focus-visible{outline:none}
.rvc:has(button:focus-visible),.rvr:has(button:focus-visible){outline:3px solid var(--focus);outline-offset:2px}
.rvmore{font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--brand)}
.rvo{display:flex;align-items:stretch;background:#FBB401;color:#101316}
.rvo i{flex:none;display:flex;align-items:center;padding:0 8px;background:#101316;color:#FBB401;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.14em;text-transform:uppercase}
.rvo span{padding:8px 10px 9px;min-width:0}
.rvo b{display:block;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
.rvo small{display:block;margin-top:3px;font-size:12px;line-height:1.3;color:#2A2410}
.rvnote{margin:16px 0 0;font-size:13.5px;line-height:1.5;color:var(--ink-3);max-width:86ch}
.rvnote code{font:500 12px "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:1px 4px;color:var(--ink);white-space:nowrap}
/* once per head: four cards, each handing its OUT docket to the next */
.rvplan{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:28px}
.rvc{position:relative;display:flex;flex-direction:column;min-width:0;background:var(--ground);border:2px solid var(--ink);box-shadow:5px 5px 0 var(--ink);transition:transform .12s,box-shadow .12s}
.rvc:hover{transform:translate(-2px,-2px);box-shadow:7px 7px 0 var(--ink)}
.rvc:hover h5 button,.rvr:hover h5 button{text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:3px;text-underline-offset:3px}
.rvc .rvct{padding:12px 12px 0}
.rvsk{position:relative;z-index:1;margin-left:auto;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.02em}
.rvc h5{margin:14px 12px 0}
.rvc p{margin:8px 12px 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.rvc .rvmore{margin:8px 12px 0}
.rvc .rvwho{margin:auto 12px 0;padding:14px 0 12px}
.rvc .rvy{margin:0 12px;padding:9px 0 10px;border-top:1px dashed var(--line)}
.rvc .rvo{border-top:2px solid var(--ink)}
.rvc:not(:last-child)::after{content:"";position:absolute;right:-27px;bottom:14px;width:19px;height:16px;background:var(--ink);clip-path:polygon(0 34%,52% 34%,52% 0,100% 50%,52% 100%,52% 66%,0 66%)}
/* the board the plan was cut into */
.rvb{display:flex;flex-wrap:wrap;align-items:center;gap:12px 18px;padding:14px 24px;border-top:3px solid var(--ink);background-color:var(--panel-2);background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:24px 24px}
.rvbl{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink);border:2px solid var(--ink);background:var(--ground);padding:6px 8px}
.rvtk{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px}
.rvtk li{display:flex;align-items:center;gap:7px;padding:5px 9px 5px 8px;border:2px solid var(--ink);background:var(--ground);color:var(--ink)}
.rvtk b{font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.03em;text-transform:uppercase}
.rvtk span{font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.rvtk .done span::before{content:"\2713\00a0";color:var(--run);font-weight:700}
.rvtk .now{background:#FBB401;color:#101316;border-color:#101316;box-shadow:3px 3px 0 var(--ink)}.rvtk .now span{color:#101316}
.rvtk .todo{border-style:dashed;background:none}
.rvtk .head{background:var(--ink);color:var(--ground);border-color:var(--ink)}.rvtk .head span{color:var(--ground);opacity:.8}
.rvbn{flex:1 1 26ch;font-size:13.5px;color:var(--ink-2)}
/* for every ticket: the programme. One row a step: who, what comes out, and the yes it runs on */
.rvj{--rvg:84px minmax(0,1fr) 172px 214px 196px}
.rvcols{display:grid;grid-template-columns:minmax(0,1fr) 172px 214px 196px;gap:0 18px;margin:0 0 0 8px;padding:0 12px 8px 22px;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.rvl{list-style:none;margin:0 0 0 8px;padding:0;border-left:3px solid var(--ink);border-top:3px solid var(--ink)}
.rvr{position:relative;display:grid;grid-template-columns:var(--rvg);gap:6px 18px;align-items:center;padding:14px 12px 14px 22px;border-bottom:1px solid var(--line);background-image:linear-gradient(var(--line-2) 1px,transparent 1px),linear-gradient(90deg,var(--line-2) 1px,transparent 1px);background-size:24px 24px}
.rvr:hover{background-color:var(--panel-2)}
.rvmk{position:absolute;left:-9px;top:50%;margin-top:-8px;width:15px;height:15px;background:var(--hivis);border:2px solid #101316}
.rvt{min-width:0}
.rvt h5 button{font-size:24px}
.rvt p{margin:4px 0 5px;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.rvr .rvwho{flex-direction:column;gap:7px}
.rvr .rvo{border:2px solid #101316;box-shadow:3px 3px 0 var(--ink)}
.rvr .rvo b{font-size:17px}
.rvy{display:flex;flex-direction:column;align-items:flex-start;gap:9px}
.rvy.none span{font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.rvy.none span::before{content:"";display:inline-block;width:14px;margin:0 8px 3px 2px;border-top:2px solid var(--line)}
.rvret{display:flex;align-items:center;gap:10px;margin:0 0 0 8px;padding:14px 0 2px 22px;border-left:3px dashed var(--ink);font:600 10.5px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.rvret span{font-size:18px;line-height:1;letter-spacing:0;color:var(--brand)}
/* topping out */
.rvtop{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:16px 26px;align-items:center}
.rvpt{display:block;padding:8px 12px 6px;background:#F4F4EF;border:2px solid #101316;box-shadow:4px 4px 0 var(--ink)}
.rvpic{display:block;width:116px;height:auto}
.rvtop p{margin:0;font-size:15px;line-height:1.55;color:var(--ink-2);max-width:62ch}
.rvnx{display:flex;flex-direction:column;align-items:flex-start;gap:9px;padding-left:22px;border-left:2px dashed var(--line)}
.rvnx>span{font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.rvnx ul{list-style:none;margin:0;padding:0;display:flex;gap:8px}
.rvnx li{width:38px;height:34px;display:flex;align-items:center;justify-content:center;border:2px dashed var(--ink);font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;color:var(--ink-2)}
.rvnx li.pick{border-style:solid;border-color:#101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 var(--ink)}
/* what the yes up front covers, and what it never does */
.rvgc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));border:2px solid var(--ink);background:var(--ground)}
.rvgc>div{padding:14px 16px 16px;min-width:0}
.rvgn{border-left:2px solid var(--ink);background:rgba(224,68,47,.07)}
.rvgc h5{display:flex;align-items:center;gap:6px;margin:0 0 10px;font:700 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.rvgc ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px}
.rvgc li{position:relative;padding-left:20px;font-size:14.5px;line-height:1.4;color:var(--ink)}
.rvgy li::before{content:"";position:absolute;left:1px;top:.42em;width:9px;height:9px;background:#FBB401;border:1.5px solid #101316}
.rvgn li::before{content:"";position:absolute;left:1px;top:.62em;width:11px;height:3px;background:#E0442F}
@container (max-width:980px){
 .rvplan{grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 28px}
 .rvc:nth-child(2n)::after{display:none}
 .rvcols{display:none}
 .rvr{grid-template-columns:auto minmax(0,1fr) minmax(0,214px);grid-template-areas:"ct t o" "ct w y";align-items:start;gap:12px 18px;padding:16px 10px 16px 20px}
 .rvr .rvct{grid-area:ct;flex-direction:column;gap:6px}.rvt{grid-area:t}.rvr .rvwho{grid-area:w;flex-direction:row;gap:6px 14px}.rvr .rvo{grid-area:o}.rvr .rvy{grid-area:y}
 .rvmk{top:25px;margin-top:0}
 .rvtop{grid-template-columns:auto minmax(0,1fr)}
 .rvnx{grid-column:1/-1;flex-direction:row;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:14px 0 0;border-left:0;border-top:2px dashed var(--line)}
}
@container (max-width:620px){
 .rvz{padding:18px 14px 20px}.rvkey,.rvb{padding-left:14px;padding-right:14px}
 .rvplan{grid-template-columns:minmax(0,1fr);gap:26px}
 .rvc:not(:last-child)::after{display:block;right:auto;left:50%;bottom:-25px;margin-left:-9px;transform:rotate(90deg)}
 .rvr{grid-template-columns:auto minmax(0,1fr);grid-template-areas:"ct t" "ct w" "ct y" "ct o";gap:10px 14px;padding:15px 4px 16px 18px}
 .rvr .rvo{justify-self:start;max-width:100%}
 .rvgc{grid-template-columns:minmax(0,1fr)}.rvgn{border-left:0;border-top:2px solid var(--ink)}
 .rvtop{grid-template-columns:minmax(0,1fr)}.rvpt{justify-self:start}
 .rvret{padding-left:16px}
}
/* the step page: the rule sign beside the yes it runs on; a hat for whoever does each smaller step */
#order .pane:not(.full) .spage{container-type:inline-size}
.osigns{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:14px 16px;align-items:start;margin:0 0 16px}
.osigns .orule{margin:0;max-width:none;align-items:stretch}
.oyes{display:flex;align-items:stretch;min-width:0;border:2px solid var(--ink);background:var(--panel);box-shadow:3px 3px 0 var(--ink)}
.oyes>b{flex:none;display:flex;align-items:center;padding:0 9px;background:#101316;color:#FBB401;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}
.reader .body .oyes ul{flex:1;list-style:none;margin:0;padding:0;display:block;min-width:0}
.oyes li{padding:8px 12px 9px}.oyes li+li{border-top:1px solid var(--line)}
.reader .body .oyes p{margin:5px 0 0;font-size:13px;line-height:1.4;color:var(--ink-2)}
.oyes.none{box-shadow:none;border-color:var(--line)}
.oyes.none>b{background:var(--panel-2);color:var(--ink-3)}
.reader .body .oyes.none p{align-self:center;margin:0;padding:8px 12px}
#order .osub{grid-template-columns:48px minmax(0,1fr) auto;gap:6px 12px;padding:12px 0}
#order .osub .sn{display:block;padding-top:2px}
.owho{padding-top:3px}
.owho .rw{color:var(--ink-3)}
.osy{margin-top:9px}
#order .osub.hasy{padding-left:10px;box-shadow:inset 4px 0 0 #FBB401;background:rgba(251,180,1,.07)}
#order[data-crew="mb"] .osub.mbskip .owho,#order[data-crew="mb"] .osub.mbskip .osy{opacity:.45}
@container (max-width:640px){.osigns{grid-template-columns:minmax(0,1fr)}
 #order .osub{grid-template-columns:44px minmax(0,1fr)}.owho{grid-column:2;padding-top:0}}
/* a short window: the desk grows with its sheet instead of fitting the screen, so the switches never squeeze the reader */
@media (min-width:1001px) and (max-height:860px){#order.js .wrap{height:auto}#order.js .desk{display:block}}
@media (min-width:1001px) and (max-width:1240px){#order.js .wrap{height:auto}#order.js .desk{display:block}}
/* four tabs need the full sheet width: under it they sit two by two, so no name is squeezed and nothing hides in a sideways scroller */
@media (max-width:1320px){#order .flow{display:none}}
@media (max-width:1240px){#order .tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 12px;padding:0 5px 5px 0}#order .tab.y{margin-left:0}#order .tab b{font-size:24px}}
/* four tabs on a phone sit two by two, all in view: nothing hides in a sideways scroller */
@media (max-width:640px){
 .rset{grid-template-columns:minmax(0,1fr);padding:12px 12px 11px}
 .rsw>span{flex-basis:100%;margin:0 0 7px}
 #order .tabs[role=tablist]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px;overflow:visible;padding:0 3px 3px 0;margin:16px 0 0;-webkit-mask-image:none;mask-image:none}
 #order .tabs[role=tablist]>*{max-width:none}
}
@media (max-width:900px){.rsw>span{flex-basis:100%;margin:0 0 7px}}
@media (prefers-reduced-motion:reduce){.rvc{transition:none}}
"""

# the first tab on the Order of works and the Logbook: the whole sheet on one page, before any detail
OVERVIEW_CSS = r"""
.pane.full{grid-template-columns:minmax(0,1fr)}
.spage.ovw{max-width:none}
.ovw .lead{max-width:760px}
@media (min-width:1001px) and (min-height:620px){[data-desk].js .wrap:has(.pane[data-role="overview"]:not([hidden])){height:auto}}
/* the overview grows to its full height, so the wheel scrolls the page, not a reader with nothing to scroll */
.pane[data-role="overview"] .reader{overscroll-behavior:auto}
.olane{margin:18px 0 0;padding:12px;border:2px solid var(--ink);background:var(--panel)}
.olane.loop{border-style:solid;border-left:8px solid var(--brand)}
.olh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:0 0 10px}
.olh b{font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.olh span{font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.otiles{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
@media (max-width:900px){.otiles{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}}
.otile{position:relative;display:grid;grid-template-columns:auto minmax(0,1fr);grid-template-rows:auto auto auto;align-items:center;gap:6px 8px;width:100%;height:100%;padding:10px;text-align:left;cursor:pointer;
 font:inherit;color:var(--ink);background:var(--ground);border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink);transition:transform .15s,box-shadow .15s,background .15s}
.otile:hover,.otile:focus-visible{background:var(--hivis);color:#101316;transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink)}
.otile:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.otile .sno{font:800 18px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.otile:hover .sno,.otile:focus-visible .sno{color:#101316}
.otile svg{justify-self:end;width:26px;height:26px;padding:2px;background:#F4F4EF;border:1.5px solid #101316}
.otile b{grid-column:1/-1;font:800 16px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.otile .ow{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:4px 10px;font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.otile:hover .ow,.otile:focus-visible .ow{color:#30363B}
.otile .ow>span{display:inline-flex;align-items:center;gap:5px}
.ywt{font:700 8.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.1em;text-transform:uppercase;padding:3px 5px 2px;background:#FBB401;color:#101316;border:1.5px solid #101316}
.otile .ywt{position:absolute;top:-9px;right:8px}
.ogrp{list-style:none;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;padding:16px 0 6px;border-bottom:1px solid var(--line)}
.ogrp b{font:800 15px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.04em;text-transform:uppercase;color:var(--brand)}
.ogrp span{font-size:13px;color:var(--ink-3)}
.ofiles{margin:6px 0 0!important;font:500 11px/1.5 "Martian Mono",ui-monospace,monospace!important;color:var(--ink-3)!important}
.ofiles code{font:inherit;background:none;padding:0;color:inherit}
.gt{text-decoration:underline dotted;text-decoration-thickness:1px;text-underline-offset:3px;cursor:help}
.olh b .gt{font:inherit;letter-spacing:inherit;text-transform:inherit;color:inherit;margin:0;padding:0;background:none;border:0}
.oloop ul{margin:0;padding-left:18px}.oloop li+li{margin-top:3px}
.oret{margin:10px 0 0;font:700 11px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.okey{display:flex;flex-wrap:wrap;align-items:center;gap:8px 22px;margin:16px 0 0}
.okey ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 16px}
.okey li,.okey p{display:inline-flex;align-items:center;gap:7px;margin:0;font-size:12.5px;color:var(--ink-2)}
.okey .ykey{width:9px;height:9px;background:#FBB401;border:1.5px solid #101316;transform:rotate(45deg)}
.ovw .omore{margin:12px 0 0}
.ovw .memmap{margin-top:14px}
@media (max-width:640px){.otiles{grid-template-columns:minmax(0,1fr)}.otile{grid-template-columns:auto auto minmax(0,1fr);grid-template-rows:auto auto}.otile svg{grid-row:1;grid-column:2;justify-self:start}.otile b{grid-column:3;grid-row:1}.otile .ow{grid-column:1/-1}}
"""


COPY_JS = '<script>(function(){var tip;function say(t){if(!tip){tip=document.createElement("div");tip.className="cptip";tip.setAttribute("role","status");document.body.appendChild(tip)}tip.textContent="Copied: "+t;tip.classList.add("on");clearTimeout(say.t);say.t=setTimeout(function(){tip.classList.remove("on")},1400)}function copy(t){if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(t);var a=document.createElement("textarea");a.value=t;a.style.position="fixed";a.style.opacity="0";document.body.appendChild(a);a.select();try{document.execCommand("copy")}catch(e){}a.remove();return Promise.resolve()}function go(el){var t=el.getAttribute("data-copy");Promise.resolve(copy(t)).then(function(){say(t);el.classList.add("copied");setTimeout(function(){el.classList.remove("copied")},900)},function(){say(t)})}document.addEventListener("click",function(e){var el=e.target.closest("[data-copy]");if(el)go(el)});document.addEventListener("keydown",function(e){var el=e.target.closest&&e.target.closest("[data-copy]");if(el&&(e.key==="Enter"||e.key===" ")){e.preventDefault();go(el)}})})()</script>'

WELCOME_JS = '<script>(function(){var K="to-welcome";var force=/[?&]welcome(=|&|$)/.test(location.search);try{if(!force&&localStorage.getItem(K))return}catch(e){if(!force)return}if(!force&&/(about|start)\\.html$/.test(location.pathname))return;\nvar home=document.querySelector(".brand"),base=home?home.getAttribute("href").replace(/index\\.html$/,""):"";\nvar w=document.createElement("aside");w.className="welcome";w.setAttribute("role","complementary");w.setAttribute("aria-label","Welcome");\nw.innerHTML=\'<img class="wbadge" src="\'+base+\'assets/brand/kai-badge-160.png" alt="" width="96" height="96"><div class="wbub"><button type="button" class="wx" aria-label="Close">&times;</button>\'\n +\'<p><b>Yo, what\\u2019s up.</b> <span class="wlong">Glad something sparked your interest enough to pop in. I\\u2019m Kai: three years building AI coding systems, and Topping Out is the latest. New here? Start with the two-minute page.</span><span class="wshort">I\\u2019m Kai, I built this. New here? Start below.</span></p>\'\n +\'<div class="wact"><a class="wgo" href="\'+base+\'start.html">New here? Start here &rarr;</a><a href="\'+base+\'about.html">Who\\u2019s Kai? &rarr;</a></div></div>\';\nfunction shut(){try{localStorage.setItem(K,"1")}catch(e){}w.classList.remove("on");setTimeout(function(){w.remove()},300)}\nw.querySelector(".wx").addEventListener("click",shut);[].forEach.call(w.querySelectorAll("a"),function(a){a.addEventListener("click",function(){try{localStorage.setItem(K,"1")}catch(e){}})});\ndocument.addEventListener("keydown",function(e){if(e.key==="Escape"&&document.body.contains(w))shut()});\nfunction show(){var bar=[].filter.call(document.querySelectorAll(".strip"),function(b){var r=b.getBoundingClientRect();return r.top<innerHeight&&r.bottom>innerHeight-4})[0];if(bar)w.style.bottom=(innerHeight-bar.getBoundingClientRect().top+14)+"px";document.body.appendChild(w);requestAnimationFrame(function(){requestAnimationFrame(function(){w.classList.add("on")})})}\nvar oj=document.getElementById("oj"),phone=matchMedia("(max-width:560px)").matches;if(force){setTimeout(show,1100)}else if(!oj&&phone&&(document.querySelector("iframe.frame")||document.documentElement.scrollHeight<=innerHeight*1.6)){setTimeout(show,1100)}else if(!oj&&phone){var sd=false,sc=function(){if(!sd&&scrollY>innerHeight*.6){sd=true;removeEventListener("scroll",sc);setTimeout(show,400)}};addEventListener("scroll",sc,{passive:true})}else if(!oj){setTimeout(show,1100)}else{var done=false,chk=function(){if(!done&&oj.getBoundingClientRect().bottom<0){done=true;removeEventListener("scroll",chk);setTimeout(show,500)}};addEventListener("scroll",chk,{passive:true})}})()</script>'

FLIP_JS = '<script>(function(){document.addEventListener("keydown",function(e){if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;var t=e.target;if(t&&(t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)))return;var a=document.querySelector(\'.flip a[data-key="\'+e.key+\'"]\');if(a){e.preventDefault();location.href=a.href}})})()</script>'

# Your repo (sheet 05) only. The switches, the key, the hard hats, the yes marks, the zones and the rail are the Order of
# works' (ROUTE_CSS) as Who does what binds them to #roles (CREWS_CSS); the rules below add this sheet's schedule of rows
REPO_SHEET_CSS = r"""
.rp .vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
#roles.rp .rhead2 .lede{max-width:62ch}
.rhead2 .never{grid-column:2;display:flex;align-items:stretch;margin:12px 0 0;max-width:780px;background:#F4F4EF;color:#101316;border:2px solid #101316;box-shadow:4px 4px 0 #C42B1C;font-size:13.5px;line-height:1.45}
.rhead2 .never i{flex:none;width:42px;display:grid;place-items:center;background:#C42B1C;border-right:2px solid #101316}
.rhead2 .never i::before{content:"";width:22px;height:22px;border-radius:50%;border:4px solid #fff;background:linear-gradient(45deg,transparent 43%,#fff 43% 57%,transparent 57%)}
.rhead2 .never b{flex:none;display:flex;align-items:center;padding:0 10px;font:800 16px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.04em;text-transform:uppercase;color:#C42B1C;white-space:nowrap}
.rhead2 .never span{flex:1;padding:8px 12px 8px 0}
.rhead2 .never code{font:600 .88em "Martian Mono",ui-monospace,monospace;background:#FBB401;padding:0 4px;color:#101316}
.rhead2 .never button{flex:none;padding:0 12px;border:0;border-left:2px solid #101316;background:#101316;color:#FBB401;cursor:pointer;font:700 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.rhead2 .never button:hover{background:#FBB401;color:#101316}
.rhead2 .never button:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
@media (max-width:1000px){.rhead2 .never{grid-column:1}}
@media (max-width:560px){.rhead2 .never{flex-wrap:wrap}.rhead2 .never span{flex:1 1 0;min-width:0}.rhead2 .never b{padding:0 8px;font-size:14px}
 .rhead2 .never button{flex:1 1 100%;padding:9px 12px;border-left:0;border-top:2px solid #101316;text-align:left}}
#roles.rp .tabs .tab{flex:0 1 auto;padding-right:16px}
#roles.rp .pane.full .reader{padding:0}
@media (max-width:640px){#roles.rp .tabs[role=tablist]{grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:8px}
 #roles.rp .tabs .tab{padding:9px 8px;justify-content:center;text-align:center}#roles.rp .tab svg.si{display:none}#roles.rp .tab b{font-size:17px;white-space:normal;line-height:1}}
/* the Show switch: what is written when */
.rshow .rsw button i{font-style:normal;margin-left:6px;opacity:.6}
#roles .rshow p{display:none}
#roles[data-show="all"] .rshow p.s-all,#roles[data-show="setup"] .rshow p.s-setup,#roles[data-show="head"] .rshow p.s-head,#roles[data-show="job"] .rshow p.s-job{display:block}
#roles[data-show="setup"] .rpr:not(.ph-setup),#roles[data-show="head"] .rpr:not(.ph-head),#roles[data-show="job"] .rpr:not(.ph-job){display:none}
#roles[data-show="setup"] .rpb:not(.ph-setup):not(:has(.rpr.ph-setup)),#roles[data-show="head"] .rpb:not(.ph-head):not(:has(.rpr.ph-head)),#roles[data-show="job"] .rpb:not(.ph-job):not(:has(.rpr.ph-job)){opacity:.3;box-shadow:none}
#roles[data-show="setup"] .rpb:not(.ph-setup):not(:has(.rpr.ph-setup)) .rpcols,#roles[data-show="head"] .rpb:not(.ph-head):not(:has(.rpr.ph-head)) .rpcols,#roles[data-show="job"] .rpb:not(.ph-job):not(:has(.rpr.ph-job)) .rpcols{display:none}
.rpkey li{gap:8px}
/* a place: its header, then one row a folder or file */
.rpv .rvz{padding-bottom:30px}
.rpg2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 28px;align-items:start}
.rpb{min-width:0;border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink);container-type:inline-size}
.rpb:focus{outline:3px solid var(--focus);outline-offset:3px}
.rpbh{display:flex;align-items:center;gap:12px;padding:11px 14px;background:var(--panel-2)}
.rpbh .rpbi{flex:none;width:40px;height:40px;padding:5px;background:#F4F4EF;border:2px solid #101316}
.rpbh>div{flex:1;min-width:0}
.rpbh h5{margin:0;font:700 17px/1.2 "Martian Mono",ui-monospace,monospace;color:var(--ink);overflow-wrap:anywhere}
.rpbh p{margin:3px 0 0;font-size:13px;line-height:1.45;color:var(--ink-2)}
.rpbh p code,.rpd code,.rjf p code{font:500 .86em "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:0 3px;color:var(--ink)}
.rpcols,.rpr{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,1.3fr) minmax(0,.98fr) 100px;gap:5px 18px}
.rpcols{padding:7px 14px 6px;border-top:2px solid var(--ink);font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.rpl{list-style:none;margin:0;padding:0}
.rpr{align-items:start;padding:9px 14px;border-top:1px solid var(--line)}
.rpr:hover{background:var(--panel)}
.rpr:focus{outline:3px solid var(--focus);outline-offset:-3px}
.rpr.hit,.rjr.hit,.rpb.hit>.rpbh{animation:rphit 1.6s ease-out}
@keyframes rphit{0%,35%{background-color:rgba(251,180,1,.42)}100%{background-color:transparent}}
.rpn{display:flex;align-items:flex-start;gap:8px;min-width:0;padding-left:calc(var(--d,0) * 20px)}
.rpn .ico{flex:none;width:17px;height:17px;margin-top:1px}
.rpr:not(.d0) .rpn{position:relative}
.rpr:not(.d0) .rpn::before{content:"";position:absolute;left:calc(var(--d) * 20px - 13px);top:-9px;width:9px;height:19px;border-left:1.5px solid var(--ink-3);border-bottom:1.5px solid var(--ink-3)}
.rpnm{min-width:0}
.rv .rpnm code,.rv .rjn code,.rv .rjtop code{display:block;padding:0!important;background:none;font:600 12.5px/1.45 "Martian Mono",ui-monospace,monospace;color:var(--ink);white-space:normal;overflow-wrap:anywhere}
.rpnm span,.rjn span{display:block;font-size:13.5px;line-height:1.45;font-weight:600;color:var(--ink)}
.rpnm small,.rjn small{display:block;margin-top:2px;font-size:11.5px;line-height:1.35;color:var(--ink-3)}
.rpd{min-width:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.rpw{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;min-width:0}
.rpw .c-fb,.rpw .c-mb{display:contents}
.rpk{font:600 11.5px/1.2 "Martian Mono",ui-monospace,monospace;color:var(--ink);text-decoration:underline;text-decoration-color:var(--brand);text-decoration-thickness:2px;text-underline-offset:3px}
.rpk:hover{background:#FBB401;color:#101316}
.rpi{display:inline-flex;align-items:center;gap:5px;padding:2px 6px 2px 3px;border:1.5px solid var(--ink);background:var(--panel);font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.rpi svg{width:15px;height:15px;flex:none}
.rpi i{font-style:normal;font-weight:500;letter-spacing:.02em;text-transform:none;color:var(--ink-3)}
.rpwn{font-size:12.5px;line-height:1.35;color:var(--ink-3)}
.rpx{position:relative;padding-left:17px;font-size:12.5px;line-height:1.35;color:var(--ink-2)}
.rpx::before{content:"";position:absolute;left:1px;top:.55em;width:11px;height:3px;background:#E0442F}
.rpq{display:flex;flex-wrap:wrap;align-items:center;gap:5px;min-width:0}
.rps{min-width:29px;padding:3px 4px 2px;border:2px solid #101316;background:#FBB401;color:#101316;cursor:pointer;font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;text-align:center}
button.rps:hover{background:#101316;color:#FBB401;border-color:#FBB401}
button.rps:focus-visible,.rjn button:focus-visible,.rjnext button:focus-visible,.rjtop button:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.rps.as{display:inline-block;cursor:default}
.rpsu{padding:4px 6px 3px;border:1.5px dashed var(--ink-3);font:700 9px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-2)}
.rpr.rpprod{background:rgba(224,68,47,.07)}
#roles[data-crew="mb"] .rpr.fbo .rpnm,#roles[data-crew="mb"] .rpr.fbo .rpd,#roles[data-crew="mb"] .rjf.fbo .rjn,#roles[data-crew="mb"] .rjf.fbo>p{opacity:.5;text-decoration:line-through}
@container (max-width:980px){.rpg2{grid-template-columns:minmax(0,1fr)}}
@container (max-width:780px){
 .rpcols{display:none}
 .rpl{border-top:2px solid var(--ink)}.rpl>.rpr:first-child{border-top:0}
 .rpr{grid-template-columns:minmax(0,1.1fr) minmax(0,1.25fr) 92px;grid-template-areas:"n d q" "n w q"}
 .rpn{grid-area:n}.rpd{grid-area:d}.rpw{grid-area:w}.rpq{grid-area:q;justify-content:flex-end;max-width:96px}
}
@container (max-width:540px){
 .rpr{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"n q" "d d" "w w";padding:10px 12px}
 .rpd,.rpw{padding-left:calc(var(--d,0) * 20px + 25px)}
 .rpbh{padding:10px 12px}.rpbh h5{font-size:15px}
}
@container (max-width:620px){.rpv .rvz{padding:18px 14px 24px}.rpb{box-shadow:4px 4px 0 var(--ink)}}
/* Follow a job: the rail, a step a row, the files it writes */
.rjcols,.rjr{display:grid;grid-template-columns:46px 172px minmax(0,1fr);gap:8px 18px}
.rjcols>div,.rjf{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr) 178px;gap:5px 18px}
.rjcols{margin:0 0 0 8px;padding:0 12px 8px 22px;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.rjcols>span:first-child{grid-column:1/3}
.rjr{position:relative;align-items:start;padding:16px 12px 16px 22px;border-bottom:1px solid var(--line);background-image:linear-gradient(var(--line-2) 1px,transparent 1px),linear-gradient(90deg,var(--line-2) 1px,transparent 1px);background-size:24px 24px}
.rjr:focus{outline:3px solid var(--focus);outline-offset:-3px}
.rjr .rvmk{top:27px;margin-top:0}
.rjr .rvct{flex-direction:column;align-items:flex-start;gap:6px}
.rjt{min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:9px}
.rjt h5{margin:0}
.rjt h5 a{font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink);text-decoration:none}
.rjt h5 a:hover{text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:3px;text-underline-offset:3px}
.rjt h5 a:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
.rjsk{display:flex;flex-wrap:wrap;gap:4px 10px}
.rjb{min-width:0}
.rjfs{list-style:none;margin:0;padding:0;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 var(--ink)}
.rjf{align-items:start;padding:9px 12px}
.rjf+.rjf{border-top:1px solid var(--line)}
.rjn{min-width:0}
.rjn button,.rjtop button{display:block;max-width:100%;padding:0;border:0;background:none;text-align:left;cursor:pointer;color:var(--ink)}
.rjn button code,.rjn button span,.rjtop button code{text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px;text-underline-offset:3px}
.rjn button:hover code,.rjn button:hover span,.rjtop button:hover code{background:#FBB401;color:#101316}
.rjn small{font:500 10.5px/1.4 "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere}
.rjf>p{margin:0;min-width:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.rjl{margin:10px 0 0;padding-left:12px;border-left:3px solid var(--line);font-size:13px;line-height:1.5;color:var(--ink-2);max-width:78ch}
.rjb>.rjl:first-child{margin-top:4px}
.rjnone .rjl{border-left-color:#E0442F}
.rjnext{display:flex;flex-wrap:wrap;align-items:center;gap:4px 9px;margin:0 0 0 8px;padding:13px 12px 0 22px;border-left:3px dashed var(--ink);font:700 11px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.rjnext span{color:var(--brand);font-size:17px;line-height:1}
.rjnext button{padding:0;border:0;background:none;font:inherit;letter-spacing:inherit;text-transform:inherit;color:inherit;cursor:pointer;text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px;text-underline-offset:3px}
.rjtop{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.rjtop li{min-width:0;padding:11px 13px 12px;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 var(--ink)}
.rv .rjtop code{font-weight:700;font-size:13px}
.rjtop span{display:block;margin-top:5px;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
@container (max-width:980px){
 .rjcols{display:none}
 .rjr{grid-template-columns:46px minmax(0,1fr);padding-right:10px}
 .rjt{flex-direction:row;flex-wrap:wrap;align-items:center;gap:8px 16px}
 .rjt .rvy{flex-direction:row;flex-wrap:wrap}
 .rjb{grid-column:1/-1}
 .rjf{grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)}
 .rjf .rpw{grid-column:1/-1}
}
@container (max-width:620px){
 .rjf{grid-template-columns:minmax(0,1fr)}
 .rjr{padding:14px 2px 16px 16px}
 .rjfs{box-shadow:3px 3px 0 var(--ink)}
 .rjtop{grid-template-columns:minmax(0,1fr)}
 .rjnext{padding-left:16px}
}
/* Not in here */
.rv .rvz.rnz0{border-top:0}
.rnsigns{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px 22px}
.rnsigns li{display:flex;min-width:0;border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink)}
.rnsg{flex:none;width:46px;display:flex;justify-content:center;padding-top:13px;background:#C42B1C;border-right:2px solid var(--ink)}
.rnsg svg{width:26px;height:26px}
.rnsigns li>div{min-width:0;padding:11px 13px 12px}
.rv .rnsigns h5,.rv .rnrepos h5{margin:0;font:800 21px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink)}
.rnsigns p{margin:6px 0 8px;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.rnsigns small{font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.rnsigns small::before{content:"SOURCE  ";letter-spacing:.14em}
.rnrepos{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);gap:22px 34px}
.rnrepos article{min-width:0;display:flex;flex-direction:column;gap:10px}
.rnrepos p{margin:0;font-size:13.5px;line-height:1.5;color:var(--ink-2);max-width:60ch}
.rnpair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.rnbox{min-width:0;display:flex;flex-direction:column;gap:8px;padding:10px;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 var(--ink)}
.rnbox b{font:700 12px/1.2 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.rnprod{padding:13px 10px;border:2px dashed var(--ink-3);text-align:center;font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-2);
 background:repeating-linear-gradient(135deg,transparent 0 9px,var(--line) 9px 10px)}
.rnrec{display:flex;flex-wrap:wrap;gap:6px;padding:9px;background:#FBB401;border:2px solid #101316}
#roles .reader .rnrec code{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;padding:4px 6px 3px!important;background:#101316;color:#FBB401}
.rnleft{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 10px}
.rnleft li{position:relative;padding:6px 10px 5px 26px;border:1.5px dashed var(--ink-3);font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.rnleft li::before{content:"";position:absolute;left:8px;top:50%;margin-top:-1.5px;width:11px;height:3px;background:#E0442F}
@container (max-width:980px){.rnsigns{grid-template-columns:repeat(2,minmax(0,1fr))}.rnrepos{grid-template-columns:minmax(0,1fr)}}
@container (max-width:620px){.rnsigns{grid-template-columns:minmax(0,1fr)}.rnpair{grid-template-columns:minmax(0,1fr)}}
"""

# Your repo's own jumps: a step chip opens Follow a job at that step; a file there opens Folders at its row
REPO_JS = """<script>(function(){var o=document.getElementById("roles");if(!o||!o.classList.contains("rp"))return;
function tab(id){var t=document.getElementById(id);if(t&&t.getAttribute("aria-selected")!=="true")t.click()}
function land(el){if(!el)return;el.classList.remove("hit");void el.offsetWidth;el.classList.add("hit");el.scrollIntoView({block:"center"});try{el.focus({preventScroll:true})}catch(x){}}
o.addEventListener("click",function(e){if(!e.target.closest)return;var b=e.target.closest("[data-step],[data-row]");if(!b)return;
if(b.hasAttribute("data-step")){tab("follow");land(document.getElementById("s"+b.getAttribute("data-step")))}
else{tab("folders");var a=o.querySelector('[data-set="show"][data-v="all"]');if(a&&a.getAttribute("aria-pressed")!=="true")a.click();land(document.getElementById(b.getAttribute("data-row")))}})})();</script>"""

# The Logbook sheet only. Its zones, hats, step chips, schedules and OUT dockets are the Order of works' and Your repo's
# (ROUTE_CSS, CREWS_CSS, REPO_SHEET_CSS, loaded before this); the rules below add the sheet's own parts.
LOGBOOK_SHEET_CSS = r"""
.lgk .vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
#roles.lgk .rhead2 .lede{max-width:60ch}
#roles.lgk .pane.full .reader{padding:0}
#roles.lgk .tabs .tab{flex:1 1 auto}
@media (max-width:640px){#roles.lgk .tabs[role=tablist]>.tab:first-child{grid-column:1/-1}}
/* the three rules: one row of plates beside the title on a wide sheet */
.lgk .rhead2 .rules3{max-width:none;flex-direction:row;flex-wrap:wrap;gap:8px 10px}
.lgk .rhead2 .rules3 li{flex:0 1 auto}
.lgk .rhead2 .rules3 li span{font-size:14px;min-height:30px}
.lgk .rhead2 .rules3 li b{padding:0 6px;margin-right:8px}
.lgk .rhead2 .rules3 code{background:#101316;color:#FBB401;padding:1px 5px;margin:0 0 0 4px;font-size:.78em;text-transform:none}
.lgk a.rps{display:inline-block;text-decoration:none}
.lgk a.rps:hover{background:#101316;color:#FBB401;border-color:#FBB401}
.lgk a.rps:focus-visible,.lgk .rpk:focus-visible,.lgk .lgn button:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.lgk .rpq{align-items:center}
.lgk .rpq .rpwn{font-size:12px}
.lgk .lgword{display:flex;align-items:flex-start;gap:8px;margin:0;font-size:13px;line-height:1.45;color:var(--ink-2)}
.lgk .lgword .ry{flex:none;margin-top:2px}
.lgk .lgp code,.lgk .lgword code,.lgk .rvz>.lead code,.lgk .lgup code,.lgk .rjl code{font:500 .86em "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:0 3px;color:var(--ink)}
.lgk .rvz>.lead{margin:-8px 0 18px;max-width:86ch;font-size:15px;line-height:1.55;color:var(--ink-2)}
.lgk .rvz.z0{border-top:0}
.lgk .rset{grid-template-columns:minmax(0,1fr) minmax(0,1.15fr)}
.lgk .ropt>.rsw.plain>span{margin:0;padding:11px 0 10px}
/* the whole picture: one job to the next, in three cards */
.lgk .rvplan{grid-template-columns:repeat(3,minmax(0,1fr))}
.lgk .rvc .rvct{flex-wrap:wrap}
.lgk .rvc .rvct .rpq{margin-left:auto}
.lgk .rvc .rvsk a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--brand);text-decoration-thickness:2px;text-underline-offset:3px}
.lgk .rvc .rvsk a:hover{background:#FBB401;color:#101316}
.lgk .rvc .rvsk a:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.lgk .rvc .rvwho{padding-top:12px}
.lgk .lgret{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;margin:18px 0 0;font:700 11px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.lgk .lgret span{color:var(--brand);font-size:17px;line-height:1}
.lgk .ovw .memmap{margin-top:0}
/* in numbers */
.lgn{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:16px}
.lgn li{min-width:0;display:flex;flex-direction:column;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 var(--ink)}
.lgn b{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 6px;padding:9px 12px 5px;background:#FBB401;color:#101316;border-bottom:2px solid #101316;font:800 38px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;letter-spacing:.01em}
.lgn b small{font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.lgn span{flex:1;padding:9px 12px 4px;font-size:13.5px;line-height:1.4;color:var(--ink-2)}
.lgn button{align-self:flex-start;margin:2px 12px 10px;padding:0;border:0;background:none;cursor:pointer;font:700 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px;text-underline-offset:3px}
/* the cards: three specimens */
.lgcs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}
.lgc{min-width:0;display:flex;flex-direction:column;border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink)}
.lgc>header{display:flex;align-items:center;gap:11px;padding:10px 12px;border-bottom:2px solid #101316;background:var(--kc);color:#101316}
.lgc.k-insight{--kc:#FBB401}.lgc.k-method{--kc:#9CC6F5}.lgc.k-build{--kc:#9AD7AE}
.lgc .lgl{flex:none;width:38px;height:38px;display:grid;place-items:center;background:#101316;color:var(--kc);font:800 27px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.lgc header h5{margin:0;font:800 27px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.02em;text-transform:uppercase;color:#101316}
.lgc header small{display:block;margin-top:2px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#101316}
.lgc .lgw{margin:12px 14px 0;font-size:15px;line-height:1.45;color:var(--ink)}
.lgc .lge{margin:8px 14px 0;padding-left:10px;border-left:3px solid var(--kc);font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.lgc .lgpath{margin:10px 14px 0;font:600 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--ink-2);overflow-wrap:anywhere}
.lgc h6{margin:14px 14px 0;padding-top:10px;border-top:1px dashed var(--line);font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.lgc ol{list-style:none;margin:8px 14px 14px;padding:0;display:flex;flex-direction:column;gap:7px;counter-reset:s}
.lgc ol li{position:relative;padding-left:26px;counter-increment:s;font-size:13px;line-height:1.4;color:var(--ink-2)}
.lgc ol li::before{content:counter(s);position:absolute;left:0;top:1px;width:18px;height:18px;display:grid;place-items:center;border:1.5px solid var(--ink);font:700 10px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.lgc ol b{display:block;font-size:13.5px;color:var(--ink)}
.lgc footer{margin-top:auto;display:flex;align-items:stretch;border-top:2px solid var(--ink);background:var(--panel-2)}
.lgc footer b{flex:none;display:flex;align-items:center;padding:0 10px;background:#101316;color:#FBB401;font:700 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em}
.lgc footer span{padding:8px 11px 9px;font-size:13px;line-height:1.4;color:var(--ink-2)}
.lgro{display:flex;margin:24px 0 0;border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink)}
.lgro .rnsg{padding-top:0;align-items:center}
.lgro>div{min-width:0;padding:11px 14px 12px;display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1fr) minmax(0,1fr);gap:8px 26px;align-items:start;flex:1}
.lgro h5{margin:0;font:800 23px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.lgro h5 small{display:block;margin-top:5px;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;color:var(--ink-3)}
.lgro p{margin:0;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.lgro p b{display:block;margin-bottom:2px;font:700 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
/* an example card on paper, and the check beside it */
.lg2{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:26px 30px;align-items:start}
.lgx{min-width:0;background:#FFFDF6;color:#101316;border:2px solid #101316;box-shadow:5px 5px 0 var(--ink)}
.lgx .xh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;padding:9px 14px 8px;background:#FBB401;border-bottom:2px solid #101316}
.lgx .xh b{font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.04em}
.lgx .xh span{font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere;min-width:0}
.lgx .xf{display:flex;flex-wrap:wrap;gap:3px 16px;padding:8px 14px;border-bottom:1px dashed #9A9A8E;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:#3A4044}
.lgx .xf b{color:#101316}
.lgx dl{margin:0;padding:4px 14px 10px;display:grid;grid-template-columns:128px minmax(0,1fr);gap:0 14px}
.lgx dt,.lgx dd{margin:0;padding:8px 0;border-top:1px solid #E2DFD2;font-size:13.5px;line-height:1.45}
.lgx dt:first-of-type,.lgx dt:first-of-type+dd{border-top:0}
.lgx dt{font-weight:700;color:#101316}.lgx dd{color:#33393D}
.lgk .lgx code{font:500 .86em "Martian Mono",ui-monospace,monospace;padding:0 3px;background:#F1E6BE;color:#101316}
.lgx .xn{margin:0;padding:7px 14px 8px;border-top:2px solid #101316;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#454C50}
.lgchk{min-width:0;border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink)}
.lgchk>h5{margin:0;padding:10px 14px;background:var(--panel-2);border-bottom:2px solid var(--ink);font:700 15px/1.2 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.lgchk>h5 small{display:block;margin-top:3px;font:400 13px/1.4 "Public Sans",system-ui,sans-serif;color:var(--ink-2)}
.lgsc{list-style:none;margin:0;padding:0}
.lgsc li{display:grid;grid-template-columns:64px minmax(0,1fr);gap:0 12px;align-items:center;padding:7px 14px;border-top:1px solid var(--line);font-size:13.5px;line-height:1.4;color:var(--ink-2)}
.lgsc li:first-child{border-top:0}
.lgsc b{font:800 22px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--ink)}
.lgsc .tot{background:#FBB401;color:#101316;border-top:2px solid #101316}
.lgsc .tot b{color:#101316}
.lgchk .lgword{padding:11px 14px 12px;border-top:2px solid var(--ink)}
.lgchk .lgword+.lgword{border-top:1px solid var(--line)}
/* a schedule row with its own columns: the fields, the tools */
.lgf .rpcols,.lgf .rpr{grid-template-columns:150px minmax(0,1.6fr) minmax(0,.9fr) 150px}
.lgt .rpcols,.lgt .rpr{grid-template-columns:168px minmax(0,1.1fr) minmax(0,1.15fr) minmax(0,1.15fr) 118px}
.lgt .rpd b,.lgf .rpd b{display:none}
.lgt .rpd.no{color:var(--ink-3)}
.lgt .rpn,.lgf .rpn{flex-direction:column;gap:5px}
.lgk .rpn .rpk{font-size:13px;font-weight:700}
.lgk .rpn .lgfn{font:700 13px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.lgk .rpn .ry{font-size:8.5px}
.lgk .rpbh h5 small{margin-left:10px;font:500 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.lgk .rpb+.rpb{margin-top:22px}
@container (max-width:900px){
 .lgt .rpcols{display:none}
 .lgt .rpl{border-top:2px solid var(--ink)}.lgt .rpl>.rpr:first-child{border-top:0}
 .lgt .rpr{grid-template-columns:150px minmax(0,1fr) 96px;grid-template-areas:"n d q" "n a q" "n h q";gap:6px 16px}
 .lgt .rpn{grid-area:n}.lgt .rpd{grid-area:d}.lgt .rpd.a{grid-area:a}.lgt .rpd.h{grid-area:h}.lgt .rpq{grid-area:q;justify-content:flex-end}
 .lgt .rpd b{display:block;font:700 9px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
 .lgt .rpd.no{display:none}
}
@container (max-width:780px){
 .lgf .rpr{grid-template-columns:128px minmax(0,1fr) 100px;grid-template-areas:"n d q" "n w q"}
}
@container (max-width:540px){
 .lgt .rpr,.lgf .rpr{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"n q" "d d" "a a" "h h" "w w";padding:10px 12px}
 .lgt .rpd,.lgf .rpd,.lgf .rpw{padding-left:0}
 .lgt .rpn{flex-direction:row;flex-wrap:wrap;align-items:center;gap:6px 10px}
 .lgt .rpq,.lgf .rpq{max-width:150px}
}
/* their life: the rail */
.lgk .rjr{grid-template-columns:46px 190px minmax(0,1fr)}
.lgk .rjcols{grid-template-columns:46px 190px minmax(0,1fr)}
.lgk .rjt h5{font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink)}
.lgk .rjb>p.lgp{margin:0 0 12px;font-size:14.5px;line-height:1.55;color:var(--ink);max-width:84ch}
.lgk .rjb .lgword{margin:12px 0 0;max-width:84ch}
.lgk .rjb .rjl{max-width:84ch}
.lgk .rjn code,.lgk .rjn span{overflow-wrap:anywhere}
.lgk .rvl+.rvnote{margin-left:8px}
@container (max-width:980px){.lgk .rjr{grid-template-columns:46px minmax(0,1fr)}}
/* the files */
.lgin{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 26px}
.lgin .rnbox{gap:0;padding:0}
.lgin .rnbox>b{padding:10px 12px;background:var(--panel-2);border-bottom:2px solid var(--ink);font-size:14px}
.lgin .rnbox>b small{display:block;margin-top:4px;font:400 13px/1.4 "Public Sans",system-ui,sans-serif;color:var(--ink-2)}
.lgin ul{list-style:none;margin:0;padding:0}
.lgin li{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.4fr);gap:4px 14px;padding:8px 12px;border-top:1px solid var(--line);font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.lgin li:first-child{border-top:0}
.lgin li i{font:600 12px/1.45 "Martian Mono",ui-monospace,monospace;font-style:normal;color:var(--ink);overflow-wrap:anywhere}
.lgup{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));border:2px solid var(--ink);background:var(--ground);box-shadow:5px 5px 0 var(--ink)}
.lgup>div{min-width:0;padding:14px 16px 16px}
.lgup>div+div{border-left:2px solid var(--ink);background:rgba(224,68,47,.07)}
.lgup h5{display:flex;align-items:center;gap:8px;margin:0 0 10px;font:700 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.lgup ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px}
.lgup li{position:relative;padding-left:20px;font-size:14px;line-height:1.45;color:var(--ink)}
.lgup div:first-child li::before{content:"";position:absolute;left:1px;top:.42em;width:9px;height:9px;background:#FBB401;border:1.5px solid #101316}
.lgup div+div li::before{content:"";position:absolute;left:1px;top:.62em;width:11px;height:3px;background:#E0442F}
.lgk .lgraph{margin:0;padding:0;border:0}
.lgk .lgtypes{list-style:none;margin:0 0 14px;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.lgk .lgtypes li{padding:5px 8px 4px;border:2px solid var(--ink);background:var(--ground);font:700 11px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.lgk .lgscr{overflow-x:auto}
@container (max-width:760px){.lgk .lgraph{display:none}}
.lgk .rjt .rpq{max-width:none;justify-content:flex-start}
@container (max-width:940px){.lgn{grid-template-columns:repeat(3,minmax(0,1fr))}}
@container (max-width:980px){
 .lgcs{grid-template-columns:minmax(0,1fr)}.lg2{grid-template-columns:minmax(0,1fr)}
 .lgc ol{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px 22px}
 .lgk .rvplan{grid-template-columns:minmax(0,1fr);gap:26px}
 .lgk .rvc:not(:last-child)::after{display:block;right:auto;left:50%;bottom:-25px;margin-left:-9px;transform:rotate(90deg)}
 .lgro>div{grid-template-columns:minmax(0,1fr)}
 .lgin,.lgup{grid-template-columns:minmax(0,1fr)}.lgup>div+div{border-left:0;border-top:2px solid var(--ink)}
}
@container (max-width:620px){
 .lgc ol{grid-template-columns:minmax(0,1fr)}
 .lgn{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.lgn b{font-size:32px}
 .lgx dl{grid-template-columns:minmax(0,1fr)}.lgx dd{border-top:0;padding-top:0}.lgx dt{padding-bottom:2px}.lgx dt:first-of-type+dd{border-top:0}
 .lgin li{grid-template-columns:minmax(0,1fr)}
 .lgk .rset{grid-template-columns:minmax(0,1fr)}
}
@media (max-width:1000px){.lgk .rset{grid-template-columns:minmax(0,1fr)}}
"""

LOGBOOK_DESK_CSS = r"""
.press{grid-column:1/-1;list-style:none;margin:16px 0 0;padding:16px 0 0;border-top:1px dashed var(--line);display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:14px;counter-reset:none}
.press li{position:relative;border:2px solid var(--ink);background:var(--panel);padding:12px 12px 14px;display:flex;flex-direction:column;gap:6px}
.press li+li::before{content:"";position:absolute;left:-14px;top:22px;width:14px;height:2px;background:var(--ink)}
.press .pn{align-self:flex-start;font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;background:#FBB401;color:#101316;padding:3px 6px 2px}
.press li:last-child .pn{background:#3FAE6A}
.press b{font:800 18px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.press .pt{font-size:12.5px;line-height:1.45;color:var(--ink-2)}
@media (max-width:1100px){.press{grid-template-columns:repeat(3,minmax(0,1fr))}.press li:nth-child(4)::before{display:none}}
@media (max-width:640px){.press{grid-template-columns:minmax(0,1fr)}.press li+li::before{left:22px;top:-14px;width:2px;height:14px}.press li:nth-child(4)::before{display:block}}
.lgraph{grid-column:1/-1;margin:16px 0 0;padding-top:14px;border-top:1px dashed var(--line);color:var(--ink-2)}
.lgraph .lgh{display:flex;flex-wrap:wrap;gap:6px 26px;margin-bottom:10px;font-size:13.5px}
.lgraph .lgh code,.lgraph figcaption code{font-size:12px}
.lgraph svg{display:block;width:100%;height:auto}
.lgraph .gcl{fill:none;stroke:var(--ink-3);stroke-width:1.4;stroke-dasharray:5 5}
.lgraph .gcn{font:600 11px/1 "Martian Mono",ui-monospace,monospace;fill:var(--ink-3);letter-spacing:.06em}
.lgraph .gc rect{fill:#F4F4EF;stroke:#101316;stroke-width:2}.lgraph .gnew>rect:first-child{fill:#FBB401}
.lgraph .gweak rect{fill:#DCDCD5;stroke:#7C8387;stroke-dasharray:5 4}.lgraph .gweak .gid,.lgraph .gweak .gk,.lgraph .gweak .gn{fill:#3A4044}
.lgraph .gid{font:700 15px/1 "Martian Mono",ui-monospace,monospace;fill:#101316}
.lgraph .gk,.lgraph .gn{font:600 10px/1 "Martian Mono",ui-monospace,monospace;fill:#454C50;letter-spacing:.08em}
.lgraph .gtag{fill:#101316}.lgraph .gtagt{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;fill:#FBB401;letter-spacing:.12em}
.lgraph .gweakt{font:700 10px/1 "Martian Mono",ui-monospace,monospace;fill:var(--ink-2);letter-spacing:.08em;text-transform:uppercase}
.lgraph .ge{fill:none;stroke:currentColor;stroke-width:2.2}.lgraph .ge.g-dash{stroke-dasharray:6 5}
.lgraph .ge.g-new{stroke:#B07A00}.lgraph .ge.g-bad{stroke:#C42B1C}
.lgraph .gl{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;fill:currentColor;letter-spacing:.03em;paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}
.lgraph .gl.g-new{fill:var(--brand)}.lgraph .gl.g-bad{fill:#C42B1C}
:root[data-theme="dark"] .lgraph .gl.g-bad{fill:#FF7A6E}:root[data-theme="dark"] .lgraph .ge.g-bad,:root[data-theme="dark"] .lgraph #gm-bad path{stroke:#FF7A6E}:root[data-theme="dark"] .lgraph .ge.g-new,:root[data-theme="dark"] .lgraph #gm-new path{stroke:#FBB401}:root[data-theme="dark"] .lgraph .gweak rect{fill:#3A4044;stroke:#8A938D}:root[data-theme="dark"] .lgraph .gweak .gid{fill:#E7EAE5}:root[data-theme="dark"] .lgraph .gweak .gk,:root[data-theme="dark"] .lgraph .gweak .gn{fill:#B4BBB6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .lgraph .gl.g-bad{fill:#FF7A6E}:root:not([data-theme="light"]) .lgraph .ge.g-bad,:root:not([data-theme="light"]) .lgraph #gm-bad path{stroke:#FF7A6E}:root:not([data-theme="light"]) .lgraph .ge.g-new,:root:not([data-theme="light"]) .lgraph #gm-new path{stroke:#FBB401}:root:not([data-theme="light"]) .lgraph .gweak rect{fill:#3A4044;stroke:#8A938D}:root:not([data-theme="light"]) .lgraph .gweak .gid{fill:#E7EAE5}:root:not([data-theme="light"]) .lgraph .gweak .gk,:root:not([data-theme="light"]) .lgraph .gweak .gn{fill:#B4BBB6}}
.lgraph figcaption{margin-top:8px;font-size:13.5px;line-height:1.5}
.reader .body ol.press{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:6px 0 0;border-top:0;padding:0}
.lb .press li:nth-child(4)::before{display:none}
.lb .lgraph{margin-top:6px;border-top:0;padding-top:0}
.rhead2 .rules3{grid-column:2;list-style:none;margin:10px 0 0;padding:9px 12px 9px 14px;border-left:4px solid #FBB401;background:#101316;color:#F4F4EF;font-size:13.5px;line-height:1.45;max-width:640px;display:flex;flex-direction:column;gap:3px}
.rhead2 .rules3 b{font:700 9.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#FBB401;margin-right:8px}
.rhead2 .rules3 code{font:500 .9em "Martian Mono",ui-monospace,monospace;color:#FBB401}
.tab svg.si{width:34px;height:34px;padding:3px;background:#F4F4EF;border:2px solid #101316}
.lb .srow b{flex:1}
.lb .srow .mno{flex:none;width:24px;font:800 16px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.lb .srow .ty{flex:none;width:12px;height:16px;border:1.5px solid #101316}
.lb .srow code{font:600 12.5px/1.2 "Martian Mono",ui-monospace,monospace;text-transform:none}
.lb .srow.fl b{font:600 13px/1.25 "Martian Mono",ui-monospace,monospace;text-transform:none}
.ty-insight{background:#FBB401}.ty-method{background:#5AA0F0}.ty-build{background:#3FAE6A}.ty-score{background:#F4F4EF}.ty-ruled{background:#C42B1C}
.lhd{display:flex;align-items:center;gap:14px;margin:0 0 12px}
.lhd .mbig{flex:none;width:54px;height:54px;display:flex;align-items:center;justify-content:center;background:#FBB401;color:#101316;border:2px solid #101316;font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.lhd h4{margin:0}
.lhd h4.mono{font:700 24px/1.15 "Martian Mono",ui-monospace,monospace;text-transform:none;overflow-wrap:anywhere}
.lchips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.lchips span,.lchips a{max-width:100%;overflow-wrap:anywhere;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;padding:5px 7px 4px;border:1.5px solid var(--ink);color:var(--ink);text-decoration:none}
.lchips .path,.lchips .cmd{text-transform:none;letter-spacing:0;font-size:11.5px}
.lchips .you{background:var(--hivis);color:#101316;border-color:#101316}
.lchips a{text-transform:none;letter-spacing:0;font-size:11.5px;border-bottom:2px solid var(--brand)}
.lchips a:hover{background:var(--hivis);color:#101316}
.card{margin:4px 0 14px;border:2px solid #101316;background:#FFFDF6;color:#101316;box-shadow:6px 6px 0 rgba(16,19,22,.18)}
.card .ch{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:10px 14px;border-bottom:2px solid #101316}
.card.ty-insight .ch{background:#FBB401}.card.ty-method .ch{background:#9CC6F5}.card.ty-build .ch{background:#9AD7AE}
.card .ch b{font:800 13px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em}
.card .ch code{font:600 12px/1.3 "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere;background:none!important;padding:0!important;color:#101316}
.card .fm{display:flex;flex-wrap:wrap;gap:6px 16px;padding:8px 14px;border-bottom:1px dashed #9AA29C;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:#454C50}
.card .fm span b{color:#101316;font-weight:700}
.card .ex{margin-left:auto;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#454C50}
.card ol{list-style:none;margin:0;padding:6px 14px 10px}
.card li{display:grid;grid-template-columns:170px minmax(0,1fr);gap:4px 14px;padding:7px 0;border-bottom:1px solid #E2E0D6}
.card li:last-child{border-bottom:0}
.card li b{font:700 14px/1.35 "Public Sans",system-ui,sans-serif;color:#101316}
.card .ch b,.card .fm span b{color:#101316}
.card li span{font-size:13.5px;line-height:1.45;color:#454C50}
.kb3{margin:0 0 14px}
.kb3 h5{margin:0 0 8px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.kb3 p{margin:0 0 6px;font-size:15px;line-height:1.55;color:var(--ink)}
.kb3 code{font:500 .86em "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:0 3px;color:var(--ink)}
.scale{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.scale li{display:grid;grid-template-columns:120px minmax(0,1fr);gap:12px;padding:8px 0;border-bottom:1px solid var(--line);font-size:14.5px}
.scale li b{font:700 13px/1.4 "Martian Mono",ui-monospace,monospace}
.scale li.tot{border-top:2px solid var(--ink);font-weight:700}
.lyour{display:flex;gap:10px;align-items:baseline;margin:0 0 14px;padding:10px 14px;border-left:3px solid var(--hivis);background:rgba(251,180,1,.12);font-size:14.5px}
.lyour b{flex:none;font:700 9.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
@media (max-width:1000px){.rhead2 .rules3{grid-column:1}}
@media (max-width:640px){.card li{grid-template-columns:minmax(0,1fr)}.reader .body ol.press{grid-template-columns:minmax(0,1fr)}.scale li{grid-template-columns:minmax(0,1fr)}}

/* the site's language here too: plates, the three rules as yellow signs, a track for a card's life, your word on a hi-vis tag */
.orw{display:grid;grid-template-columns:auto minmax(0,1fr);margin:10px 0 16px;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink)}
.orw dt{display:flex;align-items:center;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;padding:8px 10px;white-space:nowrap}
.orw dd{margin:0;padding:8px 12px;font-size:14.5px;line-height:1.45;color:var(--ink);background:var(--panel)}
.orw dt:not(:last-of-type){border-bottom:1px solid #3A4046}.orw dd:not(:last-of-type){border-bottom:2px solid var(--ink)}
.orw dd.lchips{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:0}
.rhead2 .rules3{padding:0;background:none;border:0;gap:8px;color:#101316}
.rhead2 .rules3 li{display:flex;align-items:stretch;border:2px solid #101316;background:#FBB401;box-shadow:3px 3px 0 #101316}
.rhead2 .rules3 li::before{content:"";flex:none;width:10px;background:repeating-linear-gradient(-45deg,#101316 0 5px,#FBB401 5px 10px);border-right:2px solid #101316}
.rhead2 .rules3 li span{display:flex;align-items:center;gap:0;font:800 15px/1.15 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em;color:#101316}
.rhead2 .rules3 li b{align-self:stretch;display:flex;align-items:center;margin:0 10px 0 0;padding:0 8px;background:#101316;color:#FBB401}
.rhead2 .rules3 li span{padding-right:10px;min-height:32px}
.rhead2 .rules3 code{background:#101316;color:#FBB401;padding:1px 4px;text-transform:none;font-size:.8em}
.ltrack{list-style:none;display:flex;align-items:center;gap:0;margin:0 0 14px;padding:0}
.ltrack li{flex:1;display:flex;align-items:center}.ltrack li:last-child{flex:none}
.ltrack li:not(:last-child)::after{content:"";flex:1;height:3px;background:var(--line)}
.ltrack li.past::after{background:#FBB401}
.ltrack button{flex:none;width:30px;height:30px;display:grid;place-items:center;font:800 13px/1 "Big Shoulders Display",sans-serif;border:2px solid var(--ink);background:var(--panel);color:var(--ink-3);cursor:pointer;padding:0}
.ltrack .past button{background:#FBB401;color:#101316;border-color:#101316}
.ltrack .on button{background:#101316;color:#FBB401;border-color:#101316;transform:scale(1.18)}
.lyour{display:flex;align-items:stretch;margin:0 0 16px;border:2px solid #101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 #101316;max-width:560px;padding:0}
.lyour b{flex:none;display:flex;align-items:center;padding:0 9px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401}
.lyour span{padding:8px 12px;font-size:14px;color:#101316}
main.lb .snav button{min-width:0;max-width:100%}main.lb .snav button small.navname{text-transform:none;font:600 13px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:0;white-space:nowrap;max-width:min(38ch,100%);overflow:hidden;text-overflow:ellipsis;display:block}
.sbar .pth{text-transform:none;letter-spacing:0;font-weight:600}
"""


# the Skills and agents sheet: the route's skills under the same 11 steps as the landing page and the Order of works,
# then the Logbook's skills, the toolkit, and the agents
MEMORY_SKILLS = ["f-card", "f-search", "f-archive", "f-archive-search", "f-catchup", "f-context", "f-distill", "f-dream"]
KIND_ICONS = {
    "memory": '<rect x="3" y="6" width="18" height="14" fill="#8C949A" stroke="#101316" stroke-width="1.8"/><rect x="6" y="9" width="12" height="4" fill="#F4F4EF" stroke="#101316" stroke-width="1.2"/><rect x="6" y="14.5" width="12" height="4" fill="#F4F4EF" stroke="#101316" stroke-width="1.2"/><rect x="5" y="3" width="10" height="4" fill="#FBB401" stroke="#101316" stroke-width="1.4"/>',
    "toolkit": '<path d="M14.5 3.5a5 5 0 0 0-5.6 6.7L3.5 15.6a2 2 0 0 0 2.9 2.9l5.4-5.4a5 5 0 0 0 6.7-5.6l-3 3-2.6-.6-.6-2.6Z" fill="#9AA4A8" stroke="#101316" stroke-width="1.6" stroke-linejoin="round"/>',
    "agents": '<circle cx="12" cy="8.5" r="4" fill="#E8C4A0" stroke="#101316" stroke-width="1.6"/><path d="M8 6.5c0-3 1.8-4.5 4-4.5s4 1.5 4 4.5Z" fill="#C38BD9" stroke="#101316" stroke-width="1.4"/><path d="M4 21c0-4.5 3.5-7.5 8-7.5s8 3 8 7.5Z" fill="#C38BD9" stroke="#101316" stroke-width="1.6"/>',
}


def step_of_skill() -> dict:
    """skill id -> (step number, step name, its anchor on the Order of works), from the landing page's step data."""
    out = {}
    for i, (step, _who, _w, ids) in enumerate(FRONT["route_once"] + FRONT["route_loop"], 1):
        for s in ids:
            out[s] = (i, step, re.sub(r"[^a-z]+", "-", step.lower()).strip("-"))
    return out


def kind_of(pid: str, n: dict, steps: dict) -> str:
    if pid in steps:
        return "route"
    if n["type"] == "agent":
        return "agents"
    return "memory" if pid in MEMORY_SKILLS else "toolkit"


PB_MAP = {
    ("F", "Before you plan"): "before", ("B", "Before the job"): "before",
    ("F", "Planning (the scoping and the plan)"): "plan",
    ("F", "Writing a work order"): "write", ("B", "Every work order"): "write",
    ("B", "Handing work orders over"): "hand",
    ("B", "What the builder is given"): "build", ("B", "When to switch builders"): "build",
    ("F", "Reviewing a work order"): "review", ("B", "After every work order"): "review", ("F", "When the builder stops"): "review",
    ("F", "The end game"): "always", ("F", "Talking to the owner"): "always", ("F", "Tool hygiene (small things that cost time)"): "always",
    ("F", "Your own scorecard"): "always", ("F", "When you write code yourself (the converged case)"): "always",
}


def pb_sections():
    """Both playbooks' sections: (book, heading, kicker, blocks), plus each book's opening idea."""
    out, ideas = [], {}
    for key, book in (("F", PBK.BOOKS[0]), ("B", PBK.BOOKS[1])):
        md = (ROOT / book["src"]).read_text(encoding="utf-8")
        _head, _, rest = md.partition("\n---\n")
        for sec in re.split(r"^## ", rest, flags=re.M)[1:]:
            name, _, text = sec.partition("\n")
            name = name.strip()
            bl = PBK.blocks(re.sub(r"\n---\s*$", "", text.strip()).splitlines())
            if name == "The one idea":
                ideas[key] = bl
                continue
            out.append((key, name, book["kickers"].get(name, ("", ""))[1], bl))
    placed = [(k, n) for k, n, *_ in out]
    if sorted(placed) != sorted(PB_MAP):
        raise SystemExit(f"build_site: PB_MAP and the playbooks disagree: {sorted(set(placed) ^ set(PB_MAP))}")
    return out, ideas


PB_MISS = re.compile(r"\s*\((?:a )?real miss:\s*(.+?)\)", re.I)


SUP_CSS = r"""
/* Sheet: the Superintendent. The first screen answers what it is, who does what, when it stops for you and what it never
   does, then the reference below it */
.su .chead .lede{font-size:19px;line-height:1.45;max-width:60ch;color:var(--ink)}
.suphat{margin:0;display:flex;flex-direction:column;align-items:center;gap:10px;padding:14px 18px 12px;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.suphat svg.ri{width:96px;height:96px}
.suphat ol{list-style:none;margin:0;padding:0;display:flex;gap:5px}
.suphat li{width:34px;height:30px;display:grid;place-items:center;border:2px solid var(--ink);font:700 11px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.suphat li.ok{border-color:var(--ok,#2F6B3A);color:var(--ok,#2F6B3A)}.suphat li.run{border-width:3px;color:var(--ink)}
.suphat li.you{background:#FBB401;border-color:#101316;color:#101316}.suphat li.next{border-style:dashed;border-color:var(--ink-3);color:var(--ink-3)}
.suphat figcaption{font:600 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
@media (max-width:700px){.suphat{display:none}}
.deal{display:grid;grid-template-columns:minmax(0,1fr) 72px minmax(0,1.25fr) 72px minmax(0,1fr);align-items:stretch;margin:28px 0 0}
.dl-box{display:flex;flex-direction:column;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);min-width:0}
.dl-box>header{padding:10px 14px 9px;border-bottom:2px solid var(--ink)}
.dl-box h2{margin:0;font:800 27px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.dl-box small{display:block;margin-top:5px;font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.dl-box.hv>header{background:#FBB401;color:#101316;border-bottom-color:#101316}.dl-box.hv small{color:#30363B}
.dl-box ul{list-style:none;margin:0;padding:12px 14px 14px;display:grid;gap:8px;font-size:15px;line-height:1.4;color:var(--ink-2)}
.dl-box li{position:relative;padding-left:16px}.dl-box li::before{content:"";position:absolute;left:0;top:.48em;width:7px;height:7px;background:var(--ink)}
.dl-go{position:relative;display:flex;align-items:center;justify-content:center;padding:0 8px}
.dl-go::before{content:"";position:absolute;left:0;right:8px;top:50%;border-top:2px solid var(--ink)}
.dl-go::after{content:"";position:absolute;right:0;top:50%;margin-top:-6px;border:6px solid transparent;border-left:9px solid var(--ink);border-right:0}
.dl-go span{position:relative;padding:2px 4px;background:var(--ground);font:600 9.5px/1.35 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2);text-align:center}
.glance{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px;margin:28px 0 0}
.glance section{border:2px solid var(--ink);background:var(--panel);min-width:0}
.glance h2{margin:0;padding:10px 14px 9px;border-bottom:2px solid var(--ink);font:800 23px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.gl-no h2{background:#101316;color:#F4F4EF}
.glance ul{list-style:none;margin:0;padding:12px 14px 8px;display:grid;gap:7px;font-size:15px;line-height:1.4;color:var(--ink-2)}
.glance li{position:relative;padding-left:20px}.glance li b{color:var(--ink);font-weight:600}
.gl-stop li::before{content:"";position:absolute;left:1px;top:.4em;width:9px;height:9px;border:2px solid var(--ink);border-radius:50%}
.gl-no li::before{content:"\00D7";position:absolute;left:0;top:-.08em;font:800 19px/1 "Public Sans",sans-serif;color:#C42B1C}
:root[data-theme="dark"] .gl-no li::before{color:#FF6B5B}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .gl-no li::before{color:#FF6B5B}}
.glance p{margin:0;padding:0 14px 12px;font-size:13.5px;line-height:1.4;color:var(--ink-3)}
.gl-go{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px;margin:24px 0 0}
.su .gl-go a.btn{padding:12px 15px;background:#101316;color:#FBB401;border:2px solid var(--ink);box-shadow:3px 3px 0 #FBB401;text-decoration:none;font:700 12px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase}
.su .gl-go a.btn:hover{transform:translate(-1px,-1px);box-shadow:4px 4px 0 #FBB401}
.gl-go span{max-width:60ch;font-size:14px;line-height:1.45;color:var(--ink-3)}
.su .csec.ref{margin-top:64px;padding-top:18px;border-top:2px dashed var(--line)}
.su .ref-l{display:block;margin:0 0 10px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
@media (max-width:900px){.deal{grid-template-columns:minmax(0,1fr)}.dl-go{height:46px}
 .dl-go::before{left:50%;right:auto;top:0;bottom:9px;border-top:0;border-left:2px solid var(--ink)}
 .dl-go::after{left:50%;right:auto;top:auto;bottom:0;margin:0 0 0 -5px;border:6px solid transparent;border-top:9px solid var(--ink);border-bottom:0}
 .dl-go span{margin-bottom:6px}.glance{grid-template-columns:minmax(0,1fr)}}
@media (prefers-reduced-motion:reduce){.su .gl-go a.btn:hover{transform:none}}
"""

REH_CSS = r"""
/* Sheet: Rehearsal. Built on CLOUD_CSS and SUP_CSS: the pilot's two runs side by side, then the deciding question */
.rstory{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px;margin:28px 0 0}
.rstory .dl-box ul{padding-bottom:10px}
.rstory .dl-box li::before{background:var(--ok,#2F6B3A)}
.rs-out{margin:auto 0 0;padding:11px 14px 12px;border-top:2px solid var(--ink);font:700 12px/1.35 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase}
.rs-out.bad{background:#101316;color:#FF8A7E}.rs-out.good{background:#101316;color:#8FCB7C}
.rs-note{margin:12px 0 0;max-width:80ch;font-size:14px;line-height:1.45;color:var(--ink-3)}
.rq{margin:30px 0 0;display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.6fr);gap:20px;align-items:stretch}
.rq-sign{background:#101316;color:#F4F4EF;border:2px solid var(--ink);padding:18px 20px;display:flex;flex-direction:column;justify-content:center;gap:12px}
.rq-sign span{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#FBB401}
.rq-sign q{font:800 30px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;quotes:none}
.rq-sign p{margin:0;font-size:14.5px;line-height:1.45;color:#C9D0CB}
.rq .blist{margin:0}
.rmodes{width:100%;border-collapse:collapse;border:2px solid var(--ink);background:var(--panel);font-size:15px;line-height:1.4}
.rmodes th,.rmodes td{padding:10px 14px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
.rmodes th{font:700 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.rmodes td:first-child{font-weight:600;color:var(--ink);white-space:nowrap}
@media (max-width:900px){.rstory,.rq{grid-template-columns:minmax(0,1fr)}.rq-sign q{font-size:26px}}
"""

CLOUD_CSS = r"""
/* Sheet 11, Cloud setup: two machines on one private line, the kit, the route (SETUP.md section 8b, step for step), the first night */
.cl .wrap{max-width:1240px;margin:0 auto;padding:0 32px}
.cl code{font:500 .88em "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere}
.cl p code,.cl li code,.cl dd code{white-space:nowrap;padding:1px 4px;background:var(--panel-2);border:1px solid var(--line)}
.cl a{color:var(--ink);text-underline-offset:3px}
.cl a:focus-visible,.cl button:focus-visible,.cl input:focus-visible+.bx{outline:3px solid var(--focus);outline-offset:2px}
.cl .lab{font:700 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.cl .lg{flex:none;display:grid;place-items:center;width:38px;height:38px;border:2px solid #101316;background:#fff}
.cl .lg svg{width:22px;height:22px}.cl .lg.mono svg path{fill:#101316}.cl .lg.img{overflow:hidden}.cl .lg.img img{display:block;width:100%;height:100%}
.cl .hh{width:24px;height:17px;flex:none}
.chead{padding:40px 0 0}
.chead .eyebrow{font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--brand)}
.chead h1{margin:12px 0 14px;font:800 clamp(44px,7vw,80px)/.9 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase}
.chead .lede{max-width:64ch;color:var(--ink-2);margin:0;font-size:17px;line-height:1.5}
.chd{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:24px 40px;align-items:end}
.cstat{list-style:none;margin:0;padding:0;display:flex;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.cstat li{padding:10px 16px 11px;border-left:2px solid var(--ink);min-width:104px}.cstat li:first-child{border-left:0}
.cstat b{display:block;font:800 40px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.cstat span{display:block;margin-top:5px;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.cstat li.hv{background:#FBB401;color:#101316;border-color:#101316}.cstat li.hv span{color:#30363B}
/* the site, in two halves: your computer, the private line, your server, and GitHub */
.cmap{display:grid;grid-template-columns:minmax(0,1fr) 150px minmax(0,1.4fr) 150px minmax(0,.8fr);align-items:stretch;margin:30px 0 0}
.cm-box.pc,.cm-box.gh{align-self:center}
.cm-box{display:flex;flex-direction:column;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);min-width:0}
.cm-box>header{display:flex;align-items:center;gap:10px;padding:9px 12px;border-bottom:2px solid var(--ink)}
.cm-box>header div{min-width:0}
.cm-box>header b{display:block;font:800 23px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.cm-box>header small{display:block;margin-top:3px;font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.cm-box.srv>header{background:#FBB401;color:#101316;border-bottom-color:#101316}.cm-box.srv>header small{color:#30363B}
.cm-box ul{list-style:none;margin:0;padding:11px 12px 13px;display:grid;gap:7px;font-size:14px;line-height:1.4;color:var(--ink-2)}
.cm-box li{position:relative;padding-left:15px}.cm-box li::before{content:"";position:absolute;left:0;top:.42em;width:7px;height:7px;background:#FBB401;border:1px solid #101316}
.cm-box li b{color:var(--ink)}
.cm-crew{display:flex;flex-wrap:wrap;gap:6px;padding:9px 12px;border-bottom:2px dashed var(--line)}
.cm-crew .rw{display:inline-flex;align-items:center;gap:6px;padding:4px 8px 4px 6px;border:2px solid var(--ink);background:var(--ground)}
.cm-crew .rw i{font:700 10px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.08em;text-transform:uppercase}
.cm-box .sleep{margin:auto 0 0;padding:8px 12px;border-top:2px dashed var(--line);font:600 10px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.cm-link{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:7px;padding:0 4px;text-align:center}
.cm-link::before{content:"";position:absolute;left:0;right:0;top:50%;border-top:2px dashed var(--ink)}
.cm-link::after{content:"";position:absolute;right:-1px;top:50%;margin-top:-6px;border:6px solid transparent;border-left:9px solid var(--ink);border-right:0}
.cm-link b{position:relative;padding:5px 8px;background:#FBB401;color:#101316;border:2px solid #101316;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.cm-link span{position:relative;padding:2px 5px;background:var(--ground);font:600 9.5px/1.35 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2)}
.cm-link.two::after{left:-1px;right:auto;border-left:0;border-right:9px solid var(--ink)}
.cm-link.two i{position:absolute;right:-1px;top:50%;margin-top:-6px;border:6px solid transparent;border-left:9px solid var(--ink);border-right:0}
/* sections */
.csec{margin:52px 0 0}
.csh{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;margin:0 0 14px}
.csh h2{margin:0;font:800 clamp(28px,4vw,40px)/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.csh p{margin:0;color:var(--ink-2);font-size:15px}
/* what you need: the server's size as a spec strip, then the three other things */
.cspec{display:grid;grid-template-columns:minmax(0,1.25fr) repeat(4,minmax(0,1fr));border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.cspec>div{padding:12px 14px 13px;border-left:2px solid var(--ink)}
.cspec .who{display:flex;align-items:center;gap:11px;border-left:0;background:#101316;color:#F4F4EF}
.cspec .who b{display:block;font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.cspec .who small{display:block;margin-top:4px;font-size:13px;color:#C9CFC7}
.cspec .n b{display:block;font:800 44px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.cspec .n b i{font-style:normal;font-size:.5em;margin-left:4px}
.cspec .n span{display:block;margin-top:6px;font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.cspec .note{grid-column:1/-1;border-left:0;border-top:2px dashed var(--line);padding:9px 14px;font-size:14px;color:var(--ink-2)}
.cneed{list-style:none;margin:16px 0 0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.cneed li{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;align-items:start;padding:12px 14px;border:2px solid var(--ink);background:var(--panel)}
.cneed .lg{grid-row:1/span 2}
.cneed b{font-weight:700}.cneed b small{margin-left:8px;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.cneed span{font-size:14px;line-height:1.45;color:var(--ink-2)}
/* the route: its head (the key, the rule, the tally), the strip of steps, then each step */
.crh{border:2px solid var(--ink);background:var(--panel)}
.crh-t{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;padding:12px 14px;border-bottom:2px solid var(--ink)}
.crh-t h2{margin:0;font:800 clamp(28px,4vw,40px)/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.crh-t h2 small{margin-left:10px;padding:4px 7px;vertical-align:middle;background:#1E7B4A;color:#fff;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em}
.cr-prog{display:none;align-items:center;gap:10px;margin-left:auto}
.cl.js .cr-prog{display:flex}
.cr-prog .cnt{font:800 26px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;white-space:nowrap}.cr-prog .cnt i{font-style:normal;color:var(--ink-3)}
.cr-bar{width:120px;height:12px;border:2px solid var(--ink);background:var(--ground)}.cr-bar i{display:block;height:100%;width:0;background:#FBB401}
.cr-prog button{padding:6px 8px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);cursor:pointer;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.cr-prog button:hover{background:#FBB401;color:#101316;border-color:#101316}
.cr-prog .rdy{display:none;padding:5px 8px;border:2px solid #1E7B4A;color:#1E7B4A;transform:rotate(-3deg);font:800 15px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap}
:root[data-theme="dark"] .cr-prog .rdy{border-color:#5FD08F;color:#5FD08F}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .cr-prog .rdy{border-color:#5FD08F;color:#5FD08F}}
.cr-prog.all .rdy{display:block}.cr-prog.all .cr-bar{display:none}
.crh-k{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:0}
.crh-k>div{padding:11px 14px 12px}.crh-k>div+div{border-left:2px dashed var(--line)}
.crh-k .lab{display:block;margin-bottom:8px;color:var(--ink-3)}
.ckey{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:7px 16px;font-size:13.5px;color:var(--ink-2)}
.ckey li{display:flex;align-items:center;gap:8px}
.ctag{flex:none;display:inline-block;padding:4px 7px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;border:1.5px solid #101316;white-space:nowrap}
.ctag.sudo{background:#C42B1C;color:#fff}.ctag.srv{background:#101316;color:#FBB401;border-color:#FBB401}.ctag.pc{background:#1D4E89;color:#fff}.ctag.file{background:#F4F4EF;color:#101316}
.crule{margin:0;font-size:14px;line-height:1.5;color:var(--ink-2)}.crule b{color:var(--ink)}
.crule code{white-space:nowrap}
.cph{margin:7px 0 0;font-size:13.5px;color:var(--ink-2)}
.cr-strip{list-style:none;margin:14px 0 0;padding:0;display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:10px}
.cr-strip a{position:relative;display:flex;flex-direction:column;gap:6px;height:100%;padding:9px 10px 10px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);text-decoration:none;box-shadow:3px 3px 0 var(--ink);transition:transform .12s,box-shadow .12s}
.cr-strip a:hover,.cr-strip a:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink);background:#FBB401;color:#101316;border-color:#101316}
.cr-strip a b{font:800 26px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.cr-strip a span{font:800 16px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.cr-strip a i{position:absolute;right:7px;top:7px;width:17px;height:17px;display:none;place-items:center;background:#1E7B4A;border:1.5px solid #101316}
.cr-strip a i svg,.cs-done .bx svg,.cs-ok h4 i svg{width:11px;height:11px;fill:none;stroke:#fff;stroke-width:2.6;stroke-linecap:square}
.cr-strip a.done i{display:grid}
.csteps{list-style:none;margin:18px 0 0;padding:0;display:grid;gap:18px}
.cs{display:grid;grid-template-columns:76px minmax(0,1fr) 290px;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);scroll-margin-top:70px}
.cs:target{outline:3px solid #FBB401;outline-offset:3px}
.cs-n{display:flex;flex-direction:column;align-items:center;gap:8px;padding:14px 0;background:#101316;color:#FBB401;border-right:2px solid var(--ink)}
.cs-n b{font:800 40px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.cs-n span{writing-mode:vertical-rl;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#C9CFC7}
.cs.done .cs-n{background:#1E7B4A;color:#fff}.cs.done .cs-n span{color:#DDEFE3}
.cs-b{padding:14px 18px 16px;min-width:0}
.cs-b h3{margin:0;font:800 30px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.cs-b>p{margin:6px 0 0;max-width:70ch;color:var(--ink-2)}
.cs-l{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:10px;counter-reset:a}
.cs-l>li{position:relative;padding-left:30px;counter-increment:a;min-width:0}
.cs-l>li::before{content:counter(a,lower-alpha);position:absolute;left:0;top:1px;width:20px;height:20px;display:grid;place-items:center;border:1.5px solid var(--ink);font:700 10px/1 "Martian Mono",ui-monospace,monospace;text-transform:uppercase}
.cs-l p{margin:0;max-width:70ch;line-height:1.5}
.cs-l p+p{margin-top:5px;font-size:14.5px;color:var(--ink-2)}
.cplt{margin:8px 0 0;border:2px solid #101316;background:var(--code-bg);max-width:760px}
.cplt .ctag{display:block;border:0;border-bottom:1.5px solid #101316;white-space:normal}
.cplt .ctag.srv{border-bottom-color:#FBB401}
.cplt pre{margin:0;padding:11px 13px;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--code-ink);font:500 13px/1.6 "Martian Mono",ui-monospace,monospace}
.cl .cplt pre code{white-space:pre-wrap;font:inherit;padding:0;background:none;border:0}
.cl .tk{white-space:nowrap}
.cwarn{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px;align-items:start;margin:12px 0 0;padding:10px 12px;max-width:760px;background:#F4F4EF;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 #C42B1C;font-size:14px;line-height:1.45}
.cs-b>p.cwarn{color:#101316}
.cwarn b{padding:4px 7px;background:#C42B1C;color:#fff;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.cs-ok{padding:14px 16px 16px;border-left:2px dashed var(--line);background:var(--ground);min-width:0}
.cs-in{position:sticky;top:16px;display:flex;flex-direction:column;gap:10px}
.cs-ok h4{display:flex;align-items:center;gap:8px;margin:0;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.cs-ok h4 i{width:18px;height:18px;display:grid;place-items:center;background:#1E7B4A;border:1.5px solid #101316}
.cs-ok p{margin:0;font-size:14.5px;line-height:1.5}
.cs-ok p.sub{font-size:13.5px;color:var(--ink-2)}
.cs-ok .cplt{margin:0}.cs-ok .cplt pre{font-size:12px;padding:9px 10px}
.cs-done{display:none;padding-top:8px;margin-top:4px;border-top:2px dashed var(--line)}
.cl.js .cs-done{display:block}
.cs-done label{position:relative;display:inline-flex;align-items:center;gap:9px;cursor:pointer;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.cs-done input{position:absolute;opacity:0;width:1px;height:1px}
.cs-done .bx{width:22px;height:22px;display:grid;place-items:center;border:2px solid var(--ink);background:var(--panel)}
.cs-done .bx svg{width:13px;height:13px;opacity:0}
.cs-done input:checked+.bx{background:#1E7B4A;border-color:#101316}.cs-done input:checked+.bx svg{opacity:1}
/* the first night */
.cnight{border:2px solid #101316;background:#151B26;color:#E7EAE5;box-shadow:4px 4px 0 var(--ink)}
:root[data-theme="dark"] .cnight{border-color:var(--ink)}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .cnight{border-color:var(--ink)}}
.cn-h{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.3fr);gap:18px 30px;align-items:center;padding:18px 20px;border-bottom:2px solid #39424F}
.cn-h h2{margin:0;font:800 clamp(28px,4vw,40px)/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:#fff}
.cn-h p{margin:8px 0 0;font-size:15px;line-height:1.5;color:#C5CCD6;max-width:46ch}
.cn-h p b{color:#FBB401}
.cn-goal{border:2px solid #FBB401;background:#0B0E13}
.cn-goal .lab{display:block;padding:6px 10px;background:#FBB401;color:#101316}
.cn-goal pre{margin:0;padding:12px 13px;white-space:pre-wrap;overflow-wrap:anywhere;font:600 14px/1.55 "Martian Mono",ui-monospace,monospace;color:#F4F4EF}
.cn-goal pre i{font-style:normal;color:#FBB401;margin-right:8px}
.cn-goal p{margin:0;padding:8px 13px 10px;border-top:1px dashed #39424F;font-size:13.5px;max-width:none;color:#C5CCD6}
.cnight code{white-space:normal!important;background:#0B0E13!important;border-color:#39424F!important;color:#F4F4EF}
.cn-g{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
.cn-g section{padding:16px 20px 18px;border-left:2px solid #39424F;min-width:0}.cn-g section:first-child{border-left:0}
.cn-g .lab{color:#FBB401}
.cn-g h3{margin:7px 0 8px;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:#fff}
.cn-g ul{list-style:none;margin:0;padding:0;display:grid;gap:8px;font-size:14.5px;line-height:1.45;color:#D5DAE1}
.cn-g li{position:relative;padding-left:15px}.cn-g li::before{content:"";position:absolute;left:0;top:.45em;width:7px;height:7px;background:#FBB401}
.cn-f{display:flex;flex-wrap:wrap;gap:8px 26px;padding:12px 20px;border-top:2px solid #39424F;font-weight:600}
.cn-f a{color:#FBB401}
/* on a server */
.ctips{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.ctips li{padding:12px 16px 14px;border:2px solid var(--ink);border-left:8px solid #FBB401;background:var(--panel);min-width:0}
.ctips b{display:block;margin-bottom:4px;font:800 21px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.ctips li.tall{grid-column:2;grid-row:1/span 3}
.ctips p{margin:0;font-size:14.5px;line-height:1.5;color:var(--ink-2)}.ctips p+p{margin-top:6px}
.cfoot{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:20px;margin:52px 0 0}
.cruns{padding:16px 18px 18px;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.cruns h2,.cmore h2{margin:0 0 10px;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.cruns .os{list-style:none;margin:0 0 12px;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.cruns .os li{display:flex;align-items:center;gap:8px;padding:4px 10px 4px 4px;border:2px solid var(--ink);background:var(--ground);font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase}
.cruns .os .lg{width:24px;height:24px;border-width:1.5px}.cruns .os .lg svg{width:14px;height:14px}
.cruns p{margin:0 0 8px;font-size:14.5px;line-height:1.5;color:var(--ink-2)}.cruns p b{color:var(--ink)}
.cmore{display:flex;flex-direction:column;padding:16px 18px 18px;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:4px 4px 0 var(--ink)}
.cmore p{margin:0 0 14px;font-size:15px;line-height:1.5}
.cmore a{align-self:flex-start;margin-top:auto;padding:10px 13px;background:#101316;color:#FBB401;border:2px solid #101316;text-decoration:none;font:700 11px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase}
.cmore a:hover,.cmore a:focus-visible{background:#F4F4EF;color:#101316}
@media (max-width:1280px){.cs{grid-template-columns:64px minmax(0,1fr) 250px}.cr-strip{grid-template-columns:repeat(4,minmax(0,1fr))}
 .cmap{grid-template-columns:minmax(0,1fr) 128px minmax(0,1.3fr);row-gap:0}
 .cmap .cm-link.gh{grid-column:1/-1;height:74px}.cmap .cm-link.gh::before{left:50%;right:auto;top:0;bottom:0;border-top:0;border-left:2px dashed var(--ink)}
 .cmap .cm-link.gh::after{right:auto;left:50%;top:auto;bottom:-1px;margin:0 0 0 -6px;border:6px solid transparent;border-top:9px solid var(--ink);border-bottom:0}
 .cmap .cm-box.gh{grid-column:1/-1}.cm-box.gh ul{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px 20px}}
@media (max-width:1000px){.chd{grid-template-columns:minmax(0,1fr)}.cstat{justify-self:start}
 .cs{grid-template-columns:56px minmax(0,1fr)}.cs-ok{grid-column:1/-1;border-left:0;border-top:2px dashed var(--line)}.cs-in{position:static}
 .cspec{grid-template-columns:repeat(4,minmax(0,1fr))}.cspec .who{grid-column:1/-1;border-bottom:2px solid var(--ink)}.cspec .who+.n{border-left:0}
 .crh-k{grid-template-columns:minmax(0,1fr)}.crh-k>div+div{border-left:0;border-top:2px dashed var(--line)}
 .cn-h{grid-template-columns:minmax(0,1fr)}.cn-g{grid-template-columns:minmax(0,1fr)}.cn-g section{border-left:0;border-top:2px solid #39424F}.cn-g section:first-child{border-top:0}}
@media (max-width:760px){.cl .wrap{padding:0 16px}.chead{padding-top:26px}
 .cmap{grid-template-columns:minmax(0,1fr)}.cmap .cm-link{height:86px;grid-column:1}
 .cmap .cm-link::before{left:50%;right:auto;top:0;bottom:0;border-top:0;border-left:2px dashed var(--ink)}
 .cmap .cm-link::after,.cmap .cm-link.two::after{right:auto;left:50%;top:auto;bottom:-1px;margin:0 0 0 -6px;border:6px solid transparent;border-top:9px solid var(--ink);border-bottom:0}
 .cmap .cm-link.two i{right:auto;left:50%;top:-1px;margin:0 0 0 -6px;border:6px solid transparent;border-bottom:9px solid var(--ink);border-top:0}
 .cm-box.gh ul{grid-template-columns:minmax(0,1fr)}
 .cneed,.ctips,.cfoot{grid-template-columns:minmax(0,1fr)}.ctips li.tall{grid-column:auto;grid-row:auto}
 .cr-prog{margin-left:0;flex-wrap:wrap}.csec{margin-top:40px}.cfoot{margin-top:40px}
 .cs-b{padding:12px 14px 14px}.cs-b h3{font-size:26px}.cs-n b{font-size:30px}}
@media (max-width:560px){.cstat{width:100%}.cstat li{flex:1;min-width:0;padding:9px 10px 10px}.cstat b{font-size:32px}
 .cspec{grid-template-columns:repeat(2,minmax(0,1fr))}.cspec .n:nth-child(4){border-left:0}.cspec .n:nth-child(n+4){border-top:2px solid var(--ink)}.cspec .n b{font-size:36px}
 .cr-strip{gap:8px}.cr-strip a{padding:7px 7px 8px;box-shadow:2px 2px 0 var(--ink)}.cr-strip a b{font-size:21px}.cr-strip a span{font-size:13.5px}.cr-strip a i{right:4px;top:4px;width:15px;height:15px}
 .cs{grid-template-columns:minmax(0,1fr)}.cs-n{flex-direction:row;justify-content:flex-start;gap:12px;padding:7px 14px;border-right:0;border-bottom:2px solid var(--ink)}.cs-n span{writing-mode:horizontal-tb}
 .cs-l>li{padding-left:27px}.cplt pre{font-size:12px;padding:10px}.cn-h,.cn-g section{padding-left:14px;padding-right:14px}.cn-goal pre{font-size:12.5px}.cn-f{padding:12px 14px}
 .cs-done label{padding:6px 0}}
@media (prefers-reduced-motion:reduce){.cr-strip a{transition:none}}
"""

BURST_CSS = r"""
/* Sheet 12, Burst: one job timed to scale, where each run goes, what goes and what stays, what you agree to, the steps, day to day.
   Built on CLOUD_CSS (the header, sections, plates and steps); only what is new here. */
.brace{margin:30px 0 0;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.br-h{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 16px;padding:8px 14px;background:#101316;color:#FBB401;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.br-h span+span{color:#C9CFC7}
.br-g{display:grid;grid-template-columns:170px minmax(0,1fr);gap:16px 18px;align-items:center;padding:18px 22px 6px 16px}
.br-l b{display:block;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.br-l small{display:block;margin-top:4px;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.br-t{position:relative;display:flex;align-items:center;gap:12px;min-width:0;min-height:76px;background:linear-gradient(to right,var(--line) 1px,transparent 1px) 0 0/var(--min) 100% repeat-x}
.br-bar{position:relative;display:flex;align-items:center;justify-content:flex-end;width:100%;height:44px;background:var(--ink);transform-origin:0 50%}
.br-bar em,.br-t>em{font:800 34px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;font-style:normal;white-space:nowrap}
.br-bar em{padding:0 12px;color:var(--panel)}
.br-lanes{flex:none;width:var(--share);height:74px;border:2px solid #101316;background:repeating-linear-gradient(to bottom,#FBB401 0 2px,#101316 2px 3px);transform-origin:0 50%}
.br-t>em{color:var(--ink)}
.br-ax{grid-column:2;position:relative;height:18px;border-top:2px solid var(--ink)}
.br-ax span{position:absolute;top:4px;transform:translateX(-50%);font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3);white-space:nowrap}
.br-ax span:first-child{transform:none}
.brace figcaption{padding:8px 16px 12px;border-top:2px dashed var(--line);font-size:14px;line-height:1.5;color:var(--ink-2)}
.brace.wait .br-bar,.brace.wait .br-lanes{transform:scaleX(0)}.brace.wait .br-bar em,.brace.wait .br-t>em{opacity:0}
@keyframes br-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}@keyframes br-in{from{opacity:0}to{opacity:1}}
.brace.go .br-bar{animation:br-grow 4.8s linear both}
.brace.go .br-lanes{animation:br-grow calc(4.8s * var(--share-n,.165)) linear both}
.brace.go .br-bar em{animation:br-in .3s ease-out 4.8s both}
.brace.go .br-t>em{animation:br-in .3s ease-out .8s both}
/* where each run goes: a row a rule, the destination first */
.bwh{list-style:none;margin:0;padding:0;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.bwh li{display:grid;grid-template-columns:92px minmax(0,1fr) minmax(0,1.45fr);border-top:2px solid var(--ink)}
.bwh li:first-child{border-top:0}
.bwh .to{display:grid;place-items:center;padding:10px 6px;border-right:2px solid var(--ink);font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.04em;text-transform:uppercase}
.bwh .to.c{background:#FBB401;color:#101316}.bwh .to.h{background:#101316;color:#F4F4EF}
.bwh li>b{padding:11px 14px;font-weight:700;line-height:1.4;border-right:2px dashed var(--line)}
.bwh li>span:last-child{padding:11px 14px;font-size:14.5px;line-height:1.5;color:var(--ink-2)}
.bwh-f{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;margin:16px 0 0}
.brule{margin:0;padding:12px 14px;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:4px 4px 0 var(--ink);font-size:15px;line-height:1.5}
.bwhy{padding:12px 14px;border:2px solid var(--ink);background:var(--panel)}
.bwhy p,.bup-c p{margin:0;font-size:14px;color:var(--ink-2)}
.bwhy .cplt,.bup-c .cplt{max-width:none}
/* what goes, what stays */
.bup{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.45fr);gap:16px;align-items:start}
.bup section{display:flex;flex-direction:column;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);min-width:0}
.bup h3{margin:0;padding:9px 14px;border-bottom:2px solid var(--ink);font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.bup .go h3{background:#FBB401;color:#101316;border-bottom-color:#101316}.bup .no h3{background:#101316;color:#F4F4EF}
.bup ul{list-style:none;margin:0;padding:12px 14px 14px;display:grid;gap:8px;font-size:14.5px;line-height:1.45;color:var(--ink-2)}
.bup li{position:relative;padding-left:21px}.bup li b{color:var(--ink)}
.bup .go li::before{content:"";position:absolute;left:0;top:.38em;width:9px;height:9px;background:#FBB401;border:1.5px solid #101316}
.bup .no li::before{content:"\00D7";position:absolute;left:0;top:-.08em;font:800 19px/1 "Public Sans",sans-serif;color:#C42B1C}
:root[data-theme="dark"] .bup .no li::before{color:#FF6B5B}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .bup .no li::before{color:#FF6B5B}}
.bup-c{margin-top:auto;padding:10px 14px 14px;border-top:2px dashed var(--line)}
.bu #upload .cwarn{max-width:none;margin-top:16px}
.bu .cwarn code{background:#fff;color:#101316;border-color:#C9CFC7}
/* what you agree to */
.bag{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.bag li{padding:12px 14px 14px;border:2px solid var(--ink);border-top:8px solid #FBB401;background:var(--panel);min-width:0}
.bag b{display:block;margin-bottom:6px;font:800 21px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.bag p{margin:0;font-size:14.5px;line-height:1.5;color:var(--ink-2)}
/* turn it off, and the limits: a row each */
.blist{list-style:none;margin:0;padding:0;border:2px solid var(--ink);background:var(--panel)}
.blist li{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,2fr);border-top:2px solid var(--ink)}.blist li:first-child{border-top:0}
.blist b{padding:10px 14px;border-right:8px solid #FBB401;font:800 19px/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.blist span{padding:10px 14px;font-size:14.5px;line-height:1.5;color:var(--ink-2)}
.bu .cr-strip{grid-template-columns:repeat(6,minmax(0,1fr))}
.bu .cr-strip a{min-height:66px}
.bu .ctips li{border-left-width:8px}
@media (max-width:1280px){.bu .cr-strip{grid-template-columns:repeat(3,minmax(0,1fr))}.bag{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:1000px){.bwh li{grid-template-columns:80px minmax(0,1fr)}.bwh li>b{border-right:0}.bwh li>span:last-child{grid-column:2;padding-top:0}
 .bwh .to{grid-row:1/span 2}.bwh-f,.bup{grid-template-columns:minmax(0,1fr)}}
@media (max-width:760px){.br-g{grid-template-columns:minmax(0,1fr);gap:6px;padding:14px 14px 6px}.br-ax{grid-column:1}.br-l{margin-top:8px}
 .br-bar em,.br-t>em{font-size:27px}.blist li{grid-template-columns:minmax(0,1fr)}.blist b{border-right:0;border-left:8px solid #FBB401;padding-bottom:4px}.blist span{padding-top:2px}}
@media (max-width:560px){.bag{grid-template-columns:minmax(0,1fr)}.bu .cr-strip{grid-template-columns:repeat(2,minmax(0,1fr))}
 .bwh li{grid-template-columns:minmax(0,1fr)}.bwh .to{grid-row:auto;justify-items:start;padding:6px 14px;border-right:0;border-bottom:2px solid var(--ink)}.bwh li>span:last-child{grid-column:1}
 .br-t{min-height:60px}.br-bar{height:36px}.br-lanes{height:56px;background:repeating-linear-gradient(to bottom,#FBB401 0 1.5px,#101316 1.5px 2.25px)}}
@media (prefers-reduced-motion:reduce){.brace.go .br-bar,.brace.go .br-lanes,.brace.go .br-bar em,.brace.go .br-t>em{animation:none}}
"""

ABOUT_CSS = r"""
.ab .wrap{max-width:1180px;margin:0 auto;padding:34px 32px 56px}
.ab .eyebrow,.ab .flk{font:700 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--brand)}
/* the title block: who drew the plans */
.abhero{position:relative;display:grid;grid-template-columns:200px minmax(0,1fr) auto;gap:8px 34px;align-items:center;margin-right:6px;padding:40px 34px 0;border:2px solid var(--ink);box-shadow:6px 6px 0 var(--ink);background:var(--panel)}
.abhero::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;background:repeating-linear-gradient(-45deg,#FBB401 0 10px,#101316 10px 20px)}
.abadge{display:block;width:200px;height:200px;filter:drop-shadow(5px 6px 0 rgba(0,0,0,.28))}
.abhero h1{margin:8px 0 8px;font:800 clamp(44px,6vw,84px)/.9 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.abhero h1 b{font-weight:inherit;color:var(--brand)}
.abline{margin:0;font:700 12px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.ab .lede{margin:14px 0 0;max-width:60ch;font-size:18px;line-height:1.55;color:var(--ink)}
.abstamp{align-self:start;margin:14px 0 0;transform:rotate(5deg);padding:10px 14px 8px;border:4px double var(--brand);color:var(--brand);text-align:center;white-space:nowrap;font:800 40px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;text-transform:uppercase;letter-spacing:.04em}
.abstamp small{display:block;margin-top:6px;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em}
.abfoot{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:12px 16px;margin:26px -34px 0;padding:16px 34px 18px;border-top:2px dashed var(--line);background:var(--panel-2)}
.abfl{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.alinks{display:flex;flex-wrap:wrap;gap:12px}
.alink,.abjump,.abgo{display:inline-block;font:700 12px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:11px 14px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);text-decoration:none;box-shadow:3px 3px 0 var(--ink);transition:transform .12s,box-shadow .12s,background .12s}
.abjump,.abgo{background:#FBB401;color:#101316;border-color:#101316}
.abjump{margin-left:auto}
.alink:hover,.alink:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink);background:#FBB401;color:#101316}
.abjump:hover,.abjump:focus-visible,.abgo:hover,.abgo:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink);background:#FFC633}
.alink:active,.abjump:active,.abgo:active{transform:translate(1px,1px);box-shadow:1px 1px 0 var(--ink)}
/* a numbered section head, as on New here */
.absec{margin-top:58px;scroll-margin-top:18px}
.abh{display:flex;align-items:flex-end;gap:14px;padding-bottom:12px;border-bottom:2px solid var(--line)}
.abh .n{align-self:center;display:grid;place-items:center;min-width:44px;height:44px;padding:0 6px;background:#FBB401;color:#101316;font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.abh h2{margin:0;font:800 clamp(32px,4.6vw,46px)/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.abh .k{margin-left:auto;font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.abfix{margin:16px 0 0;font-size:18px;line-height:1.5;color:var(--ink)}
/* the systems as the floors of a building, oldest at the bottom: dates on the height gauge at the left, the newest floor carries the flag, the next one is only an outline */
.tower{--g:148px;position:relative;margin-top:26px;padding-right:6px}
.ttop{display:flex;align-items:flex-end;margin-left:var(--g)}
.tnext{flex:1;min-width:0;padding:14px 20px 16px;border:2px dashed var(--ink-3);border-bottom:0}
.tnext p{margin:6px 0 0;max-width:64ch;font-size:14.5px;line-height:1.5;color:var(--ink-2)}
.tnext .flk{color:var(--ink-3)}
.tflag{flex:none;width:132px;display:flex;justify-content:center}
.tflag .mark{height:56px;width:auto}
.floors{position:relative;list-style:none;margin:0;padding:0}
.floors::before{content:"";position:absolute;left:calc(var(--g) - 16px);top:0;bottom:0;width:2px;background:var(--ink-3)}
.fl{display:grid;grid-template-columns:var(--g) minmax(0,1fr)}
.fl .flw{position:relative;padding:22px 32px 0 0;text-align:right;font:700 10.5px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.fl .flw::after{content:"";position:absolute;right:0;top:28px;width:22px;height:2px;background:var(--ink-3)}
.fl.top .flw{color:var(--brand)}
.flc{position:relative;display:grid;grid-template-columns:96px minmax(0,1.2fr) minmax(0,1fr);border:6px solid var(--ink);border-bottom-width:0;border-left-width:6px;margin-left:-2px;background:var(--panel)}
.fl .flno{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;border-right:2px dashed var(--line);color:var(--ink-3);font:800 46px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.fl .flno small{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}
.fl .flb{padding:20px 24px 22px}
.fl h3{margin:0 0 12px;font:800 34px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.fl .flk{display:block;color:var(--ink-3)}
.fl p{margin:6px 0 0;font-size:15px;line-height:1.5;color:var(--ink);max-width:52ch}
.fl .flwhy{padding:20px 24px 22px;border-left:2px dashed var(--line);background:var(--panel-2)}
.fl .flwhy p{color:var(--ink-2)}
.fl .flurl{display:inline-block;margin-top:12px;font:700 11px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;text-transform:uppercase;color:var(--ink);text-underline-offset:3px}
.fl .flurl:hover{text-decoration-thickness:2px}
.fl.top .flc{background:#FBB401;color:#101316}
.fl.top h3,.fl.top p,.fl.top .flwhy p,.fl.top .flno,.fl.top .flurl{color:#101316}
.fl.top .flk{color:#4A3600}
.fl.top .flno,.fl.top .flwhy{border-color:rgba(16,19,22,.4)}
.fl.top .flwhy{background:#F0A800}
.fl.tbw .flb{opacity:.6}
.fl .tbwtag{position:absolute;right:12px;top:12px;font:700 9px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.1em;text-transform:uppercase;color:#C42B1C;border:1.5px dashed #C42B1C;padding:4px 6px;transform:rotate(3deg)}
.slab{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;margin-left:calc(var(--g) - 16px);margin-right:-6px;border:6px solid var(--ink);background:repeating-linear-gradient(-45deg,var(--panel-2) 0 8px,var(--panel) 8px 16px);padding:14px 20px}
.slab b{font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.slab span{font-size:14.5px;line-height:1.5;color:var(--ink-2)}
/* from who to try it: New here, the one paste, the repo */
.abtry{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:22px 34px;align-items:center;margin:26px 6px 0 0;padding:28px 34px 32px 28px;border:2px solid var(--ink);box-shadow:6px 6px 0 var(--ink);background:var(--panel)}
.abtp{margin:0;font-size:18px;line-height:1.5;color:var(--ink)}
.abacts{display:flex;flex-wrap:wrap;gap:12px 14px;margin-top:20px}
.abmeta{list-style:none;display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 0;padding:0}
.abmeta li{font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;padding:7px 9px;border:1.5px solid var(--ink-3);color:var(--ink-2)}
.abtr .tplate{margin:0!important}.abtr .tplate q{font-size:15px;line-height:1.6;padding:16px 18px 18px}
.abcap{margin:16px 0 0;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
@media (max-width:1180px){.abstamp{display:none}.abhero{grid-template-columns:160px minmax(0,1fr);gap:8px 26px}.abadge{width:160px;height:160px}
 .flc{grid-template-columns:84px minmax(0,1fr)}.fl .flwhy{grid-column:2;border-left:0;border-top:2px dashed var(--line);padding:14px 24px 18px}.fl.top .flwhy{border-color:rgba(16,19,22,.4)}.fl .flno{grid-row:span 2}
 .abtry{grid-template-columns:minmax(0,1fr)}}
@media (max-width:760px){.ab .wrap{padding:20px 16px 44px}
 .abhero{grid-template-columns:minmax(0,1fr);padding:30px 18px 0;box-shadow:4px 4px 0 var(--ink);margin-right:4px}.abadge{width:120px;height:120px}.abhero h1{margin-top:6px}.ab .lede{font-size:16.5px}
 .abfoot{margin:22px -18px 0;padding:14px 18px 16px}.abfl{flex-basis:100%}.abjump{margin-left:0}
 .absec{margin-top:42px}.abh .k{display:none}.abfix{font-size:16.5px}
 .tower{--g:0px;padding-right:0}.floors::before{display:none}.tnext{padding:12px 14px 14px}.tflag{width:84px}.tflag .mark{height:44px}
 .fl{grid-template-columns:minmax(0,1fr)}.fl .flw{padding:7px 12px;text-align:left;border:0;background:var(--ink);color:var(--ground)}.fl .flw::after{display:none}.fl.top .flw{color:#FBB401}
 :root[data-theme="light"] .fl.top .flw{color:#FBB401}
 .flc{grid-template-columns:58px minmax(0,1fr);margin-left:0}.fl .flno{font-size:32px}.fl .flno small{font-size:8px;letter-spacing:.1em}.fl .flb{padding:14px 14px 16px}.fl h3{font-size:28px;margin-bottom:10px}
 .fl .flwhy{padding:12px 14px 16px}.slab{margin:0;padding:12px 14px}
 .abtry{padding:20px 16px 22px;box-shadow:4px 4px 0 var(--ink);margin-right:4px}.abtp{font-size:16.5px}.abtr .tplate q{font-size:13px;padding:14px 12px 16px}}
@media (prefers-reduced-motion:reduce){.alink,.abjump,.abgo{transition:none}}
"""


# the Playbooks sheet: who does what. The roles come from METHOD.md section 0's table, the rules from each role's playbook.
def method_roles() -> dict:
    """METHOD.md section 0: role -> (does, never), each split into items at top-level commas."""
    text = (ROOT / "METHOD.md").read_text(encoding="utf-8")
    sec = re.search(r"^## 0 · Roles\s*\n(.*?)(?=^## )", text, re.S | re.M)
    if not sec:
        raise SystemExit("build_site: METHOD.md needs '## 0 · Roles' with its role table")

    def items(cell):
        out, depth, cur = [], 0, ""
        for ch in cell:
            depth += ch == "("
            depth -= ch == ")"
            if ch == "," and depth == 0:
                out.append(cur.strip())
                cur = ""
            else:
                cur += ch
        return [x for x in [*out, cur.strip()] if x]

    roles = {}
    for ln in sec.group(1).splitlines():
        m = re.match(r"^\|\s*\*\*(\w[\w ]*?)\*\*\s*\|(.*)\|(.*)\|\s*$", ln)
        if m:
            roles[m.group(1).lower()] = (items(m.group(2).strip()), items(m.group(3).strip()))
    for r in ("foreman", "builder", "master builder", "owner"):
        if r not in roles:
            raise SystemExit(f"build_site: METHOD.md section 0 has no row for {r}")
    return roles


# the Playbooks page in plain English: what each role does and each playbook section, short and without jargon.
# The playbooks' own text stays one click away ("Exact wording"). Each entry: ("p", intro) ("r", rule, why) ("a", question, aim)
# ("h", subheading) ("n", note) ("say", a line to send). PLAIN_HASH holds a hash of the source each entry was written from:
# when a playbook section changes, the build warns until the plain version is checked and its hash updated.
PLAIN_ROLES = {
    "foreman": (["Plans each job", "Settles every design question", "Writes every work order", "Reviews every change",
                 "Checks the builder's before-and-after test runs on disk", "Runs the inspection, in its own session", "Writes the repair work orders",
                 "Keeps the records"],
                ["Writes product code while the builder is building (unless you hand it over)"]),
    "builder": (["Sets up its own copy of the code", "Keeps the job file", "Runs the checks and saves their results", "Writes the code and its tests",
                 "Commits", "Fixes what the foreman accepts from each inspection", "Opens the PR when told"],
                ["Makes design decisions", "Explains away results it didn't expect", "Pushes or merges on its own"]),
    "master builder": (["Plans the job and builds it, in one session", "Writes the tests first, then the code",
                        "Has its plan read by every other model family before any code",
                        "Runs both inspections, read by fresh agents and by another model family", "Opens the PR and fixes the accepted findings",
                        "Does the foreman's end game: the ledger, the report, the close"],
                       ["Reviews its own work: every review is someone else's"]),
    "inspectors": (["Read the plan cold before any code: every model family but its author's", "Read every change after the build: up to nine fresh lens agents, one angle each, as the change calls for",
                    "Read it again from outside: a fresh session of a different model family", "Report findings, each with its evidence"],
                   ["Fix what they find, or edit the plan", "Decide what gets fixed: the foreman checks each finding, then accepts or rejects it"]),
    "owner": (["Give the /goal line (one job, a night shift, or a commission's grant), or say \"go\" live", "Paste the builder's pointers, unless the two sessions are linked",
               "Read the morning report, or watch the PR live", "Give your word for each act that needs it, up front in the goal or live (the list is in `RULES.md`)",
               "Under a commission, answer its check-ins, and walk the result at the end"],
              ["Choose between technical options. The foreman decides on evidence and writes down what it turned down"]),
}

PLAIN = {
    "i-reads": [
        ("p", "Three reads, then the pull request. Each one reports findings. None of them changes the work."),
        ("r", "**Before any code: the plan check.** Every model family but the plan author's reads the plan cold: two readers (`/f-plancheck`)", "nobody checks their own plan. One read per plan; a second only on your word"),
        ("r", "**After the build: the lens inspection.** Up to nine fresh review agents, one per angle the change calls for: tests, errors, types, code, comments, simplify, loose ends, migrations, instructions (`/f-inspect`)",
         "fresh eyes that saw none of the work. The foreman or the master builder runs them, so they count as fresh, not as independent"),
        ("r", "**After the build: the independent inspection.** A fresh session of a different model family reads the whole change (`/xreview`)",
         "the one read from outside the crew. It is never skipped because the lens inspection found nothing"),
        ("r", "**On the pull request: Greptile and CI.** Greptile reviews the pull request, three rounds at most; a fourth needs your word. CI runs everything again", "CI runs on a machine nobody in the job controls"),
        ("n", "Every finding is reproduced before it is accepted or rejected. Accepted fixes are built test-first, and a security or concurrency fix goes back to the reviewer who found it before the merge. "
              "A job you agree to run as QUICK skips the lens inspection; the independent inspection still runs."),
    ],
    "m-steps": [
        ("p", "A master builder job, step by step. Every check of a foreman and builder job stays; only the handoffs go."),
        ("r", "Set up: check the last job is closed and main's CI isn't red, then its own branch and job file", "a job never starts on an unfinished one"),
        ("r", "Plan, naming the tests it will write first and every file it will change", "there is no work order to hold it to the plan, so the plan does"),
        ("r", "Have the plan read by every other model family (`/f-plancheck`), and answer every finding before any code", "nobody checks their own plan"),
        ("r", "Build test-first, one commit per task", "each test fails before the code that makes it pass"),
        ("r", "Run the tests on the old code and the new, and compare them test by test", "shows anything it broke"),
        ("r", "Run the lens inspection with fresh agents that see only the diff, the plan and the ticket", "fresh eyes on every change"),
        ("r", "Run the independent inspection, in a fresh session of another model family", "the check it can't do itself"),
        ("r", "At the final head, the whole suite once, a page check in a browser for any screen it changed, then the acceptance ledger", "every requirement proven before the PR"),
        ("r", "Open the PR, fix what Greptile finds that it accepts, and wait for CI", "CI runs everything again on a machine nobody in the job controls"),
        ("r", "You merge; it writes the report and closes the job", "the next job starts from its records"),
    ],
    "f-before-you-plan": [
        ("p", "Get the facts straight before planning."),
        ("r", "Test what it knows about the project, then check the answers, and have another AI grade them too", "shows where its picture is wrong before that becomes a wrong plan"),
        ("r", "Count things itself. Don't trust the last session's notes", "notes go stale within hours"),
        ("r", "Read the ticket, and the scope of every ticket linked to it", "on one job, the deciding fact was in another ticket"),
        ("r", "Check the code before trusting the board", "a ticket can look ready while the work it depends on isn't done"),
    ],
    "f-planning": [
        ("p", "Make every decision before the builder starts."),
        ("r", "Decide every open question, and write down the options turned down", "the builder gets answers, not questions, and turned-down ideas don't come back"),
        ("r", "Check that every new name isn't already used", "in one project, every name a ticket proposed was taken"),
        ("r", "Find the risky parts first, security above all", "these are the planning mistakes that matter most"),
        ("r", "Have the plan read once by a fresh reviewer (`/f-plancheck`) before work order 2", "nobody else checks the foreman's plan"),
        ("r", "Write down what must not change", "the builder can't guess what's off-limits"),
    ],
    "f-writing-a-work-order": [
        ("p", "Before sending, the foreman ticks every box of the checklist at the top of the work order template, the one copy of it. In short:"),
        ("h", "What it says"),
        ("r", 'Say what "done" means, right at the top', "the builder can check itself against it"),
        ("r", "One outcome per task; a work order may carry one or several tasks", ""),
        ("r", "Every decision labelled and final", ""),
        ("r", "A decision settled earlier is one line and a pointer, never the whole argument again", ""),
        ("r", "Every command written out exactly", ""),
        ("r", "Pin the exact version of the code it starts from", ""),
        ("r", "Name the tests that must fail now and pass after", ""),
        ("r", "Include the list of bad inputs to test for", ""),
        ("r", "Run the existing tests before committing", ""),
        ("r", "Only ask for tests that can exist", "a real miss: a length test for a field with no length limit"),
        ("r", "List the only files the builder may read, and the exact lines to read first", "a repair reads only those lines and what calls them"),
        ("r", "Order no test run that a result already on disk covers", "never at the cost of a check the job needs"),
        ("r", "Name a quick check for any slow test file the builder will re-run", "or send that file to Burst"),
        ("r", "Several problems: group them by cause first", "security, privacy, race or must-have failures alone and first, the rest of one area together"),
        ("r", "For page changes, click through it in a real browser", "a text test doesn't prove a page works"),
        ("r", "For character or prompt text, describe what the owner wants in words, not a list of banned words", ""),
        ("r", 'Ask for one report: "Needs from the foreman" first, and a "Not confirmed" section', ""),
        ("h", "What it checks first"),
        ("r", "Try any claim about logs or libraries before writing it in", "a real miss: a library logged an error the plan didn't expect"),
        ("r", "Make sure every spot a probe looks for is still unique after the edit", "a real miss: a decision copied the very text a probe searched for"),
        ("r", "Check those spots again when the plan check changes a decision", ""),
        ("r", "Give each long test run a step of its own", "a step that runs too long loses its result"),
        ("r", "Read it once for contradictions", ""),
        ("h", "How it is handed over"),
        ("r", "Hand it over as a one-line pointer to the file, never pasted text", ""),
        ("r", "Never name the builder", ""),
        ("n", "Draft the next one or two while the current one runs. Each starts by checking the code is where it expects."),
    ],
    "f-reviewing-a-work-order": [
        ("p", "Check the work in this order, every time."),
        ("r", "Look at what changed on disk before reading the report", "slow test runs on this machine included"),
        ("r", "Prove the new tests fail on the old code and pass on the new", "the same setup holding the new code passes first, so a failure for the wrong reason never counts; a test that can't fail first is pinned by a mutation probe instead"),
        ("r", "Try to break the new code itself", ""),
        ("r", "Explain every change in the test results since last time", ""),
        ("r", "Write a separate note on any security code", ""),
        ("r", "Reproduce every problem before asking for a fix, and group them by cause", ""),
        ("r", "Say whether the builder should be switched, and why", ""),
        ("r", "Update the job file", ""),
        ("n", "Run its own experiments outside the project folder."),
    ],
    "f-when-the-builder-stops": [
        ("p", "A stop is a gift, not a failure. Check first whether it was the foreman's mistake."),
        ("r", "Make sure it hears about the stop", "you tell it, or, when the sessions are linked, its watcher wakes it"),
        ("r", "Check the disk first, then read the report", ""),
        ("r", "A test that fails for no clear reason: find out why. Never rerun it until it passes", ""),
        ("r", "A test it asked for that can't exist: fix the work order, keep the builder's work, note the mistake", ""),
        ("r", "An attempt to break the code that should have failed but passed: that's a missing test. Add it", ""),
        ("r", "A fix that's failed twice: the third try can go to 2 or 3 attempts in turn, and the tests pick the winner", "a model that failed twice tends to fail the same way"),
    ],
    "f-when-you-write-code-yourself": [
        ("p", "Only when you tell it to take over. The same rules apply."),
        ("r", "Run the existing tests before committing", "a foreman once committed first and broke four"),
        ("r", "Keep what other code relies on", "one fix dropped an error code other code needed"),
        ("r", "It can't approve its own fix. Security fixes always go back to the reviewer before the merge", ""),
        ("r", "Treat warnings as errors where they could leak input", ""),
        ("r", "No job numbers or job history in the code", "they mean nothing to the next reader; the history lives in git and the records"),
    ],
    "f-the-end-game": [
        ("p", "Before the merge."),
        ("r", "Test before and after the change: the builder runs it, the foreman checks it on disk and re-runs only what it doubts", ""),
        ("r", "The whole suite runs once here, at the very end, and again on CI", "repairs re-run only the tests they touch; with the Burst add-on it also runs after every work order"),
        ("r", "A test red on a clean main here but green on CI gets a fix job on the board, never a skip", "otherwise every job pays for it"),
        ("r", 'Reproduce every review comment before acting on it. Fix it now or reject it with a reason. No "later"', ""),
        ("r", "Run the inspection itself, then send the work to a reviewer from a different model family", "the builder never reviews its own work"),
        ("r", "Check the PR for any builder name", ""),
        ("r", "Automated review on every PR, at most three rounds, then stop for you", "your word to open the PR covers them; each fix re-runs the tests it touches, and CI runs the rest"),
        ("r", "Re-read the PR description against the final result before asking you to merge", ""),
    ],
    "f-talking-to-the-owner": [
        ("p", "How the foreman deals with you."),
        ("h", "How it decides"),
        ("r", "Decide on evidence. No menus of options", "you shouldn't have to judge technical choices"),
        ("r", "Once something is decided, it stays decided unless new evidence appears", ""),
        ("h", "When it needs your word"),
        ("r", "Ask you only for the acts listed in `RULES.md`", "everything else is its call"),
        ("r", 'A general "yes" approves the goal, not each act', "it asks again for each act that needs your word"),
        ("r", "A standing goal isn't your word for each act", 'it stops at "ready for your word"'),
        ("r", "Except an autonomous run you started: that covers every step of that one job. What goes red is repaired; it stops only on the conditions in RULES.md", ""),
        ("r", "Under a commission, one session, the Superintendent, is the foreman on every job of a board. It merges each job itself and tops out the board only on your words; a foreman finding its board held by a commission starts no job on it", ""),
        ("r", "Explain plainly before asking for your word", "twice in one job the owner had to ask why"),
        ("r", "Say plainly when it is asking you to switch builders", ""),
        ("h", "How it reports"),
        ("r", "Report exactly what happened, mistakes included", 'a foreman once said "nothing was pushed" when it had been'),
        ("r", "End every reply with a short status block", "so you, and it, always know where things stand"),
        ("h", "The jobs"),
        ("r", "You confirm the next job before it starts", ""),
        ("r", "When every job is done, it tops the board out and stops. The next head is always yours to pick, and so is the audit when it is due", "with jobs left, only your own words top it out"),
        ("r", "Every job starts with work order 1, research a ticket asks for too", "the audit the foreman runs between boards is its own paperwork, not a job"),
        ("r", "Every job gets merged, code or not", ""),
    ],
    "f-tool-hygiene": [
        ("p", "Small things that cost time."),
        ("r", "Count Windows line endings with the command that counts them right", ""),
        ("r", "Write text full of quotes with a file tool, not the shell", ""),
        ("r", "Ask Git for one version at a time, so each value is clear", ""),
        ("r", "Edit a published page from a fresh copy of it", ""),
        ("r", "Remove paid keys before setting other variables, or the command won't run", ""),
        ("r", "Never write a home-made wait loop. Use the ones provided", "a home-made one once read 0 every time"),
        ("r", "On Windows, read the Windows notes in `SETUP.md` first", ""),
    ],
    "f-your-own-scorecard": [
        ("p", "After each job, it grades itself as hard as it grades the builder."),
        ("a", "Work orders it had to correct because of its own mistake", "0"),
        ("a", "Real bugs that got past its reviews", "0"),
        ("a", "Committed before running the existing tests", "never"),
        ("a", "Claimed something it hadn't checked", "never"),
        ("a", "Work orders used, against its estimate", "within the estimate"),
        ("n", "The trend matters more than the number."),
    ],
    "b-before-the-job": [
        ("p", "Before work order 1."),
        ("r", "Run a setup check. Nothing starts until it says READY", ""),
        ("r", "Tell the foreman how the builder is reached", "every builder gets the same kind of work order"),
    ],
    "b-every-work-order": [
        ("p", "What every work order gives the builder."),
        ("r", "Answers, never questions", "judgment is a builder's weak spot"),
        ("r", "One or several tasks, each with its own commit and every check", "each outcome is checked on its own"),
        ("r", "Scripts are copied from a named template, then checked", ""),
        ("r", "The exact lines to read first; a repair reads only those", "re-reading whole documents cost hours on one job"),
        ("r", "While fixing, a test check of under about 30 seconds", "never a slow run over and over on this machine"),
        ("see", "The rest of what it carries: the foreman's work order checklist", "f-writing-a-work-order"),
        ("h", "What it reports"),
        ("r", "One report at the end, then stop", "survives a session that stops halfway"),
        ("r", "The report opens with what it needs from the foreman", "so a blocker isn't buried"),
        ("r", "Report only what it saw. No excuses for surprises", ""),
        ("r", "Evidence for every claim. A claim without it counts as not done", "saying it's done when it isn't is the most common failure"),
        ("r", 'A "Not confirmed" section, with where it looked', ""),
        ("r", "No job numbers or job history in the code", "the next reader never sees the records"),
        ("h", "Testing made thorough by rule"),
        ("r", "Every new line is tested, or has a reason not to be", ""),
        ("r", "Every safety check is tested by trying to break it, straight away", ""),
        ("r", "A standard list of six common gaps, checked every time", ""),
        ("r", "No test compares a fixed date with today's: freeze the clock", "it passes today and fails on its own later"),
        ("r", "The report lists what wasn't tested", ""),
        ("n", "Aim for about 8 or 9 work orders for a mid-sized ticket. Don't ask the builder to plan or review more: keep the thinking with the foreman. Rules that save time never skip a check."),
        ("h", "Bad inputs to test for"),
        ("r", "A missing field gives a clear error, never a default", ""),
        ("r", "A wrong type gives the same error", ""),
        ("r", "Hidden control characters in names are refused", ""),
        ("r", "Data that skipped the checks on the way in is checked again", ""),
        ("r", "An error never carries private data along with it", ""),
        ("r", "Only checked data is signed", ""),
    ],
    "b-handing-work-orders-over": [
        ("p", "A pointer, never pasted text."),
        ("r", "Never copy a work order out of the chat window", "it breaks long lines"),
        ("r", "Give the builder a one-line pointer instead", ""),
        ("say", "Read the file <path>, lines A to B only, and carry it out exactly as written."),
        ("r", "When the sessions are linked, the foreman sends the pointer itself", ""),
    ],
    "b-after-every-work-order": [
        ("p", "What happens after each one."),
        ("r", "Tell the foreman the work order is done", "linked sessions do this on their own"),
        ("r", "The foreman checks the disk first, then reads the report", ""),
        ("r", "It tries to break the new code and puts any problems in the next work order", "grouped by cause: security, privacy, race or must-have failures alone and first"),
    ],
    "b-when-to-switch-builders": [
        ("p", "Switch builders only if a review finds:"),
        ("r", "A security problem", ""),
        ("r", "A repeat of something the work order warned about", ""),
        ("n", "Everyday test gaps are normal and get fixed in the next work order. Switching costs nothing, because each work order stands alone. When the foreman writes a new setup check, it is asking you to switch."),
    ],
    "b-what-the-builder-is-given": [
        ("p", "What to give the builder."),
        ("r", "Good at: settled designs, clear tests, small focused changes", ""),
        ("r", "Watch closely: anything touching logins, credentials or data leaving the service", ""),
        ("r", "Not its job: scoping, planning, choosing between designs", ""),
    ],
}

PLAIN_HASH = {
    "i-job": "d0427f069b",
    "i-reads": "d0427f069b",
    "m-job": "01bdcc9b77",
    "m-steps": "2c59b0fffa",
    "f-job": "b3cac87d49",
    "f-before-you-plan": "ac3f147d05",
    "f-planning": "cc9465b88d",
    "f-writing-a-work-order": "3231fdc371",
    "f-reviewing-a-work-order": "9e97236b8e",
    "f-when-the-builder-stops": "d1edcf2ed4",
    "f-when-you-write-code-yourself": "61b8d8eec9",
    "f-the-end-game": "db4b494c3d",
    "f-talking-to-the-owner": "978428fbc8",
    "f-tool-hygiene": "9f36e5fffc",
    "f-your-own-scorecard": "1aac6f628f",
    "b-job": "ffc33f1ee4",
    "b-before-the-job": "c986d78075",
    "b-every-work-order": "0ecf1f8625",
    "b-handing-work-orders-over": "78a50f75cb",
    "b-after-every-work-order": "fe14f6a98e",
    "b-when-to-switch-builders": "91e3942981",
    "b-what-the-builder-is-given": "e2b46bedc2",
    "y-job": "3ef2917545",
}


def plain_html(entries):
    """A plain section: an intro line, numbered rules (restarting under each subheading), notes and lines to send."""
    out, rules, n = [], [], 0

    def flush():
        if rules:
            out.append('<ol class="rl">' + "".join(rules) + "</ol>")
            rules.clear()

    for e in entries:
        k = e[0]
        if k in ("r", "a"):
            n += 1
            label = "Aim for" if k == "a" else ("Real miss" if e[2].startswith("a real miss: ") else "Why")
            why = e[2][len("a real miss: "):] if label == "Real miss" else e[2]
            cls = "rm" if label == "Real miss" else "rw"
            rules.append(f'<li><span class="rn">{n:02d}</span><div><div class="rr">{inline(e[1])}</div>'
                         + (f'<div class="{cls}"><b>{label}</b><span>{inline(why)}</span></div>' if why else "") + "</div></li>")
            continue
        flush()
        if k == "p":
            out.append(f'<p class="lead">{inline(e[1])}</p>')
        elif k == "h":
            out.append(f'<h3 class="sub">{esc(e[1])}</h3>')
            n = 0
        elif k == "n":
            out.append(f'<p class="nt">{inline(e[1])}</p>')
        elif k == "see":
            out.append(f'<p class="nt see"><a href="#{e[2]}" data-open="{e[2]}">{esc(e[1])} &rarr;</a></p>')
        elif k == "say":
            out.append(f'<div class="say"><b>Send exactly</b><code>{esc(e[1])}</code></div>')
    flush()
    return "".join(out)


def plain_check(sources):
    """sources: {page id: source text}. Every page needs a plain version; a changed source warns until re-checked."""
    import hashlib
    missing = [k for k in sources if k not in PLAIN and not k.endswith("-job")]
    if missing:
        raise SystemExit(f"build_site: no plain version for playbook section(s) {missing}: add them to PLAIN")
    if os.environ.get("PLAIN_REHASH"):  # PLAIN_REHASH=1 prints the current hashes, to paste into PLAIN_HASH after a re-check
        print("PLAIN_HASH = " + repr({k: hashlib.sha1(s.encode("utf-8")).hexdigest()[:10] for k, s in sources.items()}))
    stale = [k for k, s in sources.items() if PLAIN_HASH.get(k) != hashlib.sha1(s.encode("utf-8")).hexdigest()[:10]]
    if stale:
        print(f"WARN plain wording may be stale for {stale}: re-read those playbook sections, update PLAIN, then the hashes in PLAIN_HASH")
    return {k: hashlib.sha1(s.encode("utf-8")).hexdigest()[:10] for k, s in sources.items()}


def reader_html(blocks):
    """A playbook section for the reader. Rule tables, checklists, steps and lists all become one numbered rule list;
    a bracketed 'a real miss' is lifted out under its rule; prose after the rules becomes a note; a line that is only
    code is shown as a line to copy. Returns (html, how many numbered rules)."""
    out, rules, n, total, seen_rule = [], [], 0, 0, False

    def rule(text, why="", label="Why"):
        nonlocal n, total
        n += 1
        total += 1
        miss = PB_MISS.search(text)
        if miss:
            text = PB_MISS.sub("", text)
        return (f'<li><span class="rn">{n:02d}</span><div><div class="rr">{inline(text)}</div>'
                + (f'<div class="rw"><b>{esc(label)}</b><span>{inline(why)}</span></div>' if why else "")
                + (f'<div class="rm"><b>Real miss</b><span>{inline(miss.group(1))}</span></div>' if miss else "") + "</div></li>")

    def flush():
        if rules:
            out.append('<ol class="rl">' + "".join(rules) + "</ol>")
            rules.clear()

    for k, ls in blocks:
        if k == "table":
            rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in ls if not re.match(r"^\|[\s|:-]+\|$", ln.strip())]
            head, body = rows[0], rows[1:]
            if len(head) == 2 and all(len(r) == 2 for r in body):
                label = "Aim for" if head[1].lower().startswith("aim") else "Why"
                rules.extend(rule(r[0], r[1], label) for r in body)
                seen_rule = True
                continue
            flush()
            out.append(PBK.render_block(k, ls))
            seen_rule = True
            continue
        if k in ("check", "steps", "bullets"):
            rules.extend(rule(ln[6:] if k == "check" else re.sub(r"^\d+\. ", "", ln) if k == "steps" else ln[2:]) for ln in ls)
            seen_rule = True
            continue
        flush()
        if k == "h3":
            out.append(PBK.render_block(k, ls))
            seen_rule, n = False, 0
            continue
        for ln in ls:
            if re.fullmatch(r"`[^`]+`", ln.strip()):
                out.append(f'<div class="say"><b>Send exactly</b><code>{esc(ln.strip()[1:-1])}</code></div>')
            elif seen_rule:
                out.append(f'<p class="nt">{inline(ln)}</p>')
            else:
                out.append(f"<p>{inline(ln)}</p>")
    flush()
    return "".join(out), total

REQ_JS = r"""<script>(function(){var r=document.getElementById("req"),kc=document.getElementById("check");if(!r||!kc)return;r.classList.add("js");
var K="to-kit-2",have={},boxes=[].slice.call(kc.querySelectorAll("input[type=checkbox]")),rows=[].slice.call(r.querySelectorAll(".rt[data-k]")),
 res=kc.querySelector(".kc-res"),num=res.querySelector(".kc-n"),bar=res.querySelector(".kc-bar i"),msg=res.querySelector(".kc-msg"),miss=res.querySelector(".kc-miss"),
 go=kc.querySelector(".kc-go"),goh=go.querySelector(".kc-goh span"),was=-1;
try{have=JSON.parse(localStorage.getItem(K)||"{}")||{}}catch(e){have={}}
function save(){try{localStorage.setItem(K,JSON.stringify(have))}catch(e){}}
function bay(b){return boxes.filter(function(x){return x.dataset.bay===b})}
function left(b){return bay(b).filter(function(x){return !x.checked})}
function names(a){return a.map(function(x){return x.dataset.name})}
function paint(){boxes.forEach(function(x){x.checked=!!have[x.value]});
 rows.forEach(function(x){x.classList.toggle("have",!!have[x.dataset.k])});
 var need=bay("need"),nl=left("need"),got=need.length-nl.length,all=!nl.length;
 num.textContent=got;bar.style.width=(100*got/need.length)+"%";
 ["later","night"].forEach(function(b){var t=bay(b),l=left(b),m=res.querySelector('.kc-m[data-bay="'+b+'"]');m.querySelector("b").textContent=(t.length-l.length)+" / "+t.length;m.classList.toggle("full",!l.length)});
 miss.innerHTML="";nl.forEach(function(x){var li=document.createElement("li"),a=document.createElement("a");a.href="#k-"+x.value;a.textContent=x.dataset.name;li.appendChild(a);miss.appendChild(li)});
 miss.hidden=all||!got&&!boxes.some(function(x){return x.checked});
 var t;if(all){var l=names(left("later")),n=left("night").length;
   t="You have what a first job needs. Paste the line below."+(l.length?" Add after setup: "+l.join(", ")+".":"")+(n?" Orca comes in when you want it to run without you.":"")}
 else if(miss.hidden)t="Tick what you already have. Five tools get a first job started.";
 else t="Still to get, "+nl.length+" of "+need.length+":";
 msg.textContent=t;kc.classList.toggle("done",all);
 goh.textContent=all?"Cleared. One paste":"Then, one paste";
 if(all&&was>=0&&was<need.length)kc.classList.add("fresh");if(!all)kc.classList.remove("fresh");was=got}
boxes.forEach(function(x){x.addEventListener("change",function(){have[x.value]=x.checked;save();paint()})});
kc.querySelector(".kc-reset").addEventListener("click",function(){have={};save();paint();boxes[0].focus()});
paint()})()</script>"""

REQ_CSS = r"""
/* Requirements: the kit check (a checklist in the home rack's three bays, and a pass that fills), then every tool on a schedule
   keyed the way the home page's My setup is (needed to start, add after setup, for unattended runs, mine) */
.rq{padding-bottom:48px}
.rq .rhead2{padding-bottom:6px}
.rq .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.kc .lg,.sch .lg{flex:none;display:grid;place-items:center;border:2px solid #101316;background:#fff}
.kc .lg.mono svg path,.sch .lg.mono svg path{fill:#101316}
.kc .lg.img,.sch .lg.img{overflow:hidden}.kc .lg.img img,.sch .lg.img img{display:block;width:100%;height:100%}.sch .lg .pi{fill:#111}
.sch .lg.ini{font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;color:#fff}
/* the kit check */
.kc{position:relative;margin-top:26px;border:3px solid var(--ink);background:var(--panel);box-shadow:6px 6px 0 var(--ink);margin-right:6px}
.kc-h{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;padding:14px 20px;border-bottom:3px solid var(--ink);
 background:linear-gradient(var(--panel),var(--panel)) padding-box}
.kc-h::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;background:repeating-linear-gradient(-45deg,#FBB401 0 12px,#101316 12px 24px);border-bottom:2px solid #101316}
.kc-h{padding-top:26px}
.kc-h .al{flex:none;background:#101316;color:#FBB401;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:8px 9px}
.kc-h h2{margin:0;font:800 34px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.005em}
.kc-h p{margin:0 0 0 auto;font-size:14.5px;color:var(--ink-2)}
.kc-b{display:grid;grid-template-columns:minmax(0,1fr) 318px;gap:0}
.kc-bays{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:16px;padding:20px;align-content:start}
.kc-bay{margin:0;padding:0 12px 12px;min-width:0;border:2px solid var(--ink);background:var(--ground);box-shadow:3px 3px 0 var(--ink)}
.kc-bay.need{grid-column:1/-1}
.kc-bay.later{border-style:dashed;box-shadow:none}
.kc-bay.night{background:#14203A;border-color:#101316;box-shadow:3px 3px 0 #FBB401}
.kc-bay legend{float:left;width:calc(100% + 24px);margin:0 -12px 12px;padding:8px 12px;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;background:#101316;color:#FBB401}
.kc-bay legend+*{clear:both}
.kc-bay legend b{font:700 11px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.kc-bay legend small{font:500 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;color:#9AA3AB}
.kc-bay.later legend{background:transparent;color:var(--ink);border-bottom:2px dashed var(--ink)}.kc-bay.later legend small{color:var(--ink-3)}
.kc-bay ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:10px}
.kc-bay.later ul,.kc-bay.night ul{flex-direction:column}
.kc-bay li{display:flex;flex:1 1 auto;min-width:0}
.kc-i{position:relative;flex:1;display:flex;align-items:center;gap:10px;min-height:48px;padding:6px 14px 6px 8px;border:2px solid var(--ink);background:var(--panel);cursor:pointer;
 font:600 14.5px/1.25 "Public Sans",system-ui,sans-serif;color:var(--ink);transition:background .15s,transform .12s,box-shadow .12s}
.kc-bay.night .kc-i{background:#0E1626;border-color:#3A4C6E;color:#F4F4EF}
.kc-i:hover{transform:translate(-1px,-1px);box-shadow:3px 3px 0 var(--ink)}.kc-bay.night .kc-i:hover{box-shadow:3px 3px 0 #FBB401}
.kc-i input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer}
.kc-i .bx{flex:none;width:24px;height:24px;display:grid;place-items:center;border:2px solid currentColor;background:var(--ground)}
.kc-bay.night .kc-i .bx{background:#14203A}
.kc-i .bx svg{width:16px;height:16px;fill:none;stroke:#101316;stroke-width:3.2;stroke-linecap:square;stroke-dasharray:24;stroke-dashoffset:24;transition:stroke-dashoffset .2s .03s}
.kc-i .lg{width:30px;height:30px;border-width:1.5px}.kc-i .lg svg{width:18px;height:18px}.kc-i .lg.img img{width:100%;height:100%}
.kc-bay .kc-i input:checked~.bx{background:#3FAE6A;border-color:#101316}.kc-i input:checked~.bx svg{stroke-dashoffset:0}
.kc-i:has(input:checked){background:color-mix(in srgb,#3FAE6A 16%,var(--panel));border-color:#1E7B4A;box-shadow:3px 3px 0 #1E7B4A}
.kc-bay.night .kc-i:has(input:checked){background:#12301F;border-color:#3FAE6A;box-shadow:3px 3px 0 #3FAE6A}
.kc-i .ring{position:absolute;inset:-5px;pointer-events:none}.kc-i input:focus-visible~.ring{outline:3px solid var(--focus)}
.kc-note{grid-column:1/-1;margin:0;font-size:13px;line-height:1.5;color:var(--ink-3)}
.kc-note code{font-size:.92em}
/* the pass */
.kc-res{position:relative;display:flex;flex-direction:column;border-left:3px solid var(--ink);background:#F4F4EF;color:#101316;overflow:hidden}
.kc-ph{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:12px 16px;background:#1E5BB0;color:#fff;border-bottom:3px solid #101316;font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
.kc-ph::before,.kc-ph::after{content:"";flex:none;width:9px;height:9px;border-radius:50%;background:#F4F4EF;border:2px solid #101316}
.kc-ph span{margin-right:auto}
.kc-pb{position:relative;flex:1;display:flex;flex-direction:column;padding:16px 18px 16px}
.kc-k{font:700 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#5B6368}
.kc-count{margin:4px 0 10px;font:800 64px/.95 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em}
.kc-count b{font:inherit}.kc-count i{font-style:normal;color:#8A9096}
.kc-bar{height:16px;border:2px solid #101316;background:#E2E4E1}
.kc-bar i{display:block;height:100%;width:0;background:repeating-linear-gradient(-45deg,#FBB401 0 7px,#101316 7px 14px);transition:width .45s cubic-bezier(.3,.7,.3,1)}
.kc.done .kc-bar i{background:#3FAE6A}
.kc-msg{margin:12px 0 0;font-size:14px;line-height:1.45;font-weight:600;color:#101316}
.kc-miss{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px}.kc-miss[hidden]{display:none}
.kc-miss a{display:block;padding:4px 8px;border:2px solid #101316;background:#FBB401;color:#101316;font:700 11px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;text-decoration:none}
.kc-miss a:hover{background:#101316;color:#FBB401}
.kc-miss a:focus-visible,.kc-reset:focus-visible{outline:3px solid #1E5BB0;outline-offset:2px}
.kc-ms{list-style:none;margin:0;padding:16px 0 14px;display:grid;gap:8px}
.kc-m{display:flex;align-items:center;gap:8px;padding:7px 9px;border:2px dashed #101316;font:600 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:#30363B}
.kc-m[data-bay="night"]{border-style:solid;background:#14203A;color:#F4F4EF;box-shadow:2px 2px 0 #FBB401}
.kc-m b{margin-left:auto;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.03em;white-space:nowrap}
.kc-m.full b::after{content:"";display:inline-block;width:11px;height:6px;margin:0 0 4px 7px;border-left:3px solid #3FAE6A;border-bottom:3px solid #3FAE6A;transform:rotate(-45deg)}
.kc-pf{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:auto;padding-top:10px;border-top:2px dashed #9AA29C;font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:#5B6368}
.kc-reset{background:none;border:0;padding:2px 0;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:#5B6368;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.kc-stamp{position:absolute;right:12px;top:14px;padding:6px 10px;border:3px solid #1E7B4A;color:#1E7B4A;background:rgba(244,244,239,.86);font:800 19px/.95 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;text-transform:uppercase;text-align:center;transform:rotate(-10deg) scale(.6);opacity:0;transition:opacity .2s,transform .2s}
.kc.done .kc-stamp{opacity:1;transform:rotate(-10deg) scale(1)}
.kc.fresh .kc-stamp{animation:kcstamp .45s cubic-bezier(.3,1.5,.5,1)}
@keyframes kcstamp{0%{transform:rotate(-10deg) scale(2.4);opacity:0}100%{transform:rotate(-10deg) scale(1);opacity:1}}
/* the one paste */
.kc-go{display:grid;grid-template-columns:minmax(0,270px) minmax(0,1fr);gap:16px 24px;align-items:center;padding:20px 26px 24px 20px;border-top:3px solid var(--ink);background:var(--panel-2)}
.kc-goh{margin:0;font:800 26px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.kc-goh b{display:inline-grid;place-items:center;width:30px;height:30px;margin-right:10px;background:#FBB401;color:#101316;border:2px solid #101316;font:inherit;font-size:20px;vertical-align:2px}
.kc-got{margin:8px 0 0;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.kc-go .tplate{margin:0!important}.kc-go .tplate q{font-size:15px;line-height:1.6;padding:16px 18px 18px}
.kc.done .kc-go .tplate{box-shadow:6px 6px 0 #3FAE6A}
.rq:not(.js) .kc-dyn{display:none}
.rq:not(.js) .kc-nojs{display:block}.kc-nojs{display:none;margin:0;font-size:14px;line-height:1.5}
/* the schedule */
.sch{margin-top:34px;border:3px solid var(--ink);background:var(--panel)}
.sch-h{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 24px;padding:16px 20px;border-bottom:3px solid var(--ink)}
.sch-h h2{margin:0;font:800 30px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.sch-h h2 small{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;vertical-align:middle;margin-left:8px;padding:5px 7px;background:#3FAE6A;color:#101316;white-space:nowrap}
.sch-key{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 18px;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.sch-key li{display:inline-flex;align-items:center;gap:7px}
.sch-key li::before,.rt-k::before{content:"";flex:none;width:18px;height:12px;border:2px solid var(--ink);background:var(--ground)}
.sch-key .need::before,.rt.need .rt-k::before{box-shadow:2px 2px 0 var(--ink)}
.sch-key .later::before,.rt.later .rt-k::before{border-style:dashed}
.sch-key .night::before,.rt.night .rt-k::before{background:#14203A;border-color:#101316;box-shadow:2px 2px 0 #FBB401}
.sch-key .mine::before,.rt.mine .rt-k::before{background:linear-gradient(90deg,#FBB401 0 6px,var(--ink) 6px 8px,var(--ground) 8px)}
.sch-row{display:grid;grid-template-columns:196px minmax(0,1fr);border-top:3px solid var(--ink);scroll-margin-top:14px}
.sch-h+.sch-row{border-top:0}
.sch-l{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 10px;align-content:start;padding:18px 14px 18px 20px;border-right:2px solid var(--ink);background:var(--panel-2)}
.sch-l>span{width:28px;height:28px;display:grid;place-items:center;background:#FBB401;color:#101316;border:2px solid #101316;font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif}
.sch-l h3{margin:0;align-self:center;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink)}
.sch-l p{grid-column:1/-1;margin:0;font-size:13px;line-height:1.45;color:var(--ink-2)}.sch-l p b{color:var(--ink)}
.sch-l .cnt{grid-column:1/-1;margin-top:4px;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.sch-c{min-width:0}
.rts{list-style:none;margin:0;padding:0}
.rt{position:relative;display:grid;grid-template-columns:232px minmax(0,1fr);gap:8px 22px;align-items:start;padding:16px 20px 16px 18px;scroll-margin-top:14px}
.rt+.rt{border-top:2px dashed var(--line)}
.rt:target{background:color-mix(in srgb,#FBB401 12%,transparent)}
.chip{position:relative;display:grid;grid-template-columns:38px minmax(0,1fr);grid-template-rows:1fr auto auto 1fr;column-gap:10px;min-height:54px;padding:6px 10px 6px 6px;border:2px solid var(--ink);background:var(--ground);color:var(--ink)}
.chip .lg{grid-row:1/-1;align-self:center;width:38px;height:38px}.chip .lg svg{width:23px;height:23px}
.chip b{grid-row:2;font:800 18px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase}
.chip>span:not(.lg){grid-row:3;margin-top:3px;font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.03em;text-transform:uppercase;color:var(--ink-3)}
.need>.chip,.chip.need{box-shadow:3px 3px 0 var(--ink)}
.later>.chip,.chip.later{border-style:dashed}
.night>.chip,.chip.night{background:#14203A;border-color:#101316;color:#F4F4EF;box-shadow:3px 3px 0 #FBB401}.night>.chip>span:not(.lg){color:#B7C3DA}
.mine>.chip,.chip.mine{padding-left:14px;background:linear-gradient(90deg,#FBB401 0 6px,var(--ink) 6px 8px,transparent 8px),var(--ground)}
.rt-d{min-width:0;font-size:14.5px;line-height:1.55;color:var(--ink-2)}
.rt-d p{margin:0}.rt-d p+p,.rt-d ul+p{margin-top:6px}
.rt-d a{color:var(--ink);font-weight:600;text-underline-offset:3px}
.rt-k{display:flex;align-items:center;gap:8px;margin:0 0 6px!important;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.rt-k em{font-style:normal;font-weight:500;letter-spacing:.06em;color:var(--ink-3)}
.rt-d ul{margin:6px 0 0;padding:0;list-style:none;display:grid;gap:4px}
.rt-d ul li{position:relative;padding-left:18px}
.rt-d ul li::before{content:"";position:absolute;left:1px;top:.62em;width:8px;height:8px;background:#FBB401;border:1.5px solid var(--ink)}
.rt-d .alt{margin-top:10px;padding:9px 12px;border-left:4px solid #F07D1A;background:var(--panel-2);font-size:13.5px;line-height:1.5}
.rt-d .alt b{color:var(--ink)}
.rt-have{display:none;position:absolute;right:-9px;top:-9px;width:24px;height:24px;place-items:center;background:#3FAE6A;border:2px solid #101316}
.rt-have svg{width:14px;height:14px;fill:none;stroke:#101316;stroke-width:3.4;stroke-linecap:square}
.rt.have .rt-have{display:grid}
/* builders: where one runs, then my picks, small */
.bld{padding:18px 20px 20px 18px}
.bld>p{margin:0;max-width:74ch;font-size:14.5px;line-height:1.55;color:var(--ink-2)}.bld>p b{color:var(--ink)}
.bld h4{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:18px 0 10px;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.bld h4 small{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;padding:4px 6px;background:#FBB401;color:#101316;border:1.5px solid #101316}
.bld h4 small.q{background:none;border:0;padding:0;font-weight:500;letter-spacing:.06em;color:var(--ink-3)}
.hns{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:2px solid var(--ink);background:var(--ground)}
.hns li{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 10px;align-content:start;padding:12px 14px}
.hns li+li{border-left:2px dashed var(--line)}
.hns .lg{width:32px;height:32px;grid-row:1/span 2;border-width:1.5px}.hns .lg svg{width:19px;height:19px}
.hns b{align-self:end;font:800 17px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.hns small{font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3)}
.hns p{grid-column:1/-1;margin:4px 0 0;font-size:13px;line-height:1.45;color:var(--ink-2)}
.picks{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.picks .chip.any{border-style:dashed;background:none}
/* runs on, make it yours */
.rfoot{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:20px;margin-top:26px}
.rfoot h2{margin:0 0 10px;font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.runs{display:flex;flex-direction:column;border:3px solid var(--ink);background:var(--panel);padding:18px 20px 16px;scroll-margin-top:14px}
.runs p{margin:0 0 10px;font-size:15px;line-height:1.5;color:var(--ink-2)}.runs p b{color:var(--ink)}
.runs .os{list-style:none;margin:2px 0 14px;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.runs .os li{display:inline-flex;align-items:center;gap:8px;padding:4px 10px 4px 4px;border:2px solid var(--ink);background:var(--ground);font:700 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--ink)}
.runs .os .lg{width:26px;height:26px;display:grid;place-items:center;border:1.5px solid #101316;background:#fff}.runs .os .lg svg{width:16px;height:16px}
.runs .rcloud{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:auto 0 0;padding-top:12px;border-top:2px dashed var(--line);font-weight:600}
.runs .rcloud b{flex:none;padding:5px 8px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#FBB401;color:#101316;border:2px solid #101316}
.runs .rcloud a{color:var(--ink);text-underline-offset:3px}
.yours{display:flex;flex-direction:column;align-items:flex-start;justify-content:center;border:3px solid #101316;background:#1E7B4A;color:#F4F4EF;padding:18px 20px 20px;box-shadow:5px 5px 0 var(--ink)}
.yours h2{font-size:34px}.yours p{margin:0 0 18px;font-size:16.5px;line-height:1.5;max-width:30ch}
.yours a{padding:10px 14px;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 #101316;font:700 12px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;text-decoration:none;transition:transform .12s,box-shadow .12s}
.yours a:hover,.yours a:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 #101316}
.rq #addon{margin-top:34px;scroll-margin-top:14px}
/* Windows notes */
.wn{margin-top:34px;border:3px solid var(--ink);background:var(--panel);scroll-margin-top:14px}
.wn-h{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;padding:14px 20px;border-bottom:3px solid var(--ink)}
.wn-h .lg{width:34px;height:34px;display:grid;place-items:center;border:2px solid #101316;background:#fff}.wn-h .lg svg{width:20px;height:20px}
.wn-h h2{margin:0;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.wn-h small{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:5px 7px;border:2px dashed var(--ink);color:var(--ink)}
.wn-h p{margin:0 0 0 auto;font-size:13.5px;color:var(--ink-2)}
.wn ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.wn li{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;align-content:start;padding:16px 20px 18px;border-top:2px dashed var(--line)}
.wn li:nth-child(-n+2){border-top:0}.wn li:nth-child(odd){border-right:2px dashed var(--line)}
.wn li>span{grid-row:1/span 3;width:30px;height:30px;display:grid;place-items:center;background:#101316;color:#FBB401;font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif}
.wn li b{align-self:center;font:800 19px/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.wn li p{margin:0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.wn li .fix{margin-top:6px;padding-left:10px;border-left:4px solid #3FAE6A;color:var(--ink)}
.wn li .fix i{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);margin-right:6px}
.wn code{overflow-wrap:anywhere}
@media (max-width:1180px){.picks{grid-template-columns:repeat(3,minmax(0,1fr))}.rt{grid-template-columns:210px minmax(0,1fr);gap:8px 18px}}
@media (max-width:1040px){.kc-b{grid-template-columns:minmax(0,1fr)}.kc-res{border-left:0;border-top:3px solid var(--ink)}.kc-ms{grid-template-columns:repeat(2,minmax(0,1fr))}
 .kc-go{grid-template-columns:minmax(0,1fr)}.kc-h p{margin-left:0;flex-basis:100%}.kc-stamp{right:30px}
 .sch-row{grid-template-columns:minmax(0,1fr)}.sch-l{border-right:0;border-bottom:2px dashed var(--line);padding:14px 16px}.sch-l p{grid-column:2}.sch-l .cnt{grid-column:2}}
@media (max-width:760px){.kc{box-shadow:4px 4px 0 var(--ink);margin-right:4px}.kc-h{padding:24px 14px 12px}.kc-h h2{font-size:28px}.kc-bays{padding:14px;gap:14px}.kc-go{padding:16px 18px 20px 14px}.kc-go .tplate q{font-size:13px;padding:14px 12px 16px}.kc-goh{font-size:23px}
 .sch-h{padding:14px}.rt{grid-template-columns:minmax(0,1fr);padding:14px}.rt>.chip{max-width:300px}.bld{padding:14px}
 .picks{grid-template-columns:repeat(2,minmax(0,1fr))}.hns{grid-template-columns:minmax(0,1fr)}.hns li+li{border-left:0;border-top:2px dashed var(--line)}
 .rfoot{grid-template-columns:minmax(0,1fr)}.wn ol{grid-template-columns:minmax(0,1fr)}.wn li:nth-child(n){border-top:2px dashed var(--line);border-right:0;padding:14px}.wn li:first-child{border-top:0}
 .wn-h{padding:12px 14px}.wn-h p{margin-left:0;flex-basis:100%}}
@media (max-width:560px){.kc-bays{grid-template-columns:minmax(0,1fr)}.kc-bay.need ul{flex-direction:column}.kc-count{font-size:52px}.kc-ms{grid-template-columns:minmax(0,1fr)}
 .picks{grid-template-columns:minmax(0,1fr)}.rt>.chip{max-width:none}.sch-h h2{font-size:26px}}
@media (prefers-reduced-motion:reduce){.kc.fresh .kc-stamp{animation:none}.kc-i,.kc-i .bx svg,.kc-bar i,.yours a{transition:none}}
"""

# Who does what: the three role tabs read as a choice, like the job modes on the front page: a radio dot, one selected look
ROLES_CSS = r"""
.wrap{max-width:1240px;margin:0 auto;padding:0 32px}
.rhead2{padding:26px 0 0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 40px;align-items:end}
.rhead2 .eyebrow{grid-column:1/-1;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--brand)}
.rhead2 h1{margin:0;font:800 clamp(40px,5vw,64px)/.9 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase}
.rhead2 .lede{margin:0;max-width:64ch;color:var(--ink-2);font-size:15.5px;line-height:1.5}
.tabs{display:flex;align-items:stretch;gap:10px;margin-top:20px}
.tab{display:flex;align-items:center;gap:12px;padding:9px 16px 9px 12px;border:3px solid var(--ink);background:var(--panel);color:var(--ink);cursor:pointer;font:inherit;text-align:left;
 box-shadow:5px 5px 0 var(--ink);transition:transform .12s,box-shadow .12s,background .15s}
.tab:not([aria-selected="true"]):hover,.tab:not([aria-selected="true"]):focus-visible{transform:translate(-2px,-2px);box-shadow:7px 7px 0 var(--ink);background:var(--panel-2)}
.tab:not([aria-selected="true"]):active{transform:translate(3px,3px);box-shadow:2px 2px 0 var(--ink)}
.tab svg{width:38px;height:38px;flex:none}
.tab b{display:block;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.tab span span{display:block;margin-top:2px;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;opacity:.7}
.tab:hover{border-color:var(--hivis)}
.tab.f[aria-selected="true"]{background:#F4F4EF;color:#101316;border-color:#101316}
.tab.b[aria-selected="true"]{background:#FBB401;color:#101316;border-color:#101316}
.tab.y[aria-selected="true"]{background:#F4F4EF;color:#101316;border-color:#101316}
.tab.m[aria-selected="true"]{background:#F07D1A;color:#101316;border-color:#101316}
:root[data-theme="dark"] .tab.y:not([aria-selected="true"]) svg{filter:invert(.92)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .tab.y:not([aria-selected="true"]) svg{filter:invert(.92)}}
.tab[aria-selected="true"]{transform:translate(5px,5px);box-shadow:inset 0 -5px 0 #FBB401;cursor:default}
.tab.b[aria-selected="true"]{box-shadow:inset 0 -5px 0 #101316}
@media (prefers-reduced-motion:reduce){.tab{transition:none}}
.tab.y{margin-left:auto}
.flow{display:flex;flex-direction:column;justify-content:center;gap:6px;font:700 9px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.flow div{white-space:nowrap;display:flex;align-items:center;gap:6px}.flow svg{width:44px;height:14px;color:var(--ink)}
.desk{margin:14px 0 28px;border:3px solid var(--ink);background:var(--panel)}
.pane{display:grid;grid-template-columns:290px minmax(0,1fr);min-height:0}
.pane[hidden]{display:none}
.side{border-right:2px solid var(--line);padding:12px 0 16px;overflow-y:auto}
.side h3{margin:16px 18px 2px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.side p{margin:0 18px 8px;font-size:12.5px;line-height:1.4;color:var(--ink-3)}
.side code,.reader code{padding:0 3px!important;font:500 .86em "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:1px 4px;color:var(--ink)}
.side ul{list-style:none;margin:0;padding:0}
.srow{width:100%;display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 14px;border:0;border-left:4px solid transparent;background:none;color:var(--ink);text-align:left;cursor:pointer;font:inherit}
.srow b{font:800 17px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.srow i{flex:none;font:600 10px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;color:var(--ink-3)}
.srow:hover b{color:var(--brand)}
.srow.on{background:rgba(251,180,1,.2);border-left-color:var(--hivis)}
.srow.on i{color:var(--ink)}
.srow.job b{font-size:19px}
.reader{overflow-x:hidden;scroll-margin-top:70px;padding:20px 28px 22px;overflow-y:auto;min-width:0}
.spage[hidden]{display:none}
.spage .sbar span+span{white-space:nowrap}
.spage .sbar{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:6px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.spage h4{margin:0 0 14px;font:800 32px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.spage .snav{display:flex;justify-content:space-between;gap:10px;margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}
.spage .snav button{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:9px 11px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);cursor:pointer}
.spage .snav button:hover,.spage .snav button:focus-visible{background:var(--hivis);color:#101316;border-color:#101316}
.spage h4.idea1{margin:0 0 18px;font:800 32px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.idea1 em{font-style:normal;color:var(--brand)}
.dn{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);border:2px solid var(--line)}
.dn>div{padding:14px 18px}.dn>div+div{border-left:2px solid var(--line);background:rgba(196,43,28,.06)}
.dn:has(.no li:only-child){grid-template-columns:minmax(0,1fr)}.dn:has(.no li:only-child)>div+div{border-left:0;border-top:2px solid var(--line)}
.dn h3{margin:0 0 10px;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}
.dn .no h3{color:#C42B1C}
:root[data-theme="dark"] .dn .no h3{color:#FF7A6E}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .dn .no h3{color:#FF7A6E}}
.dn ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.dn li{position:relative;padding-left:20px;font-size:15px;line-height:1.4;color:var(--ink)}
.dn .do li::before{content:"";position:absolute;left:0;top:.45em;width:10px;height:10px;background:var(--hivis);border:1.5px solid #101316}
.dn .no li::before{content:"";position:absolute;left:1px;top:.65em;width:11px;height:3px;background:#C42B1C}
.jobnote{margin:14px 0 0;font-size:13.5px;color:var(--ink-3)}
.spage{max-width:860px}
[data-desk]:not(.exact) .ex,[data-desk].exact .pl{display:none}
.wsw{display:flex;margin:4px 18px 6px;border:2px solid var(--ink)}
.wsw button{flex:1;padding:7px 8px;border:0;background:var(--panel);color:var(--ink-2);cursor:pointer;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase}
.wsw button+button{border-left:2px solid var(--ink)}
.wsw button[aria-pressed="true"]{background:var(--ink);color:var(--panel)}
.wsw button:hover{color:var(--ink)}.wsw button[aria-pressed="true"]:hover{color:var(--panel)}
.side .wnote{margin:0 18px 10px;font-size:12px;line-height:1.4;color:var(--ink-3)}
.reader .body p.lead{margin:0 0 12px;font-size:16px;line-height:1.5;color:var(--ink)}
.reader .body>p{margin:0 0 12px;font-size:15px;line-height:1.55;color:var(--ink-2)}
.reader .body ol.rl{list-style:none;display:block;margin:0 0 14px;padding:0;border-top:1px solid var(--line)}
.rl li{display:grid;grid-template-columns:34px minmax(0,1fr);gap:10px;padding:11px 0;border-bottom:1px solid var(--line)}
.rl .rn{font:800 17px/1.25 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.rl .rr{font-size:15px;line-height:1.5;color:var(--ink)}
.rl .rw,.rl .rm{display:flex;gap:10px;align-items:baseline;margin-top:5px;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.rl .rw b,.rl .rm b{flex:none;font:700 9.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.rl .rm{padding:6px 10px;border-left:3px solid #C42B1C;background:rgba(196,43,28,.08);color:var(--ink)}
.rl .rm b{color:#C42B1C}
:root[data-theme="dark"] .rl .rm b{color:#FF7A6E}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .rl .rm b{color:#FF7A6E}}
.reader .body p.nt{margin:4px 0 12px;padding:10px 14px;border-left:3px solid var(--hivis);background:rgba(251,180,1,.1);font-size:14px;line-height:1.55;color:var(--ink)}
.say{display:flex;flex-direction:column;gap:6px;margin:4px 0 14px;padding:12px 14px;border:2px solid var(--ink);background:var(--panel-2)}
.say b{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.reader .say code{background:none;padding:0;font-size:13.5px;line-height:1.5;white-space:normal}
.spage .snav button{display:flex;flex-direction:column;gap:5px;max-width:48%;text-align:left}
.spage .snav button+button,.spage .snav span+button{text-align:right;align-items:flex-end}
.spage .snav button small{font:800 16px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:0;text-transform:uppercase}
.reader .body ul,.reader .body ol{margin:0 0 10px;padding-left:20px;display:flex;flex-direction:column;gap:6px;font-size:14.5px;color:var(--ink)}
.reader .body ol.check,.reader .body ol.rules{list-style:none;padding:0}
.reader .body .check li{display:grid;grid-template-columns:22px minmax(0,1fr);gap:8px}.reader .body .check li::before{content:"";width:13px;height:13px;border:2px solid var(--brand);margin-top:3px}
.reader .body .rules li{display:grid;grid-template-columns:30px minmax(0,1fr);gap:8px;padding:9px 0;border-bottom:1px dashed var(--line)}
.reader .body .rules .rn{font:800 16px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--ink-3)}
.reader .body .rules .rw{margin-top:4px;font-size:13.5px;color:var(--ink-2)}.reader .body .rules .rw b{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);margin-right:6px}
.reader .body .tw{overflow-x:auto}.reader .body table{border-collapse:collapse;width:100%;font-size:13.5px}.reader .body th,.reader .body td{text-align:left;vertical-align:top;padding:7px 8px;border-bottom:1px solid var(--line)}
.reader .body h3.sub{margin:12px 0 6px;font:800 16px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
@media (min-width:1001px) and (min-height:620px){
 [data-desk].js .wrap{height:100vh;display:flex;flex-direction:column}
 [data-desk].js .desk{flex:1;min-height:0;display:flex}
 [data-desk].js .pane{flex:1;min-height:0}
}
@media (max-width:900px){.rhead2{grid-template-columns:minmax(0,1fr)}}
@media (max-width:1000px){.flow{display:none}.tabs{flex-wrap:wrap}.tab.y{margin-left:0}.pane{grid-template-columns:minmax(0,1fr)}.side{border-right:0;border-bottom:2px solid var(--line)}}
@media (max-width:640px){.wrap{padding:0 16px}.rhead2{grid-template-columns:minmax(0,1fr)}.tabs{gap:6px;flex-wrap:nowrap}.tab{flex:1 1 0;min-width:0;gap:6px;padding:7px 8px}.tab svg{width:26px;height:26px}.tab b{font-size:20px}.tab span span{display:none}
 .reader{padding:16px}.dn{grid-template-columns:minmax(0,1fr)}.dn>div+div{border-left:0;border-top:2px solid var(--line)}.spage h4.idea1{font-size:25px}}
@media (max-width:440px){.tab{justify-content:center}.tab svg{display:none}}
/* four tabs on a phone sit two by two, each with room for its name; the raised shadow is smaller */
@media (max-width:640px){.tabs:has(>.tab:nth-of-type(4)){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 10px}
 .tab{box-shadow:3px 3px 0 var(--ink)}.tab[aria-selected="true"]{transform:translate(3px,3px)}.tabs .tab .tn{display:none}.tab b{font-size:19px;line-height:1.05}}

/* a role's limits as a red prohibition sign, its duties under a black tab; your words on hi-vis tags */
.dn .do h3,.dn .no h3{display:inline-flex;align-items:center;gap:8px;padding:6px 10px;border:2px solid #101316;box-shadow:2px 2px 0 #101316}
.dn .do h3{background:#101316;color:#FBB401}
.dn .no h3,:root[data-theme="dark"] .dn .no h3{background:#C42B1C;color:#fff}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .dn .no h3{color:#fff}}
.dn .no h3::before{content:"";flex:none;width:12px;height:12px;border-radius:50%;border:2.5px solid #fff;background:linear-gradient(45deg,transparent 40%,#fff 40% 60%,transparent 60%)}
.reader .body ul.ywords{list-style:none;margin:6px 0 0;padding:0;border-top:1px solid var(--line)}
.reader .body ul.ywords li{margin:0;display:grid;grid-template-columns:200px minmax(0,1fr);gap:14px;align-items:center;padding:9px 0;border-bottom:1px solid var(--line)}
.ywords .wq{display:flex;flex-wrap:wrap;gap:5px}
.ywords q{quotes:none;font:700 12.5px/1.2 "Martian Mono",ui-monospace,monospace;background:#FBB401;color:#101316;border:2px solid #101316;padding:4px 8px;box-shadow:2px 2px 0 #101316}
.ywords a{font-size:14px;color:var(--ink-2);text-decoration:none}.ywords a b{color:var(--ink)}
.ywords a:hover b{text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px}
@media (max-width:560px){.ywords li{grid-template-columns:minmax(0,1fr);gap:6px}}
"""

ROLES_JS = """<script>(function(){var root=document.querySelector("main[data-desk]");if(!root)return;root.classList.add("js");
var q=function(s,el){return[].slice.call((el||root).querySelectorAll(s))};
function tab(r){q(".tab").forEach(function(t){t.setAttribute("aria-selected",t.dataset.rtab===r?"true":"false")});q(".pane").forEach(function(p){p.hidden=p.dataset.role!==r})}
function show(id,scroll){var pg=document.getElementById(id);if(!pg||!pg.classList.contains("spage"))return;var pane=pg.closest(".pane");tab(pane.dataset.role);
 q(".spage",pane).forEach(function(s){s.hidden=s!==pg});q(".srow",pane).forEach(function(b){b.classList.toggle("on",b.dataset.open===id)});
 var rd=pane.querySelector(".reader");rd.scrollTop=0;
 if(scroll&&!matchMedia("(min-width:1001px) and (min-height:620px)").matches){var top=rd.getBoundingClientRect().top;if(top<0||top>innerHeight*.6)rd.scrollIntoView()}}
function wording(w){root.classList.toggle("exact",w==="ex");q("[data-w]").forEach(function(b){b.setAttribute("aria-pressed",b.dataset.w===w?"true":"false")});try{localStorage.setItem("to-wording",w)}catch(x){}}
try{if(localStorage.getItem("to-wording")==="ex")wording("ex")}catch(x){}
root.addEventListener("click",function(e){var w=e.target.closest("[data-w]");if(w){wording(w.dataset.w);return}var t=e.target.closest("[data-rtab]"),o=e.target.closest("[data-open]");
 if(t){tab(t.dataset.rtab);var cur=root.querySelector('.pane[data-role="'+t.dataset.rtab+'"] .spage:not([hidden])');if(cur)try{history.replaceState(null,"","#"+cur.id)}catch(x){}}
 else if(o){show(o.dataset.open,true);try{history.replaceState(null,"","#"+o.dataset.open)}catch(x){}}});
function go(){var h=decodeURIComponent(location.hash.slice(1));if(!h)return;var el=document.getElementById(h);if(!el)return;if(el.dataset.rtab)tab(el.dataset.rtab);else show(h,false)}
window.addEventListener("hashchange",go);go()})()</script>"""

FRONT_SUBS = [("#access", "Install"), ("#pillars", "Why Topping Out"), ("#route", "The order, in short"), ("#shift", "The night shift"),
              ("#lost", "Nothing is lost"), ("#why", "But why not just?"),
              ("#needs", "What you need"), ("#see", "See it")]

FRONT = {
    "title": "Topping Out",
    "description": "Give it a goal for a whole board, and come back to merged PRs, each with its proof. An open-source software factory for Claude Code, codex and agy: one session, the Superintendent, runs every job toward the goal. On each job a foreman specs the ticket and the builder you choose codes it, or one master builder does both; another model family reviews it.",
    "board_kicker": "A software factory methodology",
    # the owner's pick (2026-11-26): "Get the proof." replaces "Hire a foreman." as the hi-vis line, since a master builder job has no foreman
    "headline": ["Stop babysitting agents.", "Get the proof."],
    # the site board's crew strip: (icon, role, the one line that sets it apart). The first two are the two crews a job can have
    # (METHOD.md, "MASTER BUILDER"); the page draws them as one seat with an "or" between
    "roles": [
        ("master", "Master builder", "One strong model plans and builds."),
        ("foreman", "Foreman + builder", "One plans and checks. A fast or cheap model builds."),
        ("inspectors", "Inspectors", "Fresh reviewers, one from another model family. They find, never fix."),
        ("you", "You", "One line, up front. Nothing merges without it."),
    ],
    # the owner's angle: long runs without drift, the builder of your choice, and proof for every merge (README lead, 2026-11-24).
    # The link preview (scripts/og-card.mjs) carries the headline, read from the built page.
    "subline": "You name what your product must do; it builds it job by job, floor by floor, until the board tops out. Every job starts fresh from files, so nothing drifts, a rival model family reads every plan and change, and nothing merges without evidence.",
    "shift_cmd": "/goal night shift: 3 jobs, auto-pick",
    # why Topping Out, in four pillars: (title, the one line, the proof as chips; a chip starting with "/" is a command, one ending in ":" a plain label).
    # The sign each one is posted as is in SIGNS, same order: the Superintendent leads, as the rest of the page does.
    "pillars": [
        ("One goal, every job", "Give it a goal for a whole board. One session runs every job toward it and merges each one, and stops only for the calls that are yours.",
         ["You type:", "/f-commission <the goal>"]),
        ("Checked by a rival", "Fresh inspectors, a model from another company and, if you have it, Greptile read every job before it merges. Every requirement needs its evidence.",
         ["Fresh inspectors", "Rival model", "Greptile"]),
        ("Any model builds", "Frontier, fast or cheap. One strong model plans and builds, or a foreman plans and checks every step while a builder codes.",
         ["Master builder", "Foreman + builder"]),
        ("All on record", "What a job decides and learns is kept in files in your project. The next job starts from those files and checks them against the code.",
         ["Decisions", "Lessons", "Proof"]),
    ],
    # the hero's run, one caption per step: (clock from, clock to, step, what happens), hours past midnight of the first day
    "night_caps": [
        (9, 17.5, "You give it a goal", "/f-commission, then you read the charter"),
        (19, 22.5, "One line grants it", "/goal commission: <charter> @ <commit>"),
        (23, 25.5, "Job 11", "built, inspected, merged by the Superintendent"),
        (25.5, 27.5, "Job 12", "on top of job 11's merged code"),
        (27.5, 29.5, "Job 13", "it stops only for the calls that are yours"),
        (30.5, 31.5, "Your walk", "the whole goal, on the real product"),
    ],
    "shift_lede": "Without a commission, one line before bed runs a few jobs in a row. This is the report that waits in the morning, and the rules that would have ended the shift early.",
    # the line, in two parts (RULES.md, "A night shift"): the jobs it names, and the end state it names.
    "shift_goal": [("j", "jobs 11, 12, 13", "Your yes, for these jobs and nothing else. Or let it pick: `3 jobs, auto-pick`."),
                   ("e", "until done or stopped", "Done means every job merged. Any stop in a job ends the shift.")],
    # the morning report: an example, labelled as one. The columns are the shift record's (skills/f-night-shift, section 3);
    # PR titles in the one format (METHOD.md section 10, templates/PR-BODY.md): (job, PR title, merged at, spend, owed to the owner)
    "morning": [
        ("J11", "J11 · board 11: sign-in with a magic link", "00:30", "0 USD", ""),
        ("J12", "J12 · board 12: magic-link emails, retried and logged", "03:20", "0 USD", ""),
        ("J13", "J13 · board 13: sessions that expire and renew", "05:50", "0 USD", "1 call"),
    ],
    "morning_checks": ["every ledger row PASS", "Greptile 5/5"],
    # what waits for the owner: a pick a job made alone, inside its board entry, marked for review (RULES.md, "A question with no clear recommendation")
    "morning_call": ("J13 picked one default without you",
                     "Sessions renew for 14 days. A cold second opinion from the other model family agreed, and the pick stays inside the board's entry.",
                     "decided under the autonomous run, second opinion agreed",
                     ["★ Keep it", "Reverse it in a later job"]),
    # the rules board (RULES.md, "An autonomous run" and "A night shift"; skills/f-night-shift): what ends a shift, what the line never covers
    "shift_stops": [
        "A security finding, or a critical one left unresolved",
        "The same failure still red after two repair rounds",
        "Greptile under 5/5 after three rounds",
        "A walkthrough failure it can't repair",
        "A question the cold second opinion doesn't settle",
        "The merge not matching what was reviewed",
        "Spend reaching the cap you named",
        "A job past 16 hours, or one idle for 90 minutes",
        "An answer beyond the board’s entry, with no option inside it",
        "Main’s CI red after a merge",
        "A next job that isn’t the next one on your list",
    ],
    "shift_never": [
        "A force push",
        "A fourth Greptile round",
        "Spend over the cap",
        "A message to a stakeholder, or a ticket-tracker change",
        "A file outside the ticket, or a migration, without your standing grant",
        "A payment method, a plan or a credential",
        "A change that makes a check easier to pass",
        "Adding or removing jobs on the board",
    ],
    "shift_notes": [("ok", "Done means merged, never \"done\" in the chat."),
                    ("pause", "A usage limit pauses the shift, if it resets within six hours."),
                    ("flag", "The board tops out: the shift ends, and the next head is your pick.")],
    "lost_lede": "Sessions forget. Topping Out writes down what each job learned and where it stopped, and the next session starts there.",
    # what carries over between sessions: (name, where, what)
    # Nothing is lost: where the method keeps memory, as a cutaway of the site.
    # (id, name, file, what it holds, written by, read by, how long it lasts, the time scale it belongs to)
    "memory": [
        ("job", "J12, being built", "the job file", "The plan, the decisions and the work orders, kept current as the job runs.",
         "The foreman (or the master builder), all through the job.", "`/f-signoff`, to write the cards and the handover.", "The job", "now"),
        ("handover", "The handover", "foreman/handovers/", "Where the job ended, what is owed, and a short quiz.",
         "`/f-signoff`, every job.", "The next foreman, which answers the quiz cold.", "One session", "next"),
        ("opener", "The next opener", "foreman/handovers/OPENER-JOB-<N>.txt", "Six lines that start the next job.",
         "`/f-signoff`, every job.", "A fresh session: you paste it, or the night shift does.", "One session", "next"),
        ("board", "The board", "foreman/projects/<slug>/BOARD.json", "Every job's state, and which job comes next.",
         "`/f-board`, one event at a time.", "You, on `board.html`; each close, to pick the next job.", "The project", "project"),
        ("card", "From lesson to card", "skills/f-card/ and /f-signoff step 3.2", "A lesson is found and checked for a twin. `/f-card` shows it to you before filing; at a close, `/f-signoff` files the job's cards itself.",
         "`/f-card` any time; `/f-signoff` at the close.", "Filed without its evidence.", "", "process"),
        ("logbook", "The Logbook", "foreman/logbook/", "Every lasting lesson as a card, with its evidence. Each job checks the cards it loads against the repo, unless that was done in the last seven days.",
         "`/f-card` any time; `/f-signoff` at the close.", "`/f-shift` at every job start; `/f-search` any time.", "The project", "project"),
        ("search", "/f-search", "skills/f-search/", "Finds the cards on a topic.",
         "Any time.", "Current cards only. For older ones: `/f-archive-search`.", "", "tool"),
        ("context", "/f-context", "skills/f-context/", "A cold read of a repo, with its matching cards.",
         "New to a repo, or before re-planning.", "`/f-shift` already does this for each job.", "", "tool"),
        ("catchup", "/f-catchup", "skills/f-catchup/", "Writes cards for past jobs that never got any.",
         "By itself at every close, up to three past jobs; by hand to seed many.", "By hand: waits for your yes.", "", "tool"),
        ("dream", "/f-dream", "skills/f-dream/", "Merges repeated lessons, spots repeat mistakes and updates stale cards.",
         "By itself every 10th close, or the number you set; by hand any time.", "Only safe changes by itself, never a critical card. Retiring a stale card is yours to say.", "", "tool"),
        ("rules", "The foundations", "AGENTS.md or CLAUDE.md, and RULES.md", "Lessons that keep coming back, made firm rules.",
         "`/f-distill`, with your approval: a preview waits for you every 10th close.", "Every session, before any work.", "For good", "forever"),
        ("archive", "The archive", "foreman/logbook/archived/", "Old cards moved aside, with an index to find them.",
         "`/f-archive`, by itself past 250 cards.", "`/f-archive-search`, when a search finds nothing.", "For good, out of the way", "forever"),
    ],
    # the route in plain words: (step, who, needs your word, the skills that do it). Every skill on the
    # Atlas route must appear in exactly one step; the build checks it. Who: foreman, builder, inspectors, you.
    "route_once": [
        ("Shape the idea", "foreman", False, ["f-sketch", "f-survey"]),
        ("Write the plan", "foreman", False, ["f-blueprint"]),
        ("Check the plan", "inspectors", False, ["f-plancheck"]),
        ("Cut into tickets", "foreman", False, ["f-schedule"]),
    ],
    "route_loop": [
        ("Start the shift", "foreman", True, ["f-shift"]),
        ("Build", "builder", False, []),
        ("Inspect", "inspectors", False, ["f-inspect", "pack-review", "xreview", "adjudicate"]),
        ("Open the PR", "foreman", True, []),
        ("Review the PR", "foreman", True, ["f-greploop"]),
        ("Merge", "foreman", True, []),
        ("Close", "foreman", True, ["f-signoff", "f-board"]),
    ],
    # the six skills to start with, in the route's own words: (skill, route step, who, what it does, what you get)
    "featured": [
        ("f-survey", "Shape the idea", ["foreman", "you"], "Asks you only the questions that change the plan, and settles the rest from the code.", "a brief with every question answered"),
        ("f-shift", "Start the shift", ["foreman"], "Stands up a fresh session as the foreman, with the job's Logbook cards loaded and checked against the code, then confirms the job's facts.", "a foreman that knows the job before it touches it"),
        ("f-inspect", "Inspect", ["inspectors"], "Sends fresh specialist reviewers over the finished work, before any PR exists.", "a list of findings: no fixes, no verdict"),
        ("f-signoff", "Close", ["foreman"], "Closes a merged job only when every acceptance check has passed. Nothing is deferred.", "the job closed and archived, its lessons logged, then the board close"),
        ("f-board", "Track the work", ["foreman"], "Records every job on the project board, from started to merged. Each close names the next job.", "a board that always shows where the project stands"),
        ("f-card", "Keep the lesson", ["foreman"], "Writes one lasting lesson as a Logbook card. Later sessions load the cards that matter.", "a lesson the next session already knows"),
    ],
    # the requirements sheet: (logo, brand colour, name, its job here, why); logo None draws its initials
    "req_core": [
        ("windows", "#0078D4", "Windows 11", "the machine", "Built and run here, every day."),
        ("gnubash", "#4EAA25", "Git Bash", "the shell", "Most commands run here."),
        ("powershell", "#5391FE", "PowerShell", "the other shell", "For the calls Git Bash rewrites."),
        ("server", "#E95420", "Linux server", "the cloud option", "Ubuntu 24.04, driven through Orca: jobs run while your computer sleeps. See Cloud setup."),
        ("claude", "#D97757", "Claude Code", "Claude subscription", "The foreman or master builder: plans, inspects, signs off. Also a plan-check seat (Opus) when another family wrote the plan."),
        ("pi", "", "Pi", "the plan check's readers", "The plan check's OpenRouter readers and agent-council, and the default builder harness."),
        ("openai", "", "Codex", "ChatGPT subscription", "The second model family: the codex CLI, signed in with ChatGPT, runs the independent review and the sol plan-check seat (GPT-6.2 Sol) at no per-call cost."),
        ("img:orca", "", "Orca", "the workspace", "Foreman and builder, side by side."),
        ("img:greptile", "", "Greptile", "the review rounds", "Reviews every PR, up to three rounds."),
        ("img:openrouter", "", "OpenRouter", "the key", "The plan check, the councils, and voice."),
        ("git", "#F03C2E", "Git", "the records", "Every job, plan and lesson is a file."),
        ("github", "", "GitHub and gh", "the merge", "Work reaches `main` only by pull request."),
        ("nodedotjs", "#5FA04E", "Node", "the installer", "Runs the installer and the checks."),
        ("python", "#3776AB", "Python 3", "the board", "Draws the project board."),
    ],
    # the builders the owner uses (2026-11-21), each in the harness it runs in over the pane link (SETUP.md section 4)
    "req_builders": [
        ("claude", "#D97757", "Claude Sonnet 5.5", "Anthropic, in Claude Code", "Builds each work order."),
        ("claude", "#D97757", "Claude Haiku 5.5", "Anthropic, in Claude Code", "Builds each work order."),
        ("gemini", "#4285F4", "Gemini Hydrogen", "Google, in Antigravity", "Builds each work order."),
        ("openai", "", "GPT-6.2 Sol", "OpenAI, in Pi", "Builds each work order."),
        ("openai", "", "GPT-6.2 Terra", "OpenAI, in Pi", "Builds each work order."),
        ("img:zai.svg", "", "GLM 5.3", "Z.ai, on subscription", "Builds each work order."),
    ],
    # optional kit (README "What you need", SETUP.md sections 8b, 8c, 8d and 9): shown on the requirements sheet, never counted on the pass
    "req_opt": [
        ("gemini", "#4285F4", "Antigravity", "Antigravity subscription", "The agy CLI, signed in with your Antigravity subscription: a builder option (Gemini Hydrogen), the foreman or master builder on a Gemini model, and the gemini-hydrogen-agy plan-check seat at no per-call cost, on by default in unattended runs. A Gemini seat picked on OpenRouter runs here instead when agy can serve it, so your subscription pays before OpenRouter credit. Without agy, the Gemini seat runs on OpenRouter."),
        ("tailscale", "", "Tailscale", "the private network", "Runs jobs on a Linux server of your own while your computer sleeps. See Cloud setup."),
        ("headset", "", "Topping Out Gaffer", "the voice add-on", "In this repo only: ask your live sessions how they're doing, hear stop alerts, reply by voice. A voice message is never your word for a gated act."),
        ("burst", "", "Burst", "the fast-tests add-on", "Runs a slow pytest suite on many rented machines at once. Your code is uploaded to Daytona, so it is off until you say yes. See Burst."),
        ("bot", "", "Superintendent bot", "the Orca add-on", "In this repo only: runs a commission as an Orca bot. You start it with a typed go, and it goes on by itself when it stops. See The Superintendent."),
    ],
    # the skeptic's questions: (question, the answer in one line, the proof, the source, (where the site shows it, link))
    "skeptic": [
        ("Why not one agent for everything?",
         "The agent that made a mistake would be the one judging it.",
         "Even when a master builder plans and builds in one session, every review is someone else's: fresh reviewers, and a model from another company reading the work cold. One such review found a race condition the foreman's own reviews had passed.",
         "`site/reference/rules.md`, 2 and 7; Foreman Playbook, \"The one idea\"",
         ("The playbooks", "playbooks.html")),
        ("Why not just write better prompts?",
         "A prompt asks. A check proves.",
         "Each work order names the tests that must fail before the code is written, and every requirement needs a PASS with evidence before the job closes.",
         "`METHOD.md` sections 7 and 10",
         ("Order of works", "#route")),
        ("Why does it need my OK?",
         "A merge or a push leaves your machine. It waits for your yes.",
         "Give the yes up front, in one /goal line for the jobs it names and nothing else, or in a commission's grant line for a whole board, or act by act as a job runs. Any other standing goal grants nothing. This is a rule the agents follow, not a technical lock.",
         "`RULES.md`, \"Acts that need the owner's exact word\", \"An autonomous run\" and \"A commission\"; `README.md`, \"What software enforces\"",
         ("What the line never covers", "#shift")),
        ("Isn't it slow and costly?",
         "More steps per job. Less of your time.",
         "The foreman and the outside review run on your Claude and ChatGPT subscriptions, the builder on any model you pick. Other paid calls stay inside a cap you name, and a night shift works while you sleep.",
         "`README.md`, \"What you need\"; `RULES.md`, the spend cap",
         ("Requirements", "requirements.html")),
        ("Am I locked in?",
         "No. It is plain files in your own repo, under the MIT licence.",
         "Any agent that can read a file, run a shell and write a report can build. Every file the install added is listed in one receipt, so removing it is deleting those. Your job records, Logbook cards and board stay.",
         "`SETUP.md` section 9, \"Removing it\"",
         ("Your repo", "repo.html")),
        ("What if the builder cuts corners?",
         "Its report is never taken on its word.",
         "The foreman checks the commits before it reads the report. Every requirement needs a PASS with evidence in the acceptance ledger, or the job does not close.",
         "`site/reference/rules.md`, 4 and 5; `METHOD.md` section 10",
         ("Order of works, in full", "route.html")),
        ("Will it fit my project?",
         "It reads your repo first, adds files, and overwrites nothing.",
         "/f-setup writes a short profile of your project from what the repo has, and asks only what it can't find. It adds the skills and agents under .claude/, one foreman/ folder and a few scripts. A file you already have is kept.",
         "`SETUP.md` section 1",
         ("Your repo", "repo.html")),
    ],
    "install_lede": "My own setup, shared as it is. I can only support what I use.",
    "gaps": [
        "The example board is synthetic: a made-up project, labelled as one.",
    ],
    # the drawing register on the home page: each sheet below sits in exactly one set of three or four, three or four
    # across, so no row is ever left with one card. (title, what the set is for, its sheets)
    "see_sets": [
        ("Learn the method", "Who does what, in what order, how much proof a job needs, and one session for a whole board.", ("playbooks.html", "route.html", "rehearsal.html", "superintendent.html")),
        ("See it run", "What one job learns, every skill and agent, and a made-up project's board.", ("logbook.html", "skills.html", "atlas.html", "board.html")),
        ("Set it up", "What lands in your repo, the kit I use, a server of your own, and faster tests.", ("repo.html", "requirements.html", "cloud.html", "burst.html")),
    ],
    # the sheets, each with its preview image (docs/assets/see/<preview>-<light|dark>.webp, made by scripts/previews.mjs)
    # and the page it was taken from, so the build can say when a preview is older than its page
    "see": [
        ("playbooks.html", "Who does what", "Two crews, the same checks: who plans, builds, checks and decides.", "", "playbooks", "playbooks.html"),
        ("route.html", "Order of works", "All 11 steps: who does each one, and where you say OK.", "", "route", "route.html"),
        ("rehearsal.html", "Rehearsal", "Reviews check the code. A rehearsal checks what the product does in the situations a user will meet. Every job picks a level.", "", "rehearsal", "rehearsal.html"),
        ("repo.html", "Your repo", "Every folder it adds to your repo, and what makes it.", "", "repo", "repo.html"),
        ("logbook.html", "Logbook", "What one job learns, kept as a card for the next.", "", "logbook", "logbook.html"),
        ("superintendent.html", "The Superintendent", "Give it a goal, and it runs your whole board toward it. It merges each job itself, and stops only for the calls that are yours.", "", "superintendent", "superintendent.html"),
        ("skills.html", "Skills and agents", "{skills} skills and {agents} agents: what each does, and how to tell it worked.", "", "skills", "skills.html"),
        ("atlas.html", "Skill Atlas", "Every skill and agent on one map, with its links.", "", "atlas", "raw/atlas.html"),
        ("board.html", "Example board", "A made-up shop's eleven jobs: merged, in progress, blocked.", "Synthetic data", "board", "raw/board.html"),
        ("requirements.html", "Requirements", "Every tool in my setup, and what each one does here.", "", "requirements", "requirements.html"),
        ("cloud.html", "Cloud setup", "Your own server: jobs run while your computer sleeps.", "", "cloud", "cloud.html"),
        ("burst.html", "Burst", "A slow pytest suite on many rented machines at once, only on your yes.", "Optional", "burst", "burst.html"),
    ],
}

# The install as it will work at launch (the owner's call, 2026-10-06: show it as if it exists).
# Confirmed by the development session on 2026-10-26 (requests-file entry 4, closed): a fresh clone of the public
# repo, the installer's 18/18 self-tests, and an install into an empty repo. If these commands change, set
# "confirmed" back to False until they are re-checked: every build then warns, so the site never shows a dead command.
INSTALL = {
    "confirmed": True,
    "repo": "kaithoughtarchitect/toppingout",
    "steps": [
        ("Get the package", "Anywhere on your machine. Needs git.", "git clone https://github.com/kaithoughtarchitect/toppingout"),
        ("Set up your repo", "In Claude Code, in the repo that will hold your records.", "Read <path to the package>/skills/f-setup/SKILL.md and follow it"),
        ("Update later", "Replaces the files your repo didn't adapt and lists the ones it did; it waits while a job is open.", "/f-setup"),
    ],
}

# The New here page's two prompts (the reply that started it, on Reddit, 2026-12-02): the install goes through AGENTS.md,
# which sends any coding agent to skills/f-setup/SKILL.md
NEW_HERE_SETUP = ("Install Topping Out into this project: clone https://github.com/kaithoughtarchitect/toppingout into scratch/topping-out-package, "
                  "then read its AGENTS.md and follow it.")


# D14: the Deep Agents add-on, one tile per part of addons/deep-agents/README.md (the build checks the parts still match, and
# that the README still holds each tile's phrases). (icon, what it is, name, what lands in the repo, one line, the detail
# requirements.html adds, README phrases)
ADDON_SHORT = {
    "skill/deep/": ("deep", "Skill", "/deep", ".claude/skills/deep/",
                    "Sends any agent to the reference before it plans, builds or reviews agent code.",
                    "Set as the repo profile&rsquo;s framework check, so the ground investigation runs it too.",
                    ("`.claude/skills/deep/`", "framework check")),
    "deepagents-ref/": ("ref", "Reference", "The wiki", "deepagents-ref/",
                        "Checked against the real deepagents code, with checked recipes and a beginner&rsquo;s guide.",
                        "Decisions, anti-patterns, a symptom to cause table, and <code>LEARN.md</code> for LangChain, LangGraph and Deep Agents.",
                        ("checked against the real `deepagents` code", "anti-patterns", "symptom to cause table", "`LEARN.md`")),
    "mcp.json": ("live", "Live docs", "Docs server", ".mcp.json",
                 "LangChain&rsquo;s live docs server, for what the reference doesn&rsquo;t cover.",
                 "Written only if the repo has no <code>.mcp.json</code>. If it has one, you add the <code>docs-langchain</code> entry by hand.",
                 ("only if the repo has none", "`docs-langchain` entry added by hand")),
    "starter/": ("frame", "New projects only", "The skeleton", "src/agent/",
                 "A running agent with six tests and CI, on SQLite or Postgres.",
                 "Memory per workspace, no shell, and a real two-process restart test. Never copied over existing files.",
                 ("only for a new agent project", "6 tests", "memory per workspace, no shell", "two-process restart", "Never copied over existing files")),
}
ADDON_ICONS = {
    # a signpost: /deep points every agent at the reference
    "deep": '<path d="M11 2.5v19M7.5 21.5h7"/><path d="M4 5h12.5l4 3.5-4 3.5H4Z" fill="#F4F4EF"/><path d="M7.5 8.5h7"/>',
    # an open book with a tick: the wiki, checked
    "ref": '<path d="M12 7v13M12 7c-2-1.6-5-2-8-2v13c3 0 6 .4 8 2 2-1.6 5-2 8-2V5c-3 0-6 .4-8 2Z" fill="#F4F4EF"/><path d="M14.2 11.6l1.6 1.6 2.6-3.2"/>',
    # a mast sending: the live docs server
    "live": '<path d="M12 12v9M8.5 21h7"/><circle cx="12" cy="9.5" r="2.3" fill="#F4F4EF"/><path d="M7.4 14a6.5 6.5 0 0 1 0-9M16.6 5a6.5 6.5 0 0 1 0 9M4.3 16.6a10.6 10.6 0 0 1 0-14.2M19.7 2.4a10.6 10.6 0 0 1 0 14.2"/>',
    # a braced steel frame: the skeleton
    "frame": '<path d="M2.5 21.5h19M6 21.5V3h12v18.5M6 9h12M6 15h12"/><path d="M6 21.5 18 15M6 15l12 6.5" stroke-width="1.4"/>',
}


def check_job_sources() -> None:
    """Keep the front page's checks on a single job and on topping out: each phrase still stands in METHOD.md."""
    method = (ROOT / "METHOD.md").read_text(encoding="utf-8")
    for what, phrases in (("the inspections", ("**Two inspections after gate 2**", "in a fresh session of a different model family")),
                          ("the strip's last band", ("The board is frozen as the project's record", "**everything carried over**", "three to five next projects",
                                                     "**Then the cycle starts again, one level up.** The owner picks a head", "choosing the next head is always the owner's"))):
        for must in phrases:
            if must not in method:
                raise SystemExit(f"build_site: METHOD.md no longer says {must!r}: re-check {what}")


# The receipt's headline figures, each read from its README row: (row, pattern, figure, caption). The build stops if a row
# changes so its pattern no longer matches, so a tile can never show a number the README doesn't.
RECEIPT_TILES = [
    # in the order the job ran: plan check, the two inspections, the tests, the probes, Greptile, the spend
    ("plan check", r"^(\d+) findings.*?(\d+) applied", "{0}", "<strong>plan-check findings,</strong> {1}&nbsp;applied before building"),
    ("inspect 1", r"(\d+) fixes", "{0}", "<strong>fixes</strong> from lens inspectors, all accepted"),
    ("inspect 2", r"(no) findings", "0", "<strong>findings</strong> from another model family&rsquo;s review"),
    ("tests", r"(\d+) -> (\d+) passing", "{1}", "<strong>tests passing</strong> (up from&nbsp;{0}), none newly red"),
    ("probes", r"(\d+) of (\d+) mutation", "{0}/{1}", "<strong>mutation probes</strong> caught"),
    ("review", r"Greptile (\d+/\d+)", "{0}", "<strong>Greptile</strong> review score"),
    ("spend", r"at most ([\d.]+) USD in paid calls, against a ([\d.]+) USD cap", "${0}", "<strong>at most</strong> in paid calls (${1}&nbsp;cap)"),
]
# the rows the tiles don't already say, in one strip under them
RECEIPT_STRIP = ("ticket", "build", "merge")


def receipt_html() -> str:
    """One real job's receipt as a work docket: the headline figures as stat tiles first, then README's rows, compact.
    Everything is read from README's "What a finished job looks like", so the page never claims more than it."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^## What a finished job looks like\n\n(.+?)\n\n```text\n(.+?)\n```", text, re.S | re.M)
    if not m:
        raise SystemExit("build_site: README.md has no 'What a finished job looks like' block (the front page's receipt reads it)")
    rows = dict(re.match(r"(.+?)\s{2,}(.+)", ln).groups() for ln in m.group(2).splitlines() if ln.strip())
    tiles = []
    for row, pat, fig, capt in RECEIPT_TILES:
        hit = re.search(pat, rows.get(row, ""))
        if not hit:
            raise SystemExit(f"build_site: README's finished job has no figure for {row!r} (RECEIPT_TILES)")
        g = [esc(x) for x in hit.groups()]
        tiles.append(f'<li><b>{fig.format(*g)}</b><span>{capt.format(*g)}</span></li>')
    shown = {r for r, *_ in RECEIPT_TILES} | set(RECEIPT_STRIP) | {"record"}
    if set(rows) - shown:
        raise SystemExit(f"build_site: README's finished job has rows the receipt doesn't show: {sorted(set(rows) - shown)}")
    # the docket's foot: ruled cells that sit on the tile grid, the merge row ticked as the check it is,
    # then a tear-off stub with README's record row as one ticked box per thing kept on file
    detail = "".join(f'<div class="r-{esc(k)}"><dt>{esc(k)}</dt><dd>{esc(rows[k])}</dd></div>' for k in RECEIPT_STRIP if k in rows)
    kept = "".join(f'<li>{esc(x.strip())}</li>' for x in rows.get("record", "").split(",") if x.strip())
    return ('<section class="rcpt" aria-labelledby="rcpt-h"><div class="punch" aria-hidden="true"></div>'
            '<div class="rcpt-hd"><span class="al">The proof &middot; one real job</span>'
            '<h2 id="rcpt-h">What the crew handed over</h2>'
            '<p>Run on its own from ticket to merge. The project&rsquo;s name and feature are left out.</p>'
            '<em class="rstamp">Merged</em></div>'
            f'<ul class="rtiles">{"".join(tiles)}</ul>'
            f'<div class="rfoot"><dl class="rrows">{detail}</dl>'
            f'<div class="rstub"><b id="rcpt-kept">On file</b><ul aria-labelledby="rcpt-kept">{kept}</ul></div></div></section>')


def shift_html() -> str:
    """The night shift section: the line typed in the dusk, the morning report in the dawn (the shift record's own columns,
    each PR in the one title format, the one call that waits), then the rules board: what ends a shift, what the line never covers."""
    F = FRONT
    line = "/goal night shift: " + ", ".join(f'<span class="g-{k}">{esc(seg)}</span>' for k, seg, _ in F["shift_goal"])
    parts = "".join(f'<div><dt><span class="g-{k}">{esc(seg)}</span></dt><dd>{inline(text)}</dd></div>' for k, seg, text in F["shift_goal"])
    checks = "".join(f"<span>{esc(c)}</span>" for c in F["morning_checks"])
    rows = "".join(
        f'<li style="--i:{i}"><b class="jn">{esc(job)}</b><div class="pr"><code>{esc(title)}</code><p>{checks}<span>merged {esc(at)}</span></p></div>'
        f'<span class="sp"><small>Spend</small>{esc(spend)}</span>'
        f'<span class="ow"><small>Owed to you</small>' + (f'<a href="#nx-call">{esc(owed)} &darr;</a>' if owed else "Nothing") + "</span>"
        '<em class="st">Merged</em></li>' for i, (job, title, at, spend, owed) in enumerate(F["morning"]))
    head, why, mark, opts = F["morning_call"]
    o = "".join(f"<li>{esc(x)}</li>" for x in opts)
    n = len(F["morning"])
    stops = "".join(f"<li>{esc(x)}</li>" for x in F["shift_stops"])
    never = "".join(f"<li>{esc(x)}</li>" for x in F["shift_never"])
    notes = "".join(f"<li>{RULE_ICONS[k]}<span>{esc(t)}</span></li>" for k, t in F["shift_notes"])
    return (
        '<div class="nx"><span class="nx-stars" aria-hidden="true"></span><span class="nx-moon" aria-hidden="true"></span><span class="nx-sun" aria-hidden="true"></span>'
        '<div class="nx-bed"><div class="nx-bh"><span class="nx-k">22:00 &middot; Before bed</span><h3>The line you typed</h3>'
        '<p class="nx-srv"><svg viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="5" width="26" height="9" fill="none" stroke="currentColor" stroke-width="2"/><rect x="3" y="18" width="26" height="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 9.5h2M8 22.5h2M14 9.5h10M14 22.5h10" stroke="currentColor" stroke-width="2"/></svg>'
        '<span>It runs inside Orca: on your computer, or <a href="cloud.html">on a server of your own</a>, so your computer can sleep too.</span></p></div>'
        f'<div class="nx-ln"><code class="nx-goal"><i aria-hidden="true">&gt;</i>{line}</code><dl class="nx-parts">{parts}</dl></div></div>'
        '<article class="nx-rep" id="nx-rep" aria-labelledby="nx-rep-h"><header><p class="nx-tab"><span class="al">07:00 &middot; The morning report</span>'
        '<span class="fp">foreman/handovers/NIGHT-SHIFT-&lt;date&gt;.md</span></p>'
        f'<h3 id="nx-rep-h">{n} jobs merged. The list is done.</h3><small>An example morning, from a made-up project, laid out for reading. The record quotes your line, then lists every job.</small></header>'
        '<p class="nx-cols" aria-hidden="true"><span>Job</span><span>PR / merge</span><span>Spend</span><span>Owed to you</span><span>Result</span></p>'
        f'<ol class="nx-jobs">{rows}</ol>'
        f'<div class="nx-call" id="nx-call"><span class="ylab">&#x1F6A7; Your call</span><b>{esc(head)}</b><p>{esc(why)}</p>'
        f'<p class="mk">Marked <code>{esc(mark)}</code></p><ul>{o}</ul></div>'
        '<p class="nx-next"><b>Next</b><span>What runs next is always your pick.</span></p></article></div>'
        '<div class="nx-rules"><div class="nx-rh"><b>Night shift rules</b><span>All workers &middot; every night</span></div>'
        f'<div class="nx-rg"><section class="rs">{RULE_ICONS["stop"]}<h3>What ends the shift</h3><p>Any of these. It says why in one line, and waits for you.</p><ul>{stops}</ul></section>'
        f'<section class="rn">{RULE_ICONS["no"]}<h3>Your line never covers</h3><p>These stay yours, whatever the goal says.</p><ul>{never}</ul></section></div>'
        f'<ul class="nx-also">{notes}</ul></div>'
        '<p class="ordmore"><a class="ordall" href="skills/f-night-shift.html">How a night shift runs, step by step &rarr;</a>'
        '<a href="cloud.html">Set it up on a server of your own &rarr;</a></p>'
        '<script>(function(){var r=document.getElementById("nx-rep");if(!r||!window.IntersectionObserver||(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches))return;'
        'r.classList.add("arm");new IntersectionObserver(function(es,o){if(!es[0].isIntersecting)return;o.disconnect();r.classList.add("go")},{threshold:.35}).observe(r)})()</script>')


def try_plate(label: str, line: str, cls: str = "", alt: str = "") -> str:
    """A paste plate (the home page's Try it, and New here): the line to select in one click (user-select:all); a URL may
    break after a slash, a <placeholder> shows in hi-vis."""
    q = re.sub(r"https?://\S+", lambda m: re.sub(r"(?<![:/])/(?!/)", "/<wbr>", m.group(0)), esc(line))
    q = re.sub(r"&lt;[^&]+&gt;", lambda m: f"<i>{m.group(0)}</i>", q)
    return f'<div class="tplate{" " + cls if cls else ""}"><div class="tb"><i></i><i></i><i></i><span>{label}</span></div><q>{q}</q>{alt}</div>'


# A newcomer's first goal is one job (README, "Autonomous run"; RULES.md, "An autonomous run").
ONE_GOAL = "/goal autonomous run: <opener path>, until done or stopped"
COMMISSION_START = "/f-commission <the goal>"  # skills/f-commission/SKILL.md: the line that starts a commission


def kit_rack() -> str:
    """The Try it panel's kit, as a rack of three bays of logo chips: what you need to start, what the full checks add (after
    setup), and what an unattended run or night shift needs. Pi is left out on purpose (the owner's call: optional)."""
    bays = [("need", "Needs", "", [("claude", "#D97757", "Claude Code"), ("git", "#F03C2E", "git"), ("nodedotjs", "#5FA04E", "Node 18+"),
                                    ("python", "#3776AB", "Python 3.9+"), ("gnubash", "#4EAA25", "Bash")]),
            ("full", "Full checks", "add after setup", [("openai", "", "A second model family, e.g. Codex"), ("img:greptile", "", "Greptile"),
                                                         ("img:openrouter", "", "OpenRouter key")]),
            ("night", "Unattended", "runs and night shifts", [("img:orca", "", "Orca")])]
    return "".join(f'<div class="kbay {k}"><span class="kbh"><b>{t}</b>' + (f"<small>{sub}</small>" if sub else "") + "</span><ul>"
                   + "".join(f"<li>{brand_mark(m, c)}<span>{esc(n)}</span></li>" for m, c, n in items) + "</ul></div>" for k, t, sub, items in bays)


# Day and time are illustrative. Stop using history at the held merge. The last two
# cards show one possible ending to the example, which is still in progress.
# Least seconds on screen (commission_holds() gives more when the caption needs it), phase, sheet on the desk,
# last merged job, date, clock, caption, detail, and whose turn it is: yours, or the Superintendent's ("sup").
COMMISSION_SCENES = [
    (4, "grant", "grant", "start", "02 Oct", "09:00", "You paste the grant line",
     "You’ve reviewed the charter. The Superintendent can now run the board.", "you"),
    (3.6, "plan", "basket", "03", "06 Oct", "11:00", "The Superintendent plans job 04",
     "It picks a rehearsal level. The builder works from a checked plan.", "sup"),
    (3.4, "review", "basket", "03", "07 Oct", "15:10", "Two inspections, then Greptile",
     "One inspection comes from a different model family. Every job gets both.", "sup"),
    (2.4, "merge", "basket", "04", "08 Oct", "11:00", "The Superintendent merges job 04",
     "All checks pass. The basket takes the first goal from 8 to 12.", "sup"),
    (4.6, "add", "order", "04", "08 Oct", "14:00", "It adds a job",
     "Orders still reach packing late. The charter lets it add a job to trace the delay.", "sup"),
    (6, "ask", "refund", "04", "09 Oct", "10:15", "Checkout carries on",
     "Four refund checks wait for your answer. Work on payments continues.", "sup"),
    (7, "hold", "held", "04", "12 Oct", "14:02", "One merge waits for you",
     "You decide which findings to fix now and which can wait.", "you"),
    (3.8, "answer", "answer", "04", "Later", "09:10", "You give your answers",
     "You set the refund rule. In this example you agree that both fixes can wait.", "you"),
    (6.2, "walk", "walk", "target", "Last day", "15:00", "All four goals met",
     "You try the whole order on the real site, from finding a book to getting a refund.", "you"),
]

# A caption is read like a subtitle: about 17 characters a second, after a second to take in the new sheet.
COMMISSION_READ_RATE = 17


def commission_holds() -> list:
    """Seconds each scene stays up: long enough to read its caption, and never less than its drawing needs."""
    return [max(least, round(1 + len(f"{title} {detail}") / COMMISSION_READ_RATE, 1))
            for least, *_, title, detail, _ in COMMISSION_SCENES]


def commission_example():
    """Check the claims against the method and read this commission's tickets and evidence."""
    for name, facts in (
            ("skills/f-commission/SKILL.md", ("/f-commission <the goal, in one sentence>", "at most four questions",
                                              "/goal commission: <charter path> @ <commit>, until done or stopped")),
            ("Superintendent-Playbook.md", ("**Status: in use.**", "**The owner pastes it.**",
                                            "one session across compactions", "choose its rehearsal level",
                                            "site walk ──► plan ──► plan check (/f-plancheck) ──► fresh Builder",
                                            "A job counts toward a goal only when it is merged",
                                            "continue granted work that does not depend on the answer",
                                            "**the owner's walk** through the whole goal on the real product")),
            ("RULES.md", ("with the Superintendent as its Foreman | covered", "merging each job** | **covered**",
                          "the lens and other-family inspections, Greptile at 5/5",
                          "adding, splitting and reordering jobs | covered",
                          "the owner accepts each deferral or sends it back", "Spend over either budget, or raising one | never")),
            ("REHEARSAL.md", ("every job chooses a level",))):
        source = " ".join((ROOT / name).read_text(encoding="utf-8").split())
        for fact in facts:
            if fact not in source:
                raise SystemExit(f"build_site: {name} no longer says {fact!r}: check the Superintendent animation")

    folder = ROOT / "examples/example-commission"
    record = json.loads((folder / "COMMISSION.json").read_text(encoding="utf-8"))
    board = json.loads((folder / "BOARD.json").read_text(encoding="utf-8"))
    charter = (ROOT / record["charter"]["path"]).read_text(encoding="utf-8")
    tickets = {j["id"]: j["title"] for j in board["jobs"]}
    goals = record["goals"]
    held = next((w for w in record["waiting"] if w["kind"] == "held"), {})
    # These are the particulars behind the drawings and the short wording on the cards.
    if not (all(tickets.get(k) == v for k, v in (("04", "Basket"), ("05", "Checkout and payment"),
                                                 ("07", "Refund policy"), ("11", "Order history")))
            and "refunds by card only, or store credit too?" in board["project"]["alerts"][0]
            and any(j["id"] == "11" and j["event"] == "added" and j["serves"] == [4] for j in record["jobs"])
            and held.get("job") == "05" and held["deferrals"] == ["a declined card shows a generic message",
                                                                  "the receipt email has no plain-text part"]
            and [g["id"] for g in goals] == [1, 2, 3, 4] and all(g["name"] in charter for g in goals)
            and goals[0]["target"] == 12 and goals[3]["unit"] == "s"
            and [(m["job"], m["value"]) for m in goals[0]["history"] if m["merged"]] == [("03", 8), ("04", 12)]
            and {"job": "07", "text": "4 refund checks wait on it"} in goals[1]["waits_on"]
            and f'| Spend cap (extra paid spend) | ${record["budgets"]["extras"]["limit"]} |' in charter
            and f'| Rehearsal budget (exams, judges, triage, repair loops) | ${record["budgets"]["testing"]["limit"]} |' in charter
            and "Done when every goal is at target and the owner has walked it." in charter):
        raise SystemExit("build_site: the bookshop changed: check the Superintendent animation")
    return record, board["project"]["title"].split(":")[0], tickets


def commission_scores(goals, through):
    """The meters count merged results. Packing measures time saved toward the one-minute target."""
    scores = []
    for goal in goals:
        start, target = goal["start"], goal["target"]
        value = start
        if through == "target":
            value = target
        elif through != "start":
            for mark in goal["history"]:
                if mark["merged"] and mark["job"] <= through:
                    value = mark["value"]
        if goal["better"] == "lower":
            fraction, label = (start - value) / (start - target), f"{value} s"
        else:
            fraction, label = value / target, f"{value}/{target}"
        scores.append((label, round(fraction, 3)))
    return scores


# The Superintendent is the owner's own mascot, the Kai badge (also on the About page and in the site footer),
# on a dark desk panel. Whose turn it is shows in the caption ("Your turn"), so the badge itself stays still.
SUPERINTENDENT_SIGN = '<img class="sw-person" src="assets/brand/kai-badge-320.png" alt="" width="320" height="320" decoding="async">'


# At the walk the ticket opens into the shop the owner can try.
SHOP_FRONT = """<svg class="sw-shop" viewBox="0 0 300 146" fill="none" stroke="#101316" stroke-width="3" stroke-linejoin="round">
<path fill="#C5E4F0" stroke="none" d="M22 133V71h29V51h53v20h87V44h42v22h22V55h22v78Z"/>
<path fill="#F7B664" d="M56 19h176v113H56z"/>
<path fill="#346D6B" d="M51 9h186v24H51zM62 62h164v70H62z"/>
<path d="M69 70h93v45H69zm107 0h42v62h-42z" fill="#BCE4EA"/>
<path fill="#FFFBDF" stroke="none" d="M71 72h21l-21 25zm28 0h8l-24 32h-8zm82 0h21l-21 25z"/>
<path d="M75 113V94h9v19zm19 0V86h9v27zm40 0V91h10v22zm-24 0 8-24 9 3-8 21z" fill="#FBB401"/>
<path d="M84 113V83h10v30zm60 0V87h10v26z" fill="#E4795F"/>
<path d="M183 108h6m-20 24h55" stroke-linecap="round"/>
<path d="M55 32h178l12 20q0 17-18 9-9 10-19 0-9 10-19 0-9 10-19 0-9 10-19 0-9 10-19 0-9 10-19 0-10 10-19 0-9 10-19 0-10 10-19 0-13 6-13-9Z" fill="#FFFAE3"/>
<path d="M56 34h15l-9 18H46zm32 0h16l-4 18H81zm33 0h16v18h-18zm33 0h16l3 18h-18zm33 0h16l7 18h-19zm32 0h13l10 18h-16z" fill="#D95C43" stroke="none"/>
<path d="M44 53h201M16 132h271"/>
<path d="M27 109h22l-3 23H30z" fill="#E28156"/>
<path d="M37 106q-20 3-16-13-5-10 6-15-1-16 12-16 11 2 11 15 11 6 3 17 2 11-16 12Z" fill="#78B878"/>
<path d="M37 109V82m0 11 8-7"/>
<g class="sw-parcel"><path d="M208 102h45v30h-45z" fill="#DA9A59"/>
 <path d="M208 102l10-9h43l-8 9v30l8-10V93" fill="#FFCF84"/>
 <path d="M226 115v-13l9-9h9l-9 9v13z" fill="#FFF1C7" stroke-width="2"/></g>
<path d="M131 17q8-2 13 3 6-5 14-3v8q-8-1-14 3-5-4-13-3z" fill="#F9F4DD" stroke="#FFF" stroke-width="1.5"/>
<path d="M67 21h49m56 0h50" stroke="#FBB401" stroke-width="2"/>
</svg>"""


def commission_html() -> str:
    """A single stack of job sheets beside the shop's goals. Print the last scene for the still view."""
    check_job_sources()
    record, shop, jobs = commission_example()
    charter = record["charter"]
    grant = (f'/goal commission: <span>{esc(charter["path"]).replace("/", "/<wbr>")}</span>'
             '<span>&lt;charter&gt;</span> '
             f'@ <b>{esc(charter["commit"])}</b>, until done or stopped')
    budgets = record["budgets"]
    goals = record["goals"]
    packing = goals[3]
    scores = {key: commission_scores(goals, key) for key in ("start", "03", "04", "target")}
    slowest = scores["04"][3][0]

    def sheet(key, who, label, title, body):
        current = " sw-current" if key == "walk" else ""
        return (f'<div class="sw-paper sw-{key}{current}"><div class="sw-paperhead">{ROLE_ICONS[who]}'
                f'<div><small>{esc(label)}</small><b>{esc(title)}</b></div></div>{body}</div>')

    you, sup = "you", "superintendent"
    # The basket's sheet stays up through the plan and the review: four marks fall in the plan's time, two in the review's.
    holds = commission_holds()
    if {scene[-1] for scene in COMMISSION_SCENES} - {"you", "sup"}:
        raise SystemExit('build_site: a Superintendent scene\'s turn is "you" or "sup"')
    phases = [scene[1] for scene in COMMISSION_SCENES]
    plan, review = holds[phases.index("plan")], holds[phases.index("review")]
    marks = [.5 + i * (plan - 1.6) / 3 for i in range(4)] + [plan + .9 + i * (review - 2.4) for i in range(2)]
    steps = "".join(f'<span style="--at:{delay:.2f}s">{label}</span>' for delay, label in
                    zip(marks, ("Site walk", "Plan", "Plan check", "Build and test", "Both inspections", "Greptile 5/5")))
    sheets = (
        sheet("grant", you, "Your charter", "Shop launch",
              f'<code>{grant}</code><div class="sw-limits"><span>Spend cap <b>${budgets["extras"]["limit"]}</b></span>'
              f'<span>Rehearsal <b>${budgets["testing"]["limit"]}</b></span></div>')
        + sheet("basket", sup, "Job 04", jobs["04"], f'<div class="sw-steps">{steps}</div><b class="sw-stamp">Merged</b>')
        + sheet("order", sup, "+ Job 11", jobs["11"],
                '<div class="sw-time"><span>Slowest order<b>' + slowest + '</b></span>'
                f'<span>Target<b>{packing["target"]} s</b></span></div>'
                '<strong>Where does the order get stuck?</strong>')
        + sheet("refund", you, "Decision 07", "Your call",
                '<strong>Refunds by card only, or store credit too?</strong>'
                '<div class="sw-meanwhile">Job 05 &nbsp;·&nbsp; Checkout <i></i></div>')
        + sheet("held", you, "Job 05", "Leave these for later?",
                '<div class="sw-findings"><span>Generic error for a declined card</span>'
                '<span>No plain text in the receipt email</span></div><b class="sw-stamp">Merge held</b>')
        + sheet("answer", sup, "Job 05", jobs["05"],
                '<div class="sw-findings"><span>You accept both</span><span>All checks pass</span></div>'
                '<b class="sw-stamp">Merged</b>')
        + sheet("walk", you, shop, "Your final walk", SHOP_FRONT))

    # Each reading has its own unit. Only the time falls as the shop improves.
    rows = "".join(f'<div class="sw-goal sw-met"><span>{esc(goal["name"])}</span><b>{label}</b>'
                   '<div><i></i></div></div>' for goal, (label, _) in zip(goals, scores["target"]))
    *_, day, clock, title, detail, turn = COMMISSION_SCENES[-1]
    count = len(COMMISSION_SCENES)
    pips = '<i class="sw-done"></i>' * count
    scenes = [(hold, *scene[1:]) for hold, scene in zip(holds, COMMISSION_SCENES)]
    return (f'<section id="oj" class="sw" data-turn="{turn}" aria-labelledby="sw-title">'
            '<div class="sw-head"><h2 id="sw-title">Watch the Superintendent run a board</h2>'
            '<span>One session runs every job.</span>'
            '<button type="button" class="sw-play" hidden>Play</button></div>'
            '<div class="sw-show" aria-hidden="true">'
            '<div class="sw-office"><div class="sw-desk">' + SUPERINTENDENT_SIGN + '</div>'
            f'<div class="sw-pad">{sheets}</div>'
            '<div class="sw-board"><div class="sw-name">'
            '<svg viewBox="0 0 36 30" fill="#F6F5E9" stroke="#101316" stroke-width="2" stroke-linejoin="round">'
            '<path d="M2 5v21q8-2 16 2 7-4 16-2V5Z" fill="#FBB401"/>'
            '<path d="M5 2q6-1 13 3 6-4 13-3v20q-6-1-13 3-7-4-13-3Zm13 3v19"/>'
            '<path d="M23 3v10l3-2 2 1V2" fill="#FBB401"/></svg>'
            f'<b>{esc(shop)}</b><span>Goals</span></div>{rows}</div></div>'
            '<div class="sw-cap" aria-hidden="true">'
            f'<div class="sw-clock"><span>{day}</span><b>{clock}</b></div>'
            f'<small class="sw-turn"><span>Step {count} of {count}</span><b>Your turn</b></small>'
            f'<strong>{esc(title)}</strong><span>{esc(detail)}</span>'
            f'<div class="sw-pips">{pips}</div></div></div>'
            '<p class="sw-summary">Give <code>/f-commission</code> a goal, review the charter and paste the grant line. '
            'The Superintendent runs every job in one session. At Bramble Books it merges the basket after all checks pass, '
            'including two inspections and Greptile. It adds a job to trace a packing delay. While you decide how refunds work, '
            'checkout continues. Its merge waits for you to decide whether two fixes can wait. '
            'Once all four goals are met, you walk through a purchase and a refund on the real site.</p>'
            '<div class="sw-foot"><span><b>Example</b> One possible run of the <a href="raw/commission-board.html">example board</a>.</span>'
            '<a href="superintendent.html">How a commission works &rarr;</a></div></section>'
            + COMMISSION_JS.replace("__SCENES__", json.dumps(scenes, separators=(",", ":")))
            .replace("__SCORES__", json.dumps(scores, separators=(",", ":"))))


# CSS handles the movement within a scene. Freeze it and the remaining hold
# together, whether the reader pauses, scrolls away or switches tabs.
COMMISSION_JS = r"""<script>(function(){
var root=document.getElementById("oj");
if(!root||!window.IntersectionObserver)return;
var scenes=__SCENES__,scores=__SCORES__,reduce=matchMedia("(prefers-reduced-motion: reduce)");
var button=root.querySelector(".sw-play"),papers=root.querySelectorAll(".sw-paper"),goals=root.querySelectorAll(".sw-goal");
var caption=root.querySelectorAll(".sw-clock span,.sw-clock b,.sw-cap>strong,.sw-cap>span");
var step=root.querySelector(".sw-turn span"),pips=root.querySelectorAll(".sw-pips i");
var index=0,remaining=0,until=0,timer=0,visible=false,playing=false;
function draw(){
 var scene=scenes[index],readings=scores[scene[3]];
 remaining=scene[0]*1000;
 root.dataset.phase=scene[1];
 root.dataset.turn=scene[8];
 root.style.setProperty("--hold",scene[0]+"s");
 step.textContent="Step "+(index+1)+" of "+scenes.length;
 pips.forEach(function(p,i){p.className=i<index?"sw-done":i===index?"sw-now":""});
 papers.forEach(function(p){p.classList.toggle("sw-current",p.classList.contains("sw-"+scene[2]))});
 caption.forEach(function(el,i){el.textContent=scene[i+4]});
 goals.forEach(function(el,i){
  var meter=el.querySelector("i"),value=readings[i][1],was=meter.style.getPropertyValue("--value");
  el.querySelector("b").textContent=readings[i][0];
  el.classList.toggle("sw-met",value===1);
  el.classList.toggle("sw-grew",was!==""&&value>Number(was));
  meter.style.setProperty("--was",was||0);
  meter.style.setProperty("--value",value);
 });
}
function sync(){
 var run=playing&&visible&&!document.hidden;
 root.classList.toggle("sw-running",run);
 button.textContent=playing?"Pause":"Play";
 button.setAttribute("aria-label",button.textContent+" the Superintendent animation");
 if(run&&!timer){
  until=performance.now()+remaining;
  timer=setTimeout(function(){timer=0;index=(index+1)%scenes.length;draw();sync()},remaining);
 }else if(!run&&timer){
  clearTimeout(timer);timer=0;remaining=Math.max(0,until-performance.now());
 }
}
function mode(){
 clearTimeout(timer);timer=0;
 playing=!reduce.matches;
 index=playing?0:scenes.length-1;
 root.classList.toggle("sw-live",playing);
 draw();sync()
}
button.hidden=false;
button.onclick=function(){
 if(!root.classList.contains("sw-live")){
  root.classList.add("sw-live");index=0;draw();
 }
 playing=!playing;sync()
};
document.addEventListener("visibilitychange",sync);
reduce.addEventListener("change",mode);
mode();
new IntersectionObserver(function(entries){
 var e=entries[entries.length-1];visible=e.isIntersecting&&e.intersectionRatio>=.3;sync()
},{threshold:.3}).observe(root.querySelector(".sw-show"))
})()</script>"""


def addon_parts() -> list:
    text = (ROOT / "addons" / "deep-agents" / "README.md").read_text(encoding="utf-8")
    rows = dict(re.findall(r"^\| `([^`]+)` \|(.*)$", text, re.M))
    if sorted(rows) != sorted(ADDON_SHORT):
        raise SystemExit(f"build_site: addons/deep-agents/README.md parts {list(rows)} no longer match ADDON_SHORT")
    for k, row in rows.items():
        gone = [ph for ph in ADDON_SHORT[k][6] if ph not in row]
        if gone:
            raise SystemExit(f"build_site: addons/deep-agents/README.md row {k} no longer says {gone}: update ADDON_SHORT")
    return [ADDON_SHORT[k] for k in rows]


# D19: the add-on card: who it fits, the one question /f-setup asks, the four parts a yes puts in, and the spec plate.
# LangChain's own logos (langchain.com/brand-assets, as supplied: never recoloured or stretched, clear space kept; the gate
# band is dark in both themes, so it carries the dark files). Shown as works-with, never as a partner badge.
# Facts: addons/deep-agents/README.md, starter/requirements.txt, .env.example, deepagents-ref/LEARN.md sections 1, 5 and 6,
# skills/f-setup/SKILL.md ("The one question asked first").
ADDON_Q = "Is this product an AI agent built on LangChain, LangGraph or Deep Agents?"
ADDON_KIT = {
    "installed": [("langchain", "LangChain"), ("langgraph", "LangGraph"), ("deepagents", "Deep Agents")],
    "optional": ("langsmith", "LangSmith", "A free account for tracing and LangGraph Studio; paid hosting later. The add-on needs none of it."),
}


def lc_logo(key: str, name: str, ext_dark: str = "png") -> str:
    return (f'<span class="lcl"><img class="lt" src="assets/brands/langchain/{key}-light.svg" alt="{esc(name)}">'
            f'<img class="dk" src="assets/brands/langchain/{key}-dark.{ext_dark}" alt="{esc(name)}"></span>')


def addon_html(parts: bool = False) -> str:
    """The card on the home page; parts=True (requirements.html) adds each part's detail and the install by hand."""
    root = ROOT / "addons" / "deep-agents"
    readme = (root / "README.md").read_text(encoding="utf-8")
    setup = (ROOT / "skills" / "f-setup" / "SKILL.md").read_text(encoding="utf-8")
    if "deepagents==0.7.54" not in (root / "starter" / "requirements.txt").read_text(encoding="utf-8") or "`deepagents` 0.7.54" not in readme:
        raise SystemExit("build_site: the add-on is no longer on deepagents 0.7.54: update addon_html")
    for text, name, phrases in ((setup, "skills/f-setup/SKILL.md", (ADDON_Q, "yes / no / not sure", "`requirements.txt`, `pyproject.toml` or `package.json`")),
                                (readme, "addons/deep-agents/README.md", ("Not installed by default", "Python 3.11 or later", "pip and network access",
                                                                          "`deepagents` is MIT", "--addon deep-agents", "`--starter`"))):
        gone = [ph for ph in phrases if ph not in text]
        if gone:
            raise SystemExit(f"build_site: {name} no longer says {gone}: update addon_html")
    ok, on, od = ADDON_KIT["optional"]
    icon = lambda k: f'<span class="adi"><svg viewBox="0 0 24 24" aria-hidden="true">{ADDON_ICONS[k]}</svg></span>'
    tiles = "".join(
        f'<li>{icon(ic)}<div class="adpn"><small>{n:02d} &middot; {esc(kind)}</small><h4>{esc(name)}</h4></div>'
        f'<code>{esc(lands)}</code><p>{one}</p>' + (f'<p class="admore">{more}</p>' if parts else "") + '</li>'
        for n, (ic, kind, name, lands, one, more, _ph) in enumerate(addon_parts(), 1))
    logos = "".join(lc_logo(k, n) for k, n in ADDON_KIT["installed"])
    more = ('<p class="adby"><b>By hand</b><code>install.mjs --repo &lt;repo&gt; --addon deep-agents</code><span>Add <code>--starter</code> for the skeleton.</span></p>'
            if parts else '<a class="adby adgo" href="requirements.html#addon"><b>Every part, in detail</b><i aria-hidden="true">&rarr;</i></a>')
    return ('<div class="addon">'
            '<div class="adh"><div class="adhd"><p class="adtags"><span class="adt">Optional add-on</span><span class="adt off">Off by default</span></p>'
            '<h3>Deep Agents</h3>'
            '<p>Extra kit for one kind of product: an AI agent built on LangChain, LangGraph or Deep Agents. '
            'Building anything else? Leave it off.</p><p class="adnone">Topping Out itself needs none of it.</p></div>'
            '<dl class="adplate"><div class="adpv"><dt>Checked against</dt><dd><code>deepagents</code><b>0.7.54</b><i>Pinned</i></dd></div>'
            '<div><dt>Brings</dt><dd>LangChain and LangGraph</dd></div>'
            f'<div><dt>Needs</dt><dd class="adpy">{brand_mark("python", "#3776AB")}Python 3.11+ and pip</dd></div>'
            '<div><dt>Licence</dt><dd>MIT</dd></div></dl></div>'
            '<div class="adgate"><div class="adq"><p class="adk"><i></i><i></i><i></i><span><code>/f-setup</code> asks one question first</span></p>'
            f'<q>{esc(ADDON_Q)}</q><div class="lcrow">{logos}</div></div>'
            '<ul class="adans"><li class="y"><b>Yes</b><span>Four parts go into your <span>repo <i aria-hidden="true">&darr;</i></span></span></li>'
            '<li class="n"><b>No</b><span>Skipped. Nothing is added.</span></li>'
            '<li class="u"><b>Not sure</b><span>It reads your <code>requirements.txt</code>, <code>pyproject.toml</code> or <code>package.json</code> and answers from those.</span></li></ul></div>'
            '<p class="adph"><b>Yes</b><span>installs four parts</span><small>Three always, the skeleton only for a new project</small></p>'
            f'<ol class="adparts{" more" if parts else ""}">{tiles}</ol>'
            f'<div class="adfoot"><div class="adopt"><small>Optional, later</small>{lc_logo(ok, on, "svg")}<span>{esc(od)}</span></div>{more}</div>'
            '<p class="adneed">The logos are LangChain&rsquo;s own, shown as supplied. No partnership or endorsement is implied. '
            'The docs and the package the reference cites are fetched at install, not shipped.</p></div>')


CREWS_CSS = r"""
/* Who does what (sheet 03) only. The Order of works' vocabulary (its two switches, the hard hats, the yes marks, the zones and
   the OUT dockets) comes from ROUTE_CSS, loaded before this; the rules below bind it to #roles and add this sheet's own parts */
#roles .rhead2 .lede{max-width:70ch}
#roles:not(.js) .rsw button[aria-pressed="false"],#roles:not(.js) .pbshow{display:none}
#roles[data-crew="mb"] .c-fb,#roles:not([data-crew="mb"]) .c-mb,#roles[data-yes="lv"] .y-up,#roles:not([data-yes="lv"]) .y-lv{display:none!important}
#roles:not([data-crew="mb"]) .ropt p.c-mb,#roles[data-crew="mb"] .ropt p.c-fb,#roles[data-yes="lv"] .ropt p.y-up,#roles:not([data-yes="lv"]) .ropt p.y-lv{display:block!important;visibility:hidden}
#roles[data-yes="lv"] .ry-g>i,#roles .ry-g.lv>i{background:var(--ground);border-color:var(--brand)}
#roles .ry-g.up>i{background:#FBB401;border-color:#101316}
/* ROUTE_CSS names its hat-and-name .rw; here .rw is also a rule's "why" line, which keeps the reader's own type */
#roles .reader .body .rw{font:inherit;font-size:13.5px;line-height:1.5;letter-spacing:0;text-transform:none}
svg.hh{width:21px;height:14.5px;flex:none}svg.hh+svg.hh{margin-left:-11px}
/* six tabs in one row, in the Order of works' plate: a boxed hat, the name, a line under it */
#roles .tabs{gap:8px;scroll-margin-top:70px}
#roles .tabs .tab{flex:1 1 auto;min-width:0;gap:9px;padding:8px 10px}
#roles .tab.y{margin-left:0}
#roles .tab b{font-size:21px;white-space:nowrap}
#roles .tab span span{white-space:nowrap;font-size:8.5px;letter-spacing:.08em}
#roles .tab .ri,#roles .tab svg.si{width:34px;height:34px;padding:2px;background:#F4F4EF;border:2px solid #101316;flex:none;filter:none!important}
#roles .tab[aria-selected="true"]{background:#F4F4EF;color:#101316;border-color:#101316;box-shadow:inset 0 -5px 0 #FBB401}
#roles .tab:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
@media (min-width:1101px) and (max-width:1379px){#roles .tab span span{display:none}#roles .tab b{font-size:19px}}
/* under the full sheet width they sit three by three, then two by two on a phone: every tab in view, none in a sideways scroller */
@media (max-width:1100px){#roles .tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px 12px;padding:0 5px 5px 0}#roles .tab b{font-size:22px}}
@media (max-width:640px){
 #roles .tabs[role=tablist]{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px;overflow:visible;padding:0 3px 3px 0;margin:16px 0 0;-webkit-mask-image:none;mask-image:none}
 #roles .tabs[role=tablist]>*{max-width:none}#roles .tab{justify-content:flex-start}#roles .tab b{font-size:19px}#roles .tab span span{display:none}
 #roles .tab .ri,#roles .tab svg.si{width:28px;height:28px}
}
/* the desk grows with its sheet instead of fitting the screen: one scroll, the page's, and the section list stays in view beside it */
@media (min-width:1001px){#roles.js .wrap{height:auto}#roles.js .desk{display:block}#roles .pane:not(.full){min-height:460px}
 #roles .side{position:sticky;top:0;align-self:start;max-height:100vh;border-right:0}#roles .pane:not(.full) .reader{border-left:2px solid var(--line);overflow:visible}}
/* ---- the first tab: the crew ---- */
#roles .pane[data-role="overview"] .reader{padding:0}
.rv .rset{margin:0;border:0;padding:16px 24px 14px}
.rv .rvkey{border-top:1px solid var(--line)}
/* the seats: who builds (one crew or the other), who checks, who gives the word */
.pbseats{display:grid;grid-template-columns:minmax(0,2.1fr) minmax(0,1fr) minmax(0,1fr);gap:24px}
.pbg{display:flex;flex-direction:column;min-width:0}
.pbl{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:0 0 12px;padding-bottom:7px;border-bottom:2px solid var(--ink);font:700 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink)}
.pbl i{font-style:normal;font-weight:600;letter-spacing:.04em;text-transform:none;color:var(--ink-3)}
.pbcs{flex:1;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)}
.pbcs.c-mb{grid-template-columns:minmax(0,1fr)}
.pbg>.pbc{flex:1}
.pbflow{display:flex;flex-direction:column;justify-content:center;gap:16px;width:66px;padding:0 4px 0 9px;text-align:center;font:700 8px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2)}
.pbflow svg{display:block;width:44px;height:14px;margin:0 auto 4px;color:var(--ink)}
.pbc{position:relative;display:flex;flex-direction:column;min-width:0;background:var(--ground);border:2px solid var(--ink);box-shadow:5px 5px 0 var(--ink);transition:transform .12s,box-shadow .12s}
.pbc::before{content:"";flex:none;height:7px;border-bottom:2px solid var(--ink);background:var(--hat,#FBB401)}
.pbc:hover{transform:translate(-2px,-2px);box-shadow:7px 7px 0 var(--ink)}
.pbc:hover h5 button{text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:3px;text-underline-offset:3px}
.pbc:has(h5 button:focus-visible){outline:3px solid var(--focus);outline-offset:2px}
.pbch{display:flex;align-items:center;gap:11px;padding:12px 12px 0}
.pbch .ri,.pbph .ri{width:46px;height:46px;flex:none;padding:3px;background:#F4F4EF;border:2px solid #101316}
.pbch small,.pbph small{display:block;margin-top:5px;font:600 9.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.pbc ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.pbc li{position:relative;padding-left:18px;font-size:13.5px;line-height:1.4;color:var(--ink)}
.pbc li code{font:500 12px "Martian Mono",ui-monospace,monospace;background:rgba(251,180,1,.2);padding:1px 4px}
.pbd{flex:1;padding:13px 12px 13px}
.pbd>b,.pbn>b{display:block;margin:0 0 8px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.pbd li::before{content:"";position:absolute;left:1px;top:.4em;width:8px;height:8px;background:#FBB401;border:1.5px solid #101316}
.pbn{padding:10px 12px 12px;border-top:2px solid var(--ink);background:rgba(224,68,47,.09)}
.pbn>b{color:#C42B1C}
:root[data-theme="dark"] .pbn>b{color:#FF7A6E}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .pbn>b{color:#FF7A6E}}
.pbn li::before{content:"";position:absolute;left:1px;top:.62em;width:10px;height:3px;background:#E0442F}
.pbc .rvo{border-top:2px solid var(--ink)}
.pbc .rvo b{font-size:18px}
.pby{display:flex;flex-direction:column;align-items:flex-start;gap:8px;padding:11px 12px 12px;border-top:2px solid var(--ink);background:var(--panel)}
.pby .ry,.crt .ry{flex-wrap:nowrap;align-items:flex-start}.pby .ry>span,.crt .ry>span{min-width:0}.pby .ry>i,.crt .ry>i{margin-top:1px}
.pbcs.c-mb .pbd ul{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px 22px}
.pbc>.rvmore{display:block;padding:9px 12px 10px;border-top:2px solid var(--ink);background:var(--panel)}
/* pick who builds: the two crews as two tickets; the button on each is the crew switch again */
.pbpick{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
.pbp{display:flex;flex-direction:column;min-width:0;border:2px solid var(--ink);background:var(--ground)}
#roles:not([data-crew="mb"]) .pbp-fb,#roles[data-crew="mb"] .pbp-mb{box-shadow:5px 5px 0 var(--ink)}
.pbph{display:flex;align-items:center;gap:12px;padding:12px 14px;border-bottom:2px solid var(--ink)}
.pbph .ri+.ri{margin-left:-6px}
.pbph b{display:block;font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.pbp dl{display:grid;grid-template-columns:auto minmax(0,1fr);margin:0}
.pbp dt{display:flex;align-items:center;min-width:104px;padding:9px 10px;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;border-bottom:1px solid #3A4046}
.pbp dd{margin:0;padding:9px 12px;font-size:14px;line-height:1.45;color:var(--ink);border-bottom:1px solid var(--line)}
.pbpf{display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px;margin-top:auto;padding:11px 14px 12px}
.pbsay{display:inline-flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.pbsay q{quotes:"\201C" "\201D";text-transform:none;letter-spacing:0;font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;padding:5px 7px 4px;background:#FBB401;color:#101316;border:2px solid #101316}
.pbshow{margin-left:auto;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:10px 12px 9px;min-height:36px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);cursor:pointer}
.pbshow:hover{background:var(--panel-2)}
.pbshow[aria-pressed="true"]{background:#FBB401;color:#101316;border-color:#101316;cursor:default}
.pbshow:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.pbshow[aria-pressed="true"] .s0,.pbshow[aria-pressed="false"] .s1{display:none}
/* one job, seat by seat: each lane as a track of tiles, each under the hat of who sits there */
.crlh{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin:0 0 16px}
.crlh .rsw button{display:inline-flex;align-items:center;gap:7px;padding:5px 10px 5px 6px}
.crlh>p{flex:1 1 30ch;margin:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
#roles.js .crlane[data-h]{display:none}
#roles.js[data-host="0"] .crlane[data-h="0"],#roles.js[data-host="1"] .crlane[data-h="1"],#roles.js[data-host="2"] .crlane[data-h="2"]{display:block}
.crlane+.crlane{margin-top:18px}
.crlane>b{display:flex;align-items:center;gap:10px;margin:0 0 12px;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
#roles.js .crlane>b{display:none}
.crt{list-style:none;margin:0;padding:0 3px 3px 0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr)) minmax(0,1.35fr);gap:20px}
.crt li{position:relative;display:flex;flex-direction:column;gap:7px;padding:0 9px 11px;border:2px solid var(--ink);background:var(--ground);box-shadow:3px 3px 0 var(--ink);min-width:0}
.crt li::before{content:"";flex:none;height:6px;margin:0 -9px 3px;border-bottom:2px solid var(--ink);background:var(--hat,#FBB401)}
.crt li:not(:last-child)::after{content:"";position:absolute;right:-20px;top:50%;margin-top:-7px;width:15px;height:14px;background:var(--ink);clip-path:polygon(0 34%,52% 34%,52% 0,100% 50%,52% 100%,52% 66%,0 66%)}
.crl{display:flex;align-items:center;gap:6px;min-height:24px;font:700 9.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2)}
.crl i{font-style:normal}
.crt li strong{font:600 13.5px/1.3 "Public Sans",system-ui,sans-serif;color:var(--ink);overflow-wrap:anywhere}
.crt li small{font-size:12px;line-height:1.35;color:var(--ink-3)}
.crt .ry{margin-top:2px}
.crw .lg{flex:none;display:grid;place-items:center;width:30px;height:30px;border:2px solid #101316;background:#fff}
.crw .lg svg{width:17px;height:17px}.crw .lg.mono svg path{fill:#101316}.crw .lg img{width:20px;height:20px;object-fit:contain}
.crw .lg.qw{background:#615CED;color:#fff;font:800 12px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.02em}
.crw .rsw .lg{width:24px;height:24px;border-width:1.5px}.crw .rsw .lg svg{width:14px;height:14px}
.crlgs{display:flex;flex-wrap:wrap;gap:4px}
.crlgs.lens{gap:3px}.crlgs.lens i{display:grid;place-items:center;width:15px;height:15px;background:#F4F4EF;border:1.5px solid #101316}
.crlgs.lens svg{width:11px;height:11px}
.crloop{list-style:none;display:flex;flex-wrap:wrap;gap:5px 22px;margin:16px 0 0;padding:0;font:600 10.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;color:var(--ink-2)}
.crloop li::before{content:"\21BA\00a0";color:var(--brand);font-weight:700}
@container (max-width:980px){
 .pbseats{grid-template-columns:repeat(2,minmax(0,1fr))}.pbg-b{grid-column:1/-1}
 .crt{grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.crt li::after{display:none!important}
}
@container (max-width:620px){
 .rv .rset{padding:14px 14px 12px}
 .pbseats,.pbpick{grid-template-columns:minmax(0,1fr)}
 .pbcs{grid-template-columns:minmax(0,1fr)}.pbcs.c-mb .pbd ul{grid-template-columns:minmax(0,1fr)}
 .pbflow{display:none}.pbcs{gap:18px}
 .crt{grid-template-columns:repeat(2,minmax(0,1fr))}.crt li:last-child{grid-column:1/-1}
 .pbp dt{min-width:0}.pbshow{margin-left:0}
}
/* ---- a role's own tab ---- */
#roles .spage.jb{max-width:900px;container-type:inline-size}
.jbh{display:flex;align-items:center;gap:16px;margin:2px 0 16px}
.jbh>.ri{width:62px;height:62px;flex:none;padding:5px;background:#F4F4EF;border:2px solid #101316;box-shadow:4px 4px 0 var(--ink)}
#roles .jbh h4.idea1{margin:0 0 9px}
.jbh .who{align-items:center}
.jbin{font:600 9.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
#roles .jb>.lead{margin:0 0 16px;max-width:70ch;font-size:16px;line-height:1.5;color:var(--ink)}
#roles .dn,#roles .dn:has(.no li:only-child){grid-template-columns:minmax(0,7fr) minmax(0,5fr);border:2px solid var(--ink);background:var(--ground)}
#roles .dn>div{padding:14px 16px 16px}
#roles .dn>div+div,#roles .dn:has(.no li:only-child)>div+div{border-top:0;border-left:2px solid var(--ink);background:rgba(224,68,47,.07)}
#roles .dn li{font-size:14.5px}
.jbo{display:grid;grid-template-columns:minmax(0,auto) minmax(0,1fr);gap:12px 20px;align-items:center;margin:18px 0 0}
.jbo .rvo{border:2px solid #101316;box-shadow:3px 3px 0 var(--ink)}
.jbo p{margin:0;font-size:13.5px;line-height:1.5;color:var(--ink-2);max-width:60ch}
.pbsh{display:flex;flex-wrap:wrap;align-items:baseline;gap:5px 12px;margin:26px 0 12px;padding-top:16px;border-top:2px solid var(--ink);font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.pbsh span{font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.pbsec{list-style:none;margin:0;padding:0 4px 4px 0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 14px}
.pbsec button{width:100%;height:100%;display:grid;grid-template-columns:30px minmax(0,1fr);align-content:start;gap:3px 8px;padding:9px 11px 10px;text-align:left;font:inherit;color:var(--ink);background:var(--ground);border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink);cursor:pointer;transition:transform .12s,box-shadow .12s,background .12s}
.pbsec button:hover,.pbsec button:focus-visible{background:#FBB401;color:#101316;border-color:#101316;transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink)}
.pbsec .sno{grid-row:1/3;font:800 18px/1.1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.pbsec b{font:800 18px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.pbsec small{grid-column:2;font-size:12.5px;line-height:1.35;color:var(--ink-3)}
.pbsec button:hover .sno,.pbsec button:hover small,.pbsec button:focus-visible .sno,.pbsec button:focus-visible small{color:#101316}
.pbsec.one{grid-template-columns:minmax(0,1fr)}
.crt.crt3{grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:0 0 14px}
.crt3 li::after{display:none!important}
.crt.crt3 li strong{font:800 19px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.crt.crt3 li small{font-size:13px}
#roles .jb .jobnote{margin:14px 0 0;max-width:70ch}
#roles .jb .ropt{margin:0 0 14px}
#roles .jb .rvnote{margin-top:14px}
#roles .jb .rvnote code,#roles .jb .ropt code{white-space:normal}
/* your words, each under its yes mark */
#roles .reader .body ul.ywords li{grid-template-columns:minmax(0,236px) minmax(0,1fr);align-items:start;gap:8px 18px;padding:12px 0}
#roles .ywords a{display:block;font-size:14.5px}
#roles .reader .body .ywords p{margin:3px 0 0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
@container (max-width:560px){
 #roles .dn,#roles .dn:has(.no li:only-child){grid-template-columns:minmax(0,1fr)}
 #roles .dn>div+div,#roles .dn:has(.no li:only-child)>div+div{border-left:0;border-top:2px solid var(--ink)}
 .jbo,.pbsec,.crt.crt3{grid-template-columns:minmax(0,1fr)}.jbo .rvo{justify-self:start}
 .jbh{align-items:flex-start;gap:12px}.jbh>.ri{width:48px;height:48px;padding:3px}
}
@media (max-width:640px){#roles .reader .body ul.ywords li{grid-template-columns:minmax(0,1fr)}}
/* on a narrow sheet the section list is a strip of chips above the reader, not a column that pushes the page down */
@media (max-width:1000px){
 #roles .side{display:flex;flex-wrap:wrap;align-items:center;gap:7px;padding:12px 14px 13px}
 #roles .side .swd{flex:1 1 100%;display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin:0 0 3px}
 #roles .side .wsw{flex:0 1 260px;margin:0}#roles .side .wnote{margin:0}
 #roles .side h3{display:none}#roles .side ul{display:contents}
 #roles .srow{width:auto;padding:7px 10px 6px;border:2px solid var(--line)}
 #roles .srow b,#roles .srow.job b{font-size:15.5px}
 #roles .srow.on{border-color:#101316;background:#FBB401;color:#101316}#roles .srow.on i{color:#101316}
 #roles .srow:hover b{color:inherit}
}
@media (prefers-reduced-motion:reduce){.pbc,.pbsec button{transition:none}}
"""


# who builds, row by row: (the row, a master builder, a foreman and builder). METHOD.md section 4, "The crew carries over"
CREW_PICK = [
    ("Use it when", "you want your strong model to build too: a frontier model can plan and build a job of any difficulty itself",
     "you want a very fast model, or a cheaper and less capable one, doing the coding"),
    ("Why", "no handoffs and no work orders; every check stays the same",
     "a strong foreman plans, writes exact work orders and reviews every step, so the builder can't drift or make design calls"),
    ("The model", "one strong model doing both, in Claude Code, codex or agy", "a strong foreman; the builder on anything"),
]
# a master builder job seat by seat, in each program it can run in: plan, plan check, build, lens, independent, Greptile, merge.
# No reader is ever its own model family: METHOD.md section 4, "MASTER BUILDER"
CREW_MB_LANES = [
    ("In Claude Code", [["Plan", "Claude"], ["Plan check", "codex · Gemini"], ["Build", "Claude"], ["Lens inspection", "9 inspectors"],
                        ["Independent inspection", "codex"], ["Greptile, CI"], ["You merge", "(or your goal, unattended)"]]),
    ("In codex", [["Plan", "codex"], ["Plan check", "Claude · Gemini", "(no codex seat)"], ["Build", "codex"], ["Lens inspection", "9 inspectors", "on its own model"],
                  ["Independent inspection", "Claude Code"], ["Greptile, CI"], ["You merge", "(or your goal, unattended)"]]),
    ("In agy, on a Gemini model", [["Plan", "Gemini"], ["Plan check", "codex · Claude", "(no Gemini seat)"], ["Build", "Gemini"], ["Lens inspection", "9 inspectors", "on its own model"],
                                   ["Independent inspection", "Claude Code", "(codex if Claude is unavailable)"], ["Greptile, CI"], ["You merge", "(or your goal, unattended)"]]),
]


def check_crew_sources() -> None:
    """The two crews say what METHOD.md section 4 says."""
    method = (ROOT / "METHOD.md").read_text(encoding="utf-8")
    for must in ("**No reader is ever its own model family.**", "(claude → codex; codex → claude; gemini → claude, or codex when claude is unavailable)",
                 "a frontier model can plan and build a job of any difficulty itself", "a fast model, or a cheaper and less capable one, doing the coding",
                 "The lens agents run on the master builder's own model"):
        if must not in method:
            raise SystemExit(f"build_site: METHOD.md no longer says {must!r}: re-check CREW_PICK and CREW_MB_LANES")


# Who does what speaks the Order of works' language: the same hard hats (one colour a role) and the same three yes marks
CREW_NAME = {"you": "You", "foreman": "Foreman", "builder": "Builder", "master": "Master builder", "inspectors": "Inspectors", "others": "Other model families"}
CREW_HAT = {"you": ("#E0442F",), "foreman": ("#F4F4EF",), "builder": ("#FBB401",), "master": ("#F07D1A",), "inspectors": ("#3FAE6A", "#B98AE0"), "others": ("#B98AE0",),
            "lens": ("#3FAE6A",)}


def crew_hat(r: str) -> str:
    return "".join('<svg class="hh" viewBox="3 8 42 29" aria-hidden="true" focusable="false">'
                   f'<path d="M9 30C9 18 16 11 24 11S39 18 39 30Z" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/>'
                   f'<rect x="5" y="29.5" width="38" height="5.5" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/></svg>' for f in CREW_HAT[r])


def crewman(r: str) -> str:
    return f'<span class="rw r-{r}">{crew_hat(r)}<i>{CREW_NAME[r]}</i></span>'


def yes_mark(kind: str, word: str = "") -> str:
    """One yes mark, as the Order of works draws it. goal: given up front by a /goal, or waited for live. word: always the owner's own."""
    q = "".join(f"<q>{esc(x)}</q>" for x in word.split(" · ")) if word else ""
    if kind == "word":
        return f'<span class="ry ry-w"><i aria-hidden="true"></i><b>Your word only</b>{q}</span>'
    live = "Waits for you" if kind == "goal" else "On your PR yes"
    return (f'<span class="ry ry-g"><i aria-hidden="true"></i><span class="y-up"><b>Yes given</b><em>/goal</em></span>'
            f'<span class="y-lv"><b>{live}</b>{q}</span></span>')


YES_KEY = ('<li><span class="ry ry-g up"><i aria-hidden="true"></i></span>Yes given up front, in a /goal</li>'
           '<li><span class="ry ry-g lv"><i aria-hidden="true"></i></span>Waits for your word, live</li>'
           '<li><span class="ry ry-w"><i aria-hidden="true"></i></span>Your word only: never a /goal&rsquo;s</li>')


def crew_switch(label: str, key: str, opts) -> str:
    return (f'<div class="rsw" role="group" aria-label="{label}"><span>{label}</span>'
            + "".join(f'<button type="button" data-set="{key}" data-v="{v}" aria-pressed="{"true" if n == 0 else "false"}">{t}</button>'
                      for n, (v, t) in enumerate(opts)) + '</div>')


YES_SWITCH_HTML = ('<p class="y-up">One line, <code>/goal commission</code> for a whole board inside a charter you approved, '
                   'is your yes at every <span class="ry ry-g up"><i aria-hidden="true"></i></span> mark, for the jobs it lists: a stop holds that line of work and asks you. Without a commission, <code>/goal autonomous run</code> for a job or <code>/goal night shift</code> for several does the same, and any stop ends the run and waits for you.</p>'
                   '<p class="y-lv">You stay. At every <span class="ry ry-g lv"><i aria-hidden="true"></i></span> mark it stops and waits for your word: go, open the PR, merge.</p>')

# The seats on the first tab, one card a role: (icon, hat colour, name, line, does, never heading, never, OUT docket or None, the link's words).
# Each line is METHOD.md section 0's role table, said short; the inspectors' are section 0's sentence and section 8.
CREW_CARDS = {
    "f": ("foreman", "#F4F4EF", "Foreman", "Plans, writes, reviews",
          ["Plans each job and settles every design question", "Writes every work order", "Reviews every change, and checks the test runs on disk",
           "Runs the lens inspection and keeps the records"],
          "Never", ["Writes product code while the builder is building"],
          ("Work orders", "Exact tasks, each with its tests."), "Its job and playbook"),
    "b": ("builder", "#FBB401", "Builder", "Builds what is written",
          ["Sets up its own copy of the code", "Writes the code and its tests, and commits", "Runs the checks and saves their results",
           "Fixes what the foreman accepts from each inspection"],
          "Never", ["Makes design decisions", "Pushes or merges on its own"],
          ("Commits, one per task", "A test that breaks stops the work."), "Its job and playbook"),
    "m": ("master", "#F07D1A", "Master builder", "Plans and builds, in one session",
          ["Plans the job, then builds it test-first", "Has its plan read by other model families before any code",
           "Runs both inspections, each read by someone else", "Does the foreman&rsquo;s end game: the ledger, the report, the close"],
          "Never", ["Reviews its own work: every review is someone else&rsquo;s"],
          ("Commits, one per task", "No work orders, so no handoffs."), "Its job, step by step"),
    "i": ("inspectors", "#3FAE6A", "Inspectors", "Find, never fix",
          ["Read the plan cold, before any code", "Read every change: up to nine fresh lens agents, one angle each",
           "Read it again from outside: a fresh session of another model family"],
          "Never", ["Fix what they find", "Decide what gets fixed"],
          ("Findings, never fixes", "Each one checked before it is accepted."), "Their job, read by read"),
    "y": ("you", "#E0442F", "You", "Give the word",
          ["Start each job: one <code>/goal</code> line, or &ldquo;go&rdquo; live", "Give your word for each act that needs it",
           "Read the morning report, or watch the PR live"],
          "Never have to", ["Choose between technical options"], None, "Your part, and what a /goal covers"),
}
# a foreman and builder job, seat by seat, to set beside the master builder's lanes: METHOD.md sections 4 to 10
CREW_FB_LANE = [("foreman", "Plan", "Foreman", "every decision, before any code"),
                ("others", "Plan check", "Other model families", "never the foreman&rsquo;s own"),
                ("builder", "Build", "Builder", "work order by work order, test-first"),
                ("lens", "Lens inspection", "Up to 9 inspectors", "fresh agents, run by the foreman"),
                ("others", "Independent inspection", "Another model family", "in a fresh session"),
                ("bot", "Greptile, CI", "on every PR", "")]


def crews_pane() -> str:
    """Who does what's first tab, "Two crews": the Order of works' two switches and key; the seats on a job as one card a role
    (who builds, by the crew switch; who checks; who gives the word); the two crews as two tickets (CREW_PICK, row by row);
    then one job seat by seat: a master builder in each of its three programs, one shown at a time, beside the same track
    for a foreman and builder."""
    check_crew_sources()
    rows, charts = CREW_PICK, CREW_MB_LANES
    kind = ["master", "others", "master", "lens", "others", "bot", "you"]
    hatc = {"master": "#F07D1A", "foreman": "#F4F4EF", "builder": "#FBB401", "others": "#B98AE0", "lens": "#3FAE6A", "bot": "var(--panel-2)", "you": "#E0442F"}

    def card(key):
        ic, colour, name, line, does, never_h, never, out, more = CREW_CARDS[key]
        foot = (f'<div class="rvo"><i>Out</i><span><b>{out[0]}</b><small>{out[1]}</small></span></div>' if out else
                f'<div class="pby">{yes_mark("goal", "go · merge")}{yes_mark("word")}</div>')
        return (f'<article class="pbc" style="--hat:{colour}"><div class="pbch">{ROLE_ICONS[ic]}<div><h5><button type="button" data-rtab="{key}">{name}</button></h5>'
                f'<small>{line}</small></div></div>'
                f'<div class="pbd"><b>{"You do" if key == "y" else "Does"}</b><ul>{"".join(f"<li>{x}</li>" for x in does)}</ul></div>'
                f'<div class="pbn"><b>{never_h}</b><ul>{"".join(f"<li>{x}</li>" for x in never)}</ul></div>{foot}'
                f'<span class="rvmore">{more} <span aria-hidden="true">&rarr;</span></span></article>')

    def pick(cls, col, icons, title, sub, v, word, goal):
        dl = "".join(f"<dt>{inline(r[0])}</dt><dd>{inline(cap(r[1 + col]))}</dd>" for r in rows)
        return (f'<article class="pbp {cls}"><div class="pbph">{icons}<div><b>{title}</b><small>{sub}</small></div></div><dl>{dl}</dl>'
                f'<div class="pbpf"><span class="pbsay">Live <q>{word}</q> in a goal <q>{goal}</q></span>'
                f'<button type="button" class="pbshow" data-set="crew" data-v="{v}" aria-pressed="{"true" if v == "fb" else "false"}">'
                f'<span class="s1">Showing</span><span class="s0">Show this crew</span></button></div></article>')

    # each tile's logos: who sits in that seat, read from the lane's own words
    marks = [("Claude Code", "claude", "#D97757"), ("Claude", "claude", "#D97757"), ("codex", "openai", ""), ("Gemini", "gemini", "#4285F4")]

    def seat_logos(i, st):
        if i == 5:
            return '<span class="crlgs">' + brand_mark("img:greptile", "") + brand_mark("github", "") + "</span>"
        if i == 3:
            n = int(re.match(r"(\d+)", st[1]).group(1)) if len(st) > 1 and re.match(r"\d+", st[1]) else 0
            return ('<span class="crlgs lens" aria-hidden="true">' + "".join('<i><svg viewBox="0 0 24 24">' + STEP_ICONS["lens"] + "</svg></i>" for _ in range(n)) + "</span>")
        text, out = " ".join(st[1:2]), []
        for tok in re.split(r"\s*·\s*", text):
            if tok.strip().startswith("Qwen"):
                out.append('<span class="lg qw" aria-hidden="true">Qw</span>')
                continue
            for name, m, c in marks:
                if tok.strip().startswith(name):
                    out.append(brand_mark(m, c))
                    break
        return '<span class="crlgs">' + "".join(out) + "</span>" if out else ""

    def host_logo(t):
        for key, m, c in (("Claude Code", "claude", "#D97757"), ("codex", "openai", ""), ("Gemini", "gemini", "#4285F4")):
            if key in t:
                return brand_mark(m, c)
        return ""

    def tile(k, label, logos, strong, smalls):
        hat = crew_hat(k) if k != "bot" else ""
        return (f'<li style="--hat:{hatc[k]}"><span class="crl">{hat}<i>{label}</i></span>{logos}'
                + (f"<strong>{strong}</strong>" if strong else "") + "".join(f"<small>{x}</small>" for x in smalls) + "</li>")

    merge = f'<li style="--hat:{hatc["you"]}"><span class="crl">{crew_hat("you")}<i>You merge</i></span>{yes_mark("goal", "merge")}<small>Nothing merges without your yes.</small></li>'
    lanes = ('<section class="crlane c-fb"><ol class="crt">'
             + "".join(tile(k, lab, seat_logos(i, ["", who]) if i in (3, 5) else "", who, [x] if x else []) for i, (k, lab, who, x) in enumerate(CREW_FB_LANE))
             + merge + '</ol></section>')
    hosts = ""
    for h, (t, steps) in enumerate(charts):
        name = re.sub(r"^In ", "", t).split(",")[0]
        hosts += f'<button type="button" data-hostset="{h}" aria-pressed="{"true" if h == 0 else "false"}">{host_logo(t)}{esc(name)}</button>'
        tiles = "".join(tile(kind[i], inline(st[0]), seat_logos(i, st), inline(st[1]) if len(st) > 1 else "on every PR", [inline(x) for x in st[2:]])
                        for i, st in enumerate(steps[:-1]))
        lanes += f'<section class="crlane c-mb" data-h="{h}"><b>{host_logo(t)}{inline(t)}</b><ol class="crt">{tiles}{merge}</ol></section>'
    arrow_r = '<svg viewBox="0 0 44 14" aria-hidden="true"><path d="M2 7h36" stroke="currentColor" stroke-width="2.5"/><path d="M34 2l6 5-6 5" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>'
    arrow_l = '<svg viewBox="0 0 44 14" aria-hidden="true"><path d="M42 7H6" stroke="currentColor" stroke-width="2.5"/><path d="M10 2l-6 5 6 5" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>'
    legend = "".join(f"<li>{crewman(r)}</li>" for r in CREW_NAME)

    def zone(chip, line):
        return f'<div class="rvz"><div class="rvh"><b>{chip}</b><h4>{line}</h4></div>'

    return ('<section class="spage ovw rv crw" id="crews-map">'
            '<div class="rset"><div class="ropt">' + crew_switch("Crew", "crew", [("fb", "Foreman + builder"), ("mb", "Master builder")])
            + '<p class="c-fb">The foreman plans, writes each work order and checks every change. It never writes product code. The builder builds.</p>'
            '<p class="c-mb">One session plans each job and builds it. Every review is still done by someone else.</p></div>'
            '<div class="ropt">' + crew_switch("Your yes", "yes", [("up", "Up front"), ("lv", "Live")]) + YES_SWITCH_HTML + '</div></div>'
            f'<div class="rvkey"><b>Key</b><ul class="rvhats">{legend}</ul><ul class="ykey">{YES_KEY}</ul></div>'
            # A: the seats
            + zone("On every job", '<span class="c-fb">One plans and checks. One builds. Others inspect. You give the word.</span>'
                   '<span class="c-mb">One plans and builds. Others inspect. You give the word.</span>')
            + '<div class="pbseats">'
            '<div class="pbg pbg-b"><span class="pbl">Builds it <i>one crew or the other, your pick</i></span>'
            f'<div class="pbcs c-fb">{card("f")}<div class="pbflow" aria-hidden="true"><div>{arrow_r}Work order</div><div>{arrow_l}Report</div></div>{card("b")}</div>'
            f'<div class="pbcs c-mb">{card("m")}</div></div>'
            f'<div class="pbg"><span class="pbl">Checks it</span>{card("i")}</div>'
            f'<div class="pbg"><span class="pbl">Gives the word</span>{card("y")}</div></div></div>'
            # B: pick who builds
            + zone("Your pick", "Pick who builds. It is about the model, not how hard the job is.")
            + '<div class="pbpick">'
            + pick("pbp-fb", 1, ROLE_ICONS["foreman"] + ROLE_ICONS["builder"], "Foreman and builder", "A fast or cheap model codes", "fb", "go, foreman", "&hellip;, foreman")
            + pick("pbp-mb", 0, ROLE_ICONS["master"], "Master builder", "Your strong model plans and builds", "mb", "go, master builder", "&hellip;, master builder")
            + '</div><p class="rvnote">Your first job asks which you want, with no recommendation. Your answer holds for the jobs after it until you say another. '
            'An autonomous run or a night shift with no crew on record can&rsquo;t ask, so that job runs as foreman and builder.</p></div>'
            # C: one job, seat by seat
            + zone("The same checks", "The plan check and the last inspection come from another model family.")
            + '<div class="crlh c-fb"><p>A foreman and builder job, seat by seat. The plan check and the independent inspection always go to a model family that is not the foreman&rsquo;s.</p></div>'
            f'<div class="crlh c-mb"><div class="rsw" role="group" aria-label="Master builder in"><span>Master builder in</span>{hosts}</div>'
            '<p>The same route in each tool, each in its own Orca pane. Only the seats change. The lens inspectors are fresh agents, on the master builder&rsquo;s own model.</p></div>'
            + lanes +
            '<ul class="crloop"><li>plan-check findings go back to the plan</li>'
            '<li><span class="c-fb">every accepted fix goes back to the builder, as a test-first work order</span><span class="c-mb">every accepted fix goes back to the build, test-first</span></li>'
            '<li>Greptile: three rounds, a fourth asks you</li></ul>'
            '<p class="rvnote">Every step in order, and what each one hands on: <a href="route.html">Order of works &rarr;</a></p></div>'
            '</section>')


def enforced_rows() -> list:
    """README "What software enforces, and what is only instructed": (promise, enforced by, the rest of that cell, not prevented)."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    sec = re.search(r"^## What software enforces, and what is only instructed\s*\n(.*?)(?=^## )", text, re.S | re.M)
    if not sec:
        raise SystemExit("build_site: README.md needs '## What software enforces, and what is only instructed'")
    rows = []
    for ln in sec.group(1).splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0] in ("Promise", "") or set(cells[0]) <= set("-: "):
            continue
        m = re.match(r"\*\*(.+?)\*\*[:,]?\s*(.*)$", cells[1])
        if not m:
            raise SystemExit(f"build_site: README enforced table row {cells[0]!r} has no bold 'enforced by'")
        rows.append((cells[0], m.group(1).rstrip(":,"), m.group(2), cells[2]))
    if len(rows) < 4:
        raise SystemExit("build_site: README enforced table has too few rows")
    return rows


def enforced_html() -> str:
    """The README's table as a register in two sets, the README's own two: backed by a script, and site rule.
    Each row's plate says no more than the README's "enforced by" words; the strongest rows come first."""
    lock = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3.5 5.5V4a2.5 2.5 0 0 1 5 0v1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="2" y="5.5" width="8" height="5.5" fill="currentColor"/></svg>'
    post = '<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="1" y="1" width="10" height="6" fill="currentColor"/><rect x="5.2" y="7" width="1.6" height="4.5" fill="currentColor"/></svg>'
    plate = ('<svg class="eg" viewBox="0 0 48 48" aria-hidden="true"><rect x="2" y="2" width="44" height="44" fill="#1E7B4A" stroke="#101316" stroke-width="2"/>'
             '<g fill="#0E3D25"><circle cx="8" cy="8" r="1.8"/><circle cx="40" cy="8" r="1.8"/><circle cx="8" cy="40" r="1.8"/><circle cx="40" cy="40" r="1.8"/></g>'
             '<path d="M17 22v-5a7 7 0 0 1 14 0v5" fill="none" stroke="#F4F4EF" stroke-width="3.2"/><rect x="13" y="22" width="22" height="15" fill="#F4F4EF"/>'
             '<circle cx="24" cy="28" r="2.4" fill="#1E7B4A"/><rect x="23" y="28" width="2" height="5.5" fill="#1E7B4A"/></svg>')
    sign = ('<svg class="eg" viewBox="0 0 48 48" aria-hidden="true"><rect class="pst" x="22" y="27" width="4" height="17"/><rect class="pst" x="14" y="43" width="20" height="3"/>'
            '<rect x="3" y="3" width="42" height="25" rx="2" fill="#1F5FA8" stroke="#101316" stroke-width="2"/>'
            '<rect x="9" y="9" width="30" height="3" fill="#fff"/><rect x="9" y="14.5" width="30" height="3" fill="#fff"/><rect x="9" y="20" width="19" height="3" fill="#fff"/></svg>')
    order = ("Enforced", "In part", "When used", "Instruction")
    rows = []
    for promise, by, rest, gap in enforced_rows():
        kind = "ins" if by.startswith("instruction") else "chk"
        # the label says no more than the README's own "enforced by" words: a script used only when called, or one that covers part of it
        # (a check the foreman runs is part script, part instruction: the README says one lane's tree comparison is not scripted)
        label = "Instruction" if kind == "ins" else "When used" if "when used" in by else "In part" if ("plus instruction" in by or "foreman runs" in by) else "Enforced"
        # the README cell is "**by** rest": a rest that opens with a bracket carries on the same sentence
        tail = rest.rstrip(".")
        how = inline(cap(by)) + ((" " + inline(tail) if tail[:1] in "(," else ". " + inline(tail[:1].upper() + tail[1:])) if tail else "") + "."
        # what holds it, by name: the first script the README cell names, or failing that the first file or skill it names
        spans = re.findall(r"`([^`]+)`", by + " " + rest)
        script = next((s for s in spans if re.search(r"\.(mjs|ts|sh|py)\b", s)), "")
        held = script or (spans[0] if spans else "")
        if not held:
            raise SystemExit(f"build_site: README enforced table row {promise!r} names no file or skill")
        if kind == "ins" and script:
            raise SystemExit(f"build_site: README enforced table row {promise!r} is an instruction but names a script: check its label")
        what = "Script" if script else "Skill" if held.startswith("/") else "In" if held.endswith("/") else "Written in"
        # under the promise, the README's own "enforced by" words (who runs it), unless the plate already says exactly that
        words = "" if by.lower() == label.lower() else f"<small>{inline(cap(by))}</small>"
        name = held if held.startswith("/") else re.search(r"[^/]+/?$", held).group(0)
        cls = "rule" if kind == "ins" else "full" if label == "Enforced" else "part"
        li = (f'<li class="{cls}"><details><summary><span class="em">{post if kind == "ins" else lock}{label}</span><b>{inline(promise)}{words}</b>'
              f'<span class="eh">{what}<code>{esc(name)}</code></span><i aria-hidden="true"></i></summary>'
              f'<div class="ed"><p><span class="elb">How it holds</span>{how}</p>'
              f'<p class="egap"><span class="elb">What it doesn&rsquo;t stop</span>{inline(gap[:1].upper() + gap[1:])}.</p></div></details></li>')
        rows.append((order.index(label), kind, cls, li))
    rows.sort(key=lambda r: r[0])  # stable: the README's order holds within a label
    locked = [r for r in rows if r[1] == "chk"]
    ruled = [r for r in rows if r[1] == "ins"]
    if not locked or not ruled:
        raise SystemExit("build_site: README enforced table needs both scripted rows and instruction rows")
    limited = sum(1 for r in locked if r[2] == "part")
    n = len(rows)
    num = lambda k: ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[k] if k < 10 else str(k)
    limits = (f" {cap(num(limited))} of them {'covers' if limited == 1 else 'cover'} only part, or only when used." if limited else "")
    pips = "".join(f'<i class="{r[2]}"></i>' for r in rows)
    tally = f"{n} promises: {len(locked)} backed by a script, {len(ruled)} site {'rule' if len(ruled) == 1 else 'rules'}"

    def group(cls, icon, title, note, members):
        return (f'<section class="enf-g {cls}" aria-labelledby="enf-{cls}"><div class="enf-gh">{icon}<b aria-hidden="true">{len(members)}</b>'
                f'<div><h4 id="enf-{cls}">{title} <small>{len(members)} of {n}</small></h4><p>{note}</p></div></div>'
                f'<ul>{"".join(m[3] for m in members)}</ul></section>')
    readme = f'https://github.com/{esc(INSTALL["repo"])}#what-software-enforces-and-what-is-only-instructed'
    return ('<div class="enf" id="enf"><div class="enf-h"><div><h3>Enforced, or only instructed <small>from the README</small></h3>'
            '<p>Most of the method is instructions the agents follow; a few checks are scripts that refuse.</p></div>'
            f'<div class="enf-t"><span class="enf-p" role="img" aria-label="{tally}">{pips}</span>'
            f'<span class="enf-n" aria-hidden="true"><b>{len(locked)}</b> backed by a script <b>{len(ruled)}</b> site {"rule" if len(ruled) == 1 else "rules"}</span></div></div>'
            + group("lk", plate, "Backed by a script", "A script does some or all of the checking." + limits, locked)
            + group("sr", sign, "Site rule", "The agents follow it. No script in the package holds it.", ruled)
            + '<div class="enf-f"><span>Open a row for how it holds, and what it doesn&rsquo;t stop.</span>'
            f'<a href="{readme}">The table in the README &#8599;</a>'
            '<button type="button" class="enf-all" aria-expanded="false" hidden>Open all</button></div></div>'
            '<script>(function(){var e=document.getElementById("enf");if(!e)return;var a=e.querySelector(".enf-all"),d=[].slice.call(e.querySelectorAll("details"));if(!a||!d.length)return;'
            'function all(){return d.every(function(x){return x.open})}'
            'function sync(){var on=all();a.textContent=on?"Close all":"Open all";a.setAttribute("aria-expanded",on?"true":"false")}'
            'a.hidden=false;a.addEventListener("click",function(){var on=!all();d.forEach(function(x){x.open=on});sync()});'
            'd.forEach(function(x){x.addEventListener("toggle",sync)})})()</script>')


def snag_html(gaps: list) -> str:
    """Known gaps, as a snag list ticket in the same family as the register above it: a stub, a perforation, one unticked box per gap."""
    n = len(gaps)
    return ('<aside class="snag" aria-labelledby="snag-h"><div class="snag-s"><span>Snag list</span><h3 id="snag-h">Known gaps</h3>'
            f'<small>{n} listed</small></div><ol>'
            + "".join(f'<li><b aria-hidden="true">{k:02d}</b><span>{inline(g)}</span><i>Open</i></li>' for k, g in enumerate(gaps, 1))
            + "</ol></aside>")

# The phone layer, last in every page's CSS: what hover does on a computer happens on a touch screen when it scrolls
# into view (TOUCH_JS adds .touch to <html> and the classes below), and the layouts that crowd a phone loosen.
PHONE_CSS = r"""
.touch .card.inview .shot img{transform:translateY(calc(-100% + 100cqh));transition:transform 6s cubic-bezier(.45,.05,.4,1) .5s}
.touch .card.inview .shot::after{opacity:0}
.touch .hsign.swing{animation:sign-swing .95s linear}
.touch .topout.lit .fl .pl{fill:#FBB401}.touch .topout.lit .fl text{fill:#101316}
.touch .topout.lit .fl:nth-of-type(1) .pl,.touch .topout.lit .fl:nth-of-type(1) text{transition-delay:.1s}
.touch .topout.lit .fl:nth-of-type(2) .pl,.touch .topout.lit .fl:nth-of-type(2) text{transition-delay:.35s}
.touch .topout.lit .fl:nth-of-type(3) .pl,.touch .topout.lit .fl:nth-of-type(3) text{transition-delay:.6s}
.touch .topout.lit .fl:nth-of-type(4) .pl,.touch .topout.lit .fl:nth-of-type(4) text{transition-delay:.85s}
.touch .topout.lit .fl:nth-of-type(5) .pl,.touch .topout.lit .fl:nth-of-type(5) text{transition-delay:1.1s}
.touch .topout.lit .fl:nth-of-type(n+6) .pl,.touch .topout.lit .fl:nth-of-type(n+6) text{transition-delay:1.35s}
.touch .cut .nd:focus .hit{stroke:var(--tg)}.touch .phs[data-step]:focus .vb{color:var(--brand)}
@media (prefers-reduced-motion:reduce){.touch .card.inview .shot img{transition:none;transform:none}.touch .hsign.swing{animation:none}}
/* tab rows on the desk sheets wrap rather than push the page sideways (phones scroll them instead, below) */
@media (min-width:641px){.lb .tabs,.rp .tabs{flex-wrap:wrap;row-gap:8px}}
@media (max-width:640px){
.tabs[role=tablist]{display:flex!important;grid-template-columns:none!important;flex-wrap:nowrap!important;overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:none;
 padding:6px 4px 8px 6px;margin-left:-6px;margin-right:-4px}
.tabs[role=tablist].more{-webkit-mask-image:linear-gradient(90deg,#000 86%,transparent);mask-image:linear-gradient(90deg,#000 86%,transparent)}
.tabs[role=tablist]::-webkit-scrollbar{display:none}
.tabs[role=tablist]>*{flex:0 0 auto!important;width:auto!important;min-width:0;max-width:80vw}
}
@media (max-width:420px){.mbar .where{display:none}}
@media (max-width:980px){.rq .pass{order:1}}
"""

TOUCH_JS = r"""<script>(function(){
/* a tab row that scrolls (phones): fade its edge only while more tabs are hidden, and keep the selected tab in view */
[].forEach.call(document.querySelectorAll(".tabs[role=tablist]"),function(t){
function more(){t.classList.toggle("more",t.scrollWidth-t.clientWidth-t.scrollLeft>4)}
function into(b){if(!b||t.scrollWidth<=t.clientWidth)return;var l=b.getBoundingClientRect().left-t.getBoundingClientRect().left+t.scrollLeft;
if(l<t.scrollLeft||l+b.offsetWidth>t.scrollLeft+t.clientWidth)t.scrollLeft=Math.max(0,l-12);more()}
t.addEventListener("scroll",more,{passive:true});addEventListener("resize",more);
t.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest("[role=tab]");if(b)setTimeout(function(){into(b)},0)});
function first(){into(t.querySelector("[aria-selected=true]"));more()}first();addEventListener("load",first)});
if(!window.matchMedia||!matchMedia("(hover:none)").matches)return;
document.documentElement.classList.add("touch");if(!("IntersectionObserver" in window))return;
if(matchMedia("(prefers-reduced-motion:reduce)").matches)return;
function once(sel,cls,th){var els=document.querySelectorAll(sel);if(!els.length)return;
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add(cls);io.unobserve(e.target)}})},{threshold:th});
[].forEach.call(els,function(el){io.observe(el)})}
once(".card","inview",.7);once(".hsign","swing",.9);once(".topout","lit",.45)})()</script>"""

BASE_CSS = r"""

/* the welcome: Kai's badge and a speech bubble, bottom right, first visit only */
.welcome{position:fixed;right:22px;bottom:22px;z-index:70;display:flex;align-items:flex-end;gap:10px;max-width:440px;transform:translateY(30px);opacity:0;transition:transform .45s cubic-bezier(.3,1.4,.5,1),opacity .3s}
.welcome.on{transform:none;opacity:1}
.welcome .wbadge{flex:none;width:96px;height:96px;filter:drop-shadow(3px 4px 0 rgba(0,0,0,.3))}
.welcome .wbub{position:relative;margin-bottom:34px;padding:16px 18px 14px;background:#FBB401;color:#101316;border:3px solid #101316;box-shadow:5px 5px 0 #101316}
.welcome .wbub::before{content:"";position:absolute;left:-15px;bottom:14px;border:12px solid transparent;border-right-color:#101316;border-left:0}
.welcome .wbub::after{content:"";position:absolute;left:-9px;bottom:16px;border:10px solid transparent;border-right-color:#FBB401;border-left:0}
.welcome p{margin:0 18px 0 0;font-size:14.5px;line-height:1.5}.welcome p b{font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;display:block;margin-bottom:4px}
.welcome .wx{position:absolute;right:6px;top:4px;width:28px;height:28px;font:700 20px/1 "Public Sans",sans-serif;background:none;border:0;color:#101316;cursor:pointer}
.welcome .wact{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin-top:12px}
.welcome .wgo{display:inline-block;text-decoration:none;font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:9px 12px;background:#101316;color:#FBB401;border:2px solid #101316;cursor:pointer}
.welcome .wact a:not(.wgo){font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;color:#101316}
.welcome .wshort{display:none}
@media (max-width:560px){.welcome{left:10px;right:10px;bottom:10px;max-width:none;align-items:center;gap:8px}.welcome .wbadge{width:48px;height:48px}
.welcome .wbub{margin-bottom:0;padding:10px 12px;box-shadow:3px 3px 0 #101316;flex:1}.welcome .wbub::before,.welcome .wbub::after{display:none}
.welcome .wlong{display:none}.welcome .wshort{display:inline}.welcome p{font-size:13.5px;margin-right:26px}.welcome p b{font-size:16px;display:inline;margin-right:4px}
.welcome .wact{margin-top:8px;gap:6px 12px}.welcome .wgo{padding:7px 10px}}
@media (prefers-reduced-motion:reduce){.welcome{transition:none}}
/* the title block names who drew the plans */
.tblock .drawn{grid-column:1/-1;display:flex;align-items:center;gap:10px;padding:10px 12px;border-top:2px solid var(--ink);text-decoration:none;color:var(--ink);background:var(--panel);transition:background .15s}
.tblock .drawn img{flex:none;width:34px;height:34px}
.tblock .drawn span{display:flex;flex-direction:column;gap:3px;min-width:0}
.tblock .drawn small{font:600 9px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.tblock .drawn b{font:800 15px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.03em;text-transform:uppercase;color:var(--ink)}
.tblock .drawn em{margin-left:auto;flex:none;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.06em;text-transform:uppercase;padding:6px 7px;background:#FBB401;color:#101316;border:1.5px solid #101316}
.tblock .drawn:hover,.tblock .drawn:focus-visible{background:var(--panel-2)}.tblock .drawn:hover em{background:#101316;color:#FBB401}
/* moving between pages: a short cross-fade of the main area; the site plan and the phone bar hold still */
@view-transition{navigation:auto}
nav.plan{view-transition-name:siteplan}.mbar{view-transition-name:mbar}
::view-transition-old(root),::view-transition-new(root){animation-duration:.18s}
@media (prefers-reduced-motion:reduce){@view-transition{navigation:none}}
/* scrollbars in the site's colours: an ink thumb on the page's own ground, hi-vis yellow under the pointer; panels scroll thin */
html{scrollbar-color:var(--ink-3) var(--ground)}
.side,.reader,.mems,.stage,#stage,.byhand,pre{scrollbar-width:thin}
::-webkit-scrollbar{width:12px;height:12px}
::-webkit-scrollbar-track{background:var(--ground)}
::-webkit-scrollbar-thumb{background:var(--ink-3);border:3px solid var(--ground);border-radius:0}
::-webkit-scrollbar-thumb:hover{background:#FBB401;border-color:var(--ground)}
::-webkit-scrollbar-corner{background:var(--ground)}
/* the site hoist: a cage rides the mast beside the section list to the level you are on */
.subs.hoisted{position:relative}
.hmast{position:absolute;left:17px;top:2px;bottom:6px;width:10px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='12'%3E%3Cpath d='M1 0v12M9 0v12' stroke='%238A9096' stroke-width='1.6'/%3E%3Cpath d='M1 0L9 6L1 12' fill='none' stroke='%238A9096' stroke-width='1'/%3E%3C/svg%3E") 0 0/10px 12px repeat-y;pointer-events:none}
.hmast::before{content:"";position:absolute;left:-3px;right:-3px;bottom:-4px;height:4px;background:#5B6368}
.hcage,.hcw{position:absolute;top:0;pointer-events:none;will-change:transform}
.hcage{left:29px;width:16px;height:19px;transition:transform .8s cubic-bezier(.45,0,.25,1)}
.hcage svg{display:block;width:16px;height:19px;overflow:visible}
.hcw{left:7px;width:7px;height:15px;background:linear-gradient(#5B6368,#5B6368) 0 0/100% 100%;border:1px solid #101316;transition:transform .8s cubic-bezier(.45,0,.25,1)}
.hcw::after{content:"";position:absolute;left:0;right:0;top:5px;height:4px;background:repeating-linear-gradient(-45deg,#FBB401 0 2px,#101316 2px 4px)}
.hcage .lamp{fill:#7A5A00}
.hcage.moving .lamp{animation:h-lamp .32s steps(2) infinite}
@keyframes h-lamp{0%{fill:#FFB400}100%{fill:#7A5A00}}
.subs.hoisted a.here{color:var(--ink);font-weight:700}
@media (prefers-reduced-motion:reduce){.hcage,.hcw{transition:none}.hcage.moving .lamp{animation:none}}
@media print{.hmast,.hcage,.hcw{display:none}}
:root{color-scheme:light;
 --ground:#ECEEEA;--panel:#F8F9F6;--panel-2:#E2E6E0;--line:#C9CFC7;--line-2:#DADFD8;
 --ink:#15181A;--ink-2:#454C50;--ink-3:#646C70;--hivis:#FBB401;--brand:#946400;
 --plan:#1D4E89;--run:#3B6D2F;--inspect:#8A3B8F;--close:#A5650F;--kit:#6A7378;--focus:#1D4E89;
 --code-bg:#101316;--code-ink:#E7EAE5}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;
 --ground:#101316;--panel:#171B1E;--panel-2:#1F2427;--line:#2C3337;--line-2:#23292C;
 --ink:#E7EAE5;--ink-2:#B4BBB6;--ink-3:#8A938D;--brand:#FBB401;
 --plan:#80AFE9;--run:#8FCB7C;--inspect:#D79DDB;--close:#F0B04A;--kit:#9AA4A8;--focus:#80AFE9;
 --code-bg:#0A0C0E;--code-ink:#E7EAE5}}
:root[data-theme="dark"]{color-scheme:dark;
 --ground:#101316;--panel:#171B1E;--panel-2:#1F2427;--line:#2C3337;--line-2:#23292C;
 --ink:#E7EAE5;--ink-2:#B4BBB6;--ink-3:#8A938D;--brand:#FBB401;
 --plan:#80AFE9;--run:#8FCB7C;--inspect:#D79DDB;--close:#F0B04A;--kit:#9AA4A8;--focus:#80AFE9;
 --code-bg:#0A0C0E;--code-ink:#E7EAE5}
.f-plan{--c:var(--plan)}.f-run{--c:var(--run)}.f-inspect{--c:var(--inspect)}.f-close{--c:var(--close)}.f-kit{--c:var(--kit)}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-padding-top:16px}
body{margin:0;background:var(--ground);color:var(--ink);font:400 15.5px/1.55 "Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:hidden}
a{color:inherit}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
code{font:500 .86em "Martian Mono",ui-monospace,monospace;background:var(--panel-2);padding:1px 5px;overflow-wrap:anywhere}
.mark{height:30px;width:auto;flex:none;display:block}
.haz{height:10px;background:repeating-linear-gradient(-45deg,var(--hivis) 0 10px,#101316 10px 20px)}
.kick{font:500 11.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--brand)}
.btn{display:inline-flex;align-items:center;gap:8px;font:700 14px/1 "Public Sans",system-ui,sans-serif;text-decoration:none;padding:13px 18px;border:2px solid var(--ink);color:var(--ink);background:transparent;cursor:pointer}
.btn.main{background:var(--hivis);border-color:#101316;color:#101316}
.btn:hover{background:var(--panel-2)}
.btn.main:hover{background:#FFC633}
.notice{background:#FBB401;border:2px solid #101316;display:flex;color:#101316}
.notice>b{flex:none;display:flex;align-items:flex-start;background:#101316;color:#FBB401;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:11px 10px}
.notice>div{padding:9px 13px;font:600 14px/1.5 "Public Sans",system-ui,sans-serif;color:#101316;min-width:0}
.notice p{margin:0}
.notice ul{margin:0;padding-left:18px}
.notice li+li{margin-top:4px}
.notice code{background:rgba(16,19,22,.12);color:#101316}
.plate{display:inline-flex;align-items:stretch;background:#101316;border:1px solid #101316;max-width:100%}
.plate code{font:600 13px "Martian Mono",ui-monospace,monospace;color:#FBB401;padding:6px 10px;background:none}
.cmdline{display:flex;align-items:stretch;background:var(--code-bg);border:1px solid #101316;max-width:640px}
.cmdline code{flex:1;min-width:0;overflow-x:auto;white-space:nowrap;background:none;color:var(--code-ink);font:500 13.5px/1 "Martian Mono",ui-monospace,monospace;padding:15px 16px}
pre.cmd{margin:0;background:var(--code-bg);color:var(--code-ink);border:1px solid #101316;padding:16px;overflow-x:auto;font:500 12.5px/1.6 "Martian Mono",ui-monospace,monospace}
pre.cmd code{background:none;padding:0;font:inherit;color:inherit;overflow-wrap:normal}
.cmdbox{position:relative}
/* the shell: the site plan (a drawing index, one sheet per page) beside the page */
.site{display:grid;grid-template-columns:268px minmax(0,1fr);min-height:100vh;background:linear-gradient(90deg,var(--panel) 0 267px,var(--line) 267px 268px,transparent 268px)}
.plan{position:sticky;top:0;height:100vh;height:100dvh;overflow:auto;background:var(--panel);border-right:1px solid var(--line);display:flex;flex-direction:column}
.plan .ph{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:16px 18px 14px}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none}
/* the words stand on the beam: the mark's flag rises above them */
.brand{align-items:flex-end}.brand .wm{padding-bottom:0;margin-bottom:-1px}
.brand .mark{height:42px;width:auto}
.mbar .brand .mark{height:34px;width:auto}
.brand .wm{display:inline-flex;flex-direction:row;align-items:baseline;line-height:1;white-space:nowrap}
.brand .wm b+b{margin-left:.24em;color:var(--brand)}
.brand b{font:800 26px/1 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;letter-spacing:.04em;text-transform:uppercase}
.plan .haz{height:6px}
.plan .pl{padding:16px 18px 6px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.plan ol{list-style:none;margin:0;padding:0 0 12px}
.sheet{display:grid;grid-template-columns:34px minmax(0,1fr);align-items:baseline;padding:9px 18px 9px 14px;text-decoration:none;border-left:4px solid transparent}
.sheet b{font:800 19px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--ink-3);font-variant-numeric:tabular-nums}
.sheet span{font:600 14.5px/1.3 "Public Sans",system-ui,sans-serif}
.sheet:hover span{text-decoration:underline;text-underline-offset:3px}
.sheet[aria-current]{background:var(--ground);border-left-color:var(--hivis)}
.sheet[aria-current] b{color:var(--brand)}
.subs{list-style:none;margin:0;padding:2px 0 8px;background:var(--ground);border-left:4px solid var(--hivis)}
.subs a{display:block;padding:5px 14px 5px 48px;font:500 11.5px/1.35 "Martian Mono",ui-monospace,monospace;color:var(--ink-2);text-decoration:none}
.subs a:hover{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.tblock{margin-top:auto;border-top:2px solid var(--ink);display:grid;grid-template-columns:1fr auto;font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.tblock>*{padding:9px 12px;border-bottom:1px solid var(--line)}
.tblock>:nth-child(odd){border-right:1px solid var(--line)}
.tblock b{display:block;color:var(--ink);font-size:12px;letter-spacing:.06em}
.tblock .tt>span{padding-bottom:0;margin-bottom:-2px}
.tblock .tt .mark{height:22px;width:auto;flex:none}
.tblock .tt span b{display:inline;margin:0;font:inherit;color:inherit;letter-spacing:inherit}.tblock .tt span b.out{color:var(--brand)}
.tblock .tt{display:flex;align-items:flex-end;gap:8px;grid-column:1/-1;border-right:0;font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.06em;color:var(--ink)}
/* the title block: only what nothing else on the page gives, the theme and who drew it */
.tblock{display:block}
.tblock .ttog{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 12px;border-right:0}
.theme-toggle{font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:7px 10px;border:1px solid var(--line);border-radius:0;background:var(--ground);color:var(--ink);cursor:pointer}
.theme-toggle:hover{border-color:var(--ink)}
.mbar{display:none}
.planx{display:none}
.mainc{min-width:0}
footer.site-foot{border-top:1px solid var(--line);margin-top:64px;padding:18px 32px;display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
@media (max-width:900px){
 .site{display:block;background:none}
 .mbar{display:flex;position:sticky;top:0;z-index:40;align-items:center;gap:10px;padding:10px 16px;background:var(--panel);border-bottom:1px solid var(--line);min-height:54px}
 .mbar .brand b{font-size:22px}
 .mbar .where{font:600 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 .mbar button{margin-left:auto;flex:none;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:9px 11px;border:2px solid #101316;background:var(--hivis);color:#101316;cursor:pointer}
 .plan{display:none;position:fixed;inset:0;z-index:60;width:100%;height:100dvh;border-right:0}
 .site.open .plan{display:flex}
 .planx{display:block;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:9px 11px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);cursor:pointer}
 footer.site-foot{padding:18px 16px}
}
@media (max-width:640px){.notice{flex-direction:column}.notice>b{padding:6px 10px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}

/* tested on, and what's coming */
.rno.rtest{background:var(--panel)}.rno.rtest h3{color:var(--ink)}.rno.rtest h3::before{display:none}
.rq .rno.rtest{background:var(--panel)}.rq .rno.rtest h3,:root[data-theme="dark"] .rno.rtest h3,:root[data-theme="dark"] .rq .rno.rtest h3{color:var(--ink)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .rno.rtest h3,:root:not([data-theme="light"]) .rq .rno.rtest h3{color:var(--ink)}}
.closer .cmdline code{line-height:1.5}
.rcloud{display:flex;align-items:center;gap:10px;margin-top:12px!important;padding-top:12px;border-top:2px dashed var(--line);font-weight:600}
.rcloud b{flex:none;padding:5px 8px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#FBB401;color:#101316;border:2px solid #101316}
.access .then2{margin:8px 0 0;font-size:13px;line-height:1.45;color:var(--ink-2)}
/* the Deep Agents add-on: who it fits and its spec plate, the one question setup asks, the four parts a yes puts in */
.addon{margin-top:26px;border:3px solid var(--ink);background:var(--panel);box-shadow:6px 6px 0 var(--ink);container:addon/inline-size}
.addon p,.addon h3,.addon h4,.addon dl,.addon dd,.addon ol,.addon ul{margin:0;padding:0}.addon ol,.addon ul{list-style:none}
.addon code{font-family:"Martian Mono",ui-monospace,monospace;background:none;padding:0;border:0}
.addon .adh{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,330px);gap:20px 36px;align-items:center;padding:22px 24px 24px}
.addon .adtags{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
.addon .adt{padding:5px 8px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;border:2px solid var(--ink);background:var(--ink);color:var(--ground)}
.addon .adt.off{background:none;color:var(--ink-2);border-style:dashed}
.addon h3{font:800 46px/.92 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.005em;text-transform:uppercase}
.addon .adhd>p{margin-top:12px;font-size:15.5px;line-height:1.5;color:var(--ink-2);max-width:60ch}.addon .adhd>.adtags{margin-top:0}
.addon .adhd>.adnone{margin-top:10px;padding-left:10px;border-left:4px solid #FBB401;font-weight:700;color:var(--ink)}
.addon .adplate{position:relative;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 #FBB401;margin-right:4px}
.addon .adplate>div{display:grid;grid-template-columns:76px minmax(0,1fr);gap:10px;align-items:center;padding:7px 12px;border-top:1px solid var(--line)}
.addon .adplate dt{font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.addon .adplate dd{font:600 12.5px/1.35 "Public Sans",system-ui,sans-serif;color:var(--ink)}
.addon .adplate .adpv{grid-template-columns:minmax(0,1fr);gap:6px;padding:10px 12px 11px;border-top:0;background:#FBB401}
.addon .adplate .adpv dt{color:#101316}
.addon .adplate .adpv dd{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;color:#101316}
.addon .adplate .adpv code{font-size:13px;font-weight:700}
.addon .adplate .adpv b{font:800 34px/.8 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em}
.addon .adplate .adpv i{margin-left:auto;align-self:center;padding:4px 6px;font:700 9px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#FBB401}
.addon .adpy{display:flex;align-items:center;gap:8px}
.addon .adpy .lg{flex:none;width:22px;height:22px;display:grid;place-items:center;border:1.5px solid #101316;background:#fff}.addon .adpy .lg svg{width:14px;height:14px}
/* the gate: setup's question on a dark plate in both themes, and what each answer does */
.addon .adgate{display:grid;grid-template-columns:minmax(0,1.12fr) minmax(0,1fr);background:#101316;color:#F4F4EF;border-top:3px solid var(--ink);border-bottom:3px solid var(--ink)}
.addon .adq{padding:0 24px 20px;border-right:2px dashed #3A4046}
.addon .adk{display:flex;align-items:center;gap:7px;margin:0 -24px 16px;padding:9px 24px;background:#1B2024;border-bottom:2px solid #2A3036;font:600 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#9AA3AB}
.addon .adk i{flex:none;width:10px;height:10px;border-radius:50%;background:#3A4046}.addon .adk i:first-child{background:#FBB401}
.addon .adk span{margin-left:6px}.addon .adk code{color:#FBB401;font-weight:700;text-transform:none;letter-spacing:.04em;font-size:11px}
.addon .adq q{display:block;quotes:none;font:600 17px/1.55 "Martian Mono",ui-monospace,monospace;color:#F4F4EF;padding-left:1.3em;text-indent:-1.3em}
.addon .adq q::before{content:"? ";color:#FBB401;font-weight:700}
.addon .lcrow{display:flex;flex-wrap:wrap;align-items:center;gap:10px 22px;margin-top:16px;padding-left:22px}
.addon .lcl{display:block}.addon .lcl img{display:block;height:20px;width:auto;max-width:100%}
.addon .lcl .dk{display:none}
:root[data-theme="dark"] .addon .lcl .lt{display:none}:root[data-theme="dark"] .addon .lcl .dk{display:block}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .addon .lcl .lt{display:none}:root:not([data-theme="light"]) .addon .lcl .dk{display:block}}
.addon .adgate .lcl .lt{display:none!important}.addon .adgate .lcl .dk{display:block!important}
.addon .adans{display:grid;align-content:center;gap:0;padding:8px 24px}
.addon .adans li{display:grid;grid-template-columns:88px minmax(0,1fr);gap:14px;align-items:center;padding:11px 0;border-top:1px solid #2A3036}
.addon .adans li:first-child{border-top:0}
.addon .adans span span{white-space:nowrap;font:inherit;color:inherit}.addon .adans span i{margin-left:4px;font:700 16px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;color:#FBB401}
.addon .adans b,.addon .adph b{padding:7px 4px;text-align:center;white-space:nowrap;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;border:2px solid #F4F4EF;color:#F4F4EF}
.addon .adans .y b,.addon .adph b{background:#FBB401;border-color:#FBB401;color:#101316}
.addon .adans .u b{border-style:dashed;border-color:#8A938D;color:#C9CFC7}
.addon .adans span{font-size:13.5px;line-height:1.45;color:#B4BBB6}.addon .adans .y span{font-size:15px;font-weight:700;color:#F4F4EF}
.addon .adans code{font-size:11.5px;color:#E7EAE5}
/* the four parts */
.addon .adph{display:flex;align-items:center;gap:10px;padding:12px 24px;border-bottom:2px solid var(--ink);background:var(--panel-2);font:700 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.addon .adph b{padding:6px 12px;border-color:#101316}.addon .adph small{margin-left:auto;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;color:var(--ink-3);text-align:right}
.addon .adparts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
.addon .adparts li{display:grid;grid-template-columns:auto minmax(0,1fr);grid-template-rows:subgrid;grid-row:span 3;gap:12px 12px;align-content:start;padding:18px 18px 20px;border-right:2px solid var(--ink)}
.addon .adparts.more li{grid-row:span 4}
.addon .adparts li:last-child{border-right:0}
.addon .adi{width:46px;height:46px;display:grid;place-items:center;background:#FBB401;border:2px solid #101316;box-shadow:3px 3px 0 var(--ink)}
.addon .adi svg{width:28px;height:28px;fill:none;stroke:#101316;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.addon .adpn{align-self:center;min-width:0}
.addon .adpn small{display:block;margin-bottom:5px;font:600 9px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.addon .adparts h4{font:800 23px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink)}
.addon .adparts li>code{grid-column:1/-1;justify-self:start;max-width:100%;overflow-wrap:anywhere;padding:5px 8px;font-size:11.5px;font-weight:600;line-height:1.2;border:1.5px solid var(--line);background:var(--panel-2);color:var(--ink)}
.addon .adparts li>p{grid-column:1/-1;font-size:14px;line-height:1.5;color:var(--ink-2)}
.addon .adparts .admore{padding-top:10px;border-top:2px dashed var(--line);font-size:13px;color:var(--ink-3)}.addon .admore code{font-size:11.5px;color:var(--ink-2)}
/* optional, later; then the way on */
.addon .adfoot{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:14px 24px;align-items:center;padding:16px 24px;border-top:2px solid var(--ink)}
.addon .adopt{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:8px 16px;align-items:center;padding:10px 14px;border:2px dashed var(--ink-3)}
.addon .adopt small{font:700 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.addon .adopt .lcl img{height:19px}
.addon .adopt>span:last-child{font-size:13px;line-height:1.45;color:var(--ink-2)}
.addon .adby{display:grid;gap:5px;justify-items:start;font-size:12.5px;color:var(--ink-3)}
.addon .adby b{font:700 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.addon .adby>code{max-width:100%;padding:7px 10px;font-size:11.5px;font-weight:600;line-height:1.4;background:#101316;color:#F4F4EF;border:2px solid var(--ink);overflow-wrap:anywhere}.addon .adby span code{font-size:11.5px;color:var(--ink-2)}
.addon a.adgo{display:inline-flex;align-items:center;gap:10px;padding:11px 14px;text-decoration:none;border:2px solid #101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 var(--ink)}
.addon a.adgo b{color:#101316;font-size:11px}.addon a.adgo i{font:700 14px/1 "Martian Mono",ui-monospace,monospace;font-style:normal}
.addon a.adgo:hover,.addon a.adgo:focus-visible{background:var(--ink);color:var(--ground)}.addon a.adgo:hover b,.addon a.adgo:focus-visible b{color:var(--ground)}
.addon .adneed{padding:0 24px 14px;font:400 11px/1.5 "Public Sans",system-ui,sans-serif;color:var(--ink-3)}
@container addon (max-width:940px){.addon .adfoot{grid-template-columns:minmax(0,1fr)}.addon .adby{justify-self:start}.addon .adparts{grid-template-columns:repeat(2,minmax(0,1fr))}.addon .adparts li:nth-child(2n){border-right:0}.addon .adparts li:nth-child(n+3){border-top:2px solid var(--ink)}}
@container addon (max-width:760px){.addon .adh{grid-template-columns:minmax(0,1fr)}.addon .adplate{max-width:430px}.addon .adgate{grid-template-columns:minmax(0,1fr)}.addon .adq{border-right:0;border-bottom:2px dashed #3A4046}
 .addon .adfoot{grid-template-columns:minmax(0,1fr)}.addon .adopt{grid-template-columns:auto minmax(0,1fr)}.addon .adopt>span:last-child{grid-column:1/-1}}
@container addon (max-width:520px){.addon .adh{padding:18px 16px 20px}.addon h3{font-size:40px}.addon .adq{padding:0 16px 18px}.addon .adk{margin:0 -16px 14px;padding:9px 16px}.addon .adq q{font-size:14.5px}
 .addon .adans{padding:6px 16px}.addon .adans li{grid-template-columns:82px minmax(0,1fr);gap:12px}.addon .adans b{letter-spacing:.06em}.addon .adph{flex-wrap:wrap}.addon .adph small{margin-left:0;flex-basis:100%;text-align:left}.addon .adph{padding:11px 16px}
 .addon .adparts{grid-template-columns:minmax(0,1fr)}.addon .adparts li{border-right:0;padding:16px}.addon .adparts li+li{border-top:2px solid var(--ink)}
 .addon .adfoot{padding:14px 16px}.addon .adneed{padding:0 16px 14px}}
/* enforced, or only instructed: each promise, what keeps it, and what it doesn't stop */
/* enforced, or only instructed: a register in the README's own two sets. Green plate = a script, blue sign = a rule the agents follow */
.enf{margin-top:26px;border:3px solid var(--ink);background:var(--panel);container-type:inline-size;--ok:#1E7B4A;--sr:#1F5FA8;--bad:#C42B1C}
:root[data-theme="dark"] .enf,:root[data-theme="dark"] .snag{--ok:#5FC98A;--sr:#7DB8F5;--bad:#FF7A6E}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .enf,:root:not([data-theme="light"]) .snag{--ok:#5FC98A;--sr:#7DB8F5;--bad:#FF7A6E}}
.enf-h{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 28px;padding:16px 20px;border-bottom:3px solid var(--ink)}
.enf-h h3{margin:0 0 7px;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.enf-h h3 small{display:inline-block;vertical-align:middle;margin-left:8px;padding:5px 7px;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;background:var(--ink);color:var(--ground)}
.enf-h p{margin:0;color:var(--ink-2);font-size:14.5px;max-width:60ch}
.enf-t{display:grid;gap:8px}
.enf-p{display:flex;gap:5px}
.enf-p i{flex:none;width:26px;height:16px;border:2px solid #101316;box-shadow:2px 2px 0 rgba(0,0,0,.28)}
.enf-p i.full{background:#1E7B4A}
.enf-p i.part{background:transparent;border-color:var(--ok);border-style:dashed;box-shadow:none}
.enf-p i.rule{background:#1F5FA8;border-radius:3px;margin-left:5px}
.enf-p i.part+i.rule,.enf-p i.full+i.rule{margin-left:12px}
.enf-n{font:600 10px/1.5 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.enf-n b{font-weight:700;color:var(--ink)}.enf-n b+b,.enf-n b:not(:first-child){margin-left:12px}
.enf-g+.enf-g{border-top:3px solid var(--ink)}
.enf-gh{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:0 14px;align-items:center;padding:12px 20px;background:var(--panel-2);border-bottom:2px solid var(--ink)}
.enf-gh .eg{display:block;width:46px;height:46px}.enf-gh .eg .pst{fill:var(--ink)}
.enf-gh>b{font:800 50px/.86 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--ok)}
.enf-g.sr .enf-gh>b{color:var(--sr)}
.enf-gh h4{margin:0 0 3px;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase}
.enf-gh h4 small{margin-left:6px;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;color:var(--ink-3);vertical-align:middle}
.enf-gh p{margin:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.enf ul{list-style:none;margin:0;padding:0}
.enf li+li{border-top:1px solid var(--line)}
.enf summary{display:grid;grid-template-columns:132px minmax(0,1fr) auto 26px;gap:6px 16px;align-items:center;padding:10px 20px;cursor:pointer;list-style:none}
.enf summary::-webkit-details-marker{display:none}
.enf summary:hover{background:var(--panel-2)}
.enf summary:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}
.enf .em{justify-self:start;display:inline-flex;align-items:center;gap:6px;padding:5px 8px 5px 7px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;border:2px solid #101316;box-shadow:2px 2px 0 rgba(0,0,0,.28)}
.enf .em svg{flex:none;width:12px;height:12px}
.enf li.full .em{background:#1E7B4A;color:#F4F4EF}
.enf li.part .em{background:transparent;color:var(--ok);border:2px dashed var(--ok);box-shadow:none}
.enf li.rule .em{background:#1F5FA8;color:#fff;border-radius:3px}
.enf summary>b{font-weight:600;font-size:15.5px;line-height:1.4}
.enf summary>b small{display:block;margin-top:2px;font:500 11px/1.45 "Martian Mono",ui-monospace,monospace;letter-spacing:.02em;color:var(--ink-3)}
.enf .eh{display:inline-flex;align-items:center;gap:8px;min-width:0;font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.enf .eh code{font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:0;text-transform:none;color:var(--ink);background:var(--ground);border:1px solid var(--line);padding:4px 7px;overflow-wrap:anywhere}
.enf summary i{font-style:normal;width:26px;height:26px;display:flex;align-items:center;justify-content:center;border:2px solid var(--ink);font:700 15px/1 "Public Sans",sans-serif}
.enf summary i::before{content:"+"}
.enf details[open] summary i{background:var(--hivis);border-color:#101316;color:#101316}
.enf details[open] summary i::before{content:"\2212"}
.enf details[open]{background:var(--panel-2)}
.enf .ed{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px 28px;padding:4px 62px 18px 168px}
.enf .ed p{margin:0;font-size:13.5px;line-height:1.55;color:var(--ink-2)}
.enf .ed p.egap{padding-left:12px;border-left:3px solid var(--bad)}
.enf .elb{display:block;margin-bottom:3px;font:700 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.enf .egap .elb{color:var(--bad)}
.enf-f{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;padding:9px 20px;background:#101316;color:#C9CFC7;font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em}
.enf-f span{margin-right:auto}
.enf-f a{color:#FBB401;font-weight:600}
.enf-all{font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#101316;background:#FBB401;border:2px solid #FBB401;padding:5px 9px;cursor:pointer}
.enf-all:hover{background:#FFC93A}
@container (max-width:860px){.enf summary{grid-template-columns:132px minmax(0,1fr) 26px;gap:5px 16px}.enf .em{grid-row:1/3;align-self:start;margin-top:1px}.enf summary>b{grid-column:2}.enf .eh{grid-column:2;grid-row:2;justify-self:start}
 .enf summary i{grid-column:3;grid-row:1/3}.enf .ed{grid-template-columns:minmax(0,1fr);padding-right:20px}}
@container (max-width:520px){.enf-h,.enf-gh,.enf summary,.enf-f{padding-left:14px;padding-right:14px}
 .enf summary{grid-template-columns:minmax(0,1fr) 26px;gap:7px 12px}.enf .em{grid-row:1;grid-column:1;margin:0}.enf summary i{grid-column:2;grid-row:1}.enf summary>b{grid-column:1/-1;grid-row:2}.enf .eh{grid-column:1/-1;grid-row:3}
 .enf .ed{padding:2px 14px 16px}.enf-gh{gap:0 10px}.enf-gh .eg{width:38px;height:38px}.enf-gh>b{font-size:42px}.enf-gh h4{font-size:21px}.enf-gh h4 small{display:block;margin:4px 0 0}}
/* known gaps: a snag list ticket, torn from the same pad */
.snag{position:relative;margin-top:18px;display:grid;grid-template-columns:auto minmax(0,1fr);border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);--bad:#C42B1C}
.snag-s{position:relative;display:grid;align-content:center;gap:4px;padding:12px 22px 12px 16px;background:#101316;color:#F4F4EF;border-right:2px dashed var(--ink)}
.snag-s::before,.snag-s::after{content:"";position:absolute;right:-9px;width:14px;height:14px;border-radius:50%;background:var(--ground);border:2px solid var(--ink)}
.snag-s::before{top:-9px}.snag-s::after{bottom:-9px}
.snag-s span{font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#FBB401}
.snag-s h3{margin:0;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;white-space:nowrap}
.snag-s small{font:500 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:#B4BBB6}
.snag ol{list-style:none;margin:0;padding:6px 16px 6px 22px;display:grid;align-content:center}
.snag li{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:6px 12px;align-items:center;padding:8px 0}
.snag li+li{border-top:1px dashed var(--line)}
.snag li b{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.snag li span{font-weight:600;font-size:14.5px;line-height:1.45}
.snag li i{display:inline-flex;align-items:center;gap:7px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.1em;text-transform:uppercase;color:var(--bad);white-space:nowrap}
.snag li i::before{content:"";width:13px;height:13px;border:2px solid var(--bad)}
@media (max-width:640px){.snag{grid-template-columns:minmax(0,1fr)}.snag-s{grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:4px 10px;padding:10px 14px;border-right:0;border-bottom:2px dashed var(--ink)}
 .snag-s::before,.snag-s::after{top:auto;bottom:-9px}.snag-s::before{left:-9px;right:auto}.snag-s::after{right:-9px}.snag-s span{grid-column:1/-1}.snag-s small{justify-self:end}
 .snag ol{padding:6px 14px}.snag li{grid-template-columns:auto minmax(0,1fr)}.snag li i{grid-column:2}}

/* the hero's buttons */
.board .tobtns{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}.board .toplain{display:inline-block;margin-top:12px;font:600 14px/1.4 "Public Sans",system-ui,sans-serif;color:var(--ink);text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px;text-underline-offset:3px}.board .toplain:hover{text-decoration-color:currentColor}.board .tobtns .toinst{margin-top:0}
.tobtns .toinst.tonew,.tobtns .toinst.tonew:visited{background:#FBB401;color:#101316;border-color:#101316}.tobtns .toinst.tonew:hover{background:var(--ink);color:var(--ground)}
.board .toinst.togh{display:inline-flex;align-items:center;gap:7px;background:var(--ink);color:var(--ground)}.board .toinst.togh:hover{background:#FBB401;color:#101316}.board .togh svg{width:13px;height:13px}
.board .toinst{display:inline-block;margin-top:14px;padding:7px 10px;font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);border:2px solid var(--ink);text-decoration:none}
.board .toinst:hover{background:#FBB401;color:#101316;border-color:#101316}
#install{scroll-margin-top:16px}
/* watch one night shift: one scene. One /goal line before bed is the yes; each job rides the rail through three gates (fresh
   reviewers, another company's model, that yes), is craned onto the building as a floor, and by morning the building tops out
   and asks what's next. At rest (no JS, reduced motion) every gate is open and the building is topped out. Wide: the rail and
   the travelling slab. Narrow (the scene under 820px): the cards stack, each gate's door sits in its card, floors drop in. */
.oj{padding:20px 28px 22px;border-bottom:3px solid var(--ink);container-type:inline-size;--ok:#1E7B4A;--bad:#C2372B;--oink:var(--ink);counter-reset:ofj var(--j,11)}
:root[data-theme="dark"] .oj{--ok:#5FC98A;--bad:#FF7A6E}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .oj{--ok:#5FC98A;--bad:#FF7A6E}}
.ojk{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px;margin-bottom:14px}
.ojk b{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#FBB401;padding:7px 9px}
.ojk span{flex:1 1 20ch;font:800 clamp(20px,2.1vw,27px)/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
/* the one line, typed once: it stays up all night as the standing yes */
.ofgo{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin:0 0 16px;padding:9px 12px;background:#101316;border:2px solid var(--ink);box-shadow:4px 4px 0 #FBB401}
.ofgo b{flex:none;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#101316;background:#FBB401;padding:6px 7px 5px}
.ofgo code{flex:1 1 24ch;min-width:0;font:700 clamp(12px,1.25vw,15px)/1.4 "Martian Mono",ui-monospace,monospace;color:#FBB401;background:none;overflow-wrap:anywhere}
.ofgo code::before{content:"> ";color:#8A938D}
.ofs{position:relative;display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.ofl{position:relative;list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.ofx{position:relative;display:flex;flex-direction:column;gap:7px;padding:11px 10px 12px;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);min-width:0;transition:box-shadow .25s,border-color .25s}
.ofh{display:flex;align-items:center;gap:9px}
.ofh{padding-right:76px}.og .ofh{padding-right:118px}
.ofh .ri{width:38px;height:38px;flex:none}
.ofh b{display:block;font:800 21px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.ofh small{display:block;margin-top:3px;font:700 10px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.ofx p{margin:0;font-size:13.5px;line-height:1.42;color:var(--ink-2)}
.o1{border-top:6px solid #3FAE6A;--gc:#3FAE6A}.o2{border-top:6px solid #C38BD9;--gc:#C38BD9}.o3{border-top:6px solid #FBB401;--gc:#FBB401}
.o3 .ofh small{color:var(--ink)}
.o3 .ofh .ri{background:#FBB401;border:2px solid #101316;padding:3px;box-sizing:border-box}
/* each card's bottom row: its stamps, and on gate 3 the goal line pinned up as the permit */
.ofr{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:auto;padding-top:6px;min-height:34px}
.ofst{font:800 13px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:5px 8px;border:3px solid currentColor;transform:rotate(-5deg)}
.ofp{color:var(--ok)}.ofbt{color:var(--ink)}
.ofm{font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.05em;text-transform:uppercase;padding:4px 6px;border:1.5px solid currentColor;white-space:nowrap}
.offd{font-size:9px;padding:4px 5px;letter-spacing:.02em;color:var(--bad);text-decoration:line-through;text-decoration-thickness:1.5px;transform-origin:0 50%}.offx{color:var(--ok)}
.ofpm{position:relative;display:flex;flex-wrap:wrap;align-items:baseline;gap:1px 8px;margin-top:4px;padding:8px 9px 6px;font:700 10.5px/1.35 "Martian Mono",ui-monospace,monospace;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 var(--ink);transform:rotate(-2deg)}
.ofpm b{font-weight:800;font-size:14px}.ofpm span{white-space:nowrap}
.ofpm::before{content:"";position:absolute;left:50%;top:-6px;width:8px;height:8px;margin-left:-6px;border-radius:50%;background:#E0442F;border:2px solid #101316}
/* a gate's door: a roller shutter with a lamp on top. Shut and red until the job passes; open and green after */
.ofd{position:absolute;top:24px;right:12px;width:30px;height:34px;box-sizing:border-box;border:3px solid var(--ink);border-top:5px solid var(--gc);border-bottom:0;z-index:3}
.ofd::before{content:"";position:absolute;left:50%;top:-20px;width:10px;height:10px;margin-left:-7px;border-radius:50%;border:2px solid var(--ink);background:#3FAE6A}
.ofd i{position:absolute;inset:0;background:repeating-linear-gradient(0deg,var(--ink) 0 2px,var(--panel-2) 2px 6px);transform-origin:50% 0;transform:scaleY(.16);transition:transform .28s cubic-bezier(.4,0,.2,1)}
.o3 .ofd i{background:repeating-linear-gradient(-45deg,#101316 0 5px,#FBB401 5px 10px)}
/* the site: a crane over the building, floors labelled by job, tonight's in hi-vis */
.ob{position:relative;display:flex;flex-direction:column;align-items:center;padding:0;border:2px solid var(--oink);background:var(--panel-2);box-shadow:4px 4px 0 var(--oink);text-align:center;min-width:0;transition:box-shadow .25s,background-color .9s}
.ofbs{display:block;flex:none;width:160px;height:250px;margin-top:-2px;color:var(--ink);overflow:visible;transition:color .9s}
.ofbs text{font:700 9.5px "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-anchor:middle;text-transform:uppercase;fill:#101316}
.ofgh{fill:none;stroke:var(--ink-3);stroke-width:1.3;stroke-dasharray:4 4;opacity:.7}.off rect{fill:#FBB401}.off.old rect{fill:var(--panel)}.off.old text{fill:var(--ink-3)}
.ofmoon{opacity:0}
.ofcb{position:absolute;left:50%;top:16px;width:2px;height:22px;margin-left:-1px;background:var(--ink);transition:height .65s cubic-bezier(.45,0,.3,1)}
.ofcb::after{content:"";position:absolute;left:-3px;bottom:0;width:8px;height:3px;background:var(--ink)}
.oftop{position:absolute;top:46px;left:0;right:8px;width:max-content;margin:0 auto;padding:4px 9px 3px;background:var(--panel-2);font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.02em;text-transform:uppercase;color:#E0442F;border:3px solid #E0442F;transform:rotate(-4deg)}
:root[data-theme="dark"] .oftop{color:#FF7A6E;border-color:#FF7A6E}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .oftop{color:#FF7A6E;border-color:#FF7A6E}}
.ofnx{align-self:stretch;flex:1;display:grid;align-items:center;justify-items:center;margin-top:8px;padding:10px 6px 12px;border-top:2px solid var(--oink);background:var(--panel)}
.ofnx>div{grid-area:1/1;display:flex;flex-direction:column;align-items:center;gap:8px}
.ofnx>.oftl{display:none}
.oftl b{font:800 30px/.9 "Big Shoulders Display","Arial Narrow",sans-serif;color:var(--ink)}.oftl b::after{content:"0/3"}.oftl span::after{content:"Merged tonight"}
.ofnx span{white-space:nowrap;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;text-transform:uppercase;color:var(--ink-3)}
.ofchips{list-style:none;margin:0;padding:0;display:flex;gap:8px}
.ofchips li{display:grid;place-items:center;width:32px;height:27px;box-sizing:border-box;font:700 12px/1 "Martian Mono",ui-monospace,monospace;border:1.5px dashed var(--ink-3);color:var(--ink-3);transition:opacity .25s,transform .25s,background-color .2s,box-shadow .2s}
.ofchips li.pick{background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 var(--oink);transform:translate(-1px,-1px)}
.ofnx span b{color:var(--oink)}
.ofcw{min-width:0;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px 14px;align-items:start}
.ofcap,.ofpips,.oftk{display:none}
.ofsum{grid-column:1;margin:0;max-width:78ch;font-size:14px;line-height:1.5;color:var(--ink-2)}
.ofpp{grid-column:2;grid-row:1;min-width:64px;padding:8px 9px 7px;font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);background:var(--panel);border:2px solid var(--ink);box-shadow:2px 2px 0 var(--ink);cursor:pointer}
.ofpp:hover{background:#FBB401;color:#101316;border-color:#101316}.ofpp:focus-visible{outline:3px solid #FBB401;outline-offset:2px}.ofpp:active{transform:translate(1px,1px);box-shadow:1px 1px 0 var(--ink)}
.oj.pz *,.oj.pz *::before,.oj.pz *::after{animation-play-state:paused!important}
.offoot{margin:16px 0 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.offoot code{font:500 13px/1.4 "Martian Mono",ui-monospace,monospace;background:var(--panel-2);padding:1px 5px}
.offoot a{color:var(--ink);text-decoration-color:var(--brand);text-underline-offset:3px;white-space:nowrap}
/* playing: nothing is stamped, every door is shut, the building has only its earlier floor; each state class turns one thing on */
.oj.play .ofsum{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.oj.play .ofcap{display:block;grid-column:1;margin:0;min-height:34px;font:800 clamp(19px,1.9vw,24px)/1.15 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.oj.play .ofcap>span{display:none}
.oj.play[data-cap="0"] .ofcap>.c0,.oj.play[data-cap="1"] .ofcap>.c1,.oj.play[data-cap="2"] .ofcap>.c2,.oj.play[data-cap="3"] .ofcap>.c3,.oj.play[data-cap="4"] .ofcap>.c4,.oj.play[data-cap="5"] .ofcap>.c5,.oj.play[data-cap="6"] .ofcap>.c6,.oj.play[data-cap="7"] .ofcap>.c7,.oj.play[data-cap="8"] .ofcap>.c8,.oj.play[data-cap="9"] .ofcap>.c9,.oj.play[data-cap="10"] .ofcap>.c10,.oj.play[data-cap="11"] .ofcap>.c11{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;animation:ofcapin .3s ease-out}
.ofcap b{flex:none;font:700 13px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;background:#101316;color:#FBB401;padding:7px 8px 6px;font-variant-numeric:tabular-nums}
.oj.play:not(.ty) .ofgo code{clip-path:inset(0 100% 0 0)}
.oj.play.t0 .ofgo code{animation:oftype 1.5s steps(56,end) .4s both}
.oj.play.pm .ofgo{animation:ofglow .7s}
@keyframes ofcapin{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes oftype{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}
@keyframes ofblink{to{opacity:.25}}
@keyframes ofshake{20%{transform:translateX(-5px)}40%{transform:translateX(5px)}60%{transform:translateX(-3px)}80%{transform:translateX(3px)}}
@keyframes ofpulse{40%{transform:rotate(-2deg) scale(1.12);box-shadow:0 0 0 4px rgba(251,180,1,.45)}}
@keyframes ofland{40%{transform:translateY(2px)}}
@keyframes ofglow{40%{box-shadow:4px 4px 0 #FBB401,0 0 0 4px rgba(251,180,1,.5)}}
@keyframes ofhop{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
.oj.play .ofpips{grid-column:1/-1;display:flex;gap:4px}
.ofpips i{flex:1;height:4px;background:var(--line)}
.oj.play[data-cap="0"] .ofpips i:nth-child(-n+1),.oj.play[data-cap="1"] .ofpips i:nth-child(-n+2),.oj.play[data-cap="2"] .ofpips i:nth-child(-n+3),.oj.play[data-cap="3"] .ofpips i:nth-child(-n+4),.oj.play[data-cap="4"] .ofpips i:nth-child(-n+5),.oj.play[data-cap="5"] .ofpips i:nth-child(-n+6),.oj.play[data-cap="6"] .ofpips i:nth-child(-n+7),.oj.play[data-cap="7"] .ofpips i:nth-child(-n+8),.oj.play[data-cap="8"] .ofpips i:nth-child(-n+9),.oj.play[data-cap="9"] .ofpips i:nth-child(-n+10),.oj.play[data-cap="10"] .ofpips i:nth-child(-n+11),.oj.play[data-cap="11"] .ofpips i:nth-child(-n+12){background:var(--hivis,#FBB401)}
.oj.play .ofst,.oj.play .ofm,.oj.play .ofpm{opacity:0;transition:opacity .2s,transform .3s cubic-bezier(.3,1.5,.5,1)}
.oj.play .ofst{transform:rotate(-5deg) scale(1.8)}.oj.play .ofm{transform:scale(1.6)}.oj.play .ofpm{transform:rotate(-2deg) scale(1.5)}
.oj.play.bt .ofbt,.oj.play.p1 .o1 .ofp,.oj.play.p2 .o2 .ofp{opacity:1;transform:rotate(-5deg)}
.oj.play.fx .offx{opacity:1;transform:none}
.oj.play.f2 .offd{opacity:1;text-decoration:none;border-width:2px;transform:rotate(-5deg) scale(1.55)}
.oj.play.x2 .offd{opacity:1;text-decoration:line-through;transform:none}
.oj.play.ty .ofpm{opacity:1;transform:rotate(-2deg)}
.oj.play.pm .ofpm{animation:ofpulse .7s}
.oj.play .ofd i{transform:none}
.oj.play .ofd::before{background:#E0442F}
.oj.play.d1 .o1 .ofd i,.oj.play.d2 .o2 .ofd i,.oj.play.d3 .o3 .ofd i{transform:scaleY(.16)}
.oj.play.d1 .o1 .ofd::before,.oj.play.d2 .o2 .ofd::before,.oj.play.d3 .o3 .ofd::before{background:#3FAE6A}
.oj.play.f2 .o2 .ofd::before{animation:ofblink .3s steps(2,jump-none) infinite}
.oj.play.rd.a1 .o1 .ofd::before,.oj.play.rd.a2 .o2 .ofd::before,.oj.play.rd.a3 .o3 .ofd::before{background:#FBB401;animation:ofblink .45s steps(2,jump-none) infinite}
.oj.play.f2.red.a2 .o2 .ofd{animation:ofshake .5s}
.oj.play.fast .ofd i{transition-duration:.14s}
.oj.play.a0 .o0,.oj.play.a1 .o1,.oj.play.a2 .o2,.oj.play.a3 .o3,.oj.play.ab .ob{box-shadow:4px 4px 0 #FBB401,6px 6px 0 var(--oink)}
/* the night: the site under a dark sky until morning, and a tally of the night's merges where the next goals will go */
.oj.play:not(.am) .ob{--ink:#E7EAE5;--ink-3:#8191AE;--panel:#16233B;--panel-2:#0E1A2E;background:#0E1A2E}
.oj.play .ofnx>.oftl{display:flex;transition:opacity .3s}.oj.play.ch .oftl{opacity:0}
.oj.play.n2 .oftl b::after{content:"1/3"}.oj.play.n3 .oftl b::after{content:"2/3"}.oj.play.n4 .oftl b::after{content:"3/3"}.oj.play.am .oftl span::after{content:"Morning report: merged"}
.oj.play.f2.a2 .o2{border-color:var(--bad);box-shadow:4px 4px 0 var(--bad),6px 6px 0 var(--ink)}
.oj.play .off.t,.oj.play .oftopg{opacity:0;transform:translateY(-16px);transition:opacity .3s,transform .45s cubic-bezier(.3,1.4,.5,1)}
.oj.play.n2 .off[data-f="1"],.oj.play.n3 .off[data-f="2"],.oj.play.n4 .off[data-f="3"],.oj.play.top .oftopg{opacity:1;transform:none}
.oj.play .oftopg{transition-delay:.5s}
.oj.play .ofmoon{opacity:1;transition:opacity .5s}.oj.play.am .ofmoon{opacity:0}
.oj.play .ofsun{opacity:0;transform:translateY(12px);transition:opacity .6s,transform .9s}.oj.play.am .ofsun{opacity:1;transform:none}
.oj.play .oftop{opacity:0;transform:rotate(-4deg) scale(2.2);transition:opacity .15s 1s,transform .3s cubic-bezier(.3,1.5,.5,1) 1s}
.oj.play.top .oftop{opacity:1;transform:rotate(-4deg)}
.oj.play .ofnc>span,.oj.play .ofnc>span b{opacity:0;transition:opacity .35s}.oj.play.ch .ofnc>span,.oj.play.pk .ofnc>span b{opacity:1}
.oj.play .ofchips li{opacity:0;transform:translateY(6px)}
.oj.play .ofchips li:nth-child(2){transition-delay:.15s}.oj.play .ofchips li:nth-child(3){transition-delay:.3s}
.oj.play.ch .ofchips li{opacity:1;transform:none}
.oj.play .ofchips li.pick{background:transparent;color:var(--ink-3);border:1.5px dashed var(--ink-3);box-shadow:none}
.oj.play.pk .ofchips li.pick{background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 var(--oink);transform:translate(-1px,-1px);transition-delay:0s}
.oj.play .ofs{transition:opacity .35s}.oj.play.rst .ofs{opacity:.15}
@media (max-width:640px){.oj{padding:16px 16px 18px}}
/* narrow: the caption rides the bottom of the screen while the stacked scene scrolls past */
@container (max-width:819px){
.oj.play .ofcw{position:sticky;bottom:10px;z-index:5;padding:10px 12px 11px;background:#101316;border:2px solid #FBB401;box-shadow:4px 4px 0 rgba(0,0,0,.4)}
.oj.play .ofcap{min-height:4.1em;font-size:19px;color:#F4F4EF}
.oj.play .ofcap b{background:#FBB401;color:#101316}
.oj.play .ofpp{color:#F4F4EF;background:#101316;border-color:#F4F4EF;box-shadow:none}
.ofpips i{background:#3B4148}
.ob{padding-top:0}
/* no rail here, so the job shows as a tag on the card it has reached */
.oj.play:not(.hid) .ofx::before{position:absolute;top:13px;right:54px;padding:5px 7px 4px;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:2px 2px 0 var(--ink);animation:ofhop .3s ease-out}
.oj.play:not(.hid) .o0::before{right:12px}
.oj.play.a0:not(.hid) .o0::before,.oj.play.a1:not(.hid) .o1::before,.oj.play.a2:not(.hid) .o2::before,.oj.play.a3:not(.hid) .o3::before{content:"Job " counter(ofj)}
.oj.play.red:not(.hid) .ofx::before{background:#E0442F;color:#fff}
}
@container (min-width:540px) and (max-width:819px){.ofl{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* wide: four stations on a rail, a door in each gap after a gate, the building at the end of the line. --c is one card's width;
   the slab's place comes from --i (its station), --b (1 in the building column) and --k (its job, so its floor) */
@container (min-width:820px){
.ofs{grid-template-columns:minmax(0,1fr) 190px;gap:16px 22px;--c:calc((100% - 278px)/4)}
.ofl{grid-column:1;grid-row:1;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px;padding-top:66px}
.ofl::before{content:"";position:absolute;left:0;right:-22px;top:64px;height:2px;background:var(--ink)}
.o0::after{content:"";position:absolute;right:-17px;top:-9px;border-top:6px solid transparent;border-bottom:6px solid transparent;border-left:8px solid var(--ink)}
.ofh,.og .ofh{padding-right:0}
.ofd{top:auto;bottom:100%;right:-30px;width:34px;height:46px;margin-bottom:6px}
/* the last door: the building panel starts higher than a card, so this one stops short of it instead of overhanging */
.o3 .ofd{right:-18px}
.ob{grid-column:2;grid-row:1/3}
.ofcw{grid-column:1;grid-row:2;align-self:start}
.oj.play .oftk{display:block;position:absolute;z-index:2;top:40px;left:calc(var(--i,0)*(var(--c) + 22px) + var(--c)/2 - 42px + var(--b,0)*(95px - var(--c)/2));width:84px;height:24px;box-sizing:border-box;
 border:2px solid #101316;background:#FBB401;color:#101316;font:700 9.5px/20px "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-align:center;text-transform:uppercase;white-space:nowrap;box-shadow:3px 3px 0 var(--ink);
 transition:left .7s cubic-bezier(.5,0,.3,1),top .65s cubic-bezier(.45,0,.3,1),opacity .25s,background-color .2s,color .2s,box-shadow .3s}
.oj.play.fast .oftk{transition-duration:.32s,.4s,.2s,.2s,.2s,.2s}.oj.play.fast .ofcb{transition-duration:.4s}
.oj.play.dn .oftk{top:calc(244px - var(--k,2)*24px);box-shadow:none}
.oj.play.dn .ofcb{height:calc(226px - var(--k,2)*24px)}
.oj.play.hid .oftk{opacity:0;transition:none}
.oj.play.red .oftk{background:#E0442F;color:#fff;animation:ofshake .5s}
.oj.play .off.t{transition:none}
.oj.play.n2 .off[data-f="1"],.oj.play.n3 .off[data-f="2"],.oj.play.n4 .off[data-f="3"]{animation:ofland .3s}
}

/* D24: "It's working if" is something to learn from, not to tick: plain lines, each with a small static check mark */
.kchk li::before,.dkt .kins ul.kchk li::before,.reader .body .kchk li::before{content:"\2713";width:auto;height:auto;border:0;margin:0;background:none;font:800 13px/1.5 "Public Sans",sans-serif;color:#1E7B4A}
:root[data-theme="dark"] .kins ul.kchk li::before{color:#5FC98A}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .kins ul.kchk li::before{color:#5FC98A}}
"""


OFFICE_CSS = r"""
/* The Superintendent's site office, as one sign: the pictogram panel, then the docket and the goals bolted to the
   same drawing board. The outer sheet and the goals follow the reader's theme; the sign and the tickets keep theirs. */
.sw{padding:24px 28px 20px;border-bottom:3px solid var(--ink);container-type:inline-size;
 --mono:"Martian Mono",ui-monospace,monospace;--display:"Big Shoulders Display","Arial Narrow",Impact,sans-serif;
 --gold:#FBB401;--pen:#101316;--pass:#19623E;--wall:#D6E4DC;--meter:#3472BE;--done:#248452}
:root[data-theme="dark"] .sw{--wall:#52686C;--meter:#80AFE9;--done:#7CD49C}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .sw{--wall:#52686C;--meter:#80AFE9;--done:#7CD49C}}
.sw-head{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:8px 18px;margin:0 0 16px}
.sw-head h2{margin:0;font:800 clamp(26px,3.55cqw,35px)/1.04 var(--display);text-transform:uppercase;text-wrap:balance}
.sw-head h2::before{content:"";display:inline-block;width:.78em;height:.77em;margin-right:.32em;transform:skewX(-19deg);
 background:repeating-linear-gradient(90deg,var(--gold) 0 .19em,transparent .19em .295em)}
.sw-head span{color:var(--ink-2);font-size:clamp(14px,1.56cqw,15px);line-height:1.35;text-wrap:balance}
.sw-play{display:flex;align-items:center;justify-content:center;gap:9px;width:99px;height:40px;padding:0;
 font:700 11px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink);background:var(--panel);
 border:2px solid currentColor;box-shadow:3px 3px 0 var(--ink);cursor:pointer}
.sw-play[hidden]{display:none}
.sw-play::before{content:"";height:0;width:0;border:6px solid transparent;border-left:10px solid currentColor;border-right:none}
.sw-play[aria-label^="Pause"]::before{height:12px;width:3px;border:solid currentColor;border-width:0 4px}
.sw-play:hover{background:var(--gold);color:var(--pen)}.sw-play:focus-visible{outline:3px solid var(--focus);outline-offset:4px}
.sw-show{border:3px solid var(--ink);box-shadow:4px 4px 0 var(--gold);background:var(--panel)}
.sw-office{display:grid;grid-template-columns:25fr 37fr 34fr;gap:2.35%;align-items:stretch;padding-right:2.35%;overflow:hidden;
 background:linear-gradient(#1D41481F 1px,transparent 1px) 0 0/95px 95px,linear-gradient(90deg,#1D41481F 1px,transparent 1px) 0 0/95px 95px,
 linear-gradient(#1D414812 1px,transparent 1px) 0 0/19px 19px,linear-gradient(90deg,#1D414812 1px,transparent 1px) 0 0/19px 19px,var(--wall)}
.sw-desk{position:relative;align-self:stretch;min-height:clamp(296px,33.5cqw,325px);background:#101316;border-right:3px solid var(--pen)}
.sw-person{position:absolute;top:50%;left:7%;width:86%;height:auto;transform:translateY(-50%)}

/* A stack of dockets bolted to the board, like the goals beside them. All the sheets share a footprint. */
.sw-pad{position:relative;display:grid;margin:24px 0;color:var(--pen);container-type:inline-size}
.sw-pad::before,.sw-pad::after,.sw-board::before,.sw-board::after{content:"";position:absolute;z-index:2;top:6px;width:8px;height:8px;border-radius:50%;
 background:radial-gradient(circle at 35% 35%,#fff 0 1px,#C9CFC7 1.5px);border:2px solid var(--pen)}
.sw-pad::before,.sw-board::before{left:6px}.sw-pad::after,.sw-board::after{right:6px}
.sw-paper{position:relative;grid-area:1/1;min-width:0;display:flex;flex-direction:column;justify-content:space-between;gap:9px;
 min-height:clamp(230px,78cqw,254px);padding:16px clamp(12px,5cqw,20px) 14px;background:#FFFCF1;
 border:3px solid var(--pen);box-shadow:5px 6px 0 #1013165C;font-size:clamp(13px,5cqw,16px);line-height:1.32}
.sw-paper:not(.sw-current){visibility:hidden}
.sw-paperhead{display:flex;gap:10px;align-items:center;border-bottom:2px dashed #9C9F95;padding-bottom:8px}
.sw-paperhead .ri{width:clamp(38px,16cqw,52px);height:auto;flex:none}
.sw-paperhead b,.sw-time b{display:block;font:800 clamp(22px,9cqw,30px)/1.05 var(--display);text-transform:uppercase}
.sw-paperhead small,.sw-limits,.sw-time,.sw-meanwhile{font:700 clamp(10px,3.8cqw,12px)/1.35 var(--mono);text-transform:uppercase;letter-spacing:.04em}
.sw-paperhead small{display:block;margin-bottom:3px;color:#24578E}
.sw-paper strong{font-size:clamp(16px,6.6cqw,22px);line-height:1.25;text-wrap:pretty}
.sw-grant code{display:block;padding:9px 10px;background:var(--pen);color:#FAFAF2;line-height:1.48;font-size:clamp(11px,4cqw,13px)}
.sw-grant code b{color:var(--gold)}.sw-grant code span+span{display:none}
.sw-limits,.sw-time{display:flex;align-items:center;justify-content:space-between;gap:8px}
.sw-limits{font-size:clamp(9.5px,3.3cqw,11px);letter-spacing:0}
.sw-limits b{font-size:1.23em}
.sw-steps,.sw-findings{display:grid;gap:5px;font-weight:600}
.sw-steps span,.sw-findings span{display:flex;align-items:center;gap:10px;position:relative}
.sw-steps span::before,.sw-findings span::before{content:"";width:.93em;height:.93em;box-sizing:border-box;flex:none;background:#fff;border:1.7px solid #485758}
.sw-steps span::after,.sw-answer .sw-findings span::after{content:"";position:absolute;left:.12em;top:.2em;width:.8em;height:.38em;
 border:solid var(--pass);border-width:0 0 3px 3px;transform:rotate(-45deg);background:#FFFCF1}
.sw-stamp{position:absolute;right:5%;top:43%;transform:rotate(-7deg);transform-origin:65% 50%;color:var(--pass);border:4px double;padding:5px 8px 3px;
 font:800 clamp(23px,10cqw,32px)/1 var(--display);letter-spacing:.025em;text-transform:uppercase}
.sw:not([data-phase="merge"]) .sw-basket .sw-stamp{visibility:hidden;animation:none}
.sw-time{background:#E4EDF3;padding:10px 12px;border-left:4px solid #3676C2}
.sw-time b{font-size:clamp(28px,12cqw,40px);margin-top:4px;white-space:nowrap;text-transform:none}
.sw-time span+span{color:#24578E;order:2}
.sw-time::before{content:"";order:1;width:25%;height:14px;background:#24578E;clip-path:polygon(0 40%,80% 40%,80% 0,100% 50%,80% 100%,80% 60%,0 60%)}
.sw-meanwhile{padding:10px 12px;background:#E4EDF3;border-left:4px solid #3676C2;letter-spacing:0}
.sw-meanwhile i{display:block;position:relative;height:7px;background:#CCD7DA;margin-top:6px}
.sw-meanwhile i::after{content:"";display:block;width:100%;height:100%;background:#2866A5;transform:scaleX(.88);transform-origin:left}
.sw-findings{font-size:.94em;gap:9px}
.sw-held .sw-findings span::before{width:6px;height:6px;background:#A63021;border:none}
.sw-held .sw-stamp,.sw-answer .sw-stamp{position:static;align-self:center;transform:rotate(-4deg);font-size:clamp(21px,8cqw,26px)}
.sw-held .sw-stamp{color:#A63021}
.sw-shop{display:block;width:100%;max-height:150px;flex:auto}
@container (max-width:290px){
 .sw-grant code span:first-child{display:none}.sw-grant code span+span{display:inline}
 .sw-grant code{line-height:1.55}.sw-limits b{display:block;font-size:14px}
 .sw-stamp{font-size:clamp(16px,9cqw,26px);padding:4px 5px 2px}
 .sw-time{padding:9px 7px;gap:5px}
}
@container (max-width:205px){
 .sw-paper{padding:12px 9px}
 .sw-paperhead{gap:6px}.sw-paperhead b{font-size:20px}
 .sw-paperhead .ri{width:34px}
 .sw-steps span,.sw-findings span{gap:6px}
 .sw-meanwhile{padding:7px}
}
@container (max-width:182px){
 .sw-basket .sw-stamp{position:static;align-self:center}
 .sw-paperhead small{letter-spacing:0}
 .sw-paperhead b{font-size:18px}
}

/* Four fixed measures, drawn over the same board throughout the commission. */
.sw-board{position:relative;margin:24px 0;padding:12px 16px 8px;border:3px solid var(--pen);background:var(--panel);box-shadow:5px 6px 0 #1013165C}
.sw-name{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:2px solid currentColor}
.sw-name svg{width:32px;flex:none}
.sw-name b{font:800 clamp(21px,2.9cqw,28px)/1 var(--display);text-transform:uppercase}
.sw-name span{margin-left:auto;font:700 11px/1 var(--mono);letter-spacing:.07em;color:var(--ink-2);text-transform:uppercase}
.sw-goal{display:grid;grid-template-columns:1fr auto;align-items:center;gap:7px 4px;padding:clamp(8px,1.15cqw,12px) 0}
.sw-goal span{font-size:clamp(13px,1.65cqw,16px);font-weight:600;line-height:1.26}
.sw-goal b{font:700 clamp(11px,1.4cqw,14px)/1 var(--mono);white-space:nowrap}
.sw-goal>div{grid-column:1/-1;background:var(--panel-2);height:9px}
.sw-goal i{display:block;height:100%;background:var(--meter);transform:scaleX(var(--value,1));transform-origin:left}
.sw-met i{background:var(--done)}
.sw-met b::before{content:"";display:inline-block;width:.68em;height:.38em;border:solid var(--done);border-width:0 0 2.5px 2.5px;
 transform:translateY(-.21em) rotate(-45deg);margin-right:.48em}
.sw-cap{display:grid;grid-template-columns:auto minmax(0,1fr);align-content:center;align-items:center;gap:5px 18px;
 border-top:3px solid var(--pen);min-height:129px;padding:12px 20px}
.sw-clock{display:grid;align-content:center;text-align:center;gap:6px;grid-row:1/4;
 font:700 19px/1 var(--mono);color:var(--gold);background:var(--pen);padding:11px 12px;border:1px solid var(--line)}
.sw-clock span{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#FAFAF2}
.sw-cap strong{align-self:end;font:800 clamp(24px,3.2cqw,31px)/1.07 var(--display);text-transform:uppercase}
.sw-cap>span{align-self:start;color:var(--ink-2);font-size:clamp(14px,1.72cqw,16px);font-weight:500;line-height:1.35;text-wrap:pretty}
/* Where the run is, and which steps wait for you. The step that is up fills while it holds. */
.sw-turn{display:flex;align-items:center;gap:10px;min-height:19px;font:700 11px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2)}
.sw-turn b{padding:4px 7px 3px;background:var(--gold);color:var(--pen)}
.sw[data-turn="sup"] .sw-turn b{visibility:hidden}
.sw-pips{grid-column:1/-1;display:flex;gap:4px;margin-top:7px}
.sw-pips i{position:relative;flex:1;height:6px;background:var(--line)}
.sw-pips .sw-done,.sw-pips .sw-now,.sw-pips .sw-now::after{background:var(--gold);box-shadow:inset 0 0 0 1.5px var(--pen)}
.sw-summary,.sw-foot{margin:16px 0 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.sw-live .sw-summary{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.sw-foot{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline}
.sw-foot span{margin-right:auto}
.sw-foot b{font:700 10.5px/1.35 var(--mono);letter-spacing:.04em;text-transform:uppercase;margin-right:8px;color:var(--brand)}
.sw-foot a{color:var(--ink);text-decoration-color:var(--brand);text-underline-offset:3px;white-space:nowrap}

/* Nothing moves in the printed last frame or while the scene is out of sight. The Superintendent writes while the
   work is its own, and sits up when a step waits for you. */
@media (prefers-reduced-motion:no-preference){
 .sw-live .sw-pips .sw-now{background:var(--line);box-shadow:none}
 .sw-live .sw-pips .sw-now::after{content:"";position:absolute;inset:0;transform-origin:left;animation:sw-fill var(--hold) linear both}
 .sw-live .sw-paper{animation:sw-slide .42s cubic-bezier(.16,.76,.35,1) both}
 .sw-live .sw-refund,.sw-live .sw-held{animation:sw-deliver .55s cubic-bezier(.15,.83,.3,1) both}
 .sw-live .sw-grant code{animation:sw-paste .65s .32s both}
 .sw-live .sw-steps span::after{animation:sw-check .27s var(--at) both}
 .sw-live .sw-steps span{animation:sw-mark .96s calc(var(--at) - .35s) both}
 .sw-live .sw-stamp{animation:sw-stamp .34s .37s both}
 .sw-live .sw-basket .sw-stamp{animation-delay:0s}
 .sw-live .sw-grew i{animation:sw-grow .8s .27s ease-in-out both}
 .sw-live .sw-meanwhile i::after{animation:sw-work 5.5s .35s ease-in-out both}
 .sw-live .sw-parcel{animation:sw-deliver .53s .8s both}
 .sw-paper:not(.sw-current),.sw-paper:not(.sw-current) *,.sw-paper:not(.sw-current) *::after{animation:none!important}
 .sw:not(.sw-running) *,.sw:not(.sw-running) *::after{animation-play-state:paused!important}
}
@keyframes sw-fill{from{transform:scaleX(0)}}
@keyframes sw-slide{from{transform:translateY(-10px) rotate(2deg)}}
@keyframes sw-deliver{from{transform:translateX(-20%) rotate(-5deg)}}
@keyframes sw-paste{0%{opacity:0}25%,72%{opacity:1;box-shadow:0 0 0 3px var(--gold)}}
@keyframes sw-check{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}
@keyframes sw-mark{35%,60%{background:#FFDF8B}}
@keyframes sw-stamp{from{scale:1.17;opacity:0}70%{scale:.93;opacity:1}}
@keyframes sw-grow{from{transform:scaleX(var(--was))}}
@keyframes sw-work{from{transform:scaleX(.08)}45%{transform:scaleX(.49)}70%{transform:scaleX(.65)}}

@media (max-width:640px){.sw{padding:18px 14px}}
@media (max-width:375px){.sw{padding-inline:9px}}
@container (max-width:849px){
 .sw-head{grid-template-columns:minmax(0,1fr) auto;gap:6px 12px}
 .sw-head h2{font-size:clamp(26px,5.1cqw,34px)}
 .sw-head span{grid-row:2;grid-column:1/-1}
 .sw-play{grid-column:2;grid-row:1}
 .sw-cap{min-height:123px}
 .sw-board{padding:12px 10px 8px}.sw-name{gap:7px}.sw-name svg{width:26px}
 .sw-goal{padding:11px 0}
}
@container (max-width:719px){
 .sw-office{grid-template-columns:36fr 64fr;padding-right:4%;gap:0 4%}
 .sw-board::before,.sw-board::after{display:none}
 .sw-board{grid-column:1/-1;margin:0 -4.17% 0 0;border-width:3px 0 0;box-shadow:none;background:var(--ground);
  display:grid;grid-template-columns:1fr 1fr;gap:0 5%;padding:0 4% 8px}
 .sw-name{grid-column:1/-1;border-bottom:1px solid var(--line);padding:8px 0}.sw-name svg{width:25px}
 .sw-goal{padding:9px 0;gap:6px}
 .sw-goal span{font-size:clamp(12.5px,2.95cqw,15px)}
 .sw-pad{margin:23px 0 18px}
 .sw-desk{min-height:286px}
 .sw-person{width:100%;left:0}
 .sw-cap{gap:5px 12px;padding:12px 4%;min-height:140px}
 .sw-cap strong{font-size:clamp(21px,4.7cqw,26px)}
 .sw-clock{font-size:16px;padding:9px 8px}.sw-clock span{font-size:10px}
 .sw-foot{gap:8px 14px}.sw-foot span{width:100%}
}
@container (max-width:539px){
 .sw-head{margin-bottom:13px}
 .sw-head h2{font-size:clamp(23px,6.8cqw,28px)}
 .sw-head h2::before{display:none}
 .sw-head span{font-size:13px}
 .sw-play{width:78px;font-size:10px;gap:6px}
 .sw-office{grid-template-columns:31fr 66fr;gap:0 3%}
 .sw-pad{padding:5px;margin:19px 0 14px}
 .sw-desk{min-height:269px}
 .sw-person{width:92%;left:4%}
 .sw-goal{display:flex;flex-direction:column;align-items:stretch;gap:4px}
 .sw-goal b{font-size:12px}
 .sw-goal>div{height:6px}
 .sw-name{padding:6px 0}
 .sw-cap{min-height:169px;gap:8px 12px}
 .sw-pips{margin-top:2px}
 .sw-cap strong{align-self:center;text-wrap:balance;font-size:clamp(21px,5.7cqw,25px)}
 .sw-cap>span{grid-column:1/-1;font-size:14px}
 .sw-clock{grid-row:1/3}
 .sw-summary,.sw-foot{font-size:13px}
 .sw-foot b{display:block;margin-bottom:4px}
}
@container (max-width:339px){
 .sw-head h2{font-size:7.1cqw}
 .sw-office{grid-template-columns:29fr 68fr}
 .sw-person{width:94%;left:3%}
 .sw-goal span{font-size:3.75cqw}
 .sw-cap{min-height:182px}.sw-cap strong{font-size:6.25cqw}
 .sw-foot{font-size:12px}
}
"""


# the four flat posters: toppingout.dev shows windows with 3D scenes there now (scripts/docs_scenes.py)
POSTER_CSS = r"""/* why Topping Out: four pillars */
/* the hoarding: plywood boards behind hazard tape; the signs are bolted on, each a little off true. Each is a
   landscape safety sign: a black band with its wording, a colour panel with the pictogram, the claim beside it */
.hoard{overflow:hidden;border:3px solid var(--ink);background:var(--panel-2) repeating-linear-gradient(90deg,transparent 0 118px,var(--line) 118px 120px)}
.hoard>.haz{height:12px}
.pillars{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:28px 26px;padding:30px 26px 34px}
.pil{position:relative;display:grid;grid-template-columns:clamp(112px,35%,166px) minmax(0,1fr);grid-template-rows:auto 1fr;background:var(--panel);border:3px solid var(--ink);box-shadow:6px 7px 0 rgba(0,0,0,.22)}
.pil:nth-child(1){transform:rotate(-.7deg)}.pil:nth-child(2){transform:rotate(.5deg) translateY(5px)}
.pil:nth-child(3){transform:rotate(.45deg)}.pil:nth-child(4){transform:rotate(-.6deg) translateY(3px)}
.pil .pb{position:relative;grid-column:1/-1;margin:0;padding:9px 30px 8px;background:#101316;color:#FBB401;font:700 10.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}
.pil .pb::before,.pil .pb::after{content:"";position:absolute;top:50%;width:8px;height:8px;margin-top:-6px;border-radius:50%;background:#8C949A;border:2px solid #101316;box-shadow:0 0 0 1px #4A5258}
.pil .pb::before{left:9px}.pil .pb::after{right:9px}
.pil .sgn{display:flex;align-items:center;padding:4px;border-right:3px solid var(--ink)}
.s-night .sgn{background:#14233B}.s-yellow .sgn{background:#FBB401}.s-blue .sgn{background:#1F5FA8}.s-green .sgn{background:#1E7B4A}
.pic{display:block;flex:1 1 0;min-width:0;width:100%;height:auto;aspect-ratio:1}
.pil .pt{display:flex;flex-direction:column;min-width:0;padding:16px 18px 16px}
.pic .tag{font:700 9px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em}
.pic *{transform-box:fill-box;transform-origin:center;animation-play-state:paused}
.hoard.live .pic *{animation-play-state:running}
.pic .brk{animation:brk 6s infinite both}
@keyframes brk{0%{opacity:0;transform:translateY(-18px)}9%{opacity:1;transform:none}80%{opacity:1;transform:none}90%,100%{opacity:0;transform:none}}
.pic .tk{animation:tk 6s infinite both}
@keyframes tk{0%,10%{opacity:0;transform:scale(.3)}16%{opacity:1;transform:scale(1.3)}20%,86%{opacity:1;transform:none}94%,100%{opacity:0;transform:none}}
.pic .stamp{transform:rotate(-13deg);animation:stamp 6s infinite both}
@keyframes stamp{0%,50%{opacity:0;transform:rotate(-13deg) scale(1.7)}55%{opacity:1;transform:rotate(-13deg) scale(1)}86%{opacity:1;transform:rotate(-13deg) scale(1)}94%,100%{opacity:0;transform:rotate(-13deg) scale(1)}}
.pic .sky{animation:sky 8s infinite ease-in-out;transform-box:view-box;transform-origin:80px 190px}
@keyframes sky{0%{transform:rotate(-52deg)}100%{transform:rotate(8deg)}}
.pic .star{animation:tw 2.6s infinite}
@keyframes tw{0%,100%{opacity:1}50%{opacity:.2}}
.pic .w1{animation:win1 8s infinite}.pic .w2{animation:win2 8s infinite}.pic .w3{animation:win3 8s infinite}
@keyframes win1{0%,14%{opacity:.12}18%,92%{opacity:1}100%{opacity:.12}}
@keyframes win2{0%,38%{opacity:.12}42%,92%{opacity:1}100%{opacity:.12}}
@keyframes win3{0%,62%{opacity:.12}66%,92%{opacity:1}100%{opacity:.12}}
.pic .j1{animation:jl1 8s infinite}.pic .j2{animation:jl2 8s infinite}.pic .j3{animation:jl3 8s infinite}
@keyframes jl1{0%,14%{fill:#4E627E}18%,92%{fill:#FBB401}100%{fill:#4E627E}}
@keyframes jl2{0%,38%{fill:#4E627E}42%,92%{fill:#FBB401}100%{fill:#4E627E}}
@keyframes jl3{0%,62%{fill:#4E627E}66%,92%{fill:#FBB401}100%{fill:#4E627E}}
.pic .flag{animation:flag 8s infinite;transform-origin:bottom center}
@keyframes flag{0%,72%{transform:scaleY(0);opacity:0}78%,92%{transform:scaleY(1);opacity:1}100%{transform:scaleY(1);opacity:0}}
.pic .mg{animation:mg 8s infinite}
@keyframes mg{0%,74%{opacity:.15}80%,92%{opacity:1}100%{opacity:.15}}
.pic .pg{animation:page 4.5s infinite ease-in-out;transform-box:view-box;transform-origin:80px 72px}
@keyframes page{0%,30%{transform:scaleX(1)}55%,100%{transform:scaleX(-1)}}
.pic .cd{animation:card 4.5s infinite}
@keyframes card{0%,50%{transform:translate(60px,-46px);opacity:0}60%{transform:translate(60px,-46px);opacity:1}78%,92%{transform:none;opacity:1}100%{transform:none;opacity:0}}
@media (prefers-reduced-motion:reduce){.pic *{animation:none!important}}
.pil h3{margin:0 0 9px;font:800 30px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.005em;text-wrap:balance}
.pil .pw{margin:0 0 16px;font-size:15.5px;line-height:1.5;color:var(--ink)}
.pil .pf{list-style:none;margin:auto 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px}
.pil .pf{align-items:center}.pil .pf li{padding:5px 7px 4px;border:1.5px solid var(--line);background:var(--panel-2);font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.05em;text-transform:uppercase;color:var(--ink)}
.pil .pf li.cmd{border-color:#101316;background:#FBB401;color:#101316;text-transform:none;letter-spacing:0;font-size:10.5px;box-shadow:2px 2px 0 var(--ink)}.pil .pf li.lab{padding-left:0;padding-right:2px;border-color:transparent;background:none;color:var(--ink-3)}
@media (max-width:560px){.pillars{padding:22px 14px 26px;gap:24px}.pil{grid-template-columns:108px minmax(0,1fr)}.pil .sgn{padding:2px}.pic .tag:not(.big){display:none}.pil .pt{padding:13px 13px 14px}.pil h3{font-size:26px}.pil .pw{font-size:15px}.pil .pb{letter-spacing:.1em}}
"""

FRONT_CSS = OFFICE_CSS + r"""
.wrap{max-width:1080px;margin:0 auto;padding:0 32px}
/* the site board: the sign at a building site's gate, saying who runs the site */
.board{margin-top:32px;border:3px solid var(--ink);background:var(--panel)}
.board>.haz{height:14px}
.board .bh{display:grid;grid-template-columns:auto minmax(0,1fr) minmax(240px,360px);gap:20px;align-items:center;padding:26px 28px 24px;border-bottom:3px solid var(--ink)}
.board .bh .mark{height:64px;width:auto;align-self:start}
.board h1{margin:10px 0 0;font:800 clamp(34px,3.7vw,54px)/.92 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase;letter-spacing:.005em}
.board h1 span{display:block}
.board h1 span+span{color:var(--brand)}
.jhw{align-self:center;display:flex;flex-direction:column;margin:-14px -16px 0 0;padding-bottom:6px}
.jh{flex:none;height:280px;position:relative;align-self:center;width:100%;border:3px solid var(--ink);background:#0E1A2E;overflow:hidden}
.jhc{margin:6px auto 0;max-width:40ch;text-align:center;font:500 12px/1.45 "Public Sans",system-ui,sans-serif;color:var(--ink-3)}
.jhc span{font-weight:700}
.jhc .f,.board .sub .f{color:#B3261E;font-weight:700}.jhc .p,.board .sub .p{color:#2F6B3A;font-weight:700}
:root[data-theme="dark"] .jhc .f,:root[data-theme="dark"] .board .sub .f{color:#F2847A}:root[data-theme="dark"] .jhc .p,:root[data-theme="dark"] .board .sub .p{color:#8FCB7C}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .jhc .f,:root:not([data-theme="light"]) .board .sub .f{color:#F2847A}:root:not([data-theme="light"]) .jhc .p,:root:not([data-theme="light"]) .board .sub .p{color:#8FCB7C}}
.jh canvas{display:block;position:absolute;inset:0;width:100%!important;height:100%!important}
.jh::after{content:"";position:absolute;inset:0;background:#101316;opacity:var(--fade,0);pointer-events:none}
.jh .job{position:absolute;display:flex;align-items:center;gap:4px;padding:0 5px 0 0;visibility:hidden;transform-origin:left center;
 background:linear-gradient(to right,#8FCB7C 18px,var(--panel) 18px);color:var(--ink);border:1px solid #101316;
 font:700 9px/18px "Martian Mono",ui-monospace,monospace;letter-spacing:-.04em;white-space:nowrap;box-shadow:2px 2px 0 #101316}
.jh .job::before{content:"";width:6px;height:3px;border:solid #101316;border-width:0 0 2px 2px;transform:rotate(-45deg);margin:0 4px 2px 6px}
.jh .job::after{content:"";position:absolute;right:100%;width:var(--lead);height:1px;background:#8FCB7C;box-shadow:0 1px #101316}
.jh .job.fail{background:#B3261E;color:#fff}
.jh .job.fail::before{content:"×";font:700 16px/1 system-ui,sans-serif;transform:none;width:auto;height:auto;color:white;border:0;margin:0 1px 2px 4px}
.jh .job.fail::after{background:#F2847A}
/* under the hero scene: the clock, what is happening now, and where the night has got to */
.jcap{display:grid;grid-template-columns:auto minmax(0,1fr);gap:7px 10px;align-items:center;margin-top:9px}
.jcap .clk{font:700 13px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;background:#101316;color:#FBB401;padding:6px 7px 5px;font-variant-numeric:tabular-nums}
.jcap .cap{font:500 12.5px/1.35 "Public Sans",system-ui,sans-serif;color:var(--ink-2);min-height:2.7em;display:flex;align-items:center}
.jcap .cap b{font:800 15px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink);margin-right:7px;white-space:nowrap}
.jcap .cap span{display:block}
.jcap .pips{grid-column:1/-1;display:flex;gap:4px}.jcap .pips i{flex:1;height:4px;background:var(--line)}.jcap .pips i.on{background:var(--hivis)}
@media (max-width:389px){
 .jcap .cap{display:block;min-height:51px}
 .jcap .cap b{display:block;margin:0 0 2px}
}
.board .sub{margin:16px 0 0;max-width:44ch;font-size:16px;line-height:1.45;color:var(--ink-3)}
.board .bb{display:block}
.bbh{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:0 0 16px}
.bbh .al{background:#101316;color:#FBB401;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:8px 10px}
.bbh b{font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em;color:var(--ink)}
.bbh a{margin-left:auto;font:600 12px/1.2 "Martian Mono",ui-monospace,monospace;color:var(--ink);text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}
.bbh a:hover,.bbh a:focus-visible{background:var(--hivis);color:#101316}
/* The receipt and crew share a left edge and heading. Size their grids to the space beside the site plan. */
.rcpt,.cstrip{container-type:inline-size;--edge:28px;padding-inline:var(--edge)}
.rcpt-hd,.cstrip .bbh{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:7px 20px;margin:0 0 16px}
.rcpt-hd .al,.cstrip .al{justify-self:start}
.rcpt-hd h2,.cstrip h2{grid-column:1;margin:0;font:800 clamp(23px,8.5cqw,34px)/1.2 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;text-wrap:balance}
.cstrip{padding-block:22px 28px}
.cstrip .bbh a{grid-column:2;grid-row:2;padding:6px 0}
.cs-g{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,2.1fr) minmax(0,1fr) minmax(0,1fr);gap:18px}
.cs-g>li{min-width:0;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink)}
.cs-l{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 12px;padding:10px 14px;border-bottom:2px solid var(--ink);background:var(--ground);font:700 11.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.cs-l i{font:500 13px/1.15 "Public Sans",system-ui,sans-serif;letter-spacing:0;text-transform:none;color:var(--ink-2)}
.cs-alt{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);row-gap:0}
.cs-c{display:grid;grid-template-columns:minmax(0,1fr);gap:9px 10px;align-content:start;align-items:center;padding:12px 14px 15px;min-width:0}
.cs-c .hats{display:flex;gap:2px}
.cs-c .ri{width:44px;height:44px;display:block}
.cs-c b{font:800 min(2.5cqw,24px)/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em;color:var(--ink);text-wrap:balance}
.cs-c p{grid-column:1/-1;align-self:start;margin:0;font-size:14.5px;line-height:1.45;color:var(--ink-2);text-wrap:balance}
.cs-or{position:relative;display:grid;place-items:center;width:34px}
.cs-or::before{content:"";position:absolute;top:0;bottom:0;left:calc(50% - 1px);border-left:2px dashed var(--ink-3)}
.cs-or span{position:relative;background:#101316;color:var(--hivis);outline:1px solid var(--ink);font:800 16px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.06em;width:30px;text-align:center;padding:6px 0 5px;transform:rotate(-4deg)}
.cs-g>.you .cs-l,.cs-g>.you .ri{background:var(--hivis);color:#101316}
.cs-g>.you .ri{border:2px solid #101316;padding:2px}
/* Keep descriptions level even when a role name wraps. At tablet widths the hat and name share a row. */
@container (width > 560px){
 .cs-g{--seat-rows:3}
 .cs-g>li{display:grid;grid-template-columns:minmax(0,1fr);grid-row:span calc(1 + var(--seat-rows));grid-template-rows:subgrid;row-gap:0}
 .cs-alt,.cs-c{grid-template-rows:subgrid;grid-row:span var(--seat-rows)}
 .cs-or{grid-row:span var(--seat-rows)}
}
.access{border-top:3px solid var(--ink);padding:22px 26px 24px;display:flex;flex-direction:column;gap:10px}
.access p{margin:0;color:var(--ink-2);font-size:14.5px}
.access .then{margin-top:6px}
.access .cmdline code{white-space:normal;overflow-wrap:break-word;line-height:1.5;padding:12px 14px;font-size:12.5px}
.sec{padding-top:64px}
.sec-h{display:flex;align-items:baseline;gap:14px;border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:12px}
.sec-h .n{flex:none;font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;background:var(--hivis);color:#101316;padding:4px 7px 2px;font-variant-numeric:tabular-nums}
.sec-h h2{margin:0;font:800 clamp(30px,4.4vw,44px)/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.sec .lede{max-width:70ch;color:var(--ink-2);margin:0 0 22px}
.more-row{margin-top:20px}
""" + POSTER_CSS + r"""/* the night shift: a clock from day to morning */
.clock{list-style:none;margin:0 0 16px;padding:0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));border-top:3px solid var(--ink)}
.ck{position:relative;padding:18px 12px 14px 0;display:flex;flex-direction:column;gap:6px}
.ck::before{content:"";position:absolute;top:-9px;left:0;width:15px;height:15px;background:var(--hivis);border:2px solid #101316}
.ck.job::before{background:var(--ink);border-color:var(--ink)}
.ckw{font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.ck b{font:800 21px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.ck p{margin:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.ck .cmdline{margin-top:4px}
.ck .cmdline code{font-size:11.5px;padding:10px;white-space:normal;line-height:1.45}
.notice.rules{margin-top:6px}
.npair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:22px;margin:6px 0 26px}
.npair article{border:3px solid var(--ink);background:var(--panel);padding:0 0 18px;display:flex;flex-direction:column}
.npair .nh{display:flex;flex-direction:column;gap:6px;padding:14px 18px 12px;border-bottom:1px solid var(--line);margin-bottom:14px}
.npair .nh span{align-self:flex-start;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:5px 8px;background:#14233B;color:#FBB401}
.npair .nmorn .nh span{background:#FBD38D;color:#101316}
.npair .nh b{font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.nprep{margin:0 18px 12px;font-size:14px;color:var(--ink-2)}
.ncmd{margin:0 18px;background:#101316;color:#E7EAE5;padding:14px 16px;font:600 13.5px/1.5 "Martian Mono",ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.ncmd code{background:none;color:inherit;padding:0;font:inherit}
.npair mark{background:none;color:#FBB401;border-bottom:2px solid #FBB401}.npair mark.opt{color:#7DB8F5;border-bottom:2px dashed #7DB8F5}
.nparts{margin:16px 18px 0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:12px 16px;font-size:13.5px;align-items:start}
.nparts dt{font:600 12px/1.5 "Martian Mono",ui-monospace,monospace;background:#101316;padding:4px 8px;align-self:start;white-space:nowrap}.nparts dd{margin:0;color:var(--ink-2)}
.nlink{margin:14px 18px 0;font-size:13.5px;color:var(--ink-2)}.nlink a{color:var(--ink);font-weight:600}
.nnote{margin:auto 18px 0;padding-top:14px;font-size:13.5px;color:var(--ink-2)}
.nsum{margin:0 18px;background:#F4F4EF;color:#101316;border:2px solid #101316;box-shadow:6px 7px 0 rgba(0,0,0,.25)}
.nsum .nst{display:flex;justify-content:space-between;padding:8px 12px;border-bottom:2px solid #101316;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.nsum .nst span+span{color:#646C70;font-weight:600}
.nsum ul{list-style:none;margin:0;padding:6px 12px}
.nsum li{display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;align-items:baseline;padding:8px 0;border-bottom:1px dashed #C9CFC7;font-size:14px}
.nsum li:last-child{border-bottom:0}.nsum li b{font:800 16px/1 "Public Sans",sans-serif;text-align:center}
.nsum .ok b{color:#1E7B4A}.nsum .no b{color:#C42B1C}.nsum .skip{color:#646C70}
.nsum .nfoot{display:flex;flex-direction:column;gap:4px;padding:10px 12px;border-top:2px solid #101316;font-size:13px;background:#E8ECE6}
@media (max-width:900px){.npair{grid-template-columns:minmax(0,1fr)}}
.watch{margin:0 0 22px;font:600 11.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em}
.watch a{color:var(--ink)}
/* 03 the night shift, the morning after: the line typed in the dusk on the left, the report on paper in the dawn on the right,
   then the rules board. The sky is the scene's; the paper and the board are printed, so they stay light in both themes */
.nx{position:relative;overflow:hidden;border:3px solid var(--ink);color:#F4F4EF;padding:28px 28px 36px;display:grid;grid-template-columns:minmax(0,1fr);gap:30px;
 background:linear-gradient(180deg,#0E1326 0%,#151B33 16%,#232A52 30%,#3A3F6B 42%,#8C5A4E 60%,#C9783A 80%,#F2B45C 100%)}
.nx-stars{position:absolute;left:0;right:0;top:0;height:300px;pointer-events:none;opacity:.85;
 background:radial-gradient(1.4px 1.4px at 4% 22%,#fff,transparent),radial-gradient(1px 1px at 17% 8%,#fff,transparent),radial-gradient(1.6px 1.6px at 31% 86%,#fff,transparent),radial-gradient(1px 1px at 44% 10%,#fff,transparent),radial-gradient(1.3px 1.3px at 58% 5%,#fff,transparent),radial-gradient(1px 1px at 69% 12%,#fff,transparent),radial-gradient(1.2px 1.2px at 83% 7%,#fff,transparent),radial-gradient(1px 1px at 96% 30%,#fff,transparent),radial-gradient(1.4px 1.4px at 2% 78%,#fff,transparent),radial-gradient(1px 1px at 98% 74%,#fff,transparent)}
.nx-moon{position:absolute;left:236px;top:17px;width:22px;height:22px;border-radius:50%;box-shadow:-7px 3px 0 0 #F4E9C8;transform:rotate(-20deg)}
.nx-sun{position:absolute;right:-90px;bottom:-110px;width:300px;height:300px;border-radius:50%;background:radial-gradient(#FFE9B0 0 30%,rgba(255,226,154,.55) 46%,rgba(255,226,154,0) 70%)}
.nx-bed{position:relative;z-index:1;display:grid;grid-template-columns:minmax(0,244px) minmax(0,1fr);gap:18px 30px;align-items:start;min-width:0}
.nx-bh{display:flex;flex-direction:column;gap:10px;min-width:0}
.nx-k{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#C9D2E8}
.nx-bed h3{margin:0;font:800 36px/.95 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:#F4F4EF}
.nx-ln{min-width:0;display:grid;gap:16px}
.nx-goal{display:block;font:600 14px/1.9 "Martian Mono",ui-monospace,monospace;color:#FBB401;background:#0A0C0E;border:2px solid #F4F4EF;box-shadow:5px 5px 0 #FBB401;padding:10px 16px 11px;white-space:normal}
.nx-goal i{font-style:normal;color:#8A938D;margin-right:12px}
.nx .g-j,.nx .g-e{white-space:nowrap}
.nx .g-j{background:#FBB401;color:#101316;padding:3px 7px}
.nx .g-e{color:#FBB401;border:1px dashed #FBB401;padding:2px 6px}
.nx-parts{margin:0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px 26px}
.nx-parts div{display:grid;gap:7px;justify-items:start;align-content:start;padding-left:12px;border-left:2px solid rgba(244,244,239,.4)}
.nx-parts dt{font:600 11px/1.5 "Martian Mono",ui-monospace,monospace}
.nx-parts dt .g-j{padding:2px 5px}.nx-parts dt .g-e{padding:1px 4px;background:#0A0C0E}
.nx-parts dd{margin:0;font-size:14px;line-height:1.45;color:#E3E7F0}
.nx-parts dd code{font:600 12px/1 "Martian Mono",ui-monospace,monospace;background:rgba(244,244,239,.16);color:#F4F4EF;padding:2px 5px;white-space:nowrap}
.nx-srv{margin:6px 0 0;display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;align-items:start;font-size:13.5px;line-height:1.45;color:#E3E7F0}
.nx-srv svg{width:24px;height:24px;color:#FBB401;margin-top:2px}
.nx-srv a{color:#F4F4EF;font-weight:700}
.nx-srv a:hover,.nx-srv a:focus-visible{color:#FBB401}
/* the report: paper */
.nx-rep{position:relative;z-index:1;min-width:0;container-type:inline-size;background:#F4F4EF;color:#101316;border:3px solid #101316;box-shadow:8px 8px 0 rgba(16,19,22,.5)}
.nx-rep header{padding:18px 22px 14px}
.nx-tab{margin:0;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 14px}
.nx-tab .fp{font:500 10.5px/1.3 "Martian Mono",ui-monospace,monospace;color:#5A6266;overflow-wrap:anywhere}
.nx-rep h3{margin:14px 0 6px;font:800 clamp(28px,3vw,36px)/.95 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.nx-rep header small{display:block;font:500 11px/1.5 "Martian Mono",ui-monospace,monospace;color:#5A6266}
.nx-cols,.nx-jobs li{display:grid;grid-template-columns:50px minmax(0,1fr) 64px 104px 92px;gap:4px 18px;align-items:center;padding:0 22px}
.nx-cols{margin:0;padding-top:8px;padding-bottom:8px;background:#101316;color:#F4F4EF;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.nx-cols span{white-space:nowrap}.nx-cols span:last-child{text-align:right}
.nx-jobs{list-style:none;margin:0;padding:0}
.nx-jobs li{padding-top:13px;padding-bottom:13px;border-bottom:1px dashed #B9C0B8}
.nx-jobs .jn{font:800 24px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:#101316}
.nx-jobs .pr{min-width:0}
.nx-jobs code{display:block;font:600 12.5px/1.45 "Martian Mono",ui-monospace,monospace;color:#101316;background:none;padding:0;overflow-wrap:anywhere}
.nx-jobs .pr p{margin:6px 0 0;display:flex;flex-wrap:wrap;gap:4px 12px;font:500 12.5px/1.3 "Public Sans",system-ui,sans-serif;color:#454C50}
.nx-jobs .pr p span{white-space:nowrap}
.nx-jobs .pr p span::before{content:"\2713";margin-right:4px;font-weight:800;color:#1E7B4A}
.nx-jobs .sp,.nx-jobs .ow{font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;color:#30363B}
.nx-jobs small{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.nx-jobs .ow a{display:inline-block;background:#FBB401;color:#101316;border:2px solid #101316;padding:3px 6px;text-decoration:none;white-space:nowrap}
.nx-jobs .ow a:hover,.nx-jobs .ow a:focus-visible{background:#101316;color:#FBB401}
.nx-jobs .st{justify-self:end;font-style:normal;transform:rotate(-4deg);border:4px double #1E7B4A;color:#1E7B4A;font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:5px 8px 4px}
.nx-jobs li:nth-child(2) .st{transform:rotate(3deg)}
.nx-rep.arm .st{opacity:0}
.nx-rep.arm.go .st{opacity:1;animation:nxstamp .34s cubic-bezier(.3,1.6,.5,1) backwards;animation-delay:calc(.25s + var(--i) * .28s)}
@keyframes nxstamp{from{transform:rotate(-4deg) scale(2.3);opacity:0}}
.nx-call{margin:18px 22px 0;background:#FBB401;color:#101316;border:3px solid #101316;box-shadow:5px 5px 0 #101316;padding:13px 16px 15px;scroll-margin-top:90px}
.nx-call .ylab{display:inline-block;background:#101316;color:#FBB401;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:7px 9px}
.nx-call b{display:block;margin-top:10px;font:800 23px/1.02 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.nx-call p{margin:6px 0 0;max-width:74ch;font-size:14.5px;line-height:1.45}
.nx-call .mk{font:500 11px/1.6 "Martian Mono",ui-monospace,monospace}
.nx-call .mk code{font:inherit;font-weight:600;background:rgba(16,19,22,.12);color:#101316;padding:2px 5px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.nx-call ul{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.nx-call li{font:600 12px/1 "Martian Mono",ui-monospace,monospace;border:2px solid #101316;padding:8px 10px}
.nx-call li:first-child{background:#101316;color:#FBB401}
.nx-next{margin:22px 0 0;padding:12px 22px 14px;border-top:2px solid #101316;display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;font:600 14.5px/1.4 "Public Sans",system-ui,sans-serif}
.nx-next b{font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#F4F4EF;padding:6px 8px}
@container (max-width:640px){
 .nx-cols{display:none}
 .nx-jobs{border-top:2px solid #101316}
 .nx-jobs li{grid-template-columns:44px minmax(0,1fr) auto;align-items:start}
 .nx-jobs .pr{grid-column:2/-1;grid-row:1}
 .nx-jobs .jn{grid-row:1}
 .nx-jobs .sp{grid-column:2;grid-row:2;margin-top:6px}.nx-jobs .ow{grid-column:2;grid-row:3}
 .nx-jobs .st{grid-column:3;grid-row:2/span 2;align-self:center}
 .nx-jobs small{position:static;width:auto;height:auto;clip-path:none;display:block;margin:0 0 5px;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#5A6266}
}
/* the rules board: a printed site board, red header, a pictogram per rule */
.nx-rules{position:relative;margin-top:30px;background:#F4F4EF;color:#101316;border:3px solid #101316;box-shadow:6px 6px 0 var(--ink-3)}
.nx-rules::before,.nx-rules::after{content:"";position:absolute;top:9px;width:9px;height:9px;border-radius:50%;background:#8C949A;border:2px solid #101316}
.nx-rules::before{left:9px}.nx-rules::after{right:9px}
.nx-rh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:4px 16px;background:#C42B1C;color:#fff;padding:13px 34px 10px;border-bottom:3px solid #101316}
.nx-rh b{font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.04em}
.nx-rh span{font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.nx-rg{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.nx-rg section{display:grid;grid-template-columns:48px minmax(0,1fr);gap:2px 14px;align-content:start;padding:20px 26px 18px}
.nx-rg section+section{border-left:2px dashed #101316}
.nx-rg svg{grid-row:1/span 2;width:48px;height:48px;display:block}
.nx-rg h3{margin:2px 0 0;font:800 25px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.nx-rg p{margin:0;font-size:14px;line-height:1.4;color:#454C50}
.nx-rg ul{grid-column:1/-1;list-style:none;margin:14px 0 0;padding:0;border-top:2px solid #101316}
.nx-rg li{position:relative;padding:8px 0 8px 30px;border-bottom:1px dashed #B9C0B8;font:600 14.5px/1.4 "Public Sans",system-ui,sans-serif}
.nx-rg li:last-child{border-bottom:0}
.nx-rg li::before{content:"";position:absolute;left:4px;top:12px;width:12px;height:12px;box-sizing:border-box}
.nx-rg .rs li::before{background:#C42B1C;border:2px solid #101316}
.nx-rg .rn li::before{left:3px;top:11px;width:14px;height:14px;border-radius:50%;border:2.5px solid #C42B1C;background:linear-gradient(45deg,transparent 43%,#C42B1C 43% 57%,transparent 57%)}
.nx-also{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:3px solid #101316;background:#E7E8E0}
.nx-also li{display:grid;grid-template-columns:30px minmax(0,1fr);gap:12px;align-items:center;padding:13px 18px;font:600 13.5px/1.4 "Public Sans",system-ui,sans-serif}
.nx-also li+li{border-left:1px dashed #101316}
.nx-also svg{width:30px;height:30px;display:block}
@media (max-width:980px){.nx-bed{grid-template-columns:minmax(0,1fr)}.nx-moon{left:auto;right:30px}}
@media (max-width:860px){.nx-rg,.nx-also{grid-template-columns:minmax(0,1fr)}.nx-rg section+section{border-left:0;border-top:2px dashed #101316}.nx-also li+li{border-left:0;border-top:1px dashed #101316}}
@media (max-width:560px){.nx{padding:22px 14px 26px;gap:24px}.nx-parts{grid-template-columns:minmax(0,1fr)}.nx-goal{font-size:13px;padding:10px 12px 11px}.nx-goal i{margin-right:8px}.nx-bed h3{font-size:32px}.nx-rep{box-shadow:5px 5px 0 rgba(16,19,22,.5)}.nx-rep header{padding:16px 14px 12px}.nx-jobs li{padding-left:14px;padding-right:14px}
 .nx-call{margin:16px 14px 0;padding:12px 12px 14px}.nx-next{padding:12px 14px 14px}.nx-rh{padding:13px 30px 10px}.nx-rh b{font-size:24px}.nx-rg section{padding:18px 16px 14px}.nx-also li{padding:12px 16px}}
/* nothing is lost: one session hands the next four things */
/* Nothing is lost: the site in cutaway, and the notice for the part you pick */
.memmap{display:grid;grid-template-columns:minmax(0,1fr);border:3px solid var(--ink);background:var(--panel)}
.memmap{--sky:#E6EDF0;--soil:#B9A58A;--grit:#9C8869;--ground:#5F6B4F;--tg:#101316;--wr:#8A5A00;--rd:#1F5FA8;--wl:#E3A300;--wre:#432B00;--rde:#0B2F5E;--rl:#1F5FA8}
:root[data-theme="dark"] .memmap{--sky:#1B2733;--soil:#4A3E31;--grit:#5C4E3E;--ground:#3D4A35;--tg:#E7EAE5;--wr:#FBB401;--rd:#7DB8F5;--wl:#FBB401;--wre:#FBB401;--rde:#7DB8F5;--rl:#5AA0F0}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .memmap{--sky:#1B2733;--soil:#4A3E31;--grit:#5C4E3E;--ground:#3D4A35;--tg:#E7EAE5;--wr:#FBB401;--rd:#7DB8F5;--wl:#FBB401;--wre:#FBB401;--rde:#7DB8F5;--rl:#5AA0F0}}
.cutw{border-bottom:3px solid var(--ink);display:flex;flex-direction:column;min-width:0;position:relative}
.taphint{position:absolute;top:12px;left:50%;transform:translateX(-50%);z-index:4;display:none;align-items:center;gap:8px;margin:0;padding:8px 12px;background:#FBB401;color:#101316;border:2px solid #101316;box-shadow:3px 3px 0 #101316;font:700 11px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;pointer-events:none;animation:taphint 2.4s ease-in-out infinite}
.taphint svg{width:18px;height:18px;flex:none}
.memmap.js .taphint{display:flex}.memmap.js:has(.cut.picked) .taphint,.memmap.js:has(.cut.touring) .taphint{display:none}
@keyframes taphint{0%,100%{transform:translateX(-50%)}50%{transform:translate(-50%,3px)}}
@media (prefers-reduced-motion:reduce){.taphint{animation:none}}
.taphint .thm{display:none}
@media (max-width:640px){.taphint{position:static;transform:none;order:-1;justify-content:center;font-size:10.5px;padding:8px 10px;border-width:0 0 2px;box-shadow:none;animation:none}.taphint .thd{display:none}.taphint .thm{display:inline}}
.cutsc{overflow-x:auto}
.cut{display:block;width:100%;height:auto}
@media (max-width:720px){.cut{min-width:740px}}
.cut .c-sky{fill:var(--sky)}.cut .c-soil{fill:var(--soil)}.cut .c-grit{fill:var(--grit)}.cut .c-ground{fill:var(--ground)}
.cut .c-band{stroke:var(--tg);stroke-width:1;stroke-dasharray:2 6;opacity:.35}
.cut .b-ses,.memmap .b-ses{fill:#5AA0F0;background:#5AA0F0}.cut .b-job,.memmap .b-job{fill:#FBB401;background:#FBB401}.cut .b-perm,.memmap .b-perm{fill:#9AA29C;background:#9AA29C}
.cut .rt{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;fill:#101316}
.cut .c-done{fill:#5A646B;stroke:#101316;stroke-width:2.5}.cut .c-now{fill:#2A3A52;stroke:#101316;stroke-width:2.5}.cut .c-win{fill:#FBB401}
.cut .c-next{fill:none;stroke:var(--tg);stroke-width:2.2;stroke-dasharray:7 5;opacity:.7}
.cut .c-paper{fill:#F4F4EF;stroke:#101316;stroke-width:2}.cut .c-lines{fill:none;stroke:#101316;stroke-width:1.6}.cut .c-dash{fill:#C9CFC7}
.cut .c-post{stroke:#101316;stroke-width:5}.cut .c-cabin{fill:#1F5FA8;stroke:#101316;stroke-width:2.5}
.cut .c-drawer{fill:#8C949A;stroke:#101316;stroke-width:2}
.cut .c-side{fill:#3A444B;stroke:#101316;stroke-width:2;stroke-linejoin:round}.cut .c-cabside{fill:#16406F;stroke:#101316;stroke-width:2;stroke-linejoin:round}.cut .c-roof{fill:#2B3137;stroke:#101316;stroke-width:2;stroke-linejoin:round}.cut .c-conside{fill:#7C847E;stroke:#101316;stroke-width:2}.cut .c-vside{fill:#1C2024;stroke:#101316;stroke-width:2}
.cut .tg-tool{font-size:9.5px;fill:#fff;letter-spacing:.04em}.cut .tool .hit{stroke-dasharray:4 3}
.cut .c-glow,.cut .c-winglow{opacity:0}.cut .c-winglow{fill:#FFD28A}
:root[data-theme="dark"] .cut .c-glow{opacity:1}:root[data-theme="dark"] .cut .c-winglow{opacity:.9}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .cut .c-glow{opacity:1}:root:not([data-theme="light"]) .cut .c-winglow{opacity:.9}}
:root[data-theme="dark"] .cut .c-win{filter:drop-shadow(0 0 3px #FBB401)}
.memmap .b-tool{background:#F4F4EF;border:1.5px solid #101316}.cut .c-vault{fill:#2B3137;stroke:#101316;stroke-width:2.5}.cut .c-box{fill:#C8A46A;stroke:#101316;stroke-width:1.8}
.cut .tg{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;fill:var(--tg)}
.cut .tg-files{font-size:9.5px;letter-spacing:.06em}.cut .tg-now{fill:#FBB401}.cut .tg-next{fill:var(--tg);opacity:.75}.cut .tg-plate{fill:#101316;font-size:10px}.cut .tg-dk{fill:#101316;font-size:12px}.cut .tg-key{fill:#fff}
.cut .lt{font:600 11px/1 "Martian Mono",ui-monospace,monospace;fill:var(--tg);opacity:.85}.cut .lt-w{fill:var(--wr);opacity:1}.cut .lt-r{fill:var(--rd);opacity:1}.cut .lt-s{font-size:10px}
/* on the earth band the light theme needs darker ink than on the sky */
.cut .lt-w.lt-e{fill:var(--wre)}.cut .lt-r.lt-e{fill:var(--rde)}
.cut .lk{fill:none;stroke-width:2.4;transition:opacity .2s}
.cut .lk.w{stroke:var(--wl);opacity:.85}.cut .lk.r{stroke:var(--rl);stroke-dasharray:6 5;opacity:.8}.cut #mr path{stroke:var(--rl)}
.cut.picked .lk[id]:not(.hot){opacity:.2}.cut .lk.hot{opacity:1;stroke-width:3.6}
.cut .pin circle{fill:#F4F4EF;stroke:#101316;stroke-width:2}.cut .pin text{font:700 11px/1 "Martian Mono",ui-monospace,monospace;fill:#101316}
.cut .nd{cursor:pointer;outline:none}.cut .nd .hit{fill:transparent;stroke:transparent;stroke-width:3;stroke-dasharray:6 4}
.cut .nd:hover .hit,.cut .nd:focus-visible .hit{stroke:var(--tg)}.cut .nd.on .hit{stroke:#FBB401}
.cut:not(.picked) .nd .hit{stroke:var(--tg);animation:ndhint 2.6s ease-in-out infinite}
@keyframes ndhint{0%,100%{stroke-opacity:.2}50%{stroke-opacity:.9}}
@media (prefers-reduced-motion:reduce){.cut:not(.picked) .nd .hit{animation:none;stroke-opacity:.6}}.cut .nd.on .pin circle{fill:#101316;stroke:#F4F4EF}.cut .nd.on .pin text{fill:#F4F4EF}
/* keyboard focus: a solid outline, so it stands apart from the dashed ones that pulse before anything is picked */
.cut .nd:focus-visible .hit{stroke:var(--tg);stroke-opacity:1;stroke-dasharray:none;stroke-width:3.5;animation:none}.cut .nd.on:focus-visible .hit{stroke:#FBB401}
.cut.touring .amb{display:none}
.cutw .hint{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:10px 14px;border-top:1px solid var(--line);font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.memmap button{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;padding:9px 12px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);cursor:pointer}
.memmap button:hover,.memmap button:focus-visible{background:var(--hivis);color:#101316;border-color:#101316}
.memmap [data-tour]{background:#101316;color:#FBB401;border-color:#101316}
.memmap [data-tour][aria-pressed="true"]{background:var(--hivis);color:#101316}
.cutw .hint .h1,.memmap:has(.cut.picked:not(.touring)) .hint .h0{display:none}.memmap:has(.cut.picked:not(.touring)) .hint .h1{display:inline}
.memmap:not(.js) .hint,.memmap:not(.js) .mnav{display:none}
.mems{padding:20px 24px 22px;display:flex;flex-direction:column;gap:16px}
.mem:not(.tour){display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:4px 32px}.mem:not(.tour)>.mh{grid-column:1/-1}.mem:not(.tour)>dl{grid-column:2;grid-row:2/span 3;align-self:start}
.mem[hidden]{display:none!important}
/* the ten plain cards share one cell, so the box keeps one size as you step through them; the two with
   a diagram (the Logbook and the card press) take their own height. The buttons sit on top and never move */
.memmap.js .mstack{display:grid}.memmap.js .mstack>.mem{grid-area:1/1;min-width:0}
.memmap.js .mstack>.mem:not(.tour)[hidden]{display:grid!important;visibility:hidden}
.mx{grid-column:1/-1}.memmap.js .mx .mxb{display:none}.memmap:not(.js) .mdiag{display:none}
.mdiag{margin-top:14px;justify-self:start}
.mdlg{width:min(1060px,94vw);max-height:90vh;padding:0;border:3px solid var(--ink);background:var(--panel);color:var(--ink);box-shadow:8px 8px 0 rgba(0,0,0,.3)}
.mdlg::backdrop{background:rgba(16,19,22,.62)}
.mdlg .mdh{position:sticky;top:0;z-index:1;display:flex;justify-content:space-between;align-items:center;gap:12px;background:#101316;color:#FBB401;padding:10px 14px;font:700 12px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase}
.mdlg .mdh button{font:inherit;letter-spacing:inherit;text-transform:inherit;color:#101316;background:#FBB401;border:2px solid #FBB401;padding:7px 10px;cursor:pointer}
.mdlg .mdb{padding:18px 20px 22px}.mdlg .mdb>*{margin-top:0}.mdlg .press{margin:0;padding:0;border-top:0}
.memmap.js .mstack>.mem:not(.tour){align-content:start}
.memmap.js .mems>.mnav{order:-1}
.memmap.js .mems:has(.tour:not([hidden]))>.mnav [data-go]{display:none}
/* wide screens: the card floats over the drawing beside the part you picked, so both are in view */
.marrow{display:none}
@media (min-width:1200px){
 .memmap.js{position:relative}
 .memmap.js .mems{position:absolute;z-index:6;left:0;top:0;width:410px;gap:10px;padding:12px 16px 14px;background:var(--panel);border:3px solid var(--ink);box-shadow:6px 7px 0 rgba(0,0,0,.3);overflow-y:auto;transition:left .32s cubic-bezier(.3,.7,.3,1),top .32s cubic-bezier(.3,.7,.3,1),opacity .2s}
 .memmap.js .mems .mem:not(.tour){grid-template-columns:minmax(0,1fr);gap:2px}.memmap.js .mems .mem:not(.tour)>dl{grid-column:1;grid-row:auto}
 .memmap.js .mems .mem h3{font-size:24px;margin:10px 0 6px}.memmap.js .mems .mem p{font-size:13.5px;line-height:1.5;margin-bottom:6px}.memmap.js .mems .mem dl{font-size:12.5px;line-height:1.4;margin-top:8px}.memmap.js .mems .mdiag{margin-top:8px}
 .memmap.js .mems .mnav button{padding:7px 10px}
 .memmap.js .marrow{display:block;position:absolute;z-index:7;width:0;height:0;border:11px solid transparent;pointer-events:none;transition:left .32s cubic-bezier(.3,.7,.3,1),top .32s cubic-bezier(.3,.7,.3,1),opacity .2s}
 .memmap.js .marrow.r{border-right-color:var(--ink)}.memmap.js .marrow.l{border-left-color:var(--ink)}
 .memmap.js.shut .mems,.memmap.js.shut .marrow{opacity:0;pointer-events:none;visibility:hidden}
 .memmap.js .mshut{margin-left:auto}
 .memmap.js .mnav{gap:8px}
 /* the tour's card takes its own height, so it hides as little of the drawing as it can */
 .memmap.js .mstack:has(>.tour:not([hidden]))>.mem:not(.tour)[hidden]{display:none!important}
}
.memmap .mshut{display:none}@media (min-width:1200px){.memmap.js .mshut{display:inline-block}}
.mem .mh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 12px}
.mem .chip{color:#101316;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;padding:7px 9px}
.mem .mn,.mem .tn{font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;color:var(--ink-3)}
.mem h3{margin:14px 0 8px;font:800 30px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.mem>code{display:inline-block;justify-self:start;font-size:11.5px;margin-bottom:10px}
.mem p{margin:0 0 12px;font-size:15px;color:var(--ink)}
.mem dl{margin:14px 0 0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:0;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink)}
.mem dt{display:flex;align-items:center;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;padding:7px 9px}
.mem dd{margin:0;padding:7px 10px;font-size:14px;color:var(--ink);background:var(--panel)}
.mem dd code{white-space:nowrap}.mem dt:first-of-type{border-bottom:1px solid #3A4046}.mem dd:first-of-type{border-bottom:2px solid var(--ink)}
.mnav{display:flex;gap:10px;justify-content:space-between;margin-top:auto}
.tour .mnav{justify-content:flex-end;margin-top:6px}
.tour h3,.mem.tl h3{text-transform:none;letter-spacing:.01em}
.cut .tg-slot{font-size:8.5px;fill:#101316;letter-spacing:.14em}
.cut .c-press{fill:#6F787C;stroke:#101316;stroke-width:2}.cut .c-pressrod{stroke:#101316;stroke-width:3}
.press{grid-column:1/-1;list-style:none;margin:16px 0 0;padding:16px 0 0;border-top:1px dashed var(--line);display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:14px;counter-reset:none}
.press li{position:relative;border:2px solid var(--ink);background:var(--panel);padding:12px 12px 14px;display:flex;flex-direction:column;gap:6px}
.press li+li::before{content:"";position:absolute;left:-14px;top:22px;width:14px;height:2px;background:var(--ink)}
.press .pn{align-self:flex-start;font:800 15px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;background:#FBB401;color:#101316;padding:3px 6px 2px}
.press li:last-child .pn{background:#3FAE6A}
.press b{font:800 18px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.press .pt{font-size:12.5px;line-height:1.45;color:var(--ink-2)}
@media (max-width:1100px){.press{grid-template-columns:repeat(3,minmax(0,1fr))}.press li:nth-child(4)::before{display:none}}
@media (max-width:640px){.press{grid-template-columns:minmax(0,1fr)}.press li+li::before{left:22px;top:-14px;width:2px;height:14px}.press li:nth-child(4)::before{display:block}}
.lgraph{grid-column:1/-1;margin:16px 0 0;padding-top:14px;border-top:1px dashed var(--line);color:var(--ink-2)}
.lgraph .lgh{display:flex;flex-wrap:wrap;gap:6px 26px;margin-bottom:10px;font-size:13.5px}
.lgraph .lgh code,.lgraph figcaption code{font-size:12px}
.lgraph svg{display:block;width:100%;height:auto}
.lgraph .gcl{fill:none;stroke:var(--ink-3);stroke-width:1.4;stroke-dasharray:5 5}
.lgraph .gcn{font:600 11px/1 "Martian Mono",ui-monospace,monospace;fill:var(--ink-3);letter-spacing:.06em}
.lgraph .gc rect{fill:#F4F4EF;stroke:#101316;stroke-width:2}.lgraph .gnew>rect:first-child{fill:#FBB401}
.lgraph .gweak rect{fill:#DCDCD5;stroke:#7C8387;stroke-dasharray:5 4}.lgraph .gweak .gid,.lgraph .gweak .gk,.lgraph .gweak .gn{fill:#3A4044}
.lgraph .gid{font:700 15px/1 "Martian Mono",ui-monospace,monospace;fill:#101316}
.lgraph .gk,.lgraph .gn{font:600 10px/1 "Martian Mono",ui-monospace,monospace;fill:#454C50;letter-spacing:.08em}
.lgraph .gtag{fill:#101316}.lgraph .gtagt{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;fill:#FBB401;letter-spacing:.12em}
.lgraph .gweakt{font:700 10px/1 "Martian Mono",ui-monospace,monospace;fill:var(--ink-2);letter-spacing:.08em;text-transform:uppercase}
.lgraph .ge{fill:none;stroke:currentColor;stroke-width:2.2}.lgraph .ge.g-dash{stroke-dasharray:6 5}
.lgraph .ge.g-new{stroke:#B07A00}.lgraph .ge.g-bad{stroke:#C42B1C}
.lgraph .gl{font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;fill:currentColor;letter-spacing:.03em;paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}
.lgraph .gl.g-new{fill:var(--brand)}.lgraph .gl.g-bad{fill:#C42B1C}
:root[data-theme="dark"] .lgraph .gl.g-bad{fill:#FF7A6E}:root[data-theme="dark"] .lgraph .ge.g-bad,:root[data-theme="dark"] .lgraph #gm-bad path{stroke:#FF7A6E}:root[data-theme="dark"] .lgraph .ge.g-new,:root[data-theme="dark"] .lgraph #gm-new path{stroke:#FBB401}:root[data-theme="dark"] .lgraph .gweak rect{fill:#3A4044;stroke:#8A938D}:root[data-theme="dark"] .lgraph .gweak .gid{fill:#E7EAE5}:root[data-theme="dark"] .lgraph .gweak .gk,:root[data-theme="dark"] .lgraph .gweak .gn{fill:#B4BBB6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .lgraph .gl.g-bad{fill:#FF7A6E}:root:not([data-theme="light"]) .lgraph .ge.g-bad,:root:not([data-theme="light"]) .lgraph #gm-bad path{stroke:#FF7A6E}:root:not([data-theme="light"]) .lgraph .ge.g-new,:root:not([data-theme="light"]) .lgraph #gm-new path{stroke:#FBB401}:root:not([data-theme="light"]) .lgraph .gweak rect{fill:#3A4044;stroke:#8A938D}:root:not([data-theme="light"]) .lgraph .gweak .gid{fill:#E7EAE5}:root:not([data-theme="light"]) .lgraph .gweak .gk,:root:not([data-theme="light"]) .lgraph .gweak .gn{fill:#B4BBB6}}
.lgraph figcaption{margin-top:8px;font-size:13.5px;line-height:1.5}
@media (max-width:900px){.mem:not(.tour){grid-template-columns:minmax(0,1fr)}.mem:not(.tour)>dl{grid-column:1;grid-row:auto}}
.chain{display:grid;grid-template-columns:120px minmax(0,1fr) 120px;gap:14px;align-items:stretch}
.sess{display:flex;align-items:center;justify-content:center;text-align:center;border:2px solid var(--ink);background:var(--panel);font:800 20px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;padding:10px}
.sess.next{background:var(--hivis);color:#101316;border-color:#101316}
.carry{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;position:relative}
.carry li{background:var(--panel);border:1px solid var(--line);padding:14px 14px 16px;display:flex;flex-direction:column;gap:6px}
.carry b{font:800 20px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.carry code{align-self:flex-start;font-size:11px}
.carry p{margin:0;font-size:13.5px;color:var(--ink-2)}
/* the route: the plan runs once per project, then every job runs as a loop, once per ticket */
/* 02 the order, in short: plan once per head, then one job per ticket, then the topping out */
#route>.lede a{color:var(--ink);text-decoration-color:var(--brand);text-underline-offset:3px}#route>.lede b{color:var(--ink)}
.ord{margin-top:24px;border:3px solid var(--ink);background:var(--panel);container-type:inline-size}
.ordz{padding:22px 24px 26px;border-top:3px solid var(--ink)}.ordz:first-child{border-top:0}
.ordh{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px;margin:0 0 20px}
.ordh b{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;background:#101316;color:#FBB401;padding:7px 9px;border:1px solid #101316}
.ordh span{flex:1 1 20ch;font:800 clamp(20px,2.1vw,27px)/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;color:var(--ink)}
.ord a{color:inherit;text-decoration-color:var(--brand);text-underline-offset:3px}
.ord h3 a,.ordlt b a{text-decoration:none}.ord h3 a:hover,.ordlt b a:hover,.ord h3 a:focus-visible,.ordlt b a:focus-visible{text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:3px}
.ordi{width:34px;height:34px;padding:3px;background:#F4F4EF;border:2px solid #101316;flex:none}
.ordno{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.ordct{display:flex;align-items:center;gap:8px}
.ordwho{display:flex;flex-wrap:wrap;gap:6px 12px}
.ordw{display:inline-flex;align-items:center;gap:6px;font:600 9.5px/1.25 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.ordw svg{width:21px;height:14.5px;flex:none}.ordw svg+svg{margin-left:-11px}.ordw i{font-style:normal}
.ordplan{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:28px}
.ordc{position:relative;display:flex;flex-direction:column;min-width:0;background:var(--ground);border:2px solid var(--ink);box-shadow:5px 5px 0 var(--ink)}
.ordc .ordct{padding:12px 12px 0}
.ordsk{margin-left:auto;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.02em}
.ordc h3{margin:14px 12px 0;font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.ordc p{margin:8px 12px 0;font-size:14px;line-height:1.5;color:var(--ink-2)}
.ordc .ordwho{margin:auto 12px 0;padding:12px 0 14px}
.ordo{display:flex;align-items:stretch;border-top:2px solid var(--ink);background:#FBB401;color:#101316}
.ordo i{flex:none;display:flex;align-items:center;padding:0 8px;background:#101316;color:#FBB401;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.14em;text-transform:uppercase}
.ordo span{padding:8px 10px 9px;min-width:0}
.ordo b{display:block;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
.ordo small{display:block;margin-top:3px;font-size:12px;line-height:1.3;color:#2A2410}
.ordc:not(:last-child)::after{content:"";position:absolute;right:-27px;bottom:14px;width:19px;height:16px;background:var(--ink);clip-path:polygon(0 34%,52% 34%,52% 0,100% 50%,52% 100%,52% 66%,0 66%)}
.ordb{display:flex;flex-wrap:wrap;align-items:center;gap:12px 18px;padding:14px 24px;border-top:3px solid var(--ink);background-color:var(--panel-2);background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:24px 24px}
.ordbl{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink);border:2px solid var(--ink);background:var(--ground);padding:6px 8px}
.ordtk{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px}
.ordtk li{display:flex;align-items:center;gap:7px;padding:5px 9px 5px 8px;border:2px solid var(--ink);background:var(--ground);color:var(--ink)}
.ordtk b{font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.03em;text-transform:uppercase}
.ordtk span{font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.ordtk .done span::before{content:"\2713\00a0";color:var(--run);font-weight:700}
.ordtk .now{background:#FBB401;color:#101316;border-color:#101316;box-shadow:3px 3px 0 var(--ink)}.ordtk .now span{color:#101316}
.ordtk .todo{border-style:dashed;background:none}
.ordtk .head{background:var(--ink);color:var(--ground);border-color:var(--ink)}.ordtk .head span{color:var(--ground);opacity:.8}
.ordbn{flex:1 1 26ch;font-size:13.5px;color:var(--ink-2)}
.ordopts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 34px}
.ordopt{display:grid;grid-template-columns:minmax(0,1fr);align-content:start}.ordopt p{grid-area:2/1;margin:10px 0 0;font-size:14px;line-height:1.5;color:var(--ink-2);max-width:58ch}
.ordopt code{font-size:12px;white-space:nowrap}
.ordopt p>i{display:inline-block;width:9px;height:9px;margin:0 10px 1px 3px;transform:rotate(45deg);background:#FBB401;border:2px solid #101316}
.ordopt p.ordlv>i{background:var(--ground);border-color:var(--brand)}
.ordsw{display:flex;flex-wrap:wrap;align-items:center}
.ordsw>span{margin-right:10px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.ordsw button{position:relative;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;padding:10px 12px 9px;min-height:36px;border:2px solid var(--ink);background:var(--ground);color:var(--ink);cursor:pointer}
.ordsw button+button{margin-left:-2px}
.ordsw button:hover{background:var(--panel-2)}
.ordsw button[aria-pressed="true"]{background:#FBB401;color:#101316;border-color:#101316;z-index:1}
.ordsw button:focus-visible{outline:3px solid var(--focus);outline-offset:2px;z-index:2}
#ord[data-crew="mb"] .ordfb,#ord:not([data-crew="mb"]) .ordmb,#ord[data-yes="lv"] .ordup,#ord:not([data-yes="lv"]) .ordlv{display:none}
#ord[data-crew="mb"] .ordopt p.ordfb,#ord:not([data-crew="mb"]) .ordopt p.ordmb,#ord[data-yes="lv"] .ordopt p.ordup,#ord:not([data-yes="lv"]) .ordopt p.ordlv{display:block;visibility:hidden}
#ord:not(.js) .ordsw button[aria-pressed="false"]{display:none}
.ordloop{position:relative;margin-top:30px;padding:0 0 34px;background-image:linear-gradient(var(--line-2) 1px,transparent 1px),linear-gradient(90deg,var(--line-2) 1px,transparent 1px);background-size:24px 24px}
.ordloop::before{content:"";position:absolute;left:0;right:0;top:0;bottom:12px;border:3px solid var(--ink);border-top:0;pointer-events:none}
.ordl{list-style:none;margin:0;padding:0 0 0 26px;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border-top:3px solid var(--ink)}
.ordl li{position:relative;display:flex;flex-direction:column;align-items:flex-start;min-width:0;padding:0 12px 0 0}
.ordmk{margin-top:-9px;width:15px;height:15px;background:var(--hivis);border:2px solid #101316}
.ordl .ordct{margin-top:12px}
.ordlt{display:flex;flex-direction:column;align-items:flex-start;min-width:0;flex:1;align-self:stretch}
.ordlt b{margin-top:10px;font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.ordlt p{margin:6px 0 0;font-size:12.5px;line-height:1.45;color:var(--ink-2)}
.ordlt .ordwho{margin-top:auto;padding-top:10px}
.ordy{position:relative;align-self:stretch;display:flex;align-items:center;gap:8px;height:30px;margin:10px -12px 8px 0;padding-left:2px}
.ordy::before{content:"";position:absolute;left:0;right:0;top:50%;margin-top:-1.5px;border-top:3px solid #FBB401}
.ordl li:first-child .ordy::before{left:8px}.ordl li:last-child .ordy::before{right:auto;width:10px}
.ordy>i{position:relative;flex:none;width:11px;height:11px;transform:rotate(45deg);background:#FBB401;border:2px solid #101316}
.ordy em{position:relative;font:700 9px/1 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;color:var(--brand)}
.ordy .ordyg{display:none}
.ordy .ordgo{margin-left:2px;padding:5px 7px 4px;background:#FBB401;color:#101316;border:2px solid #101316;font-size:10.5px;text-transform:none;letter-spacing:0}
#ord[data-yes="lv"] .ordy::before{display:none}
#ord[data-yes="lv"] .ordy>i{background:var(--ground);border-color:var(--brand)}
.ordcv{position:absolute;width:15px;height:15px;color:var(--ink);pointer-events:none;overflow:visible}
.ordcv.cv-down{right:-6px;top:44%}.ordcv.cv-left{left:20%;bottom:6px}.ordcv.cv-up{left:-6px;top:44%}
.ordret{position:absolute;left:50%;bottom:2px;transform:translateX(-50%);background:var(--panel);padding:0 12px;white-space:nowrap;font:600 10.5px/1.6 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.ordtop{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:16px 26px;align-items:center}
.ordpt{display:block;padding:8px 12px 6px;background:#F4F4EF;border:2px solid #101316;box-shadow:4px 4px 0 var(--ink)}
.ordpic{display:block;width:116px;height:auto}
.ordtop p{margin:0;font-size:15px;line-height:1.55;color:var(--ink-2);max-width:60ch}
.ordnx{display:flex;flex-direction:column;align-items:flex-start;gap:8px;padding-left:22px;border-left:2px dashed var(--line)}
.ordnx>span{font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.ordnx ul{list-style:none;margin:0;padding:0;display:flex;gap:8px}
.ordnx li{width:38px;height:34px;display:flex;align-items:center;justify-content:center;border:2px dashed var(--ink);font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;color:var(--ink-2)}
.ordnx li.pick{border-style:solid;border-color:#101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 var(--ink)}
.ordnx small{font-size:13px;color:var(--ink-2);max-width:26ch}.ordnx small::before{content:"\21BA\00a0";color:var(--ink)}
.ordmore{display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px;margin:20px 0 0;font:600 11.5px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em}
.ordmore a{color:var(--ink)}
.ordmore .ordall{padding:10px 13px;border:2px solid var(--ink);background:var(--panel);box-shadow:4px 4px 0 var(--ink);text-decoration:none}
.ordmore .ordall:hover,.ordmore .ordall:focus-visible{background:#FBB401;color:#101316;border-color:#101316}
@container (max-width:900px){
 .ordplan{grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 28px}
 .ordc:nth-child(2n)::after{display:none}
 .ordsw>span{flex-basis:100%;margin:0 0 7px}
 .ordloop{padding:0;margin-top:22px;background:none}.ordloop::before,.ordcv{display:none}
 .ordl{grid-template-columns:minmax(0,1fr);padding:0;margin-left:8px;border-top:0;border-left:3px solid var(--ink)}
 .ordl li{display:grid;grid-template-columns:auto minmax(0,1fr) 112px;align-items:center;gap:4px 14px;padding:11px 0 12px 22px}
 .ordl li+li{border-top:1px solid var(--line)}
 .ordmk{position:absolute;left:-9px;top:50%;margin:-8px 0 0}
 .ordl .ordct{margin:0;flex-direction:column;align-items:center;gap:5px}
 .ordlt{display:grid;grid-template-columns:minmax(0,1fr) 150px;column-gap:14px;align-items:center}
 .ordlt b{grid-column:1;margin-top:0;font-size:22px}.ordlt p{grid-column:1;margin-top:4px;font-size:13.5px}.ordlt .ordwho{grid-column:2;grid-row:1/3;margin:0;padding:0}
 .ordy{align-self:center;height:auto;margin:0;padding:0}.ordy .ordgo,.ordy::before{display:none}.ordy .ordyg{display:inline;color:var(--ink-2)}#ord[data-yes="lv"] .ordy .ordyg{display:none}
 .ordret{position:static;transform:none;display:block;margin:12px 0 0 8px;padding:0;white-space:normal;background:none}
 .ordret::before{content:"\21BA\00a0"}
 .ordtop{grid-template-columns:auto minmax(0,1fr)}.ordnx{grid-column:1/-1;flex-direction:row;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:14px 0 0;border-left:0;border-top:2px dashed var(--line)}.ordnx small{max-width:none}
}
@container (max-width:700px){.ordopts{grid-template-columns:minmax(0,1fr)}}
@container (max-width:560px){
 .ordz{padding:18px 16px 22px}.ordb{padding:14px 16px}
 .ordplan{grid-template-columns:minmax(0,1fr);gap:26px}
 .ordc:not(:last-child)::after,.ordc:nth-child(2n):not(:last-child)::after{display:block;right:auto;left:22px;bottom:-25px;transform:rotate(90deg)}
 .ordl li{grid-template-columns:auto minmax(0,1fr);align-items:start;padding:10px 0 12px 16px}.ordmk{top:20px;margin:0}
 .ordlt{display:flex;align-items:flex-start}.ordlt .ordwho{padding-top:8px}.ordlt b{font-size:21px}
 .ordy{position:absolute;right:0;bottom:11px}.ordy.none{display:none}
 .ordtop{grid-template-columns:minmax(0,1fr)}.ordpt{justify-self:start}
}
#stepbar{margin:18px 0 0;border:2px solid var(--ink)}
.sbh{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px;padding:10px 14px;border-bottom:1px solid var(--line);font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.sbh button{font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;padding:9px 12px;border:2px solid #101316;background:#101316;color:#FBB401;cursor:pointer}
.sbh button[aria-pressed="true"]{background:var(--hivis);color:#101316}
.sbh .key{display:inline-flex;align-items:center;gap:6px}.sbh .key i{display:inline-block;width:11px;height:11px;background:var(--hivis);border:2px solid #101316}
.sbh .key .k-di{transform:rotate(45deg);margin-left:10px}
.sbh .tip{margin-left:auto}
.snote{display:grid;grid-template-columns:44px minmax(0,1fr);gap:14px;padding:16px 44px 14px 18px}
.snote[hidden]{display:none}
.snico{width:36px;height:36px;padding:4px;background:#F4F4EF;border:2px solid #101316}
.snote h3{margin:0 0 8px;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.snote p{margin:0 0 12px;font-size:14px;color:var(--ink)}
.snote dl{margin:0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 16px;border-top:1px dashed var(--line);padding-top:12px}
.snote dt{font:600 10px/1.7 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.snote dd{margin:0;font-size:13px;color:var(--ink-2)}
.mchips{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:14px;font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.mchip{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;padding:7px 9px;border:2px solid #101316;cursor:pointer;color:#101316}
.mchip.m-writes{background:#FBB401}.mchip.m-reads{background:#7DB8F5}
.mchip:hover,.mchip:focus-visible{outline:3px solid var(--ink);outline-offset:1px}
@media (max-width:720px){.snote{grid-template-columns:minmax(0,1fr)}.snico{width:40px;height:40px}.sbh .tip{margin-left:0}}
.who{display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap}
.who b{font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:4px 6px 3px;border:1.5px solid currentColor}
.r-foreman{color:var(--ink)}.r-builder{color:var(--run)}.r-inspectors{color:var(--inspect)}
.who b.r-you{background:var(--hivis);color:#101316;border-color:#101316}
.who em{flex-basis:100%;white-space:nowrap;font:600 9.5px/1.2 "Martian Mono",ui-monospace,monospace;font-style:normal;letter-spacing:.12em;text-transform:uppercase;color:var(--brand)}
/* six skills to start with: six calm rows, one focal point each (the step), yellow only on hover */
.klist{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}
.krow{display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr) 28px;gap:24px;align-items:center;padding:18px 12px 18px 0;border-bottom:1px solid var(--line);text-decoration:none;color:inherit}
.krow .st b{display:block;font:800 26px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.krow .st code{display:inline-block;margin-top:7px;background:none;padding:0;font:500 13px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.krow p{margin:0;font-size:15px;line-height:1.5}
.krow p+p{margin-top:4px;color:var(--ink-2);font-size:14px}
.krow p+p b{color:var(--ink);font-weight:600}
.krow i{font-style:normal;font:600 18px/1 "Public Sans",sans-serif;color:var(--ink-3);justify-self:end}
.krow:hover{background:var(--panel)}
.krow:hover i{color:#101316;background:var(--hivis);padding:4px 6px}
.krow:hover .st b{text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:3px;text-underline-offset:4px}
@media (max-width:720px){.krow{grid-template-columns:minmax(0,1fr) 24px;gap:8px 12px}.krow .st{grid-column:1/-1}.krow p{grid-column:1}}
/* the skeptic's queries, as a site inspection report */
/* the skeptic's queries: stickers on the site office door, the answer pinned on the notice beside it */
.office{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:0;border:3px solid var(--ink)}
.cabin{--steel:#C6D0D5;--steel-2:#D6DEE2;--door:#5D6B73;position:relative;min-height:520px;background:repeating-linear-gradient(90deg,var(--steel) 0 12px,var(--steel-2) 12px 24px);border-right:3px solid var(--ink);overflow:hidden}
:root[data-theme="dark"] .cabin{--steel:#344047;--steel-2:#3D4A52;--door:#1F272B}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .cabin{--steel:#344047;--steel-2:#3D4A52;--door:#1F272B}}
.cabin .roof{position:absolute;left:0;right:0;top:0;height:16px;background:#101316}
.cabin .skid{position:absolute;left:0;right:0;bottom:0;height:14px;background:repeating-linear-gradient(-45deg,var(--hivis) 0 10px,#101316 10px 20px)}
.plate-so{position:absolute;top:30px;left:50%;transform:translateX(-50%);background:#1F5FA8;color:#fff;border:2px solid #101316;font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.08em;padding:6px 14px}
.door{position:absolute;left:50%;transform:translateX(-50%);bottom:14px;width:34%;height:76%;max-height:450px;background:var(--door);border:3px solid #101316;border-bottom:0}
.door{box-shadow:0 0 0 7px #2A3238,0 0 0 9px #101316;background-image:linear-gradient(90deg,rgba(255,255,255,.06),transparent 30%,rgba(0,0,0,.12))}
.door .win{position:absolute;left:22%;right:22%;top:9%;height:20%;background:linear-gradient(125deg,rgba(255,255,255,.45) 0 18%,transparent 18% 30%,rgba(255,255,255,.25) 30% 36%,transparent 36%),repeating-linear-gradient(180deg,#B9CCD6 0 7px,#8EA6B3 7px 9px);border:3px solid #101316}
.door .hinge{position:absolute;left:-4px;width:7px;height:22px;background:#2A3238;border:2px solid #101316}.door .h1{top:12%}.door .h2{top:70%}
.door .handle{position:absolute;right:8%;top:50%;width:20px;height:7px;background:#FBB401;border:2px solid #101316;border-radius:2px}
.door .handle::after{content:"";position:absolute;right:2px;top:9px;width:8px;height:12px;background:#C9CFD2;border:2px solid #101316}
.door .lamp{position:absolute;left:50%;top:-34px;transform:translateX(-50%);width:44px;height:16px;background:#FFE58A;border:3px solid #101316;border-radius:4px 4px 10px 10px;box-shadow:0 10px 26px 8px rgba(255,214,90,.35)}
.door .rule{position:absolute;left:10%;right:10%;bottom:19%;display:flex;align-items:center;gap:6px;background:#F4F4EF;color:#101316;border:2px solid #101316;font:700 8px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.05em;text-transform:uppercase;text-align:left;padding:5px 6px}
.door .rule svg{flex:none;width:24px;height:24px}
.door .kick{position:absolute;left:0;right:0;bottom:0;height:13%;border-top:3px solid #101316;background:repeating-linear-gradient(45deg,#9AA4A8 0 3px,#B7C0C4 3px 7px),#AAB3B7;background-blend-mode:multiply}
.cabin .step{position:absolute;left:50%;transform:translateX(-50%);bottom:14px;width:40%;height:9px;background:#6F787C;border:3px solid #101316;z-index:1}
@media (max-width:900px){.cabin .step{display:none}}
.stks{position:absolute;inset:70px 0 30px 0}
.stk{position:absolute;max-width:128px;transition:opacity .2s;border:2px solid #101316;padding:8px 10px 9px;font:800 14.5px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;text-align:left;cursor:pointer;box-shadow:3px 3px 0 rgba(0,0,0,.28),0 0 0 3px transparent,0 0 0 7px transparent;color:#101316}
.stk b{display:block;font:600 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;margin-bottom:5px;opacity:.7}
.stk[aria-pressed="true"]{box-shadow:3px 3px 0 rgba(0,0,0,.28),0 0 0 3px #101316,0 0 0 7px #F4F4EF}
.stk:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
.stk{max-width:124px}
.st-yel{background:#FBB401;top:0;left:3%;transform:rotate(-6deg)}
.st-red{background:#E0442F;color:#fff;top:-3%;right:3%;transform:rotate(5deg);border-radius:50%;width:112px;height:112px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:14px}
.st-wht{background:#F4F4EF;top:25%;left:4%;transform:rotate(-2deg)}
.st-tape{background:#E6D9AE;top:50%;left:2%;transform:rotate(3deg);border-left:0;border-right:0;clip-path:polygon(0 0,100% 0,96% 18%,100% 36%,95% 54%,100% 72%,96% 88%,100% 100%,0 100%,4% 82%,0 64%,5% 46%,0 28%,4% 12%);padding-left:16px;padding-right:16px}
.st-haz{background:#FBB401;top:76%;left:5%;transform:rotate(4deg);border-left:10px solid #101316}
.st-oct{background:#101316;top:27%;right:3%;transform:rotate(-3deg);width:112px;height:112px;border:0;clip-path:polygon(29% 0,71% 0,100% 29%,100% 71%,71% 100%,29% 100%,0 71%,0 29%);isolation:isolate;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:4px 14px 24px;box-shadow:none}
.st-oct::before{content:"";position:absolute;inset:3px;z-index:-1;background:#F07A1A;clip-path:polygon(29% 0,71% 0,100% 29%,100% 71%,71% 100%,29% 100%,0 71%,0 29%)}
.st-blu{background:#2462B0;color:#fff;top:55%;right:3%;transform:rotate(2deg)}
.st-grn{background:#3FAE6A;top:78%;right:5%;transform:rotate(-4deg)}
.st-note{background:#FFF08A;top:40%;left:50%;transform:translateX(-50%) rotate(-3deg);border-color:#C9B84A;box-shadow:3px 4px 0 rgba(0,0,0,.22);clip-path:polygon(0 0,100% 0,100% 80%,84% 100%,0 100%)}
.st-oct[aria-pressed="true"],.st-tape[aria-pressed="true"],.st-note[aria-pressed="true"]{filter:drop-shadow(3px 3px 0 #101316)}
.stk.seen::after{content:"Answered";position:absolute;right:-6px;bottom:-9px;transform:rotate(-8deg);background:#101316;color:#F4F4EF;font:700 8px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;padding:3px 5px}
.st-oct.seen::after,.st-tape.seen::after,.st-note.seen::after,.st-red.seen::after{right:auto;left:50%;bottom:4px;transform:translateX(-50%) rotate(-8deg)}
.st-red.seen::after{bottom:-10px}.st-oct.seen::after{bottom:13px;transform:translateX(-50%) rotate(-3deg);font-size:7.5px;padding:3px 4px}
.st-tape,.st-note{padding-bottom:26px}
@media (min-width:1041px) and (max-width:1280px){.door .rule{left:5%;right:5%;gap:4px;padding:4px;font-size:7px}.door .rule svg{width:18px;height:18px}.office{grid-template-columns:minmax(0,1.12fr) minmax(0,1fr)}.answers{padding:18px 18px}.ans h3{font-size:27px;margin:14px 0 10px}.ans .lead{font-size:17.5px;margin-bottom:14px}.ans p.pr{flex-direction:column}.ans p.pr span{padding:6px 10px}.ans p.pr b{font-size:14.5px}.stk{max-width:106px;font-size:13px;padding:6px 8px 7px}.stk b{margin-bottom:3px}
 .st-red{width:96px;height:96px;padding:10px}.st-oct{width:100px;height:100px;padding:4px 11px 22px}.st-oct.seen::after{bottom:11px}.st-tape,.st-note{padding-bottom:22px}.door{width:30%}}
.stk:hover:not([aria-pressed="true"]){filter:brightness(1.06)}
.ans:not([hidden]){animation:ans-in .28s ease-out}
@keyframes ans-in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.ans:not([hidden]){animation:none}}
.ans .lead{font-weight:700;font-size:19.5px;line-height:1.35;margin-bottom:18px;padding:2px 0 2px 14px;border-left:6px solid #FBB401}
.ans p.pr,.query p.pr{display:flex;align-items:stretch;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink);max-width:none}
.ans p.pr span,.query p.pr span{flex:none;display:flex;align-items:center;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;padding:0 10px}
.ans p.pr b,.query p.pr b{font-weight:400;font-size:15px;line-height:1.5;padding:10px 13px;background:var(--panel)}
.answers{position:relative}
.anext::after{content:"Answered";margin-left:auto;transform:rotate(-7deg);font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#C8382A;border:4px double #C8382A;padding:4px 8px;opacity:.6;pointer-events:none}
:root[data-theme="dark"] .anext::after{color:#F0604A;border-color:#F0604A;opacity:.75}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .anext::after{color:#F0604A;border-color:#F0604A;opacity:.75}}
.anext{margin-top:auto;align-self:stretch;display:flex;gap:14px;align-items:center;font:600 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.anext{flex-wrap:wrap}.anext button{white-space:nowrap;font:inherit;letter-spacing:inherit;text-transform:inherit;color:#101316;background:#FBB401;border:2px solid #101316;padding:9px 12px;cursor:pointer;box-shadow:3px 3px 0 rgba(0,0,0,.25)}
.anext button:hover,.anext button:focus-visible{background:#FFC93A}
.anext button:focus-visible,.qall:focus-visible,.seeit:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.answers{background:var(--panel);padding:22px 24px;display:flex;flex-direction:column;gap:18px}
.ans .ah span{white-space:nowrap}.ans .ah{display:flex;gap:12px;justify-content:space-between;background:#101316;color:#FBB401;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:8px 10px}
.ans h3{margin:18px 0 12px;font:800 34px/1.02 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.ans p{margin:0;color:var(--ink);font-size:15px;max-width:62ch}
.ans p.ev,.ans p.go,.query .resp p.ev,.query .resp p.go{margin-top:12px;font:500 11.5px/1.6 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.ans p.go,.query .resp p.go{margin-top:5px}
.seeit{color:var(--ink);font-weight:700;text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:3px;white-space:nowrap}
.seeit:hover{background:var(--hivis);color:#101316}
/* without JS the door can't answer, and on a phone there is no room for it: the query log is the whole section, under a strip of cabin wall */
.office:not(.js){grid-template-columns:1fr;border-bottom:0}.office:not(.js) .cabin{border-right:0;min-height:0;height:92px}
.office:not(.js) .door,.office:not(.js) .stks,.office:not(.js) .answers,.office:not(.js) .step{display:none}.office:not(.js) .plate-so{top:34px}
@media (max-width:1040px){.office{grid-template-columns:1fr;border-bottom:0}.cabin{border-right:0;min-height:0;height:92px}
 .door,.stks,.answers,.cabin .step{display:none}.plate-so{top:34px}}
@media (min-width:1041px){.office.js+.qlog{display:none}}
.report{border:2px solid var(--ink);background:var(--panel)}
.report .rh{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 16px;padding:10px 16px;background:#101316;color:#FBB401;font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.qlog{border:3px solid var(--ink);border-top:0;background:var(--panel)}
.qh{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;background:#101316;color:#FBB401;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:9px 16px}
.qh .qn{color:#C9CFC7;letter-spacing:.06em;text-transform:none;font-weight:500;font-size:11.5px}
.qall{margin-left:auto;font:inherit;letter-spacing:inherit;text-transform:inherit;color:#101316;background:#FBB401;border:2px solid #FBB401;padding:5px 9px;cursor:pointer}
.qall:hover{background:#FFC93A}
.query{border-top:1px solid var(--line)}
.qh+.query{border-top:0}
.query summary{list-style:none;display:grid;grid-template-columns:38px minmax(0,290px) minmax(0,1fr) 26px;gap:14px;align-items:center;padding:9px 16px;cursor:pointer}
.query summary::-webkit-details-marker{display:none}
.query summary:hover{background:var(--panel-2)}
.query summary:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}
.query summary b{background:var(--c);color:var(--k);border:2px solid #101316;font:700 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-align:center;padding:6px 0;box-shadow:2px 2px 0 rgba(0,0,0,.28)}
.query .qq{font:800 18px/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.query .qa{font:600 15px/1.4 "Public Sans",system-ui,sans-serif;color:var(--ink)}
.query summary i{font-style:normal;width:26px;height:26px;display:flex;align-items:center;justify-content:center;border:2px solid var(--ink);font:700 15px/1 "Public Sans",sans-serif}
.query summary i::before{content:"+"}
.query[open] summary i{background:var(--hivis);border-color:#101316;color:#101316}
.query[open] summary i::before{content:"\2212"}
.query[open]{background:var(--panel-2)}
.query .resp{padding:4px 56px 18px calc(16px + 38px + 14px + 290px + 14px)}
.query .resp p{margin:0;max-width:66ch}
@media (max-width:1280px){.query summary{grid-template-columns:38px minmax(0,1fr) 26px;gap:3px 14px}.query summary b{grid-row:1/3;align-self:start;margin-top:2px}.query .qq{grid-column:2}.query .qa{grid-column:2;grid-row:2}
 .query summary i{grid-column:3;grid-row:1/3}.query .resp{padding:4px 56px 18px 68px}}
@media (max-width:560px){.query summary{padding:10px 12px;gap:3px 10px}.query .resp{padding:2px 12px 16px}.qh{padding:9px 12px}.query p.pr{flex-direction:column}.query p.pr span{padding:6px 10px}}
.steps{list-style:none;margin:0 0 18px;padding:0;display:grid;gap:20px;counter-reset:s}
.steps>li{display:grid;grid-template-columns:48px minmax(0,1fr);gap:14px;align-items:start;counter-increment:s}
.steps>li::before{content:counter(s,decimal-leading-zero);font:800 30px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand)}
.steps>li>div{min-width:0}
.steps h3{margin:2px 0 6px;font:700 16px/1.35 "Public Sans",sans-serif}
.steps p{margin:0 0 10px;color:var(--ink-2)}
/* requirements: my setup, what is not supported, and how to make it yours */
.req{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:22px;margin-bottom:18px}
.req h3{margin:0 0 12px;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.req h3 small{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;vertical-align:middle;margin-left:8px;padding:5px 7px;background:#3FAE6A;color:#101316}
.req h4{margin:18px 0 8px;font:700 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
/* my setup, as a schedule: five rows by role; each chip is keyed like the Try it rack (solid: needed, dashed: later, night blue: unattended) */
.mys{border:3px solid var(--ink);background:var(--panel);margin-bottom:20px;container-type:inline-size}
.mys-h{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 24px;padding:16px 20px;border-bottom:3px solid var(--ink)}
.mys-h h3{margin:0;font:800 28px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.mys-h h3 small{font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;vertical-align:middle;margin-left:8px;padding:5px 7px;background:#3FAE6A;color:#101316}
.mys-key{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 18px;font:600 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-2)}
.mys-key li{display:inline-flex;align-items:center;gap:7px}
.mys-key li::before{content:"";flex:none;width:18px;height:12px;border:2px solid var(--ink);background:var(--ground)}
.mys-key .need::before{box-shadow:2px 2px 0 var(--ink)}
.mys-key .later::before{border-style:dashed}
.mys-key .night::before{background:#14203A;border-color:#101316;box-shadow:2px 2px 0 #FBB401}
.mys-key .mine::before{background:linear-gradient(90deg,#FBB401 0 6px,var(--ink) 6px 8px,var(--ground) 8px)}
.mys-row{display:grid;grid-template-columns:minmax(0,1fr);border-top:2px solid var(--ink)}
.mys-h+.mys-row{border-top:0}
.mys-l{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 10px;align-content:start;padding:12px 14px;border-bottom:2px dashed var(--line);background:var(--panel-2)}
.mys-l>span{width:26px;height:26px;display:grid;place-items:center;background:#FBB401;color:#101316;border:2px solid #101316;font:800 17px/1 "Big Shoulders Display","Arial Narrow",sans-serif}
.mys-l h4{margin:0;align-self:center;font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase;color:var(--ink)}
.mys-l p{grid-column:2;margin:0;font-size:13px;line-height:1.45;color:var(--ink-2)}.mys-l p b{color:var(--ink)}
.mys-chips{list-style:none;margin:0;padding:14px 14px 16px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-content:center}
.mys-c{position:relative;display:grid;grid-template-columns:36px minmax(0,1fr);grid-template-rows:1fr auto auto 1fr;column-gap:10px;min-height:52px;padding:6px 10px 6px 6px;
 background:var(--ground);border:2px solid var(--ink);color:var(--ink)}
.mys-c .lg{grid-row:1/-1;align-self:center;width:36px;height:36px;display:grid;place-items:center;border:2px solid #101316;background:#fff}
.mys-c .lg svg{width:22px;height:22px}.mys-c .lg.mono svg path{fill:#101316}
.mys-c .lg.img{overflow:hidden}.mys-c .lg.img img{display:block;width:100%;height:100%}.mys-c .lg .pi{fill:#111}
.mys-c b{grid-row:2;font:800 17px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase}
.mys-c>span:not(.lg){grid-row:3;margin-top:3px;font:600 9px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.03em;text-transform:uppercase;color:var(--ink-3)}
.mys-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.mys-c.need{box-shadow:3px 3px 0 var(--ink)}
.mys-c.later{border-style:dashed}
.mys-c.night{background:#14203A;border-color:#101316;color:#F4F4EF;box-shadow:3px 3px 0 #FBB401}.mys-c.night>span:not(.lg){color:#B7C3DA}
.mys-c.mine{padding-left:14px;background:linear-gradient(90deg,#FBB401 0 6px,var(--ink) 6px 8px,transparent 8px),var(--ground)}
.mys.js:not(.live) .mys-c{opacity:0;transform:translateY(10px)}
.mys.js .mys-c{transition:transform .4s cubic-bezier(.3,1.4,.5,1) calc(var(--i) * 30ms),opacity .25s calc(var(--i) * 30ms)}
@container (max-width:359px){.mys-chips{grid-template-columns:minmax(0,1fr)}}
@container (min-width:640px){.mys-row{grid-template-columns:196px minmax(0,1fr)}.mys-l{padding:16px 14px 16px 20px;border-bottom:0;border-right:2px solid var(--ink)}.mys-l p{grid-column:1/-1}
 .mys-chips{padding:16px 20px 18px 18px}}
@container (min-width:940px){.mys-chips{grid-template-columns:repeat(4,minmax(0,1fr))}.mys-chips.picks{grid-template-columns:repeat(3,minmax(0,1fr))}}
.mys-foot{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);grid-template-rows:auto auto;gap:18px 20px;margin-bottom:20px}
.mys-foot h3{margin:0 0 10px;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.mys-foot .rtest{grid-row:1/span 2;display:flex;flex-direction:column}.mys-foot .rtest .rcloud{margin-top:auto!important}.mys-foot .rtest p:not(.rcloud){margin-bottom:14px}
.mys-foot .ryours{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 18px}.mys-foot .ryours>div{flex:1 1 200px}
.mys-foot .ryours h3{margin-bottom:8px}.mys-foot .rfork{margin-top:0;flex:none}
@media (max-width:760px){.mys-h{padding:14px}.mys-foot{grid-template-columns:minmax(0,1fr)}.mys-foot .rtest{grid-row:auto}}
@media (max-width:560px){.mys-c b{font-size:16px}}
@media (prefers-reduced-motion:reduce){.mys.js .mys-c{transition:none;transform:none;opacity:1}}
.rlist{list-style:none;margin:0;padding:0;display:grid;gap:0}
.rlist li{display:grid;grid-template-columns:26px 130px minmax(0,1fr);gap:10px;align-items:baseline;padding:9px 0;border-top:1px dashed var(--line);font-size:14.5px}
.rlist li:first-child{border-top:0}
.rlist li::before{content:"\2713";display:grid;place-items:center;width:20px;height:20px;background:#3FAE6A;color:#101316;font:800 13px/1 "Public Sans",sans-serif;border:1.5px solid #101316;align-self:center}
.rlist li span{color:var(--ink-2)}
.ropt li::before{content:"+";background:var(--panel);color:var(--ink);border-color:var(--ink)}
.rside{display:flex;flex-direction:column;gap:18px}
.rno,.ryours{border:3px solid var(--ink);padding:16px 18px 18px}
.rno{background:repeating-linear-gradient(-45deg,rgba(224,68,47,.08) 0 10px,transparent 10px 20px),var(--panel)}
.rno h3{color:#C42B1C}.rno h3::before{content:"";display:inline-block;width:16px;height:16px;margin-right:9px;border-radius:50%;border:3px solid #C42B1C;background:linear-gradient(45deg,transparent 44%,#C42B1C 44% 56%,transparent 56%);vertical-align:-1px}
:root[data-theme="dark"] .rno h3{color:#FF7A66}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .rno h3{color:#FF7A66}}
.ryours{background:#1E7B4A;color:#F4F4EF;border-color:#101316}
.rno p,.ryours p{margin:0;font-size:14.5px;line-height:1.55}
.rfork{display:inline-block;margin-top:14px;padding:9px 13px;background:#FBB401;color:#101316;border:2px solid #101316;font:700 12px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;text-transform:uppercase;text-decoration:none;box-shadow:3px 3px 0 rgba(0,0,0,.3)}
.rfork:hover,.rfork:focus-visible{background:#FFC93A}
.rmore{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;align-items:center;padding:16px 18px;border:3px solid var(--ink);background:var(--panel);color:var(--ink);text-decoration:none;box-shadow:4px 4px 0 var(--ink);transition:transform .15s,box-shadow .15s}
.rmore b{font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}.rmore span{grid-column:1;font-size:13.5px;color:var(--ink-2)}
.rmore i{grid-row:1/span 2;grid-column:2;font:800 26px/1 "Public Sans",sans-serif;font-style:normal;width:44px;height:44px;display:grid;place-items:center;background:#FBB401;color:#101316;border:2px solid #101316}
.rmore:hover,.rmore:focus-visible{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--ink)}
@media (max-width:900px){.req{grid-template-columns:minmax(0,1fr)}}
@media (max-width:560px){.rlist li{grid-template-columns:26px minmax(0,1fr)}.rlist li span{grid-column:2}}
.byhand{border:1px solid var(--line);background:var(--panel);padding:12px 16px;margin-top:4px}
.byhand summary{cursor:pointer;font:600 12px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-2)}
.byhand p{color:var(--ink-2);margin:12px 0 10px}
/* install, in full: what you need, and what the setup lays out */
.inst{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:22px;margin-bottom:16px;align-items:start}
.isteps{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:0;border-left:3px solid var(--ink)}
.isteps li{display:grid;grid-template-columns:38px minmax(0,1fr);gap:14px;padding:0 0 22px}
.isteps li:last-child{padding-bottom:0}
.isteps .in{margin-left:-20px;width:36px;height:36px;display:flex;align-items:center;justify-content:center;background:var(--hivis);color:#101316;border:2px solid #101316;font:800 20px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.isteps h4{margin:6px 0 10px;font:800 21px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase}
.isteps p{margin:10px 0 0;font-size:14px;color:var(--ink-2);max-width:62ch}
.ineed{position:relative;border:2px solid var(--line);padding:18px 16px 16px}
.ialt{margin:16px 0 0;font-size:13.5px;color:var(--ink-2)}
@media (max-width:1000px){.inst{grid-template-columns:minmax(0,1fr)}}
.inst>div{border:1px solid var(--line);background:var(--panel);padding:18px 18px 16px;position:relative}
.ineed h3{position:absolute;top:-9px;left:12px;margin:0;background:var(--ground);padding:0 6px;font:600 10.5px/18px "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.ineed ul{list-style:none;margin:4px 0 0;padding:0;display:flex;flex-direction:column;gap:10px}
.ineed li{display:grid;grid-template-columns:14px minmax(0,1fr);gap:10px;font-size:14.5px}
.ineed li::before{content:"";width:9px;height:9px;transform:rotate(45deg);background:var(--hivis);border:1.5px solid #101316;margin-top:6px}
.ineed li span{color:var(--ink-2)}
.tree{margin:4px 0 0;font:500 12px/1.75 "Martian Mono",ui-monospace,monospace;color:var(--ink);white-space:pre;overflow-x:auto}
.tree i{font-style:normal;color:var(--ink-3)}
.treelink{display:inline-block;margin-top:12px;font:600 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--ink)}
.upd{display:grid;grid-template-columns:minmax(0,auto) minmax(0,1fr);gap:14px;align-items:center;margin-bottom:16px}
.upd p{margin:0;color:var(--ink-2);font-size:14.5px}
/* see it: the drawing register. Three sets of three sheets, so no row is ever left with one card */
.reg{border:3px solid var(--ink);background:var(--panel);container-type:inline-size}
.reg-h{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;background:#101316;color:#FBB401;font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:9px 16px}
.reg-h .rgn{color:#C9CFC7;letter-spacing:.06em;text-transform:none;font-weight:500;font-size:11.5px}
.reg-set{display:grid;grid-template-columns:minmax(0,1fr);border-top:3px solid var(--ink)}
.reg-h+.reg-set{border-top:0}
.reg-l{display:grid;grid-template-columns:auto minmax(0,1fr);gap:5px 10px;align-items:center;padding:11px 16px;background:var(--panel-2);border-bottom:2px dashed var(--line)}
.reg-l>span{width:26px;height:26px;display:grid;place-items:center;background:#FBB401;color:#101316;border:2px solid #101316;font:800 17px/1 "Big Shoulders Display","Arial Narrow",sans-serif}
.reg-l h3{margin:0;font:800 24px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase}
.reg-l p{grid-column:2;margin:0;font-size:13.5px;line-height:1.45;color:var(--ink-2)}
.reg-l small{grid-column:2;margin-top:2px;white-space:nowrap;font:600 10px/1.4 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.reg-c{list-style:none;margin:0;padding:16px 18px 18px 16px;display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.reg-c>li{display:grid;min-width:0}
/* a sheet from the set: the view through the hoarding, then its title block, then the way in */
.card{display:grid;grid-template-columns:108px minmax(0,1fr);grid-template-rows:1fr auto;min-width:0;background:var(--ground);border:2px solid var(--ink);box-shadow:4px 4px 0 var(--ink);text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s}
.card:hover,.card:focus-visible{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--ink)}
/* each preview is a viewing window cut in the hoarding: a bolted frame; on hover the view pans slowly down the sheet */
.card .shot{grid-row:1/3;position:relative;display:block;min-height:118px;overflow:hidden;container-type:size;background:var(--panel-2);border:5px solid #2A3238;border-bottom-width:6px;box-shadow:inset 0 0 0 2px #101316;outline:2px solid var(--ink);outline-offset:0}
.card .shot img{display:block;width:100%;height:auto;min-height:100%;object-fit:cover;object-position:0 0;transform:translateY(0);transition:transform .9s cubic-bezier(.3,.7,.3,1)}
.card:hover .shot img,.card:focus-visible .shot img{transform:translateY(calc(-100% + 100cqh));transition:transform 6s cubic-bezier(.45,.05,.4,1)}
.card .shot .bolts{position:absolute;inset:0;pointer-events:none;background:radial-gradient(circle at 6px 6px,#9AA4A8 0 2px,#101316 2.5px,transparent 3px),radial-gradient(circle at calc(100% - 6px) 6px,#9AA4A8 0 2px,#101316 2.5px,transparent 3px),radial-gradient(circle at 6px calc(100% - 6px),#9AA4A8 0 2px,#101316 2.5px,transparent 3px),radial-gradient(circle at calc(100% - 6px) calc(100% - 6px),#9AA4A8 0 2px,#101316 2.5px,transparent 3px);box-shadow:inset 0 6px 12px rgba(0,0,0,.25)}
@media (prefers-reduced-motion:reduce){.card,.card:hover,.card:focus-visible{transition:none;transform:none}.card .shot img,.card:hover .shot img,.card:focus-visible .shot img{transition:none;transform:none}}
.card .shot .pd{display:none}
:root[data-theme="dark"] .card .shot .pl{display:none}:root[data-theme="dark"] .card .shot .pd{display:block}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .card .shot .pl{display:none}:root:not([data-theme="light"]) .card .shot .pd{display:block}}
.card .tb{display:grid;grid-template-columns:auto minmax(0,1fr);min-width:0;margin-left:2px}
.card .tn{display:grid;align-content:start;justify-items:center;gap:4px;padding:10px 9px;border-right:2px solid var(--ink);background:var(--panel-2);font:600 8.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-3)}
.card .tn b{font:800 28px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;letter-spacing:0;color:var(--brand)}
.card .tt{display:flex;flex-direction:column;gap:6px;min-width:0;padding:10px 12px 12px}
.card .tt>b{font:800 23px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em;text-transform:uppercase}
.card .tt>span{color:var(--ink-2);font-size:13.5px;line-height:1.45}
.card em{align-self:flex-start;font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;font-style:normal;color:var(--ink);border:2px dashed var(--ink);padding:4px 6px}
.card .go{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-left:2px;padding:7px 10px 7px 12px;border-top:2px solid var(--ink);font:700 10px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.card .go i{font:800 16px/1 "Public Sans",sans-serif;font-style:normal;transition:transform .15s}
.card:hover .go,.card:focus-visible .go{background:#FBB401;color:#101316}
.card:hover .go i,.card:focus-visible .go i{transform:translateX(3px)}
@container (min-width:600px){.reg-c{grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
 .card{grid-template-columns:minmax(0,1fr);grid-template-rows:auto 1fr auto}.card .shot{grid-row:auto;min-height:0;aspect-ratio:4/3}.card .tb,.card .go{margin-left:0}.card .tb{border-top:2px solid var(--ink)}.card .shot{outline:0}}
@container (min-width:600px) and (max-width:779px){.card .tb{grid-template-columns:minmax(0,1fr);grid-template-rows:auto 1fr}.card .tn{display:flex;align-items:center;justify-content:flex-start;gap:8px;padding:6px 12px;border-right:0;border-bottom:2px solid var(--ink)}.card .tn b{font-size:22px}.card .tt>b{font-size:21px}}
@container (min-width:780px){.reg-l{grid-template-columns:auto auto minmax(0,1fr) auto;gap:0 12px}.reg-l p,.reg-l small{grid-column:auto;margin:0}.reg-l p{padding-left:14px;border-left:2px solid var(--line)}
 .card .shot{aspect-ratio:16/10}.card .tt{padding:12px 14px 14px}.card .tt>span{font-size:14px}}
/* a set of four: two across as short cards (the view beside the title, as on a phone), then four across where there is room */
@container (min-width:600px) and (max-width:999px){.reg-c.four{grid-template-columns:repeat(2,minmax(0,1fr))}
 .reg-c.four .card{grid-template-columns:120px minmax(0,1fr);grid-template-rows:1fr auto}.reg-c.four .card .shot{grid-row:1/3;aspect-ratio:auto;min-height:118px;outline:2px solid var(--ink)}
 .reg-c.four .card .tb,.reg-c.four .card .go{margin-left:2px}.reg-c.four .card .tb{border-top:0}}
@container (min-width:1000px){.reg-c.four{grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.reg-c.four .card .tt{padding:11px 12px 13px}.reg-c.four .card .tt>b{font-size:21px}}
.closer{margin-top:56px;border:3px solid var(--ink);background:var(--panel)}
.closer>.haz{height:14px}
.closer .cl{display:grid;grid-template-columns:minmax(0,1fr) 420px;gap:0 40px;padding:30px 30px 0}
.closer .clh{grid-column:1/-1;display:grid;grid-template-columns:auto minmax(0,1fr);gap:22px;align-items:start;margin-bottom:26px}
.closer .clh>.mark{height:76px;width:auto}
.closer .clk{display:inline-block;margin-bottom:12px;background:#101316;color:#FBB401;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:8px 10px}
.closer h2{margin:0 0 12px;font:800 clamp(40px,5.2vw,68px)/.9 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase;letter-spacing:.005em}
.closer h2 em{font-style:normal;color:var(--brand);white-space:nowrap}
.closer .cll{margin:0;max-width:56ch;color:var(--ink-2);font-size:16px;line-height:1.5}
.closer .cldo{display:flex;flex-direction:column;min-width:0;padding-bottom:32px}
.closer .clsteps{list-style:none;margin:0;padding:0;display:grid;gap:24px}
.closer .clsteps li{min-width:0}
.closer .clst{display:flex;align-items:center;flex-wrap:wrap;gap:6px 12px;margin-bottom:10px}
.closer .clst .tn{flex:none;width:30px;height:30px;display:grid;place-items:center;background:var(--hivis);color:#101316;border:2px solid #101316;font:800 18px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.closer .clst b{font:800 21px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em;color:var(--ink)}
.closer .clst small{margin-left:auto;padding-right:6px;font:600 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
.closer .clsteps .tplate{margin:0 6px 0 0!important}
.closer .clsteps p{margin:12px 0 0;max-width:60ch;font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.closer .clside{display:flex;flex-direction:column;justify-content:space-between;gap:30px;min-width:0}
.closer .gh{margin:0 4px 0 0;display:flex;align-items:center;gap:12px;padding:12px 14px;border:2px solid var(--ink);background:var(--ground);box-shadow:4px 4px 0 var(--ink);color:var(--ink);text-decoration:none}
.closer .gh svg{width:28px;height:28px;flex:none}.closer .gh span{display:flex;flex-direction:column;gap:4px;min-width:0}
.closer .gh b{font:600 13px/1.3 "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere}.closer .gh small{font:500 11px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.closer .gh i{margin-left:auto;flex:none;display:grid;place-items:center;width:30px;height:30px;border:2px solid var(--ink);font:600 15px/1 "Martian Mono",ui-monospace,monospace;font-style:normal}
.closer .gh:hover,.closer .gh:focus-visible{box-shadow:4px 4px 0 var(--hivis)}.closer .gh:hover i,.closer .gh:focus-visible i{background:#FBB401;color:#101316;border-color:#101316}
.closer .gh:focus-visible,.closer .clgo a:focus-visible,.closer .rebuild:focus-visible{outline:3px solid var(--hivis);outline-offset:3px}
.closer .clgo{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 0}
.closer .clgo a{display:inline-flex;align-items:center;gap:8px;padding:10px 12px 9px;border:2px solid var(--ink);color:var(--ink);text-decoration:none;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.closer .clgo a:hover,.closer .clgo a:focus-visible{background:#FBB401;color:#101316;border-color:#101316}
.closer .clgnd{position:relative;display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 22px;padding:24px 30px 16px;border-top:3px solid var(--ink)}
.closer .clgnd::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;opacity:.5;background:repeating-linear-gradient(-45deg,transparent 0 6px,var(--ink) 6px 7.5px)}
.closer .clgnd p{margin:0;font:500 11.5px/1.5 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.closer .clgnd p b{margin-right:10px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--ink)}
.closer .rebuild{margin-left:auto;padding:0;border:0;background:none;color:var(--ink);font:600 11.5px/1.5 "Martian Mono",ui-monospace,monospace;text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px;cursor:pointer}
.closer .rebuild:hover{background:var(--hivis);color:#101316}.closer .rebuild[disabled]{opacity:.5;cursor:default}
.closer .rebuild[hidden]{display:none}
@media (max-width:1100px){.closer .cl{grid-template-columns:minmax(0,1fr)}.closer .cldo{padding-bottom:26px}}
@media (max-width:720px){.closer .cl{padding:22px 16px 0}.closer .clh{grid-template-columns:minmax(0,1fr);gap:12px;margin-bottom:22px}.closer .clh>.mark{height:52px}
 .closer .clst small{margin-left:0;flex-basis:100%}.closer .clgnd{padding:22px 16px 14px}.closer .rebuild{margin-left:0}}
@media (max-width:1100px){.carry{grid-template-columns:repeat(2,minmax(0,1fr))}.clock{grid-template-columns:repeat(3,minmax(0,1fr));row-gap:18px}.rack{grid-template-columns:repeat(2,minmax(0,1fr))}.inst{grid-template-columns:1fr}}
@media (max-width:720px){
 .wrap{padding:0 16px}
 .board{margin-top:16px}
 .board .bh{grid-template-columns:1fr;gap:10px;padding:18px 16px}
 .jhw{margin:0 -8px}
 .jh{height:clamp(230px,calc(75vw - 40px),320px)}
 .jhc{margin:2px 0 14px}
 .board .bh .mark{display:none}
 .board .bh .mark{height:44px;width:auto}
 .rcpt,.cstrip{--edge:16px}
 .cstrip{padding-block:18px 22px}
 .access{padding:18px 16px}
 .sec{padding-top:48px}
 .carry{grid-template-columns:1fr}
 .clock{grid-template-columns:1fr;border-top:0;border-left:3px solid var(--ink);padding-left:18px}
 .ck::before{top:20px;left:-28px}
 .chain{grid-template-columns:1fr}
 .board .sub{font-size:16px}
 .rack{grid-template-columns:1fr}
 .upd{grid-template-columns:1fr}
 .steps>li{grid-template-columns:1fr;gap:4px}
 .cmdline code{white-space:normal;overflow-wrap:break-word;font-size:12px;line-height:1.5;padding:12px}
}
/* the proof, after "Watch one job": one real job's receipt as a work docket. Figures first as tiles, then the ledger, compact */
.rcpt{border-bottom:3px solid var(--ink);background:var(--panel)}
.rcpt .punch{height:14px;margin-inline:calc(-1 * var(--edge));background:radial-gradient(circle,var(--ground) 3px,var(--line) 3.5px 4px,transparent 4.5px) 0 0/24px 14px round no-repeat;border-bottom:1px dashed var(--line)}
.rcpt .al,.nx-rep .al{align-self:flex-start;display:inline-block;background:#101316;color:#FBB401;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;padding:8px 10px}
.rcpt-hd{padding-top:20px}
.rcpt-hd p{margin:0;font-size:14.5px;line-height:1.45;color:var(--ink-2);text-wrap:balance}
.rcpt-hd .rstamp{grid-column:2;grid-row:1/4;margin-right:3px;font-size:26px}
/* Give the longer plan caption room and carry the column lines through the detail rows. */
.rtiles,.rrows{margin:0;display:grid;grid-template-columns:1.25fr repeat(4,1fr) repeat(2,.9fr);gap:1px;background:var(--line)}
.rtiles{list-style:none;padding:0;border:2px solid var(--ink)}
.rtiles li{padding:14px 12px 15px;background:var(--panel);display:flex;flex-direction:column;align-items:flex-start;gap:8px;min-width:0}
/* Keep fallback digits close to the stencil's width while the web fonts load. */
.rtiles b{font:800 40px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;font-size-adjust:ch-width .47;color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap}
.rtiles li:nth-child(3) b{background:var(--hivis);color:#101316;padding-inline:.24em}
.rtiles span{font-size:13.5px;line-height:1.4;color:var(--ink-2);text-wrap:balance}
.rtiles strong{display:inline-block;color:var(--ink);font-weight:600}
.rfoot{margin-bottom:22px;border:2px solid var(--ink);border-top:0}
.rrows>div{grid-column:span 2;padding:13px 12px 14px;background:var(--panel);min-width:0}
.rrows>.r-build{grid-column:span 3}
.rrows dt,.rstub b{font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
.rrows dd{margin:6px 0 0;font-size:14px;line-height:1.45;color:var(--ink-2);text-wrap:balance}
.rrows>.r-merge dd,.rstub li{position:relative;padding-left:22px}
.rrows>.r-merge dd::before,.rstub li::before{content:"";position:absolute;left:0;top:.22em;width:10px;height:10px;border:2px solid var(--run)}
.rrows>.r-merge dd::after,.rstub li::after{content:"";position:absolute;left:5px;top:0;width:5px;height:11px;border:solid var(--run);border-width:0 2.5px 2.5px 0;transform:rotate(40deg)}
.rstub{position:relative;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:0 1px;align-items:baseline;border-top:2px dashed var(--ink);background:var(--ground)}
.rstub::before,.rstub::after{content:"";position:absolute;top:-9px;width:9px;height:16px}
.rstub::before{left:-2px;background:radial-gradient(circle at 0 50%,var(--panel) 0 5px,var(--ink) 5.5px 7px,transparent 7.5px)}
.rstub::after{right:-2px;background:radial-gradient(circle at 100% 50%,var(--panel) 0 5px,var(--ink) 5.5px 7px,transparent 7.5px)}
.rstub b{padding:13px 12px}
.rstub ul{grid-column:span 6;list-style:none;margin:0;padding:13px 12px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 18px;font-size:14px;line-height:1.4;color:var(--ink-2)}
.rstamp{transform:rotate(4deg);border:4px double var(--run);color:var(--run);font:800 18px/1 "Big Shoulders Stencil Display","Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:5px 9px 4px}
/* the try-it strip */
.access .bbh{margin-bottom:6px}
.tsteps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);grid-template-rows:auto auto auto;gap:10px 34px}
.tsteps li{display:grid;grid-row:span 3;grid-template-rows:subgrid;grid-template-columns:30px minmax(0,1fr);column-gap:12px;align-items:center;min-width:0}
.tsteps .tn{width:30px;height:30px;display:grid;place-items:center;background:var(--hivis);color:#101316;border:2px solid #101316;font:800 18px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.tsteps .tt{font:800 21px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em;color:var(--ink)}
.tsteps li>.tplate,.tsteps li>.tcap{grid-column:1/-1;margin:0;min-width:0}
.tsteps li>.tplate{align-self:stretch}
.tsteps .tcap{align-self:start;display:flex;flex-direction:column;gap:8px}
.tsteps .tcap code{white-space:nowrap}
.tsteps p{font-size:13.5px;line-height:1.5;color:var(--ink-2)}
.tplate{display:flex;flex-direction:column;border:2px solid var(--ink);box-shadow:5px 5px 0 var(--ink);background:#101316;margin-right:5px!important}
.tplate.go{box-shadow:6px 6px 0 #FBB401}
.tplate .tb{display:flex;align-items:center;gap:7px;padding:8px 12px;border-bottom:2px solid #2A3036;background:#1B2024}
.tplate .tb i{flex:none;width:10px;height:10px;border-radius:50%;background:#3A4046}.tplate .tb i:first-child{background:#FBB401}
.tplate .tb span{margin-left:8px;font:700 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:#9AA3AB}
.tplate q{display:block;quotes:none;padding:14px 16px 16px;font:600 13px/1.6 "Martian Mono",ui-monospace,monospace;color:#F4F4EF;overflow-wrap:anywhere;user-select:all;-webkit-user-select:all;cursor:text}
.tplate.go q{font-size:15px}
.tplate q::before{content:"> ";color:#FBB401}
.tplate q i{font-style:normal;color:#FBB401}
.tplate .talt{margin-top:auto;border-top:2px dashed #2A3036}
.tplate .talt span{display:block;padding:10px 16px 0;font:700 10px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:#9AA3AB}
.tplate .talt q{padding:5px 16px 14px;font-size:12px;font-weight:500;color:#C9CFD4}
.tfoot{margin-top:14px;padding-top:14px;border-top:1px dashed var(--line);display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px 34px;align-items:end}
.krack{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1.25fr) minmax(0,1fr);gap:12px}
.kbay{position:relative;border:2px solid var(--ink);background:var(--panel);box-shadow:3px 3px 0 var(--ink);padding:0 10px 10px}
.kbay.full{border-style:dashed;box-shadow:none}
.kbay.night{background:#14203A;border-color:#101316;box-shadow:3px 3px 0 #FBB401}
.kbh{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px;margin:0 -10px 10px;padding:6px 10px;background:#101316;color:#FBB401}
.kbay.full .kbh{background:transparent;color:var(--ink);border-bottom:2px dashed var(--ink)}
.kbh b{font:700 10.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
.kbh small{flex-basis:100%;font:500 10px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.04em;color:#9AA3AB}
.kbay.full .kbh small{color:var(--ink-3)}
.kbay ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px}
.kbay li{display:inline-flex;align-items:center;gap:7px;padding:3px 9px 3px 3px;border:1.5px solid var(--line);background:var(--panel-2);font:600 12.5px/1.2 "Public Sans",system-ui,sans-serif;color:var(--ink)}
.kbay.night li{background:#0E1626;border-color:#2B3A55;color:#F4F4EF}
.krack .lg,.tlinks .lg{flex:none;width:24px;height:24px;display:grid;place-items:center;border:1.5px solid #101316;background:#fff}
.krack .lg svg,.tlinks .lg svg{width:15px;height:15px}.krack .lg.mono svg path,.tlinks .lg.mono svg path{fill:#101316}
.krack .lg img{width:17px;height:17px;object-fit:contain}
.access .tlinks .kneed{text-decoration:none;font:700 12px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;padding:10px 14px;border:2px solid #101316;background:#FBB401;color:#101316;box-shadow:3px 3px 0 var(--ink)}
.access .tlinks .kneed:hover,.access .tlinks .kneed:focus-visible{background:var(--ink);color:var(--ground)}
.access .tlinks .kgh{display:inline-flex;align-items:center;gap:8px}
.access .tlinks{display:flex;flex-direction:column;align-items:flex-end;gap:8px;font:600 12px/1.3 "Martian Mono",ui-monospace,monospace}
.tlinks a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}
.tlinks a:hover,.tlinks a:focus-visible{background:var(--hivis);color:#101316}
.tlinks small{font:500 11px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
@media (max-width:1100px){.tsteps{grid-template-columns:minmax(0,1fr);grid-template-rows:none;gap:24px}.tsteps li{grid-row:auto;grid-template-rows:none;row-gap:10px}
 .tfoot{grid-template-columns:minmax(0,1fr)}.krack{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.kbay.need{grid-column:1/-1}.access .tlinks{flex-direction:row;flex-wrap:wrap;align-items:baseline;gap:8px 22px}}
@media (max-width:760px){.tplate q,.tplate.go q{font-size:13px;padding:12px 12px 14px}.tplate .talt span{padding:10px 12px 0}.tplate .talt q{font-size:12px;padding:5px 12px 12px}}
@media (max-width:520px){.bbh a{margin-left:0}.tneed{grid-template-columns:minmax(0,1fr);gap:2px}.tneed dd{margin-bottom:8px}}
@container (max-width:880px){
 .rtiles,.rrows{grid-template-columns:repeat(4,minmax(0,1fr))}
 .rtiles li:last-child{grid-column:span 2}
 .rrows>div{grid-column:auto}.rrows>.r-build{grid-column:span 2}
 .rstub{grid-template-columns:76px minmax(0,1fr);gap:0 10px;padding:0 12px}
 .rstub b{padding:0}.rstub ul{grid-column:auto;padding:12px 0}
 .cs-g{--seat-rows:2;grid-template-columns:repeat(2,minmax(0,1fr))}.cs-g>li:first-child{grid-column:1/-1}
 .cs-c{grid-template-columns:minmax(0,1fr) auto}.cs-c b{grid-area:1/1;font-size:24px}
}
@container (max-width:760px){
 .rstub ul{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
 .rcpt-hd p{grid-column:1/-1}
 .rcpt-hd .rstamp{grid-row:1/3;font-size:22px}
}
@container (max-width:680px){
 .rrows{grid-template-columns:1fr}
 .rrows>div,.rrows>.r-build{grid-column:auto;display:grid;grid-template-columns:76px minmax(0,1fr);gap:10px;align-items:baseline;padding:10px 12px}
 .rrows dd{margin:0}
 .cs-c .ri{width:38px;height:38px}.cs-c b{font-size:20px}
}
@container (max-width:560px){
 .rcpt-hd,.cstrip .bbh{column-gap:10px;margin-bottom:14px}
 .rcpt-hd{padding-top:16px}
 .rcpt-hd .rstamp,.cstrip .bbh a{grid-row:1}
 .rcpt-hd .rstamp{font-size:18px;padding-inline:7px}
 .rcpt-hd h2,.cstrip h2{grid-column:1/-1}
 .rcpt .al{align-self:center;font-size:10px;line-height:1.3;letter-spacing:.06em;padding:7px 8px;text-wrap:balance}
 .rtiles{grid-template-columns:repeat(2,minmax(0,1fr))}
 .rtiles li{padding:12px 10px;gap:6px}
 .rtiles li:last-child{flex-direction:row;align-items:center;gap:14px}
 .rtiles b{font-size:36px}
 .rfoot{margin-bottom:18px}
 .rrows>div,.rrows>.r-build{grid-template-columns:66px minmax(0,1fr);padding:10px}
 .rstub{grid-template-columns:1fr;padding:12px 10px;gap:10px}
 .rstub ul{padding:0;column-gap:14px;font-size:13.5px;text-wrap:balance}
 .cs-g,.cs-alt{grid-template-columns:minmax(0,1fr)}
 .cs-c{padding:10px 14px 14px;gap:4px 8px}
 .cs-c b{font-size:clamp(18px,7cqw,24px)}
 .cs-or{width:auto;height:30px}
 .cs-or::before{top:calc(50% - 1px);bottom:auto;left:0;right:0;border-left:0;border-top:2px dashed var(--ink-3)}
}
@container (max-width:300px){
 .rcpt-hd .rstamp{font-size:16px}.rcpt .al{padding-inline:6px}
 .rstub ul{grid-template-columns:1fr}
}
"""


DOCKET_CSS = r"""
.page{max-width:820px;margin:0 auto;padding:24px 24px 0}
.back{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin-bottom:14px}
.back a.bk{font:600 11.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;text-decoration:none;padding:9px 12px;border:2px solid var(--ink);background:var(--panel)}
.back a.bk:hover{background:var(--hivis);color:#101316;border-color:#101316}
.crumbs{font:500 11.5px/1.4 "Martian Mono",ui-monospace,monospace;color:var(--ink-3);display:flex;gap:8px;flex-wrap:wrap}
.crumbs a{color:var(--ink-2)}
.dkt{position:relative;background:var(--panel);border:1px solid var(--line);border-top:0;display:flex;flex-direction:column}
.dkt .band{height:6px;background:var(--c)}
.dkt .punch{height:14px;background:radial-gradient(circle at 12px 7px,var(--ground) 0 3.5px,transparent 4px) 0 0/24px 14px repeat-x;border-bottom:1px dashed var(--line)}
.dkt-h{display:grid;grid-template-columns:auto minmax(0,1fr);gap:16px;padding:18px 20px 10px;align-items:start;position:relative}
.dkt .no{display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:74px;padding:10px 6px 8px;background:var(--hivis);color:#101316}
.dkt .no .kib{width:52px;height:52px;padding:5px;background:#F4F4EF;border:2px solid #101316;display:block;margin-bottom:6px}
.dkt .no b{font:800 48px/.9 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;font-variant-numeric:tabular-nums}
.dkt .no span{font:600 9.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;margin-top:3px}
.dkt .eyebrow{font:600 10.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--c);padding-right:96px}
.dkt h1{margin:6px 0 12px;font:800 clamp(44px,7vw,64px)/.9 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.005em;overflow-wrap:anywhere}
.dkt .stamp{position:absolute;right:18px;top:18px;transform:rotate(4deg);border:4px double var(--c);color:var(--c);font:800 21px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:5px 10px 4px}
.dkt .lead{padding:6px 20px 18px;margin:0;font-size:18px;line-height:1.45}
.dkt .bx{margin:8px 20px 18px;border:1px solid var(--line);padding:16px 15px 13px;position:relative}
.dkt .lbl{position:absolute;top:-8px;left:10px;background:var(--panel);padding:0 6px;font:600 10.5px/16px "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--c)}
/* a label that wraps on a phone stays in the flow, so it never covers the first line */
@media (max-width:640px){.dkt .lbl{position:relative;top:auto;left:auto;display:block;width:fit-content;max-width:100%;margin:-25px 0 8px -6px}}
.dkt .bx>p{margin:0;font-size:14.5px;line-height:1.55}
.dkt .bx>p.sub{margin-top:8px;color:var(--ink-3);font-size:13.5px}
.dkt .notice{margin:4px 20px 20px}
.dkt .check{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:9px}
.dkt .check li{display:grid;grid-template-columns:18px minmax(0,1fr);gap:10px;font-size:14.5px;line-height:1.5}
.dkt .check li::before{content:"";width:14px;height:14px;border:2px solid var(--c);margin-top:3px}
.dkt .faq{margin:0}
.dkt .faq details{border-top:1px dashed var(--line)}
.dkt .faq details:first-child{border-top:0}
.dkt .faq summary{list-style:none;cursor:pointer;display:flex;gap:10px;align-items:baseline;padding:10px 0;font:700 15px/1.4 "Public Sans",sans-serif}
.dkt .faq details:first-child summary{padding-top:2px}
.dkt .faq summary::-webkit-details-marker{display:none}
.dkt .faq summary::before{content:"+";flex:none;width:14px;font:700 16px/1 "Martian Mono",ui-monospace,monospace;color:var(--c)}
.dkt .faq details[open] summary::before{content:"\2212"}
.dkt .faq summary:hover{color:var(--c)}
.dkt .faq details p{margin:0 0 12px 24px;color:var(--ink-2);font-size:14.5px}
.dkt .kmore summary{cursor:pointer;display:inline-block;margin:8px 0 2px;font:700 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2);padding:6px 9px;border:1.5px solid var(--line)}
.dkt .kmore summary:hover{border-color:var(--ink);color:var(--ink)}
.dkt .kmore[open] summary{display:none}
.dkt .sample>p{margin:0 0 10px;color:var(--ink-3);font-size:13.5px}
.dkt .sample pre{margin:0;background:var(--code-bg);color:var(--code-ink);padding:14px;overflow-x:auto;font:500 12.5px/1.6 "Martian Mono",ui-monospace,monospace;border:1px solid #101316}
.dkt .tape{margin:4px 20px 18px}
.dkt .tl{display:flex;justify-content:space-between;align-items:baseline;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3);margin-bottom:8px}
.dkt .tl b{color:var(--ink)}
.dkt .ts{display:flex;gap:2px;border-left:2px solid var(--ink-3);border-right:2px solid var(--ink-3);padding:0 2px}
.dkt .ts>*{flex:1;min-width:0;height:26px;display:flex;align-items:center;justify-content:center;background:var(--panel-2);color:var(--ink-3);font:700 10px "Martian Mono",ui-monospace,monospace;text-decoration:none}
.dkt .ts>.past{background:var(--line)}
.dkt .ts>.here{background:#FBB401;color:#101316}
.dkt .ts>a{color:var(--ink)}
.dkt .ts>a:hover{outline:2px solid var(--c);outline-offset:-2px}
.dkt .tn{display:flex;justify-content:space-between;gap:10px;margin-top:8px;font:600 12px "Martian Mono",ui-monospace,monospace;color:var(--ink-2)}
.dkt .tn a{text-decoration:none}
.dkt .tn a:hover{color:var(--ink)}
.dkt .tear{border-top:2px dashed var(--line);position:relative;margin-top:4px}
.dkt .tear::before,.dkt .tear::after{content:"";position:absolute;top:-8px;width:14px;height:14px;border-radius:50%;background:var(--ground);border:1px solid var(--line)}
.dkt .tear::before{left:-8px}
.dkt .tear::after{right:-8px}
.dkt .stub{padding:18px 20px 8px;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.dkt .stub h2{margin:0 0 7px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-3)}
.dkt .stub h2 b{color:var(--ink);font-weight:600}
.dkt .stub ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:4px}
.nb{display:flex;gap:7px;align-items:baseline;font:500 12.5px/1.35 "Martian Mono",ui-monospace,monospace;border:1px solid var(--line);background:var(--ground);color:var(--ink);padding:6px 8px;text-decoration:none}
a.nb:hover{border-color:var(--c)}
.nb i{flex:none;width:8px;height:8px;border-radius:50%;background:var(--c)}
.nb.ag i{border-radius:0}
.dkt .foot{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:12px 20px 16px;font:500 11.5px "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.dkt .foot a{color:var(--ink-2)}
@media (max-width:560px){
 .page{padding:16px 16px 0}
 .dkt-h{grid-template-columns:1fr;gap:12px;padding:16px 16px 8px}
 .dkt .no{flex-direction:row;gap:8px;justify-content:flex-start;align-items:baseline;min-width:0;justify-self:start;padding:6px 10px}
 .dkt .no b{font-size:34px}
 .dkt .eyebrow{padding-right:0}
 .dkt .stamp{top:20px;right:14px;font-size:17px}
 .dkt .lead,.dkt .foot,.dkt .stub{padding-inline:16px}
 .dkt .bx,.dkt .notice,.dkt .tape{margin-inline:16px}
}

/* the card in the site's newer language: the on site / when plate, the not-for sign, a checklist you tick that stamps itself passed */
.dkt .orw{display:grid;grid-template-columns:auto minmax(0,1fr);margin:4px 20px 18px;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink)}
.dkt .orw dt{display:flex;align-items:center;font:700 9.5px/1.2 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;background:#101316;color:#FBB401;padding:8px 10px;white-space:nowrap}
.dkt .orw dd{margin:0;padding:9px 12px;font-size:14.5px;line-height:1.5;color:var(--ink);background:var(--panel)}
.dkt .orw dd p{margin:0}.dkt .orw dd p.sub{margin-top:6px;font-size:13px;color:var(--ink-3)}
.dkt .orw dt:not(:last-of-type){border-bottom:1px solid #3A4046}.dkt .orw dd:not(:last-of-type){border-bottom:2px solid var(--ink)}
.dkt .knot{display:flex;align-items:stretch;margin:4px 20px 20px;padding:0;border:2px solid #101316;background:#F4F4EF;color:#101316;box-shadow:3px 3px 0 #101316}
.dkt .knot i{flex:none;width:40px;display:grid;place-items:center;background:#C42B1C;border-right:2px solid #101316}
.dkt .knot i::before{content:"";width:18px;height:18px;border-radius:50%;border:3px solid #fff;background:linear-gradient(45deg,transparent 42%,#fff 42% 58%,transparent 58%)}
.dkt .knot b{display:flex;align-items:center;padding:0 10px;font:800 15px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.04em;color:#C42B1C;white-space:nowrap}
.dkt .knot span{padding:9px 12px 9px 0;font-size:14px;line-height:1.5;color:#101316}
.dkt .knot code{background:#FBB401;color:#101316}
@media (max-width:560px){.dkt .knot{flex-wrap:wrap}.dkt .knot i{min-height:36px}.dkt .knot span{flex:1 1 100%;padding:9px 12px;border-top:2px solid #101316}.dkt .orw{grid-template-columns:minmax(0,1fr)}}
.dkt .kins{position:relative}

/* the flip bar: previous and next card at the top, sticky while you read, and the arrow keys do the same */
.flip{position:sticky;top:0;z-index:6;max-width:770px;margin:0 auto 14px;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:stretch;gap:8px;padding:8px 0;background:var(--ground)}
.flip a{display:flex;flex-direction:column;justify-content:center;gap:3px;padding:8px 12px;border:2px solid var(--ink);background:var(--panel);color:var(--ink);text-decoration:none;box-shadow:3px 3px 0 var(--ink);min-width:0;transition:transform .12s,box-shadow .12s,background .15s}
.flip a:hover,.flip a:focus-visible{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink);background:#FBB401;color:#101316}
.flip a.fn{text-align:right;align-items:flex-end}
.flip small{font:700 9.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.1em;text-transform:uppercase;color:inherit;opacity:.75}
.flip b{font:700 15px/1.2 "Martian Mono",ui-monospace,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.flip .fc{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;padding:0 14px;background:#101316;color:#FBB401;border:2px solid #101316}
.flip .fc b{font:800 16px/1 "Big Shoulders Display","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
.flip .fc span{font:700 12px/1 "Martian Mono",ui-monospace,monospace;color:#F4F4EF}
.flip .fc small{font-size:8.5px;color:#9AA29C;opacity:1;letter-spacing:.06em}
@media (max-width:900px){.flip{top:54px}}
@media (max-width:560px){.flip{grid-template-columns:1fr 1fr;padding:6px 0}.flip .fc{grid-column:1/-1;grid-row:1;flex-direction:row;gap:10px;padding:6px 10px}.flip .fc small{display:none}.flip b{font-size:13px}}
.dkt .tape .ts span{display:grid;place-items:center}
.dkt .tape .tl a{color:inherit;text-decoration:underline;text-decoration-color:#FBB401;text-decoration-thickness:2px;text-underline-offset:3px}

/* click to copy: the command and the phrases; a small "Copied" note shows at the foot of the screen */
.dkt [data-copy]{cursor:copy;transition:background .15s,outline-color .15s}
.dkt .plate code[data-copy]:hover{outline:2px solid #FBB401;outline-offset:1px}
.dkt [data-copy]:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.dkt [data-copy].copied{outline:2px solid #3FAE6A;outline-offset:1px}
.cptip{position:fixed;left:50%;bottom:22px;z-index:60;transform:translate(-50%,20px);opacity:0;pointer-events:none;padding:9px 14px;background:#101316;color:#FBB401;border:2px solid #FBB401;
 font:700 12px/1 "Martian Mono",ui-monospace,monospace;box-shadow:4px 4px 0 rgba(0,0,0,.35);transition:opacity .2s,transform .2s}
.cptip.on{opacity:1;transform:translate(-50%,0)}
/* a linked skill or agent, with what it does under its name */
.dkt .stub .nb{align-items:flex-start}.dkt .stub .nb i{margin-top:5px}
.dkt .stub .nb span{display:flex;flex-direction:column;gap:2px;min-width:0}
.dkt .stub .nb span b{font:600 12.5px/1.3 "Martian Mono",ui-monospace,monospace}
.dkt .stub .nb span small{font:400 12px/1.35 "Public Sans",system-ui,sans-serif;color:var(--ink-3)}
.dkt .stub{grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.dkt .orw dd.cby{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.dkt .orw dd.cby a{font:600 12.5px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink);text-decoration:none;padding:5px 8px;border:2px solid var(--ink);background:var(--ground)}
.dkt .orw dd.cby a:hover{background:#FBB401;color:#101316;border-color:#101316}
"""

# D23: dark first on every page. A first visit opens dark whatever the device says; a choice saved with the toggle
# (foreman-theme) wins after that. Set in the head, before any style, so light never flashes first.
THEME_HEAD = '<script>(function(){var t;try{t=localStorage.getItem("foreman-theme")}catch(e){}document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark")})()</script>'
OLD_THEME_HEAD = '<script>try{var t=localStorage.getItem("foreman-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t);}catch(e){}</script>'
THEME_TAIL = ATLAS_TEMPLATE[ATLAS_TEMPLATE.rindex('<script>(function(){var r=document.documentElement;'):]
_LAB = 'b.textContent=to==="dark"?"Dark":"Light";'
if THEME_TAIL.count(_LAB) != 1:
    raise SystemExit("build_site: the theme button's label code changed in the Atlas; update the site's moon and sun labels")
THEME_TAIL = THEME_TAIL.replace(_LAB, 'b.textContent=to==="dark"?"☾ Dark":"☀ Light";')
# the shell's own behaviour: the phone site plan opens and closes; "Back" returns to the exact place you came
# from when that was a page of this site (else it follows its link); a framed page follows the site's theme
SHELL_JS = r"""<script>/* the site hoist: on every sheet whose plan entry lists its sections, a cage rides the mast to the one you are on.
   Sections that are tabs follow the open tab; sections down the page follow the scroll. */
(function(){var ul=document.querySelector("nav.plan .subs");if(!ul)return;
var links=[].slice.call(ul.querySelectorAll("a[href^='#']")),tg=links.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)))});
if(links.length<2||tg.indexOf(null)>=0)return;ul.classList.add("hoisted");
var m=document.createElement("span"),c=document.createElement("span"),w=document.createElement("span");m.className="hmast";c.className="hcage";w.className="hcw";
[m,w,c].forEach(function(e){e.setAttribute("aria-hidden","true");ul.appendChild(e)});c.innerHTML='<svg viewBox="0 0 16 19"><circle class="lamp" cx="8" cy="1.8" r="1.6" stroke="#101316" stroke-width=".8"/><rect x=".75" y="3.5" width="14.5" height="14.75" fill="#FBB401" stroke="#101316" stroke-width="1.5"/><rect x="3" y="6" width="10" height="9.5" fill="#E8EDF0" stroke="#101316" stroke-width=".8"/><path d="M5.5 6v9.5M8 6v9.5M10.5 6v9.5M3 8.4h10M3 10.8h10M3 13.2h10" stroke="#101316" stroke-width=".5" opacity=".55"/></svg>';
var tabs=tg.every(function(t){return t.getAttribute("role")==="tab"}),cur=-1,raf=0;
function place(){var a=links[cur];if(!a)return;var y=a.offsetTop+(a.offsetHeight-19)/2,H=ul.clientHeight;
 c.style.transform="translateY("+y+"px)";w.style.transform="translateY("+Math.max(2,H-y-30)+"px)"}
function which(){var k=0;if(tabs){tg.forEach(function(t,i){if(t.getAttribute("aria-selected")==="true")k=i});return k}
 var line=innerHeight*.35;tg.forEach(function(t,i){if(t.getBoundingClientRect().top<=line)k=i});
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-4)k=tg.length-1;return k}
function spy(){raf=0;var k=which();if(k===cur)return;var first=cur<0;if(links[cur])links[cur].classList.remove("here");cur=k;links[k].classList.add("here");
 if(first){c.style.transition=w.style.transition="none";place();void c.offsetWidth;c.style.transition=w.style.transition="";return}
 c.classList.add("moving");place()}
c.addEventListener("transitionend",function(){c.classList.remove("moving")});
function soon(){if(!raf)raf=requestAnimationFrame(spy)}
if(tabs){var mo=new MutationObserver(soon);tg.forEach(function(t){mo.observe(t,{attributes:true,attributeFilter:["aria-selected"]})})}
else addEventListener("scroll",soon,{passive:true});
links.forEach(function(a){a.addEventListener("click",function(){setTimeout(soon,60)})});
addEventListener("resize",function(){place()});c.style.opacity=w.style.opacity="0";
setTimeout(function(){spy();c.style.opacity=w.style.opacity=""},0)})();
(function(){
/* the phone menu lies over the page: what it covers can't be reached until it closes, and then you are back where you were */
var site=document.querySelector(".site"),plan=document.querySelector(".plan"),btns=[].slice.call(document.querySelectorAll("[data-plan]")),from=null;
function menu(o){if(!site||!plan||site.classList.contains("open")===o)return;site.classList.toggle("open",o);
 btns.forEach(function(x){x.setAttribute("aria-expanded",o?"true":"false")});[].forEach.call(site.children,function(x){if(x!==plan)x.inert=o});
 if(o){from=document.activeElement;var x=plan.querySelector("[data-plan]");if(x)x.focus()}else if(from){from.focus();from=null}}
btns.forEach(function(b){b.addEventListener("click",function(){menu(!site.classList.contains("open"))})});
document.querySelectorAll(".plan a").forEach(function(a){a.addEventListener("click",function(){menu(false)})});
document.addEventListener("keydown",function(e){if(e.key==="Escape")menu(false)});document.addEventListener("menu-close",function(){menu(false)});
addEventListener("resize",function(){if(innerWidth>900)menu(false)});
var root=function(u){return u.split("/").slice(0,3).join("/")};
document.querySelectorAll("[data-back]").forEach(function(a){a.addEventListener("click",function(e){var r=document.referrer;if(r&&root(r)===root(location.href)&&history.length>1){e.preventDefault();history.back()}})});
function sync(f){try{var d=f.contentDocument;if(!d||!d.documentElement)return;var t=document.documentElement.getAttribute("data-theme");if(t)d.documentElement.setAttribute("data-theme",t);else d.documentElement.removeAttribute("data-theme");if(!d.getElementById("site-frame")){var s=d.createElement("style");s.id="site-frame";s.textContent="[data-theme-toggle],.theme-toggle{display:none!important}"+(/atlas/.test(f.getAttribute("src"))?"header .kick{display:none!important}":"");(d.head||d.documentElement).appendChild(s)}}catch(e){}}
var frames=[].slice.call(document.querySelectorAll("iframe.frame"));
frames.forEach(function(f){f.addEventListener("load",function(){sync(f)});sync(f)});
new MutationObserver(function(){frames.forEach(sync)}).observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
var tabs=[].slice.call(document.querySelectorAll("[data-tab]"));
if(tabs.length){var fr=frames[0];var pick=function(k){tabs.forEach(function(t){var on=t.getAttribute("data-tab")===k;t.setAttribute("aria-selected",on?"true":"false");if(on&&fr.getAttribute("src")!==t.getAttribute("data-src"))fr.setAttribute("src",t.getAttribute("data-src"))})};
 tabs.forEach(function(t){t.addEventListener("click",function(){var k=t.getAttribute("data-tab");pick(k);history.replaceState(null,"","#"+k)})});
 pick(location.hash==="#builder"?"builder":"foreman");window.addEventListener("hashchange",function(){pick(location.hash==="#builder"?"builder":"foreman")})}
})();</script>"""
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800&family=Big+Shoulders+Stencil+Display:wght@800&family=Martian+Mono:wght@400;500;600&family=Public+Sans:wght@400;500;600;700&display=swap">')


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def atlas_route() -> list[list[str]]:
    """The route exactly as the Skill Atlas draws it, read from the Atlas's own template (one list, one place)."""
    m = re.search(r"const ROUTE=(\[.*?\]);", ATLAS_TEMPLATE, re.S)
    if not m:
        raise SystemExit("build_site: ROUTE not found in wiki_graph_html.TEMPLATE")
    return json.loads(m.group(1))


def says_and_when(use: str) -> tuple[list[str], str]:
    """The reading the Atlas docket makes in its page script: the quoted trigger phrases become "Say it",
    the when-sentences without them become "When to use it"."""
    says = list(dict.fromkeys(re.findall(r'"([^"]{2,60})"', use)))[:6]
    sents = re.split(r"(?<=[.!?])\s+", use)
    when = " ".join(s for s in sents if re.search(r"\b(use (when|for|this|it)|when the|before|after|typical triggers)\b", s, re.I)) or use
    when = re.sub(r',?\s*(?:says\s+)?"[^"]*"(?:\s*\([^)]*\))?', "", when)
    when = re.sub(r"\s*,\s*,", ",", when)
    when = re.sub(r",\s*(?=[.;])", "", when)
    when = re.sub(r"\s{2,}", " ", when)
    return says, re.sub(r",\s*or\s*,", ", or", when).strip()


def not_for(text: str) -> str:
    t = re.sub(r"^Not for\s*", "", text, flags=re.I)
    return cap(re.sub(r"^Not the\s*", "the ", t, flags=re.I))


def page_path(pid: str) -> str:
    """Where a skill or agent lives under docs/ (and under docs/content/): skills/<name> or agents/<name>."""
    return pid if pid.startswith("agents/") else f"skills/{pid}"


def read_content(pid: str) -> dict:
    """docs/content/<skills|agents>/<name>.md: a small front matter, then "## It's working if" and "## Common questions"."""
    path = CONTENT / f"{page_path(pid)}.md"
    text = path.read_text(encoding="utf-8")
    meta = {}
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            if k.strip():
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    secs = {h.strip(): b for h, b in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.S | re.M)}
    checks = [ln[2:].strip() for ln in secs.get("It's working if", "").splitlines() if ln.startswith("- ")]
    faq = [(q.strip(), " ".join(a.split())) for q, a in re.findall(r"^### (.+?)\n(.*?)(?=^### |\Z)", secs.get("Common questions", ""), re.S | re.M)]
    if not checks or not faq:
        raise SystemExit(f"build_site: {path} needs both \"## It's working if\" and \"## Common questions\"")
    return {"meta": meta, "checks": checks, "faq": faq}


def skill_sample(skill_path: Path, spec: str) -> str:
    """The Nth fenced block under a SKILL.md heading, verbatim. spec: "<heading> | <n>"."""
    heading, _, n = spec.partition("|")
    text = skill_path.read_text(encoding="utf-8")
    m = re.search(rf"^#+ {re.escape(heading.strip())}\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        raise SystemExit(f"build_site: sample heading {heading.strip()!r} not in {skill_path}")
    blocks = re.findall(r"^```[^\n]*\n(.*?)^```", m.group(1), re.S | re.M)
    i = int(n.strip() or 1) - 1
    if i >= len(blocks):
        raise SystemExit(f"build_site: no block {i + 1} under {heading.strip()!r} in {skill_path}")
    return blocks[i].rstrip("\n")


def install_facts() -> tuple[str, str]:
    """SETUP.md section 1: the copy script, its two paths shown as placeholders, and the install check."""
    text = (ROOT / "SETUP.md").read_text(encoding="utf-8")
    sec = re.search(r"^## 1 .*?(?=^## 2 )", text, re.S | re.M)
    if not sec:
        raise SystemExit("build_site: SETUP.md section 1 not found")
    m = re.search(r"^```bash\n(.*?)^```", sec.group(0), re.S | re.M)
    chk = re.search(r"\*\*Check the install:\*\*\s*`([^`]+)`", sec.group(0))
    if not m or not chk:
        raise SystemExit("build_site: install script or check command not found in SETUP.md section 1")
    script = m.group(1).rstrip("\n")
    # the placeholders read as words on the site; SETUP.md may already write the package one that way
    for olds, new in ((('"/path/to/Foreman"', '"<path to the Topping Out package>"'), '"<path to the Topping Out package>"'),
                      (('"/path/to/records-repo"', '"<path to the records repo>"'), '"<path to your records repo>"')):
        hit = [o for o in olds if o in script]
        if not hit:
            raise SystemExit(f"build_site: none of {olds} in the SETUP.md install script")
        script = script.replace(hit[0], new)
    return script, chk.group(1)


def cmd(text: str) -> str:
    """A command, shown to read: one line sits in a command plate, several in a block. No Copy buttons on this
    site (the owner's word, 2026-10-07: "why would people copy from a website")."""
    if "\n" not in text:
        return f'<div class="cmdline"><code>{esc(text).replace("/", "/<wbr>")}</code></div>'
    return f'<div class="cmdbox"><pre class="cmd"><code>{esc(text)}</code></pre></div>'


def repo_plan() -> dict:
    """SETUP.md section 2, read as data: the tree under "What Foreman adds to your repo" (each line: a name,
    what it holds, who or which step creates it) and the table under "A job's files, start to finish" (each row
    tied to the tree nodes its Where cell names). Nothing here is copied by hand: the page is built from this."""
    text = (ROOT / "SETUP.md").read_text(encoding="utf-8")
    sec = re.search(r"^### What (?:Foreman|Topping Out) adds to your repo\s*\n(.*?)(?=^### )", text, re.S | re.M)
    job = re.search(r"^### A job's files, start to finish\s*\n(.*?)(?=^## )", text, re.S | re.M)
    if not sec or not job:
        raise SystemExit("build_site: SETUP.md section 2 needs 'What Foreman adds to your repo' and 'A job's files, start to finish'")
    intro = sec.group(1).split("```")[0].strip()
    block = re.search(r"^```[^\n]*\n(.*?)^```", sec.group(1), re.S | re.M).group(1).rstrip("\n").splitlines()
    # the right-hand column says who or when: a fixed few, the skills, and any moment the job table names
    moments = {re.sub(r"\s*\(.*\)|`", "", c.split("|")[1]).strip().lower()
               for c in job.group(1).splitlines() if c.strip().startswith("|") and c.count("|") == 4}
    who_re = re.compile(r"^(install|you, at setup|work order \d+|end of each job|updated with .+|/f-[\w-]+.*|"
                        + "|".join(re.escape(m) for m in sorted(moments) if m and m != "when" and not set(m) <= set("-: ")) + r")$", re.I)
    nodes, stack = [], []
    root = block[0].strip()
    for line in block[1:]:
        m = re.match(r"^([│├└─\s]*)(.*)$", line)
        depth, segs = len(m.group(1)) // 4, re.split(r"\s{2,}", m.group(2).strip())
        if len(segs) >= 2 and segs[0].endswith("/") and segs[1].endswith("/"):
            parent = stack[depth - 2]  # a line listing the folders inside its parent
            parent["includes"] = (parent["includes"] + "  " if parent["includes"] else "") + "  ".join(segs)
            continue
        name, rest = segs[0], segs[1:]
        who = rest.pop() if rest and who_re.match(rest[-1]) and (len(rest) > 1 or len(segs) == 2) else ""
        if not who and rest and re.search(r"\s(install)$", rest[-1]):  # "... helpers) install": one space in the source
            rest[-1], who = rest[-1][: -len(" install")], "install"
        stack[depth - 1:] = []
        parent_path = stack[-1]["path"] if stack else ""
        node = {"id": len(nodes), "name": name, "path": parent_path + name, "depth": depth, "dir": name.endswith("/"),
                "desc": " ".join(rest), "who": who, "includes": "", "steps": []}
        nodes.append(node)
        stack.append(node)
    rows = []
    for line in job.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0] in ("When", "") or set(cells[0]) <= set("-: "):
            continue
        when, what, where = cells
        hit = set()
        if "day folder" in where:
            hit |= {n["id"] for n in nodes if n["name"].startswith("work-sessions/")}
        for tok in re.findall(r"`([^`]+)`", where):
            exact = [n for n in nodes if n["path"] == tok or (("/" not in tok.rstrip("/")) and n["name"] == tok)]
            prefix = sorted((n for n in nodes if n["dir"] and tok.startswith(n["path"])), key=lambda n: -len(n["path"]))
            if exact:
                hit.add(exact[0]["id"])
            elif prefix and prefix[0]["path"] != "foreman/":
                hit.add(prefix[0]["id"])
            elif tok.startswith("JOB-") or (tok.endswith("/") and "/" not in tok[:-1]):
                hit |= {n["id"] for n in nodes if tok in n["name"]}  # a day-folder file the tree lists by name
        if not hit:
            raise SystemExit(f"build_site: SETUP.md job step {when!r} names no place in the repo tree")
        for i in hit:
            nodes[i]["steps"].append(len(rows))
        rows.append({"when": when, "what": what, "where": where, "nodes": sorted(hit)})
    after = job.group(1).split("\n\n")
    tail = next((p.strip() for p in reversed(after) if p.strip() and not p.strip().startswith("|")), "")
    mode = re.search(r"(In single-repo mode[^.]*\.[^.]*\.)", intro)
    return {"root": root, "nodes": nodes, "steps": rows, "mode": mode.group(1) if mode else "", "tail": tail}


# The jackhammer on the site board: a low-poly breaker drilling a concrete slab, built from primitives in
# Three.js (no model file). Colours follow the site's theme; reduced motion gets one still frame; it pauses
# when the board is out of view; if Three.js can't load, the box hides and the board reads as before.
TOWER_JS = r"""<script>(function(){
var box=document.getElementById("jh");
if(!box)return;
var T=window.THREE,root=document.documentElement,R;
try{R=new T.WebGLRenderer({antialias:true,alpha:true})}
catch(e){box.parentElement.style.display="none";return}
var sky=document.createElement("canvas"),g=sky.getContext("2d");
box.appendChild(sky);box.appendChild(R.domElement);
var S=new T.Scene(),C=new T.OrthographicCamera(-1,1,1,-1,0.1,50);
var W,H,scale,base,dark,PI=Math.PI,TAU=PI*2,ink=0x101316,amber=0xFBB401;
var cap=document.getElementById("jcap"),CAPS=__CAPS__,capAt=-1,clock=cap.querySelector(".clk");
function isDark(){var t=root.getAttribute("data-theme");if(t==="dark"||t==="light")return t==="dark";return !!(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)}
function clamp(x){return Math.max(0,Math.min(1,x))}
function ease(x){x=clamp(x);return x*x*(3-2*x)}
function lerp(a,b,u){return a+(b-a)*u}
function ramp(t,start,duration){return ease((t-start)/duration)}
function vec(x,y,z){return new T.Vector3(x,y,z)}
function group(x,y,z,parent){
 var p=new T.Group();p.position.set(x,y,z);(parent||S).add(p);return p
}

/* The clock, hook and signs all follow the same shift. Only the middle job needs a second inspection. */
var DAY=2.72,EVE=2.16,START=DAY+EVE,LIFT=1.52,BACK=1.04,LAND=2*LIFT+BACK;
var SCAN=0.8,SIGN=1.04,JOB=LAND+SCAN+SIGN,FAIL=LAND+0.43;
var REMOVE=FAIL+1.04,DROP=REMOVE+1.65,FETCH=DROP+1.23,FIX=FETCH+1.68;
var starts=[START,START+JOB,START+2*JOB+(FIX-LAND)],DAWN=starts[2]+JOB,HOLD=5.8,LOOP=DAWN+HOLD;
var beats=[0,DAY,START,starts[1],starts[2],DAWN,LOOP];
function caption(t,i){
 var c=CAPS[i],u=(t-beats[i])/(beats[i+1]-beats[i]);
 var tick=Math.floor(lerp(c[0],c[1],u)*6),hr=Math.floor(tick/6)%24;
 var txt=(hr<10?"0":"")+hr+":"+(tick%6)+"0";
 if(clock.textContent!==txt)clock.textContent=txt;
 if(i===capAt)return;
 capAt=i;
 var line=cap.querySelector(".cap");
 line.textContent="";
 line.appendChild(document.createElement("b")).textContent=c[2];
 line.appendChild(document.createElement("span")).textContent=c[3];
 [].forEach.call(cap.querySelectorAll(".pips i"),function(p,k){p.className=k<=i?"on":""})
}

/* One locked view. A unit to the right on site is also a unit to the right on screen. */
var tilt=0.29,up=Math.sqrt(1-tilt*tilt),centre=2.23/up;
C.position.set(0,centre+tilt*20,up*20);C.lookAt(0,centre,0);
function px(x){return W/2+x*scale}
function py(y,z){return base+(tilt*z-up*y)*scale}

/* Batch the fixed parts of each object. Only the things that move or light up need separate meshes. */
var paint=new T.MeshLambertMaterial({vertexColors:true});
var cube=new T.BoxGeometry(1,1,1),round=new T.CylinderGeometry(0.5,0.5,1,10);
var tint=new T.Color(),vertical=vec(0,1,0),forward=vec(0,0,1);
function batch(parent,material){
 var pos=[],norm=[],col=[],idx=[],q=new T.Quaternion(),v=vec(0,0,0);
 function part(shape,c,x,y,z,w,h,d){
  var first=pos.length/3,attr=shape.attributes,index=shape.index.array;
  tint.set(c);
  for(var i=0;i<attr.position.count;i++){
   v.fromBufferAttribute(attr.position,i);v.set(v.x*w,v.y*h,v.z*d).applyQuaternion(q);
   pos.push(x+v.x,y+v.y,z+v.z);
   v.fromBufferAttribute(attr.normal,i).applyQuaternion(q);norm.push(v.x,v.y,v.z);
   col.push(tint.r,tint.g,tint.b)
  }
  for(var j=0;j<index.length;j++)idx.push(first+index[j])
 }
 return {
  box:function(c,x,y,z,w,h,d,angle){
   q.setFromAxisAngle(forward,angle||0);part(cube,c,x,y,z,w,h,d)
  },
  bar:function(c,x,y,z,X,Y,Z,r,cylinder){
   v.set(X-x,Y-y,Z-z);var len=v.length();
   q.setFromUnitVectors(vertical,v.normalize());
   part(cylinder?round:cube,c,(x+X)/2,(y+Y)/2,(z+Z)/2,r,len,r)
  },
  finish:function(){
   var geo=new T.BufferGeometry();
   geo.setAttribute("position",new T.Float32BufferAttribute(pos,3));
   geo.setAttribute("normal",new T.Float32BufferAttribute(norm,3));
   geo.setAttribute("color",new T.Float32BufferAttribute(col,3));geo.setIndex(idx);
   var m=new T.Mesh(geo,material||paint);(parent||S).add(m);return m
  }
 }
}
function unlit(color){return new T.MeshBasicMaterial({color:color,vertexColors:true})}
var fill=new T.HemisphereLight(0xbde3ff,0x69738b,0.7);
var key=new T.DirectionalLight(),rim=new T.DirectionalLight();
key.position.set(-4,5,7);rim.position.set(5,2,-6);S.add(fill,key,rim);
var flood=new T.PointLight(0xffbf6c,0,6.6);flood.position.set(3.96,2.7,-1.23);S.add(flood);

/* Soft light around small sources, made once and shared. */
var halo=document.createElement("canvas");halo.width=halo.height=64;
function glow(ctx,x,y,r,color,strength){
 var grad=ctx.createRadialGradient(x,y,0,x,y,r);
 grad.addColorStop(0,"rgba("+color+","+strength+")");grad.addColorStop(0.35,"rgba("+color+","+(strength*0.42)+")");grad.addColorStop(1,"rgba("+color+",0)");
 ctx.fillStyle=grad;ctx.fillRect(x-r,y-r,2*r,2*r)
}
glow(halo.getContext("2d"),32,32,32,"255,255,255",1);
var soft=new T.CanvasTexture(halo);
function flare(parent,x,y,z,r,c){
 var m=new T.SpriteMaterial({map:soft,color:c,depthWrite:false,blending:T.AdditiveBlending,transparent:true});
 var p=new T.Sprite(m);p.scale.set(r,r,1);p.position.set(x,y,z);parent.add(p);return m
}

/* The mast and the two arms. The front braces catch the light, the back ones are ochre. */
var MX=-3.12,MZ=-1.35,ARM=4.26,reach=7.78,gold=0xffcf45,ochre=0xc07812,steel=0x51637a;
var mast=group(MX,0,MZ),boom=group(0,ARM,0,mast),trolley=group(1,-0.05,0,boom);
var cranePaint=paint.clone();
(function(){
 var b=batch(mast,cranePaint);
 b.box(steel,0,0.12,0,1.02,0.24,0.96);
 b.box(ink,0,0.31,0,0.78,0.16,0.72);
 for(var side=-1;side<=1;side+=2){
  b.box(ochre,side*0.2,2.2,-0.19,0.065,3.8,0.065);
  b.box(amber,side*0.2,2.2,0.19,0.082,3.8,0.082);
  b.box(gold,side*0.2-0.022,2.2,0.235,0.024,3.8,0.016)
 }
 for(var i=0;i<8;i++){
  var y=0.36+i*0.45,s=i%2?1:-1;
  b.bar(ochre,0.2,y,s*0.19,0.2,y+0.45,-s*0.19,0.058);
  b.bar(amber,s*0.19,y,0.19,-s*0.19,y+0.45,0.19,0.06);
  b.box(amber,0,y,0.19,0.46,0.048,0.05)
 }
 b.box(ink,0,3.96,0,0.78,0.12,0.64);
 b.box(amber,0,4.04,0,0.8,0.08,0.66);
 b.bar(steel,0,4.07,0,0,4.25,0,0.53,true);b.finish().rotation.y=-0.49;

 b=batch(boom,cranePaint);
 b.box(amber,0,0.18,0,0.62,0.43,0.52);
 b.box(amber,-0.88,0.14,0,1.45,0.2,0.42);
 b.box(ink,-0.98,0.02,0,1.17,0.07,0.4);
 for(i=0;i<3;i++)b.box(0x526177,-1.53+0.16*i,-0.02,0,0.15,0.55,0.5);
 b.box(amber,-0.76,0.36,0,0.55,0.27,0.39);
 b.bar(amber,-0.2,0.24,0,0,1.24,0,0.085);
 b.bar(gold,0.24,0.24,0,0,1.24,0,0.072);
 [-1.56,2.8,5.91].forEach(function(x){b.bar(0x263244,0,1.22,0,x,x<0?0.25:0.36,0,0.034)});
 b.box(gold,reach/2,0.37,0,reach,0.066,0.075);
 for(side=-1;side<=1;side+=2){
  b.box(side>0?amber:ochre,reach/2,0.04,0.16*side,reach,0.083,0.068);
  for(i=0;i<26;i++){
   var x0=reach*i/26,x1=reach*(i+1)/26;
   b.bar(side>0?amber:ochre,i%2?x0:x1,0.36,0,i%2?x1:x0,0.045,0.16*side,0.046)
  }
 }
 b.box(amber,reach,0.09,0,0.12,0.22,0.4);
 /* Operator's cab */
 b.box(ink,0.29,-0.14,0.34,0.45,0.48,0.39);
 b.box(amber,0.29,-0.32,0.34,0.48,0.15,0.41);
 b.box(gold,0.29,0.1,0.34,0.52,0.07,0.46);
 b.box(amber,0.27,-0.07,0.551,0.044,0.27,0.024);b.finish();
 b=batch(trolley,cranePaint);
 b.box(ink,0,0,0,0.39,0.15,0.4);
 b.box(amber,0,0.02,0.202,0.28,0.09,0.02);b.finish()
})();
var cab=unlit(0x8db7d0),beacon=unlit(0xff4436),lights=batch(boom,cab);
lights.box(0xffffff,0.29,-0.079,0.536,0.35,0.24,0.016);
lights.box(0xffcf8a,0.518,-0.079,0.34,0.016,0.24,0.29);lights.finish();
lights=batch(boom,beacon);lights.box(0xffffff,0,1.29,0,0.095,0.12,0.095);lights.finish();
var redLight=flare(boom,0,1.32,0.09,0.65,0xff2914);

/* Hoist, sling and spreader beam. The two falls of the cable follow the swaying load. */
var grip=group(0,0,0),ropeMat=new T.MeshBasicMaterial({color:0x192235});
var cables=[new T.Mesh(cube,ropeMat),new T.Mesh(cube,ropeMat)];S.add(cables[0],cables[1]);
(function(){
 var b=batch(grip,cranePaint);
 b.box(amber,0,0.035,0,1.01,0.07,0.12);
 b.box(ink,0,0.5,0,0.21,0.22,0.19);
 b.box(amber,0,0.5,0,0.23,0.11,0.21);
 [-1,1].forEach(function(s){
  b.bar(0x303d50,0,0.44,0,s*0.45,0.05,0,0.034);
  b.box(ochre,s*0.43,0.035,0,0.065,0.055,1.25)
 });b.finish()
})();

/* The truck on the left takes the rejected unit. Fresh units arrive on the rollers at right. */
var pickup={x:2.54,z:3.76,y:1.04,angle:-1.39},skip={x:-2.92,z:1.99,y:1.37,angle:0.23-PI/2};
var lamps=unlit(0xffe6a1),lampGlow=flare(S,4.18,2.56,-1.55,1.85,0xffd282);
var headGlow=flare(S,-4.72,0.51,3.12,0.99,0xffd57f);
(function(){
 var truck=group(skip.x,0,skip.z),bed=group(-skip.x,0,-skip.z,truck);
 truck.rotation.y=0.23;
 var b=batch(bed),l=batch(bed,lamps),concrete=0xb6c4cd;
 b.box(ink,-3.42,0.32,2.03,2.75,0.22,1.21);
 b.box(amber,-4.35,0.74,2.03,0.83,0.87,1.27);
 b.box(0x1a3248,-4.42,0.92,2.03,0.76,0.39,1.31);
 b.box(amber,-4.53,0.92,2.03,0.055,0.4,1.33);
 b.box(amber,-4.1,0.92,2.03,0.12,0.4,1.33);
 b.box(gold,-4.38,1.19,2.03,0.9,0.08,1.36);
 b.box(amber,-4.38,1.275,2.03,0.52,0.1,0.24);
 b.box(steel,-4.39,0.62,2.67,0.68,0.028,0.04);
 b.box(ink,-4.79,0.61,2.03,0.065,0.2,0.68);
 b.box(steel,-4.82,0.4,2.03,0.12,0.13,1.42);
 b.box(ink,-4.45,0.46,2.03,0.8,0.1,1.32);
 b.box(steel,-3.85,0.83,2.03,0.13,0.83,0.77);
 l.box(0xffffff,-4.79,0.55,2.5,0.049,0.12,0.25);
 l.box(0xffffff,-4.79,0.55,1.56,0.049,0.12,0.25);
 l.box(0xffbf40,-4.38,1.33,2.03,0.39,0.064,0.19);
 b.box(steel,skip.x,0.43,skip.z,2.14,0.16,1.51);
 b.box(0x29354a,skip.x,0.65,2.75,2.14,0.38,0.09);
 b.box(amber,skip.x,0.82,2.75,2.15,0.075,0.12);
 for(var i=0;i<5;i++)b.box(steel,-3.84+0.46*i,0.64,2.81,0.065,0.35,0.04);
 [-4.3,-3.01,-2.36].forEach(function(x){
  b.bar(ink,x,0.249,2.43,x,0.249,2.84,0.51,true);
  b.bar(steel,x,0.249,2.83,x,0.249,2.87,0.27,true);
  b.bar(concrete,x,0.249,2.86,x,0.249,2.88,0.14,true)
 });
 b.finish();l.finish();b=batch(S);l=batch(S,lamps);
 for(i=0;i<30;i++)b.bar(steel,1.56+0.24*i,0.11,3.05,1.56+0.24*i,0.11,4.48,0.14,true);
 b.box(ink,5.04,0.085,4.5,7.1,0.17,0.1);
 b.box(amber,5.04,0.14,4.55,7.1,0.06,0.04);
 /* Office, hoarding and the floodlight */
 b.box(0x273b57,0,0.34,-5.15,26,0.68,0.11);
 b.box(0xc69b41,0,0.67,-5.15,26,0.042,0.14);
 for(i=-10;i<=10;i++)b.box(0x172b47,i*0.95,0.39,-5.05,0.061,0.78,0.07);
 b.box(0x566981,-4.3,0.58,-3.05,2.15,1.16,1.16);
 b.box(0x1c2a3d,-4.3,1.15,-3.05,2.28,0.1,1.3);
 b.box(amber,-4.3,1.08,-2.45,2.17,0.05,0.05);
 b.box(ink,-4.28,0.65,-2.45,1.61,0.5,0.05);
 for(i=0;i<5;i++)l.box(0xffbf6c,-4.9+i*0.31,0.65,-2.41,0.26,0.38,0.04);
 b.box(steel,4.21,0.12,-1.87,0.72,0.24,0.64);
 b.bar(0x566981,4.21,0,-1.87,4.21,2.56,-1.87,0.092,true);
 for(i=0;i<3;i++)b.box(amber,4.21,0.43+i*0.78,-1.87,0.12,0.17,0.12);
 b.box(ink,4.21,2.56,-1.87,0.95,0.37,0.23);
 for(i=0;i<2;i++)l.box(0xffffff,3.99+i*0.44,2.56,-1.737,0.36,0.24,0.05);
 /* The foreground rail and the inspector's hard hat */
 for(i=-3;i<=3;i++){
  b.box(ink,0.71*i-0.8,0.255,5.07,0.09,0.51,0.09);
  b.box(concrete,0.71*i-0.8,0.49,5.07,0.09,0.055,0.09)
 }
 b.box(ink,-0.8,0.32,5.08,4.44,0.24,0.1);
 for(i=-7;i<=7;i++)b.box(amber,i*0.292-0.8,0.32,5.14,0.13,0.255,0.023,-0.49);
 var x=-1.47,z=2.31;
 b.box(ink,x-0.058,0.19,z,0.085,0.38,0.19);
 b.box(ink,x+0.058,0.19,z,0.085,0.38,0.19);
 b.box(amber,x,0.415,z,0.255,0.29,0.2);
 b.box(0xe9f3da,x,0.39,z,0.26,0.065,0.21);
 b.box(0x553826,x,0.605,z,0.16,0.16,0.17);
 b.bar(0xfaf9e7,x,0.66,z,x,0.79,z,0.26,true);
 b.box(0xffffff,x+0.035,0.67,z,0.31,0.035,0.26);
 b.box(ink,x+0.16,0.48,z,0.14,0.15,0.18,0.32);
 l.box(0xffffff,x+0.2,0.55,z+0.06,0.105,0.06,0.05);
 b.finish();l.finish()
})();
var torch=flare(S,-1.25,0.59,2.44,0.56,0xffdb8a);
/* The shaft of light crosses the fence and falls away as it reaches the ground. */
var shaft=new T.BufferGeometry(),beam=new T.MeshBasicMaterial({
 color:0xffdea3,transparent:true,vertexColors:true,depthWrite:false,blending:T.AdditiveBlending
});
shaft.setAttribute("position",new T.Float32BufferAttribute([3.85,2.55,-1.7,4.56,2.55,-1.7,-0.5,0,0.9,3.28,0,0.9],3));
shaft.setAttribute("color",new T.Float32BufferAttribute([1,1,1,1,1,1,0,0,0,0,0,0],3));
shaft.setIndex([0,2,1,1,2,3]);S.add(new T.Mesh(shaft,beam));

/* Each floor is two prefabricated rooms. The window recesses stay dark until the floor passes. */
var CX=-0.26,CZ=-0.12,YAW=-0.54,FH=0.96,RH=0.86,BW=1.28,DEPTH=1.86;
var tower=group(CX,0,CZ);tower.rotation.y=YAW;
var rooms=[],floors=[],glass=unlit(0x26384c),lit=unlit(0xffdb94);
var modulePaint=paint.clone(),fault=unlit(0xf33124),scrap=paint.clone();
scrap.color.setHex(0x92362a);
function room(){
 var p=group(0,0,0),b=batch(p,modulePaint),w=batch(p,glass);
 var wall=0xc6d1d8,frame=0x203047;
 b.box(wall,0,-0.43,0,1.25,0.86,1.83);
 b.box(frame,0,-0.41,0,1.263,0.56,1.845);
 b.box(0x536279,0,-0.765,0,1.26,0.08,1.84);
 b.box(0xe5ebed,0,-0.105,0,1.27,0.07,1.85);
 b.box(0x8c9cae,0,-0.005,0,1.12,0.024,1.65);
 [-1,1].forEach(function(s){
  b.box(wall,s*0.57,-0.44,0,0.134,0.73,1.87);
  b.box(wall,s*0.63,-0.44,0,0.04,0.73,0.12);
  for(var i=0;i<2;i++){
   var color=i===0?0xffbe7a:0xffe6be;
   w.box(color,(i-0.5)*0.46,-0.41,s*0.929,0.405,0.405,0.012);
   for(var j=0;j<2;j++)w.box(i===j?0xffcb85:0xfff3cf,s*0.639,-0.41,(i-0.5)*0.858+(j-0.5)*0.377,0.018,0.405,0.32)
  }
 });
 p.body=b.finish();p.windows=w.finish();
 /* Warm light near the ceiling falls away towards the sill. */
 var panes=p.windows.geometry.attributes;
 for(var i=0;i<panes.position.count;i++){
  if(panes.position.getY(i)>-0.41)panes.color.setXYZ(i,1,1,0.93)
  else panes.color.setXYZ(i,0.93,panes.color.getY(i)*0.81,panes.color.getZ(i)*0.62)
 }
 return p
}
function seat(which,floor){
 var x=(which-0.5)*BW;
 return {x:CX+x*Math.cos(YAW),z:CZ-x*Math.sin(YAW),y:(floor+1)*FH,angle:YAW}
}
function move(obj,p){
 obj.position.set(p.x,p.y,p.z);obj.rotation.set(0,p.angle,0)
}
function sign(label,fail){
 var node=document.createElement("span");node.className="job"+(fail?" fail":"");
 node.setAttribute("aria-hidden","true");node.textContent=label;box.appendChild(node);return node
}
var reject=sign("REJECTED",true);
var guide=new T.MeshBasicMaterial({transparent:true,opacity:0.68,color:0x99ecff,depthWrite:false,vertexColors:true});
var spillGeo=new T.PlaneGeometry(1,1);
function spill(y){
 var m=new T.MeshBasicMaterial({map:soft,color:0xff9f40,transparent:true,blending:T.AdditiveBlending,depthWrite:false});
 var front=new T.Mesh(spillGeo,m),side=new T.Mesh(spillGeo,m);
 front.position.set(0,y,0.965);front.scale.set(3.35,1.3,1);
 side.position.set(1.31,y,0);side.rotation.y=PI/2;side.scale.set(2.6,1.3,1);
 tower.add(front,side);return m
}
for(var f=0;f<3;f++){
 var slab=batch(tower),y=f*FH;
 slab.box(0x374963,0,y+0.029,0,2.7,0.058,2);
 slab.box(0xeff4f6,0,y+0.079,0,2.74,0.062,2.04);
 var plan=batch(tower,guide.clone());
 [-1,1].forEach(function(s){
  plan.box(0xffffff,0,y+FH,s*0.97,2.66,0.044,0.04);
  plan.box(0xffffff,s*1.32,y+FH,0,0.04,0.044,1.96);
  plan.box(0xc9f7ff,0,y+FH/2,s*0.97,0.024,FH,0.024);
  plan.box(0xc9f7ff,s*1.32,y+FH/2,0,0.024,FH,0.024);
  [-1,1].forEach(function(d){
   plan.box(0xffffff,s*1.32,y+FH/2,d*0.97,0.042,FH,0.042);
   plan.box(0xffffff,s*1.32,y+FH,d*0.97,0.088,0.088,0.088)
  })
 });
 var envelope=new T.Mesh(new T.BoxGeometry(2.62,FH,1.91),new T.MeshBasicMaterial({color:0x318cff,transparent:true,depthWrite:false}));
 envelope.position.y=y+FH/2;tower.add(envelope);
 floors.push({slab:slab.finish(),plan:plan.finish(),glass:envelope,light:spill(y+0.53),label:sign("JOB "+(11+f)+" · MERGED")});
 rooms.push(room(),room())
}
var cross=batch(rooms[3],unlit(0xfff8ea));
[-1,1].forEach(function(s){
 cross.bar(0xffffff,-0.245,-0.43-0.245*s,0.956,0.245,-0.43+0.245*s,0.956,0.105);
 cross.bar(0xffffff,0.667,-0.43-0.245*s,-0.245,0.667,-0.43+0.245*s,0.245,0.105)
});
var xMark=cross.finish(),replacement=room();
function band(){
 var p=new T.MeshBasicMaterial({color:0xc2ffe2,transparent:true,depthWrite:false});
 var b=batch(tower,p);
 [-1,1].forEach(function(s){
  b.box(0xffffff,0,0,s*1.05,2.81,0.06,0.055);
  b.box(0xffffff,s*1.405,0,0,0.055,0.06,2.13)
 });
 return b.finish()
}
var sweep=band(),wash=band();wash.scale.y=3.8;
var roof=batch(tower);
roof.box(0xe6edf2,0,2.93,0,2.72,0.1,2.02);
roof.box(0x8496a7,0,2.981,0,2.43,0.018,1.76);
roof.box(steel,-0.23,3.04,0.1,0.34,0.12,0.34);
var capstone=roof.finish();

/* Raise the staff and unfurl a folded amber flag with the same check as the signs. */
var flag=group(-0.5,2.98,-0.15),pole=batch(flag);
pole.box(ink,0,0.57,0,0.053,1.14,0.05);
pole.box(amber,0,1.17,0,0.09,0.09,0.09);pole.finish();
var cloth=group(0,1.12,0,flag),clothMat=unlit(0xffffff);
(function(){
 var b=batch(cloth,clothMat);
 for(var i=0;i<12;i++){
  var x=i*0.1+0.05;
  b.box(i<4?amber:i<7?0xe79900:i<10?0xffc42c:amber,x,-0.32,0,0.101,0.59,0.022);
  b.box(ink,x,-0.012,0,0.101,0.048,0.022);
  b.box(ink,x,-0.628,0,0.101,0.048,0.022)
 }
 b.box(ink,1.19,-0.32,0.015,0.04,0.62,0.022);
 b.box(ink,0.083,-0.32,0.018,0.068,0.59,0.016);
 b.bar(ink,0.41,-0.316,0.036,0.56,-0.465,0.036,0.082);
 b.bar(ink,0.51,-0.465,0.036,0.82,-0.16,0.036,0.082);
 b.finish()
})();
var fabric=cloth.children[0].geometry.attributes.position,rest=fabric.array.slice();
function wave(t){
 var u=t-DAWN;
 flag.visible=u>0.15;if(!flag.visible)return;
 flag.scale.y=0.01+0.99*ramp(u,0.15,0.72);
 cloth.scale.x=0.01+0.99*ramp(u,0.66,0.72);
 for(var i=0;i<fabric.count;i++){
  var x=rest[i*3],a=5*x-4*t;
  fabric.setY(i,rest[i*3+1]+x*0.058*Math.sin(a));
  fabric.setZ(i,rest[i*3+2]+x*0.094*Math.cos(a))
 }
 fabric.needsUpdate=true
}

/* Paint the distant town and the yard behind the geometry. Keep their detail fixed across resizes. */
var seed=27;
function rnd(){seed=seed*16807%2147483647;return seed/2147483647}
function mix(a,b,u){
 var r=lerp(a>>16,b>>16,u),s=lerp((a>>8)&255,(b>>8)&255,u),v=lerp(a&255,b&255,u);
 return "rgb("+Math.round(r)+","+Math.round(s)+","+Math.round(v)+")"
}
function rect(c,x,y,w,h){g.fillStyle=c;g.fillRect(x,y,w,h)}
function disc(c,x,y,r){g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()}
function polygon(c,points){
 g.fillStyle=c;g.beginPath();for(var i=0;i<points.length;i+=2)g.lineTo(points[i],points[i+1]);g.closePath();g.fill()
}
var daytime=[0x408ec9,0x88c8eb,0xffefd0,0x63849b,0x3f627c];
var sunset=[0x373979,0xe47577,0xffc264,0x8c5975,0x483e63];
var midnight=[0x040c25,0x173367,0x936b9e,0x243b62,0x102343];
var sunrise=[0x403975,0xfc7974,0xffd975,0xbd6e68,0x674663];
var morning=[0x5787be,0xffac80,0xffe6a3,0xa18a92,0x665d76];
function backdrop(t,n,warm){
 var hz=py(0,-5.65),s=scale/35,evening=t<START;
 var a=daytime,b=sunset,k=ramp(t,DAY-0.58,1.66);
 if(t>=DAY+1.08){a=sunset;b=midnight;k=ramp(t,DAY+1.08,1.28)}
 if(t>=DAWN-0.56){a=midnight;b=sunrise;k=ramp(t,DAWN-0.56,2.1)}
 if(t>=DAWN+1.54){a=sunrise;b=morning;k=ramp(t,DAWN+1.54,3.8)}
 var colors=a.map(function(c,i){return mix(c,b[i],k)});
 var bg=g.createLinearGradient(0,0,0,hz);bg.addColorStop(0,colors[0]);bg.addColorStop(0.61,colors[1]);bg.addColorStop(1,colors[2]);
 rect(bg,0,0,W,hz+2);
 g.save();g.beginPath();g.rect(0,0,W,hz+1);g.clip();
 seed=35;
 if(n>0){
  for(var i=0;i<70;i++){
   var x=rnd()*W,y=rnd()*hz*0.76,r=(0.32+rnd()*0.76)*s;
   g.globalAlpha=n*clamp(1.05-y/hz)*(0.77+0.21*Math.sin(t*1.8+i*7));
   disc("#fff6e3",x,y,r);
   if(i%11===1){
    rect("#fff",x-2.6*r,y-0.35*r,5.2*r,0.7*r);rect("#fff",x-0.35*r,y-2.6*r,0.7*r,5.2*r)
   }
  }
  g.globalAlpha=n;
  var m=clamp((t-START)/(DAWN-START)),mx=px(3.12+0.74*m),my=hz*(0.23-0.08*Math.sin(m*PI));
  glow(g,mx,my,51*s,"170,222,255",0.31);
  g.save();g.translate(mx,my);g.scale(s,s);g.rotate(-0.49);
  g.beginPath();g.arc(0,0,12,1.05,TAU-1.05);g.arc(11.9,0,12,-2.09,2.09,true);
  g.fillStyle="#fff6d8";g.fill();g.restore()
 }
 g.globalAlpha=1;
 var sunX=px(evening?2.45-0.55*clamp(t/START):2.43+0.34*ramp(t,DAWN,5));
 var sunY=hz*(evening?0.56+0.56*ramp(t,1.45,3.1):1.16-0.59*ramp(t,DAWN-0.25,4.35));
 if(evening||t>=DAWN){
  glow(g,sunX,sunY,(76+86*warm)*s,"255,198,85",0.78);
  glow(g,sunX,sunY,45*s,"255,238,167",0.84);
  disc("#fff6c9",sunX,sunY,17*s)
 }
 /* Long broken cloud banks, picked out by the low sun. */
 seed=235;
 for(i=0;i<12;i++){
  x=((rnd()*1.2-0.15)*W+0.9*s*t);y=(0.18+rnd()*0.73)*hz;
  var w=(34+75*rnd())*s,h=(3+rnd()*8)*s;
  g.globalAlpha=(0.25+0.32*rnd())*(1-0.91*n);
  polygon(mix(0xfffcf4,0xffbe80,warm),[x-w*0.2,y,x+w*0.23,y-h*0.42,x+w*0.36,y-h,x+w*0.63,y-h*0.87,x+w*0.82,y-h*0.25,x+w,y,x+w*0.6,y+h*0.17]);
  rect("#fff1cc",x-w*0.23,y+h*0.39,w*0.66,s)
 }
 g.globalAlpha=1;
 /* Haze separates the hills, the far roofs and the buildings next to the site. */
 seed=186;
 for(var row=0;row<3;row++){
  g.globalAlpha=row===0?0.36:row===1?0.74:1;
  var tone=colors[row===2?4:3];
  if(!row){
   var ridge=[-1,hz+1];
   for(x=-1;x<W+32;x+=30*s)ridge.push(x,hz-(30+18*rnd()+7*Math.cos(x*0.04))*s);
   ridge.push(W,hz+1);polygon(tone,ridge);continue
  }
  for(x=-7;x<W;){
   w=(9+rnd()*19)*s;h=(19+rnd()*rnd()*34+(row===1?9:0))*s;
   y=hz-h;rect(tone,x,y,w,h+1);
   if(rnd()<0.45)rect(tone,x+w*0.25,y-3*s,w*0.52,4*s);
   if(rnd()<0.23)rect(tone,x+w*0.69,y-10*s,s,11*s);
   if(row===2){
    for(var oy=4;oy<h/s-2;oy+=5)for(var ox=3;ox<w/s-2;ox+=5){
     var litWindow=rnd();if(litWindow>0.34)continue;
     g.globalAlpha=(0.07+0.9*n)*(litWindow<0.08?1:0.68);
     rect(litWindow<0.22?"#ffd98c":"#a1d9ff",x+ox*s,y+oy*s,2.2*s,2.24*s)
    }
    g.globalAlpha=1
   }
   x+=w+(rnd()*4-1)*s
  }
 }
 if(dark){g.globalAlpha=0.1;rect("#03142e",0,0,W,hz+1)}
 g.restore();
 yard(t,n,warm,hz);
 if(n>0)glow(g,px(1.75),base-12*s,60*s,"255,196,99",n*0.26)
}
function yard(t,n,warm,hz){
 var bed=g.createLinearGradient(0,hz,0,H);
 bed.addColorStop(0,mix(0x697b86,0x192844,n));
 bed.addColorStop(0.43,mix(0xb9b5a7,0x344765,n));
 bed.addColorStop(1,mix(0x67727b,0x101a2d,n));
 rect(bed,0,hz,W,H-hz);
 g.save();g.translate(W/2,base);g.scale(scale,tilt*scale);
 /* Expansion joints, paint and tyre marks on the apron */
 for(var i=-5;i<=5;i++){
  rect("#0a1a342e",i*1.68,-5.1,0.02,12);rect("#0a1a3426",-9,i*1.7,18,0.037)
 }
 rect("#1b2b4140",-8,1.5,6.2,0.17);rect("#1b2b4140",-8,2.62,6.2,0.17);
 rect("#fbb401b0",1.55,2.77,5,0.092);
 for(i=-5;i<=5;i++)rect("#fbe7ae9c",i*1.03,4.91,0.46,0.08);
 if(n>0){
  glow(g,2,0.7,4.25,"255,189,102",n*0.75);
  glow(g,-0.56,1.22,2.1,"255,182,77",n*ramp(t,START+LAND,1)*0.47);
  glow(g,-4.04,-1.7,1.94,"255,179,72",n*0.65);
  glow(g,-1.27,1.9,1.22,"255,198,88",n*0.57)
 }
 if(warm>0)glow(g,2.7,-2.3,7,"255,158,75",warm*0.48);
 /* Cast shadows extend towards the viewer. */
 g.globalAlpha=0.26;
 polygon("#0d1931",[MX-0.24,MZ,MX+0.24,MZ,MX+1.5,6,MX+0.5,6]);
 var built=ramp(t,START+0.5,1.5)+ramp(t,starts[1]+0.5,1.5)+ramp(t,starts[2]+0.5,1.5);
 if(built)polygon("#0a1732",[-1.85,0.06,1.36,-0.26,1.52-built*0.36,1+built*0.91,-1.29-built*0.45,0.76+built*0.9]);
 g.globalAlpha=1;
 function shade(x,z,w,d){
  g.save();g.translate(x,z);g.scale(w,d);
  glow(g,0,0,1.04,"4,10,23",0.85);g.restore()
 }
 shade(MX,MZ,1.44,1.18);shade(-3.41,2.07,2.96,1.32);shade(-4.38,-2.62,1.95,0.63);
 shade(3.55,3.76,3.12,1.33);shade(-1.47,2.34,0.48,0.43);shade(4.21,-1.87,1.08,0.96);
 shade(CX,CZ,2.82,2.55);
 g.translate(CX,CZ);g.rotate(-YAW);
 rect("#1e3048",-1.42,-1.09,2.84,2.18);
 rect(mix(0x97b5c5,0x536683,n),-1.38,-1.05,2.76,2.1);
 if(t<START){
  for(i=-3;i<=3;i++){
   rect("#dcefff99",i*0.4,-1,0.015,2);rect("#dcefff99",-1.34,i*0.32,2.68,0.016)
  }
 }
 g.restore()
}

/* Lift clear before slewing. Let the load trail the trolley, then settle before it touches down. */
var park={x:-2.19,z:-1.22,y:2.91,angle:0},lineEnd=vec(0,0,0);
function travel(from,to,u,top,load){
 u=clamp(u);
 var start=Math.atan2(from.z-MZ,from.x-MX),end=Math.atan2(to.z-MZ,to.x-MX);
 var r0=Math.hypot(from.x-MX,from.z-MZ),r1=Math.hypot(to.x-MX,to.z-MZ);
 var k=ramp(u,0.2,0.6),a=lerp(start,end,k),r=lerp(r0,r1,k);
 var x=MX+Math.cos(a)*r,z=MZ+Math.sin(a)*r;
 var y=lerp(lerp(from.y,top,ramp(u,0,0.34)),to.y,ramp(u,0.69,0.31));
 var swing=Math.sin((u-0.18)*TAU*1.65)*ramp(u,0.16,0.2)*(1-ramp(u,0.66,0.34));
 var dx=(from.x-to.x)*0.043*swing,dz=(from.z-to.z)*0.039*swing;
 var yaw=lerp(from.angle,to.angle,ramp(u,0.15,0.7))-0.07*swing;
 boom.rotation.y=-a;trolley.position.x=r;
 grip.position.set(x+dx,y,z+dz);grip.rotation.set(0,yaw,dx*0.32,"ZXY");
 if(load){load.position.copy(grip.position);load.quaternion.copy(grip.quaternion)}
 for(var i=0;i<2;i++){
  var cord=cables[i],offset=i?0.068:-0.068;
  lineEnd.set(offset,0.56,0).applyQuaternion(grip.quaternion).add(grip.position);
  var length=Math.hypot(x+offset-lineEnd.x,ARM-0.08-lineEnd.y,z-lineEnd.z);
  cord.position.set((x+offset+lineEnd.x)/2,(ARM-0.08+lineEnd.y)/2,(z+lineEnd.z)/2);
  lineEnd.set(x+offset-lineEnd.x,ARM-0.08-lineEnd.y,z-lineEnd.z);
  cord.quaternion.setFromUnitVectors(vertical,lineEnd.normalize());cord.scale.set(0.026,length,0.026)
 }
}
function queue(p,t){
 p.visible=t>0;if(!p.visible)return;
 move(p,pickup);p.position.x=lerp(W/(2*scale)+1.2,pickup.x,ease(t/1.1))
}
function label(node,u){
 node.style.visibility=u>0?"visible":"hidden";
 if(u>0)node.style.opacity=String(u)
}
function inspect(y,u,pass){
 var v=Math.sin(PI*clamp(u));
 sweep.visible=wash.visible=v>0;
 if(!sweep.visible)return;
 sweep.position.y=y+u*FH;wash.position.y=sweep.position.y-0.113;
 sweep.material.color.setHex(pass?0x9cffac:0x9adfff);
 wash.material.color.copy(sweep.material.color);
 sweep.material.opacity=v;wash.material.opacity=0.37*v
}
function build(t,n){
 var job=t<START?-1:t<starts[1]?0:t<starts[2]?1:t<DAWN?2:3;
 var active=job>=0&&job<3?t-starts[job]:0;
 caption(t,job<0?(t<DAY?0:1):job+2);
 xMark.visible=false;sweep.visible=wash.visible=false;label(reject,0);
 capstone.visible=t>=DAWN-SIGN;wave(t);
 if(job<0)travel(park,pickup,ramp(t,DAY+0.29,EVE-0.29),3.1);
 if(job===3)travel(park,park,0,3.1);
 for(var i=0;i<3;i++){
  var dt=t-starts[i],floor=floors[i],mid=i===1,done=mid?FIX:LAND,ok=dt-done;
  var left=rooms[i*2],right=rooms[i*2+1],A=seat(0,i),B=seat(1,i),top=2.41+i*0.54;
  var plan=job<0?ramp(t,0.04+i*0.52,0.8):job===i?1-ramp(dt,LAND-0.54,0.6):0;
  floor.plan.visible=floor.glass.visible=plan>0;
  floor.plan.material.opacity=(job<0?1:0.68)*plan;
  floor.glass.material.opacity=(job<0?0.35:0.13)*plan;
  floor.slab.visible=dt>=0;
  /* Clear the signs while the next load passes in front of them. */
  var readable=1;
  if(i<job&&job<3)readable=1-ramp(active,-0.23,0.23)+ramp(active,LAND-0.51,0.31);
  if(job===1&&i===0)readable*=1-ramp(active,DROP+0.07,0.33)+ramp(active,FIX-0.52,0.34);
  label(floor.label,ramp(ok,SCAN-0.03,0.25)*readable);
  floor.light.opacity=n*0.52*ramp(ok,SCAN*0.59,0.34);
  floor.light.visible=floor.light.opacity>0;
  left.windows.material=right.windows.material=ok>=SCAN*0.59?lit:glass;
  if(mid){
   replacement.windows.material=right.windows.material;replacement.visible=false;
   right.windows.visible=true;right.body.material=modulePaint
  }
  if(dt<0){
   queue(left,i?dt+SIGN+SCAN+0.22:2);right.visible=false;continue
  }
  left.visible=true;move(left,A);
  queue(right,dt-0.73);
  if(dt>=LIFT+BACK){right.visible=true;move(right,B)}
  if(dt<LIFT)travel(pickup,A,dt/LIFT,top,left);
  else if(dt<LIFT+BACK)travel(A,pickup,(dt-LIFT)/BACK,top);
  else if(dt<LAND)travel(pickup,B,(dt-LIFT-BACK)/LIFT,top,right);
  if(mid&&dt>=LAND){
   queue(replacement,dt-LAND-0.21);
   if(dt<FAIL){inspect(i*FH,(dt-LAND)/SCAN,false);travel(B,B,0,top)}
   else{
    right.windows.visible=false;right.body.material=dt<DROP?fault:scrap;
    xMark.visible=dt<DROP;
    label(reject,ramp(dt,FAIL,0.12)*(1-ramp(dt,REMOVE+0.44,0.3)));
    if(dt<DROP)travel(B,skip,(dt-REMOVE)/(DROP-REMOVE),top,right);
    else{
     move(right,skip);
     if(dt<FETCH)travel(skip,pickup,(dt-DROP)/(FETCH-DROP),3.06);
     else if(dt<FIX)travel(pickup,B,(dt-FETCH)/(FIX-FETCH),top,replacement);
     else move(replacement,B)
    }
   }
  }
  if(ok>=0&&i===job){
   if(ok<SCAN)inspect(i*FH,ok/SCAN,true);
   travel(B,i===2?park:pickup,(ok-0.09)/(SCAN+SIGN-0.09),top)
  }
 }
}
var sun=new T.Color(),blue=new T.Color(),whiteDay=new T.Color(0xfff0d7);
function light(t,n,warm){
 fill.color.copy(sun.setHex(0xcbe5ff)).lerp(blue.setHex(0x7b9ee9),n);
 fill.intensity=(dark?0.62:0.74)-0.1*n;
 key.color.copy(whiteDay).lerp(sun.setHex(0xffab68),warm).lerp(blue.setHex(0x9ebdff),n);
 key.intensity=0.68-0.28*n;
 rim.color.copy(sun.setHex(0x98caff)).lerp(blue.setHex(0xffbd70),warm);
 rim.intensity=0.34+0.35*warm+0.03*n;
 flood.intensity=1.36*n;
 cranePaint.color.setRGB(1+0.38*n,1+0.31*n,1+0.08*n);
 cranePaint.emissive.setHex(0xf88700).multiplyScalar(0.03+0.4*n);
 modulePaint.emissive.setHex(0x394765).multiplyScalar(0.21*n);
 lamps.color.setHex(0x87a9c5).lerp(sun.setHex(0xfff8d8),n);
 lit.color.setHex(0x597c96).lerp(sun.setHex(0xfff1cc),0.22+0.78*n);
 cab.color.setHex(0x5482a4).lerp(sun.setHex(0xffeb9c),n);
 ropeMat.color.setHex(0x172843).lerp(sun.setHex(0xe4eeff),n);
 beam.opacity=0.25*n;lampGlow.opacity=0.95*n;headGlow.opacity=0.63*n;
 torch.opacity=n*(0.6+0.3*Math.sin(t*3));
 redLight.opacity=Math.pow(Math.max(0,Math.cos(t*4.4)),6);
 beacon.color.setHex(redLight.opacity>0.26?0xff5634:0x9d291e)
}

/* Place signs at the right edge of their floor. Leave room for all three on narrow screens. */
function signs(){
 var width=floors[0].label.offsetWidth,right=px(1.31),gap=W-right-6;
 var zoom=Math.min(1,(gap-5)/width,scale*up*FH/23);
 function place(node,i){
  var x=Math.round(W/2+Math.min(5.12*scale,W/2-6)-width*zoom);
  node.style.left=x+"px";node.style.top=Math.round(py((i+0.5)*FH,-0.14)-10)+"px";
  node.style.transform="scale("+zoom+")";node.style.setProperty("--lead",Math.max(0,(x-right)/zoom)+"px")
 }
 floors.forEach(function(f,i){place(f.label,i)});place(reject,1)
}
var still=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)");
var visible=!window.IntersectionObserver,frame=0,last=0,elapsed=0,skyTime=-1;
function draw(){
 if(!W||!H)return;
 var t=still&&still.matches?DAWN+3.85:elapsed%LOOP;
 var n=ramp(t,DAY+0.32,EVE-0.15)*(1-ramp(t,DAWN-0.36,2.52));
 var warm=ramp(t,DAY-0.6,1.52)*(1-ramp(t,DAY+0.94,1.24))+ramp(t,DAWN-0.51,1.75)*(1-0.59*ramp(t,DAWN+1.6,3.7));
 /* At night only the stars, clouds and shadows change in the backdrop. */
 if(n<1||Math.abs(t-skyTime)>1/18){backdrop(t,n,warm);skyTime=t}
 light(t,n,warm);build(t,n);R.render(S,C);
 box.style.setProperty("--fade",String(1-ramp(t,0,0.34)+ramp(t,LOOP-0.48,0.48)))
}
function step(now){
 if(still&&still.matches){frame=0;play();return}  /* reduced motion switched on mid-run: settle on the still frame */
 frame=0;if(last)elapsed+=(now-last)/1000;last=now;
 draw();frame=requestAnimationFrame(step)
}
function play(){
 if(!visible||document.hidden||(still&&still.matches)){
  cancelAnimationFrame(frame);frame=0;last=0;
  if(visible&&!document.hidden)draw()
 }else if(!frame)frame=requestAnimationFrame(step)
}
function size(){
 W=box.clientWidth;H=box.clientHeight;if(!W||!H)return;
 var dp=Math.min(2,window.devicePixelRatio||1);R.setPixelRatio(Math.max(1.5,dp));R.setSize(W,H,false);
 sky.width=Math.round(W*dp);sky.height=Math.round(H*dp);g.setTransform(dp,0,0,dp,0,0);
 scale=Math.min(W/10.43,H/7.9);base=H/2+2.23*scale;
 C.right=W/(2*scale);C.left=-C.right;C.top=H/(2*scale);C.bottom=-C.top;C.updateProjectionMatrix();
 signs();skyTime=-1;if(visible)draw()
}
function repaint(){dark=isDark();skyTime=-1;if(visible&&!frame)draw()}
function watch(mq,fn){if(mq.addEventListener)mq.addEventListener("change",fn);else mq.addListener(fn)}
dark=isDark();size();play();
if(document.fonts)document.fonts.ready.then(signs);
new MutationObserver(repaint).observe(root,{attributes:true,attributeFilter:["data-theme"]});
if(still){watch(still,play);watch(matchMedia("(prefers-color-scheme: dark)"),repaint)}
if(window.IntersectionObserver)new IntersectionObserver(function(es){visible=es[0].isIntersecting;play()}).observe(box);
document.addEventListener("visibilitychange",play);
if(window.ResizeObserver)new ResizeObserver(size).observe(box);else window.addEventListener("resize",size)
})();</script>"""

THREE_JS = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>'


def share_tags(rel: str, title: str, description: str) -> str:
    """Canonical link plus Open Graph and Twitter tags, so a shared link shows a title, a line and the card.
    `rel` is the page's path under docs/; the front page is the site root."""
    url = SITE_URL + ("" if rel == "index.html" else rel)
    return (f'<link rel="canonical" href="{url}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="Topping Out">'
            f'<meta property="og:url" content="{url}"><meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(description)}">'
            f'<meta property="og:image" content="{SITE_URL}{OG_CARD}"><meta property="og:image:width" content="1200">'
            f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="Topping Out: Stop babysitting agents. Get the proof.">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}">'
            f'<meta name="twitter:description" content="{esc(description)}"><meta name="twitter:image" content="{SITE_URL}{OG_CARD}">')


SHARE_MARK = "<!--share-->"


def readme_lead() -> str:
    """The README's opening: its bold lead line and the evidence line under it, as plain text for llms.txt."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^\*\*(.+?)\*\*\s*\n\s*\n([^\n]+)", text, re.M)
    if not m:
        raise SystemExit("build_site: README.md no longer opens with a bold lead and an evidence line (llms.txt reads them)")
    plain = lambda t: re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t.strip())   # a Markdown link keeps only its words
    return plain(m.group(1)) + " " + plain(m.group(2))


def site_json_ld(description: str) -> str:
    """schema.org SoftwareSourceCode for the front page."""
    data = {"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": "Topping Out",
            "description": description, "url": SITE_URL.rstrip("/"),
            "codeRepository": "https://github.com/" + INSTALL["repo"], "license": "https://opensource.org/licenses/MIT",
            "programmingLanguage": ["JavaScript", "Python"], "author": {"@type": "Person", "name": "Kai Thought Architect"}}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def memmap_html() -> str:
    """Nothing is lost: the site in cutaway with a card per part. Drawn on the front page and on the Logbook sheet."""
    F = FRONT
    band = {"now": "ses", "next": "ses", "project": "job", "forever": "perm", "tool": "tool", "process": "job"}
    nmem = len(F["memory"])
    diag = {"logbook": ("See the Logbook graph", LOGBOOK_GRAPH), "card": ("See the six steps", CARD_PRESS)}
    cards = "".join(f'<article class="mem{' tl' if sc in ('tool', 'process') else ''}" data-m="{k}" id="mem-{k}"><div class="mh"><span class="chip b-{band[sc]}">{"A Logbook tool" if sc == "tool" else "How a card is made" if sc == "process" else "Lasts: " + esc(last.lower())}</span><span class="mn">{i} / {nmem}</span></div>'
                    f'<h3>{esc(nm)}</h3><code>{esc(path)}</code><p>{inline(what)}</p>'
                    f'<dl><dt>{"When" if sc == "tool" else "Who" if sc == "process" else "Written by"}</dt><dd>{inline(wr)}</dd><dt>{"Note" if sc == "tool" else "Never" if sc == "process" else "Read by"}</dt><dd>{inline(rd)}</dd></dl>'
                    + (f'<div class="mx" data-title="{esc(nm)}"><button type="button" class="mdiag">{diag[k][0]} &rarr;</button><div class="mxb">{diag[k][1]}</div></div>' if k in diag else "") + '</article>'
                    for i, (k, nm, path, what, wr, rd, last, sc) in enumerate(F["memory"], 1))
    tourcard = ('<article class="mem tour" hidden><div class="mh"><span class="chip b-job">Follow one lesson</span><span class="tn"></span></div><h3></h3><p></p>'
                '<div class="mnav"><button type="button" data-next>Next &rarr;</button></div></article>')
    return (f'<div class="memmap" id="memmap"><div class="cutw"><div class="cutsc">{CUTAWAY}</div><p class="taphint" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V10m0-1.5a1.5 1.5 0 0 1 3 0V10m0-.5a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1a6 6 0 0 1-4.6-2.2L4 15.5a1.6 1.6 0 0 1 2.4-2L9 15.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg><span class="thd">Click any outlined part to see inside</span><span class="thm">Tap any part &middot; swipe for more</span></p><div class="hint"><button type="button" data-tour aria-pressed="false">&#9654; Follow one lesson</button><span class="h0">in {len(MEMORY_TOUR)} steps, from the job that learns it to a firm rule</span><span class="h1">or tap any part of the drawing to see what it keeps and who reads it</span></div></div>'
            f'<div class="mems"><div class="mstack">{cards}{tourcard}</div><div class="mnav"><button type="button" data-go="-1">&larr; Previous</button><button type="button" data-go="1">Next &rarr;</button></div></div></div>')


def memmap_css() -> str:
    """The cutaway's styles, cut from FRONT_CSS by its own comment lines so the two pages never drift apart."""
    a, b = "/* nothing is lost: one session hands the next four things */", "/* the route: the plan runs once per project"
    if a not in FRONT_CSS or b not in FRONT_CSS:
        raise SystemExit("build_site: FRONT_CSS lost the comment lines around the cutaway's styles")
    return FRONT_CSS[FRONT_CSS.index(a):FRONT_CSS.index(b)]


# ---------- the Logbook sheet (06), in the Order of works' language ----------
# A moment's small drawing, 24 by 24, in the step icons' line weight
LG_ICONS = {
    "write": '<rect x="4" y="3" width="13" height="18" fill="#FFFDF6" stroke="#101316" stroke-width="1.8"/><rect x="4" y="3" width="13" height="5" fill="#FBB401" stroke="#101316" stroke-width="1.8"/><path d="M7 12h7M7 15.5h7" stroke="#101316" stroke-width="1.4"/><path d="M19 13v8M15 17h8" stroke="#101316" stroke-width="2.2"/>',
    "link": '<rect x="2" y="4" width="8" height="7" fill="#FBB401" stroke="#101316" stroke-width="1.8"/><rect x="14" y="13" width="8" height="7" fill="#9CC6F5" stroke="#101316" stroke-width="1.8"/><path d="M10 7.5h4.5v5" fill="none" stroke="#101316" stroke-width="1.8"/><path d="M12 11l2.5 2.5L17 11" fill="none" stroke="#101316" stroke-width="1.8"/>',
    "load": '<path d="M3 13h5l1.5 3h5L16 13h5v7H3Z" fill="#8C949A" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/><rect x="8" y="3" width="8" height="8" fill="#FBB401" stroke="#101316" stroke-width="1.8"/><path d="M10 6h4M10 8.5h3" stroke="#101316" stroke-width="1.2"/>',
    "check": '<rect x="3" y="3" width="13" height="17" fill="#FFFDF6" stroke="#101316" stroke-width="1.8"/><path d="M6 8h7M6 11.5h5" stroke="#101316" stroke-width="1.4"/><circle cx="16" cy="16" r="5.5" fill="#3FAE6A" stroke="#101316" stroke-width="1.8"/><path d="M13.4 16l1.9 1.9 3.3-3.6" fill="none" stroke="#101316" stroke-width="1.8"/>',
    "catch": '<rect x="3" y="12" width="12" height="8" fill="#C8A46A" stroke="#101316" stroke-width="1.8"/><rect x="6" y="7" width="12" height="8" fill="#D9B97E" stroke="#101316" stroke-width="1.8"/><rect x="14" y="3" width="7" height="9" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M16 6h3M16 8.5h3" stroke="#101316" stroke-width="1.1"/>',
    "dream": '<path d="M15 3.5a8.5 8.5 0 1 0 5.5 14.5a7 7 0 1 1-5.5-14.5Z" fill="#F4E9C8" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/><path d="M15 8h4.5l-4.5 4.500h4.5" fill="none" stroke="#101316" stroke-width="1.5"/>',
    "archive": '<rect x="3" y="4" width="18" height="5" fill="#C8A46A" stroke="#101316" stroke-width="1.8"/><path d="M4.500 9h15v11h-15Z" fill="#D9B97E" stroke="#101316" stroke-width="1.8"/><path d="M9.500 13h5" stroke="#101316" stroke-width="2"/>',
    "rule": '<rect x="2" y="13" width="20" height="8" fill="#9AA29C" stroke="#101316" stroke-width="1.8"/><path d="M5 17h14" stroke="#101316" stroke-width="1.3" stroke-dasharray="1 3" stroke-linecap="round"/><rect x="8" y="3" width="8" height="6" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M12 9v4M10 11.200l2 2 2-2" fill="none" stroke="#101316" stroke-width="1.6"/>',
}
# Their life, in the order it happens to a card. Each moment: (key, icon, title, the Order of works steps it falls in, the words
# beside the step chips, its skills, the owner's word or "", what happens, the files it writes, a note).
# A file: (name, where, what it is, who: "s" the session running the job, "y" the session on the owner's word).
# {N}, {LIVE}, {KEEP}, {CATCH}, {DAYS} and {LINKS} are filled from the skills' own numbers; LG_FACTS says where each comes from.
LG_LIFE = [
    ("made", "A card is made", "A lesson is written down while the job that learned it is still open.", [
        ("written", "write", "Written", ["Close"], "or any time, with /f-card", ["f-signoff", "f-card"],
         "/f-card shows you the card and waits for your yes. Cards written at a close need no word: they are the foreman's records.",
         "At every close the session goes through the job's key discoveries, its reviews, its inspections and the dev report's learnings, and writes only the lessons that will last, each with its evidence. A routine job may get no card. Mid-job, `/f-card` files one lesson: it looks for a twin, scores the card, shows it to you, and waits.",
         [("entries/<kind>/<ID>.md", "foreman/logbook/", "The card: one file, from its kind's template, with its evidence and the job it came from.", "s")], ""),
        ("indexed", "link", "Indexed and linked", ["Close"], "in the same pass as the card", ["f-signoff", "f-card"], "",
         "A card isn't in the Logbook until the index lists it. It gets a row there, and each card it relates to gets a typed link: {LINKS}. The counts are recounted from the card files, never by adding one.",
         [("logbook_index.md", "foreman/logbook/", "A row: the card's id, a summary, its impact, how sure it is, and its job.", "s"),
          ("logbook_links.md", "foreman/logbook/", "One line per link: from, type, to.", "s")], ""),
    ]),
    ("next", "The next job", "It starts with the cards that apply, each one checked against the repo.", [
        ("loaded", "load", "Loaded", ["Start the shift"], "every job", ["f-shift", "f-search"], "",
         "A fresh session remembers nothing. Before any work it searches the Logbook for the job's area: its module, the ticket's terms, the risks the handover names. It reads the matching cards in full, CRITICAL and HIGH first, and lists them in its first reply as the cards in force.",
         [], "Nothing is written. A card never overrides RULES.md: where one disagrees with a rule, the session says so."),
        ("checked", "check", "Checked against the repo", ["Start the shift"], "every job", ["f-shift"], "",
         "A card was true when it was written; a job since may have moved what it names. For each card in force that names a file, a command, a setting or a behaviour, the session checks that one claim now, with a search, a read or a run. The card is marked holds, stale, or a principle with nothing in the repo to check. A stale card stays listed, but the job follows the repo. A card that held in the last {DAYS} days is not checked again.",
         [("checked:", "the card's front matter", "`checked: <date> holds`, or `stale:` and what changed. One line, replacing the last one.", "s")], ""),
    ]),
    ("upkeep", "Upkeep", "The Logbook looks after itself at every close, with no input from you.", [
        ("caught", "catch", "Caught up", ["Close"], "every close", ["f-signoff", "f-catchup"], "",
         "Every close looks for finished jobs that no card names and writes their cards, {CATCH} jobs per close at most, oldest first. A job is looked at once: it gets its cards, or it warranted none, or its evidence could not be verified and it is listed for you.",
         [("upkeep.md", "foreman/logbook/", "One line per close, even when nothing was due: the jobs looked at, the cards written, the dream, the archive and the distill preview.", "s")], ""),
        ("dreamed", "dream", "Dreamed", ["Close"], "every {N}th close", ["f-dream"], "",
         "Every {N}th close (the repo profile sets the number) the cards are read against the jobs since the last dream. Two cards with the same lesson are merged. A card whose evidence was overturned is marked superseded. A stale card is updated when the new evidence is a file or a command anyone can run again. A CRITICAL card, a contradiction that needs judgement, and retiring a stale card are left for you.",
         [("archived/dreams/<id>/", "foreman/logbook/", "The proposal, a manifest that reverses every change, and a copy of each retired card.", "s")],
         "Typed by hand, /f-dream is a dry run: it changes no card until you say."),
        ("archived", "archive", "Archived", ["Start the shift", "Close"], "past {LIVE} live cards", ["f-archive", "f-archive-search"], "",
         "Past {LIVE} live cards the Logbook is thinned. Each card is scored by its links and how recent it is; {KEEP} stay live as index cards, and every ruled-out card stays too. Every card is copied and each copy's hash is checked before a live card is removed. `/f-archive-search` still finds an archived card, and a restore puts a whole archive back.",
         [("archived/<NNN>/", "foreman/logbook/", "The batch: a manifest with a hash for every file, every card, and the index and links as they were.", "s"),
          ("logbook_index.md, logbook_links.md", "foreman/logbook/", "Rebuilt for the cards that stayed.", "s")],
         "Typed by hand, /f-archive is a dry run first, and moves cards only on your word."),
    ]),
    ("rule", "A rule", "A lesson that keeps coming back becomes a firm rule, and only on your word.", [
        ("distilled", "rule", "Distilled into a rule", ["Close"], "a preview every {N}th close", ["f-distill"],
         "You approve the exact rules. Until then nothing is written to your instructions, RULES.md or a playbook.",
         "The best cards are scored and turned into short NEVER and ALWAYS rules. A lesson about your product goes to the repo's own instructions; a lesson about the method goes to RULES.md or a playbook. For each one it first asks whether a check could carry it instead of words: a test, a lint, a type, a script. A product check becomes a job on the board.",
         [("DISTILL-PREVIEW.md", "the day folder", "The proposed rules, where each would go, and the checks proposed. It changes nothing.", "s"),
          ("AGENTS.md or CLAUDE.md", "your repo's own instructions", "Product lessons, merged into the NEVER and ALWAYS sections.", "y"),
          ("RULES.md, the playbooks", "the Topping Out package", "Method lessons, shown to you as a diff first.", "y"),
          ("distilled:", "the card's front matter", "The date, and where the lesson went.", "y")], ""),
    ]),
]
# The tools, by what they do to a card: (group, its line, [(skill, in a job, by hand, steps, the words beside the chips, needs the owner's word)])
LG_TOOLS = [
    ("Write", "Three skills write cards.", [
        ("f-signoff", "Every close: writes the job's cards, brings the index and links up to date, then runs the upkeep.", "", ["Close"], "", False),
        ("f-card", "Mid-job, when the session learns something that will last.", "Any time, no job needed. One card per run: it shows you the card and waits for your yes.", [], "Any time", True),
        ("f-catchup", "Every close: up to {CATCH} finished jobs that no card names, oldest first.", "To seed a Logbook from many finished jobs at once. It shows the gap and waits for your yes.", ["Close"], "", False),
    ]),
    ("Read", "Four skills read them.", [
        ("f-shift", "Every job start: finds the cards for the job's area, lists them as the cards in force, and checks each against the repo.", "", ["Start the shift"], "", False),
        ("f-search", "Used by the job start to load the cards, by the close to avoid a twin, and by the survey to find what was ruled out.", "Any time: keywords, #tag, @cluster or type:insight. Live cards only, {HITS} results at most.", ["Shape the idea", "Start the shift", "Close"], "", False),
        ("f-archive-search", "", "When /f-search finds nothing and the lesson may be older than the last archive. Archived cards only.", [], "Any time", False),
        ("f-context", "", "Arriving at a repo cold, or before re-planning. Read-only, and it costs more than a search: at a job start /f-shift already loads the cards.", [], "Any time", False),
    ]),
    ("Keep", "Three skills keep the Logbook small and true.", [
        ("f-dream", "Every {N}th close: merges twins, marks superseded cards and updates stale ones. Only what its guards allow, never a CRITICAL card.", "Any time. A dry run first: it changes cards only when you say.", ["Close"], "every {N}th", False),
        ("f-archive", "Past {LIVE} live cards, and it runs through by itself: at a job start, after /f-card writes a card, and once at the end of a close.", "A dry run first: it moves cards only on your word.", ["Start the shift", "Close"], "past {LIVE}", False),
        ("f-distill", "Every {N}th close: a preview only, saved in the day folder.", "Shows the exact rules and where each would go. Nothing is written until you approve them.", ["Close"], "every {N}th", True),
    ]),
]
# The front matter every card carries: field -> (what it holds, the skill that writes it, the step, who: "s" session, "y" on the owner's word).
# The build checks these against the three templates' own front matter.
LG_FIELDS = {
    "id": ("The card's name: its kind, the date, and two to four words. `INSIGHT_20260220_REAIMED_PROBE_HIDES_GAP`.", "", "", "s"),
    "type": ("INSIGHT, METHOD or BUILD.", "", "", "s"),
    "created": ("The day it was written.", "", "", "s"),
    "job": ("The finished job it came from, by its path in `foreman/completed-jobs/`. A card from `/f-card` has none.", "f-signoff", "Close", "s"),
    "session": ("The session it came from, or `conversation-<date>` when there was none.", "", "", "s"),
    "cluster": ("The area of your product. The list is your repo's own: it grows from its cards, and a new Logbook starts with four.", "", "", "s"),
    "checked": ("The last check against the repo: the date, then holds, or stale and what changed.", "f-shift", "Start the shift", "s"),
    "tags": ("Three to six keywords. `ruled-out` marks a deliberate no.", "", "", "s"),
    "impact": ("CRITICAL, HIGH, MEDIUM or LOW.", "", "", "s"),
    "confidence": ("INSIGHT only. How sure, from its evidence.", "", "", "s"),
    "success_rate": ("METHOD only. How well it has worked.", "", "", "s"),
    "scope": ("BUILD only. How long the job took.", "", "", "s"),
    "distilled": ("Once it has become a rule: the date, and where the lesson went.", "f-distill", "", "y"),
}
# The Logbook's own folder, row by row: tree name -> (the skills that write it, the steps, the words beside the chips). The names must be
# SETUP.md's tree; "holds" comes from the tree, and "Install" from install.mjs.
LG_FILES = {
    "logbook_index.md": (["f-signoff", "f-card"], ["Close"], "with every card"),
    "logbook_links.md": (["f-signoff", "f-card"], ["Close"], "with every card"),
    "entries/": (["f-signoff", "f-card", "f-catchup"], ["Close"], "or any time"),
    "insights/": ([], [], ""), "methods/": ([], [], ""), "builds/": ([], [], ""),
    "archived/": (["f-archive", "f-dream"], ["Start the shift", "Close"], "past {LIVE}, or every {N}th close"),
    "upkeep.md": (["f-signoff"], ["Close"], "every close"),
    "sessions/": ([], [], "No step writes here"),
    "ARCHIVE-SYSTEM.md": ([], [], ""), "archive_cards.py": ([], [], ""), "README.md": ([], [], ""),
}
# Named by the Logbook's skills, kept outside its folder: (path, what, skills, step or "", words, who, source file, the words that must be in it)
LG_OUTSIDE = [
    ("<day folder>/DISTILL-PREVIEW.md", "The rules a distill would write, and the checks it proposes. A preview: it changes nothing.", ["f-distill"], "Close", "every {N}th close", "s",
     "skills/f-distill/SKILL.md", "DISTILL-PREVIEW.md"),
    ("the dev report", "Its Logbook upkeep line: what this close caught up, dreamed, archived and previewed, and anything owed to you.", ["f-signoff"], "Close", "", "s",
     "templates/DEV-REPORT.md", "| Logbook upkeep |"),
    ("foreman/completed-jobs/<YYYY-MM>/", "The finished jobs. A card's `job:` line points here, and the catch-up reads them.", ["f-signoff"], "Close", "", "s",
     "skills/f-signoff/SKILL.md", "foreman/completed-jobs/<YYYY-MM>/JOB_<date>_<slug>.md"),
    ("foreman/REPO-PROFILE-<product>.md", "Its row \"Logbook upkeep every\": how many closes between dreams. It also names your repo's own instructions file.", ["f-setup"], "", "Setup", "u",
     "templates/REPO-PROFILE.md", "| Logbook upkeep every |"),
    ("AGENTS.md or CLAUDE.md", "Your repo's own instructions. A product lesson lands here as a NEVER or ALWAYS rule.", ["f-distill"], "", "On your word", "y",
     "skills/f-distill/SKILL.md", "`AGENTS.md`, or `CLAUDE.md` where that is the constitution"),
    ("RULES.md, the playbooks", "In the Topping Out package. A lesson about the method lands here, shown to you as a diff first.", ["f-distill"], "", "On your word", "y",
     "skills/f-distill/SKILL.md", "`Foreman-Playbook.md` / `Builder-Playbook.md`"),
]


def logbook_facts() -> dict:
    """The Logbook's numbers, each read from the file that sets it. The build stops when a line it reads from is reworded."""
    def text(p):
        return (ROOT / p).read_text(encoding="utf-8")

    def one(p, pat, what):
        m = re.search(pat, text(p), re.S | re.M)
        if not m:
            raise SystemExit(f"build_site: {p} no longer says {what}: re-check logbook_facts()")
        return m.group(1)
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    card = text("skills/f-card/SKILL.md")
    score = re.search(r"```\nBase: (\d+)\n((?:\+\d+ .*\n)+)```", card)
    if not score:
        raise SystemExit("build_site: skills/f-card/SKILL.md lost its score block: re-check logbook_facts()")
    adds = [int(x) for x in re.findall(r"^\+(\d+) ", score.group(2), re.M)]
    for needle in ("1 instance = 75%, 2+ instances = 85%, quantified = 95%", "used once successfully = 100%, theoretical = 80%",
                   "MAJOR (8+h), SIGNIFICANT (4-8h), MODERATE (2-4h), MINOR (<2h)", "match >80% of the card concept", "≥ 70%",
                   "INSIGHT `confidence` ≥ 80%", "Wait for confirmation. Do not write until approved."):
        if needle not in card:
            raise SystemExit(f"build_site: skills/f-card/SKILL.md no longer says {needle!r}: re-check the Logbook page's card check")
    for p, needle in (("skills/f-signoff/SKILL.md", "Cards are the foreman's records (no owner word needed)"),
                      ("skills/f-archive/SKILL.md", "Every `ruled-out` card is also kept"),
                      ("skills/f-archive/SKILL.md", "it **executes by itself**"),
                      ("skills/f-shift/SKILL.md", "the job follows the repo"),
                      ("skills/f-dream/SKILL.md", "never** a CRITICAL card"),
                      ("skills/f-distill/SKILL.md", "Write nothing until the owner approves the exact bullets."),
                      ("skills/f-setup/install.mjs", "an existing Logbook keeps its own cards, index and links"),
                      ("skills/f-setup/install.mjs", "card templates stay installable"),
                      ("METHOD.md", "a card never overrides `RULES.md`")):
        if needle not in text(p):
            raise SystemExit(f"build_site: {p} no longer says {needle!r}: re-check the Logbook page")
    links = one("foreman/logbook/logbook_links.md", r"typed edges between Logbook cards \(([^)…]+?)[,\s…]*\)", "its link types")
    return {
        "LIVE": int(one("skills/f-archive/SKILL.md", r"\*\*greater than (\d+)\*\*", "the archive's threshold")),
        "KEEP": int(one("skills/f-archive/SKILL.md", r"Keep \*\*(\d+)\*\* index cards", "how many cards stay")),
        "N": int(one("templates/REPO-PROFILE.md", r"Logbook upkeep every \|[^|]*\(default (\d+)\)", "the upkeep's default")),
        "CATCH": words[one("skills/f-signoff/SKILL.md", r"At most \*\*(\w+) jobs per close\*\*", "the catch-up's cap")],
        "DAYS": int(one("skills/f-shift/SKILL.md", r"`holds` within the last (\d+) days", "how long a check lasts")),
        "HITS": int(one("skills/f-search/SKILL.md", r"^Cap at (\d+)\.", "its cap")),
        "PASS": int(one("skills/f-card/SKILL.md", r"Minimum to create: \*\*(\d+)/100\*\*", "the score to pass")),
        "BASE": int(score.group(1)), "ADDS": adds,
        "LINKS": [x.strip() for x in links.split(",") if x.strip()],
    }


def audit_every() -> int:
    """How many merged jobs make the audit due by default: the repo profile template's "Audit every" row, which
    skills/f-audit/audit-due.mjs must agree with."""
    m = re.search(r"\| Audit every \|[^|]*\(default (\d+)\)", (ROOT / "templates" / "REPO-PROFILE.md").read_text(encoding="utf-8"))
    d = re.search(r"export const DEFAULT_THRESHOLD = (\d+);", (ROOT / "skills" / "f-audit" / "audit-due.mjs").read_text(encoding="utf-8"))
    if not m or not d or m.group(1) != d.group(1):
        raise SystemExit("build_site: templates/REPO-PROFILE.md's \"Audit every\" default and audit-due.mjs's DEFAULT_THRESHOLD no longer agree")
    return int(m.group(1))


class Site:
    def __init__(self):
        self.data = build_data(ROOT / "skills-wiki")
        self.by = {n["id"]: n for n in self.data["nodes"]}
        self.route = atlas_route()
        self.steps = [r[0] for r in self.route if r[0] not in ("ph", "pl")]
        self.built = ({p.stem for p in CONTENT.glob("skills/*.md")} | {f"agents/{p.stem}" for p in CONTENT.glob("agents/*.md")}) & set(self.by)
        self.group_of = {pid: g["name"] for g in self.data["groups"] for pid in g["ids"]}
        # the brand: a steel beam with its flag up (topping out). The site keeps its own copies in docs/assets/brand/;
        # the hard hat stays as the foreman's role icon
        logo = logo_uri(OUT / "assets" / "brand" / "topping-out-mark-h96.png")
        icon = logo_uri(OUT / "assets" / "brand" / "topping-out-icon-128.png")
        self.icon = f'<link rel="icon" type="image/png" href="{icon}">' if icon else ""
        self.mark = f'<img class="mark" src="{logo}" alt="">' if logo else ""

    def href(self, pid: str, prefix: str) -> str:
        return f"{prefix}{page_path(pid)}.html" if pid in self.built else f"{prefix}atlas.html"

    def counts(self) -> tuple[int, int]:
        nodes = self.data["nodes"]
        return sum(1 for n in nodes if n["type"] == "skill"), sum(1 for n in nodes if n["type"] == "agent")

    # ---------- the shell ----------

    def page(self, title: str, description: str, css: str, sheet: str, body: str, prefix: str = "", subs=None) -> str:
        """One page: the site plan, the phone bar, then the body. `sheet` is the plan entry this page belongs to."""
        n = next((i for i, (h, _) in enumerate(SHEETS, 1) if h == sheet), 0)
        here = f"{n:02d} · {SHEETS[n - 1][1]}" if n else "About"
        items = []
        for i, (h, label) in enumerate(SHEETS, 1):
            cur = h == sheet
            items.append(f'<li><a class="sheet" href="{prefix}{h}"' + (' aria-current="page"' if cur else "") + f"><b>{i:02d}</b><span>{esc(label)}</span></a>")
            if cur and subs:
                items.append('<ul class="subs">' + "".join(f'<li><a href="{esc(href)}">{esc(lbl)}</a></li>' for href, lbl in subs) + "</ul>")
            items.append("</li>")
        n_skill, n_agent = self.counts()
        plan = (f'<nav class="plan" aria-label="Site plan"><div class="ph"><a class="brand" href="{prefix}index.html">{self.mark}<span class="wm" role="img" aria-label="Topping Out"><b aria-hidden="true">Topping</b><b class="out" aria-hidden="true">Out</b></span></a>'
                f'<button type="button" class="planx" data-plan aria-expanded="false">Close</button></div><div class="haz" role="presentation"></div>'
                f'<div class="pl">Site plan</div><ol>{"".join(items)}</ol>'
                '<div class="tblock"><div class="ttog"><span>Theme</span><button type="button" class="theme-toggle" data-theme-toggle>Light</button></div>'
                f'<a class="drawn" href="{prefix}about.html"><img src="{prefix}assets/brand/kai-badge-160.png" alt="" width="34" height="34"><span><small>Drawn by</small><b>Kai Thought Architect</b></span><em>About me &rarr;</em></a></div></nav>')
        mbar = (f'<header class="mbar"><a class="brand" href="{prefix}index.html">{self.mark}<span class="wm" role="img" aria-label="Topping Out"><b aria-hidden="true">Topping</b><b class="out" aria-hidden="true">Out</b></span></a>'
                f'<span class="where">{esc(here)}</span><button type="button" data-plan aria-expanded="false">Site plan</button></header>')
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                f'<title>{esc(title)}</title><meta name="description" content="{esc(description)}">{SHARE_MARK}'
                f'{self.icon}{THEME_HEAD}{FONTS}<style>{BASE_CSS}{css}{PHONE_CSS}</style></head><body>'
                f'<div class="site">{plan}<div class="mainc">{mbar}{body}</div></div>'
                + SHELL_JS + THEME_TAIL + WELCOME_JS + TOUCH_JS + "</body></html>\n")

    def foot(self) -> str:
        return '<footer class="site-foot"><span>Topping Out</span><span>MIT licence</span><span>' + DOMAIN + '</span></footer>'


    # ---------- the Order of works sheet ----------

    def order(self) -> str:
        """The Order of works: every step of a job, who does it, and where the owner says OK. Two switches hold for the whole
        sheet, as on the home page's section 02: the crew (foreman and builder, or a master builder) and the owner's yes (up
        front in a /goal, or live). The whole picture is the home section in full: once per head as cards with their OUT
        dockets, the board, the per-ticket programme with who, what comes out and the yes at each step, the topping out, and
        what a /goal covers and never covers. A tab per stage then reads one step at a time, with build_flow.py's smaller steps."""
        phases = flow_phases()
        flat = {t: (a, d, tags, w) for _p, _n, _s, _o, st in phases for a, t, d, tags, w in st}
        placed = [x for v in ORDER_MAP.values() for x in v]
        if sorted(placed) != sorted(flat) or len(placed) != len(set(placed)):
            raise SystemExit(f"build_site: ORDER_MAP and build_flow.py disagree: {sorted(set(flat) ^ set(placed))}")
        per_ticket = {x for s, _w, _x, _i in FRONT["route_loop"] for x in ORDER_MAP[s]}
        stray = (set(MB_SKIP) | set(MB_TITLE) | set(MB_SHORT)) - per_ticket
        stray |= {s for s, _k in MB_GROUP if s not in ORDER_GROUPS} | {s for s in MB_STEP if s not in {x for x, _w, _y, _i in FRONT["route_loop"]}}
        if stray:
            raise SystemExit(f"build_site: the master builder notes name steps that are not per-ticket steps: {sorted(stray)}")
        worded = {ft for ft, (_a, _d, _t, w) in flat.items() if ORDER_WORDS.get(ft, w)}
        all_steps = [s for s, *_r in FRONT["route_once"] + FRONT["route_loop"]]
        if set(ROUTE_YES) != worded or set(ROUTE_YES_MORE) - set(all_steps) or set(ROUTE_OUT) != set(all_steps) or set(ROUTE_ROLE) - set(flat):
            raise SystemExit(f"build_site: the Order of works' yes marks and build_flow.py disagree: {sorted(set(ROUTE_YES) ^ worded)}")
        role_name = {"you": "You", "foreman": "Foreman", "builder": "Builder", "master": "Master builder", "inspectors": "Inspectors", "others": "Other model families"}
        # the home page's hard hats: one colour per role
        HAT = {"you": ("#E0442F",), "foreman": ("#F4F4EF",), "builder": ("#FBB401",), "master": ("#F07D1A",), "inspectors": ("#3FAE6A", "#B98AE0"), "others": ("#B98AE0",)}

        def hat(r):
            return "".join('<svg class="hh" viewBox="3 8 42 29" aria-hidden="true" focusable="false">'
                           f'<path d="M9 30C9 18 16 11 24 11S39 18 39 30Z" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/>'
                           f'<rect x="5" y="29.5" width="38" height="5.5" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/></svg>' for f in HAT[r])

        def crewman(r):
            return f'<span class="rw r-{r}">{hat(r)}<i>{role_name[r]}</i></span>'

        def dual(fb, mb):
            """Both crews' text; the crew switch shows one (#order[data-crew])."""
            return fb if fb == mb else f'<span class="c-fb">{fb}</span><span class="c-mb">{mb}</span>'

        def tagh(kind, label):
            if kind == "skill" and label in self.by:
                return f'<a href="{self.href(label, "")}">/{esc(label)}</a>'
            if kind == "agent" and f"agents/{label}" in self.by:
                return f'<a href="{self.href("agents/" + label, "")}">{esc(label)}</a>'
            if kind == "opt":
                return f"<em>{esc(label)}</em>"
            return f"<code>{'$ ' if kind == 'tool' else ''}{esc(label)}</code>"

        def icon(ic, cls=""):
            return f'<svg{f" class={cls}" if cls else ""} viewBox="0 0 24 24" aria-hidden="true">{STEP_ICONS[ic]}</svg>'

        def ymark(kind, word):
            """One yes mark. goal: given up front by a /goal, or waited for live. carried: rides on the PR's yes. word: always the owner's own."""
            q = "".join(f"<q>{esc(x)}</q>" for x in word.split(" · ")) if word else ""
            if kind == "word":
                return f'<span class="ry ry-w"><i aria-hidden="true"></i><b>Your word only</b>{q}</span>'
            live = "Waits for you" if kind == "goal" else "On your PR yes"
            return (f'<span class="ry ry-g"><i aria-hidden="true"></i><span class="y-up"><b>Yes given</b><em>/goal</em></span>'
                    f'<span class="y-lv"><b>{live}</b>{q}</span></span>')

        stages = [("once", "Once per head", "Plan, check, cut", FRONT["route_once"], "plan"),
                  ("every", "For every ticket", "One job, one PR", FRONT["route_loop"], "hat")]
        steps = []  # (stage key, stage title, number, step, slug)
        i = 0
        for key, title, _sub, items, _ic in stages:
            for step, _who, _w, _ids in items:
                i += 1
                steps.append((key, title, i, step, re.sub(r"[^a-z]+", "-", step.lower()).strip("-")))
        lead_role = {s: w for s, w, _x, _i in FRONT["route_once"] + FRONT["route_loop"]}
        main_skill = {s: ids[-1] for s, _w, _x, ids in FRONT["route_once"] if ids}

        def nav_btn(j, left, label=None):
            _k, _t, num, step, slug = steps[j]
            return (f'<button type="button" data-open="{slug}"><span>{"&larr; Previous" if left else "Next &rarr;"}</span>'
                    f'<small>{esc(label or f"{num:02d} {step}")}</small></button>')

        pages, rows = {"once": [], "every": []}, {"once": [], "every": []}
        tiles = {"once": [], "every": []}  # the whole picture: each step as a card (once per head) or a programme row (per ticket)
        for j, (key, title, num, step, slug) in enumerate(steps):
            ic, _what, reads, writes, _rule, _mem = STEP_NOTES[step]
            what, rule = STEP_SHORT[step]
            roles, roles_mb, marks, subs, used = [], [], [], [], set()
            n_fb = n_mb = 0
            lead_h, reads_h, writes_h, rule_h = (gloss_hints(inline(x), used) for x in (what, reads, writes, rule))
            mbv = MB_STEP.get(step, {}) if key == "every" else {}
            lead_h, reads_h, writes_h = (dual(h, gloss_hints(inline(mbv[f]), used)) if f in mbv else h
                                         for h, f in ((lead_h, "lead"), (reads_h, "reads"), (writes_h, "writes")))
            for k, ft in enumerate(ORDER_MAP[step], 1):
                a, _d, tags, w = flat[ft]
                d, w = ORDER_SHORT[ft], ORDER_WORDS.get(ft, w)
                r = ROUTE_ROLE.get(ft, ACTOR_ROLE[a])
                skip = MB_SKIP.get(ft)
                rm = "master" if key == "every" and r in ("foreman", "builder") and not skip else r
                n_fb, n_mb = n_fb + 1, n_mb + (0 if skip else 1)
                if r not in roles:
                    roles.append(r)
                if not skip and rm not in roles_mb:
                    roles_mb.append(rm)
                if w:
                    marks.append((ROUTE_YES[ft][0], w, ROUTE_YES[ft][1]))
                tg = "".join(tagh(x, l) for x, l in tags if x in ("skill", "agent", "opt"))
                files = " &middot; ".join(tagh(x, l) for x, l in tags if x not in ("skill", "agent", "opt"))
                grp = ORDER_GROUPS.get(step, {}).get(k)
                if grp:
                    gl = gloss_hints(esc(grp[1]), used) if grp[1] else ""
                    if (step, k) in MB_GROUP:
                        gl = dual(gl, gloss_hints(esc(MB_GROUP[(step, k)]), used))
                    subs.append(f'<li class="ogrp"><b>{esc(grp[0])}</b>' + (f"<span>{gl}</span>" if gl else "") + "</li>")
                title_h = gloss_hints(esc(ORDER_TITLE.get(ft, ft)), used)
                d_h = gloss_hints(esc(d), used)
                subs.append(f'<li class="osub{" mbskip" if skip else ""}{" hasy" if w else ""}"><span class="sn">{num:02d}.{k}</span><div>'
                            f'<h6>{dual(title_h, esc(MB_TITLE[ft])) if ft in MB_TITLE else title_h}</h6>'
                            f'<p>{dual(d_h, gloss_hints(esc(MB_SHORT[ft]), used)) if ft in MB_SHORT else d_h}</p>'
                            + (f'<p class="c-mb mbx"><b>Not in a master builder job</b>{esc(skip)}</p>' if skip else "")
                            + (f'<div class="otags">{tg}</div>' if tg else "") + (f'<p class="ofiles">{files}</p>' if files else "")
                            + (f'<div class="osy">{ymark(ROUTE_YES[ft][0], w)}</div>' if w else "") + "</div>"
                            f'<span class="owho">{dual(crewman(r), crewman(rm))}</span></li>')
            marks += ROUTE_YES_MORE.get(step, [])

            def lead_first(rs, lead):
                return sorted(rs, key=lambda r: r != lead)
            lr = lead_role[step]
            roles = lead_first(roles, "others" if "others" in roles and lr == "inspectors" else lr)
            roles_mb = lead_first(roles_mb, "master" if lr in ("foreman", "builder") else "others" if "others" in roles_mb and lr == "inspectors" else lr)
            who = dual("".join(crewman(r) for r in roles), "".join(crewman(r) for r in roles_mb))
            yes_cell = "".join(ymark(k_, w_) for k_, w_, _n in marks)
            yes_rows = "".join(f'<li>{ymark(k_, w_)}<p>{gloss_hints(esc(n_), used)}</p></li>' for k_, w_, n_ in marks)
            oyes = (f'<div class="oyes"><b>Your yes</b><ul>{yes_rows}</ul></div>' if marks else
                    f'<div class="oyes none"><b>Your yes</b><p>{esc(ROUTE_NOYES.get(step, "Nothing in this step waits for your word."))}</p></div>')
            note = ORDER_NOTES.get(step)
            first = j == 0 or steps[j - 1][0] != key
            mine = [s for s in steps if s[0] == key]
            prev_ = nav_btn(j - 1, True) if j > 0 else "<span></span>"
            next_ = nav_btn(j + 1, False) if j + 1 < len(steps) else nav_btn(len(stages[0][3]), False, f"{len(stages[0][3]) + 1:02d} Start the shift, next job")
            pages[key].append(
                f'<section class="spage" id="{slug}"{"" if first else " hidden"}><div class="sbar"><span>{esc(title)} · step {num:02d}</span>'
                f'<span>{mine.index(steps[j]) + 1} / {len(mine)}</span></div>'
                f'<div class="shd">{icon(ic)}<div><h4>{esc(step)}</h4><div class="who">{who}</div></div></div><div class="body">'
                f'<p class="lead">{lead_h}</p>'
                f'<dl class="orw"><dt>Reads &larr;</dt><dd>{reads_h}</dd><dt>Writes &rarr;</dt><dd>{writes_h}</dd></dl>'
                f'<div class="osigns"><p class="orule"><b>Rule</b><span>{rule_h}</span></p>{oyes}</div>'
                + ((f'<div class="oloop"><b>{esc(note[0])}</b>' + (f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in note[1])}</ul>' if isinstance(note[1], list) else f"<span>{esc(note[1])}</span>") + "</div>") if note else "")
                + f'<h5 class="osh">Step by step</h5><ol class="osubs">{"".join(subs)}</ol></div><div class="snav">{prev_}{next_}</div></section>')
            more = dual(f"{n_fb} smaller step{'s' if n_fb != 1 else ''}", f"{n_mb} smaller step{'s' if n_mb != 1 else ''}")
            out_ = (f'<div class="rvo"><i>Out</i><span><b>{esc(ROUTE_OUT[step])}</b><small>{esc(rule)}</small></span></div>')
            opener = f'<button type="button" data-open="{slug}">{esc(step)}</button>'
            if key == "once":
                sk = main_skill.get(step)
                tiles[key].append(
                    f'<li class="rvc"><div class="rvct">{icon(ic)}<span class="rvno">{num:02d}</span>'
                    + (f'<a class="rvsk" href="{self.href(sk, "")}">/{esc(sk)}</a>' if sk else "") + "</div>"
                    f'<h5>{opener}</h5><p>{esc(what)}</p><span class="rvmore">{more} <span aria-hidden="true">&rarr;</span></span>'
                    f'<div class="rvwho">{who}</div>' + (f'<div class="rvy">{yes_cell}</div>' if marks else '<div class="rvy none"><span>No yes needed</span></div>') + out_ + "</li>")
            else:
                line = dual(esc(what), esc(mbv["lead"])) if "lead" in mbv else esc(what)
                tiles[key].append(
                    f'<li class="rvr"><span class="rvmk" aria-hidden="true"></span><div class="rvct">{icon(ic)}<span class="rvno">{num:02d}</span></div>'
                    f'<div class="rvt"><h5>{opener}</h5><p>{line}</p><span class="rvmore">{more} <span aria-hidden="true">&rarr;</span></span></div>'
                    f'<div class="rvwho">{who}</div>{out_}'
                    + (f'<div class="rvy">{yes_cell}</div>' if marks else '<div class="rvy none"><span>No yes needed</span></div>') + "</li>")
            kinds = {k_ for k_, _w, _n in marks}
            dots = (('<i class="yd yd-g" title="Your yes: up front in a /goal, or live"></i>' if kinds & {"goal", "carried"} else "")
                    + ('<i class="yd yd-w" title="Your word only"></i>' if "word" in kinds else ""))
            rows[key].append(f'<li><button type="button" class="srow{" on" if first else ""}" data-open="{slug}"><span class="sno">{num:02d}</span>{icon(ic)}'
                             f'<b>{esc(step)}</b>{dots}</button></li>')

        ykey = ('<li><span class="ry ry-g up"><i aria-hidden="true"></i></span>Yes given up front, in a /goal</li>'
                '<li><span class="ry ry-g lv"><i aria-hidden="true"></i></span>Waits for your word, live</li>'
                '<li><span class="ry ry-w"><i aria-hidden="true"></i></span>Your word only: never a /goal&rsquo;s</li>')

        def pane(key, title, first):
            side = (f'<ul>{"".join(rows[key])}</ul><ul class="key ykey">{ykey}</ul>')
            return (f'<div class="pane" data-role="{key}" role="tabpanel" aria-label="{title}"{"" if first else " hidden"}>'
                    f'<nav class="side" aria-label="{title}: steps">{side}</nav><div class="reader">{"".join(pages[key])}</div></div>')

        def tabb(key, title, sub, ic, first, extra=""):
            return (f'<button type="button" class="tab f{extra}" role="tab" id="{key}" data-rtab="{key}" aria-selected="{"true" if first else "false"}">'
                    f'{icon(ic, "si")}<span><b>{title}</b><span>{sub}</span></span></button>')

        def switch(label, key, opts):
            return (f'<div class="rsw" role="group" aria-label="{label}"><span>{label}</span>'
                    + "".join(f'<button type="button" data-set="{key}" data-v="{v}" aria-pressed="{"true" if n == 0 else "false"}">{t}</button>'
                              for n, (v, t) in enumerate(opts)) + '</div>')

        def zone(cls, chip, line):
            return f'<div class="rvz {cls}"><div class="rvh"><b>{chip}</b><h4>{line}</h4></div>'

        arrow = '<svg viewBox="0 0 44 14" aria-hidden="true"><path d="M2 7h36" stroke="currentColor" stroke-width="2.5"/><path d="M34 2l6 5-6 5" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>'
        flow = f'<div class="flow" aria-hidden="true"><div>{arrow}</div><div>Then each ticket</div></div>'
        book = '<rect x="4" y="3" width="16" height="18" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><path d="M8 8h8M8 12h8M8 16h5" stroke="#101316" stroke-width="1.6"/>'
        STEP_ICONS.setdefault("book", book)
        STEP_ICONS.setdefault("route", '<circle cx="5" cy="7" r="2.6" fill="#FBB401" stroke="#101316" stroke-width="1.5"/><circle cx="12" cy="7" r="2.6" fill="#FBB401" stroke="#101316" stroke-width="1.5"/>'
                              '<circle cx="19" cy="7" r="2.6" fill="#FBB401" stroke="#101316" stroke-width="1.5"/><path d="M5 12v5h14v-5M15 14l4-2.5 0 0" fill="none" stroke="#101316" stroke-width="1.8"/>'
                              '<path d="M3 17h4" stroke="#101316" stroke-width="1.8"/>')
        topout = ('<svg class="rvpic" viewBox="0 0 120 84" aria-hidden="true" focusable="false">'
                  '<path d="M60 0v8M60 8L16 44M60 8l44 36" fill="none" stroke="#101316" stroke-width="2"/>'
                  '<path d="M60 44V36" stroke="#101316" stroke-width="2.4"/><path d="M60 14l-8 11h5l-7 10h20l-7-10h5Z" fill="#3FAE6A" stroke="#101316" stroke-width="2" stroke-linejoin="round"/>'
                  '<rect x="8" y="44" width="104" height="7" fill="#FBB401" stroke="#101316" stroke-width="2"/>'
                  '<rect x="16" y="51" width="88" height="14" fill="#E3A300" stroke="#101316" stroke-width="2"/>'
                  '<path d="M30 54v8M46 54v8M74 54v8M90 54v8" stroke="#101316" stroke-width="1.4" opacity=".45"/>'
                  '<rect x="8" y="65" width="104" height="7" fill="#FBB401" stroke="#101316" stroke-width="2"/></svg>')
        n_once, n_loop = len(stages[0][3]), len(stages[1][3])
        legend = "".join(f"<li>{crewman(r)}</li>" for r in role_name)
        overview = (
            '<div class="pane full" data-role="overview" role="tabpanel" aria-label="The whole picture"><div class="reader">'
            '<section class="spage ovw rv" id="overview-map">'
            f'<div class="rvkey"><b>Key</b><ul class="rvhats">{legend}</ul><ul class="ykey">{ykey}</ul></div>'
            # A: once per head
            + zone("rva", f"Once per {HEAD_HINT}", "Plan it, check it, cut it into tickets. No code yet.")
            + f'<ol class="rvplan">{"".join(tiles["once"])}</ol>'
            '<p class="rvnote">The crew switch changes nothing here: the planning is the same with either crew.</p></div>'
            # the board the plan was cut into
            '<div class="rvb"><b class="rvbl">The board</b>'
            '<ol class="rvtk" aria-label="An example board: job 11 merged, job 12 being built now, jobs 13 and 14 to come, then the head">'
            '<li class="done"><b>J11</b><span>Merged</span></li><li class="now"><b>J12</b><span>Now</span></li>'
            '<li class="todo"><b>J13</b><span>Next</span></li><li class="todo"><b>J14</b><span>To come</span></li>'
            '<li class="head"><b>Head</b><span>your outcome</span></li></ol>'
            '<span class="rvbn">One ticket at a time, each built on the last. <a href="board.html">See an example board &rarr;</a></span></div>'
            # B: for every ticket
            + zone("rvj", "For every ticket", "One job, one branch, one pull request.")
            + '<div class="rvcols" aria-hidden="true"><span>Step</span><span>Who</span><span>Out</span><span>Your yes</span></div>'
            f'<div class="rvloop"><ol class="rvl">{"".join(tiles["every"])}</ol>'
            '<p class="rvret"><span aria-hidden="true">&#8617;</span> Next ticket: a fresh session, started from files, at step ' + f'{n_once + 1:02d}</p></div></div>'
            # C: topping out
            + zone("rvt", "When every job is done", "The board tops out. You pick what&rsquo;s next.")
            + f'<div class="rvtop"><span class="rvpt">{topout}</span>'
            '<p>The board is frozen as the project&rsquo;s record, with what was built and what is carried over. '
            'It offers three to five candidate next heads. You pick one, whenever you&rsquo;re ready. It is never picked for you, '
            'and your pick starts again at step 01. '
            f'Once {audit_every()} jobs have merged since the last audit, it also offers an audit of the whole codebase: say &ldquo;next head: audit&rdquo;, '
            'and the findings you keep become their own board (<a href="skills/f-audit.html">/f-audit</a>). The audit never runs by itself.</p>'
            f'<div class="rvnx"><span>Candidate next heads</span><ul aria-hidden="true"><li>A</li><li class="pick">B</li><li>C</li></ul>'
            f'{ymark("word", "next head: 2")}</div></div></div>'
            # D: what the yes up front covers
            + zone("rvg", "Your yes, up front", "What a /goal covers, and what it never does.")
            + '<div class="rvgc"><div class="rvgy"><h5><span class="ry ry-g up"><i aria-hidden="true"></i></span>It covers, for the jobs it names</h5>'
            f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in ROUTE_COVERS)}</ul></div>'
            '<div class="rvgn"><h5><span class="ry ry-w"><i aria-hidden="true"></i></span>It never covers</h5>'
            f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in ROUTE_NEVER)}</ul></div></div>'
            '<p class="rvnote">Only three goals give a yes up front: <code>/goal commission</code> for a whole board inside a charter you approved (<a href="superintendent.html">the Superintendent</a>), which also covers starting each next job and adding or splitting jobs on that board; <code>/goal autonomous run</code> for one job; and <code>/goal night shift</code> for several. '
            'Any other standing goal grants nothing. Every check still runs, and any stop ends a run or a night shift and waits for you; under a commission it holds that line of work. '
            '<a href="index.html#shift">The night shift &rarr;</a></p></div>'
            '</section></div></div>')
        words_pane = ('<div class="pane full" data-role="words" role="tabpanel" aria-label="Words used" hidden><div class="reader">'
                      '<section class="spage" id="words-list"><div class="sbar"><span>Words used on this page</span></div><h4>Words used</h4><dl class="gl">'
                      + "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in GLOSSARY) + "</dl></section></div></div>")
        body = (f'<main id="order" data-desk data-crew="fb" data-yes="up"><div class="wrap"><header class="rhead2"><span class="eyebrow">Sheet {sheet_no("route.html")} · Order of works</span><h1>Order of works</h1>'
                f'<p class="lede">Every step of a job, who does it, and where you say OK. A {HEAD_HINT} is planned once, in {n_once} steps, and cut into tickets. '
                f'Every ticket is then one job of {n_loop} steps. When every job is done, the board tops out.</p></header>'
                '<div class="rset"><div class="ropt">' + switch("Crew", "crew", [("fb", "Foreman + builder"), ("mb", "Master builder")])
                + '<p class="c-fb">The foreman plans, writes each work order and checks every change. It never writes product code. The builder builds.</p>'
                '<p class="c-mb">One session plans each job and builds it. Every review is still done by someone else. '
                '<a href="playbooks.html#master-builder">Its steps &rarr;</a></p></div>'
                '<div class="ropt">' + switch("Your yes", "yes", [("up", "Up front"), ("lv", "Live")])
                + '<p class="y-up">One line, <code>/goal commission</code> for a whole board inside a charter you approved, '
                'is your yes at every <span class="ry ry-g up"><i aria-hidden="true"></i></span> mark, for the jobs it lists: a stop holds that line of work and asks you. Without a commission, <code>/goal autonomous run</code> for a job or <code>/goal night shift</code> for several does the same, and any stop ends the run and waits for you.</p>'
                '<p class="y-lv">You stay. At every <span class="ry ry-g lv"><i aria-hidden="true"></i></span> mark it stops and waits for your word: go, open the PR, merge.</p></div></div>'
                f'<div class="tabs" role="tablist" aria-label="Stages">{tabb("overview", "The whole picture", f"All {len(steps)} steps", "route", True)}'
                f'{tabb("once", "Once per head", stages[0][2], "plan", False)}{flow}'
                f'{tabb("every", "For every ticket", stages[1][2], "hat", False, " b")}'
                f'<button type="button" class="tab y" role="tab" id="words" data-rtab="words" aria-selected="false">{icon("book", "si")}<span><b>Words</b><span>Glossary</span></span></button></div>'
                f'<div class="desk">{overview}{pane("once", "Once per head", False)}{pane("every", "For every ticket", False)}{words_pane}</div>'
                '</div></main>' + self.foot() + ROLES_JS + CREW_JS)
        return self.page("Order of works · Topping Out", "Every step from an idea to a merged job: the 11 steps, who does each one with either crew, and where you say OK.",
                         ROLES_CSS + ORDER_DESK_CSS + OVERVIEW_CSS + ROUTE_CSS, "route.html", body,
                         subs=[("#overview", "The whole picture"), ("#once", "Once per head"), ("#every", "For every ticket"), ("#words", "Words used")])


    def about(self) -> str:
        """Who drew the plans. A title block (the badge, the name, where to find him), then the systems Topping Out grew from
        as the floors of a building, oldest at the bottom, with the next floor outlined above the flag. It ends where a
        visitor goes next: New here, the one paste and the repo."""
        A = ABOUT
        repo = INSTALL["repo"]
        shared = "\n".join(ln for ln in FRONT_CSS.splitlines() if ln.startswith(".tplate"))
        links = "".join(f'<a class="alink" href="{esc(u)}" rel="me noopener" target="_blank">{esc(t)} &#8599;</a>' for t, u in A["links"])
        first, last = A["name"].rsplit(" ", 1)
        body = ('<main class="ab" id="about"><div class="wrap">'
                '<header class="abhero"><img class="abadge" src="assets/brand/kai-badge-320.png" alt="Kai Thought Architect\'s badge" width="200" height="200">'
                f'<div class="abid"><span class="eyebrow">About &middot; Drawn by</span><h1>{esc(first)} <b>{esc(last)}</b></h1><p class="abline">{esc(A["line"])}</p>'
                f'<p class="lede">{esc(A["intro"])}</p></div>'
                f'<p class="abstamp" aria-hidden="true">{len(A["floors"])} floors<small>so far &middot; not the last</small></p>'
                f'<div class="abfoot"><span class="abfl">Find me</span><div class="alinks">{links}</div><a class="abjump" href="#try">Try Topping Out &darr;</a></div></header>'
                '<section class="absec" aria-labelledby="stack"><div class="abh"><span class="n" aria-hidden="true">01</span><h2 id="stack">How they stack up</h2><span class="k">Oldest at the bottom</span></div>'
                '<p class="abfix">Each floor fixed what the one below couldn&rsquo;t.</p>'
                f'<div class="tower"><div class="ttop"><div class="tnext"><span class="flk">Next floor</span><p>{esc(A["next"])}</p></div><span class="tflag" aria-hidden="true">{self.mark}</span></div>'
                f'<ol class="floors" reversed>{about_floors()}</ol>'
                '<div class="slab"><b>Foundations</b><span>From early 2024: the systems before Pathfinder. Their names are buried; their lessons aren&rsquo;t.</span></div></div></section>'
                '<section class="absec" id="try" aria-labelledby="tryh"><div class="abh"><span class="n" aria-hidden="true">02</span><h2 id="tryh">Try the top floor</h2><span class="k">Topping Out</span></div>'
                '<div class="abtry"><div class="abtl"><p class="abtp">Topping Out lets an AI coding agent work through your tickets one job at a time, for hours or overnight, without drifting. '
                '<b>Nothing merges without your yes.</b></p>'
                '<div class="abacts"><a class="abgo" href="start.html">New here? Start here &rarr;</a>'
                f'<a class="alink" href="https://github.com/{esc(repo)}" rel="noopener" target="_blank">View on GitHub &#8599;</a></div>'
                '<ul class="abmeta"><li>Runs on Windows 11 and Linux</li><li>Open source</li><li>MIT licence</li></ul></div>'
                '<div class="abtr">' + try_plate("Paste into your coding agent, in your repo", NEW_HERE_SETUP, "go")
                + '<p class="abcap">It installs what&rsquo;s missing, profiles your repo and asks only what it can&rsquo;t find. It never overwrites or commits.</p></div></div></section>'
                '</div></main>' + self.foot())
        return self.page("About · Topping Out", "Kai Thought Architect, who drew Topping Out, and the systems it grew from.", shared + "\n" + ABOUT_CSS, "about.html", body)


    def burst(self) -> str:
        """The Burst add-on: a slow pytest suite on many rented machines at once. One measured job drawn to scale, where
        each run goes, what is uploaded and what never is, what the owner agrees to, the six steps by hand (README "Set it
        up", every command word for word), day to day, turning it off, and the limits. Every fact on the page is checked
        against its source below, so the sheet can't drift from addons/burst/README.md."""
        repo = INSTALL["repo"]
        src_url = f"https://github.com/{repo}/blob/main/addons/burst/README.md"
        bdir = ROOT / "addons" / "burst"
        flat = " ".join((bdir / "README.md").read_text(encoding="utf-8").split())
        setup = " ".join((ROOT / "skills" / "f-setup" / "SKILL.md").read_text(encoding="utf-8").split())
        log = " ".join((ROOT / "CHANGELOG.md").read_text(encoding="utf-8").split())
        proof = (bdir / "prove-burst.sh").read_text(encoding="utf-8")
        snap = (bdir / "burst_snapshot.py").read_text(encoding="utf-8")
        here_s, cloud_s, boxes, tests = 9 * 60 + 23, 60 + 33, 25, "9,672"
        for fact in (f"Measured on one project's job ({tests} tests): 9 min 23 s on one 4-core machine, 1 min 33 s on {boxes} machines, with the same failing tests",
                     "Off unless you say yes twice", "once to install it, once to the upload after seeing the file list",
                     "They are started in Daytona's EU region. Its docs don't say where the uploaded copy is stored.", "It needs your Daytona account and key.",
                     "1,712 machine-seconds, about $0.16 at the prices listed on 2026-12-15", "the first tier allowed 10 cores",
                     "Five small machines fit, and on that project they ran the suite in 4 min 22 s instead of 15 min 13 s",
                     "The 25 machines above need the second tier (100 cores), which asks for a linked card and a $25 top-up",
                     "| 4 test files or more | the cloud |", "1 to 3 test files, or a `-k` pick", "it would finish before the machines had started",
                     "`keep_local_markers`", "`keep_local_env`", "a marker goes in `keep_local_markers` only when its tests fail without the service",
                     "a whole test file or folder that `slow_paths` in `burst.json` names, even one | the cloud, its tests spread over every machine: for a slow file you re-run while fixing it",
                     "A file goes in on your yes, and stays only if the proof on that file alone, run after adding it, prints PROVED",
                     "A single test (`file::test`) or a `-k` pick of it stays here",
                     "tests that skip without it need only their variable in `keep_local_env`", "coverage, `--lf`, a debugger, one process asked for",
                     "the cloud runs pytest with `pytest_args`, never the adapter's own line. `init` copies them",
                     "no room, a lost machine, no snapshot, starting the machines took the run's time", "the output's first line says why",
                     "A run only counts when every machine finished and the parts add up to the whole suite. Anything less is thrown away and the tests run here.",
                     "says where a run would go, and why", "Anything git ignores.", "Secrets, tracked or not: `.env` files and names ending in `.env`",
                     "keys and certificates, `auth.json`, cloud credentials", "Local databases, media and caches. A test that needs a small fixture database: name it in `allow_data`.",
                     "Links that lead out of the repo or to any of these.", "Your job records (`foreman/`, `work-sessions/`, `scratch/`)",
                     "Anything you list in `never_upload`.", "These rules go by a file's name and place, not its text.",
                     "A key typed inside a code file would go along.", "it can't know every kind: read the list before you say yes, and keep keys in `.env`",
                     "prints both lists and sends nothing", "a machine gets only what `env` in `burst.json` names, and a name that looks like a key is refused there",
                     "one that can manage sandboxes and snapshots, nothing else", "your settings. An upgrade never touches it",
                     "`FOREMAN_BURST=0` runs it here, `FOREMAN_BURST=1` in the cloud", "each machine reinstalls first, and the output says so",
                     "`build --replace` saves that time again", "Daytona puts the snapshot to sleep, and the next run wakes it",
                     "lists this project's machines, and `--delete` removes them", "Every run deletes its own, also when it is stopped, and each machine has an end time",
                     "delete `foreman/.burst`", "delete the Burst line from `foreman/test-adapter.sh`",
                     "deletes the snapshot, and says so. Daytona bills a snapshot's storage for as long as it exists",
                     "Split across machines, a test that needed another one to run first fails. That is a real fault in the test: fix it, never retry it to green.",
                     "The machines run Linux, as root, with no `.git` folder.", "A test that reads git history, needs a `.pem` fixture or expects not to be root fails there, and the proof says so.",
                     "can install a newer version in the cloud", "Pin it in your requirements; the proof shows it as a difference.",
                     "A Windows checkout is sent with Linux line endings,", "Burst replaces runs on your machine, never the run on the pull request.",
                     "Python 3.10 or later on this machine, Bash, and a pytest suite. Other test runners stay on this machine.",
                     "every machine proves itself and switches itself on", "The adapter line goes last, after the adapter's own functions.",
                     "macOS and Linux: .venv-burst/bin/python", "then check every line of foreman/burst/burst.json, and every folder it says is big"):
            assert fact in flat, f"build_site: the Burst sheet says {fact!r}, addons/burst/README.md no longer does"
        for fact, src, name in (("anything else is reported with its line, and Burst stays off", setup, "skills/f-setup/SKILL.md"),
                                ("prints one line when the whole suite takes over 5 minutes: your own machine's workers first, since they are free", log, "CHANGELOG.md"),
                                ("PROVED <date>: <n> tests, here <s>s, cloud <a>/<b>s on <m> machines (<x>x faster), identical failing IDs (<n>) in 3 runs", proof, "prove-burst.sh"),
                                ('sub.add_parser("yes")', snap, "burst_snapshot.py"), ("require_yes(s)", snap, "burst_snapshot.py")):
            assert fact in src, f"build_site: the Burst sheet relies on {fact!r}, {name} no longer has it"
        tick = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8.5l3.6 3.6 7.4-8"/></svg>'
        shown = []

        def toks(line):  # a command wraps between its words, never inside one
            return re.sub(r"\S+", lambda m: f'<span class="tk">{esc(m.group())}</span>' if len(m.group()) <= 32 else esc(m.group()), line)

        def plate(body, kind="pc", label="In your repo &middot; Bash"):
            """A command, copied from the README (kind pc), or what a step prints (kind file, from its script)."""
            if kind == "pc":
                shown.append(body)
            return f'<div class="cplt"><span class="ctag {kind}">{label}</span><pre><code>{toks(body)}</code></pre></div>'

        def item(*parts):
            return "<li>" + "".join(parts) + "</li>"

        P = "<p>{}</p>".format
        C = "<code>{}</code>".format
        hook = """echo '. "$(dirname "${BASH_SOURCE[0]:-$0}")/burst/burst-adapter.sh" # Burst (the add-on): delete this line to take it out' >> foreman/test-adapter.sh"""
        # a step: (title, short name for the strip, the line under it, its parts, a warning, how to tell it worked)
        steps = [
            ("Install it", "Install", "<code>/f-setup</code> offers Burst only when the whole suite takes over 5 minutes with your own machine&rsquo;s workers on, and installs nothing without your yes.",
             [item(P("Copy the add-on into your repo:"), plate("node <package>/skills/f-setup/install.mjs --repo . --addon burst")),
              item(P("Give it its own Python, apart from your project&rsquo;s requirements:"),
                   plate("python -m venv .venv-burst\n.venv-burst/Scripts/python -m pip install -r foreman/burst/requirements-burst.txt"),
                   P(f"On macOS and Linux: {C('.venv-burst/bin/python')}."))], "",
             P(f"{C('foreman/burst/')} holds the scripts, and {C('.venv-burst')} the Daytona client.")),
            ("Write the settings", "Settings", f"It reads your repo and your test adapter, and writes its guesses to {C('burst.json')}.",
             [item(plate("python foreman/burst/burst_snapshot.py init")),
              item(P(f"Then check every line of {C('foreman/burst/burst.json')}, and every folder it says is big."))], "",
             P(f"{C('burst.json')} holds your settings, with every flag your adapter&rsquo;s {C('run_tests')} adds copied into {C('pytest_args')}.")
             + P("An upgrade never touches it.").replace("<p>", '<p class="sub">')),
            ("Read the list, say yes", "Your yes", "Nothing is sent yet. This is the yes to the upload, after you have seen what goes.",
             [item(P("What would be uploaded:"), plate("python foreman/burst/burst_snapshot.py files")),
              item(P("Your yes, in your own words:"), plate('python foreman/burst/burst_snapshot.py yes "<your words>"'))], "",
             P(f"Your words and the date are in {C('burst.json')}.") + P("The upload refuses to run without them.").replace("<p>", '<p class="sub">')),
            ("Upload", "Upload", f"Put a Daytona key in {C('~/.daytona_api_key')} yourself: one that can manage sandboxes and snapshots, nothing else.",
             [item(P("Upload the repo and install its dependencies:"), plate(".venv-burst/Scripts/python foreman/burst/burst_snapshot.py build"))], "",
             plate("READY: now prove it (prove-burst.sh) before this machine's switch goes on", "file", "It prints")
             + P("Anything else is reported with its line, and Burst stays off.").replace("<p>", '<p class="sub">')),
            ("Prove it", "Prove", "Between jobs, with no other test run going. The whole suite runs once here and twice in the cloud.",
             [item(P("Add the one line to your test adapter. It goes last, after the adapter&rsquo;s own functions:"), plate(hook)),
              item(P("Run the proof:"), plate('PROOF_DIR="$PWD/scratch/burst-proof" bash foreman/burst/prove-burst.sh foreman/test-adapter.sh <test paths>'))], "",
             plate("PROVED <date>: <n> tests, here <s>s, cloud <a>/<b>s on <m> machines (<x>x faster), identical failing IDs (<n>) in 3 runs", "file", "It prints")
             + P("Anything else names what differed, and the switch stays off.").replace("<p>", '<p class="sub">')),
            ("Switch it on", "Switch on", "Only after PROVED. The switch is this machine&rsquo;s own: git ignores it, so every machine proves itself and switches itself on.",
             [item(plate("echo 1 > foreman/.burst"))], "",
             P("Runs of 4 test files or more go to the cloud, unless the list above keeps them here.") + P(f"{C('FOREMAN_BURST=0')} runs one here instead.").replace("<p>", '<p class="sub">')),
        ]
        for body in shown:  # every command shown is in the README, word for word
            for ln in body.splitlines():
                assert " ".join(ln.split()) in flat, f"build_site: the Burst sheet shows a command the README doesn't have: {ln!r}"
        n = len(steps)
        word = {6: "Six", 7: "Seven", 8: "Eight"}.get(n, str(n))
        strip = "".join(f'<li><a href="#s{i}"><b>{i:02d}</b><span>{esc(short)}</span></a></li>' for i, (_t, short, *_r) in enumerate(steps, 1))
        steps_html = "".join(
            f'<li class="cs" id="s{i}"><div class="cs-n"><b>{i:02d}</b><span>Step {i} of {n}</span></div>'
            f'<div class="cs-b"><h3>{esc(title)}</h3><p>{lead}</p><ol class="cs-l">{"".join(parts)}</ol>'
            + (f'<p class="cwarn"><b>Careful</b><span>{warn}</span></p>' if warn else "") + '</div>'
            f'<div class="cs-ok"><div class="cs-in"><h4><i>{tick}</i>Worked when</h4>{ok}</div></div></li>'
            for i, (title, _short, lead, parts, warn, ok) in enumerate(steps, 1))
        mark = brand_mark
        times = lambda s: f"{s // 60} min {s % 60} s"
        share = 100 * cloud_s / here_s
        ticks = "".join(f'<span style="left:{100 * 60 * k / here_s:.3f}%">{k}{" min" if k == 9 else ""}</span>' for k in range(0, here_s // 60 + 1, 3))
        race = (f'<figure class="brace" id="race" style="--min:{100 * 60 / here_s:.3f}%;--share:{share:.2f}%;--share-n:{share / 100:.3f}">'
                f'<div class="br-h"><span>One job, timed</span><span>{tests} tests &middot; drawn to scale &middot; a line a minute</span></div>'
                '<div class="br-g">'
                f'<div class="br-l"><b>Here</b><small>One 4-core machine</small></div>'
                f'<div class="br-t"><span class="br-bar"><em>{times(here_s)}</em></span></div>'
                f'<div class="br-l"><b>Burst</b><small>{boxes} machines at once</small></div>'
                f'<div class="br-t"><span class="br-lanes" aria-hidden="true"></span><em>{times(cloud_s)}</em></div>'
                f'<div class="br-ax" aria-hidden="true">{ticks}</div></div>'
                f'<figcaption>Measured on one project&rsquo;s job, with the same failing tests both ways. Each of the {boxes} stripes is a machine with its share of the tests; '
                'the answer comes when the last one finishes.</figcaption></figure>')
        to = {"c": '<span class="to c">Cloud</span>', "h": '<span class="to h">Here</span>'}
        where = [
            ("c", "4 test files or more", "Split across the machines, then put back together as one answer."),
            ("h", f"1 to 3 test files, or a {C('-k')} pick", "It would finish before the machines had started."),
            ("c", f"A whole file or folder that {C('slow_paths')} names, even one",
             f"Its tests spread over every machine: for a slow file you re-run while fixing it. It goes on the list on your yes, and stays only if the proof "
             f"on that file alone prints PROVED. A single test or a {C('-k')} pick of it stays here."),
            ("h", "Tests that need a service on this machine",
             f"A marker in {C('keep_local_markers')} that the run can select, or a variable in {C('keep_local_env')} that is set. "
             "Keep a marker only when its tests fail without the service: tests that skip without it need only their variable."),
            ("h", f"Coverage, {C('--lf')}, a debugger, or one process asked for", "Always."),
            ("h", f"A flag your adapter&rsquo;s {C('run_tests')} adds that {C('burst.json')} lacks",
             f"The cloud runs pytest with {C('pytest_args')}, never the adapter&rsquo;s own line. {C('init')} copies them."),
            ("h", "The cloud can&rsquo;t give a whole answer",
             "No room, a lost machine, no snapshot, or starting the machines took the run&rsquo;s time. The output&rsquo;s first line says why."),
        ]
        why_cmd = plate("python foreman/burst/burst_pytest.py --why -- <test paths>")
        where_html = ('<ul class="bwh">' + "".join(f'<li>{to[k]}<b>{cond}</b><span>{why}</span></li>' for k, cond, why in where) + '</ul>'
                      '<div class="bwh-f"><p class="brule"><b>A run only counts whole.</b> Every machine must finish, and the parts must add up to the whole suite. '
                      'Anything less is thrown away and the tests run here.</p>'
                      f'<div class="bwhy"><p>Where would a run go, and why?</p>{why_cmd}</div></div>')
        files_cmd = plate("python foreman/burst/burst_snapshot.py files --all")
        upload = ('<div class="bup"><section class="go"><h3>Goes</h3><ul>'
                  '<li>Your repo&rsquo;s files, tracked or not, except those under Never goes.</li>'
                  f'<li>A page your {C("docs/")} link to, even inside your job records.</li>'
                  '<li>A file a test names, even inside a skipped folder, so the test passes in the cloud as it does here.</li>'
                  f'<li>A small fixture database a test needs, once you name it in {C("allow_data")}.</li>'
                  '</ul>'
                  f'<div class="bup-c"><p>Both lists, sending nothing:</p>{files_cmd}</div></section>'
                  '<section class="no"><h3>Never goes</h3><ul>'
                  '<li>Anything git ignores.</li>'
                  f'<li><b>Secrets, tracked or not:</b> {C(".env")} files and names ending in {C(".env")}, such as {C("prod.env")} (examples like {C(".env.example")} do go), '
                  f'keys and certificates, {C("auth.json")}, cloud credentials.</li>'
                  '<li>Local databases, media and caches.</li>'
                  '<li>Links that lead out of the repo, or to any of these.</li>'
                  f'<li>Your job records: {C("foreman/")}, {C("work-sessions/")}, {C("scratch/")}.</li>'
                  f'<li>Anything you list in {C("never_upload")}.</li>'
                  f'<li>This computer&rsquo;s environment variables. A machine gets only what {C("env")} in {C("burst.json")} names, and a name that looks like a key is refused there.</li></ul></section></div>'
                  '<p class="cwarn"><b>Careful</b><span>These rules go by a file&rsquo;s name and place, not its text. A key typed inside a code file would go along. '
                  f'{C("files")} names any file holding text shaped like a known kind of key, but it can&rsquo;t know every kind: read the list before you say yes, '
                  f'and keep keys in {C(".env")}.</span></p>')
        for fact in ("such as `prod.env` (except examples: `.env.example`", "a page that your `docs/` link to, and a file that a test names",
                     "A file a test names goes, even from a skipped folder"):
            assert fact in flat, f"build_site: the Burst sheet says {fact!r}, addons/burst/README.md no longer does"
        agree = ('<ul class="bag">'
                 f'<li><b>Your code leaves this machine</b><p>It is uploaded to Daytona, which rents the machines. They start in Daytona&rsquo;s EU region; '
                 'its docs don&rsquo;t say where the uploaded copy is stored.</p></li>'
                 f'<li><b>Your account and key</b><p>A Daytona account, and a key you put in {C("~/.daytona_api_key")} yourself: one that can manage sandboxes and snapshots, nothing else.</p></li>'
                 '<li><b>Machine time</b><p>The job above used 1,712 machine-seconds: about $0.16 at the prices listed on 2026-12-15. '
                 'The uploaded copy is billed for as long as it exists.</p></li>'
                 '<li><b>A new account is smaller</b><p>On 2026-12-15 the first tier allowed 10 cores at once: five small machines, which ran that suite in 4 min 22 s instead of 15 min 13 s. '
                 'The 25 machines need the second tier: a linked card and a $25 top-up.</p></li></ul>')
        day = ('<ul class="ctips">'
               f'<li><b>One run the other way</b><p>{C("FOREMAN_BURST=0")} runs it here, {C("FOREMAN_BURST=1")} in the cloud.</p></li>'
               f'<li><b>After a dependency change</b><p>Nothing breaks: each machine reinstalls first, and the output says so. {C("build --replace")} saves that time again.</p></li>'
               f'<li><b>Is anything still running?</b><p>{C("burst_snapshot.py machines")} lists this project&rsquo;s machines, and {C("--delete")} removes them. '
               'Every run deletes its own, also when it is stopped, and each machine has an end time in case this computer dies mid-run.</p></li>'
               '<li><b>Two weeks unused</b><p>Daytona puts the snapshot to sleep, and the next run wakes it.</p></li></ul>')
        off = ('<ul class="blist">'
               f'<li><b>This machine</b><span>Delete {C("foreman/.burst")}.</span></li>'
               f'<li><b>The project</b><span>Delete the Burst line from {C("foreman/test-adapter.sh")}.</span></li>'
               f'<li><b>The uploaded code</b><span>{C("burst_snapshot.py remove")} deletes the snapshot. Daytona bills its storage for as long as it exists.</span></li></ul>')
        limits = ('<ul class="blist">'
                  '<li><b>Tests that lean on each other show up</b><span>Split across machines, a test that needed another one to run first fails. '
                  'That is a real fault in the test: fix it, never retry it to green.</span></li>'
                  f'<li><b>Linux, as root, with no {C(".git")}</b><span>A test that reads git history, needs a {C(".pem")} fixture or expects not to be root fails there, '
                  f'and the proof says so. Keep it here with a marker in {C("keep_local_markers")}, or write the fixture at test time.</span></li>'
                  '<li><b>An unpinned dependency</b><span>It can install a newer version in the cloud than the one on your computer, and fail tests there. '
                  'Pin it in your requirements; the proof shows it as a difference.</span></li>'
                  '<li><b>Windows line endings</b><span>A Windows checkout is sent with Linux line endings, as a Linux checkout would have them.</span></li>'
                  '<li><b>CI stays as it is</b><span>Burst replaces runs on your machine, never the run on the pull request.</span></li></ul>')
        for fact in ("Keep it here with a marker in `keep_local_markers`, or write the fixture at test time.", "as a Linux checkout would have them",
                     "in case this computer dies mid-run", "A dependency your requirements don't pin can install a newer version in the cloud", "than the one on your PC, and fail tests there."):
            assert fact in flat, f"build_site: the Burst sheet says {fact!r}, addons/burst/README.md no longer does"
        route = ('<div class="crh"><div class="crh-t"><h2>Turn it on <small>' + f'{n} steps' + '</small></h2></div>'
                 '<div class="crh-k"><div><span class="lab">Key &middot; what each plate is</span><ul class="ckey">'
                 '<li><span class="ctag pc">In your repo</span>you type it, in Bash</li><li><span class="ctag file">It prints</span>what a step ends with</li></ul></div>'
                 '<div><span class="lab">The easy way</span><p class="crule"><b><code>/f-setup</code> does all of this</b> (Step 1d), asking you at each yes. '
                 'By hand, from the repo, it is these steps.</p></div></div></div>'
                 f'<ol class="cr-strip" aria-label="The {n} steps">{strip}</ol><ol class="csteps">{steps_html}</ol>')
        foot = ('<div class="cfoot"><section class="cruns"><h2>Needs</h2>'
                f'<ul class="os"><li>{mark("python", "#3776AB")}Python 3.10+</li><li>{mark("gnubash", "")}Bash</li><li>{mark("burst", "")}A pytest suite</li></ul>'
                '<p><b>Python 3.10 or later on this machine, Bash, and a pytest suite.</b> Other test runners stay on this machine.</p>'
                '<p>The machines are Daytona&rsquo;s; the code that starts, splits, checks and deletes them is in your repo, under <code>foreman/burst/</code>.</p></section>'
                '<section class="cmore"><h2>The source</h2><p>This sheet follows the add-on&rsquo;s README. Every command here is copied from it.</p>'
                f'<a href="{esc(src_url)}">Read the Burst README &#8599;</a></section></div>')
        js = ('<script>(function(){var f=document.getElementById("race");if(!f||!window.IntersectionObserver||matchMedia("(prefers-reduced-motion: reduce)").matches)return;'
              'f.classList.add("wait");var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){f.classList.remove("wait");f.classList.add("go");io.disconnect()}},{threshold:.5});'
              'io.observe(f)})()</script>')
        body = (f'<main class="cl bu" id="burst"><div class="wrap"><header class="chead"><div class="chd"><div><span class="eyebrow">Sheet {sheet_no("burst.html")} · Burst</span>'
                '<h1>Burst</h1><p class="lede">For a pytest suite that is slow even with your own machine&rsquo;s workers on. Burst runs it on many rented machines at once, '
                'each taking a share of the tests, and gives back one answer. Off unless you say yes twice: once to install it, once to the upload after you have seen the file list.</p></div>'
                f'<ul class="cstat" aria-label="At a glance"><li><b>{boxes}</b><span>Machines</span></li><li><b>{round(here_s / cloud_s)}x</b><span>Faster,<br>one job</span></li>'
                '<li class="hv"><b>2</b><span>Yeses before<br>any upload</span></li></ul></div>' + race + '</header>'
                f'<section class="csec" id="where"><div class="csh"><h2>Where each run goes</h2><p>Decided run by run. What can&rsquo;t go whole runs here.</p></div>{where_html}</section>'
                f'<section class="csec" id="upload"><div class="csh"><h2>What goes, what stays</h2><p>By a file&rsquo;s name and place.</p></div>{upload}</section>'
                f'<section class="csec" id="agree"><div class="csh"><h2>What you agree to</h2><p>Read these before the first yes.</p></div>{agree}</section>'
                f'<section class="csec" id="steps">{route}</section>'
                f'<section class="csec" id="day"><div class="csh"><h2>Day to day</h2><p>Once it is on.</p></div>{day}</section>'
                f'<section class="csec" id="off"><div class="csh"><h2>Turn it off</h2><p>As far as you want.</p></div>{off}</section>'
                f'<section class="csec" id="limits"><div class="csh"><h2>Limits worth knowing</h2><p>What to expect from rented machines.</p></div>{limits}</section>'
                f'{foot}</div></main>' + self.foot() + js)
        return self.page("Burst · Topping Out", "Burst runs a slow pytest suite on many rented machines at once and gives back one answer: where each run goes, what is uploaded, and how to turn it on.",
                         CLOUD_CSS + BURST_CSS, "burst.html", body, subs=[("#race", "One job, timed"), ("#where", "Where each run goes"), ("#upload", "What goes, what stays"),
                                                                       ("#agree", "What you agree to"), ("#steps", f"{word} steps"), ("#day", "Day to day"), ("#limits", "Limits")])

    def rehearsal(self) -> str:
        """Rehearsal: proof that matches the risk (REHEARSAL.md). Why it is built in (the pilot), the deciding question and the
        four levels (section 2), the rules for the level, what to rehearse, the three verdicts (section 5), blind exams
        (section 6), who runs it in each mode, and what it needs. Every fact is checked against its source below."""
        repo = INSTALL["repo"]
        src_url = f"https://github.com/{repo}/blob/main/REHEARSAL.md"
        flat = lambda *parts: " ".join((ROOT.joinpath(*parts)).read_text(encoding="utf-8").split())
        reh, card = flat("REHEARSAL.md"), flat("skills", "f-signoff", "SKILL.md")
        for fact, src, name in (
                ("If this went live and failed, would we only find out by using it?", reh, "REHEARSAL.md"),
                ("a feature passed the plan check, the lens inspectors, the cross-family review and Greptile, and then failed the owner's live walk", reh, "REHEARSAL.md"),
                ("passed two clean runs in a row on blind exams", reh, "REHEARSAL.md"),
                ("found a privacy leak and slow text scans that sixteen exam runs never hit", reh, "REHEARSAL.md"),
                ("level 0 costs nothing extra", reh, "REHEARSAL.md"),
                ("**0 · normal checks**", reh, "REHEARSAL.md"), ("**1 · focused blind exam**", reh, "REHEARSAL.md"),
                ("**2 · multi-turn rehearsal**", reh, "REHEARSAL.md"), ("**3 · design experiment**", reh, "REHEARSAL.md"),
                ("A design experiment is never release evidence", reh, "REHEARSAL.md"), ("**Level 0 needs a reason:**", reh, "REHEARSAL.md"),
                ("**No silent downgrade.**", reh, "REHEARSAL.md"), ("**Inspectors check it.**", reh, "REHEARSAL.md"),
                ("Rehearse: the core of a feature with gradeable behaviour", reh, "REHEARSAL.md"),
                ("Don't: a button, a style change, docs, records, infrastructure", reh, "REHEARSAL.md"),
                ("Scored separately, never averaged", reh, "REHEARSAL.md"), ("1. **Interaction.**", reh, "REHEARSAL.md"),
                ("2. **Effect.**", reh, "REHEARSAL.md"), ("3. **Experience.**", reh, "REHEARSAL.md"),
                ("The right sentence with the wrong database change is a failure", reh, "REHEARSAL.md"),
                ("A **world** is a fictional business or dataset with planted traps", reh, "REHEARSAL.md"),
                ("Blind sealed worlds", reh, "REHEARSAL.md"), ("**never counts**", reh, "REHEARSAL.md"),
                ("The package ships no exam harness, worlds or judge", reh, "REHEARSAL.md"), ("`owed: no harness`", reh, "REHEARSAL.md"),
                ("the owner gives the word for the rehearsal's paid model calls", reh, "REHEARSAL.md"),
                ("needs its goal to name the spend for the exams", reh, "REHEARSAL.md"),
                ("The method was practised on four rehearsals", reh, "REHEARSAL.md"), ("adopted in Topping Out; effect not measured", reh, "REHEARSAL.md"),
                ("usually as the first job of a commission", reh, "REHEARSAL.md"), ("it is not a halt", reh, "REHEARSAL.md"),
                ("so the exams can't run and the job stops before them", reh, "REHEARSAL.md"),
                ("The rehearsal budget", flat("RULES.md"), "RULES.md"), ("plus any required real-model, browser or cutover checks", reh, "REHEARSAL.md"),
                ("the required live checks", reh, "REHEARSAL.md"), ("fixed starting point and scoring contract", reh, "REHEARSAL.md"),
                ("F-SIGNOFF: HALTED rehearsal level missing", card, "skills/f-signoff/SKILL.md")):
            assert fact in src, f"build_site: the Rehearsal sheet relies on {fact!r}, {name} no longer has it"
        C = "<code>{}</code>".format
        story = ('<div class="rstory">'
                 '<section class="dl-box"><header><h2>The first build</h2><small>A feature in the pilot</small></header><ul>'
                 '<li>Passed the plan check</li><li>Passed the lens inspectors</li><li>Passed the cross-family review</li><li>Passed Greptile</li></ul>'
                 '<p class="rs-out bad">Then failed the owner&rsquo;s live walk</p></section>'
                 '<section class="dl-box hv"><header><h2>Built by rehearsal</h2><small>The same feature</small></header><ul>'
                 '<li>Built again, this time by rehearsal</li></ul>'
                 '<p class="rs-out good">Two clean runs in a row on blind exams</p></section></div>'
                 '<p class="rs-note">From the pilot the method comes from. Reviews still earn their place: a rules read of rehearsal code found a privacy leak and slow text scans '
                 'that sixteen exam runs never hit. That pilot is the evidence so far: four rehearsals, three in a separate harness and one on the real app. '
                 'Running one on the real app with a foreman and builder, or under a Superintendent, is still proposed.</p>')
        levels = ('<ul class="blist">'
                  '<li><b>0 &middot; normal checks</b><span>A deterministic check proves the whole requirement. The proof plan you already write, plus any required real-model, browser or cutover checks: it costs nothing extra, and it needs a reason.</span></li>'
                  '<li><b>1 &middot; focused blind exam</b><span>Plausible wording could hide a wrong reading, source or action: a blind exam on the product path, with neighbouring cases that need different behaviour.</span></li>'
                  '<li><b>2 &middot; multi-turn rehearsal</b><span>Approval, time, identity, interruption or other systems change what is allowed: multi-turn cases across the services, with recorded state changes, controlled failures and the required live checks.</span></li>'
                  '<li><b>3 &middot; design experiment</b><span>The architecture is still being chosen: a short, disposable experiment with a fixed starting point and scoring contract, then the chosen design is proved in the real app at level 1 or 2. Never release evidence.</span></li></ul>')
        ask = ('<div class="rq"><div class="rq-sign"><span>The deciding question</span><q>If this went live and failed, would we only find out by using it?</q>'
               '<p>No: level 0. Yes: the level whose question fits. The plan records it, with the question that decided it.</p></div>' + levels + '</div>')
        rules = ('<ul class="blist">'
                 '<li><b>Level 0 needs a reason</b><span>A deterministic check proves the whole requirement.</span></li>'
                 '<li><b>No silent downgrade</b><span>Dropping below the level the plan or the charter set is your word. A bounded check proves only its scope, and the wider test stays recorded as owed.</span></li>'
                 '<li><b>Inspectors check it</b><span>The plan check and the lens inspection ask whether the job should have been at a higher level.</span></li>'
                 f'<li><b>The close checks it</b><span>{C("/f-signoff")} refuses a close whose plan has the rehearsal section but no level.</span></li></ul>')
        what = ('<div class="bup"><section class="go"><h3>Rehearse</h3><ul>'
                '<li>The core of a feature with gradeable behaviour.</li><li>Anything with a model in the loop.</li>'
                '<li>An integration whose live behaviour may differ from its docs.</li><li>Timing.</li>'
                '<li>Anything that once looked fine in review and failed live.</li></ul></section>'
                '<section class="no"><h3>Don&rsquo;t</h3><ul>'
                '<li>A button, a style change, docs, records or infrastructure.</li><li>A small bug fix with an obvious test.</li>'
                '<li>A one-off migration: it follows its own runbook.</li></ul></section></div>')
        verdicts = ('<ul class="ctips">'
                    '<li><b>Interaction</b><p>Did it ask only what mattered, keep to the approved terms, handle a change properly and give an honest status?</p></li>'
                    '<li><b>Effect</b><p>What do the stored records and receipts prove? A draft, an approval, an attempt and a delivery are told apart. Code checks exact facts and counts.</p></li>'
                    '<li><b>Experience</b><p>Did it feel natural and useful in the channel and language used, without revealing internals or dropping a required disclosure?</p></li></ul>'
                    '<p class="cwarn"><b>Never averaged</b><span>The right sentence with the wrong database change is a failure.</span></p>')
        worlds = ('<p class="crule">A <b>world</b> is a fictional business or dataset with planted traps, plus an empty sandbox. '
                  'The score comes from <b>blind sealed worlds</b> written by another model family: the run sees only the public part, and the key stays sealed. '
                  'A calibration world smoke-tests the harness and never counts. Only fictional data is used.</p>')
        modes = ('<table class="rmodes"><thead><tr><th>Who runs the job</th><th>Who picks the level and runs the rehearsal</th></tr></thead><tbody>'
                 '<tr><td>Foreman and builder</td><td>The foreman. A level 0 job is today&rsquo;s job.</td></tr>'
                 '<tr><td>Master builder</td><td>The master builder. Its unseen check is a held-out world it reads by counts only, because it plans and builds.</td></tr>'
                 '<tr><td>Superintendent</td><td>The Superintendent, for every job on the board it holds.</td></tr></tbody></table>')
        needs = ('<ul class="blist">'
                 '<li><b>Your project&rsquo;s harness</b><span>The package ships no exam harness, worlds or judge. A project builds its own, usually as the first job of a commission. '
                 f'Until it exists, a job&rsquo;s level still goes in the plan, and the ledger&rsquo;s rehearsal row reads {C("owed: no harness")}, listed for you; it doesn&rsquo;t halt the job.</span></li>'
                 '<li><b>The spend</b><span>Exams make paid model calls. With you there, on your word. In an autonomous run or a night shift, only if the goal names the spend; without it the job stops before the exams. Under a commission, from the charter&rsquo;s rehearsal budget.</span></li>'
                 '<li><b>Honest status</b><span>Practised on four rehearsals: three in a separate harness, one on the real app. Choosing a level is adopted in Topping Out; its effect is not measured yet.</span></li></ul>')
        foot = ('<div class="cfoot"><section class="cruns"><h2>Where it lives</h2>'
                f'<p>Every plan has a rehearsal section after its proof plan ({C("templates/PLAN.md")}), filled from {C("templates/REHEARSAL-PLAN.md")}. '
                'The acceptance ledger records the verdicts for a level 1 or higher job.</p></section>'
                '<section class="cmore"><h2>The source</h2><p>This sheet follows REHEARSAL.md, which gives every part its own status: proposed, adopted or practised.</p>'
                f'<a href="{esc(src_url)}">Read REHEARSAL.md &#8599;</a></section></div>')
        body = (f'<main class="cl su rh" id="rehearsal"><div class="wrap"><header class="chead"><div class="chd"><div><span class="eyebrow">Sheet {sheet_no("rehearsal.html")} · Rehearsal</span>'
                '<h1>Rehearsal</h1><p class="lede">Reviews check the code against the plan. A rehearsal checks what the product does in the situations a user will meet, before the merge. '
                'Every job picks a level, and level 0 costs nothing extra.</p></div></div></header>'
                f'{ask}{story}'
                f'<section class="csec ref" id="rules"><span class="ref-l">The details</span><div class="csh"><h2>The level is checked</h2><p>From the plan to the close.</p></div>{rules}</section>'
                f'<section class="csec" id="what"><div class="csh"><h2>What to rehearse</h2><p>Where a wrong answer would only show in use.</p></div>{what}</section>'
                f'<section class="csec" id="verdicts"><div class="csh"><h2>Three verdicts</h2><p>Scored separately, never averaged.</p></div>{verdicts}</section>'
                f'<section class="csec" id="worlds"><div class="csh"><h2>Blind exams</h2><p>Nobody grades their own homework, here either.</p></div>{worlds}</section>'
                f'<section class="csec" id="modes"><div class="csh"><h2>Who runs it</h2><p>The mode changes who does each step, never what is proved.</p></div>{modes}</section>'
                f'<section class="csec" id="needs"><div class="csh"><h2>What it needs</h2><p>Said plainly, before you rely on it.</p></div>{needs}</section>'
                f'{foot}</div></main>' + self.foot())
        return self.page("Rehearsal · Topping Out", "Reviews check the code against the plan. A rehearsal checks what the product does in the situations a user will meet, before the merge. Every job picks a level, 0 to 3.",
                         CLOUD_CSS + BURST_CSS + SUP_CSS + REH_CSS, "rehearsal.html", body,
                         subs=[("#rules", "The level is checked"), ("#what", "What to rehearse"), ("#verdicts", "Three verdicts"),
                               ("#worlds", "Blind exams"), ("#modes", "Who runs it"), ("#needs", "What it needs")])

    def superintendent(self) -> str:
        """The Superintendent: one session runs a whole board under a commission. Three ways to work, the six steps of a
        commission (every command copied from its source), what the grant covers and never covers (RULES.md, "A commission"),
        when it checks in (the Playbook's triggers), the hooks per tool (as proved in their README), the rehearsal levels
        every job picks (REHEARSAL.md section 2), and the example commission's board. Every fact is checked against its
        source below, so the sheet can't drift from the method."""
        repo = INSTALL["repo"]
        src_url = f"https://github.com/{repo}/blob/main/Superintendent-Playbook.md"
        flat = lambda *parts: " ".join((ROOT.joinpath(*parts)).read_text(encoding="utf-8").split())
        rules, book, hooks = flat("RULES.md"), flat("Superintendent-Playbook.md"), flat("skills", "f-commission", "hooks", "README.md")
        skill, reh, card = flat("skills", "f-commission", "SKILL.md"), flat("REHEARSAL.md"), flat("skills", "f-signoff", "SKILL.md")
        hook_src = (ROOT / "skills" / "f-commission" / "hooks" / "hook.mjs").read_text(encoding="utf-8")
        bot, bot_cmd = flat("addons", "superintendent-bot", "README.md"), 'node addons/superintendent-bot/setup/setup.mjs install --records "<the project\'s folder>" --apply'
        for fact, src, name in (
                ("`/goal commission: <path to COMMISSION-CHARTER-<slug>.md> @ <commit sha>, until done or stopped`", rules, "RULES.md"),
                ("**Only the owner's typed words grant it.**", rules, "RULES.md"), ("a difference is a stop", rules, "RULES.md"),
                ("| Starting each next job, once the one before is merged, with the Superintendent as its Foreman | covered", rules, "RULES.md"),
                ("| Greptile rounds 1 to 3 (act 10 covers only a fourth) | covered |", rules, "RULES.md"),
                ("| **Act 1, second half: merging each job** | **covered**", rules, "RULES.md"),
                ("| Board changes: adding, splitting and reordering jobs | covered, with the guards below |", rules, "RULES.md"),
                ("| A force push; a fourth Greptile round | never |", rules, "RULES.md"),
                ("| Board changes: removing jobs, merging jobs, topping out the board | never on the grant.", rules, "RULES.md"),
                ("| Spend over either budget, or raising one | never |", rules, "RULES.md"), ("| Any change to the charter | never |", rules, "RULES.md"),
                ("| A production deploy, a live customer account or real customer data | never:", rules, "RULES.md"),
                ("Reaching a budget is a stop, not an end", rules, "RULES.md"),
                ("| A product decision, or a change to an accepted ADR |", book, "Superintendent-Playbook.md"),
                ("| A security-class finding |", book, "Superintendent-Playbook.md"),
                ("| Half of either budget spent, then each further quarter ", book, "Superintendent-Playbook.md"),
                ("| No measured progress on a goal after N jobs (the charter sets N) |", book, "Superintendent-Playbook.md"),
                ("| The board grown by more than N jobs since the grant |", book, "Superintendent-Playbook.md"),
                ("| A finding you would defer to a later job |", book, "Superintendent-Playbook.md"),
                ("While waiting, continue granted work that does not depend on the answer", book, "Superintendent-Playbook.md"),
                ("**the owner's walk** through the whole goal on the real product", book, "Superintendent-Playbook.md"),
                ("**Without working hooks**", book, "Superintendent-Playbook.md"),
                ("at most four questions", skill, "skills/f-commission/SKILL.md"), ("**Never type, paste or send the grant line yourself.**", skill, "skills/f-commission/SKILL.md"),
                ("hold every merge for me", skill, "skills/f-commission/SKILL.md"),
                ("D 🦺 Commission", card.replace("  ", " "), "skills/f-signoff/SKILL.md"),
                ("| The grant line binds the session | yes | yes | yes |", hooks, "hooks/README.md"),
                ("| The order guard refuses, then allows after both reads | yes (Read tool) | yes (`cat` in the shell) | yes (`read_file`) |", hooks, "hooks/README.md"),
                ("Codex runs a project's hooks only once they are trusted.", hooks, "hooks/README.md"),
                ("write each compaction into the conversation's transcript as a step of type `CHECKPOINT`", hooks, "hooks/README.md"),
                ("If this went live and failed, would we only find out by using it?", reh, "REHEARSAL.md"),
                ("**0 · normal checks**", reh, "REHEARSAL.md"), ("**1 · focused blind exam**", reh, "REHEARSAL.md"),
                ("**2 · multi-turn rehearsal**", reh, "REHEARSAL.md"), ("**3 · design experiment**", reh, "REHEARSAL.md"),
                ("A design experiment is never release evidence", reh, "REHEARSAL.md"), ("**Level 0 needs a reason:**", reh, "REHEARSAL.md"),
                ("**In the Superintendent bot, a typed `go` stands for that line**", rules, "RULES.md"), (bot_cmd, bot, "the bot's README.md"),
                ("ends with: say \"go\"", bot, "the bot's README.md"), ("it is sent on, and a timer wakes it when that wasn't enough", bot, "the bot's README.md"),
                ("After 10 to 20 minutes without an answer it shows under **Needs you** in Orca too.", bot, "the bot's README.md"), ("It is a guard rail, not a sandbox", bot, "the bot's README.md"),
                ("The commission goes on there with that message", bot, "the bot's README.md"), ("**Check that it has full access:** the bot's settings, **Permissions**. That is what Orca gives a new bot", bot, "the bot's README.md"),
                ("this session is the bound one", hook_src, "hooks/hook.mjs")):
            assert fact in src, f"build_site: the Superintendent sheet relies on {fact!r}, {name} no longer has it"
        tick = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8.5l3.6 3.6 7.4-8"/></svg>'

        def toks(line):  # a command wraps between its words, never inside one
            return re.sub(r"\S+", lambda m: f'<span class="tk">{esc(m.group())}</span>' if len(m.group()) <= 32 else esc(m.group()), line)

        def plate(body, kind="pc", label="In a foreman session"):
            return f'<div class="cplt"><span class="ctag {kind}">{label}</span><pre><code>{toks(body)}</code></pre></div>'
        P = "<p>{}</p>".format
        C = "<code>{}</code>".format
        sub = lambda t: P(t).replace("<p>", '<p class="sub">')
        grant = "/goal commission: <charter> @ <commit>, until done or stopped"
        ways = ('<ul class="blist">'
                '<li><b>With you</b><span>Paste the opener. You answer its questions and give each word: go, open the PR, merge. The default.</span></li>'
                f'<li><b>Autonomous run</b><span>{C("/goal autonomous run")}: one job runs to the merge without you, and any stop waits for you.</span></li>'
                f'<li><b>Night shift</b><span>{C("/goal night shift")}: a list of jobs, one after another, each in a fresh session. It ends at any stop.</span></li>'
                f'<li><b>A commission</b><span>{C("/f-commission &lt;the goal&gt;")}, then one grant line. One session, the Superintendent, runs the rest of the board toward the goal, '
                'merges each job itself, adds or splits jobs within its charter, and checks in when it needs you. You walk the result at the end.</span></li></ul>')
        deal = ('<div class="deal">'
                '<section class="dl-box"><header><h2>You start it</h2><small>Once</small></header><ul>'
                f'<li>Name the goal: {C("/f-commission &lt;the goal&gt;")}</li>'
                '<li>Answer at most four questions: the measure, the budgets and when to check in, who builds each job, and what you keep for yourself</li>'
                '<li>Review the charter it drafts, then paste the one grant line it prints</li></ul></section>'
                '<div class="dl-go" aria-hidden="true"><span>One line</span></div>'
                '<section class="dl-box hv"><header><h2>It runs the board</h2><small>One session, until done or stopped</small></header><ul>'
                '<li>Every job by the full method: site walk, plan, plan check, builder, both inspections, Greptile</li>'
                '<li>Merges each job itself, once all of them pass</li>'
                '<li>Adds or splits jobs within the charter</li>'
                '<li>Hooks carry it across compactions in Claude Code, Codex and agy</li></ul></section>'
                '<div class="dl-go" aria-hidden="true"><span>It asks</span></div>'
                '<section class="dl-box"><header><h2>You finish it</h2><small>When asked, and at the end</small></header><ul>'
                '<li>Answer each check-in: one card, with the evidence and a recommendation</li>'
                '<li>Walk the whole goal on the real product</li>'
                '<li>Pick the board&rsquo;s next head</li></ul></section></div>')
        glance = ('<div class="glance">'
                  '<section class="gl-stop" id="checkin"><h2>It stops and asks you</h2><ul>'
                  '<li><b>A product decision</b>, or a change to an accepted decision record</li>'
                  '<li><b>A security-class finding</b></li>'
                  '<li><b>Half of either budget</b> spent, then each further quarter</li>'
                  '<li><b>No progress on a goal</b> after the number of jobs the charter sets</li>'
                  '<li><b>The board grown</b> by more jobs than the charter allows</li>'
                  '<li><b>A finding it would defer</b>: that job&rsquo;s merge waits for your answer</li></ul>'
                  '<p>Also a redesign call, a rehearsal exception, and every stop an autonomous run has (<code>RULES.md</code>, &ldquo;A commission&rdquo;). It stops only that line of work, and carries on with what doesn&rsquo;t depend on your answer.</p></section>'
                  '<section class="gl-no"><h2>It never</h2><ul>'
                  '<li><b>Deploys to production</b>, or touches a live customer account or real customer data</li>'
                  '<li><b>Spends past a budget</b>, or raises one: a reached budget is a stop</li>'
                  '<li><b>Changes its charter</b>: a change is yours, with a new grant line</li>'
                  '<li><b>Removes jobs</b> or combines two into one, or tops out the board</li>'
                  '<li><b>Force-pushes</b>, or runs a fourth Greptile round</li></ul></section></div>'
                  '<p class="gl-go"><a class="btn" href="raw/commission-board.html">Open the example board &#8599;</a>'
                  '<span>A made-up shop, mid-way through a commission. It needs a board, and Claude Code, Codex or agy; another tool works by hand.</span></p>')
        steps = [
            ("Draft the charter", "Charter", "Once the board exists. The job-close card offers it as option D.",
             [P("Name the goal in one sentence:") + plate("/f-commission <the goal, in one sentence>"),
              P("It reads your records first, then asks at most four questions: the measure, the budgets with the check-in triggers, who builds each job, "
                f"and anything you want kept for yourself, such as {C('hold every merge for me')}.")],
             "", P("The charter is committed, every decision in it quoting your words, and the hooks are installed for your tool.")),
            ("Paste the grant line", "Grant", "It prints the line; you submit it. It counts only when you do, never when an agent types it.",
             [plate(grant, "pc", "You type it")],
             "", plate("asking: this session is the bound one", "file", "It prints") + sub("The hooks&rsquo; status check, run from the Superintendent&rsquo;s own shell.")),
            ("The first hour", "First hour", "Before any job: the repository, the contract, and who controls what.",
             [P("It checks the repository and reads the method, the rules and the charter at its commit. It finds who controls each open job, "
                "proves the builder route and the hooks, and marks the board held.")],
             "", P(f"{C('held by commission &lt;slug&gt;')} in the board&rsquo;s {C('PROJECT.md')}, and a recovery report with a source for every field.")),
            ("Each job, by the method", "Each job", "It is the foreman of every job on the board, so nothing in a job is skipped.",
             [P("The site walk, the plan with its rehearsal level, the plan check, the builder, both inspections, Greptile and the ledger. "
                "Then it merges, one job at a time, and closes the job.")],
             "", P("Each job merged with its records, and the board page shows the goal it moved.")),
            ("Check-ins", "Check-ins", "One card: the decision, the evidence, a recommendation, and what carries on meanwhile.",
             [P("A job with a finding it would defer to a later job is held before its merge, until you accept or send back each one. "
                "While it waits, it carries on with work that doesn&rsquo;t depend on your answer.")],
             "", P("Your answer is in the words log, and the held job merges as soon as you give it.")),
            ("The close", "Close", "When the goal is met, at the charter&rsquo;s end date, or when you say stop.",
             [P("The fixed measure, then your walk through the whole goal on the real product, then a check that a fresh session could pick up from the records alone.")],
             "", P("The board&rsquo;s next head is yours to pick, as after any board. The Superintendent never tops out a board.")),
        ]
        n = len(steps)
        strip = "".join(f'<li><a href="#s{i}"><b>{i:02d}</b><span>{esc(short)}</span></a></li>' for i, (_t, short, *_r) in enumerate(steps, 1))
        steps_html = "".join(
            f'<li class="cs" id="s{i}"><div class="cs-n"><b>{i:02d}</b><span>Step {i} of {n}</span></div>'
            f'<div class="cs-b"><h3>{esc(title)}</h3><p>{lead}</p><ol class="cs-l">{"".join(f"<li>{x}</li>" for x in parts)}</ol>'
            + (f'<p class="cwarn"><b>Careful</b><span>{warn}</span></p>' if warn else "") + '</div>'
            f'<div class="cs-ok"><div class="cs-in"><h4><i>{tick}</i>Worked when</h4>{ok}</div></div></li>'
            for i, (title, _short, lead, parts, warn, ok) in enumerate(steps, 1))
        route = ('<div class="crh"><div class="crh-t"><h2>A commission, start to end <small>' + f'{n} steps' + '</small></h2></div>'
                 '</div>'
                 f'<ol class="cr-strip" aria-label="The {n} steps">{strip}</ol><ol class="csteps">{steps_html}</ol>')
        acts = ('<div class="bup"><section class="go"><h3>Covered</h3><ul>'
                '<li>Starting each next job, once the one before is merged.</li>'
                '<li>The go after each site walk, and the survey&rsquo;s starred answers, each marked as decided under the commission.</li>'
                '<li>Pushing the branch, opening the PR, and Greptile rounds 1 to 3.</li>'
                '<li>The walkthrough the ticket asks for, within the spend cap.</li>'
                '<li>Merging each job, only after every gate, both inspections, Greptile at 5/5 and the landing check.</li>'
                '<li>Adding, splitting and reordering jobs, through the board tool, each with the gap it closes.</li>'
                '<li>The records pushes.</li></ul>'
                '<div class="bup-c"><p>The charter repeats the full table, and can only narrow it.</p></div></section>'
                '<section class="no"><h3>Never</h3><ul>'
                '<li>A force push, or a fourth Greptile round.</li>'
                '<li>Removing or merging jobs, or topping out the board: only you say that.</li>'
                '<li>Spend over either budget, or raising one: reaching a budget is a stop, not an end.</li>'
                '<li>Any change to the charter: that is a new commit and a new grant line, yours.</li>'
                '<li>A production deploy, a live customer account or real customer data.</li></ul></section></div>'
                f'<p class="cwarn"><b>Pinned</b><span>The grant names the charter&rsquo;s commit. Before using it, and after every compaction, '
                'the Superintendent checks the file against that commit: a difference is a stop.</span></p>')
        tools = ('<ul class="bag">'
                 f'<li><b>Claude Code</b><p>Hooks in {C(".claude/settings.local.json")}. Proved: the binding, your words, recovery after a resume and after {C("/compact")}, '
                 'the summary kept for the drift check, and the order guard.</p></li>'
                 f'<li><b>Codex</b><p>Trust the hooks with {C("/hooks")} first: until then Codex skips them without a word. Proved: the binding, your words, recovery after a resume and after an automatic compaction, and the order guard.</p></li>'
                 '<li><b>agy</b><p>No compaction event, so before each model call its hook looks for a new compaction in the conversation&rsquo;s transcript. '
                 f'Proved: the binding, your words once per message, recovery after {C("/compact")}, and the order guard.</p></li>'
                 '<li><b>Without hooks</b><p>Another tool still works, by hand: the Superintendent writes each of your messages to the words log itself, '
                 'and after a compaction you paste the recovery prompt.</p></li></ul>')
        orca_bot = ('<ul class="blist">'
                    f'<li><b>You type go</b><span>It shows you the plan in plain words and ends with: say &ldquo;go&rdquo;. No grant line to paste, at the start or after a change of plan.</span></li>'
                    '<li><b>It goes on by itself</b><span>When a turn ends with work left it is sent on, and a timer wakes it when that wasn&rsquo;t enough. What it asks and you don&rsquo;t answer shows under Needs you in Orca.</span></li>'
                    '<li><b>A guard on merges</b><span>A hook refuses any merge or push your grant doesn&rsquo;t cover. It is a guard rail, not a sandbox.</span></li>'
                    '<li><b>Claude, GPT or Gemini</b><span>Switch the same chat when a plan is used up. The commission goes on there with your next message.</span></li></ul>'
                    + plate(bot_cmd, "pc", "In your Topping Out folder, once the bot is made in Orca")
                    + f'<p class="sub">The bot needs full access, Orca&rsquo;s default for a new one, since it works while you are away. <a href="https://github.com/{repo}/blob/main/addons/superintendent-bot/README.md">What you agree to, and how to try it first &#8599;</a></p>')
        board = ('<div class="bwh-f"><p class="brule"><b>The board page shows the commission</b> while it holds the board: who runs it and since when, each goal from its start to its target, '
                 'what needs you (first in Needs you), and the budgets. With no commission the page is exactly as before.</p>'
                 '<div class="bwhy"><p>A made-up shop&rsquo;s commission, mid-way: one merge held for you, one call waiting.</p>'
                 '<p><a href="raw/commission-board.html">Open the example commission&rsquo;s board &#8599;</a></p></div></div>')
        foot = ('<div class="cfoot"><section class="cruns"><h2>Needs</h2>'
                f'<ul class="os"><li>{brand_mark("claude", "#D97757")}Claude Code</li><li>{brand_mark("openai", "")}Codex</li><li>{brand_mark("gemini", "#4285F4")}agy</li></ul>'
                '<p><b>A board, and the Superintendent in one of these tools</b>, the three its hooks are written for; another tool works by hand. The hooks install with the charter. The builder and the inspectors are the ones every job uses.</p>'
                '<p>It is in use: the Playbook says what it has run, and what isn&rsquo;t measured yet.</p></section>'
                '<section class="cmore"><h2>The source</h2><p>This sheet follows the Superintendent&rsquo;s Playbook, the commission in the rules, and the hooks&rsquo; README.</p>'
                f'<a href="{esc(src_url)}">Read the Superintendent&rsquo;s Playbook &#8599;</a></section></div>')
        body = (f'<main class="cl su" id="superintendent"><div class="wrap"><header class="chead"><div class="chd"><div><span class="eyebrow">Sheet {sheet_no("superintendent.html")} · The Superintendent</span>'
                '<h1>The Superintendent</h1><p class="lede">Give it a goal, and it runs your whole board toward it, job by job, by the full method. '
                'It merges each job itself, and stops only for the calls that are yours.</p></div>'
                f'<figure class="suphat" aria-hidden="true">{ROLE_ICONS["superintendent"]}<ol>'
                '<li class="ok">01</li><li class="ok">02</li><li class="ok">03</li><li class="run">04</li><li class="you">05</li><li class="next">06</li></ol>'
                '<figcaption>One session &middot; the whole board</figcaption></figure></div></header>'
                f'{deal}{glance}'
                f'<section class="csec ref" id="ways"><span class="ref-l">The details</span><div class="csh"><h2>Four ways to work</h2><p>The same checks in every job. What changes is who gives the words.</p></div>{ways}</section>'
                f'<section class="csec" id="steps">{route}</section>'
                f'<section class="csec" id="acts"><div class="csh"><h2>What the grant covers</h2><p>From the rules, act by act.</p></div>{acts}</section>'
                f'<section class="csec" id="hooks"><div class="csh"><h2>One session, nothing to paste</h2><p>Hooks keep your words and put the recovery back after each compaction.</p></div>{tools}</section>'
                f'<section class="csec" id="bot"><div class="csh"><h2>Or run it as an Orca bot</h2><p>Optional: the same Superintendent, in one Orca chat.</p></div>{orca_bot}</section>'
                '<section class="csec" id="levels"><div class="csh"><h2>Rehearsal levels, for every job</h2><p>How much proof a job needs, picked in its plan.</p></div>'
                '<p class="crule">Every job picks one, 0 to 3, whoever runs it. Under a commission the Superintendent picks it, and keeps the rehearsal decisions <code>REHEARSAL.md</code> section 10 gives it. '
                '<a href="rehearsal.html">The levels, the rules and the evidence: Rehearsal &rarr;</a></p></section>'
                f'<section class="csec" id="board"><div class="csh"><h2>Follow it on the board</h2><p>Generated from the commission&rsquo;s record.</p></div>{board}</section>'
                f'{foot}</div></main>' + self.foot())
        return self.page("The Superintendent · Topping Out", "Give it a goal, and it runs your whole board toward it, job by job, by the full method. It merges each job itself, and stops only for the calls that are yours.",
                         CLOUD_CSS + BURST_CSS + SUP_CSS, "superintendent.html", body,
                         subs=[("#ways", "Four ways to work"), ("#steps", f"{n} steps"), ("#acts", "What the grant covers"),
                               ("#hooks", "The hooks"), ("#bot", "As an Orca bot"), ("#levels", "Rehearsal levels"), ("#board", "The board")])


    def playbooks(self) -> str:
        """Who does what. The first tab is the crew on one page: the Order of works' two switches (crew, your yes) and key, a
        card a role with what it does and never does, the two crews side by side, and one job seat by seat. Then a tab per
        role: its job (does / never, what it hands on) with its playbook sections on the left and the one being read on the right."""
        roles = method_roles()
        secs, ideas = pb_sections()
        method = (ROOT / "METHOD.md").read_text(encoding="utf-8")

        def lst(xs):
            return "".join(f"<li>{inline(x)}</li>" for x in xs)

        # the playbooks speak to the foreman as "you"; this page keeps "you" for the reader, so the titles say "it"
        shown = {"Before you plan": "Before it plans", "When you write code yourself": "When it writes code itself",
                 "Talking to the owner": "Talking to you", "Your own scorecard": "Its own scorecard"}

        def idea(bk):
            words = re.sub(r"\*\*", "", ideas[bk][0][1][0]).split()
            return f'{esc(" ".join(words[:3]))} <em>{esc(" ".join(words[3:]))}</em>'

        def dn(does, never, do_h="Does", never_h="Never"):
            return (f'<div class="dn"><div class="do"><h3>{do_h}</h3><ul>{lst(does)}</ul></div>'
                    f'<div class="no"><h3>{never_h}</h3><ul>{lst(never)}</ul></div></div>')

        # each role's own page: (icon, hat, where it works, the plain line, its OUT docket, the line beside the docket, the heading over its pages)
        JOB = {
            "f": ("foreman", "foreman", "In a foreman and builder job",
                  "It makes every decision before the builder starts, and checks everything the builder hands back.",
                  ("Work orders", "Exact tasks, each with its tests."),
                  "A work order is a file of exact tasks, each with its tests and its own commit. The builder gets a one-line pointer to it.",
                  ("Its playbook", "{n} sections, read in full at the start of every job")),
            "b": ("builder", "builder", "In a foreman and builder job",
                  "The builder runs on the model you pick for the job: a frontier model, a fast one or a cheap one. Every builder gets the same kind of work order.",
                  ("Commits, one per task", "A test that breaks stops the work."),
                  "Records call it the builder, never by its model, vendor or tool (<code>METHOD.md</code> §0).",
                  ("Its playbook", "{n} sections, read in full at the start of every job")),
            "m": ("master", "master", "In a master builder job",
                  "One session, on the model you pick, plans the job and builds it. There is no foreman and there are no work orders. Every check stays, and each is done by someone else.",
                  ("Commits, one per task", "No work orders, so no handoffs."),
                  "It has no playbook of its own: it plans by the foreman&rsquo;s rules and builds test-first like the builder (<code>METHOD.md</code> §4, &ldquo;MASTER BUILDER&rdquo;). "
                  "Records call it the master builder, never by its model, vendor or tool.",
                  ("Its job", "{steps} steps, every review done by someone else")),
            "i": ("inspectors", "inspectors", "In every job",
                  "They read the plan before any code, and the change after it. One read always comes from another model family: a model made by another company.",
                  ("Findings, never fixes", "Each one checked before it is accepted."),
                  "The foreman, or the master builder, reproduces every finding before it accepts or rejects it. Only what it accepts is fixed, test-first.",
                  ("Their reads", "before any code, after the build, on the pull request")),
            "y": ("you", "you", "In every job",
                  "You say what to build, start each job and give the word. You never have to referee a technical choice.",
                  ("Your word", "Typed by you, in the session."),
                  "A message relayed by voice (marked <code>[voice]</code>) is never your word, and approval for one act never extends to the next (<code>RULES.md</code>).",
                  ("Your part", "the words you say, step by step")),
        }
        tile_line = {"y-words": "Each word a job waits for, and whether a /goal can give it."}

        def docket(key):
            out, beside = JOB[key][4], JOB[key][5]
            return f'<div class="jbo"><div class="rvo"><i>Out</i><span><b>{out[0]}</b><small>{out[1]}</small></span></div><p>{beside}</p></div>'

        your_yes = ('<h5 class="pbsh">Your yes <span>what a /goal covers, and what it never does</span></h5>'
                    '<div class="ropt">' + crew_switch("Your yes", "yes", [("up", "Up front"), ("lv", "Live")]) + YES_SWITCH_HTML + '</div>'
                    '<div class="rvgc"><div class="rvgy"><h5><span class="ry ry-g up"><i aria-hidden="true"></i></span>It covers, for the jobs it names</h5>'
                    f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in ROUTE_COVERS)}</ul></div>'
                    '<div class="rvgn"><h5><span class="ry ry-w"><i aria-hidden="true"></i></span>It never covers</h5>'
                    f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in ROUTE_NEVER)}</ul></div></div>'
                    '<p class="rvnote">Only three goals give a yes up front: <code>/goal commission</code> for a whole board inside a charter you approved (<a href="superintendent.html">the Superintendent</a>), which also covers starting each next job and adding or splitting jobs on that board; <code>/goal autonomous run</code> for one job; and <code>/goal night shift</code> for several. '
                    'Any other standing goal grants nothing. Every check still runs, and any stop ends a run or a night shift and waits for you; under a commission it holds that line of work.</p>')

        def reads(author):
            cells = [("others", "#B98AE0", "Before any code", "Plan check", f"Every model family but {author} reads the plan cold."),
                     ("lens", "#3FAE6A", "After the build", "Lens inspection", "Up to nine fresh review agents, one angle each."),
                     ("others", "#B98AE0", "After the build", "Independent inspection", "A fresh session of a different model family reads the whole change.")]
            return ('<ol class="crt crt3">' + "".join(f'<li style="--hat:{c}"><span class="crl">{crew_hat(k)}<i>{when}</i></span><strong>{name}</strong><small>{line}</small></li>'
                                                      for k, c, when, name, line in cells) + "</ol>")

        def job(key, role, mine):
            """A role's first page: does and never does, what it hands on, then its other pages as tiles."""
            if key == "i":
                pair = dn(*PLAIN_ROLES["inspectors"])
            else:
                heads = ("You do", "You never have to") if key == "y" else ("Does", "Never")
                pair = f'<div class="pl">{dn(*PLAIN_ROLES[role], *heads)}</div><div class="ex">{dn(*roles[role], "Does", "Never does")}</div>'
            h, sub = JOB[key][6]
            tiles = "".join(f'<li><button type="button" data-open="{pid}"><span class="sno">{n:02d}</span><b>{esc(shown.get(short, short))}</b>'
                            f'<small>{inline(tile_line.get(pid) or next((e[1] for e in PLAIN.get(pid, []) if e[0] == "p"), ""))}</small></button></li>'
                            for n, (_k, _t, pid, short, *_r) in enumerate(mine, 1))
            extra = (your_yes if key == "y" else
                     '<h5 class="pbsh">Who checks it <span>every review is someone else&rsquo;s</span></h5>' + reads("its own") if key == "m" else "")
            return (f'<p class="lead">{JOB[key][3]}</p>{pair}{docket(key)}{extra}'
                    + f'<h5 class="pbsh">{h} <span>{sub.format(n=len(mine), steps=len(mlist))}</span></h5>' + (reads("the plan author&rsquo;s") if key == "i" else "") + f'<ol class="pbsec{" one" if len(mine) == 1 else ""}">{tiles}</ol>')

        # every page in reading order across the roles: (role key, role title, id, short name, kicker, body html, rule count)
        order, sources = [], {}
        msteps = re.search(r"^\*\*MASTER BUILDER\*\*.*?\n\n(?:.*?\n\n)*?((?:\d+\. [^\n]*\n)+)", method, re.S | re.M)
        if not msteps:
            raise SystemExit("build_site: METHOD.md section 4 needs the numbered MASTER BUILDER steps")
        mlist = [re.sub(r"^\d+\.\s*", "", x) for x in msteps.group(1).strip().splitlines()]
        # the inspectors have no row in METHOD.md's role table: their page is written from section 0's sentence and section 8's opening
        insp = [m.group(0) for m in (re.search(r"^Topping Out has four roles:[^\n]*", method, re.M), re.search(r"^The end game\. \*\*Two inspections[^\n]*", method, re.M)) if m]
        if len(insp) != 2:
            raise SystemExit("build_site: METHOD.md needs 'Topping Out has four roles: …' (section 0) and 'The end game. **Two inspections …' (section 8)")
        for key, role, bk, title in (("f", "foreman", "F", "Foreman"), ("b", "builder", "B", "Builder"), ("m", "master builder", "", "Master builder"),
                                     ("i", "inspectors", "", "Inspectors"), ("y", "owner", "", "You")):
            mine = [(name, kicker, bl) for k, name, kicker, bl in secs if k == bk] if bk else []
            sources[f"{key}-job"] = repr(insp) if key == "i" else repr(roles[role])
            order.append((key, title, f"{key}-job", "Job description", "", None, 0))
            for name, kicker, bl in mine:
                short = re.sub(r"\s*\(.*\)$", "", name)
                body, n = reader_html(bl)
                pid = f'{bk.lower()}-{re.sub(r"[^a-z]+", "-", short.lower()).strip("-")}'
                sources[pid] = repr(bl)
                order.append((key, title, pid, short, kicker, f'<div class="body"><div class="pl">{plain_html(PLAIN.get(pid, []))}</div><div class="ex">{body}</div></div>', n))
            if key == "m":
                sources["m-steps"] = repr(mlist)
                order.append(("m", title, "m-steps", "The steps", "", '<div class="body"><div class="pl">' + plain_html(PLAIN["m-steps"]) + '</div><div class="ex"><ol class="rl">'
                              + "".join(f"<li>{inline(x)}</li>" for x in mlist) + "</ol></div></div>", 0))
            if key == "i":
                sources["i-reads"] = repr(insp)
                order.append(("i", title, "i-reads", "The reads", "", f'<div class="body">{plain_html(PLAIN["i-reads"])}</div>', 0))

        plain_check(sources)
        flat = {t: w for _p, _n, _s, _o, st in flow_phases() for _a, t, _d, _tags, w in st}
        wrows = []
        for num, (step, *_r) in enumerate(FRONT["route_once"] + FRONT["route_loop"], 1):
            slug = re.sub(r"[^a-z]+", "-", step.lower()).strip("-")
            link = f'<a href="route.html#{slug}"><b>{num:02d} {esc(step)}</b></a>'
            for ft in ORDER_MAP[step]:
                w = ORDER_WORDS.get(ft, flat[ft])
                if w:
                    wrows.append(f'<li>{yes_mark(ROUTE_YES[ft][0], w)}<div>{link}<p>{esc(ROUTE_YES[ft][1])}</p></div></li>')
            for k_, w, note in ROUTE_YES_MORE.get(step, []):
                if k_ == "word":
                    wrows.append(f'<li>{yes_mark(k_, w)}<div>{link}<p>{esc(note)}</p></div></li>')
        order.append(("y", "You", "y-words", "Your words", "",
                      '<div class="body"><p class="lead">Nothing on this list happens without your yes. Each word is typed by you, in the session: '
                      'a message relayed by voice (marked <code>[voice]</code>) is never your word.</p>'
                      '<div class="ropt">' + crew_switch("Your yes", "yes", [("up", "Up front"), ("lv", "Live")]) + YES_SWITCH_HTML + '</div>'
                      '<ul class="ywords">' + "".join(wrows) + '</ul>'
                      '<p class="nt">A <code>/goal</code> never covers a tracker move, a message, a force push, a fourth review round, or an edit outside the ticket or a migration '
                      'unless your repo profile holds a standing grant (<code>RULES.md</code>, &ldquo;It never covers&rdquo;).</p></div>', 0))

        def nav_btn(j, arrow_left):
            key, title, pid, short, *_ = order[j]
            name = f"{title}: job description" if short == "Job description" else shown.get(short, short)
            return (f'<button type="button" data-open="{pid}"><span>{"&larr; Previous" if arrow_left else "Next &rarr;"}</span><small>{esc(name)}</small></button>')

        pages = {"f": [], "b": [], "m": [], "i": [], "y": []}
        rows = {"f": [], "b": [], "m": [], "i": [], "y": []}
        role_of = {"f": "foreman", "b": "builder", "m": "master builder", "i": "inspectors", "y": "owner"}
        for j, (key, title, pid, short, kicker, body, n) in enumerate(order):
            mine = [o for o in order if o[0] == key]
            i = [o[2] for o in mine].index(pid)
            first = i == 0
            head = ({"y": "You <em>give the word.</em>", "m": "It plans <em>and builds.</em>", "i": "They find. <em>They never fix.</em>"}.get(key) or idea({"f": "F", "b": "B"}[key])) if first else esc(shown.get(short, short))
            if first and key == "f":
                head = re.sub(r"^You are the ", "It is the ", head)
            lead0 = next((e[1] for e in PLAIN.get(pid, []) if e[0] == "p"), "")
            said = kicker and re.sub(r"[^a-z0-9 ]", "", lead0.lower()).startswith(re.sub(r"[^a-z0-9 ]", "", kicker.lower()))
            label = (f"{title} · job description" if first else f"{title} · your part" if key == "y" else f"{title} · step by step" if key == "m"
                     else f"{title} · read by read" if key == "i" else f"{title} · playbook" + (f" · {esc(kicker)}" if kicker and not said else ""))
            prev_ = nav_btn(j - 1, True) if j > 0 else "<span></span>"
            next_ = nav_btn(j + 1, False) if j + 1 < len(order) else "<span></span>"
            if first:
                body = job(key, role_of[key], mine[1:])
                head_h = (f'<div class="jbh">{ROLE_ICONS[JOB[key][0]]}<div><h4 class="idea1">{head}</h4>'
                          f'<div class="who">{crewman(JOB[key][1])}<span class="jbin">{JOB[key][2]}</span></div></div></div>')
            else:
                head_h = f"<h4>{head}</h4>"
            pages[key].append(f'<section class="spage{" jb" if first else ""}" id="{pid}"{"" if first else " hidden"}><div class="sbar"><span>{label}</span>'
                              + (f"<span>{i} / {len(mine) - 1}</span>" if not first else "") + f'</div>{head_h}{body}'
                              + f'<div class="snav">{prev_}{next_}</div></section>')
            if first:
                rows[key].append(f'<li><button type="button" class="srow job on" data-open="{pid}"><b>Job description</b><i>does / never</i></button></li>')
            else:
                rows[key].append(f'<li><button type="button" class="srow" data-open="{pid}"><b>{esc(shown.get(short, short))}</b></button></li>')

        def pane(key, src, title):
            side = ""
            if key != "i":
                exact = f"<code>{esc(src)}</code> and <code>METHOD.md</code> §0, word for word" if src else "<code>METHOD.md</code>, word for word"
                side = (f'<div class="swd"><div class="wsw" role="group" aria-label="Wording"><button type="button" data-w="pl" aria-pressed="true">Plain</button>'
                        f'<button type="button" data-w="ex" aria-pressed="false">Exact wording</button></div>'
                        f'<p class="wnote"><span class="pl">Short and plain, written for this page.</span><span class="ex">{exact}.</span></p></div>')
            side += f'<ul>{rows[key][0]}</ul>'
            if len(rows[key]) > 1:
                side += f'<h3>{JOB[key][6][0]}</h3><ul>{"".join(rows[key][1:])}</ul>'
            return (f'<div class="pane" data-role="{key}" role="tabpanel" aria-label="{title}" hidden>'
                    f'<nav class="side" aria-label="{title}: job and pages">{side}</nav><div class="reader">{"".join(pages[key])}</div></div>')

        ids = {"f": "foreman", "b": "builder", "m": "master-builder", "i": "inspectors", "y": "you"}

        def tabb(key, icon, title, sub):
            return (f'<button type="button" class="tab {key}" role="tab" id="{ids[key]}" data-rtab="{key}" aria-selected="false">'
                    f'{ROLE_ICONS[icon]}<span><b>{title}</b><span>{sub}</span></span></button>')

        crews_ic = ('<svg class="si" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="9" width="9" height="9" fill="#F07D1A" stroke="#101316" stroke-width="1.6"/>'
                    '<rect x="13" y="9" width="9" height="9" fill="#FBB401" stroke="#101316" stroke-width="1.6"/><path d="M6.5 5v3M17.5 5v3M6.5 5h11" stroke="#101316" stroke-width="1.6" fill="none"/></svg>')
        crew_tab = (f'<button type="button" class="tab o" role="tab" id="crews" data-rtab="overview" aria-selected="true">{crews_ic}'
                    '<span><b>Two crews</b><span>Everyone, on one page</span></span></button>')
        body = (f'<main id="roles" data-desk data-crew="fb" data-yes="up" data-host="0"><div class="wrap"><header class="rhead2"><span class="eyebrow">Sheet {sheet_no("playbooks.html")} · Playbooks</span><h1>Who does what</h1>'
                '<p class="lede">Two crews can build a job: a foreman with a builder, or a master builder. Either way, inspectors check the work, and nothing merges without your word. Or hand a whole board to one session, <a href="superintendent.html">the Superintendent</a>: it is the foreman on every job, and merges each one under your grant.</p></header>'
                f'<div class="tabs" role="tablist" aria-label="Crews and roles">{crew_tab}{tabb("f", "foreman", "Foreman", "Plans, writes, reviews")}'
                f'{tabb("b", "builder", "Builder", "Builds what is written")}{tabb("m", "master", "Master builder", "Plans and builds")}'
                f'{tabb("i", "inspectors", "Inspectors", "Find, never fix")}{tabb("y", "you", "You", "Give the word")}</div>'
                f'<div class="desk"><div class="pane full" data-role="overview" role="tabpanel" aria-label="Two crews"><div class="reader">{crews_pane()}</div></div>'
                f'{pane("f", "Foreman-Playbook.md", "Foreman")}{pane("b", "Builder-Playbook.md", "Builder")}{pane("m", "", "Master builder")}'
                f'{pane("i", "", "Inspectors")}{pane("y", "", "You")}</div>'
                '</div></main>' + self.foot() + ROLES_JS + CREWS_JS)
        return self.page("Playbooks · Topping Out", "Who does what: the two crews, what the foreman, the builder, the master builder, the inspectors and you each do and never do, and the playbook each role follows.",
                         ROLES_CSS + OVERVIEW_CSS + ROUTE_CSS + CREWS_CSS, "playbooks.html", body,
                         subs=[("#crews", "Two crews"), ("#foreman", "Foreman"), ("#builder", "Builder"), ("#master-builder", "Master builder"), ("#inspectors", "Inspectors"), ("#you", "You")])

    # ---------- your repo: a site plan of the folders Topping Out adds, from SETUP.md section 2 ----------

    def repo(self) -> str:
        """Your repo, in the Order of works' language. Folders: SETUP.md's tree as one schedule (path, what it holds, who
        writes it, at which step), filtered by when. Follow a job: the Order of works' 11 steps, each with the files it
        writes. Not in here: what no step writes, one repo or two, and what the install leaves in the package."""
        R = repo_plan()
        nodes = R["nodes"]
        by_id = {n["id"]: n for n in nodes}
        kids = {n["id"]: [] for n in nodes}
        stack = []
        for n in nodes:
            while stack and stack[-1]["depth"] >= n["depth"]:
                stack.pop()
            n["parent"] = stack[-1]["id"] if stack else None
            if stack:
                kids[stack[-1]["id"]].append(n["id"])
            stack.append(n)
        IM = install_map()
        steps = [s for s, *_r in FRONT["route_once"] + FRONT["route_loop"]]
        once = len(FRONT["route_once"])
        icons = list(STEP_ICONS)[:len(steps)]
        if set(REPO_JOB) != set(steps):
            raise SystemExit(f"build_site: REPO_JOB and the Order of works' steps disagree: {sorted(set(REPO_JOB) ^ set(steps))}")

        def find(key):
            hit = [n for n in nodes if n["path"] == key] or [n for n in nodes if n["name"].startswith(key)]
            if len(hit) != 1:
                raise SystemExit(f"build_site: REPO_JOB names {key!r}, which is not one row of SETUP.md's tree")
            return hit[0]

        # each tree row: the steps that write it, and who, for either crew
        at, who_fb, who_mb, mb_none = {}, {}, {}, {}
        for k, st in enumerate(steps, 1):
            for key, _lab, _what, fb, mb in REPO_JOB[st][1]:
                for kk in ([key] if isinstance(key, str) else key):
                    i = find(kk)["id"]
                    if k not in at.setdefault(i, []):
                        at[i].append(k)
                    who_fb.setdefault(i, [])
                    who_mb.setdefault(i, [])
                    who_fb[i] += [r for r in fb if r not in who_fb[i]]
                    who_mb[i] += [r for r in (fb if mb == "same" else mb or []) if r not in who_mb[i]]
                    mb_none[i] = mb_none.get(i, True) and mb is None
        for key, flow_step in REPO_MB_WHY.items():
            if not mb_none.get(find(key)["id"]) or flow_step not in MB_SKIP:
                raise SystemExit(f"build_site: REPO_MB_WHY {key!r} must be a row no master builder job writes, with its MB_SKIP line")
        mb_why = {find(k)["id"]: MB_SKIP[v] for k, v in REPO_MB_WHY.items()}
        holds = {find(k)["id"]: v for k, v in REPO_HOLDS.items()}
        bare = [n["path"] for n in nodes if n["depth"] > 1 and not n["desc"] and n["id"] not in holds]
        if bare or any(by_id[i]["desc"] for i in holds):
            raise SystemExit(f"build_site: REPO_HOLDS must cover exactly the tree rows SETUP.md gives no description: {bare}")
        for path, _w, _by, _st, src, needle in REPO_ALSO + [(t, x, "", "", s, nd) for t, x, s, nd in REPO_NEVER]:
            if needle not in (ROOT / src).read_text(encoding="utf-8"):
                raise SystemExit(f"build_site: Your repo says {path!r} from {src}, which no longer has {needle!r}")
        for p, words in REPO_LEFT:
            if not (ROOT / p).exists() or IM["dest"](p) is not None:
                raise SystemExit(f"build_site: Your repo says the install leaves {words} behind, but install.mjs copies {p} (or it is gone)")

        def installed(n):
            """True when the installer copies or creates this row: worked out from install.mjs, not from SETUP.md's column."""
            base = by_id[n["parent"]]["path"] if n["parent"] is not None else ""
            paths = [base + x.strip() for x in n["name"].split(", ")] if ", " in n["name"] else [n["path"]]
            def one(p):
                if p in IM["dirs"] or p in IM["dests"] or "foreman/INSTALL-RECEIPT.txt" == p and p in IM["src"]:
                    return True
                return p.endswith("/") and any(d.startswith(p) for d in IM["dests"])
            return all(one(p) for p in paths)
        for n in nodes:
            if n["who"] == "install" and not installed(n):
                raise SystemExit(f"build_site: SETUP.md says the install makes {n['path']!r}; install.mjs does not copy or create it")

        folder = '<path d="M2 6h7l2 2h11v12H2Z" fill="#FBB401" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/>'
        file_ = '<path d="M5 2h10l4 4v16H5Z" fill="#F4F4EF" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/><path d="M8 11h8M8 15h8M8 19h5" stroke="#101316" stroke-width="1.4"/>'
        crate = '<rect x="3" y="7" width="18" height="13" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><path d="M3 11h18M12 7v4" stroke="#101316" stroke-width="1.6"/><path d="M8 3.5l4 3.5 4-3.5" fill="none" stroke="#101316" stroke-width="1.8"/>'
        nosign = '<circle cx="12" cy="12" r="8.2" fill="none" stroke="#fff" stroke-width="3"/><path d="M6.4 6.4l11.2 11.2" stroke="#fff" stroke-width="3"/>'

        def ico(is_dir, cls="ico"):
            return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{folder if is_dir else file_}</svg>'

        def hats(fb, mb, why=""):
            a = "".join(crewman(r) for r in fb)
            b = "".join(crewman(r) for r in mb) if mb else f'<span class="rpx">Not written{": " + esc(why[0].lower() + why[1:]) if why else ""}</span>'
            return a if a == b else f'<span class="c-fb">{a}</span><span class="c-mb">{b}</span>'

        def is_file(x):
            return bool(re.search(r"\.[a-z]{2,4}\b|/$|^[A-Z-]+-<|^-[A-Z]", x))

        def names(text):
            """A row's name as the tree has it: each file on its own line, a note in brackets kept small."""
            note = ""
            m = re.search(r"\s*\((.*)\)\s*$", text)
            if m and ", " in text[:m.start()] or m and text[:m.start()].endswith("/"):
                text, note = text[:m.start()], m.group(1)
            parts = [p.strip() for p in text.split(", ")]
            out = "".join((f'<code>{esc(p).replace("/", "/<wbr>")}</code>' if is_file(p.split(" and ")[0]) else f"<span>{esc(p)}</span>") for p in parts)
            return out + (f"<small>{esc(note)}</small>" if note else "")

        def step_chip(k):
            return f'<button type="button" class="rps" data-step="{k:02d}" title="Step {k:02d}: {esc(steps[k - 1])}"><span class="vh">Step </span>{k:02d}</button>'

        def phases(n):
            ph = set()
            if n["who"] in ("install", "you, at setup") or "/f-setup" in n["who"] or installed(n):
                ph.add("setup")
            for k in at.get(n["id"], []):
                ph.add("head" if k <= once else "job")
            if "/f-commission" in n["who"]:  # written once per commission (skills/f-commission)
                ph.add("head")
            if n["who"] and not ph:  # a skill of the planning stage, or of every job
                ph.add("head" if re.search(r"/f-(sketch|blueprint|plancheck|schedule)", n["who"]) else "job")
            return ph
        ph_of = {}
        for n in nodes:
            ph_of[n["id"]] = phases(n) or (ph_of[n["parent"]] if n["parent"] is not None else set())
        counts = {"all": 0, "setup": 0, "head": 0, "job": 0}

        def tally(ph):
            counts["all"] += 1
            for p in ph:
                counts[p] += 1
            return " ".join(f"ph-{p}" for p in sorted(ph))

        def writers(n):
            w, out = n["who"], []
            if w == "install" or (installed(n) and w != "you, at setup"):
                empty = n["path"] in IM["dirs"]
                out.append(f'<span class="rpi" title="{"The install creates this folder, empty" if empty else "Copied by the install, only where the repo has none"}">'
                           f'<svg viewBox="0 0 24 24" aria-hidden="true">{crate}</svg>Install{"<i>empty folder</i>" if empty else ""}</span>')
            if w == "you, at setup":  # SETUP.md section 1: /f-setup writes both from what the repo has, asking only what it can't find
                out.append(f'<a class="rpk" href="{self.href("f-setup", "")}">/f-setup</a>{crewman("you")}')
            for part in [x.strip() for x in re.split(r",\s*(?=/|checked)", w) if x.strip()]:
                m = re.match(r"(checked by )?/(f-[\w-]+|[\w-]+)$", part)
                if m and m.group(2) in self.built:
                    out.append(f'<a class="rpk" href="{self.href(m.group(2), "")}">{esc(("checked by " if m.group(1) else "") + "/" + m.group(2))}</a>')
            i = n["id"]
            if i in who_fb:
                out.append(hats(who_fb[i], who_mb[i], mb_why.get(i, "")))
            elif re.search(r"/f-(sketch|blueprint|schedule)", w):
                out.append(crewman("foreman"))
            elif re.search(r"/f-(signoff|card|board)", w):
                out.append(hats(["foreman"], ["master"]))
            return "".join(out)

        def when(n):
            ph = ph_of[n["id"]]
            ks = at.get(n["id"], [])
            out = ('<span class="rpsu">Setup</span>' if "setup" in ph else "") + "".join(step_chip(k) for k in ks)
            if not out and "/f-commission" in n["who"]:
                return '<span class="rpwn">Once per commission</span>'
            if not out and n["who"] and not n["who"].startswith("/"):
                out = f'<span class="rpwn">{esc(cap(n["who"]))}</span>'
            return out or ('<span class="rpwn">' + ("Every job" if "job" in ph else "Once per head") + "</span>" if ph else "")

        def row(n, d):
            i = n["id"]
            cls = tally(ph_of[i]) + (" fbo" if mb_none.get(i) else "")
            out = [f'<li class="rpr d{d} {cls}" id="r{i}" tabindex="-1" style="--d:{d}"><div class="rpn">{ico(n["dir"])}<span class="rpnm">{names(n["name"])}</span></div>'
                   f'<div class="rpd">{inline(cap(n["desc"].removesuffix(" end of each job with a next job"))) if n["desc"] else esc(holds[i])}</div><div class="rpw">{writers(n)}</div><div class="rpq">{when(n)}</div></li>']
            for c in kids[i]:
                out += row(by_id[c], d + 1)
            return out
        cols = '<div class="rpcols" aria-hidden="true"><span>Path</span><span>Holds</span><span>Written by</span><span>When</span></div>'

        def block(key, hint, body="", extra_cls="", ph=None):
            n = next(x for x in nodes if x["depth"] == 1 and x["name"].startswith(key))
            rows = "".join(r for c in kids[n["id"]] for r in row(by_id[c], 0))
            cls = ""
            if not rows and not body:  # a place with no rows of its own counts as one
                cls = " " + tally(ph or {"setup", "head", "job"})
            sub = inline(cap(n["desc"])) if n["desc"] and not kids[n["id"]] and not body else hint
            meta = "".join(step_chip(k) for k in at.get(n["id"], []))
            return (f'<section class="rpb{cls}{extra_cls}" id="r{n["id"]}" tabindex="-1"><header class="rpbh">{ico(n["dir"] or bool(body), "rpbi")}<div><h5>{esc(n["name"]) if not body else "Deep Agents add-on"}</h5>'
                    f'<p>{sub}</p></div>' + (f'<span class="rpq">{meta}</span>' if meta else "") + '</header>'
                    + (cols + f'<ul class="rpl">{rows}{body}</ul>' if rows or body else "") + '</section>')

        # the Deep Agents add-on, part by part, from its own README's table
        deep_md = (ROOT / "addons" / "deep-agents" / "README.md").read_text(encoding="utf-8")
        deep = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in deep_md.splitlines() if ln.startswith("| `")]
        if [re.sub(r"`", "", p[0]) for p in deep] != list(REPO_DEEP):
            raise SystemExit("build_site: addons/deep-agents/README.md's parts changed: re-check REPO_DEEP")
        deep_rows = ""
        for part, to, _what in deep:
            pk = part.strip("`")
            path = re.sub(r"\s*\(.*\)$", "", to).strip("`") if "`" in to else "src/agent/, tests/ …"
            cond = "only if the repo has none" if "only if" in to else "only for a new agent project" if pk == "starter/" else ""
            deep_rows += (f'<li class="rpr d0 {tally({"setup"})}{" rpprod" if pk == "starter/" else ""}" style="--d:0"><div class="rpn">{ico(path.endswith("/") or pk == "starter/")}<span class="rpnm"><code>{esc(path)}</code>'
                          + (f"<small>{cond}</small>" if cond else "") + f'</span></div><div class="rpd">{esc(REPO_DEEP[pk])}</div>'
                          f'<div class="rpw"><a class="rpk" href="{self.href("f-setup", "")}">/f-setup</a><span class="rpwn">on your yes</span></div><div class="rpq"><span class="rpsu">Setup</span></div></li>')

        also = ""
        for path, what, by, st, src, _needle in REPO_ALSO:
            ph = {"setup"} if st == "setup" else {"head" if steps.index(st) < once else "job"}
            chip = '<span class="rpsu">Setup</span>' if st == "setup" else step_chip(steps.index(st) + 1)
            also += (f'<li class="rpr d0 {tally(ph)}" style="--d:0"><div class="rpn">{ico(path.endswith("/"))}<span class="rpnm"><code>{esc(path)}</code></span></div>'
                     f'<div class="rpd">{esc(what)}</div><div class="rpw"><span class="rpwn">{esc(cap(by))}</span></div><div class="rpq">{chip}</div></li>')

        def zone(chip, line, cls=""):
            return f'<div class="rvz{cls}"><div class="rvh"><b>{chip}</b><h4>{line}</h4></div>'

        n_sk = len({d.split("/")[2] for d in IM["dests"] if d.startswith(".claude/skills/")})
        n_ag = len({d.split("/")[2] for d in IM["dests"] if d.startswith(".claude/agents/")})
        tree = (zone("At setup", f"The tools: {n_sk} skills and {n_ag} agents, copied in once.")
                + f'<div class="rpg2">{block(".claude/", "The skills and agents the method runs on.")}{block("scripts/", "The outside review&rsquo;s dispatcher, and the voice add-on.")}</div></div>'
                + zone("The records", "foreman/ holds the plan, the board, the jobs and the Logbook.")
                + block("foreman/", "Everything the method owns. The install makes the folders; the steps fill them.") + '</div>'
                + zone("Every job", "The day folder: one job&rsquo;s paperwork, in the order it is written.")
                + block("work-sessions/", "One folder per working day. A job that runs over two days has files in both.") + '</div>'
                + zone("On the side", "Working files kept out of git, and one optional add-on.")
                + f'<div class="rpg2">{block("scratch/", "")}{block(".claude/skills/deep/", "Only on your yes, for a product that is an AI agent on LangChain, LangGraph or Deep Agents.", deep_rows)}</div></div>'
                + zone("Under a commission", "Its hooks, for the tool it runs in. The Claude Code ones are in .claude/ above.")
                + f'<div class="rpg2">{block(".codex/hooks.json", "", ph={"head"})}{block(".agents/hooks.json", "", ph={"head"})}</div></div>'
                + zone("Also", "Named by the method, and written only when the line says.")
                + f'<section class="rpb">{cols}<ul class="rpl">{also}</ul></section></div>')
        if counts["all"] != len([n for n in nodes if n["depth"] > 1]) + 3 + len(deep) + len(REPO_ALSO):  # scratch/ and the two hook files are rows of their own
            raise SystemExit("build_site: Your repo's row count does not add up to the tree, the add-on's parts and the extra files")

        legend = "".join(f"<li>{crewman(r)}</li>" for r in CREW_NAME)
        crew_opt = ('<div class="ropt">' + crew_switch("Crew", "crew", [("fb", "Foreman + builder"), ("mb", "Master builder")])
                    + '<p class="c-fb">The foreman writes the plan, the work orders and the reviews. The builder writes the job file, its reports and the test outputs.</p>'
                    '<p class="c-mb">One session plans and builds, so there are no work orders. Every other record is still written.</p></div>')
        show_opt = ('<div class="ropt rshow">' + crew_switch("Show", "show", [("all", f'Everything <i>{counts["all"]}</i>'), ("setup", f'At setup <i>{counts["setup"]}</i>'),
                                                                              ("head", f'Once per head <i>{counts["head"]}</i>'), ("job", f'Every job <i>{counts["job"]}</i>')])
                    + f'<p class="s-all">{counts["all"]} rows: every folder, file and set of files, with who writes it and at which step.</p>'
                    f'<p class="s-setup">Copied or made once, by <code>/f-setup</code>. It never overwrites a file you have, and commits nothing on its own.</p>'
                    f'<p class="s-head">Written while a head is planned: steps 01 to {once:02d}. No code yet.</p>'
                    f'<p class="s-job">Written by every job: steps {once + 1:02d} to {len(steps):02d}, one ticket at a time.</p></div>')
        folders_pane = ('<section class="spage ovw rv rpv" id="folders-map">'
                        f'<div class="rset">{crew_opt}{show_opt}</div>'
                        f'<div class="rvkey"><b>Key</b><ul class="rvhats">{legend}</ul><ul class="ykey rpkey">'
                        f'<li><span class="rpi"><svg viewBox="0 0 24 24" aria-hidden="true">{crate}</svg>Install</span>copied by the install, only where missing</li>'
                        '<li><span class="rps as">05</span>the Order of works step that writes it: press for the step</li></ul></div>'
                        + tree + '</section>')

        # Follow a job: the 11 steps, with the Order of works' own names, icons and yes marks
        main_skill = {s: ids for s, _w, _y, ids in FRONT["route_once"] + FRONT["route_loop"]}

        def step_yes(st):
            kinds = [ROUTE_YES[x][0] for x in ORDER_MAP[st] if x in ROUTE_YES] + [k for k, _w, _l in ROUTE_YES_MORE.get(st, [])]
            if not kinds:
                return '<div class="rvy none"><span>No yes needed</span></div>'
            return ('<div class="rvy">' + (yes_mark("goal") if "goal" in kinds or "carried" in kinds else "") + (yes_mark("word") if "word" in kinds else "") + "</div>")

        def where(key):
            """The folder a step's file lands in: the row itself when it is a folder, else the folder it sits in."""
            ns = [find(k) for k in ([key] if isinstance(key, str) else key)]
            if any(n["parent"] is not None and by_id[n["parent"]]["name"].startswith("work-sessions/") for n in ns):
                return "the day folder"
            ps = [n["path"] if n["dir"] else (by_id[n["parent"]]["path"] if n["parent"] is not None else "") for n in ns]
            common = ps[0]
            for x in ps[1:]:
                while not x.startswith(common):
                    common = common[:common.rstrip("/").rfind("/") + 1]
            return common or "the repo root"

        def step_row(k):
            st = steps[k - 1]
            line, files = REPO_JOB[st]
            lis = ""
            for key, lab, what, fb, mb in files:
                n = find(key if isinstance(key, str) else key[0])
                mbw = MB_SKIP.get(REPO_MB_WHY.get(key if isinstance(key, str) else "", ""), "")
                lis += (f'<li class="rjf{" fbo" if mb is None else ""}"><div class="rjn"><button type="button" data-row="r{n["id"]}">{names(lab)}</button>'
                        f'<small>{esc(where(key))}</small></div><p>{esc(what)}</p><div class="rpw">{hats(fb, fb if mb == "same" else mb, mbw)}</div></li>')
            sk = "".join(f'<a class="rpk" href="{self.href(s, "")}">/{s}</a>' for s in main_skill[st] if s in self.built)
            return (f'<li class="rjr{"" if files else " rjnone"}" id="s{k:02d}" tabindex="-1"><span class="rvmk" aria-hidden="true"></span>'
                    f'<div class="rvct"><svg viewBox="0 0 24 24" aria-hidden="true">{STEP_ICONS[icons[k - 1]]}</svg><span class="rvno">{k:02d}</span></div>'
                    f'<div class="rjt"><h5><a href="route.html#{slug(st)}">{esc(st)}</a></h5>{step_yes(st)}'
                    + (f'<div class="rjsk">{sk}</div>' if sk else "") + '</div>'
                    + '<div class="rjb">' + (f'<ul class="rjfs">{lis}</ul>' if lis else "") + (f'<p class="rjl">{esc(line)}</p>' if line else "") + '</div></li>')
        n_files = sum(len(v[1]) for v in REPO_JOB.values())
        follow_pane = ('<section class="spage ovw rv rpv" id="follow-map">'
                       f'<div class="rset">{crew_opt}<div class="ropt">' + crew_switch("Your yes", "yes", [("up", "Up front"), ("lv", "Live")]) + YES_SWITCH_HTML + '</div></div>'
                       f'<div class="rvkey"><b>Key</b><ul class="rvhats">{legend}</ul><ul class="ykey">{YES_KEY}</ul></div>'
                       + zone("Once per head", "The plan lands in foreman/. No code yet.")
                       + '<div class="rjcols" aria-hidden="true"><span>Step</span><div><span>Lands in your repo</span><span>What it is</span><span>Written by</span></div></div>'
                       + f'<ol class="rvl rjl0">{"".join(step_row(k) for k in range(1, once + 1))}</ol>'
                       '<p class="rvnote">The crew switch changes nothing here: the planning is the same with either crew.</p></div>'
                       + zone("For every ticket", "One job&rsquo;s paperwork, in the order it is written.")
                       + '<div class="rjcols" aria-hidden="true"><span>Step</span><div><span>Lands in your repo</span><span>What it is</span><span>Written by</span></div></div>'
                       + f'<ol class="rvl rjl0">{"".join(step_row(k) for k in range(once + 1, len(steps) + 1))}</ol>'
                       f'<p class="rjnext"><span aria-hidden="true">&#8617;</span>Next ticket: a fresh session, started from <button type="button" data-row="r{find("foreman/handovers/")["id"]}">the handover and the opener</button>, at step {once + 1:02d}</p></div>'
                       + zone("When every job is done", "The board tops out, and the last job writes a report instead of an opener.")
                       + f'<ul class="rjtop"><li><button type="button" data-row="r{find("the dev report")["id"]}"><code>TOPPING-OUT-REPORT.md</code></button><span>What the board built, and what is carried over. In the day folder.</span></li>'
                       f'<li><button type="button" data-row="r{find("the dev report")["id"]}"><code>NEXT-HEADS.md</code></button><span>Three to five candidate next heads, and whether the audit is due. You pick one, whenever you are ready.</span></li>'
                       f'<li><button type="button" data-row="r{find("foreman/projects/<slug>/BOARD.json")["id"]}"><code>BOARD.json</code></button><span>The board, frozen as the project&rsquo;s record.</span></li></ul>'
                       '<p class="rvnote">Every step in full, with its smaller steps: <a href="route.html">Order of works &rarr;</a></p></div></section>')

        # Not in here
        for needle in ("Single-repo mode is supported", "No product code, ever."):
            if needle not in (ROOT / "SETUP.md").read_text(encoding="utf-8"):
                raise SystemExit(f"build_site: SETUP.md section 2 no longer says {needle!r}: re-check Your repo's one repo or two")
        signs = "".join(f'<li><span class="rnsg"><svg viewBox="0 0 24 24" aria-hidden="true">{nosign}</svg></span><div><h5>{esc(t)}</h5><p>{esc(x)}</p><small>{esc(src)}</small></div></li>'
                        for t, x, src, _n in REPO_NEVER)
        recs = '<code>.claude/</code><code>scripts/</code><code>foreman/</code><code>work-sessions/</code>'
        never_pane = ('<section class="spage ovw rv rpv" id="never-map">'
                      + zone("Never", f"{len(REPO_NEVER)} things no step of the method writes.", " rnz0")
                      + f'<ul class="rnsigns">{signs}</ul>'
                      '<p class="rvnote">One exception, and only on your yes: the Deep Agents add-on&rsquo;s starter is a running agent skeleton, so it is product code. '
                      'It is copied once into a new project, never over a file you have, and no upgrade touches it.</p></div>'
                      + zone("One repo or two", "The records sit beside your code, or in a repo of their own.")
                      + '<div class="rnrepos"><article><h5>One repo</h5><div class="rnbox"><b>your-repo/</b><div class="rnprod">your product code</div>'
                      f'<div class="rnrec">{recs}</div></div><p>The line is drawn by path. A work order&rsquo;s commits touch only product paths, and the records are committed separately, never in a product commit.</p></article>'
                      '<article><h5>Two repos</h5><div class="rnpair"><div class="rnbox"><b>product repo</b><div class="rnprod">your product code</div></div>'
                      f'<div class="rnbox"><b>records repo</b><div class="rnrec">{recs}</div></div></div>'
                      '<p>The records repo never holds product code. The product repo holds nothing else, and is built in worktrees cut from main.</p></article></div>'
                      '<p class="rvnote">The repo profile says which one a repo uses.</p></div>'
                      + zone("Left in the package", "What the install does not copy into your repo.")
                      + f'<ul class="rnleft">{"".join(f"<li>{esc(w)}</li>" for _p, w in REPO_LEFT)}</ul>'
                      f'<p class="rvnote">It copies {len(IM["dests"])} files: the skills, the agents, {len([d for d in IM["dests"] if d.startswith("scripts/")])} scripts, the method and its templates, and an empty Logbook where the repo has none.</p></div></section>')

        def pane(key, title, inner, first):
            return (f'<div class="pane full" data-role="{key}" role="tabpanel" aria-label="{title}"{"" if first else " hidden"}><div class="reader">{inner}</div></div>')

        def tabb(key, title, sub, svg, first, cls):
            return (f'<button type="button" class="tab {cls}" role="tab" id="{key}" data-rtab="{key}" aria-selected="{"true" if first else "false"}">'
                    f'<svg class="si" viewBox="0 0 24 24" aria-hidden="true">{svg}</svg><span><b>{title}</b><span>{sub}</span></span></button>')

        hat = STEP_ICONS["hat"]
        no_ic = '<rect x="1" y="1" width="22" height="22" fill="#C42B1C"/>' + nosign.replace("8.2", "6.6").replace("M6.4 6.4l11.2 11.2", "M7.4 7.4l9.2 9.2")
        body = ('<main id="roles" class="rp" data-desk data-crew="fb" data-yes="up" data-show="all"><div class="wrap"><header class="rhead2">'
                f'<span class="eyebrow">Sheet {sheet_no("repo.html")} · Your repo</span><h1>Your repo</h1>'
                '<p class="lede">Every folder and file Topping Out adds to your repo, who writes each one, and at which step of a job.</p>'
                f'<p class="never"><i aria-hidden="true"></i><b>Not in here</b><span>Your product code. It is built in its own copy and reaches <code>main</code> only by pull request.</span>'
                '<button type="button" data-rtab="never">What stays out &rarr;</button></p></header>'
                f'<div class="tabs" role="tablist" aria-label="Views">{tabb("folders", "Folders", str(counts["all"]) + " rows, who writes each", folder, True, "f")}'
                f'{tabb("follow", "Follow a job", f"{len(steps)} steps, {n_files} files", hat, False, "b")}'
                f'{tabb("never", "Not in here", "What stays out", no_ic, False, "y")}</div>'
                f'<div class="desk">{pane("folders", "Folders", folders_pane, True)}{pane("follow", "Follow a job", follow_pane, False)}{pane("never", "Not in here", never_pane, False)}</div>'
                '</div></main>' + self.foot() + ROLES_JS + CREWS_JS + REPO_JS)
        return self.page("Your repo · Topping Out", "Every folder and file Topping Out adds to your repo, who writes each one and at which step of a job, and what stays out: your product code.",
                         ROLES_CSS + OVERVIEW_CSS + ROUTE_CSS + CREWS_CSS + REPO_SHEET_CSS, "repo.html", body,
                         subs=[("#folders", "Folders"), ("#follow", "Follow a job"), ("#never", "Not in here")])

    def requirements(self) -> str:
        """The requirements in the home page's own terms. First the kit check: the Try it rack's three bays (needed to start,
        add after setup, for unattended runs) as a checklist, and a pass that counts what you have, names what is missing and
        hands over the one paste. Then every tool on a schedule, rows A to F as in the home page's My setup, each tool keyed
        the same four ways with what it does here. Without JavaScript the checklist still ticks and the page reads as a list."""
        F = FRONT
        by = {r[2]: r for r in F["req_core"] + F["req_opt"]}
        mark = brand_mark
        kinds = {"need": "Needed to start", "later": "Add after setup", "night": "For unattended runs", "mine": "Mine, yours can differ"}
        tick = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8.5l3.6 3.6 7.4-8"/></svg>'

        # the kit check: the home rack's bays and names (kit_rack), each one a checkbox; the key ties it to its row below
        bays = [("need", "Needed to start", "/f-setup checks each",
                 [("claude", "claude", "#D97757", "Claude Code"), ("git", "git", "#F03C2E", "git"), ("node", "nodedotjs", "#5FA04E", "Node 18+"),
                  ("python", "python", "#3776AB", "Python 3.9+"), ("bash", "gnubash", "#4EAA25", "Bash")]),
                ("later", "Add after setup", "the full checks",
                 [("codex", "openai", "", "A second model family, e.g. Codex"), ("greptile", "img:greptile", "", "Greptile"),
                  ("openrouter", "img:openrouter", "", "OpenRouter key")]),
                ("night", "For unattended runs", "and night shifts", [("orca", "img:orca", "", "Orca")])]
        short = {"codex": "a second model family", "openrouter": "an OpenRouter key"}
        bay_html = "".join(
            f'<fieldset class="kc-bay {k}"><legend><b>{t}</b><small>{sub}</small></legend><ul>'
            + "".join(f'<li><label class="kc-i"><input type="checkbox" value="{key}" data-bay="{k}" data-name="{esc(short.get(key, n))}">'
                      f'<span class="bx" aria-hidden="true">{tick}</span>{mark(m, c)}<span>{esc(n)}</span><i class="ring" aria-hidden="true"></i></label></li>'
                      for key, m, c, n in items)
            + '</ul></fieldset>' for k, t, sub, items in bays)
        n_need = len(bays[0][3])
        meters = "".join(f'<li class="kc-m" data-bay="{k}">{t}<b>0 / {len(items)}</b></li>' for k, t, _s, items in bays[1:])
        check = ('<section class="kc" id="check" aria-labelledby="kc-t"><div class="kc-h"><span class="al">Site induction</span><h2 id="kc-t">Kit check</h2>'
                 '<p>Tick what you already have.</p></div>'
                 f'<div class="kc-b"><div class="kc-bays">{bay_html}'
                 '<p class="kc-note">The same three bays as the kit rack on the home page. <code>/f-setup</code> stops only if the folder isn&rsquo;t a git repo, or git, Node, Python or Bash is missing. '
                 'It warns about Pi, Orca, Greptile and the OpenRouter key, and still finishes.</p></div>'
                 '<div class="kc-res"><div class="kc-ph"><span>Your pass</span></div><div class="kc-pb">'
                 f'<div class="kc-dyn"><div class="kc-k">Needed to start</div><div class="kc-count"><b class="kc-n">0</b><i> / {n_need}</i></div>'
                 '<div class="kc-bar" aria-hidden="true"><i></i></div></div>'
                 '<div class="kc-dyn" role="status"><p class="kc-msg">Tick what you already have. Five tools get a first job started.</p><ul class="kc-miss" hidden></ul></div>'
                 f'<p class="kc-nojs">Five tools get a first job started: the first bay. The other two bays can wait until after setup.</p>'
                 f'<ul class="kc-ms kc-dyn" aria-label="The other two bays">{meters}</ul>'
                 f'<div class="kc-pf"><span>Sheet {sheet_no("requirements.html")} &middot; Topping Out</span><button type="button" class="kc-reset kc-dyn">Start again</button></div>'
                 '<div class="kc-stamp" aria-hidden="true">Cleared<br>to start</div></div></div></div>'
                 '<div class="kc-go"><div><h3 class="kc-goh"><b aria-hidden="true">&rarr;</b><span>Then, one paste</span></h3>'
                 '<p class="kc-got">It installs what&rsquo;s missing, profiles your repo and asks only what it can&rsquo;t find. It never overwrites or commits.</p></div>'
                 + try_plate("Paste into your coding agent, in your repo", NEW_HERE_SETUP, "go") + '</div></section>')

        # the schedule. A tool: (name in FRONT, kind, the checklist key it answers to, its label, what it does here: HTML).
        # Facts: SETUP.md sections 4, 8b, 8c, 8d and 9, skills/f-setup/SKILL.md ("Prerequisites", "Required tools"), README "What you need"
        cloud = '<a href="cloud.html">Cloud setup</a>'
        rows = [
            ("ground", "Platform", "Where I run it, every day.", [
                ("Windows 11", "mine", "", "", "<p>Built and run here, every day, with Claude Code as the foreman, on real repos since September 2026.</p>"),
                ("Git Bash", "need", "bash", "", "<p>Work orders run in Bash, and most commands with them. On Windows that means Git Bash.</p>"),
                ("PowerShell", "mine", "", "", '<p>For the calls Git Bash rewrites. See the <a href="#windows">Windows notes</a>.</p>'),
                ("Linux server", "night", "", "", "<p>An Ubuntu 24.04 server of your own, driven through Orca: jobs and night shifts run while your computer sleeps. "
                                                  f"About 4 cores, 8 GB of RAM and 50 GB of disk. See {cloud}.</p>")]),
            ("crew", "Foreman", "Plans, inspects and signs off.", [
                ("Claude Code", "need", "claude", "", "<p>The foreman or master builder: plans, inspects, signs off. Also a plan-check seat (Opus) when another family wrote the plan.</p>"
                 '<p class="alt"><b>Or Antigravity (agy)</b> on a Gemini model, as foreman or master builder. Claude Code is still needed: it grades the site walk and '
                 "inspects a Gemini model&rsquo;s work (codex when Claude is unavailable). Supported, its first full job still to run.</p>"),
                ("Orca", "night", "orca", "", "<p>Foreman and builder side by side: the foreman sends each work order to the builder in the pane beside it. "
                                              "Autonomous runs, the night shift and the cloud setup run through it.</p>"
                                              "<p>Without Orca a job still runs with you there: you carry each one-line pointer to the builder by hand.</p>")]),
            ("builders", "Builders", "My picks, not requirements. <b>Any model can build.</b>", None),
            ("site", "Checks", "Someone else reviews every job.", [
                ("Codex", "later", "codex", "", "<p>The second model family. The codex CLI, signed in with your ChatGPT subscription, runs the independent review "
                                                "(another model family reads each job cold) and the plan check&rsquo;s sol seat (GPT-6.2 Sol), at no per-call cost.</p>"
                                                "<p>The method asks for this review on every job. Any second family works, and carrying the brief into its session by hand works too.</p>"),
                ("Greptile", "later", "greptile", "", "<p>The Greptile app, installed on your repo, reviews every PR before you merge: up to three rounds, each finding checked and fixed.</p>"),
                ("OpenRouter", "later", "openrouter", "", "<p>Readers from other model families for the plan check and the councils, and voice. "
                                                          "Paid calls only within the cap you set; tests always run with paid keys stripped.</p>"),
                ("Pi", "later", "", "optional", "<p>Runs the plan check&rsquo;s OpenRouter readers and agent-council, and is the default builder harness. "
                                                "Not needed to build: Claude Code or Antigravity (agy) can build instead, in the same pane.</p>"),
                ("Antigravity", "later", "", "optional", "<p>The agy CLI, signed in with your Antigravity subscription. It adds:</p>"
                 "<ul><li>a builder option (Gemini Hydrogen);</li><li>the foreman or master builder on a Gemini model;</li>"
                 "<li>the plan check&rsquo;s Gemini seat (<code>gemini-hydrogen-agy</code>) at no per-call cost, on by default in unattended runs.</li></ul>"
                 "<p>Without agy that seat runs on OpenRouter. With it, a Gemini seat picked on OpenRouter runs on agy when agy can serve it, so your subscription pays first.</p>")]),
            ("paper", "Plumbing", "Records, merge, installer, board.", [
                ("Git", "need", "git", "", "<p>Every job, plan and lesson is a file.</p>"),
                ("GitHub and gh", "later", "", "", "<p>Work reaches <code>main</code> only by pull request.</p>"),
                ("Node", "need", "node", "", "<p>Runs the installer and the checks. 18 or later; I run 22.</p>"),
                ("Python 3", "need", "python", "", "<p>Draws the project board. 3.9 or later; I run 3.12. The Deep Agents add-on needs 3.11.</p>")]),
            ("extra", "Optional", "Not needed to start. Each one adds something.", [
                ("Tailscale", "night", "", "", f"<p>A free account. Your computer reaches the Linux server over it, and the server stays off the public internet. See {cloud}.</p>"),
                ("Topping Out Gaffer", "later", "", "optional", "<p>In this repo only, not installed into yours: ask your live sessions how they&rsquo;re doing, hear stop alerts, reply by voice. "
                                                               "A voice message is never your word for a gated act. Needs an OpenRouter key.</p>"),
                ("Superintendent bot", "night", "", "optional", "<p>In this repo only, not installed into yours: a commission as an Orca bot. You type <code>go</code> to the plan it shows you, "
                                                                "and it goes on by itself when it stops. "
                                                                'See <a href="superintendent.html#bot">The Superintendent</a>.</p>'),
                ("Burst", "later", "", "optional", "<p>For a pytest suite that still takes over 5 minutes with your own machine&rsquo;s workers on. It runs the suite on many rented machines at once and gives back one answer. "
                                                   "On one project&rsquo;s job, 9,672 tests went from 9 min 23 s to 1 min 33 s on 25 machines.</p>"
                                                   "<p><b>Your code is uploaded to Daytona,</b> so it stays off until you have seen the file list and said yes. It needs your own account and key there. "
                                                   "That run cost about $0.16 in machine time, and 25 machines need the account&rsquo;s second tier: a linked card and a $25 top-up (prices of 2026-12-15). "
                                                   'See <a href="burst.html">Burst</a>: where each run goes, what it uploads, and how to turn it on.</p>')])]
        named = sorted(n for _i, _t, _n, tools in rows for n, *_ in (tools or []))
        assert named == sorted(by), "build_site: every requirement sits on the schedule once"

        def tool(name, kind, key, tag, why):
            m, colour, _n, role, _w = by[name]
            attr = f' id="k-{key}" data-k="{key}"' if key else ""
            return (f'<li class="rt {kind}"{attr}><div class="chip">{mark(m, colour)}<b>{esc(name)}</b><span>{esc(role)}</span>'
                    f'<i class="rt-have" aria-hidden="true">{tick}</i></div>'
                    f'<div class="rt-d"><p class="rt-k">{kinds[kind]}{f"<em>&middot; {tag}</em>" if tag else ""}</p>{why}</div></li>')

        def harness(who):  # as on the home page: "OpenAI, in Pi" -> "in Pi"; "Z.ai, on subscription" -> "Z.ai subscription"
            vendor, how = who.split(", ", 1)
            return how if how.startswith("in ") else f"{vendor} {how.split(' ', 1)[1]}"
        picks = "".join(f'<li class="chip mine">{mark(m, c)}<b>{esc(n)}</b><span>{esc(harness(who))}</span><i class="sr">{kinds["mine"]}</i></li>'
                        for m, c, n, who, _w in F["req_builders"])
        picks += f'<li class="chip any">{mark(None, "")}<b>Another builder</b><span>your pick</span></li>'
        hns = "".join(f'<li>{mark(by[n][0], by[n][1])}<b>{label}</b><small>{sub}</small><p>{text}</p></li>' for n, label, sub, text in (
            ("Claude Code", "Claude Code", "any Claude model", "Uses your Claude plan, the same limit as the foreman."),
            ("Pi", "Pi", "the default, optional", "Two of my builders run in it. Skip it and build in one of the other two."),
            ("Antigravity", "Antigravity (agy)", "any model agy lists", "Uses the Google plan agy is signed in with.")))
        builders = ('<div class="bld"><p><b>A builder is any coding agent that can read a file, run a shell and write a report.</b> '
                    'It only builds what the foreman settled, so pick the model for the job: frontier for the hard ones, fast or cheap for the rest.</p>'
                    f'<h4>Where it runs <small>Pick one</small></h4><ul class="hns">{hns}</ul>'
                    f'<h4>What I build with <small class="q">mine, yours can differ</small></h4><ul class="picks">{picks}</ul></div>')
        sched = []
        for k, (rid, title, note, tools) in enumerate(rows):
            cell = builders if tools is None else '<ul class="rts">' + "".join(tool(*t) for t in tools) + "</ul>"
            cnt = "any model" if tools is None else f'{len(tools)} tools'
            sched.append(f'<section class="sch-row" id="{rid}" aria-labelledby="sch-{rid}"><div class="sch-l"><span aria-hidden="true">{"ABCDEF"[k]}</span>'
                         f'<h3 id="sch-{rid}">{title}</h3><p>{note}</p><div class="cnt">{cnt}</div></div><div class="sch-c">{cell}</div></section>')
        key = "".join(f'<li class="{k}">{v}</li>' for k, v in kinds.items())
        schedule = ('<div class="sch"><div class="sch-h"><h2>Every tool, in detail <small>Inspected, in use</small></h2>'
                    f'<ul class="sch-key" aria-label="Key">{key}</ul></div>{"".join(sched)}</div>')

        repo = INSTALL["repo"]
        foot = ('<div class="rfoot"><section class="runs" id="runs"><h2>Runs on</h2>'
                f'<ul class="os"><li>{mark("windows", "#0078D4")}Windows 11</li><li>{mark("server", "#E95420")}Linux, Ubuntu 24.04</li></ul>'
                '<p><b>Windows 11, with Claude Code as the foreman,</b> on real repos since September 2026: Git Bash for work orders, Node 22, Python 3.12.</p>'
                '<p>And Linux: jobs and night shifts run on an Ubuntu 24.04 server through Orca. Nothing in the core method needs Windows.</p>'
                '<p class="rcloud"><b>Cloud</b><a href="cloud.html">Run it on a server while you sleep &rarr;</a></p></section>'
                '<section class="yours"><h2>Make it yours</h2><p>It&rsquo;s all plain text. Fork it, swap any part, and it&rsquo;s your setup.</p>'
                f'<a href="https://github.com/{esc(repo)}/fork">Fork it on GitHub &#8599;</a></section></div>')

        notes = [("Line endings", "A system-wide <code>core.autocrlf=true</code> checks files out as CRLF. Byte-level tests then pass in the worktree and fail after a fresh checkout.",
                  "Pin LF in the repo: <code>* text=auto eol=lf</code> in <code>.gitattributes</code>, and <code>git config core.autocrlf false</code> there."),
                 ("Git Bash rewrites paths", "Anything that looks like a path, even <code>HEAD:src/app.py</code>.",
                  "Prefix the command with <code>MSYS_NO_PATHCONV=1</code>, or run that one git call from PowerShell."),
                 ("Headless Chrome screenshots", "A relative output path is silently written elsewhere, or not at all.",
                  "Give it an absolute output path."),
                 ("The stop watcher can be reaped", "The coding tool may kill background shells under memory pressure, and then the foreman can&rsquo;t see the builder stop.",
                  "The foreman reads the stop log itself at the start of its next turn. One job reported that <code>CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1</code> stops the reaping: a reported workaround, not a documented setting.")]
        windows = (f'<section class="wn" id="windows" aria-labelledby="wn-t"><div class="wn-h">{mark("windows", "#0078D4")}<h2 id="wn-t">Windows notes</h2><small>Windows only</small>'
                   '<p>Each of these cost a turn the first time it bit.</p></div><ol>'
                   + "".join(f'<li><span aria-hidden="true">{i}</span><b>{t}</b><p>{what}</p><p class="fix"><i>Fix</i>{fix}</p></li>' for i, (t, what, fix) in enumerate(notes, 1))
                   + '</ol></section>')

        shared = "\n".join(ln for ln in FRONT_CSS.splitlines() if ln.startswith(".tplate"))  # the home page's paste plate, as New here reads it
        body = (f'<main id="req" class="rq"><div class="wrap"><header class="rhead2"><span class="eyebrow">Sheet {sheet_no("requirements.html")} · Requirements</span>'
                f'<h1>Requirements</h1><p class="lede">{inline(F["install_lede"])}</p></header>'
                f'{check}{schedule}{foot}'
                f'<section id="addon">{addon_html(parts=True)}</section>'
                f'{windows}</div></main>' + REQ_JS + self.foot())
        return self.page("Requirements · Topping Out", "What Topping Out needs: a kit check for the five tools that start a first job, then every tool in my setup, what it does and when you need it.",
                         ROLES_CSS + shared + REQ_CSS, "requirements.html", body,
                         subs=[("#check", "Kit check"), ("#ground", "Platform"), ("#crew", "Foreman"), ("#builders", "Builders"), ("#site", "Checks"), ("#paper", "Plumbing"),
                               ("#extra", "Optional"), ("#runs", "Runs on"), ("#addon", "The add-on"), ("#windows", "Windows notes")])

    def logbook(self) -> str:
        """The Logbook, in the Order of works' language. The whole picture: one job to the next in three cards, the cutaway and
        the Logbook's numbers. The cards: the three kinds from their templates, the front matter, an example and the check.
        Their life: each moment with the step it falls in, who does it and what it writes. The tools and the files as schedules.
        Every number is read from the skill that sets it (logbook_facts)."""
        lb = ROOT / "foreman" / "logbook"
        readme = (lb / "README.md").read_text(encoding="utf-8")
        F = logbook_facts()
        steps = [s for s, *_r in FRONT["route_once"] + FRONT["route_loop"]]
        icons = list(STEP_ICONS)[:len(steps)]
        fill = {k: str(v) for k, v in F.items() if isinstance(v, int)}
        fill["LINKS"] = ", ".join(F["LINKS"][:-1]) + " or " + F["LINKS"][-1]

        def fx(s):
            for k, v in fill.items():
                s = s.replace("{" + k + "}", v)
            if re.search(r"\{[A-Z]+\}", s):
                raise SystemExit(f"build_site: the Logbook page has an unfilled number in {s!r}")
            return s

        def tx(s):
            """Page copy: numbers filled, `code` set as the rest of the site sets it."""
            return inline(fx(s))

        def chip(st):
            k = steps.index(st) + 1
            return f'<a class="rps" href="route.html#{slug(st)}" title="Step {k:02d}: {esc(st)}"><span class="vh">Step </span>{k:02d}<span class="vh">, {esc(st)}</span></a>'

        def when(sts, words=""):
            return ('<div class="rpq">' + "".join(chip(s) for s in sts) + (f'<span class="rpwn">{esc(fx(words))}</span>' if words else "") + "</div>")

        def sk(ids):
            return "".join(f'<a class="rpk" href="{self.href(s, "")}">/{s}</a>' for s in ids)
        sess = f'<span class="c-fb">{crewman("foreman")}</span><span class="c-mb">{crewman("master")}</span>'
        word = '<span class="ry ry-w"><i aria-hidden="true"></i><b>Your word</b></span>'
        who = {"s": sess, "y": sess + word, "u": crewman("you")}

        def zone(chip_, line, cls=""):
            return f'<div class="rvz{cls}"><div class="rvh"><b>{chip_}</b><h4>{line}</h4></div>'

        crate = '<rect x="3" y="7" width="18" height="13" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><path d="M3 11h18M12 7v4" stroke="#101316" stroke-width="1.6"/><path d="M8 3.5l4 3.5 4-3.5" fill="none" stroke="#101316" stroke-width="1.8"/>'
        folder = '<path d="M2 6h7l2 2h11v12H2Z" fill="#FBB401" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/>'
        file_ = '<path d="M5 2h10l4 4v16H5Z" fill="#F4F4EF" stroke="#101316" stroke-width="1.8" stroke-linejoin="round"/><path d="M8 11h8M8 15h8M8 19h5" stroke="#101316" stroke-width="1.4"/>'
        inst = f'<span class="rpi" title="Copied by the install, only where the repo has none"><svg viewBox="0 0 24 24" aria-hidden="true">{crate}</svg>Install</span>'

        def ico(is_dir, cls="ico"):
            return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{folder if is_dir else file_}</svg>'
        crew_opt = ('<div class="ropt">' + crew_switch("Crew", "crew", [("fb", "Foreman + builder"), ("mb", "Master builder")])
                    + '<p class="c-fb">The foreman loads the cards when a job starts and writes them when it closes. The builder never touches the Logbook.</p>'
                    '<p class="c-mb">One session plans and builds, and it does both: it loads the cards at the start and runs the close.</p></div>')
        word_opt = ('<div class="ropt"><div class="rsw plain"><span>Your word</span></div>'
                    f'<p>Cards are the foreman&rsquo;s records: written, checked and tidied with no input from you. Two things wait at the {word} mark: '
                    'a card you ask for with <code>/f-card</code> is shown to you first, and a card becomes a rule only when you approve it.</p></div>')
        hats3 = "".join(f"<li>{crewman(r)}</li>" for r in ("you", "foreman", "master"))
        key_step = f'<li><span class="rps as">{steps.index("Close") + 1:02d}</span>the Order of works step it falls in: press to open the step</li>'
        key_word = f'<li>{word}it waits for you</li>'
        key_inst = f'<li>{inst}copied by the install, only where missing</li>'

        def keybar(hats=True, install=False):
            return ('<div class="rvkey"><b>Key</b>' + (f'<ul class="rvhats">{hats3}</ul>' if hats else "")
                    + f'<ul class="ykey rpkey">{key_step}{key_word}{key_inst if install else ""}</ul></div>')

        # ---- the cards: the three kinds, read from their templates and METHOD.md section 14's table
        method_md = (ROOT / "METHOD.md").read_text(encoding="utf-8")
        kinds_tbl = {k: (h.strip(), ex.strip()) for k, h, ex in re.findall(r"^\| \*\*(INSIGHT|METHOD|BUILD)\*\* \| (.+?) \| (.+?) \|$", method_md, re.M)}

        def template(kind, folder_):
            text = (lb / "entries" / folder_ / f"{kind}-TEMPLATE.md").read_text(encoding="utf-8")
            fm = re.match(r"---\n(.*?)\n---", text, re.S)
            secs = re.findall(r"^## (.+?)\n\n(.+?)(?=\n\n|\Z)", text, re.S | re.M)
            if not secs or not fm:
                raise SystemExit(f"build_site: no sections or front matter in the {kind} template")
            fields = [re.match(r"#?\s*([a-z_]+):", ln).group(1) for ln in fm.group(1).splitlines()]
            return fields, [(h.strip(), " ".join(b.split())) for h, b in secs]
        kinds = [("insight", "INSIGHT", "insights", "why", "confidence", "75 for one instance, 85 for two or more, 95 when it was measured."),
                 ("method", "METHOD", "methods", "how", "success_rate", "100 when it was used once and worked, 80 when it is still untried."),
                 ("build", "BUILD", "builds", "what was built", "scope", "How long the job took: MAJOR over 8 hours, SIGNIFICANT 4 to 8, MODERATE 2 to 4, MINOR under 2.")]
        if {k[1] for k in kinds} != set(kinds_tbl) or sorted(p.name for p in (lb / "entries").iterdir() if p.is_dir()) != sorted(k[2] for k in kinds):
            raise SystemExit("build_site: the Logbook's card kinds changed (METHOD.md section 14's table, or foreman/logbook/entries/): re-check the Logbook page")
        seen_fields, ruled, specimens = [], "", ""
        for key_, name, fold, q, measure, msay in kinds:
            fields, secs = template(name, fold)
            seen_fields += [f for f in fields if f not in seen_fields]
            if measure not in fields:
                raise SystemExit(f"build_site: the {name} template no longer has {measure!r}")
            if key_ == "insight":
                ruled = next((b for h, b in secs if h.startswith("Ruled out")), "")
                secs = [(h, b) for h, b in secs if not h.startswith("Ruled out")]
                if [h for h, _ in secs] != [h for h, _ in INSIGHT_EXAMPLE]:
                    raise SystemExit("build_site: the INSIGHT template's sections changed; update INSIGHT_EXAMPLE to match")
            holds, ex = kinds_tbl[name]
            holds = re.sub(r"\s*\((why|how)\)$", "", holds)
            exq = re.search(r'"([^"]+)"', ex).group(1)
            specimens += (f'<article class="lgc k-{key_}"><header><span class="lgl" aria-hidden="true">{name[0]}</span><div><h5>{name.capitalize()}</h5><small>{q}</small></div></header>'
                          f'<p class="lgw">{esc(cap(holds))}.</p><p class="lge">&ldquo;{esc(cap(exq))}.&rdquo;</p>'
                          f'<p class="lgpath">foreman/logbook/entries/{fold}/<br>{name}_YYYYMMDD_SHORT_NAME.md</p>'
                          f'<h6>Its {len(secs)} sections</h6><ol>' + "".join(f"<li><b>{esc(h)}</b>{inline(b)}</li>" for h, b in secs) + "</ol>"
                          f'<footer><b>{measure}</b><span>{esc(msay)}</span></footer></article>')
        if set(seen_fields) | {"distilled"} != set(LG_FIELDS) or not ruled:
            raise SystemExit(f"build_site: the card templates' front matter changed: {sorted(set(seen_fields) ^ (set(LG_FIELDS) - {'distilled'}))}. Update LG_FIELDS")
        nosign = '<circle cx="12" cy="12" r="8.2" fill="none" stroke="#fff" stroke-width="3"/><path d="M6.4 6.4l11.2 11.2" stroke="#fff" stroke-width="3"/>'
        ruled_out = (f'<div class="lgro"><span class="rnsg"><svg viewBox="0 0 24 24" aria-hidden="true">{nosign}</svg></span><div>'
                     '<h5>Ruled out<small>an INSIGHT card, tagged ruled-out</small></h5>'
                     '<p><b>It records</b>A deliberate no: an option that was weighed, turned down, and could plausibly come back. It says why, with the evidence, and the one thing that would reopen it.</p>'
                     '<p><b>Why it is kept</b>A turned-down idea that isn&rsquo;t written down comes back in the next session as if it were new. '
                     'The survey of a new idea looks for these cards, and the archive never moves one out.</p></div></div>')
        frows = ""
        for f, (what, skill, st, w) in LG_FIELDS.items():
            frows += (f'<li class="rpr d0" style="--d:0"><div class="rpn"><span class="lgfn">{f}:</span></div><div class="rpd">{inline(what)}</div>'
                      f'<div class="rpw">{sk([skill]) if skill else ""}{who[w]}</div>'
                      + (when([st]) if st else '<div class="rpq"><span class="rpwn">' + ("On your word" if w == "y" else "With the card") + '</span></div>') + '</li>')
        fields_tbl = ('<section class="rpb lgf"><div class="rpcols" aria-hidden="true"><span>Field</span><span>Holds</span><span>Written by</span><span>When</span></div>'
                      f'<ul class="rpl">{frows}</ul></section>')
        example = ('<div class="lgx"><div class="xh"><b>INSIGHT</b><span>INSIGHT_20260220_REAIMED_PROBE_HIDES_GAP</span></div>'
                   '<div class="xf"><span>cluster: <b>testing</b></span><span>impact: <b>HIGH</b></span><span>confidence: <b>85</b></span><span>checked: <b>2026-12-01 holds</b></span></div>'
                   '<dl>' + "".join(f"<dt>{esc(h)}</dt><dd>{inline(b)}</dd>" for h, b in INSIGHT_EXAMPLE) + '</dl><p class="xn">An example card, written for this page</p></div>')
        add_say = ["Every section is filled in.", "The evidence is strong: a confidence or success rate of 80 or more, or a BUILD card that cites its pull request or commit.",
                   "It has a concrete example.", "It has a counter-example (INSIGHT cards only)."]
        if len(F["ADDS"]) != len(add_say) or F["BASE"] + sum(F["ADDS"]) != 100:
            raise SystemExit("build_site: /f-card's score block changed: re-check the Logbook page's check")
        check = ('<div class="lgchk"><h5>/f-card&rsquo;s check<small>Every card it makes is scored before you see it. The score catches thin cards; it is not a measurement.</small></h5><ul class="lgsc">'
                 f'<li><b>{F["BASE"]}</b><span>Every card starts here.</span></li>'
                 + "".join(f"<li><b>+{n}</b><span>{esc(s)}</span></li>" for n, s in zip(F["ADDS"], add_say))
                 + f'<li class="tot"><b>{F["PASS"]}</b><span>To pass, out of 100. Below it you see the score and what is missing, and choose: fix it, or file it anyway.</span></li></ul>'
                 f'<p class="lgword">{word}<span>You see the whole card first. <code>/f-card</code> writes nothing until you say yes.</span></p>'
                 '<p class="lgword"><span>At a close, <code>/f-signoff</code> writes the job&rsquo;s cards without asking: they are the foreman&rsquo;s records. It first looks for a twin, and adds to the old card instead of writing a second one.</span></p></div>')
        graph = re.sub(r'<div class="lgh">.*?</div>', "", LOGBOOK_GRAPH, count=1).replace("<svg ", '<div class="lgscr"><svg ', 1).replace("</svg>", "</svg></div>", 1)
        cards_pane = ('<section class="spage ovw rv rpv" id="cards-map">'
                      + zone(f"{len(kinds)} kinds", "Every card is one of three kinds, each with its own template.", " z0")
                      + f'<div class="lgcs">{specimens}</div>{ruled_out}</div>'
                      + zone("One card", "What a filled-in card looks like, and the check before it is filed.")
                      + f'<div class="lg2">{example}{check}</div></div>'
                      + zone("Front matter", f"The {len(LG_FIELDS)} lines at the top of a card, and who writes each.")
                      + f'<div class="rset">{crew_opt}{word_opt}</div>{keybar()}'
                      + fields_tbl + '</div>'
                      + zone("Links", "Cards point at each other, and the links decide which stay live.")
                      + f'<p class="lead">Each link has a type, kept in <code>logbook_links.md</code>. Past {F["LIVE"]} cards, the archive scores every card by its links and how recent it is: the best-linked and newest stay.</p>'
                      + '<ul class="lgtypes">' + "".join(f"<li>{esc(t)}</li>" for t in F["LINKS"]) + f'</ul>{graph}</div></section>')

        # ---- their life
        n_moments = sum(len(ms) for _k, _c, _l, ms in LG_LIFE)
        life, no = "", 0
        for zk, zchip, zline, moments in LG_LIFE:
            rows = ""
            for mk, icon, title, sts, words, skills, yours, text, files, note in moments:
                no += 1
                lis = ""
                for name, where, what, w in files:
                    plain = " or " in name or name.startswith("RULES.md,")
                    nm = f"<span>{esc(name)}</span>" if plain else "".join(f"<code>{esc(p.strip())}</code>" for p in name.split(", "))
                    lis += f'<li class="rjf"><div class="rjn">{nm}<small>{esc(where)}</small></div><p>{inline(what)}</p><div class="rpw">{who[w]}</div></li>'
                rows += (f'<li class="rjr{"" if files else " rjnone"}" id="life-{mk}"><span class="rvmk" aria-hidden="true"></span>'
                         f'<div class="rvct"><svg viewBox="0 0 24 24" aria-hidden="true">{LG_ICONS[icon]}</svg><span class="rvno">{no:02d}</span></div>'
                         f'<div class="rjt"><h5>{esc(title)}</h5>{when(sts, words)}<div class="rjsk">{sk(skills)}</div></div>'
                         f'<div class="rjb"><p class="lgp">{tx(text)}</p>' + (f'<ul class="rjfs">{lis}</ul>' if lis else "")
                         + (f'<p class="rjl">{tx(note)}</p>' if note else "")
                         + (f'<p class="lgword">{word}<span>{tx(yours)}</span></p>' if yours else "") + '</div></li>')
            life += (zone(zchip, esc(zline))
                     + '<div class="rjcols" aria-hidden="true"><span>Moment</span><div><span>It writes</span><span>What it is</span><span>Written by</span></div></div>'
                     + f'<ol class="rvl rjl0" start="{no - len(moments) + 1}">{rows}</ol></div>')
        if no != n_moments:
            raise SystemExit("build_site: the Logbook's moments are miscounted")
        life_pane = ('<section class="spage ovw rv rpv" id="life-map">' + f'<div class="rset">{crew_opt}{word_opt}</div>{keybar()}' + life
                     + '<div class="rvz"><p class="rvnote" style="margin-top:0">The steps are the Order of works&rsquo; own: '
                     f'<a href="route.html#{slug("Start the shift")}">{steps.index("Start the shift") + 1:02d} Start the shift</a> and '
                     f'<a href="route.html#{slug("Close")}">{steps.index("Close") + 1:02d} Close</a>. '
                     f'The number of closes between dreams is your repo profile&rsquo;s &ldquo;Logbook upkeep every&rdquo; row: {F["N"]} unless you change it.</p></div></section>')

        # ---- the tools: the memory skills the Logbook's README lists
        readme_skills = []
        for row in re.findall(r"^\| (`/f-.+?`) \| (.+?) \|$", readme, re.M):
            readme_skills += [s for s in re.findall(r"`/(f-[\w-]+)`", row[0]) if s not in readme_skills]
        order = [s for s in readme_skills if s in self.by]
        listed = [s for _g, _l, rows_ in LG_TOOLS for s, *_r in rows_]
        if sorted(listed) != sorted(order) or not order:
            raise SystemExit(f"build_site: the Logbook README's skills and LG_TOOLS disagree: {sorted(set(listed) ^ set(order))}")
        tools = ""
        for g, gline, rows_ in LG_TOOLS:
            trs = ""
            for s, injob, hand, sts, words, needs in rows_:
                n = self.by[s]
                trs += (f'<li class="rpr d0" style="--d:0"><div class="rpn"><a class="rpk" href="{self.href(s, "")}">/{s}</a>{word if needs else ""}</div>'
                        f'<div class="rpd">{inline(cap(n["blurb"]))}.</div>'
                        f'<div class="rpd a{"" if injob else " no"}"><b>In a job</b>{tx(injob) if injob else "Not part of a job."}</div>'
                        f'<div class="rpd h{"" if hand else " no"}"><b>By hand</b>{tx(hand) if hand else "A step of every job, not typed on its own."}</div>'
                        + when(sts, words) + '</li>')
            tools += (zone(g, esc(gline))
                      + '<section class="rpb lgt"><div class="rpcols" aria-hidden="true"><span>Skill</span><span>Does</span><span>In a job, by itself</span><span>Typed by hand</span><span>When</span></div>'
                      f'<ul class="rpl">{trs}</ul></section></div>')
        count_opt = (f'<div class="ropt"><div class="rsw plain"><span>{len(order)} skills</span></div>'
                     '<p>Each one runs by itself inside a job, or you type it. Typed by hand, the ones that change cards show a preview first.</p></div>')
        tools_pane = ('<section class="spage ovw rv rpv" id="tools-map">' + f'<div class="rset">{count_opt}{word_opt}</div>{keybar(hats=False)}' + tools
                      + '<div class="rvz"><p class="rvnote" style="margin-top:0">Every skill has its own page: <a href="skills.html">Skills and agents &rarr;</a></p></div></section>')

        # ---- the files: the Logbook's folder from SETUP.md's tree, with what the install copies worked out from install.mjs
        R, IM = repo_plan(), install_map()
        top = next(n for n in R["nodes"] if n["name"] == "logbook/")
        inside = []
        for n in R["nodes"][R["nodes"].index(top) + 1:]:
            if n["depth"] <= top["depth"]:
                break
            inside.append(n)
        if [n["name"] for n in inside] != list(LG_FILES):
            raise SystemExit(f"build_site: SETUP.md's Logbook tree and LG_FILES disagree: {sorted({n['name'] for n in inside} ^ set(LG_FILES))}")
        lb_dests = [d for d in IM["dests"] if d.startswith(top["path"])]

        def installed(p):
            return p in lb_dests or (p.endswith("/") and any(d.startswith(p) for d in lb_dests))
        holds_more = {"entries/": "The cards, one file each, in three kinds", "sessions/": "A frozen archive of past sessions"}
        frows, n_rows = "", 0
        for n in inside:
            skills, sts, words = LG_FILES[n["name"]]
            d = n["depth"] - top["depth"] - 1
            desc = holds_more[n["name"]] if n["name"] in holds_more else cap(n["desc"])
            tmpl = d == 1
            frows += (f'<li class="rpr d{d}" style="--d:{d}"><div class="rpn">{ico(n["dir"])}<span class="rpnm"><code>{esc(n["name"])}</code></span></div>'
                      f'<div class="rpd">{inline(desc)}{", and its template" if tmpl else ""}.</div>'
                      f'<div class="rpw">{inst if installed(n["path"]) else ""}{sk(skills)}{sess if skills else ""}</div>'
                      + ('<div class="rpq">' + ('<span class="rpsu">Setup</span>' if installed(n["path"]) else "") + "".join(chip(s) for s in sts)
                         + (f'<span class="rpwn">{esc(fx(words))}</span>' if words else "") + '</div>') + '</li>')
            n_rows += 1
        also = [x for x in REPO_ALSO if x[0].startswith(top["path"])]
        for path, what, _by, _st, _src, _needle in also:
            if not installed(path):
                raise SystemExit(f"build_site: the Logbook page says the install copies {path}; install.mjs does not")
            frows += (f'<li class="rpr d0" style="--d:0"><div class="rpn">{ico(False)}<span class="rpnm"><code>{esc(path[len(top["path"]):])}</code></span></div>'
                      f'<div class="rpd">{esc(what)}</div><div class="rpw">{inst}</div><div class="rpq"><span class="rpsu">Setup</span></div></li>')
            n_rows += 1
        cols = '<div class="rpcols" aria-hidden="true"><span>Path</span><span>Holds</span><span>Written by</span><span>When</span></div>'
        folder_blk = (f'<section class="rpb"><header class="rpbh">{ico(True, "rpbi")}<div><h5>{esc(top["path"])}</h5><p>{esc(cap(top["desc"]))}. The install makes it; every close fills it.</p></div></header>'
                      f'{cols}<ul class="rpl">{frows}</ul></section>')
        orows = ""
        for path, what, skills, st, words, w, src, needle in LG_OUTSIDE:
            if needle not in (ROOT / src).read_text(encoding="utf-8"):
                raise SystemExit(f"build_site: the Logbook page names {path!r} from {src}, which no longer has {needle!r}")
            plain = " or " in path or ", " in path or path.startswith("the ")
            nm = f"<span>{esc(path)}</span>" if plain else f"<code>{esc(path)}</code>"
            orows += (f'<li class="rpr d0" style="--d:0"><div class="rpn">{ico(path.endswith("/"))}<span class="rpnm">{nm}</span></div>'
                      f'<div class="rpd">{inline(what)}</div><div class="rpw">{sk(skills)}{who[w]}</div>'
                      + ('<div class="rpq">' + (chip(st) if st else "") + (f'<span class="{"rpsu" if words == "Setup" else "rpwn"}">{esc(fx(words))}</span>' if words else "") + '</div>') + '</li>')
        arch_md = (lb / "ARCHIVE-SYSTEM.md").read_text(encoding="utf-8")
        for needle in ("MANIFEST.json     # machine manifest: relative paths, sha256, size", "MANIFEST.md       # human summary", "logbook_index.md  # the index as it was before the archive",
                       "Every card is in the archive, including the 50 index cards", "overwrites a live card that differs"):
            if needle not in arch_md and needle not in (ROOT / "skills" / "f-archive" / "SKILL.md").read_text(encoding="utf-8"):
                raise SystemExit(f"build_site: the archive's guide no longer says {needle!r}: re-check the Logbook page's archive box")
        inside_arch = ('<div class="lgin"><div class="rnbox"><b>archived/&lt;NNN&gt;/<small>One numbered batch per archive run. A batch is never deleted.</small></b><ul>'
                       '<li><i>MANIFEST.json</i>Every file in the batch, with its hash and size. The copies are checked against it.</li>'
                       '<li><i>MANIFEST.md</i>The same, as a summary to read.</li>'
                       f'<li><i>entries/</i>Every card as it was, the {F["KEEP"]} that stayed live included.</li>'
                       '<li><i>logbook_index.md, logbook_links.md</i>The index and links as they were before the archive.</li></ul></div>'
                       '<div class="rnbox"><b>archived/dreams/&lt;id&gt;/<small>One folder per dream. A retired card is kept here, so nothing is lost.</small></b><ul>'
                       '<li><i>the proposal</i>What the dream found, with its evidence: merges, superseded cards, stale cards, and what it left for you.</li>'
                       '<li><i>the manifest</i>What was applied, written so every change can be reversed.</li>'
                       '<li><i>retired cards</i>A checked copy of each card it merged away or superseded.</li></ul></div></div>')
        n_tmpl = len([d for d in lb_dests if d.endswith("-TEMPLATE.md")])
        n_copied = len([d for d in lb_dests if not d.endswith(".gitkeep")])
        if n_copied != 2 + n_tmpl + 2 + 4:
            raise SystemExit("build_site: the install copies a different set of Logbook files now: re-check the Logbook page's install line")
        upgrade = ('<div class="lgup"><div><h5>An install or upgrade copies</h5><ul>'
                   f'<li>{n_copied} files into a repo with no Logbook: an empty index and links, the {n_tmpl} card templates, the guides, and two scripts with their tests.</li>'
                   '<li>At an upgrade, the card templates, guides and scripts the package has changed.</li></ul></div>'
                   '<div><h5>It never touches</h5><ul><li>Your cards, in <code>entries/</code>.</li><li>Your index and your links.</li><li>Anything in <code>archived/</code> or <code>sessions/</code>.</li></ul></div></div>')
        files_pane = ('<section class="spage ovw rv rpv" id="files-map">' + f'<div class="rset">{crew_opt}{word_opt}</div>{keybar(install=True)}'
                      + zone("The folder", f"foreman/logbook/, in {n_rows} rows: what each holds, who writes it and when.")
                      + folder_blk + '</div>'
                      + zone("Inside archived/", "Two kinds of folder, and both can be put back.")
                      + inside_arch + '<p class="rvnote"><code>archive_cards.py restore</code> puts a whole archive back: it checks the batch first and never overwrites a live card that differs.</p></div>'
                      + zone("Outside the folder", "What the Logbook&rsquo;s skills read and write elsewhere.")
                      + f'<section class="rpb">{cols}<ul class="rpl">{orows}</ul></section></div>'
                      + zone("Install and upgrade", "Your cards are yours: no install or upgrade touches them.")
                      + upgrade + '<p class="rvnote">Every folder the method adds, with the Logbook in its place: <a href="repo.html">Your repo &rarr;</a></p></div></section>')

        # ---- the whole picture
        def out(b, small):
            return f'<div class="rvo"><i>Out</i><span><b>{b}</b><small>{small}</small></span></div>'

        def pcard(icon, num_, title, text, skills, o):
            return (f'<li class="rvc"><div class="rvct"><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg><span class="rvno">{num_}</span><span class="rvsk">{"".join(f'<a href="{self.href(x, "")}">/{x}</a>' for x in skills)}</span></div>'
                    f'<h5><button type="button" data-rtab="life">{title}</button></h5><p>{text}</p>'
                    f'<div class="rvwho">{sess}</div>{o}</li>')
        i_shift, i_close = steps.index("Start the shift"), steps.index("Close")
        plan = ('<ol class="rvplan">'
                + pcard(STEP_ICONS[icons[i_shift]], f"Step {i_shift + 1:02d}", "Start the shift",
                        "A fresh session remembers nothing. It finds the cards for this job&rsquo;s area and checks each one against the repo as it is now.",
                        ["f-shift"], out("Cards in force", "listed in its first reply: holds, or stale"))
                + pcard(STEP_ICONS[icons[i_shift + 1]], f"Steps {i_shift + 2:02d} to {i_close:02d}", "While the job runs",
                        "The job learns something that will last: a trap in this repo, a way that worked, a decision and its reason. One card files it there and then.",
                        ["f-card"], out("One card", "shown to you first"))
                + pcard(STEP_ICONS[icons[i_close]], f"Step {i_close + 1:02d}", "Close",
                        "The job&rsquo;s lessons become cards, each with its evidence. Then the upkeep: past jobs caught up, twins merged, old cards archived.",
                        ["f-signoff"], out("The job&rsquo;s cards", "indexed, linked, and the Logbook tidied"))
                + f'</ol><p class="lgret"><span aria-hidden="true">&#8617;</span>Next job: a fresh session, at step {i_shift + 1:02d}, and the cards are waiting.</p>')

        def num(big, unit, line, tab, label):
            return f'<li><b>{big}<small>{unit}</small></b><span>{line}</span><button type="button" data-rtab="{tab}">{label} &rarr;</button></li>'
        numbers = ('<ul class="lgn">'
                   + num(len(kinds), "kinds", "Insight, method and build: why, how, and what was built.", "cards", "The cards")
                   + num(F["PASS"], "of 100", "The score a card from /f-card needs before it is filed.", "cards", "The check")
                   + num(F["DAYS"], "days", "How long a card&rsquo;s &ldquo;holds&rdquo; lasts before it is checked against the repo again.", "life", "Their life")
                   + num(F["CATCH"], "per close", "Finished jobs with no card that each close catches up.", "life", "Their life")
                   + num(f'{F["N"]}th', "close", "A dream tidies the cards, and a distill preview is saved for you.", "life", "Their life")
                   + num(F["LIVE"], "live", f'Past this the archive runs. {F["KEEP"]} cards stay live, and every ruled-out card.', "files", "The files")
                   + '</ul>')
        overview = ('<section class="spage ovw rv rpv" id="overview-map">'
                    + zone("One job to the next", "What one job learns is on the next job&rsquo;s desk before it starts.", " z0")
                    + plan + '</div>'
                    + zone("Where it is kept", "The higher up, the shorter it lasts.")
                    + f'<p class="lead">{inline(FRONT["lost_lede"])} Pick a part of the drawing to see what it keeps and who reads it, or follow one lesson from the job that learned it to a firm rule.</p>'
                    + memmap_html() + '</div>'
                    + zone("In numbers", "Six numbers run the Logbook. Each is read from the skill that sets it.")
                    + numbers + '</div></section>')

        def pane(key_, title, inner, first):
            return f'<div class="pane full" data-role="{key_}" role="tabpanel" aria-label="{title}"{"" if first else " hidden"}><div class="reader">{inner}</div></div>'

        def tabb(key_, title, sub, svg, first, cls):
            return (f'<button type="button" class="tab {cls}" role="tab" id="{key_}" data-rtab="{key_}" aria-selected="{"true" if first else "false"}">'
                    f'<svg class="si" viewBox="0 0 24 24" aria-hidden="true">{svg}</svg><span><b>{title}</b><span>{sub}</span></span></button>')
        card_ic = '<rect x="4" y="3" width="16" height="18" fill="#FFFDF6" stroke="#101316" stroke-width="1.8"/><rect x="4" y="3" width="16" height="5" fill="#FBB401" stroke="#101316" stroke-width="1.8"/><path d="M7 12h10M7 15.5h10M7 19h6" stroke="#101316" stroke-width="1.4"/>'
        life_ic = '<circle cx="12" cy="12" r="9" fill="#F4F4EF" stroke="#101316" stroke-width="1.8"/><path d="M12 6v6l4 3" fill="none" stroke="#101316" stroke-width="2"/>'
        map_ic = ('<rect x="2" y="3" width="20" height="18" fill="#E6EDF0" stroke="#101316" stroke-width="1.8"/><rect x="2" y="13" width="20" height="8" fill="#B9A58A" stroke="#101316" stroke-width="1.8"/>'
                  '<rect x="6" y="8" width="5" height="5" fill="#FBB401" stroke="#101316" stroke-width="1.4"/><rect x="13" y="15" width="6" height="4" fill="#F4F4EF" stroke="#101316" stroke-width="1.4"/>')
        body = (f'<main id="roles" class="lgk" data-desk data-crew="fb"><div class="wrap"><header class="rhead2"><span class="eyebrow">Sheet {sheet_no("logbook.html")} · Logbook</span><h1>Logbook</h1>'
                '<p class="lede">What one job learns, the next starts with. Each lesson is kept as a card, with its evidence, and checked against the repo before a job relies on it.</p>'
                '<ul class="rules3"><li><span><b>Rule</b>Every card carries its evidence and where it came from.</span></li>'
                '<li><span><b>Rule</b>A card never overrides <code>RULES.md</code>.</span></li>'
                '<li><span><b>Rule</b>A card becomes a firm rule only on your word.</span></li></ul></header>'
                f'<div class="tabs" role="tablist" aria-label="The Logbook">{tabb("overview", "The whole picture", "One job to the next", map_ic, True, "b")}'
                f'{tabb("cards", "The cards", f"{len(kinds)} kinds, {len(LG_FIELDS)} fields", card_ic, False, "f")}'
                f'{tabb("life", "Their life", f"{n_moments} moments", life_ic, False, "f")}'
                f'{tabb("tools", "The tools", f"{len(order)} skills", KIND_ICONS["memory"], False, "f")}'
                f'{tabb("files", "The files", f"{n_rows} rows", folder, False, "f")}</div>'
                f'<div class="desk">{pane("overview", "The whole picture", overview, True)}{pane("cards", "The cards", cards_pane, False)}{pane("life", "Their life", life_pane, False)}'
                f'{pane("tools", "The tools", tools_pane, False)}{pane("files", "The files", files_pane, False)}</div>'
                '</div></main>' + self.foot() + ROLES_JS + CREWS_JS + MEMORY_JS.replace("__TOUR__", json.dumps(MEMORY_TOUR)) + CALLOUT_JS)
        return self.page("Logbook · Topping Out", "The Logbook: the three kinds of card, their life from a job's close to a firm rule, the skills that read and write them, and its files.",
                         ROLES_CSS + LOGBOOK_DESK_CSS + memmap_css() + OVERVIEW_CSS + ROUTE_CSS + CREWS_CSS + REPO_SHEET_CSS + LOGBOOK_SHEET_CSS, "logbook.html", body,
                         subs=[("#overview", "The whole picture"), ("#cards", "The cards"), ("#life", "Their life"), ("#tools", "The tools"), ("#files", "The files")])

    # ---------- the front page ----------

    def front(self) -> str:
        F, by, steps = FRONT, self.by, self.steps
        script, check = install_facts()
        n_skill, n_agent = self.counts()
        out = ['<main><div class="wrap">']

        # the site board: who runs this site, and the way in
        role = {k: (r, line) for k, r, line in F["roles"]}

        def seat(k: str, icons: str) -> str:
            return f'<div class="cs-c">{icons}<b>{esc(role[k][0])}</b><p>{esc(role[k][1])}</p></div>'

        crew = ('<section class="cstrip" aria-labelledby="crew-h"><div class="bbh"><span class="al">The crew</span><h2 id="crew-h">Three seats on every job</h2><a href="playbooks.html">Who does what &rarr;</a></div><ul class="cs-g">'
                '<li><span class="cs-l">Builds it <i>Pick one per job</i></span><div class="cs-alt">'
                + seat("master", ROLE_ICONS["master"]) + '<span class="cs-or"><span>or</span></span>'
                + seat("foreman", f'<span class="hats">{ROLE_ICONS["foreman"]}{ROLE_ICONS["builder"]}</span>') + '</div></li>'
                '<li><span class="cs-l">Checks it</span>' + seat("inspectors", ROLE_ICONS["inspectors"]) + '</li>'
                '<li class="you"><span class="cs-l">Gives the word</span>' + seat("you", ROLE_ICONS["you"]) + '</li></ul></section>')

        plate, one_goal = try_plate, ONE_GOAL
        repo = INSTALL["repo"]
        out.append(f'<section class="board" id="access" aria-labelledby="h"><div class="haz" role="presentation"></div>'
                   f'<div class="bh">{self.mark}<div><div class="kick">{esc(F["board_kicker"])}</div>'
                   f'<h1 id="h">{"".join(f"<span>{esc(x)}</span>" for x in F["headline"])}</h1><p class="sub">{esc(F["subline"])}</p><div class="tobtns"><a class="toinst tonew" href="start.html">New here? Start here &rarr;</a><a class="toinst" href="#install">Install &darr;</a>'
                   f'<a class="toinst togh" href="https://github.com/{INSTALL["repo"]}" rel="noopener" target="_blank"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{BRAND_MARKS["github"]}" fill="currentColor"/></svg>View on GitHub &#8599;</a></div><a class="toplain" href="plain.html">Rather read it plain? The whole method on one page &rarr;</a></div>'
                   '<div class="jhw"><div class="jh" id="jh" role="img" aria-label="One commission on site: by day you give it a goal; in the evening one line grants it; through the night a crane builds one floor per job, an inspection rejects a bad block and it is replaced, and each floor is merged; at dawn the tower is topped out with a flag, ready for your walk"></div>'
                   '<div class="jcap" id="jcap" aria-hidden="true"><b class="clk">09:00</b><span class="cap"><b>You give it a goal</b> /f-commission, then you read the charter</span>'
                   '<span class="pips"><i class="on"></i><i></i><i></i><i></i><i></i><i></i></span></div>'
                   '</div></div>'
                   f'{commission_html()}{receipt_html()}'
                   f'<div class="bb">{crew}'
                   '<div class="access" id="install"><div class="bbh"><span class="al">Try it</span><b>One paste, then one line</b></div>'
                   '<ol class="tsteps"><li><span class="tn">1</span><span class="tt">Set it up</span>'
                   + plate("Paste into your coding agent, in your repo", NEW_HERE_SETUP, "go") +
                   '<div class="tcap"><p>It installs what&rsquo;s missing, profiles your repo and asks only what it can&rsquo;t find. It never overwrites or commits.</p></div></li>'
                   '<li><span class="tn">2</span><span class="tt">Give it a goal</span>'
                   + plate("Then type, in a fresh session", COMMISSION_START, alt=f'<div class="talt"><span>Or one job, by its opener</span><q>{esc(one_goal)}</q></div>') +
                   '<div class="tcap"><p>It drafts the charter from your records, asks you at most four questions and prints one grant line. Pasted, that line is your yes for the jobs the charter lists, and nothing else. '
                   '<a href="superintendent.html">The Superintendent</a> runs every job, merges each one itself, and stops only for the calls that are yours.</p>'
                   '<p>No board yet? <code>/f-survey</code> starts from an idea, and the <a href="#route">order of works</a> turns it into one. A few jobs without a commission: <code>/goal night shift</code>.</p></div></li></ol>'
                   f'<div class="tfoot"><div class="krack" aria-label="What you need">{kit_rack()}</div>'
                   '<p class="tlinks"><a class="kneed" href="requirements.html">What you need &rarr;</a>'
                   f'<a class="kgh" href="https://github.com/{esc(repo)}" rel="noopener" target="_blank">{brand_mark("github", "")}<span>github.com/{esc(repo)}&nbsp;&#8599;</span></a><small>Open source, MIT</small></p></div></div></div>'
                   f'</section>')

        floors = []  # (number, id, title) of each section as it is set out: the closer's building has one floor per section

        def sec(n: int, sid: str, title: str, lede: str = "") -> str:
            floors.append((n, sid, title))
            return (f'<section class="sec" id="{sid}" aria-labelledby="{sid}-h"><div class="sec-h"><span class="n">{n:02d}</span>'
                    f'<h2 id="{sid}-h">{title}</h2>{hoard_sign(sid) if sid in HOARD_SIGNS else ""}</div>' + (f'<p class="lede">{inline(lede)}</p>' if lede else ""))

        # 01 why Topping Out: four pillars
        out.append(sec(1, "pillars", "Why Topping Out", "Named for the day a building's last beam goes on. Here, it's the day every job on a board is done: the project tops out, and the next one starts from it.") + '<div class="hoard" id="hoard"><div class="haz" role="presentation"></div><div class="pillars">' + "".join(
            f'<article class="pil s-{kind}"><p class="pb">{esc(band)}</p><div class="sgn"><svg class="pic" viewBox="0 0 160 160" role="img" aria-label="{esc(sign)}">{svg}</svg></div>'
            f'<div class="pt"><h3>{esc(ti)}</h3><p class="pw">{inline(w)}</p><ul class="pf">'
            + "".join(f'<li class="cmd">{esc(c)}</li>' if c.startswith("/") else f'<li class="lab">{esc(c[:-1])}</li>' if c.endswith(":") else f"<li>{esc(c)}</li>" for c in chips) + "</ul></div></article>"
            for (ti, w, chips), (kind, band, sign, svg) in zip(F["pillars"], SIGNS)) + "</div></div>"
            + '<script>(function(){var h=document.getElementById("hoard");if(!h)return;if(!window.IntersectionObserver){h.classList.add("live");return}'
              'new IntersectionObserver(function(es){h.classList.toggle("live",es[0].isIntersecting)}).observe(h)})()</script></section>')

        # 02 the order, in short: the planning that happens once per head (nothing else on this page explains it),
        # then one job per ticket (compressed: the scene above plays one), then the topping out. The crew and the
        # owner's yes are two switches on the per-ticket loop. Every step links to its place on the Order of works sheet.
        out.append(sec(2, "route", "Order of works")
                   + '<p class="lede">A <b>head</b> is one outcome you name. It is planned once and cut into tickets on a board. '
                     'Each ticket is one job, like the basket in <a href="#oj">the Superintendent’s bookshop board</a>. '
                     'When every job is done, the board tops out.</p>')
        placed = [s for part in ("route_once", "route_loop") for *_, ids in F[part] for s in ids]
        if sorted(placed) != sorted(steps):
            raise SystemExit(f"build_site: the front page route and the Atlas route disagree: {sorted(set(steps) ^ set(placed))}")

        def ohat(*fills):
            return "".join('<svg viewBox="3 8 42 29" aria-hidden="true" focusable="false">'
                           f'<path d="M9 30C9 18 16 11 24 11S39 18 39 30Z" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/>'
                           f'<rect x="5" y="29.5" width="38" height="5.5" fill="{f}" stroke="#101316" stroke-width="2.6" stroke-linejoin="round"/></svg>' for f in fills)
        OHAT = {"you": ("#E0442F",), "foreman": ("#F4F4EF",), "builder": ("#FBB401",), "master": ("#F07D1A",), "inspectors": ("#3FAE6A", "#B98AE0"), "others": ("#B98AE0",)}

        def owho(kind, label):
            return f'<span class="ordw">{ohat(*OHAT[kind])}<i>{label}</i></span>'

        def oico(step):
            return f'<svg class="ordi" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{STEP_ICONS[STEP_NOTES[step][0]]}</svg>'

        def oslug(step):
            return re.sub(r"[^a-z]+", "-", step.lower()).strip("-")

        # once per head: (what happens, who, the skill, what comes out, the rule on it). METHOD.md §11b and each skill's page.
        ORD_PLAN = {
            "Shape the idea": ("It asks you a few questions at a time, only the ones that change the plan, and settles the rest from your code.",
                               owho("you", "You") + owho("foreman", "Foreman"), "f-survey", "A brief", "No question left open."),
            "Write the plan": ("The whole plan: the goal, the decisions, what must be true at the end, and the tasks. No code yet.",
                               owho("foreman", "Foreman"), "f-blueprint", "The blueprint", "Every decision made first."),
            "Check the plan": ("Models from other companies read it cold, with the same checklist. Their findings are combined, not voted on.",
                               owho("others", "Other model families"), "f-plancheck", "A checked plan", "It passes before it is cut."),
            "Cut into tickets": ("The plan becomes jobs, in order, one ticket each. Research, or a decision of yours, is a job of its own.",
                                 owho("foreman", "Foreman"), "f-schedule", "The board", "Written only on your go."),
        }
        if list(ORD_PLAN) != [s for s, *_ in F["route_once"]]:
            raise SystemExit("build_site: the home page's planning cards and FRONT['route_once'] disagree")
        cards = "".join(
            f'<li class="ordc"><div class="ordct">{oico(step)}<span class="ordno">{n:02d}</span>'
            f'<a class="ordsk" href="skills/{sk}.html">/{sk}</a></div>'
            f'<h3><a href="route.html#{oslug(step)}">{esc(step)}</a></h3><p>{what}</p><div class="ordwho">{who}</div>'
            f'<div class="ordo"><i>Out</i><span><b>{out_}</b><small>{rule}</small></span></div></li>'
            for n, (step, (what, who, sk, out_, rule)) in enumerate(ORD_PLAN.items(), 1))

        # for every ticket: seven steps, each with who does it under either crew, and whether it runs on the owner's yes
        fb_name = {"foreman": "Foreman", "builder": "Builder", "inspectors": "Inspectors"}
        loop = []
        for n, (step, who, word, _ids) in enumerate(F["route_loop"], len(F["route_once"]) + 1):
            line = MB_STEP.get(step, {}).get("lead") or STEP_SHORT[step][0]
            fb = owho(who, fb_name[who])
            mb = fb if who == "inspectors" else owho("master", "Master builder")
            crew_ = fb if fb == mb else f'<span class="ordfb">{fb}</span><span class="ordmb">{mb}</span>'
            yes = ('<span class="ordy"><i aria-hidden="true"></i>' + ('<em class="ordgo ordup" aria-hidden="true">/goal</em>' if not any("ordgo" in x for x in loop) else "")
                   + '<em class="ordup ordyg">Yes given</em><em class="ordlv">Waits for you</em></span>'
                   if word else '<span class="ordy none" aria-hidden="true"></span>')
            loop.append(f'<li><span class="ordmk" aria-hidden="true"></span><div class="ordct">{oico(step)}<span class="ordno">{n:02d}</span></div>'
                        f'<div class="ordlt"><b><a href="route.html#{oslug(step)}">{esc(step)}</a></b><p>{esc(line)}</p><div class="ordwho">{crew_}</div></div>{yes}</li>')
        chev = '<svg class="ordcv {c}" viewBox="0 0 15 15" aria-hidden="true" focusable="false"><path d="{d}" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="square"/></svg>'
        chevs = (chev.format(c="cv-down", d="M2.5 5.5L7.5 10.5L12.5 5.5") + chev.format(c="cv-left", d="M9.5 2.5L4.5 7.5L9.5 12.5")
                 + chev.format(c="cv-up", d="M2.5 9.5L7.5 4.5L12.5 9.5"))

        def osw(label, key, opts):
            return (f'<div class="ordsw" role="group" aria-label="{label}"><span>{label}</span>'
                    + "".join(f'<button type="button" data-set="{key}" data-v="{v}" aria-pressed="{"true" if i == 0 else "false"}">{t}</button>'
                              for i, (v, t) in enumerate(opts)) + '</div>')

        topout = ('<svg class="ordpic" viewBox="0 0 120 84" aria-hidden="true" focusable="false">'
                  '<path d="M60 0v8M60 8L16 44M60 8l44 36" fill="none" stroke="#101316" stroke-width="2"/>'
                  '<path d="M60 44V36" stroke="#101316" stroke-width="2.4"/><path d="M60 14l-8 11h5l-7 10h20l-7-10h5Z" fill="#3FAE6A" stroke="#101316" stroke-width="2" stroke-linejoin="round"/>'
                  '<rect x="8" y="44" width="104" height="7" fill="#FBB401" stroke="#101316" stroke-width="2"/>'
                  '<rect x="16" y="51" width="88" height="14" fill="#E3A300" stroke="#101316" stroke-width="2"/>'
                  '<path d="M30 54v8M46 54v8M74 54v8M90 54v8" stroke="#101316" stroke-width="1.4" opacity=".45"/>'
                  '<rect x="8" y="65" width="104" height="7" fill="#FBB401" stroke="#101316" stroke-width="2"/></svg>')
        out.append(
            '<div class="ord" id="ord" data-crew="fb" data-yes="up">'
            # A: once per head
            '<div class="ordz orda"><div class="ordh"><b>Once per head</b><span>Plan it, check it, cut it into tickets. No code yet.</span></div>'
            f'<ol class="ordplan">{cards}</ol></div>'
            # the board the plan was cut into: the tickets, one at a time
            '<div class="ordb"><b class="ordbl">The board</b>'
            '<ol class="ordtk" aria-label="An example board: job 11 merged, job 12 being built now, jobs 13 and 14 to come, then the head">'
            '<li class="done"><b>J11</b><span>Merged</span></li><li class="now"><b>J12</b><span>Now</span></li>'
            '<li class="todo"><b>J13</b><span>Next</span></li><li class="todo"><b>J14</b><span>To come</span></li>'
            '<li class="head"><b>Head</b><span>your outcome</span></li></ol>'
            '<span class="ordbn">One ticket at a time, each built on the last. <a href="board.html">See an example board &rarr;</a></span></div>'
            # B: for every ticket
            '<div class="ordz ordj"><div class="ordh"><b>For every ticket</b><span>One job, one branch, one pull request.</span></div>'
            '<div class="ordopts"><div class="ordopt">' + osw("Crew", "crew", [("fb", "Foreman + builder"), ("mb", "Master builder")])
            + '<p class="ordfb">The foreman plans, writes each work order and checks every change. It never writes product code. The builder builds.</p>'
            '<p class="ordmb">One session plans the job and builds it. Every review is still done by someone else.</p></div>'
            '<div class="ordopt">' + osw("Your yes", "yes", [("up", "Up front"), ("lv", "Live")])
            + '<p class="ordup"><i aria-hidden="true"></i>One line, <code>/goal commission</code> for a whole board inside a charter you approved, is your yes at every mark, for the jobs it lists: a stop holds that line of work and asks you. Without a commission, <code>/goal autonomous run</code> for a job or <code>/goal night shift</code> for several does the same, and any stop ends the run and waits for you.</p>'
            '<p class="ordlv"><i aria-hidden="true"></i>You stay. At every mark it stops and waits for your word: go, open the PR, merge.</p></div></div>'
            f'<div class="ordloop"><ol class="ordl">{"".join(loop)}</ol>{chevs}'
            '<span class="ordret">Next ticket: a fresh session, started from files</span></div></div>'
            # C: topping out
            '<div class="ordz ordt"><div class="ordh"><b>When every job is done</b><span>The board tops out. You pick what&rsquo;s next.</span></div>'
            f'<div class="ordtop"><span class="ordpt">{topout}</span>'
            '<p>The board is frozen as the project&rsquo;s record, with what was built and what is carried over. '
            'It offers three to five candidate next heads. You pick one, whenever you&rsquo;re ready. It is never picked for you.</p>'
            '<div class="ordnx"><span>Candidate next heads</span><ul aria-hidden="true"><li>A</li><li class="pick">B</li><li>C</li></ul>'
            '<small>Your pick starts a new board.</small></div></div></div>'
            '</div>'
            '<script>(function(){var o=document.getElementById("ord");if(!o)return;o.classList.add("js");'
            '[].forEach.call(o.querySelectorAll("[data-set]"),function(b){b.addEventListener("click",function(){var k=b.getAttribute("data-set");'
            'o.setAttribute("data-"+k,b.getAttribute("data-v"));[].forEach.call(o.querySelectorAll(\'[data-set="\'+k+\'"]\'),function(x){x.setAttribute("aria-pressed",x===b?"true":"false")})})})})()</script>'
            f'<p class="ordmore"><a class="ordall" href="route.html">Every step in full: the Order of works page &rarr;</a>'
            f'<a href="skills.html">{n_skill} skills, {n_agent} agents: every one has its own page &rarr;</a></p></section>')

        # 03 the night shift: the morning after. The scene up top tells the night; this is the report that waits, and the rules that end a shift
        out.append(sec(3, "shift", "The night shift", F["shift_lede"]) + shift_html() + "</section>")

        # 04 nothing is lost: what one session hands the next
        # the drawing itself lives on the Logbook sheet; the front page points to it rather than repeating it
        out.append(sec(4, "lost", "Nothing is lost", F["lost_lede"])
                   + '<a class="treelink" href="logbook.html">Follow one lesson, from the job that learns it to a firm rule: the Logbook sheet &rarr;</a></section>')


        # 05 the skeptic: the questions as signs on the site office door with one answer on the notice beside it (wide, with JS),
        # and the query log under it: every question with its answer in one line, the proof and source one click in (narrow screens and no JS;
        # hidden on a wide screen once the office shows the same answers)
        assert len(STICKERS) == len(F["skeptic"]), "build_site: one sticker per skeptic query"
        nq = len(F["skeptic"])
        def see(lk):
            return f'<a class="seeit" href="{lk[1]}">{esc(lk[0])} {"&uarr;" if lk[1].startswith("#") else "&rarr;"}</a>'
        stickers = "".join(f'<button type="button" class="stk {style}" data-q="{i}" aria-pressed="{"true" if i == 1 else "false"}" aria-controls="ans-{i}"><b>{i:02d}</b>{esc(short)}</button>'
                           for i, (short, style, _bg, _fg) in enumerate(STICKERS, 1))
        answers = "".join(f'<article class="ans" id="ans-{i}" data-a="{i}"><div class="ah"><span>Site office</span><span>Query {i:02d} of {nq:02d}</span></div>'
                          f'<h3>{esc(q)}</h3><p class="lead">{inline(a)}</p><p class="pr"><span>Proof</span><b>{inline(pr)}</b></p><p class="ev">Source: {inline(ev)}</p><p class="go">On this site: {see(lk)}</p></article>'
                          for i, (q, a, pr, ev, lk) in enumerate(F["skeptic"], 1))
        log = "".join(f'<details class="query" data-q="{i}"><summary><b style="--c:{bg};--k:{fg}">{i:02d}</b><span class="qq">{esc(q)}</span><span class="qa">{inline(a)}</span><i aria-hidden="true"></i></summary>'
                      f'<div class="resp"><p class="pr"><span>Proof</span><b>{inline(pr)}</b></p><p class="ev">Source: {inline(ev)}</p><p class="go">On this site: {see(lk)}</p></div></details>'
                      for i, ((q, a, pr, ev, lk), (_s, _st, bg, fg)) in enumerate(zip(F["skeptic"], STICKERS), 1))
        out.append(sec(5, "why", "But why not just&hellip;?")
                   + '<div class="office" id="office"><div class="cabin"><div class="roof" aria-hidden="true"></div>'
                   '<div class="plate-so" aria-hidden="true">Site office</div>'
                   '<div class="door" aria-hidden="true"><span class="lamp"></span><span class="win"></span><span class="hinge h1"></span><span class="hinge h2"></span><span class="handle"></span>'
                   '<span class="rule"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#1F5FA8"/><path d="M6 15c0-4 2.7-7 6-7s6 3 6 7Z" fill="#fff"/><rect x="5" y="15" width="14" height="2" fill="#fff"/></svg><span>All visitors<br>report here</span></span><span class="kick"></span></div><div class="step" aria-hidden="true"></div>'
                   f'<div class="stks" role="group" aria-label="Questions a skeptic stuck on the door">{stickers}</div>'
                   '<div class="skid" aria-hidden="true"></div></div>'
                   f'<div class="answers">{answers}<div class="anext"><button type="button">Next question &rarr;</button><span class="tally" aria-live="polite"></span></div></div></div>'
                   f'<div class="qlog" id="qlog"><div class="qh"><span>Query log</span><span class="qn">{nq} queries. Open a line for its proof and source.</span>'
                   f'<button type="button" class="qall" aria-expanded="false" hidden>Open all</button></div>{log}</div>'
                   '<script>(function(){var o=document.getElementById("office"),g=document.getElementById("qlog");if(!o||!g)return;o.classList.add("js");'
                   'var b=[].slice.call(o.querySelectorAll(".stk")),a=[].slice.call(o.querySelectorAll(".ans")),d=[].slice.call(g.querySelectorAll("details")),tl=o.querySelector(".tally"),all=g.querySelector(".qall"),cur=1;'
                   'function seen(n){b[n-1].classList.add("seen");var k=o.querySelectorAll(".stk.seen").length;tl.textContent=k===b.length?"All "+k+" answered":k+" of "+b.length+" answered"}'
                   'function show(n){b.forEach(function(x){x.setAttribute("aria-pressed",x.dataset.q===n?"true":"false")});cur=+n;seen(cur);a.forEach(function(x){x.hidden=x.dataset.a!==n})}'
                   'function sync(){var k=d.filter(function(x){return x.open}).length,on=k===d.length;all.textContent=on?"Close all":"Open all";all.setAttribute("aria-expanded",on?"true":"false")}'
                   'o.querySelector(".anext button").addEventListener("click",function(){show(String(cur%b.length+1))});'
                   'b.forEach(function(x){x.addEventListener("click",function(){show(x.dataset.q)})});'
                   'd.forEach(function(x){x.addEventListener("toggle",function(){if(x.open)seen(+x.dataset.q);sync()})});'
                   'all.hidden=false;all.addEventListener("click",function(){var on=all.getAttribute("aria-expanded")!=="true";d.forEach(function(x){x.open=on});sync()});show("1")})()</script></section>')

        # 04 install, in full: what the board's two commands need and lay out, then updating, then by hand
        plan = repo_plan()
        fm = [n for n in plan["nodes"] if n["depth"] == 2 and n["path"].startswith("foreman/")]
        tree = "foreman/\n" + "\n".join("  " + esc(n["name"]) for n in fm)  # names only; the repo sheet carries the detail
        upd = INSTALL["steps"][2]
        first, then = INSTALL["steps"][0][2], INSTALL["steps"][1][2]
        by_req = {r[2]: r for r in F["req_core"] + F["req_opt"]}
        # my setup, as a schedule: five rows by role, each chip keyed the way the Try it rack is (needed to start, add after setup,
        # for unattended runs) plus "mine" for what is only my pick. Pi shows only as the harness two of my builders run in (optional).
        bench = [("Platform", "Where I run it, every day.",
                  [("Windows 11", "mine", ""), ("Git Bash", "need", ""), ("PowerShell", "mine", ""), ("Linux server", "night", "")]),
                 ("Foreman", "Plans, inspects and signs off.",
                  [("Claude Code", "need", "the foreman"), ("Orca", "night", "")]),
                 ("Builders", "My picks, not requirements. <b>Any model can build.</b>", None),
                 ("Checks", "Someone else reviews every job.",
                  [("Codex", "later", "the second family"), ("Greptile", "later", "PR review rounds"), ("OpenRouter", "later", "the key: plan check readers, councils, voice"),
                   ("Antigravity", "later", "extra Gemini seat")]),
                 ("Plumbing", "Records, merge, installer, board.",
                  [("Git", "need", ""), ("GitHub and gh", "later", ""), ("Node", "need", "22 here, min 18"), ("Python 3", "need", "3.12 here, min 3.9")])]
        bench_key = {"need": "Needed to start", "later": "Add after setup", "night": "For unattended runs", "mine": "Mine, yours can differ"}
        shown = {n for _t, _n, chips in bench for n, _k, _r in (chips or [])}
        assert set(r[2] for r in F["req_core"]) - {"Pi"} <= shown <= set(by_req), "build_site: every requirement but Pi has a chip on the front page"
        chip_i = 0

        def chip(m, c, nm, role, kind):
            nonlocal chip_i
            chip_i += 1
            return (f'<li class="mys-c {kind}" style="--i:{chip_i}">{brand_mark(m, c)}<b>{esc(nm)}</b><span>{esc(role)}</span>'
                    f'<i class="mys-sr">{bench_key[kind]}</i></li>')

        def harness(who):  # "OpenAI, in Pi" -> "in Pi"; "Z.ai, on subscription" -> "Z.ai subscription"
            vendor, how = who.split(", ", 1)
            return how if how.startswith("in ") else f"{vendor} {how.split(' ', 1)[1]}"
        rows = []
        for k, (title, note, chips) in enumerate(bench):
            if chips is None:
                cells = "".join(chip(bm, bc, bname, harness(bwho), "mine") for bm, bc, bname, bwho, _why in F["req_builders"])
            else:
                cells = "".join(chip(by_req[n][0], by_req[n][1], n, role or by_req[n][3], kind) for n, kind, role in chips)
            rows.append(f'<div class="mys-row"><div class="mys-l"><span aria-hidden="true">{"ABCDE"[k]}</span><h4>{title}</h4><p>{note}</p></div>'
                        f'<ul class="mys-chips{"" if chips else " picks"}">{cells}</ul></div>')
        req = "".join(rows)
        key = "".join(f'<li class="{k}">{v}</li>' for k, v in bench_key.items())
        repo = INSTALL["repo"]
        out.append(sec(6, "needs", "Requirements", F["install_lede"])
                   + '<div class="mys" id="mys"><div class="mys-h"><h3>My setup <small>Inspected, in use</small></h3>'
                   f'<ul class="mys-key" aria-label="Key">{key}</ul></div>{req}</div>'
                   '<div class="mys-foot"><div class="rno rtest"><h3>Runs on</h3><p><b>Windows 11, with Claude Code as the foreman,</b> on real repos since September 2026.</p><p>And Linux: jobs and night shifts run on an Ubuntu 24.04 server through Orca.</p><p class="rcloud"><b>Cloud</b><a href="cloud.html">Run it on a server while you sleep &rarr;</a></p></div>'
                   '<div class="ryours"><div><h3>Make it yours</h3><p>It&rsquo;s all plain text. Fork it, swap any part, and it&rsquo;s your setup.</p></div>'
                   f'<a class="rfork" href="https://github.com/{esc(repo)}/fork">Fork it on GitHub &#8599;</a></div>'
                   '<a class="rmore" href="requirements.html"><b>Every tool, in detail</b><span>What each one does here, and the builders I&rsquo;ve used</span><i aria-hidden="true">&rarr;</i></a></div>'
                   + f'<div class="upd">{cmd(upd[2])}<p>{inline(upd[0])}: {inline(upd[1][:1].lower() + upd[1][1:])}</p></div>'
                   + '<details class="byhand"><summary>Prefer to copy the files by hand?</summary>'
                   '<p>This is the installer from <code>SETUP.md</code> section 1, the same on Windows, macOS and Linux. Fill in the two paths, run the dry run, then the install. It copies only what is missing and writes an install receipt.</p>'
                   f'{cmd(script)}<p>Then write the repo profile (<code>templates/REPO-PROFILE.md</code>) and the test adapter, and check the install:</p>{cmd(check)}'
                   '<p><a class="treelink" href="repo.html">Every folder it adds, and where a job&#39;s files go &rarr;</a></p></details>'
                   + addon_html() + enforced_html()
                   + snag_html(F["gaps"]) +
                   '<script>(function(){var t=document.getElementById("mys");if(!t)return;t.classList.add("js");'
                   'if(!window.IntersectionObserver||matchMedia("(prefers-reduced-motion:reduce)").matches){t.classList.add("live");return}'
                   'var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){t.classList.add("live");io.disconnect()}},{threshold:.15});io.observe(t)})()</script></section>')

        # 05 see it: the drawing register, the other sheets in sets of three or four (FRONT["see_sets"])
        sheet_no = {h: i for i, (h, _) in enumerate(SHEETS, 1)}
        see = {row[0]: row for row in F["see"]}
        placed = [h for _t, _n, hs in F["see_sets"] for h in hs]
        if sorted(placed) != sorted(see) or any(len(hs) not in (3, 4) for _t, _n, hs in F["see_sets"]):
            raise SystemExit('build_site: FRONT["see_sets"] must hold every sheet in FRONT["see"] once, three or four in each set')
        n_skill, n_agent = self.counts()
        nos = sorted(sheet_no[h] for h in see)
        reg = [f'<div class="reg"><div class="reg-h"><span>Drawing register</span><span class="rgn">{len(see)} more sheets, {nos[0]:02d} to {nos[-1]:02d}, in {len(F["see_sets"])} sets.</span></div>']
        for k, (set_title, set_note, hs) in enumerate(F["see_sets"]):
            hs = sorted(hs, key=sheet_no.get)
            reg.append(f'<section class="reg-set" aria-labelledby="reg-{k}"><div class="reg-l"><span aria-hidden="true">{"ABCDE"[k]}</span><h3 id="reg-{k}">{esc(set_title)}</h3>'
                       f'<p>{esc(set_note)}</p><small>Sheets {" &middot; ".join(f"{sheet_no[h]:02d}" for h in hs)}</small></div><ul class="reg-c' + (" four" if len(hs) == 4 else "") + '">')
            for h in hs:
                _h, name, what, flag, prev, _src = see[h]
                ih = 1110 if prev == "atlas" else 1350
                shot = (f'<span class="shot"><img class="pl" src="assets/see/{prev}-light.webp" alt="" loading="lazy" width="840" height="{ih}">'
                        f'<img class="pd" src="assets/see/{prev}-dark.webp" alt="" loading="lazy" width="840" height="{ih}"><i class="bolts" aria-hidden="true"></i></span>')
                reg.append(f'<li><a class="card" href="{h}">{shot}<span class="tb"><span class="tn">Sheet<b>{sheet_no[h]:02d}</b></span>'
                           f'<span class="tt"><b>{esc(name)}</b><span>{esc(what.format(skills=n_skill, agents=n_agent))}</span>'
                           + (f"<em>{esc(flag)}</em>" if flag else "") + '</span></span><span class="go">Open sheet<i aria-hidden="true">&rarr;</i></span></a></li>')
            reg.append("</ul></section>")
        out.append(sec(7, "see", "See it") + "".join(reg) + "</div>")
        out.append('</section>' + closer_html(floors, self.mark) + '</div></main>' + self.foot() + THREE_JS + TOWER_JS.replace("__CAPS__", json.dumps(F["night_caps"])))
        out.append(BUILD_JS)
        return self.page(F["title"], F["description"], FRONT_CSS + BUILD_CSS, "index.html", "".join(out), subs=FRONT_SUBS)

    # ---------- the skills index: every skill and agent, grouped as skills-wiki/index.md groups them ----------


    # ---------- the Skill Atlas sheet ----------


    # ---------- a skill or agent page, and its Markdown twin ----------

    def card_order(self) -> list:
        """Every skill and agent in the Skills and agents page's order: (group key, group title, id)."""
        if getattr(self, "_card_order", None) is None:
            steps, by = step_of_skill(), self.by
            ids = [x for g in self.data["groups"] for x in g["ids"]]
            out = []
            for key, title in (("route", "Order of works"), ("memory", "Memory"), ("toolkit", "Toolkit"), ("agents", "Agents")):
                ms = [x for x in ids if kind_of(x, by[x], steps) == key]
                if key == "route":
                    ms.sort(key=lambda x: (steps[x][0], ids.index(x)))
                out += [(key, title, x) for x in ms]
            self._card_order = out
        return self._card_order

    def skill(self, pid: str) -> tuple[str, str]:
        n, by, steps, p = self.by[pid], self.by, self.steps, "../"
        st11 = step_of_skill()
        kind = kind_of(pid, n, st11)
        gname = {"route": "Order of works", "memory": "Memory", "toolkit": "Toolkit", "agents": "Agents"}[kind]
        name = n["label"]
        i = steps.index(pid) if pid in steps else -1
        fam = self.data["families"].get(n["family"], n["family"])
        group = re.sub(r"\s*\(.*\)\s*$", "", n["group"].split(":")[0])
        says, derived = says_and_when(n.get("use", ""))
        when = n.get("when") or derived
        if not n.get("when"):
            print(f"WARN {pid}: no **When to use it:** line in its wiki page; built from the SKILL.md description instead")
        content = read_content(pid)
        meta = content["meta"]
        sample = skill_sample(ROOT / n["path"], meta["sample"]) if meta.get("sample") else ""
        rels = [(t, a, rs) for t, a, rs in (("Comes after", "&larr;", n["after"]), ("Leads to", "&rarr;", n["before"]),
                                             ("Uses", "&rarr;", n["uses"]), ("Used by", "&larr;", n["usedBy"])) if rs]

        def chip(r):
            m = by[r["id"]]
            return (f'<li><a class="nb f-{m["family"]}{" ag" if m["type"] == "agent" else ""}" href="{self.href(r["id"], p)}">'
                    f'<i></i><span><b>{esc(m["label"])}</b><small>{inline(cap(m["blurb"]))}</small></span></a></li>')

        conn = "".join(f'<div><h2>{a} {t} <b>{len(rs)}</b></h2><ul>{"".join(chip(r) for r in rs)}</ul></div>' for t, a, rs in rels)
        tape = ""
        if kind == "route":
            here = st11[pid][0]
            names = [s for s, *_ in FRONT["route_once"] + FRONT["route_loop"]]
            cells = [(f'<span class="{"past" if k < here else "here" if k == here else ""}" title="{esc(s)}">{k}</span>') for k, s in enumerate(names, 1)]
            tape = (f'<div class="tape"><div class="tl"><span>Order of works</span><span><b>step {here}</b> of 11 &middot; '
                    f'<a href="{p}route.html#{st11[pid][2]}">open step {here} &rarr;</a></span></div>'
                    f'<div class="ts">{"".join(cells)}</div></div>')
        if False:
            cells = []
            for k, sid in enumerate(steps):
                cls = "past" if k < i else "here" if k == i else ""
                lab = esc(by[sid]["label"])
                cells.append(f'<a class="{cls}" href="{self.href(sid, p)}" title="{lab}">{k + 1}</a>' if sid in self.built and sid != pid
                             else f'<span class="{cls}" title="{lab}">{k + 1}</span>')
            prev_ = f'<a href="{self.href(steps[i - 1], p)}">&larr; {esc(by[steps[i - 1]]["label"])}</a>' if i > 0 else "<span></span>"
            next_ = f'<a href="{self.href(steps[i + 1], p)}">{esc(by[steps[i + 1]]["label"])} &rarr;</a>' if i + 1 < len(steps) else ""
            tape = (f'<div class="tape"><div class="tl"><span>Order of works</span><span><b>step {i + 1}</b> of {len(steps)}</span></div>'
                    f'<div class="ts">{"".join(cells)}</div><div class="tn">{prev_}{next_}</div></div>')

        back = f'{p}skills.html#g-{kind}'
        crumb = (f'<a href="{p}route.html#{st11[pid][2]}">{st11[pid][0]:02d} {esc(st11[pid][1])}</a>' if kind == "route" else f'<a href="{back}">{esc(gname)}</a>')
        order = self.card_order()
        at = [x for _k, _t, x in order].index(pid)
        pk, _pt, prv = order[at - 1]
        nk, _nt, nxt = order[(at + 1) % len(order)]
        mine = [x for k, _t, x in order if k == kind]
        flip = (f'<nav class="flip" aria-label="Skills and agents, one by one">'
                f'<a class="fp" href="{self.href(prv, p)}" rel="prev" data-key="ArrowLeft"><small>&larr; Previous</small><b>{esc(by[prv]["label"])}</b></a>'
                f'<span class="fc"><b>{esc(gname)}</b><span>{mine.index(pid) + 1} / {len(mine)}</span><small>&larr; &rarr; keys</small></span>'
                f'<a class="fn" href="{self.href(nxt, p)}" rel="next" data-key="ArrowRight"><small>Next &rarr;</small><b>{esc(by[nxt]["label"])}</b></a></nav>')
        h = [f'<main class="page"><div class="back">'
             f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{p}skills.html">Skills and agents</a><span>/</span>{crumb}<span>/</span><span>{esc(name)}</span></nav></div>' + flip]
        h.append(f'<article class="dkt f-{n["family"]}"><div class="haz"></div><div class="band"></div><div class="punch"></div><div class="dkt-h"><div class="no">'
                 + (f'<b>{st11[pid][0]:02d}</b><span>of 11</span>' if kind == "route" else f'<svg class="kib" viewBox="0 0 24 24" aria-hidden="true">{KIND_ICONS[kind]}</svg><span>{esc(n["type"])}</span>')
                 + f'</div><div><div class="eyebrow">{"Step " + format(st11[pid][0], "02d") + " · " + esc(st11[pid][1]) if kind == "route" else esc(gname)}</div><h1>{esc(name)}</h1>'
                 + (f'<div class="plate"><code data-copy="{esc(n["slash"])}" role="button" tabindex="0" title="Copy">{esc(n["slash"])}</code></div>' if n.get("slash") else "")
                 + '</div></div>')
        h.append(f'<p class="lead">{inline(cap(n["blurb"]))}.</p>')
        # where it sits and when to use it on one plate; "not for" as the site's prohibition sign; a checklist you can tick,
        # sharing its ticks with the same skill on the Skills and agents page
        callers = n["usedBy"] if n["type"] == "agent" else []
        called = "".join(f'<a href="{self.href(r["id"], p)}">{esc(by[r["id"]]["label"])}</a>' for r in callers)
        if n.get("role") or when or called:
            h.append('<dl class="orw">' + (f'<dt>Called by</dt><dd class="cby">{called}</dd>' if called else "")
                     + (f'<dt>Where it fits</dt><dd><p>{inline(n["role"])}</p>' + (f'<p class="sub">{inline(n["note"])}</p>' if n.get("note") else "") + "</dd>" if n.get("role") else "")
                     + (f"<dt>When</dt><dd><p>{inline(when)}</p></dd>" if when else "") + "</dl>")
        if n.get("not"):
            h.append(f'<p class="knot"><i aria-hidden="true"></i><b>Not for</b><span>{inline(not_for(n["not"]))}</span></p>')
        h.append('<div class="bx"><span class="lbl">Common questions</span><div class="faq">'
                 + "".join(f"<details><summary>{inline(q)}</summary><p>{inline(a)}</p></details>" for q, a in content["faq"]) + "</div></div>")
        if sample:
            h.append(f'<div class="bx sample"><span class="lbl">{esc(meta.get("sample_title", "Sample"))}</span>'
                     + (f'<p>{inline(meta["sample_note"])}</p>' if meta.get("sample_note") else "") + f"<pre>{esc(sample)}</pre></div>")
        chk = content["checks"]
        h.append(f'<div class="bx kins"><span class="lbl">It\'s working if</span><ul class="check kchk">'
                 + "".join(f'<li><span>{inline(c)}</span></li>' for c in chk[:3]) + '</ul>'
                 + (f'<details class="kmore"><summary>Show all {len(chk)}</summary><ul class="check kchk">'
                    + "".join(f'<li><span>{inline(c)}</span></li>' for c in chk[3:]) + '</ul></details>' if len(chk) > 3 else "") + '</div>')
        h.append(tape + '<div class="tear"></div>' + f'<div class="stub">{conn or "<p>No links to other skills or agents.</p>"}</div>')
        h.append(f'<div class="foot"><span>{esc(n.get("path", ""))}</span>' + (f'<span>old name {esc(n["old"])}</span>' if n.get("old") else "")
                 + f'<a href="{esc(name)}.md">This page as Markdown</a></div></article></main>' + self.foot() + FLIP_JS + COPY_JS)
        page = self.page(f"{name} · Topping Out", cap(n["blurb"]) + ".", DOCKET_CSS, "skills.html", "".join(h), prefix=p,
                         subs=[(back, f"Back to {gname}")])

        md = [f"# {name}", "", f"{cap(n['blurb'])}.", ""]
        if n.get("slash"):
            md += [f"Command: `{n['slash']}`" + (f" (old name `{n['old']}`)" if n.get("old") else ""), ""]
        md += [f"Stage: {fam} · {group}" + ((f" · step {step_of_skill()[pid][0]} of 11 in the order of works ({step_of_skill()[pid][1]})" if pid in step_of_skill() else "")), f"Source: `{n.get('path', '')}`", ""]
        if n.get("role"):
            md += ["## On site", "", n["role"] + (" " + n["note"] if n.get("note") else ""), ""]
        if says:
            md += ["## Say it", "", *[f'- "{s}"' for s in says], ""]
        if when:
            md += ["## When to use it", "", when, ""]
        if n.get("not"):
            md += ["## Not for", "", not_for(n["not"]), ""]
        md += ["## It's working if", "", *[f"- {c}" for c in content["checks"]], ""]
        if sample:
            md += [f"## {meta.get('sample_title', 'Sample')}", ""] + ([meta["sample_note"], ""] if meta.get("sample_note") else []) + ["```", sample, "```", ""]
        md += ["## Common questions", ""]
        for q, a in content["faq"]:
            md += [f"### {q}", "", a, ""]
        if rels:
            md += ["## Connections", ""] + [f"- {t}: " + ", ".join(by[r["id"]]["label"] for r in rs) for t, _, rs in rels] + [""]
        return page, "\n".join(md)


# Search terms the owner chose on purpose (2026-11-02). Each must stay in every place listed, so a
# wording pass cannot quietly drop one. To change this list, ask the owner first (DESIGN.md, Writing).
LOCKED_TERMS = {
    "software factory": ("README lead", "front description", "board kicker"),
    "planner/executor": ("README lead",),
    "Claude Code": ("README lead", "front description"),
}


def check_locked_terms(description: str) -> None:
    """Stop the build before it touches docs/ if a locked search term went missing. `description`: the front page's."""
    places = {"README lead": readme_lead(), "front description": description, "board kicker": FRONT["board_kicker"]}
    missing = [f"'{term}' in the {place}" for term, where in LOCKED_TERMS.items() for place in where
               if term.lower() not in places[place].lower()]
    if missing:
        raise SystemExit("build_site: locked search term missing: " + "; ".join(missing)
                         + ". These were chosen on purpose; ask the owner before changing LOCKED_TERMS.")


def write_raw(out: Path, frames: dict, description: str) -> None:
    """raw/: the pages other scripts build, each opened in a frame or on its own. `frames`: the site page each one shares as."""
    (out / "raw").mkdir(parents=True, exist_ok=True)
    for raw, src in RAW.values():
        if src == RAW["atlas"][1]:
            (out / raw).write_text(atlas_site_copy((ROOT / src).read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(ROOT / src, out / raw)
        # every generated page opens dark first too, also when opened on its own (D23), and in standards mode, not quirks
        text = (out / raw).read_text(encoding="utf-8").replace(OLD_THEME_HEAD, "")
        m = re.search(r"<title>(.*?)</title>", text)
        text = (share_tags(frames[raw], html.unescape(m.group(1)) + " · Topping Out", description) if m else "") + text
        # a phone gets the page's own narrow layout, not a 980px desktop render
        head = THEME_HEAD + ("" if 'name="viewport"' in text else '<meta name="viewport" content="width=device-width,initial-scale=1">')
        # in a frame the page around it has the light switch, and this one follows
        head += '<script>if(self!==top)document.documentElement.classList.add("framed")</script><style>.framed [data-theme-toggle]{display:none!important}</style>'
        if raw in (RAW["board"][0], RAW["commission"][0]):
            head = '<meta charset="utf-8">' + head   # first in the page, so a server that names no encoding can't garble the board
        if not text.lstrip().lower().startswith("<!doctype"):
            text = "<!doctype html>" + head + text
        else:
            text = text.replace(">", ">" + head, 1)
        (out / raw).write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    print("The site is built by scripts/build_docs.py: --out <a new folder> for a preview, --live for docs/. It takes its drawings from here.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
