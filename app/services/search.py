import re

# Accepts 25/30, 25:30, 25,30, 25.30, 25-30, with spaces
_PATTERN = re.compile(r"^\s*(\d{1,3})\s*[/:.,\-]\s*(\d{1,3})\s*$")

def parse_surah_ayah(query: str):
    """
    Returns (surah_id, ayah_number) if query matches s/a pattern, else None.
    Supports / : , . - separators.
    """
    if not query or not query.strip():
        return None
    m = _PATTERN.match(query.strip())
    if not m:
        return None
    try:
        s = int(m.group(1))
        a = int(m.group(2))
    except ValueError:
        return None
    # basic range check (will be validated against DB)
    if 1 <= s <= 114 and 1 <= a <= 286:  # 286 is max ayah (Bakara)
        return (s, a)
    return None

def is_search_query(query: str) -> bool:
    return parse_surah_ayah(query) is not None
