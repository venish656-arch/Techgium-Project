"""A1 differs from production exact, which normalizes and gates weighted scores."""
from t3.matcher import assign, name_similarity, similarity_matrix

METHODS = {"A1": "raw exact", "A2": "normalized fuzzy greedy",
           "A3": "weighted greedy", "A4": "weighted Hungarian"}


def predict(interfaces, functions):
    """Only identifiers and names enter the A1/A2 matrices."""
    exact = {i.id: {f.id: float(i.name == f.name) for f in functions} for i in interfaces}
    fuzzy = {i.id: {f.id: round(name_similarity(i.name, f.name), 4)
                    for f in functions} for i in interfaces}
    weighted = similarity_matrix(interfaces, functions)
    return {"A1": assign(exact, greedy=True), "A2": assign(fuzzy, greedy=True),
            "A3": assign(weighted, greedy=True), "A4": assign(weighted)}
