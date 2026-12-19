"""Numeric booking codes (6-digit with Luhn check digit) and Bangladesh mobile phone normalisation."""
import re
import secrets

_BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_ASCII_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_EN_WORDS = {
    "0": "zero",
    "1": "one",
    "2": "two",
    "3": "three",
    "4": "four",
    "5": "five",
    "6": "six",
    "7": "seven",
    "8": "eight",
    "9": "nine",
}

_PHONE_RE = re.compile(r"^01[3-9]\d{8}$")

# Spoken English/Bengali digit words for natural voice phone parsing (e.g. "ডাবল ফাইভ" -> "55")
_WORD_TO_DIGIT = {
    "zero": "0", "oh": "0", "জিরো": "0", "শূন্য": "0", "শুন্য": "0",
    "one": "1", "ওয়ান": "1", "এক": "1",
    "two": "2", "টু": "2", "দুই": "2",
    "three": "3", "থ্রি": "3", "তিন": "3",
    "four": "4", "ফোর": "4", "চার": "4",
    "five": "5", "ফাইভ": "5", "পাঁচ": "5", "পাচ": "5",
    "six": "6", "সিক্স": "6", "ছয়": "6", "ছয়": "6",
    "seven": "7", "সেভেন": "7", "সাত": "7",
    "eight": "8", "এইট": "8", "আট": "8",
    "nine": "9", "নাইন": "9", "নয়": "9", "নয়": "9",
}
_REPEAT_WORDS = {"double": 2, "ডাবল": 2, "triple": 3, "ট্রিপল": 3}


def _to_ascii_digits(text: str) -> str:
    return (text or "").translate(_BN_TO_ASCII)


def extract_phone_from_speech(raw: str) -> str | None:
    """Parse mixed Bengali/English digit groups, filler words, and 'double five'/'ডাবল ফাইভ'."""
    if not raw:
        return None
    text = _to_ascii_digits(raw).lower()
    tokens = re.findall(r"[0-9]+|[a-z]+|[\u0980-\u09ff]+", text)
    digits = []
    repeat = 1
    for tok in tokens:
        if tok in _REPEAT_WORDS:
            repeat = _REPEAT_WORDS[tok]
            continue
        if tok.isdigit():
            if repeat > 1 and len(tok) == 1:
                digits.append(tok * repeat)
            else:
                digits.append(tok)
            repeat = 1
            continue
        if tok in _WORD_TO_DIGIT:
            digits.append(_WORD_TO_DIGIT[tok] * repeat)
            repeat = 1
            continue
        repeat = 1
    joined = "".join(digits)
    if joined.startswith("880") and len(joined) == 13:
        joined = joined[2:]
    return joined if _PHONE_RE.match(joined) else None


def normalise_phone(raw: str) -> str | None:
    if not raw:
        return None
    s = _to_ascii_digits(raw).strip()
    digits = re.sub(r"[\s\-()]+", "", s)
    if digits.startswith("+88"):
        digits = digits[3:]
    elif digits.startswith("88") and len(digits) == 13:
        digits = digits[2:]
    if _PHONE_RE.match(digits):
        return digits
    return extract_phone_from_speech(raw)


def _luhn_check_digit(body: str) -> str:
    total = 0
    for idx, ch in enumerate(reversed(body)):
        d = int(ch)
        if idx % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - (total % 10)) % 10)


def new_booking_code() -> str:
    body = f"{secrets.randbelow(100_000):05d}"
    return body + _luhn_check_digit(body)


def valid_booking_code(code: str) -> bool:
    if not code:
        return False
    c = _to_ascii_digits(code).strip()
    if len(c) != 6 or not c.isdigit():
        return False
    return _luhn_check_digit(c[:5]) == c[5]


def find_code_in_text(text: str) -> str | None:
    if not text:
        return None
    ascii_text = _to_ascii_digits(text)
    # Collapse spaces/hyphens only between digits so spoken groups ("482 913") join,
    # while phone numbers (11 digits) stay 11 digits and are skipped.
    compact = re.sub(r"(?<=\d)[\s\-]+(?=\d)", "", ascii_text)
    for match in re.finditer(r"(?<!\d)(\d{6})(?!\d)", compact):
        candidate = match.group(1)
        if valid_booking_code(candidate):
            return candidate
    return None


def spoken_digits(digits: str, language: str = "bn") -> str:
    clean = _to_ascii_digits(digits).strip()
    if len(clean) == 11:
        groups = [clean[:5], clean[5:8], clean[8:]]
    elif len(clean) == 6:
        groups = [clean[:3], clean[3:]]
    else:
        groups = [clean]

    if language == "en":
        return ", ".join(" ".join(_EN_WORDS.get(ch, ch) for ch in g) for g in groups)
    return ", ".join(" ".join(ch.translate(_ASCII_TO_BN) for ch in g) for g in groups)
