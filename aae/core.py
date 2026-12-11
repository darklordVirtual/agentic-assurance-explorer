"""Bounded, explicit inputs; no execution or verification claims."""
import hashlib
import json
import math
import re
from pathlib import Path
from collections import Counter
import yaml

LIMIT = 16 * 1024 * 1024
MAX_ROWS = 100000

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read_file(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected regular non-symlink file")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Input exceeds size limit")
    return raw

def json_load(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError("Duplicate JSON key")
            d[k] = v
        return d
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))

class UniqueLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases unsupported")
        return super().compose_node(parent, index)
    def construct_mapping(self, node, deep=False):
        out = {}
        for k, v in node.value:
            key = self.construct_object(k, deep=deep)
            if key in out:
                raise ValueError("Duplicate YAML key")
            out[key] = self.construct_object(v, deep=deep)
        return out

def decode(raw, suffix):
    if suffix in (".yaml", ".yml"):
        return yaml.load(raw, Loader=UniqueLoader)
    if suffix == ".jsonl":
        lines = raw.splitlines()
        if len(lines) > MAX_ROWS:
            raise ValueError("Too many rows")
        return [json_load(line) for line in lines if line.strip()]
    return json_load(raw)

def text(v, fallback="unknown"):
    if v is None:
        return fallback
    if not isinstance(v, (str, int, float, bool)):
        return fallback
    return str(v)[:300]

def attrs(d, keys):
    return {k:d[k] for k in keys if k in d and isinstance(d[k], (str, int, float, bool, type(None)))}

class Projection:
    def __init__(self, namespace, source, revision, raw, classification, synthetic=False):
        if classification not in ("public", "restricted", "private"):
            raise ValueError("Explicit classification required")
        self.namespace = namespace
        self.d = {"schema_version":"0.1.0","projection_id":namespace+":"+digest(raw),
                  "classification":classification,"completeness":"partial",
                  "sources":[{"id":"s0","namespace":namespace,"native_locator":source,"revision":revision,"sha256":digest(raw)}],
                  "entities":[],"relations":[]}
        self.events=[]; self.metrics=[]; self.diagnostics=[]
        self.synthetic=synthetic
        self.ids=set()
    def node(self, kind, native, label, status=None, **properties):
        ident = self.namespace+":"+kind+":"+str(native)
        if ident in self.ids:
            raise ValueError("Duplicate entity: "+ident)
        self.ids.add(ident)
        self.d["entities"].append({"id":ident,"namespace":self.namespace,"kind":kind,"native_id":str(native),
            "label":text(label),"source_id":"s0","scope":"selected input only","native_status":None if status is None else text(status),"attributes":properties})
        return ident
    def edge(self, a,b,kind,basis="declared",ceiling="Source declaration only",**properties):
        if a not in self.ids or b not in self.ids:
            raise ValueError("Dangling relation")
        self.d["relations"].append({"id":"r"+str(len(self.d["relations"])),"kind":kind,"from":a,"to":b,"basis":basis,"source_id":"s0","scope":"selected input only","claim_ceiling":ceiling,"attributes":properties})
    def event(self, stream, ordinal, family, at, observer, status, **properties):
        if at is not None and (type(at) not in (int,float) or not math.isfinite(at) or at<0):
            raise ValueError("Invalid simulation time")
        self.events.append({"schema_version":"0.1.0","event_id":str(stream)+":"+str(ordinal),"run_id":self.d["projection_id"],
            "stream_id":str(stream),"ordinal":ordinal,"family":text(family),"clock":{"domain_id":"sim:"+self.d["projection_id"],"kind":"simulation" if at is not None else "unknown","native_value":at,"unit":"ms" if at is not None else None},
            "recorded_at":None,"source_id":"s0","observer":text(observer),"native_status":text(status),"causal_parents":[],"attributes":properties})
    def finish(self):
        if len(self.ids)>MAX_ROWS or len(self.events)>MAX_ROWS:
            raise ValueError("Projection exceeds row limit")
        if not self.ids:
            raise ValueError("No recognized records")
        self.events.sort(key=lambda e:(e["clock"]["native_value"] is None,e["clock"]["native_value"] or 0,e["stream_id"],e["ordinal"]))
        self.diagnostics.append("Partial source projection; input digest is not independent verification. No certification.")
        return {"projection":self.d,"events":self.events,"metrics":self.metrics,"diagnostics":self.diagnostics,"synthetic":self.synthetic}

def agv(p,d):
    if not isinstance(d,dict):
        raise ValueError("Expected AGV mapping")
    system=d.get("system")
    if isinstance(system,dict):
        root=p.node("system",text(system.get("name")),text(system.get("name")),pinned_commit=text(system.get("pinned_commit")))
        for section, rows in d.items():
            if not isinstance(rows,dict): continue
            for key,row in rows.items():
                if not isinstance(row,dict) or "match" not in row: continue
                term=text(row.get("canonical",key))
                native=next((text(v) for k,v in row.items() if k=="internal" or k.endswith("_term")),str(key))
                n=p.node("crosswalk_mapping",section+"/"+str(key),native,row.get("match"),canonical=term,section=section,evidence=text(row.get("evidence"),"unspecified"))
                p.edge(root,n,"contains")
        p.diagnostics.append("Mapping correspondence is not runtime interoperability. Unsupported sections omitted.")
    else:
        root=p.node("system","vocabulary","AGV vocabulary",d.get("status"),version=text(d.get("version")))
        for section,rows in d.items():
            if isinstance(rows,dict):
                for key,row in rows.items():
                    if isinstance(row,dict):
                        n=p.node("vocabulary_term",section+"/"+str(key),key,row.get("status"),section=section)
                        p.edge(root,n,"contains")

def aacp(p,d):
    if "edge_id" in d:
        a=p.node("system","producer",d["producer"]); b=p.node("system","consumer",d["consumer"])
        edge=p.node("federation_edge",d["edge_id"],d["edge_id"],d.get("status"),claim=text(d.get("claim")),claim_ceiling=text(d.get("claim_ceiling")))
        p.edge(a,edge,"records"); p.edge(edge,b,"correlates_with",ceiling=text(d.get("claim_ceiling")))
    elif "properties" in d:
        root=p.node("system","subject",d.get("system"),revision=text(d.get("revision")))
        for row in d["properties"]:
            n=p.node("profile",row["id"],row.get("property",row["id"]),row.get("status"),**attrs(row,["verification_status","evidence_tier","caveat"]))
            p.edge(root,n,"tests")
    elif "run_id" in d:
        p.node("run",d["run_id"],d["run_id"],"recorded",scope_note="Run metadata only; result not inferred")
    else: raise ValueError("Unsupported AACP record")

def adc(p,d):
    if not isinstance(d,list):
        raise ValueError("Use native action_trace.jsonl or telemetry JSONL")
    root=p.node("run","trace","ADC trace","recorded")
    actors={}
    counts=Counter()
    for i,row in enumerate(d):
        if row.get("schema")=="agentic_datacenter.action_trace/1":
            prop=text(row["proposal_id"]); n=p.node("observation",prop,prop,row.get("physical"),**attrs(row,["receipt","signature","physical","stopped_by"]))
            p.edge(root,n,"contains","observed","Recorded trace, not independently verified")
            for j,link in enumerate(row["links"]):
                family=text(link["step"]); observer=text(link.get("observed_by"))
                if observer not in actors:
                    actors[observer]=p.node("role",observer,observer)
                p.event(prop,j,family,link.get("at_ms"),observer,link.get("verdict",link.get("status",link.get("code"))))
                counts[family]+=1
        elif row.get("family") in ("policy_decision","approval_lifecycle","action_execution","evidence_lifecycle") and "time_s" in row:
            t=row["time_s"]
            if type(t) not in (int,float) or not math.isfinite(t): raise ValueError("Invalid telemetry time")
            # Preserve original decimal seconds, not an invented exact tick.
            p.event("telemetry",i,row["family"],None,None,None)
            p.events[-1]["clock"].update(kind="simulation",native_value=t,unit="s")
            counts[row["family"]]+=1
        else: raise ValueError("Unsupported ADC record")
    if len({e["clock"]["unit"] for e in p.events if e["clock"]["native_value"] is not None})>1:
        raise ValueError("Mixed units require separate projections")
    for name,count in sorted(counts.items()):
        p.metrics.append({"label":name+" records","value":count,"unit":"records","scope":"selected trace"})
    p.diagnostics.append("No raw action arguments, reasons, tags or command values projected. Equal timestamps do not establish causal order.")

def remora(p,d):
    root=p.node("system","REMORA","REMORA","declaration")
    found=0
    for section,rows in d.items():
        if section not in ("capabilities","unestablished_properties","workflow_capabilities","self_service_capabilities","internal_trust_boundaries","external_interfaces","federation_edges","claim_ceilings"): continue
        if isinstance(rows,dict): rows=[dict(v,id=k) for k,v in rows.items() if isinstance(v,dict)]
        if not isinstance(rows,list): continue
        for i,row in enumerate(rows):
            if not isinstance(row,dict): continue
            native=text(row.get("id",row.get("capability_id",row.get("name",i))))
            n=p.node("capability",section+"/"+native,native,row.get("status",row.get("maturity")),section=section,hook=text(row.get("hook",{}).get("primary") if isinstance(row.get("hook"),dict) else None))
            p.edge(root,n,"contains"); found+=1
    if not found: raise ValueError("No supported REMORA declaration sections")

def mgav(p,d):
    if d.get("schema")!="aae.aggregate/1" or d.get("approved_for_publication") is not True or set(d)-{"schema","approved_for_publication","metrics","scope","non_claims"}:
        raise ValueError("Only explicitly approved aggregate contract accepted")
    root=p.node("system","aggregate","Approved aggregate","reported")
    for i,m in enumerate(d["metrics"]):
        if set(m)!={"label","value","unit","scope"} or type(m["value"]) not in (int,float) or not math.isfinite(m["value"]):
            raise ValueError("Aggregate metric shape invalid")
        p.metrics.append({k:text(v) if k!="value" else v for k,v in m.items()})
        n=p.node("metric",i,m["label"],"reported")
        p.edge(root,n,"records")
    p.diagnostics.append("Approval is caller-supplied; exporter must independently authorize public release.")

ADAPTERS={"nosai.agv":agv,"aacp":aacp,"adc":adc,"remora":remora,"mgav.aggregate":mgav,"abs":adc}
def normalize(path,adapter,source,revision,classification="private",synthetic=False):
    raw=read_file(path)
    p=Projection(adapter,source,revision,raw,classification,synthetic)
    ADAPTERS[adapter](p,decode(raw,Path(path).suffix))
    return p.finish()
