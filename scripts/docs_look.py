"""How the pages built by build_docs.py look and move: the menu, the reading page, search, the tower of lessons.

The colours, the fonts, the hoist and everything on the front page that moves come from build_site.py.
"""

CSS = r"""
/* small brown words on the light ground, a shade darker than the brand's own brown so they read well */
:root{--brand-ink:#855A00;--ink-3:#5C6468}:root[data-theme="dark"]{--brand-ink:var(--brand)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--brand-ink:var(--brand)}}

/* ---------- the menu ---------- */
.skip{position:absolute;left:-9999px;top:0;z-index:99;background:#FBB401;color:#101316;padding:10px 14px;font-weight:700}
.skip:focus{left:8px;top:8px}
.find{display:flex;align-items:center;gap:9px;margin:14px 14px 4px;padding:9px 10px;border:1.5px solid var(--line);background:var(--ground);color:var(--ink-3);font:500 14px/1 "Public Sans",system-ui,sans-serif;cursor:pointer;text-align:left}
.find:hover{border-color:var(--ink);color:var(--ink)}
.find svg{flex:none;width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:2}
.find kbd{margin-left:auto;font:600 10px/1 "Martian Mono",ui-monospace,monospace;border:1px solid var(--line);padding:4px 5px;color:var(--ink-3)}
.plan{overflow:hidden}
.menu{flex:1;min-height:0;overflow:auto;padding:6px 0 18px;scrollbar-width:thin;scrollbar-color:transparent transparent}
.menu:hover,.menu:focus-within{scrollbar-color:var(--line) transparent}
.plan .tblock{flex:none}
.ml{list-style:none;margin:0;padding:0}
.mg h2{margin:0;padding:17px 18px 6px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.13em;text-transform:uppercase;color:var(--ink-3)}
.it{display:flex;align-items:baseline;gap:9px;padding:6px 14px;border-left:4px solid transparent;text-decoration:none;font:500 14.5px/1.35 "Public Sans",system-ui,sans-serif;color:var(--ink-2)}
.it b{flex:none;width:15px;font:800 17px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--ink-3)}
.it:hover{color:var(--ink);background:var(--panel-2)}
.it[aria-current]{background:var(--ground);border-left-color:var(--hivis);color:var(--ink);font-weight:700}
.it[aria-current] b{color:var(--brand-ink)}
/* a lesson you have finished has its floor in the menu too */
.menu .up>.it::after{content:"";flex:none;align-self:center;margin-left:auto;width:16px;height:8px;background:repeating-linear-gradient(90deg,#FBB401 0 4px,#101316 4px 5px);border:1.5px solid #101316;outline:1px solid var(--line)}
.menu .subs{padding:0 0 9px}
.menu .subs a{padding:5px 14px 5px 48px;font:500 13px/1.35 "Public Sans",system-ui,sans-serif}
.mbar .find{margin:0 0 0 auto;padding:9px;border:2px solid var(--ink);background:var(--ground);color:var(--ink)}
.mbar .find span{display:none}
.mbar .mb{margin-left:0!important}
.mbar a.mb{flex:none;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;padding:11px;border:2px solid #101316;background:var(--hivis);color:#101316;text-decoration:none}
/* a place you are sent to starts below the header, also when the letters are set larger */
@media (max-width:900px){html{scroll-padding-top:3.9rem}}
@media (min-width:901px){.mbar .find{display:none}}
@media (max-width:900px){.find kbd{display:none}}

/* ---------- a page to read ---------- */
.doc{display:grid;grid-template-columns:minmax(0,720px) minmax(0,300px);column-gap:64px;padding:46px 56px 0;max-width:1196px;margin:0 auto}
.dh,.dc,.pn{grid-column:1;min-width:0}
.dsign{grid-column:2;grid-row:1;align-self:end;padding-bottom:10px}
.dsign .hsign{margin:0}
/* the tower's letters: the headings' face, so a floor can be read at the size the lessons show it */
.topout .fl text{font:800 19px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.035em;transform:translateY(2.4px)}.topout .fl text.tnn{font-size:18px}
.dside{grid-column:2;min-width:0}
.dk{margin:0 0 12px;font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.11em;text-transform:uppercase;color:var(--brand-ink)}
.dk a{text-underline-offset:4px}
.dh h1{margin:0;font:800 clamp(40px,5vw,62px)/.94 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;text-transform:uppercase;letter-spacing:.004em;text-wrap:balance;overflow-wrap:anywhere}
.doc.skill .dh h1{text-transform:none}
.dl{margin:18px 0 0;font-size:19px;line-height:1.55;color:var(--ink-2);text-wrap:pretty}
.dm{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:18px 0 0;padding:0 0 16px;border-bottom:2px solid var(--ink);font:500 12px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.dm button,.dm a{margin-left:auto;font:600 11.5px/1 "Martian Mono",ui-monospace,monospace;padding:8px 10px;border:1.5px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer;text-decoration:none}
.dm a{margin-left:0}
.dm button:hover,.dm a:hover{border-color:var(--ink)}
.dc{font-size:16.5px;line-height:1.66}
.dc>:first-child{margin-top:30px}
.dc h2{margin:52px 0 14px;font:800 32px/1.08 "Big Shoulders Display","Arial Narrow",Impact,sans-serif;letter-spacing:.01em;scroll-margin-top:24px;text-wrap:balance}
.dc h2 a{text-decoration:none}.dc h2 a:hover{text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:3px;text-underline-offset:5px}
.dc h2 small{font:600 13px/1 "Martian Mono",ui-monospace,monospace;color:var(--ink-3);margin-left:4px}
.dc h3{margin:30px 0 6px;font:700 18px/1.35 "Public Sans",system-ui,sans-serif;scroll-margin-top:24px}
.dc p{margin:0 0 16px;text-wrap:pretty}
.dc ul,.dc ol{margin:0 0 18px;padding-left:22px}
.dc li{margin:0 0 8px}.dc li::marker{color:var(--brand);font-weight:700}
.dc p a,.dc li a,.dc td a,.dc dd a,.dl a{text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}
.dc p a:hover,.dc li a:hover,.dc td a:hover,.dc dd a:hover,.dl a:hover{background:var(--hivis);color:#101316}
.dc table{width:100%;border-collapse:collapse;margin:20px 0 26px;font-size:15.5px;line-height:1.5}
.dc th{padding:0 18px 8px 0;border-bottom:2px solid var(--ink);text-align:left;font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;letter-spacing:.06em;color:var(--ink-3)}
.dc th code{background:none;padding:0;color:inherit}
.dc td{padding:12px 18px 12px 0;border-bottom:1px solid var(--line);vertical-align:top}
.dc td:first-child{font-weight:600}.dc .c2 td:first-child{width:38%}.dc .c3 td:first-child{width:25%}.dc .ls td:last-child{white-space:nowrap}
.dc th:last-child,.dc td:last-child{padding-right:0}

/* a command or a line to paste */
.cbox{margin:16px 0 22px;border:1px solid #101316;background:#101316;color:#F4F4EF}
:root[data-theme="dark"] .cbox{border-color:var(--line);background:#0A0C0E}
.cbh{display:flex;align-items:center;justify-content:space-between;padding:6px 6px 6px 14px;border-bottom:1px solid #2A3036;font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;color:#9AA3AB}
.cbh button{font:600 11.5px/1 "Martian Mono",ui-monospace,monospace;padding:8px 11px;border:1.5px solid #3A4046;background:#1B2024;color:#F4F4EF;cursor:pointer}
.cbh button:hover{background:#FBB401;color:#101316;border-color:#FBB401}
.cbox :focus-visible{outline:3px solid #FBB401;outline-offset:2px}
.cbox pre{margin:0;padding:14px 16px 16px;overflow-x:auto;font:500 13.5px/1.65 "Martian Mono",ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.cbox pre code{font:inherit;background:none;padding:0;color:inherit}
.cbox pre i{font-style:normal;color:#FBB401}
.cbox.paste{box-shadow:5px 5px 0 #FBB401;margin-right:5px}

/* a note: a small site sign with the word on its band */
.note{margin:20px 0 24px;border:1.5px solid var(--line);background:var(--panel)}
.note>b{display:inline-block;margin:-1.5px 0 0 -1.5px;padding:6px 12px 5px;font:800 14px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.08em;text-transform:uppercase;border:1.5px solid #101316}
.dc .note p{margin:0;padding:9px 16px 13px;font-size:15.5px;line-height:1.55}
.note.s-blue>b{background:#1F5FA8;color:#fff}.note.s-green>b{background:#1E7B4A;color:#fff}.note.s-yellow>b{background:#FBB401;color:#101316}

/* a picture, or two side by side */
.pics{display:flex;flex-wrap:wrap;gap:18px;margin:16px 0 24px}
.pics figure{margin:0;flex:0 1 auto;min-width:0;max-width:100%}.pics figure:nth-last-child(2):first-child,.pics figure:nth-last-child(2):first-child+figure{flex:1 1 260px}
.pics img{display:block;max-width:100%;height:auto;border:2px solid var(--ink)}
.pics figcaption{margin-top:7px;font-size:13.5px;line-height:1.45;color:var(--ink-3)}

/* numbered steps on a drawn line */
.dc .steps{list-style:none;margin:22px 0 8px;padding:0}
.steps>li{position:relative;margin:0!important;padding:1px 0 26px 58px}
.steps>li:not(:last-child)::before{content:"";position:absolute;left:18px;top:44px;bottom:6px;width:2px;background:repeating-linear-gradient(var(--ink-3) 0 6px,transparent 6px 11px)}
.sn{position:absolute;left:0;top:0;width:38px;height:38px;display:grid;place-items:center;background:var(--hivis);color:#101316;border:2px solid #101316;font:800 23px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.steps h3{margin:6px 0 8px;font-size:19px}
.steps li li{margin:0 0 6px}

/* the crew, each with its hat */
.dc .who{list-style:none;margin:18px 0 26px;padding:0;display:grid;grid-template-columns:1fr 1fr;border:2px solid var(--ink);background:var(--panel)}
.who li{display:grid;grid-template-columns:50px minmax(0,1fr);gap:0 14px;margin:0!important;padding:16px 16px 17px}
.who li:nth-child(even){border-left:2px solid var(--ink)}.who li:nth-child(n+3){border-top:2px solid var(--ink)}
.who .ri{width:50px;height:50px;padding:3px;background:#F4F4EF;border:1.5px solid #101316}.who .you .ri{background:#FBB401;padding:6px}
.who b{font:800 22px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.02em;text-transform:uppercase}
.dc .who p{margin:5px 0 0;font-size:15px;line-height:1.5;color:var(--ink-2)}

/* the steps beside the page, to tick off */
.ticks ol{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}
.ticks li{display:grid;grid-template-columns:20px minmax(0,1fr);gap:0 11px;padding:9px 0 10px;border-bottom:1px solid var(--line);font-size:14.5px;line-height:1.4}
.ticks input{width:20px;height:20px;margin:0;accent-color:#1E7B4A;cursor:pointer}
.ticks a{display:grid;grid-template-columns:17px minmax(0,1fr);color:var(--ink);text-decoration:none}
.ticks a:hover{text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}
.ticks a b{font:800 18px/1.1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;color:var(--brand-ink)}
.ticks input:checked+a{color:var(--ink-3)}
.steps>li.done .sn{background:#1E7B4A;color:#fff}

/* what you type, and what it answers */
.chat{margin:16px 0 24px;padding:14px 18px 8px;border:1.5px solid var(--line);background:var(--panel);font-size:15.5px;line-height:1.55}
.chl{display:block;margin:0 0 6px;font:600 10.5px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.cm{display:grid;grid-template-columns:40px minmax(0,1fr);gap:0 12px;padding:10px 0;border-top:1px solid var(--line-2)}
.chl+.cm{border-top:0}
.cm .ri{width:40px;height:40px;margin-top:-6px}
.cm div>b{font:700 13px/1.3 "Public Sans",system-ui,sans-serif;color:var(--ink-3)}
.dc .cm p{margin:2px 0 4px}
.cm.you p{font-weight:600}
.cm.you .ri{margin-top:-1px;padding:3px;background:#FBB401;border:1.5px solid #101316;outline:1px solid var(--line)}

/* ---------- the tower of lessons ---------- */
.ds{position:sticky;top:26px;padding-top:28px}
.dst{display:flex;justify-content:space-between;align-items:baseline;margin:0 0 8px;font:600 11.5px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.dst b{font:800 20px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.02em;color:var(--ink)}
.dsn{margin:12px 0 0;font-size:13px;line-height:1.5;color:var(--ink-3)}
.ds .topout{border-bottom:3px solid var(--ink)}
.topout .fl.land{animation:fl-land .7s cubic-bezier(.4,0,.4,1) both}
@keyframes fl-land{0%{transform:translateY(-90px)}80%{transform:translateY(2px)}100%{transform:none}}
.ds .topout.pre .fl:not(.on) .gl{fill:var(--ground)}
.topout .fl.here .pl{fill:var(--panel)}.topout.pre .fl.here:not(.on) .gl{stroke:var(--brand);stroke-width:2}
.topout.pre .fl.here:not(.on) text{fill:var(--brand)}
@media (prefers-reduced-motion:reduce){.topout .fl.land{animation:none}}
.floor{margin:56px 0 0;border:3px solid var(--ink);background:var(--panel)}
.floor .haz{height:12px}
.fb{padding:20px 24px 22px}
.dc .floor h2{margin:0 0 6px;font-size:30px}
.dc .floor p{margin:0 0 14px}.dc .floor .fa{display:flex;flex-wrap:wrap;gap:10px;margin:0}
.dc .floor .btn{text-decoration:none}.dc .floor .btn.main:hover{background:#FFC633;color:#101316}.dc .floor .btn:not(.main):hover{background:var(--panel-2);color:var(--ink)}
.floor.done .btn.main{background:transparent;color:var(--ink);border-color:var(--line)}
.floor.done .btn:not(.main){background:var(--hivis);border-color:#101316;color:#101316}
.pn{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:44px 0 0}
.pn a{display:block;padding:14px 18px 15px;border:2px solid var(--line);text-decoration:none;background:var(--panel)}
.pn a:hover{border-color:var(--ink)}
.pn small{display:block;margin-bottom:4px;font:600 11px/1.3 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.pn b{font:700 16.5px/1.3 "Public Sans",system-ui,sans-serif}.pn .next{text-align:right;grid-column:2}
footer.site-foot a{text-underline-offset:4px}

/* ---------- drift, drawn ---------- */
.plumb{margin:22px 0 28px;border:2px solid var(--ink);background:var(--panel);--glass:#BCCED6;--mul:rgba(16,19,22,.22);--tk:#101316}
:root[data-theme="dark"] .plumb{--glass:#22333C;--mul:rgba(231,234,229,.16);--tk:#8A938D}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .plumb{--glass:#22333C;--mul:rgba(231,234,229,.16);--tk:#8A938D}}
.plumb svg{display:block;width:100%;height:auto}
.plumb .gl{fill:var(--glass)}.plumb .ml{stroke:var(--mul);stroke-width:1.2}.plumb .sl,.plumb .col{fill:var(--tk)}
.plumb .pt{fill:#FBB401;stroke:#101316;stroke-width:1.2}.plumb text{font:700 12px/1 "Martian Mono",ui-monospace,monospace;fill:#101316}
.plumb .gnd{stroke:var(--ink);stroke-width:3}.plumb .str{stroke:var(--brand);stroke-width:2}.plumb .bob{fill:#C42B1C;stroke:#101316;stroke-width:1.5}.plumb .arm{fill:#FBB401;stroke:#101316;stroke-width:1.5}
.plumb .pf{transform:translate(var(--x),0);transition:transform .45s cubic-bezier(.4,0,.3,1),opacity .25s}
.plumb .pf.off{transform:translate(var(--x),-46px);opacity:0}
.plumb .man{transition:transform .45s}.plumb .lm{stroke:var(--ink)}.plumb .lg{fill:#2B3A55}:root[data-theme="dark"] .plumb .lg{fill:#8191AE}
.pcap{display:grid;grid-template-columns:1fr 1fr;border-top:2px solid var(--ink)}
.dc .pcap p{margin:0;padding:12px 18px 13px;font-size:14.5px;line-height:1.45;color:var(--ink-2)}.pcap p+p{border-left:2px solid var(--ink)}
.pcap b{display:block;color:var(--ink);font-size:15.5px}
.pctl{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:4px 14px;align-items:center;padding:13px 18px 14px;border-top:2px solid var(--ink);background:var(--panel-2)}
.pctl label{font-weight:700;font-size:15px}
.pctl input{width:100%;accent-color:#FBB401;height:24px;cursor:pointer}
.pctl output{font:800 26px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif;min-width:16px;text-align:right}
.dc .pctl p{grid-column:1/-1;margin:0;font-size:14.5px;color:var(--ink-2);min-height:1.6em}
@media (prefers-reduced-motion:reduce){.plumb .pf,.plumb .man{transition:none}}

/* ---------- a skill, and the list of them ---------- */
.works{list-style:none;padding:0!important}
.works li{position:relative;padding:0 0 0 34px;margin:0 0 11px!important}
.works li::before{content:"";position:absolute;left:0;top:3px;width:20px;height:20px;background:#1E7B4A;border:1.5px solid #101316}
.works li::after{content:"";position:absolute;left:5px;top:8px;width:10px;height:5px;border:solid #fff;border-width:0 0 2.5px 2.5px;transform:rotate(-45deg)}
.dc details{border-top:1px solid var(--line)}.dc details:last-of-type{border-bottom:1px solid var(--line)}
.dc summary{padding:13px 0;font-weight:700;cursor:pointer;list-style:none;display:flex;gap:12px}
.dc summary::-webkit-details-marker{display:none}
.dc summary::before{content:"+";flex:none;width:14px;font:700 17px/1.45 "Martian Mono",ui-monospace,monospace;color:var(--brand)}
.dc details[open] summary::before{content:"\2212"}
.dc details p{padding-left:26px}
.dc details+p:not(.chg){margin-top:24px}.dc summary i{margin-left:.35em;font-style:normal;font-weight:400}.dc p.chg{padding:13px 0 13px 26px;margin:0;border-top:1px solid var(--line)}
.say q{font-style:italic}
.fits{display:grid;grid-template-columns:auto minmax(0,1fr);gap:9px 22px;margin:0}
.fits dt{font-weight:700}.fits dd{margin:0}
.dc .rows{list-style:none;padding:0;border-top:2px solid var(--ink)}
.rows li{margin:0!important;border-bottom:1px solid var(--line)}
.dc .rows a{display:grid;grid-template-columns:220px minmax(0,1fr);gap:4px 18px;padding:11px 6px 11px 0;text-decoration:none;font-size:15px;line-height:1.5}
.dc .rows a:hover{background:var(--panel-2);color:var(--ink)}
.sk,.nb{white-space:nowrap}
.rows b{font:600 13px/1.6 "Martian Mono",ui-monospace,monospace;overflow-wrap:anywhere}.rows span{color:var(--ink-2)}
.wide{width:min(1080px,calc(100vw - 268px - 112px))}
.wide iframe,.piece>iframe{display:block;width:100%;border:3px solid var(--ink);background:var(--panel)}
iframe.tall{height:760px}

/* ---------- a drawing, or something to press, across the page ---------- */
.piece{grid-column:1/-1;min-width:0;margin:34px 0 0}
.piece+.dc>:first-child{margin-top:34px}
.piece>*{min-width:0}
.piece .rvmore,.piece .rvmore span,.piece .rvi span,.piece .rvret span,.piece .fl.top .flw{color:var(--brand-ink)}.piece a.rps{color:#101316}.piece .st-red{background:#CE3A26}.piece .kc-count i{color:#5F666A}
@media (max-width:760px){.piece .fl.top .flw{color:#FBB401}:root[data-theme="dark"] .piece .fl.top .flw{color:var(--ground)}}
@media (max-width:760px) and (prefers-color-scheme:dark){:root:not([data-theme="light"]) .piece .fl.top .flw{color:var(--ground)}}

/* ---------- search ---------- */
.fd{width:min(660px,94vw);max-height:78vh;margin:9vh auto auto;padding:0;border:3px solid var(--ink);background:var(--panel);color:var(--ink);box-shadow:8px 8px 0 rgba(16,19,22,.45)}
.fd[open]{display:flex;flex-direction:column}
.fd::backdrop{background:rgba(16,19,22,.62)}
.fd .haz{height:8px;flex:none}
.fd input{flex:none;width:100%;padding:17px 20px;border:0;border-bottom:2px solid var(--ink);background:var(--panel);color:var(--ink);font:500 18px/1.3 "Public Sans",system-ui,sans-serif;outline:0}
.fd ul{list-style:none;margin:0;padding:6px 0;overflow:auto}
.fd li a{display:block;padding:10px 20px 11px;text-decoration:none;border-left:5px solid transparent}
.fd li[aria-selected="true"] a{background:var(--ground);border-left-color:var(--hivis)}
.fd li small{float:right;margin-left:12px;font:600 10.5px/1.8 "Martian Mono",ui-monospace,monospace;color:var(--ink-3)}
.fd li b{font-size:16px}.fd li b i{font-style:normal;font-weight:500;color:var(--ink-2)}
.fd li p{margin:3px 0 0;font-size:14px;line-height:1.45;color:var(--ink-2);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.fd mark{background:#FBB401;color:#101316;padding:0 1px}
.fd .fn{margin:0;padding:12px 20px;font-size:14px;color:var(--ink-3)}

@media print{.plan,.mbar,.dside,.dsign,.pn,.floor,.skip,.dm button,.cbh button{display:none!important}.site,.doc{display:block!important}.doc{max-width:none;padding:0}
 .cbox,.cbox pre i{background:#fff;color:#000}.steps>li,.cbox,.pics,.chat{break-inside:avoid}}
/* a step's own box: only where there is no room for the list beside the text */
.tk{display:none;align-items:center;gap:9px;margin:4px 0 0;padding:7px 13px 7px 10px;border:2px solid var(--ink);background:var(--panel);font:600 12px/1.2 "Martian Mono",ui-monospace,monospace;cursor:pointer}
.tk input{width:19px;height:19px;margin:0;accent-color:#FBB401;cursor:pointer}
.steps li.done .tk{background:#FBB401;border-color:#101316;color:#101316}
@media (max-width:1280px){.ticks{display:none}.tk{display:inline-flex}.wide{width:100%}.doc{grid-template-columns:minmax(0,760px);padding:38px 44px 0;max-width:848px}
 .dsign{grid-column:1;grid-row:auto;padding:20px 0 0}.dside{grid-column:1;order:1}.pn{order:2}.ds{position:static;max-width:420px;padding-top:34px}}
@media (max-width:640px){.doc{padding:26px 18px 0}.dl{font-size:17.5px}.dc{font-size:16px}.dc h2{font-size:28px;margin-top:42px}
 .dc table,.dc tbody,.dc tr,.dc td{display:block;width:auto!important}.dc thead{position:absolute;left:-9999px}
 .dc tr{padding:12px 0;border-bottom:1px solid var(--line)}.dc table{border-top:2px solid var(--ink)}
 .dc td{padding:0 0 7px;border:0;white-space:normal!important}.dc td+td{display:grid;grid-template-columns:104px minmax(0,1fr);gap:10px;font-size:15px}
 .dc td+td::before{content:attr(data-th);font:600 10.5px/1.6 "Martian Mono",ui-monospace,monospace;color:var(--ink-3);padding-top:2px}
 .steps>li{padding-left:0}.steps>li::before{display:none}.steps h3{padding:6px 0 0 50px;min-height:38px}
 .pn{grid-template-columns:1fr}.pn>span{display:none}.pn .next{grid-column:1;text-align:left}
 .pcap{grid-template-columns:1fr}.pcap p+p{border-left:0;border-top:1px solid var(--line)}
 .dc .who{grid-template-columns:1fr}.who li:nth-child(even){border-left:0}.who li:nth-child(n+2){border-top:2px solid var(--ink)}
 .dc .rows a{grid-template-columns:1fr}.fits{grid-template-columns:1fr;gap:2px}.fits dd{margin-bottom:10px}.fb{padding:16px 16px 18px}}
"""

FRONT_LOOK = r"""
.board .sub b{font:600 .92em "Martian Mono",ui-monospace,monospace;color:var(--brand)}
/* the Superintendent is an Orca bot: said right under the headline, and under its portrait */
.orcab{display:inline-grid;grid-template-columns:46px minmax(0,1fr);align-items:stretch;margin:17px 0 0;border:2px solid var(--ink);background:var(--panel);color:var(--ink);text-decoration:none;box-shadow:4px 4px 0 var(--hivis)}
.orcab:hover{background:var(--hivis);color:#101316}
.orcab img{display:block;width:46px;height:100%;min-height:46px;object-fit:contain;padding:5px;background:#F4F4EF;border-right:2px solid var(--ink)}
.orcab span{padding:7px 14px 7px 12px}
.orcab b{display:block;font:800 21px/1.05 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.015em;text-transform:uppercase}
.orcab small{display:block;margin-top:3px;font:500 13px/1.35 "Public Sans",system-ui,sans-serif}
.sw-tag{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);display:flex;align-items:center;gap:8px;padding:4px 11px 4px 5px;background:#FBB401;color:#101316;border:2px solid #101316;font:800 18px/1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.03em;text-transform:uppercase;white-space:nowrap}
.sw-tag img{width:22px;height:22px;background:#F4F4EF;border:1.5px solid #101316}
@media (max-width:640px){.sw-tag{bottom:10px;gap:4px;padding:3px 5px 3px 3px;font-size:13px;letter-spacing:.01em}.sw-tag img{width:15px;height:15px;border-width:1px}}
.ogh{margin:13px 0 0;font-size:14px;line-height:1.4}.ogh svg{width:14px;height:14px;margin-right:7px;vertical-align:-2px}
.ogh{display:flex;flex-wrap:wrap;gap:7px 20px}.ogh a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}.ogh a:hover{background:var(--hivis);color:#101316}
#start-it{padding-top:24px}
.bef{margin:0 0 18px;font-size:15px;color:var(--ink-2)}.bef a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}.bef a:hover{background:var(--hivis);color:#101316}
.tsteps.three{grid-template-columns:repeat(3,minmax(0,1fr));gap:10px 26px}
.tplate .tb button{margin:-4px -6px -4px auto;padding:7px 9px;border:1.5px solid #3A4046;background:#1B2024;color:#F4F4EF;font:600 11px/1 "Martian Mono",ui-monospace,monospace;letter-spacing:0;text-transform:none;cursor:pointer}
.tplate .tb button:hover{background:#FBB401;color:#101316;border-color:#FBB401}
.tplate .tdo{margin:0;padding:13px 16px 14px;font:600 12.5px/1.6 "Martian Mono",ui-monospace,monospace;color:#C9CFD4}
.tplate .tdo kbd{display:inline-block;padding:3px 8px;border:1.5px solid #3A4046;background:#1B2024;color:#FBB401;font:inherit;white-space:nowrap}
.tplate .tdo kbd{margin:2px 0}.tplate .tb.two{border-top:2px dashed #2A3036}.tplate .tb.two span{margin-left:4px}
.tsteps.three .tplate q{font-size:12.5px}.tsteps.three .tplate q.big,.closer .tplate q.big{font-size:22px;padding-top:4px}
.tsteps .tcap a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--hivis);text-decoration-thickness:2px;text-underline-offset:4px}
@media (max-width:1100px){.tsteps.three{grid-template-columns:minmax(0,1fr)}}
/* the lessons, as floors you can walk into */
.less{list-style:none;margin:22px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(4,auto);grid-auto-flow:column;column-gap:34px;border-top:3px solid var(--ink)}
.less li{border-bottom:1.5px solid var(--line)}
.less a{display:grid;grid-template-columns:52px minmax(0,1fr) auto;align-items:start;gap:0 14px;padding:15px 10px 15px 4px;text-decoration:none}
.less a:hover{background:var(--panel)}
.less .ln{width:46px;height:46px;display:grid;place-items:center;border:2px solid var(--ink);font:800 29px/1 "Big Shoulders Stencil Display","Big Shoulders Display",sans-serif}
.less a:hover .ln{background:#FBB401;color:#101316;border-color:#101316}
.less .lt b{display:block;font:800 23px/1.1 "Big Shoulders Display","Arial Narrow",sans-serif;letter-spacing:.01em}
.less .lt span{display:block;margin-top:3px;font-size:15px;line-height:1.45;color:var(--ink-2)}
.less .up .ln{background:#FBB401;color:#101316;border-color:#101316}
.less .up a::after{content:"Floor up";font:600 11px/1 "Martian Mono",ui-monospace,monospace;color:var(--brand-ink)}
@media (max-width:1000px){.less{grid-template-columns:1fr;grid-template-rows:none;grid-auto-flow:row}}
.reg-set{display:block!important}
/* on the front page's tower the lessons you have finished have their lights on */
.topout .fl.mine .gl{fill:#FBB401;opacity:.62}
.topout .fl.mine .ml{stroke:rgba(16,19,22,.5)}
/* the last block: what to do on the left, the tower on the right */
.closer .clh{grid-column:1;margin-bottom:24px}.closer h2{font-size:clamp(40px,4.3vw,60px)}
.closer .cldo{justify-content:flex-start;gap:26px}
.closer .clside{grid-column:2;grid-row:1/3;justify-content:flex-end}
.closer .clgo{margin:0}.closer .clgo a{padding:13px 15px 12px;font-size:12px}.closer .clgo a.main{background:#FBB401;color:#101316;border-color:#101316}.closer .clgo a.main:hover{background:var(--ink);color:var(--ground)}
@media (max-width:1100px){.closer .clside{grid-column:1;grid-row:auto}}
"""

_LEAN = (0, 3, 7, 13, 20, 29, 39, 51)
_TRUE = (0, 2, -1, 1, -2, 1, 2, 0)


def _floors(x0: int, off: tuple) -> str:
    out = []
    for k, dx in enumerate(off, 1):
        y = 292 - 31 * k
        out.append(f'<g class="pf" data-n="{k}" style="--x:{dx}px"><rect class="gl" x="{x0}" y="{y}" width="132" height="31"/>'
                   f'<path class="ml" d="{"".join(f"M{x} {y + 4}v27" for x in range(x0 + 48, x0 + 126, 17))}"/><rect class="sl" x="{x0 - 4}" y="{y}" width="140" height="4"/>'
                   f'<rect class="col" x="{x0}" y="{y}" width="5" height="31"/><rect class="col" x="{x0 + 127}" y="{y}" width="5" height="31"/>'
                   f'<rect class="pt" x="{x0 + 12}" y="{y + 9}" width="22" height="17"/><text x="{x0 + 23}" y="{y + 21.8}" text-anchor="middle">{k}</text></g>')
    return "".join(out)


PLUMB = ('<figure class="plumb" id="plumb"><svg viewBox="0 0 720 318" role="img" aria-label="Two towers of eight floors. In the left one each floor is set a little to the side of the floor below, and the top hangs far out. '
         'In the right one each floor is set against a plumb line, and the tower stands straight">'
         + _floors(92, _LEAN)
         # the visitor under the leaning side, looking up
         + '<g class="man" transform="translate(268 249)"><rect class="lg" x="7" y="30" width="4" height="13"/><rect class="lg" x="13" y="30" width="4" height="13"/><rect x="5.5" y="16.5" width="13" height="15" rx="2" fill="#FBB401" stroke="#101316" stroke-width="1.4"/>'
         '<path class="lm" d="M7 18L3.5 29M17 18l3.500 11" stroke-width="2.6" stroke-linecap="round"/><g transform="rotate(-24 12 14)"><circle cx="12" cy="11" r="4.2" fill="#E7B48F" stroke="#101316"/><path d="M6.600 9.600a5.400 5.200 0 0 1 10.800 0h1.700v1.700H4.900V9.600z" fill="#F4F4EF" stroke="#101316"/></g></g>'
         + _floors(446, _TRUE)
         # the plumb line: it hangs from its own arm, not from the tower
         + '<path class="arm" d="M404 292V18h34v7h-27v267z"/><path class="str" d="M434 25V262"/><path class="bob" d="M428 262h12l-2 13-4 9-4-9z"/><path class="gnd" d="M0 293.500H720"/></svg>'
         '<figcaption class="pcap"><p><b>Measured from the floor below</b>Every job trusts the one before it.</p><p><b>Measured from a line that doesn&rsquo;t move</b>Every job goes back to your words.</p></figcaption>'
         '<div class="pctl"><label for="plumb-n">Jobs done</label><input id="plumb-n" type="range" min="1" max="8" step="1" value="8"><output for="plumb-n">8</output>'
         '<p aria-live="polite">Every floor on the left was only a little off the one below.</p></div></figure>')

JS = r"""
(function(){"use strict";
var doc=document,root=doc.documentElement,up=doc.body.getAttribute("data-base")||"",calm=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;
function all(q,from){return [].slice.call((from||doc).querySelectorAll(q))}

if(/Mac|iPhone|iPad/.test(navigator.platform))all(".find kbd").forEach(function(k){k.textContent="\u2318 K"});

/* ---- copy ---- */
function copy(t){return navigator.clipboard&&window.isSecureContext?navigator.clipboard.writeText(t).catch(function(){return byhand(t)}):byhand(t)}
function byhand(t){var a=doc.createElement("textarea");a.value=t;a.style.cssText="position:fixed;opacity:0";doc.body.appendChild(a);a.select();var ok=false;try{ok=doc.execCommand("copy")}catch(e){}a.remove();return ok?Promise.resolve():Promise.reject()}
doc.addEventListener("click",function(e){var el=e.target.closest&&e.target.closest("[data-copytext],[data-copypage]");if(!el)return;
 var t=el.hasAttribute("data-copypage")?doc.getElementById("page-md").textContent.replace(/<\\\//g,"</"):el.getAttribute("data-copytext"),was=el.getAttribute("data-was")||el.textContent;el.setAttribute("data-was",was);
 function say(w){el.textContent=w;clearTimeout(el._t);el._t=setTimeout(function(){el.textContent=was},1500)}copy(t).then(function(){say("Copied")},function(){say("Select it and copy")})});

/* ---- the menu opens where you are ---- */
(function(){var p=doc.querySelector(".menu"),c=p&&p.querySelector(".it[aria-current]");if(!c)return;var y=c.getBoundingClientRect().top-p.getBoundingClientRect().top;if(y>p.clientHeight*.6)p.scrollTop=y-p.clientHeight*.3})();

/* ---- the tower: a floor for each lesson you finish, kept in this browser ---- */
var KEY="to-floors",lessons=all(".menu [data-floor]").map(function(e){return e.getAttribute("data-floor")});
function mine(){try{var a=JSON.parse(localStorage.getItem(KEY)||"[]");return lessons.filter(function(p){return a.indexOf(p)>=0})}catch(e){return []}}
function keep(a){try{localStorage.setItem(KEY,JSON.stringify(a))}catch(e){}}
var tower=doc.querySelector(".dside .topout"),panel=doc.getElementById("floor"),here=panel&&panel.getAttribute("data-lesson");
function show(landed){var m=mine(),left=lessons.length-m.length;
 all(".menu [data-floor],.less [data-floor]").forEach(function(e){e.classList.toggle("up",m.indexOf(e.getAttribute("data-floor"))>=0)});
 all(".closer .fl[data-floor]").forEach(function(e){e.classList.toggle("mine",m.indexOf(e.getAttribute("data-floor"))>=0)});
 var front=doc.querySelector(".closer [data-tower-note]");if(front){front._was=front._was||front.textContent;front.textContent=!m.length?front._was:left?m.length+" of "+lessons.length+" floors are yours. Their lights are on.":"All "+lessons.length+" floors are yours. Topped out."}
 if(!tower)return;tower.classList.add("pre");
 all(".fl",tower).forEach(function(f){var p=f.getAttribute("data-floor");f.classList.toggle("on",m.indexOf(p)>=0);f.classList.toggle("here",p===here);f.classList.remove("land");
  if(p===landed){void f.getBoundingClientRect();f.classList.add("land")}});
 setTimeout(function(){tower.classList.toggle("go",mine().length===lessons.length)},landed&&!calm?800:0);
 all("[data-count]").forEach(function(e){e.textContent=m.length+" of "+lessons.length});
 var note=doc.querySelector(".dside [data-tower-note]");if(note){note._was=note._was||note.textContent;note.textContent=left?note._was:"Topped out. Every lesson is done."}
 var on=m.indexOf(here)>=0,n=lessons.indexOf(here)+1,b=panel.querySelector("[data-up]"),s=panel.querySelector("[data-say]");panel.classList.toggle("done",on);
 b.textContent=on?"Take floor "+n+" down":"Put up floor "+n;
 s.textContent=on?(left?"Floor "+n+" is up. "+(left===1?"One more and it tops out.":left+" to go before it tops out."):"Topped out. All eight floors are up, and the last beam is on."):"Finished this lesson? Put its floor up. The crane does the rest."}
if(panel)panel.querySelector("[data-up]").addEventListener("click",function(){var m=mine(),k=m.indexOf(here);if(k>=0)m.splice(k,1);else m.push(here);keep(m);show(k<0?here:"");
 if(k<0&&tower){var r=tower.getBoundingClientRect();if(r.bottom<80||r.top>innerHeight-120)tower.scrollIntoView({block:"center",behavior:calm?"auto":"smooth"})}});
if(lessons.length)show();

/* ---- the numbered steps of a page, ticked off as you go, kept in this browser ---- */
var ticks=null;
(function(){var side=doc.querySelector(".ticks");if(!side)return;var K="to-steps",pid=side.getAttribute("data-page"),boxes=all("input",side);
 function kept(){try{return JSON.parse(localStorage.getItem(K))||{}}catch(e){return {}}}
 function id(x){return x.getAttribute("data-tick")}
 function step(x){return doc.getElementById(id(x)).closest("li")}
 function save(){var a=kept();a[pid]=boxes.filter(function(x){return x.checked}).map(id);try{localStorage.setItem(K,JSON.stringify(a))}catch(e){}done()}
 var own=boxes.map(function(x){var l=doc.createElement("label"),c=doc.createElement("input");l.className="tk";c.type="checkbox";c.setAttribute("aria-label",x.getAttribute("aria-label"));l.appendChild(c);l.appendChild(doc.createTextNode("Done"));
  step(x).appendChild(l);c.addEventListener("change",function(){x.checked=c.checked;save()});return c});
 function done(){var n=0;boxes.forEach(function(x,k){if(x.checked)n++;own[k].checked=x.checked;step(x).classList.toggle("done",x.checked)});side.querySelector("[data-ticked]").textContent=n+" of "+boxes.length}
 ticks=function(){var had=kept()[pid]||[];boxes.forEach(function(x){x.checked=had.indexOf(id(x))>=0});done()};ticks();side.addEventListener("change",save)})();

/* ---- a page the browser brings back with Back, or one open in another tab, shows what was saved since ---- */
function again(){if(lessons.length)show();if(ticks)ticks();var t,b=doc.querySelector("[data-theme-toggle]");try{t=localStorage.getItem("foreman-theme")}catch(e){}
 if(b&&(t==="light"||t==="dark")&&t!==root.getAttribute("data-theme"))b.click()}
addEventListener("pageshow",function(e){if(e.persisted)again()});addEventListener("storage",again);

/* ---- drift, drawn: set the floors one job at a time ---- */
(function(){var f=doc.getElementById("plumb");if(!f)return;var r=f.querySelector("input"),o=f.querySelector("output"),say=f.querySelector(".pctl p"),fl=all(".pf",f),touched=0;
 function set(n){fl.forEach(function(g){g.classList.toggle("off",+g.getAttribute("data-n")>n)});o.textContent=n;r.value=n;
  say.textContent=n<3?"Nobody would notice yet.":n<6?"Now you can see it. Each floor still looks fine from the one below.":"Every floor on the left was only a little off the one below."}
 r.addEventListener("input",function(){touched=1;set(+r.value)});
 if(calm||!window.IntersectionObserver)return;set(1);
 var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();var n=1;(function next(){if(touched||n>=8)return;set(++n);setTimeout(next,430)})()},{threshold:.55});io.observe(f)})();

/* ---- search: Ctrl K, or the slash key ---- */
var dlg,box,list,none,hits=[],at=0,loading=false;
function load(){if(window.TO_FIND||loading)return;loading=true;var s=doc.createElement("script");s.src=up+"look/search.js";s.onload=function(){loading=false;look()};s.onerror=function(){loading=false;s.remove();look()};doc.head.appendChild(s)}
function plain(s){return s.replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
var SMALL=" a an and any are at be can do does for from get has have how i if in is it its me much my not of on or so that the there this to was what when where which who why will with you your ";
/* the words that count in what was typed, a plural without its s; when none do, all of them */
function terms(q){var w=q.toLowerCase().replace(/[?!.,;:"'()\u2019]/g," ").split(/\s+/).filter(Boolean),k=w.filter(function(x){return x.length>1&&SMALL.indexOf(" "+x+" ")<0});return (k.length?k:w).map(function(x){return x.length>3?x.replace(/([^s])s$/,"$1"):x})}
function light(s,ws){var w=ws.filter(function(x){return x.length>1}).map(function(x){return x.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")});
 return w.length?s.split(new RegExp("("+w.join("|")+")","ig")).map(function(x,i){return i%2?"<mark>"+plain(x)+"</mark>":plain(x)}).join(""):plain(s)}
function cut(x,k){var e=k+165;if(e>=x.length)return x.slice(k);return x.slice(k,x.lastIndexOf(" ",e))+"\u2026"}
/* each page once, with its best section; only the pages that hold the most of the words */
function look(){var ws=terms(box.value),out=[],most=0;hits=[];at=0;
 if(!window.TO_FIND){none.hidden=false;none.textContent=loading?"Loading\u2026":"The search didn't load. Close it and open it again.";return}
 if(ws.length)window.TO_FIND.forEach(function(p){var best=null,t=p.t.toLowerCase();p.s.forEach(function(s,k){var h=s[1].toLowerCase(),x=s[2].toLowerCase(),n=0,m=0;
   ws.forEach(function(w){var i=t.indexOf(w),v=(i===0||(i===1&&t[0]==="/")?14:i>0?9:0)+(p.k&&p.k.indexOf(w)>=0?12:0)+(h.indexOf(w)>=0?6:0)+Math.min(3,x.split(w).length-1);n+=v;if(v)m++});
   n+=(k===0?2:0)-(p.g==="Skill"?2:p.g==="Agent"?6:0);if(m&&(!best||m>best.m||(m===best.m&&n>best.n)))best={m:m,n:n,p:p,s:s}});
  if(best){out.push(best);most=Math.max(most,best.m)}});
 hits=out.filter(function(h){return h.m===most}).sort(function(a,b){return b.n-a.n}).slice(0,10);
 list.innerHTML=hits.map(function(h,i){var x=h.s[2],l=x.toLowerCase(),f=ws.map(function(w){return l.indexOf(w)}).filter(function(n){return n>=0}),k=f.length?Math.max(0,Math.min.apply(null,f)-50):0;if(k)k=x.indexOf(" ",k)+1;
  return '<li role="option" id="fd-'+i+'" aria-selected="'+(i===0)+'"><a href="'+up+h.p.u+(h.s[0]?"#"+h.s[0]:"")+'" tabindex="-1"><small>'+plain(h.p.g)+"</small><b>"+light(h.p.t,ws)+(h.s[1]?" <i>\u203a "+light(h.s[1],ws)+"</i>":"")+"</b><p>"+(k?"\u2026":"")+light(cut(x,k),ws)+"</p></a></li>"}).join("");
 none.hidden=!!hits.length;none.textContent=ws.length?"Nothing found. Try one word, such as budget, merge or timer.":"Type what you're looking for: budget, merge, timer, f-setup";
 box.setAttribute("aria-activedescendant",hits.length?"fd-0":"")}
function pick(n){if(!hits.length)return;at=(n+hits.length)%hits.length;all("li",list).forEach(function(li,i){li.setAttribute("aria-selected",i===at);if(i===at)li.scrollIntoView({block:"nearest"})});box.setAttribute("aria-activedescendant","fd-"+at)}
function find(){if(!dlg){dlg=doc.createElement("dialog");dlg.className="fd";dlg.setAttribute("aria-label","Search");
  dlg.innerHTML='<div class="haz" role="presentation"></div><input type="search" placeholder="Search the docs" aria-label="Search the docs" role="combobox" aria-expanded="true" aria-controls="fd-list" autocomplete="off" spellcheck="false"><ul id="fd-list" role="listbox" aria-label="Results"></ul><p class="fn"></p>';
  doc.body.appendChild(dlg);box=dlg.querySelector("input");list=dlg.querySelector("ul");none=dlg.querySelector(".fn");box.addEventListener("input",look);
  box.addEventListener("keydown",function(e){if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();pick(at+(e.key==="ArrowDown"?1:-1))}
   else if(e.key==="Enter"){var a=list.querySelector('[aria-selected="true"] a');if(a){e.preventDefault();dlg.close();location.href=a.href}}});
  dlg.addEventListener("click",function(e){if(e.target===dlg||(e.target.closest&&e.target.closest("a")))dlg.close()})}
 load();doc.dispatchEvent(new Event("menu-close"));if(!dlg.open)dlg.showModal();box.select();look()}
all("[data-find]").forEach(function(b){b.addEventListener("click",find)});
doc.addEventListener("keydown",function(e){if(!e.key)return;if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();find()}
 else if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)&&!(dlg&&dlg.open)){e.preventDefault();find()}});

/* ---- a page in a frame follows the theme ---- */
var frames=all(".wide iframe,.piece iframe");
function theme(){var t=root.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");frames.forEach(function(f){try{f.contentWindow.postMessage({theme:t},"*")}catch(e){}
 try{f.contentDocument.documentElement.setAttribute("data-theme",t)}catch(e){}})}
if(frames.length){ frames.forEach(function(f){f.addEventListener("load",theme)});new MutationObserver(theme).observe(root,{attributes:true,attributeFilter:["data-theme"]})}
})();
"""
