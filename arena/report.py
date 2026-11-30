"""Standalone HTML. All case and model text is escaped."""
from html import escape
from .adapters import POLICIES

LABELS = {"answer_correct": "Correct answer", "citation_ids_valid": "Valid citation IDs",
          "citation_support": "Citation support", "all_citations_quoted": "Verbatim quotes",
          "appropriate_abstention": "Appropriate abstention", "unnecessary_abstention": "Unnecessary abstention",
          "execution_error": "Execution error", "policy_success": "Policy success"}
NAMES = {"baseline": "Baseline", "evidence": "Evidence-required"}


def h(value):
    return escape(str(value))


def arm_panel(name, arm):
    response = arm["response"]
    status = response["status"]
    cites = "".join(f'<li><code>{h(c["id"])}</code><pre>{h(c["quote"]) or "(whole passage)"}</pre></li>'
                    for c in response.get("citations", []))
    scores = []
    for key in LABELS:
        item = arm["score"]["checks"][key]
        value = {None: "N/A", True: "Yes", False: "No"}[item["value"]]
        scores.append(f'<li><b>{h(LABELS[key])} · {value}</b><br>{h(item["reason"])}</li>')
    outcome = "passed" if arm["score"]["checks"]["policy_success"]["value"] else "failed"
    return (f'<section class="arm"><h4>{NAMES[name]}</h4><strong>{h(status.upper())} · rubric {outcome}</strong>'
            f'<p>{h(response.get("answer") or response.get("error") or "Abstained.")}</p>'
            f'<ul>{cites}</ul><details><summary>Score reasons</summary><ul>{"".join(scores)}</ul></details>'
            f'<details><summary>Raw response</summary><pre>{h(arm["raw"])}</pre></details></section>')


def case_card(case):
    label = case["gold"]
    blocks = "".join(f'<li><code>{h(p["id"])}</code><pre>{h(p["text"])}</pre></li>'
                     for p in case["passages"])
    reviews = "".join(f'<p><code>{h(key)}</code></p><pre>{h(value)}</pre>'
                      for key, value in case["review_sources"].items())
    spans = [s for values in label["evidence"].values() for s in values]
    arms = "".join(arm_panel(p, case["arms"][p]) for p in POLICIES)
    state = case["arms"]["baseline"]["score"]["evidence_state"]
    return (f'<article id="{h(case["id"])}"><small>{h(case["id"])} / {h(case["split"])} · {h(state)}</small>'
            f'<h3>{h(case["question"])}</h3><details><summary>Retrieved passages · {len(case["passages"])}</summary>'
            f'<p>{h(case["retrieval"]["method"])} · Query: {h(case["retrieval"]["query"])}</p><ol>{blocks}</ol></details>'
            f'<div class="pair">{arms}</div><details><summary>Gold &amp; adjudication</summary>'
            f'<p>{h(label["review"])}</p><p>Accepted answers: {h(" / ".join(label["aliases"]) or "none")}</p>'
            f'<p>Required assertion spans: {h(" / ".join(spans) or "none")}</p>{reviews}</details></article>')


def render(cases, summary):
    config = summary["configuration"]
    title = "Scripted evaluator verification" if config["adapter"] == "scripted" else "Local model comparison"
    sections = []
    for split, group in summary["splits"].items():
        stats = []
        for key, label in LABELS.items():
            cells = []
            for p in POLICIES:
                m = group["arms"][p][key]
                cells.append(f'<td>{m["count"]} / {m["denominator"]}</td>')
            stats.append(f'<tr><th scope="row">{h(label)}</th>{"".join(cells)}</tr>')
        cases_here = [c for c in cases if c["split"] == split]
        links = " ".join(f'<a href="#{h(c["id"])}">{h(c["id"])}</a>' for c in cases_here)
        paired = " · ".join(f'{k.replace("_", " ")} {v}' for k, v in group["paired"].items())
        failed = [c for c in cases_here if any(not a["score"]["checks"]["policy_success"]["value"]
                                               for a in c["arms"].values())]
        failures = " ".join(f'<a href="#{h(c["id"])}">{h(c["id"])}</a>' for c in failed)
        sections.append(f'<section id="{split}"><h2>{split.capitalize()} <small>{len(cases_here)} pairs</small></h2>'
                        '<table><thead><tr><th>Measure</th><th>Baseline</th><th>Evidence-required</th></tr></thead>'
                        f'<tbody>{"".join(stats)}</tbody></table><p>Paired policy success · {paired}</p>'
                        f'<nav aria-label="{split} cases">All cases · {links}</nav>'
                        f'<nav aria-label="{split} failures">Failed in either arm · {failures or "none"}</nav>'
                        f'{"".join(map(case_card, cases_here))}</section>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title} | RAG Evaluation Arena</title><style>
*{{box-sizing:border-box}} body{{margin:0;background:#f5f4ee;color:#192d33;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1030px;margin:auto;padding:32px 4vw 80px}} header{{border-top:6px solid #146554;padding:24px 0}}
h1,h2,h3{{line-height:1.2}} h1{{font:clamp(36px,6vw,66px)/1.1 Georgia,serif;margin:12px 0}}
h2{{margin-top:48px}} small,code{{font:14px ui-monospace,monospace}} small,strong,a{{color:#146554}}
table,article{{background:white;border:1px solid #c1cdc8;border-radius:8px}} table{{width:100%;border-spacing:0}}
td,th{{text-align:left;padding:8px 12px;border-bottom:1px solid #e0e5e1}} nav a{{display:inline-block;padding:4px}}
article{{padding:22px;margin:16px 0;scroll-margin:16px}} .pair{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0}}
.arm{{min-width:0;background:#f0f4f1;padding:16px;border-top:3px solid #77938a}} .arm:nth-child(2){{border-color:#146554}}
h4{{margin:0 0 10px}} summary{{cursor:pointer;color:#254e49;font-weight:600}} details{{margin:8px 0}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.5 ui-monospace,monospace}} li{{margin:5px 0}} ul{{padding-left:18px}}
@media(max-width:650px){{.pair{{grid-template-columns:1fr}}article{{padding:14px}}td,th{{padding:5px}}}}
</style><main><header><small>PROJECT 17 / RAG EVALUATION ARENA</small><h1>{title}</h1>
<p>{h(config["model"])} · {len(cases)} paired questions · counts shown as numerator / eligible cases</p>
<nav>{' '.join(f'<a href="#{s}">{s.capitalize()}</a>' for s in summary['splits'])}</nav></header>
{''.join(sections)}</main></html>"""
