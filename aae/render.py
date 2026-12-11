import html
import json
import re
from pathlib import Path
from collections import Counter
from importlib.resources import files
from .core import canonical, digest

def safe(v):
    return re.sub(r"[^a-zA-Z0-9 ._:/()+=,-]", " ", str(v))[:160]

def diagram(bundle):
    p=bundle["projection"]; nodes=p["entities"][:24]
    ids={n["id"]:"n"+str(i) for i,n in enumerate(nodes)}
    lines=["flowchart LR"]
    for n in nodes:
        lines.append('    '+ids[n["id"]]+'["'+safe(n["label"])+' | '+safe(n["native_status"] or "unknown")+'"]')
    for e in p["relations"][:48]:
        if e["from"] in ids and e["to"] in ids:
            lines.append("    "+ids[e["from"]]+" -->|"+safe(e["kind"])+"| "+ids[e["to"]])
    return "\n".join(lines)

def markdown(bundle):
    p=bundle["projection"]; src=p["sources"][0]
    rows=["## Agentic Assurance Explorer", "", "**"+("SYNTHETIC DEMO — " if bundle["synthetic"] else "")+"Partial evidence projection**",
          "", "Source: "+safe(src["native_locator"])+" · Revision: "+safe(src["revision"]),
          "", "Input SHA-256: "+src["sha256"], "",
          "| Entities | Relations | Recorded events |", "|---:|---:|---:|",
          f'| {len(p["entities"])} | {len(p["relations"])} | {len(bundle["events"])} |',
          "", "~~~mermaid",diagram(bundle),"~~~","","### Inventory (first 24)","","| Native label | Kind | Native status |","|---|---|---|"]
    rows += ["| "+safe(n["label"])+" | "+safe(n["kind"])+" | "+safe(n["native_status"] or "unknown")+" |" for n in p["entities"][:24]]
    if bundle["metrics"]:
        rows += ["","### Metrics (first 24)","","| Metric | Value | Unit |","|---|---:|---|"]
        rows += ["| "+safe(m["label"])+" | "+safe(m["value"])+" | "+safe(m["unit"])+" |" for m in bundle["metrics"][:24]]
    if bundle["events"]:
        rows+=["","### Recorded timeline (first 24; equal times may be concurrent)","","| Time | Event | Observer | Status |","|---|---|---|---|"]
        rows+=["| "+safe(e["clock"]["native_value"])+" "+safe(e["clock"]["unit"])+" | "+safe(e["family"])+" | "+safe(e["observer"])+" | "+safe(e["native_status"])+" |" for e in bundle["events"][:24]]
    rows+=["","Full records in the exported bundle; omitted rows are not absent evidence.","","### Interpretation limits"]+["- "+safe(x) for x in bundle["diagnostics"]]
    return "\n".join(rows)+"\n"

def html_report(bundle):
    payload=canonical(bundle).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    return files("aae").joinpath("viewer.html").read_text(encoding="utf-8").replace("__AAE_PAYLOAD__",payload,1)

def write_report(bundle,out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    content={"bundle.json":canonical(bundle)+"\n","report.md":markdown(bundle),"replay.html":html_report(bundle)}
    for name,data in content.items():
        target=out/name
        if target.exists() or target.is_symlink():
            raise ValueError("Output already exists; choose a new directory")
    for name,data in content.items(): (out/name).write_text(data,encoding="utf-8")
    (out/"manifest.json").write_text(canonical({"files":{n:digest(v.encode()) for n,v in content.items()},"classification":bundle["projection"]["classification"]})+"\n",encoding="utf-8")
