"""Local evidence and global exclusion diagnostics, in production score units."""
from t3.matcher import (features, contributions, normalize_name, similarity_matrix,
                        assign, MIN_SCORE, SCALE)
from ..experiments.scoring import available, BASE
from ..dataset import require


def normalized(k, value):
    if k == "name":
        return normalize_name(value)
    if k == "fields":
        return sorted(set(map(normalize_name, value)) - {""})
    return value


def explain(i, f):
    terms = contributions(i, f)
    parts = []
    for (k, v), x, y, w in zip(features(i,f).items(), available(i), available(f), BASE):
        a, b = getattr(i,k), getattr(f,k)
        state = ("missing" if not (x and y) else "agreement" if v==1 else
                 "disagreement" if v==0 else "partial")
        parts.append(dict(feature=k, left=a, right=b, normalized=[normalized(k,a),normalized(k,b)],
                          state=state, available=x and y, similarity=v, weight=w,
                          contribution=terms[k], explanation=f"{k}: {state}, adds {terms[k]:.4f}"))
    mass = sum(r["weight"] for r in parts if r["available"])
    return dict(**f.model_dump(), parts=parts, score=round(sum(terms.values()),4),
                count=sum(p["available"] for p in parts), mass=round(mass,4),
                evidence={state:[p["feature"] for p in parts if p["state"]==state]
                          for state in ("agreement","partial","disagreement","missing")})


def objective(mappings):
    return sum(round((m.score or 0)*SCALE) for m in mappings)


def band(margin):
    if margin is None:
        return None
    return "Small" if margin < .05 else "Moderate" if margin < .15 else "Larger"


def inspect(a, fs, mappings):
    scores = similarity_matrix(a.interfaces,fs)
    owner = {m.function_id:m.interface_id for m in mappings if m.function_id}
    lookup = {m.interface_id:m for m in mappings}
    result = []
    for i in a.interfaces:
        m = lookup[i.id]
        fid = m.function_id
        ranked = sorted((explain(i,f) for f in fs),key=lambda f:(-f["score"],f["id"]))
        best = ranked[0]["score"] if ranked else None
        margin = round(best-ranked[1]["score"],4) if len(ranked)>1 else None
        selected = gap = contested = rank = delta = None
        for j,f in enumerate(ranked,1):
            f.update(rank=j, eligible=f["score"]>=MIN_SCORE, owner=owner.get(f["id"]),
                     selected=f["id"]==fid)
            if f["selected"]:
                require(f["score"]==m.score,"score parity")
                selected, rank, delta = f, j, round(best-m.score,4)
                contested = any(k!=i.id and row[fid]>=MIN_SCORE for k,row in scores.items())
                if len(scores)<=8 and len(fs)<=12:
                    alt = {**scores, i.id:{**scores[i.id],fid:0.}}
                    gap = (objective(mappings)-objective(assign(alt)))/SCALE
                    require(gap>=0,"nonoptimal assignment")
        eligible = sum(r["eligible"] for r in ranked)
        ties = sum(r["score"]==best for r in ranked)
        near = sum(round(best-r["score"],4)<.05 for r in ranked[1:])
        why = ("No candidate clears eligibility." if not eligible else
               "One-to-one allocation left this row unassigned." if not fid else
               f"Global assignment selected local rank {rank}. " +
               ("Below automatic threshold. Review required." if m.status=="review" else
                "Meets automatic threshold."))
        if gap==0:
            why += " Another assignment achieves the same total."
        result.append(dict(**i.model_dump(), normalized=normalize_name(i.name), mapping=m.model_dump(),
                           candidates=ranked, margin=margin, band=band(margin), rank=rank,
                           delta=delta, eligible=eligible, ties=ties, near=near, contested=contested,
                           gap=gap, explanation=why))
    return result
