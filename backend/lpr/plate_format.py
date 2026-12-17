"""
License plate text validation and OCR clean-up.

Supported formats (checked in this order):
  * Indian standard:  KA 01 AB 1234  -> state(2 letters) district(1-2 digits)
                      series(0-3 letters) number(1-4 digits), e.g. KA01AB1234,
                      KA05M1234, DL3CAB1234, KA011234
  * Indian BH series: 22 BH 1234 AB   -> year(2 digits) BH number(4) letters(1-2)
  * UK style:         AB12CDE (7 chars), kept so older sample videos still work

OCR often confuses look-alike characters (O/0, I/1, B/8, S/5, ...). Each format
knows which positions must be letters and which digits, so those characters are
corrected position by position before the result is validated.
"""
import re

# Look-alike corrections
TO_DIGIT = {"O": "0", "D": "0", "Q": "0", "U": "0", "I": "1", "L": "1", "T": "1",
            "Z": "2", "J": "3", "A": "4", "S": "5", "G": "6", "B": "8"}
TO_LETTER = {"0": "O", "1": "I", "2": "Z", "3": "J", "4": "A", "5": "S",
             "6": "G", "7": "T", "8": "B"}

# Indian state / union-territory registration codes
INDIAN_STATE_CODES = {
    "AN", "AP", "AR", "AS", "BR", "CG", "CH", "DD", "DL", "DN", "GA", "GJ",
    "HP", "HR", "JH", "JK", "KA", "KL", "LA", "LD", "MH", "ML", "MN", "MP",
    "MZ", "NL", "OD", "OR", "PB", "PY", "RJ", "SK", "TG", "TN", "TR", "TS",
    "UA", "UK", "UP", "WB",
}

INDIAN_RE = re.compile(r"^([A-Z]{2})([0-9]{1,2})([A-Z]{0,3})([0-9]{1,4})$")
BH_RE = re.compile(r"^([0-9]{2})BH([0-9]{4})([A-Z]{1,2})$")
UK_RE = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z]{3}$")


def clean(text: str) -> str:
    """Upper-case and keep only ASCII letters/digits (drops spaces, dots, commas...)."""
    return "".join(ch for ch in str(text).upper() if ch.isascii() and ch.isalnum())


def _apply(text: str, pattern: str) -> str:
    """pattern has one char per position: 'L' = letter, 'D' = digit."""
    out = []
    for ch, kind in zip(text, pattern):
        if kind == "L":
            out.append(TO_LETTER.get(ch, ch))
        else:
            out.append(TO_DIGIT.get(ch, ch))
    return "".join(out)


def _indian_candidates(text: str):
    """Yield corrected spellings for every split the Indian format allows."""
    n = len(text)
    for district in (2, 1):
        for number in (4, 3, 2, 1):
            series = n - 2 - district - number
            if 0 <= series <= 3:
                yield _apply(text, "LL" + "D" * district + "L" * series + "D" * number)


def _parse_indian(text: str):
    if not 6 <= len(text) <= 11:
        return []
    found = []
    for cand in _indian_candidates(text):
        m = INDIAN_RE.match(cand)
        if m and m.group(1) in INDIAN_STATE_CODES:
            found.append(cand)
    return found


def _parse_bh(text: str):
    if len(text) not in (9, 10):
        return []
    cand = _apply(text, "DD" + "LL" + "DDDD" + "L" * (len(text) - 8))
    return [cand] if BH_RE.match(cand) else []


def _parse_uk(text: str):
    if len(text) != 7:
        return []
    cand = _apply(text, "LLDDLLL")
    return [cand] if UK_RE.match(cand) else []


def normalize_plate(raw_text: str):
    """
    Return (plate, region) for text that looks like a real plate, else (None, None).
    region is 'IN', 'IN-BH' or 'UK'. When several readings fit, the one that
    needed the fewest OCR corrections wins; Indian readings whose number part is
    not 4 digits cost a little extra, since current plates use 4-digit numbers.
    Ties prefer BH, then Indian, then UK.
    """
    text = clean(raw_text)
    best = None
    for rank, (parser, region) in enumerate(((_parse_bh, "IN-BH"), (_parse_indian, "IN"), (_parse_uk, "UK"))):
        for cand in parser(text):
            cost = float(sum(a != b for a, b in zip(text, cand)))
            if region == "IN" and len(INDIAN_RE.match(cand).group(4)) != 4:
                cost += 1.5
            key = (cost, rank)
            if best is None or key < best[0]:
                best = (key, cand, region)
    if best is None:
        return None, None
    return best[1], best[2]


def format_display(plate: str, region: str) -> str:
    """Human-friendly spacing: 'KA 01 AB 1234', '22 BH 1234 AB', 'AB12 CDE'."""
    if region == "IN":
        m = INDIAN_RE.match(plate)
        if m:
            return " ".join(part for part in m.groups() if part)
    if region == "IN-BH":
        m = BH_RE.match(plate)
        if m:
            return f"{m.group(1)} BH {m.group(2)} {m.group(3)}"
    if region == "UK" and len(plate) == 7:
        return f"{plate[:4]} {plate[4:]}"
    return plate
