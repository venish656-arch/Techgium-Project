"""One namespace per architecture. Reviews always attach to interfaces."""
from collections import Counter
import networkx as nx
from shared.models import Plan, Architecture
from t3.stride import severity, generate_reviews
from ..dataset import require

PENDING = "Pending T4 validation"
RULES = {"source":("component","interface"), "target":("interface","component"),
         "maps":("interface","function"), "reviews":("interface","review"),
         "recommends":("review","control"), "specifies":("review","case")}


def validate(g):
    for x,y,r in g.edges(data=True):
        pair = (g.nodes[x]["kind"], g.nodes[y]["kind"])
        require(RULES.get(r["type"])==pair, "edge type")
    for key,n in g.nodes(data=True):
        k = n["kind"]
        require(key == k+":"+n["id"], "identity")
        incoming = list(g.predecessors(key))
        outgoing = list(g.successors(key))
        if k=="function":
            require(len(incoming)<=1,"duplicate assignment")
        if k in ("control","case","review"):
            require(incoming==[n["parent"]],"unknown parent")
        if k=="interface":
            require(incoming==["component:"+n["source_id"]] and
                    set(outgoing)==set(n["links"]), "interface references")
        if k=="review":
            require(set(outgoing)==set(n["links"]), "control or case reference")
    return True


def graph(a,p):
    Architecture.model_validate(a.model_dump())
    Plan.model_validate(p.model_dump())
    expected, cases = generate_reviews(a,p.mappings)
    by_id = lambda rows:{x.id:x for x in rows}
    require(by_id(expected)==by_id(p.threats) and by_id(cases)==by_id(p.cases),"policy coverage")
    g = nx.DiGraph()
    def node(k, item, label, **attrs):
        key = k+":"+item.id
        require(key not in g,"duplicate node")
        g.add_node(key, **{**item.model_dump(),"kind":k,"label":label,**attrs})
    def link(x,y,t):
        require(x in g and y in g,"missing node")
        g.add_edge(x,y,type=t)
    for c in a.components:
        node("component",c,c.name)
    for f in p.functions:
        node("function",f,f.name)
    maps = {m.interface_id:m for m in p.mappings}
    for i in a.interfaces:
        m = maps[i.id]
        key = "interface:"+i.id
        links = ["component:"+i.target_id]+["review:"+t.id for t in p.threats if t.interface_id==i.id]
        node("interface",i,i.name,status=m.status,links=links)
        link("component:"+i.source_id,key,"source")
        link(key,links[0],"target")
        if m.function_id:
            links.append("function:"+m.function_id)
            link(key,links[-1],"maps")
    for t in p.threats:
        parent, key = "interface:"+t.interface_id, "review:"+t.id
        children = ["case:"+c.id for c in p.cases if c.threat_id==t.id]
        ctl = "control:"+t.id
        node("review",t,t.title,parent=parent,severity=severity(t.risk),
             links=[ctl]+children,review_only=not children)
        node("control",t,t.control,parent=key)
        link(parent,key,"reviews")
        link(key,ctl,"recommends")
    for c in p.cases:
        parent = "review:"+c.threat_id
        node("case",c,c.kind,parent=parent,case_kind=c.kind,status=PENDING)
        link(parent,"case:"+c.id,"specifies")
    validate(g)
    return g


def interface_for(g,case):
    return g.nodes[g.nodes["case:"+case]["parent"]]["parent"]


def trace(g,i):
    key = "interface:"+i
    related = set(g.predecessors(key)) | set(g.successors(key)) | {key}
    for n in list(related):
        if g.nodes[n]["kind"]=="review":
            related.update(g.successors(n))
    return sorted(related)


def export(g):
    nodes = [dict(key=k,**n) for k,n in sorted(g.nodes(data=True))]
    edges = [dict(x=x,y=y,**e) for x,y,e in sorted(g.edges(data=True))]
    counts = Counter(n["kind"] for n in nodes)
    counts.update("review_mapping" if n["status"]=="review" else n["status"] for n in nodes if n["kind"]=="interface")
    counts.update(pending=counts["case"],mapped=counts["matched"]+counts["review_mapping"],
                  review_only=sum(bool(n.get("review_only")) for n in nodes))
    return dict(nodes=nodes,edges=edges,counts=dict(counts),
                relationships=dict(Counter(e["type"] for e in edges)),
                traces={n["id"]:trace(g,n["id"]) for n in nodes if n["kind"]=="interface"})
