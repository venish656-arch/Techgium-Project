import re
from typing import Dict, List, Set, Tuple

from schemas.pipeline import ComponentSchema, FirmwareFunctionSchema, HungarianMatchSchema, Status

class MatchingService:
    _DOMAIN_GROUPS: List[Set[str]] = [
        {"doip", "obd", "eth", "socket", "ingress", "isotp", "soad"},
        {"can", "canfd", "gateway", "gw", "radar", "powertrain", "forward", "pdu"},
        {"uds", "diag", "dcm", "security", "seed", "key", "0x27", "session"},
        {"ota", "boot", "bootloader", "flash", "bank", "verify", "image"},
        {"hsm", "crypto", "cmac", "secoc", "aes", "rng", "trng"},
    ]

    @classmethod
    def match_components_to_functions(cls, components: List[ComponentSchema], functions: List[FirmwareFunctionSchema]) -> List[HungarianMatchSchema]:
        if not components or not functions:
            return []

        n_comp = len(components)
        n_func = len(functions)
        size = max(n_comp, n_func)

        similarity_matrix: List[List[float]] = [[0.0] * size for _ in range(size)]
        cost_matrix: List[List[float]] = [[1.0] * size for _ in range(size)]

        for i, comp in enumerate(components):
            for j, func in enumerate(functions):
                sim = cls._compute_similarity(comp, func)
                similarity_matrix[i][j] = sim
                cost_matrix[i][j] = 1.0 - sim

        assignments = cls._hungarian_assignment(cost_matrix)
        matches: List[HungarianMatchSchema] = []

        for comp_idx, func_idx in assignments:
            if comp_idx >= n_comp or func_idx >= n_func:
                continue
            comp = components[comp_idx]
            func = functions[func_idx]
            confidence = round(similarity_matrix[comp_idx][func_idx], 2)
            status = cls.classify_status(confidence)
            signal_link = f"{comp.name} -> {func.name.rstrip('()')}"
            matches.append(HungarianMatchSchema(component_id=comp.id, function_id=func.id, confidence=confidence, signal_link=signal_link, method="Hungarian Optimal Assignment (ARXML + AST)", status=status))
        return matches

    @staticmethod
    def classify_status(confidence: float) -> Status:
        if confidence >= 0.75:
            return Status.matched
        if confidence >= 0.50:
            return Status.review
        return Status.unmatched

    @classmethod
    def _compute_similarity(cls, comp: ComponentSchema, func: FirmwareFunctionSchema) -> float:
        comp_tokens = cls._tokenize(f"{comp.name} {comp.type} {comp.bus or ''} {comp.summary or ''}")
        func_tokens = cls._tokenize(f"{func.name} {func.file} {' '.join(func.findings)}")

        if not comp_tokens or not func_tokens:
            return 0.35

        overlap = len(comp_tokens & func_tokens)
        union = len(comp_tokens | func_tokens)
        jaccard = overlap / union if union else 0.0

        domain_bonus = 0.0
        for group in cls._DOMAIN_GROUPS:
            if (comp_tokens & group) and (func_tokens & group):
                domain_bonus = max(domain_bonus, 0.45)

        exact_name_bonus = 0.0
        comp_core = cls._tokenize(comp.name)
        func_core = cls._tokenize(func.name)
        if comp_core & func_core:
            exact_name_bonus = 0.35

        score = min(0.98, 0.25 + jaccard * 0.45 + domain_bonus + exact_name_bonus)
        return round(score, 4)

    @staticmethod
    def _tokenize(text: str) -> Set[str]:
        spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        tokens = re.findall(r"[a-z0-9]+", spaced.lower())
        stop = {"swc", "c", "h", "the", "and", "for", "from", "with", "internal", "ecu"}
        return {t for t in tokens if len(t) > 1 and t not in stop}

    @staticmethod
    def _hungarian_assignment(cost: List[List[float]]) -> List[Tuple[int, int]]:
        """Jonker-Volgenant / Kuhn-Munkres O(n^3) minimum-cost bipartite matching."""
        n = len(cost)
        u = [0.0] * (n + 1)
        v = [0.0] * (n + 1)
        p = [0] * (n + 1)
        way = [0] * (n + 1)

        for i in range(1, n + 1):
            p[0] = i
            j0 = 0
            minv = [float("inf")] * (n + 1)
            used = [False] * (n + 1)

            while True:
                used[j0] = True
                i0 = p[j0]
                delta = float("inf")
                j1 = 0
                for j in range(1, n + 1):
                    if not used[j]:
                        cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                        if cur < minv[j]:
                            minv[j] = cur
                            way[j] = j0
                        if minv[j] < delta:
                            delta = minv[j]
                            j1 = j
                for j in range(n + 1):
                    if used[j]:
                        u[p[j]] += delta
                        v[j] -= delta
                    else:
                        minv[j] -= delta
                j0 = j1
                if p[j0] == 0:
                    break

            while True:
                j1 = way[j0]
                p[j0] = p[j1]
                j0 = j1
                if j0 == 0:
                    break

        row_to_col: Dict[int, int] = {}
        for j in range(1, n + 1):
            if p[j] != 0:
                row_to_col[p[j] - 1] = j - 1

        return [(r, row_to_col[r]) for r in range(n) if r in row_to_col]
