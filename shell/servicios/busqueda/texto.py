"""Comparar textos como los escribe la gente."""
import unicodedata


def fold_search_text(text: str) -> str:
    """Casefold + strip accents so ``como`` matches ``cómo``."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))
