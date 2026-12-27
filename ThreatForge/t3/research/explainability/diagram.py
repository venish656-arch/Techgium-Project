"""Reusable, self-contained SVG with space for all fixture policy rows."""
from html import escape
from textwrap import wrap

COLORS = {"component":"#455d7b","interface":"#2059ce","function":"#0f766e",
          "review":"#864baf","control":"#12677c","case":"#94520b"}


def svg(g):
    nodes = g["nodes"]
    reviews = [n for n in nodes if n["kind"]=="review"]
    positions = {}
    height = max(410,len(reviews)*91+26,100*max(g["counts"].get(k,0)
                 for k in ("function","interface","component")))
    for k in COLORS:
        group = [n for n in nodes if n["kind"]==k]
        for j,n in enumerate(group):
            col = list(COLORS).index(k)
            if reviews and k in ("control","case"):
                j = next(t for t,r in enumerate(reviews) if n["parent"]==r["key"])
            y = (j+.5)*height/len(group) if col<3 else (j+.5)*height/len(reviews)
            if reviews and k=="function" and len(group)==2:
                y = 91 if not j else height-91
            positions[n["key"]] = (12+col*202,round(y)-35)
    width = 1212 if reviews else 606
    out = [f'<svg id="canvas" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           'font-family="Segoe UI,sans-serif" font-size="14" aria-label="Design traceability">'
           '<defs><marker id="arrow" orient="auto" refX="6" refY="3" markerWidth="7" markerHeight="6">'
           '<path d="M0 0L6 3L0 6Z" fill="#7891ac"/></marker></defs>']
    for e in g["edges"]:
        a,b,t = e["x"],e["y"],e["type"]
        x,y = positions[a]
        u,v = positions[b]
        reverse = u<x
        x += 0 if reverse else 174
        u += 174 if reverse else 0
        y += 44 if reverse else 30
        v += 35
        path = f"M{x} {y} C{(x+u)//2} {y} {(x+u)//2} {v} {u} {v}"
        if t=="reviews":
            path = f"M{x} {y} H{x+12} V{v} H{u}"
        if t=="specifies":
            path = f"M{x} {y+17} h9 v30 H{u-10} V{v+12} H{u}"
        out.append(f'<path data-from="{a}" data-to="{b}" d="{path}" fill="none" '
                   f'stroke="#7891ac" stroke-width="1.7" marker-end="url(#arrow)"><title>{t}</title></path>')
    for n in nodes:
        key,k = n["key"],n["kind"]
        x,y = positions[key]
        state = "only" if n.get("review_only") else n.get("status","")
        if k=="case":
            state = "pending"
        color = {"review":"#9b590c","unmatched":"#ac3030"}.get(state,COLORS[k])
        label = n["label"].replace(" requires review","")
        lines = wrap(label,21)
        head = f'{n["id"]} · {k} {state}'.replace("interface","link")
        out.append(f'<g transform="translate({x} {y})" data-key="{key}" tabindex="0" role="button">'
                   f'<title>{escape(key+" · "+n["label"]+" "+state)}</title>'
                   f'<rect width="174" height="70" rx="9" fill="white" stroke="{color}" '
                   f'stroke-width="1.6"/><text x="9" y="17" fill="{color}" font-size="12" '
                   f'font-weight="700">{escape(head)}</text>')
        for j,line in enumerate(lines):
            fit = ' textLength="154" lengthAdjust="spacingAndGlyphs"' if len(line)>18 else ''
            out.append(f'<text x="9" y="{37+j*16}" fill="#102a43"{fit}>{escape(line)}</text>')
        out.append('</g>')
    return ''.join(out)+'</svg>'
