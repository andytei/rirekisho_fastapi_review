import re


def to_katakana(s: str) -> str:
    if s is None:
        return None
    return re.sub(r"\s+", "", s)


def wareki_to_ymd(s: str) -> str:
    if not s:
        return s
    m = re.search(r'(令和|平成|昭和)\s*(\d+|元)\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日', s)
    if not m:
        m2 = re.search(r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', s)
        if m2:
            y, mo, d = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
            return f"{y:04d}-{mo:02d}-{d:02d}"
        return s
    era, year, month, day = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    base = {'令和': 2019, '平成': 1989, '昭和': 1926}[era]
    y = base if year == '元' else base + int(year) - 1
    return f"{y:04d}-{month:02d}-{day:02d}"


def normalize_candidate(c: dict) -> dict:
    if not c:
        return c
    if 'フリガナ' in c and isinstance(c['フリガナ'], str):
        c['フリガナ'] = to_katakana(c['フリガナ'])
    if '生年月日' in c and isinstance(c['生年月日'], str):
        c['生年月日'] = wareki_to_ymd(c['生年月日'])
    if '電話番号' in c and isinstance(c['電話番号'], str):
        digits = re.sub(r"[^0-9]", "", c['電話番号'])
        if len(digits) >= 10:
            if len(digits) == 10:
                c['電話番号'] = f"{digits[0:2]}-{digits[2:6]}-{digits[6:10]}"
            elif len(digits) == 11:
                c['電話番号'] = f"{digits[0:3]}-{digits[3:7]}-{digits[7:11]}"
            else:
                c['電話番号'] = digits
    return c