"""Проста класифікація вимірювань для експерименту з branch coverage."""

def classify_level(value: float) -> str:
    if value >= 90:
        return "high"
    if value >= 60:
        return "medium"
    return "low"
