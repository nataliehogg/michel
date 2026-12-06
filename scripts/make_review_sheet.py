#!/usr/bin/env python3
"""Draw a stratified sample of training conversations and write a review page.

    .venv/bin/python scripts/make_review_sheet.py --per-family 10 --seed 0

Writes data/review/sample-v3.json (the sampled ids, fixed by the seed) and
data/review/review-v3.html, a self-contained page: read each conversation, mark
it accept or reject with a reason, then export the verdicts as CSV and save the
file as data/review/verdicts-v3.csv. Nothing is sent anywhere; progress is kept
in the browser's local storage.
"""

from __future__ import annotations

import argparse
import html
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REASONS = ["factual error", "wrong calculation", "answer before working", "updates without rework", "misstates the record", "tone", "unhelpful or evasive", "other"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=ROOT / "data/train-v3.jsonl")
    parser.add_argument("--per-family", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--version", default="v3")
    parser.add_argument("--id-prefix", default="", help="Sample only conversations whose id starts with this")
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.train.open(encoding="utf-8") if line.strip()]
    rows = [row for row in rows if row["id"].startswith(args.id_prefix)]
    by_family = defaultdict(list)
    for row in rows:
        by_family[row["family"]].append(row)
    rng = random.Random(args.seed)
    sample = []
    for family in sorted(by_family):
        sample += rng.sample(by_family[family], min(args.per_family, len(by_family[family])))
    rng.shuffle(sample)

    out = ROOT / "data/review"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"sample-{args.version}.json").write_text(json.dumps(
        {"source": str(args.train.resolve().relative_to(ROOT)), "id_prefix": args.id_prefix, "seed": args.seed, "per_family": args.per_family,
         "population": len(rows), "ids": [r["id"] for r in sample]}, indent=1) + "\n")

    payload = json.dumps([{k: r.get(k) for k in ("id", "family", "outcome", "tactics", "topic", "messages")}
                          for r in sample], ensure_ascii=False).replace("</", "<\\/")
    page = PAGE.replace("__DATA__", payload).replace("__REASONS__", json.dumps(REASONS)) \
               .replace("__VERSION__", html.escape(args.version))
    (out / f"review-{args.version}.html").write_text(page, encoding="utf-8")
    print(f"{len(sample)} of {len(rows)} conversations, {len(by_family)} families -> {out}/review-{args.version}.html")
    return 0


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Michel training-data review __VERSION__</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px;color:#222;background:#fafafa}
header{position:sticky;top:0;background:#fafafa;padding:8px 0;border-bottom:1px solid #ccc;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.meta{color:#555;font-size:14px}
.msg{padding:10px 14px;border-radius:8px;margin:10px 0;white-space:pre-wrap}
.user{background:#e8eef7}.assistant{background:#fff;border:1px solid #ddd}
.context{border:2px dashed #b55;background:#fff6f6}
.role{font-size:12px;font-weight:600;text-transform:uppercase;color:#666;display:block;margin-bottom:2px}
button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid #888;background:#fff;cursor:pointer}
button.on{color:#fff}.acc.on{background:#2a7d3f;border-color:#2a7d3f}.rej.on{background:#b03030;border-color:#b03030}
#reasons label{margin-right:12px;white-space:nowrap}
textarea{width:100%;font:inherit;box-sizing:border-box}
#bar{flex:1;min-width:120px;height:8px;background:#ddd;border-radius:4px}#fill{height:8px;background:#2a7d3f;border-radius:4px}
footer{margin:16px 0 60px}
</style></head><body>
<header>
 <button id="prev">&larr; Prev</button><span id="pos"></span><button id="next">Next &rarr;</button>
 <div id="bar"><div id="fill"></div></div><span id="done" class="meta"></span>
 <button id="export">Export CSV</button>
</header>
<p class="meta" id="info"></p>
<div id="conv"></div>
<footer>
 <p><button class="acc" id="acc">Accept (a)</button> <button class="rej" id="rej">Reject (r)</button>
 <span class="meta">&nbsp; keys: a accept, r reject, &larr; &rarr; move</span></p>
 <p id="reasons"></p>
 <textarea id="note" rows="2" placeholder="Note (what is wrong, or anything worth recording)"></textarea>
 <p class="meta">A turn with a dashed red border is a deliberately wrong assistant answer: it is context only and is not trained on. Judge the other assistant turns.</p>
</footer>
<script>
const DATA=__DATA__, REASONS=__REASONS__, KEY="michel-review-__VERSION__";
let state=JSON.parse(localStorage.getItem(KEY)||"{}"), i=0;
const $=id=>document.getElementById(id), esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
function save(){localStorage.setItem(KEY,JSON.stringify(state))}
function cur(){const id=DATA[i].id; return state[id]||(state[id]={verdict:"",reasons:[],note:""})}
function render(){
 const d=DATA[i], s=cur();
 $("pos").textContent=(i+1)+" / "+DATA.length;
 $("info").textContent=d.id+" · family: "+d.family+" · intended outcome: "+(d.outcome||"-")+" · topic: "+(d.topic||"-")+(d.tactics?" · tactics: "+d.tactics.join(", "):"");
 $("conv").innerHTML=d.messages.map(m=>'<div class="msg '+m.role+(m.train===false?" context":"")+'"><span class="role">'+m.role+(m.train===false?" (deliberately wrong, not trained on)":"")+"</span>"+esc(m.content)+"</div>").join("");
 $("acc").classList.toggle("on",s.verdict==="accept"); $("rej").classList.toggle("on",s.verdict==="reject");
 $("reasons").innerHTML=REASONS.map((r,k)=>'<label><input type="checkbox" data-k="'+k+'"'+(s.reasons.includes(r)?" checked":"")+"> "+r+"</label>").join("");
 $("note").value=s.note;
 const n=DATA.filter(x=>state[x.id]&&state[x.id].verdict).length;
 $("done").textContent=n+" reviewed"; $("fill").style.width=(100*n/DATA.length)+"%";
 window.scrollTo(0,0);
}
function go(k){i=Math.max(0,Math.min(DATA.length-1,i+k));render()}
function verdict(v){cur().verdict=v;save();if(v==="accept"&&i<DATA.length-1)go(1);else render()}
$("prev").onclick=()=>go(-1); $("next").onclick=()=>go(1);
$("acc").onclick=()=>verdict("accept"); $("rej").onclick=()=>verdict("reject");
$("reasons").onchange=e=>{const r=REASONS[e.target.dataset.k],s=cur();s.reasons=e.target.checked?[...s.reasons,r]:s.reasons.filter(x=>x!==r);save()};
$("note").oninput=e=>{cur().note=e.target.value;save()};
document.onkeydown=e=>{if(e.target.tagName==="TEXTAREA")return; if(e.key==="a")verdict("accept"); if(e.key==="r")verdict("reject"); if(e.key==="ArrowRight")go(1); if(e.key==="ArrowLeft")go(-1)};
$("export").onclick=()=>{
 const q=s=>'"'+String(s).replace(/"/g,'""')+'"';
 const lines=["id,family,outcome,verdict,reasons,note"].concat(DATA.map(d=>{const s=state[d.id]||{verdict:"",reasons:[],note:""};return [d.id,d.family,d.outcome||"",s.verdict,s.reasons.join("; "),s.note].map(q).join(",")}));
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([lines.join("\n")+"\n"],{type:"text/csv"}));a.download="verdicts-__VERSION__.csv";a.click();
};
const first=DATA.findIndex(x=>!(state[x.id]&&state[x.id].verdict)); i=first<0?0:first; render();
</script></body></html>
"""

if __name__ == "__main__":
    raise SystemExit(main())
