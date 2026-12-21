import re
from typing import Optional


HINDI_NUMBERS = {
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9,
    "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19,
    "बीस": 20, "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27, "अट्ठाइस": 28, "उनतीस": 29,
    "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "सौ": 100, "हज़ार": 1000, "हजार": 1000, "लाख": 100000, "करोड़": 10000000, "करोड": 10000000,
}

ENGLISH_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "crore": 10000000, "crores": 10000000,
}

# Romanized (Hinglish) spellings — what browser speech recognition often returns
# when a rural user speaks Hindi in a Latin-script transliteration.
HINGLISH_NUMBERS = {
    "shunya": 0, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "panchh": 5,
    "chah": 6, "chhe": 6, "chheh": 6,
    "saat": 7, "aath": 8, "nau": 9,
    "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnees": 19,
    "bees": 20, "ikkees": 21, "baees": 22, "taees": 23, "chaubees": 24,
    "pachees": 25, "chhabbees": 26, "sataees": 27, "atthaees": 28, "untees": 29,
    "tees": 30, "chalees": 40, "pachas": 50, "saath": 60,
    "sattar": 70, "assi": 80, "nabbe": 90,
    "sau": 100, "hazaar": 1000, "hazar": 1000, "hazzar": 1000,
    "lakh": 100000, "crore": 10000000,
}


def normalize_spoken_amount(transcript: str) -> Optional[int]:
    """
    Parses spoken Hindi, Hinglish (romanized) and English amounts into integer amounts.
    Examples:
      - 'तीस हज़ार रुपये' -> 30000
      - 'चौबीस हज़ार' -> 24000
      - 'bees hazaar rupaye' -> 20000   (Hinglish)
      - 'pachees hazaar' -> 25000       (Hinglish)
      - 'fifty thousand rupees' -> 50000
      - 'two lakh' -> 200000
      - '₹30,000' -> 30000
      - '20k' -> 20000
      - '2.5 lakh' -> 250000
    """
    if not transcript:
        return None

    cleaned = transcript.lower().strip()
    # Remove digit-grouping commas FIRST (30,000 -> 30000) so digits never split
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", cleaned)
    # Remove currency words (Hindi, Hinglish and English spellings)
    cleaned = re.sub(
        r"(?:\b(?:rupaye|rupayee|rupaya|rupees|rupee|inr)\b|\brs\.?(?![a-z])|₹|रुपये|रुपया|रुपए|रुपइये)",
        " ",
        cleaned,
    ).strip()

    # Compact shorthand: '20k' / '2.5k' -> '20000' / '2500'
    cleaned = re.sub(
        r"\b(\d+(?:\.\d+)?)\s*k\b",
        lambda m: str(int(float(m.group(1)) * 1000)),
        cleaned,
    ).strip()

    if not cleaned:
        return None

    # Direct digit match (pure numeric string like '30000')
    if re.fullmatch(r"\d+", cleaned):
        return int(cleaned)

    tokens = cleaned.split()
    total = 0.0
    current = 0.0

    combined_dict = {**HINDI_NUMBERS, **ENGLISH_NUMBERS, **HINGLISH_NUMBERS}

    found_any = False
    for tok in tokens:
        # Plain number token like "30" or decimal "2.5"
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            current += float(tok)
            found_any = True
            continue

        if tok in combined_dict:
            found_any = True
            val = combined_dict[tok]
            if val in (100, 1000, 100000, 10000000):
                if current == 0:
                    current = 1
                current *= val
                if val >= 1000:
                    total += current
                    current = 0.0
            else:
                current += val

    total += current
    result = int(total)
    return result if found_any and result > 0 else None


def normalize_identifier_with_leading_zeros(transcript: str) -> str:
    """
    Preserves leading zeros for phone numbers, IDs, and pin codes.
    Examples:
      - 'शून्य नौ आठ सात' -> '0987'
      - 'zero nine eight seven' -> '0987'
    """
    if not transcript:
        return ""

    digit_map = {
        "शून्य": "0", "zero": "0",
        "एक": "1", "one": "1",
        "दो": "2", "two": "2",
        "तीन": "3", "three": "3",
        "चार": "4", "four": "4",
        "पांच": "5", "पाँच": "5", "five": "5",
        "छह": "6", "छः": "6", "six": "6",
        "सात": "7", "seven": "7",
        "आठ": "8", "eight": "8",
        "नौ": "9", "nine": "9",
    }

    tokens = transcript.lower().strip().split()
    digits = []
    for tok in tokens:
        if tok in digit_map:
            digits.append(digit_map[tok])
        elif tok.isdigit():
            digits.append(tok)

    if digits:
        return "".join(digits)
    return transcript.strip()
