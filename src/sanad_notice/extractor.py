"""Deterministic Arabic/English school-notice extraction.

No network, no model calls, no storage. Same input -> same output.
Demo/prototype: every result carries needs_human_review guidance and
must be approved by a teacher before anything is sent to parents.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

MONTHS = {
    # Arabic (MSA + common Levantine/Gulf variants)
    "يناير": 1, "كانون الثاني": 1, "فبراير": 2, "شباط": 2, "مارس": 3,
    "آذار": 3, "ابريل": 4, "أبريل": 4, "نيسان": 4, "مايو": 5, "أيار": 5,
    "يونيو": 6, "حزيران": 6, "يوليو": 7, "تموز": 7, "اغسطس": 8,
    "أغسطس": 8, "آب": 8, "سبتمبر": 9, "أيلول": 9, "اكتوبر": 10,
    "أكتوبر": 10, "تشرين الأول": 10, "نوفمبر": 11, "تشرين الثاني": 11,
    "ديسمبر": 12, "كانون الأول": 12,
    # English
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7,
    "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12,
    "dec": 12,
}

WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة",
               "السبت", "الأحد"]  # index = date.weekday()

CATEGORIES = [
    ("exam", ["اختبار", "امتحان", "exam", "test", "quiz"]),
    ("fees", ["رسوم", "قسط", "دفع", "سداد", "fees", "payment", "tuition"]),
    ("trip", ["رحلة", "زيارة ميدانية", "trip", "field visit", "excursion"]),
    ("meeting", ["اجتماع", "لقاء أولياء", "مجلس أولياء", "meeting",
                 "parent-teacher"]),
    ("homework", ["واجب", "homework", "assignment", "مشروع"]),
    ("holiday", ["إجازة", "عطلة", "holiday", "no school", "تعليق الدراسة"]),
    ("document", ["إحضار", "مستند", "صورة شخصية", "جواز", "هوية",
                  "document", "bring", "passport"]),
    ("event", ["حفل", "فعالية", "مسابقة", "event", "celebration",
               "competition"]),
]

ACTION_PATTERNS = [
    ("pay", ["دفع", "سداد", "pay"]),
    ("sign", ["توقيع", "sign"]),
    ("bring", ["إحضار", "احضار", "bring"]),
    ("submit", ["تسليم", "submit", "hand in"]),
    ("attend", ["حضور", "attend"]),
    ("register", ["تسجيل", "register", "sign up"]),
    ("reply", ["الرد", "تأكيد الحضور", "reply", "confirm"]),
    ("prepare", ["تحضير", "مذاكرة", "prepare", "study"]),
]

ITEM_KEYWORDS = ["دفتر", "كتاب", "قلم", "زي رياضي", "زي مدرسي", "طعام",
                 "ماء", "قبعة", "صورة شخصية", "نسخة", "آلة حاسبة",
                 "notebook", "book", "pen", "sports uniform", "lunch",
                 "water", "photo", "calculator", "copy"]

LOCATION_PATTERNS = [
    r"(?:في|بـ|ب)\s+(قاعة[^\n،,.]{0,40})",
    r"(?:في|بـ|ب)\s+(مسرح[^\n،,.]{0,40})",
    r"(?:في|بـ|ب)\s+(مكتبة[^\n،,.]{0,40})",
    r"(?:في|بـ|ب)\s+(ملعب[^\n،,.]{0,40})",
    r"(?:at|in)\s+(the\s+(?:school\s+)?(?:hall|library|theatre|theater|gym|auditorium))",
]

PII_PATTERNS = [
    ("phone", re.compile(r"(?:\+?971|0)?[\s-]?5\d[\s-]?\d{3}[\s-]?\d{4}")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("emirates_id_like", re.compile(r"\b784[-\s]?\d{4}[-\s]?\d{7}[-\s]?\d\b")),
    ("long_number", re.compile(r"\b\d{10,}\b")),
]


def normalize(text: str) -> str:
    return text.translate(AR_DIGITS)


def redact_pii(text: str) -> tuple[str, list[str]]:
    found: list[str] = []
    out = text
    for name, pat in PII_PATTERNS:
        if pat.search(out):
            found.append(name)
            out = pat.sub(f"[redacted:{name}]", out)
    return out, found


def _valid(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def extract_dates(text: str, reference: date) -> list[dict]:
    t = normalize(text)
    found: dict[str, dict] = {}

    def add(dt: date | None, raw: str, kind: str, ambiguous: bool = False):
        if dt is None:
            return
        key = dt.isoformat()
        if key not in found:
            found[key] = {
                "date": key,
                "weekday_ar": WEEKDAYS_AR[dt.weekday()],
                "weekday_en": dt.strftime("%A"),
                "raw": raw.strip(),
                "kind": kind,
                "ambiguous": ambiguous,
                "days_from_reference": (dt - reference).days,
            }

    # dd/mm/yyyy or dd-mm-yyyy (day-first, UAE convention; flag if swappable)
    for m in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", t):
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        add(_valid(y, mo, d), m.group(0), "numeric",
            ambiguous=(d <= 12 and mo <= 12 and d != mo))
    # yyyy-mm-dd
    for m in re.finditer(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t):
        add(_valid(int(m.group(1)), int(m.group(2)), int(m.group(3))),
            m.group(0), "iso")
    # dd Month yyyy / Month dd, yyyy
    month_alt = "|".join(sorted((re.escape(k) for k in MONTHS),
                                 key=len, reverse=True))
    for m in re.finditer(rf"\b(\d{{1,2}})\s+({month_alt})\.?\s+(\d{{4}})\b",
                         t, re.IGNORECASE):
        add(_valid(int(m.group(3)), MONTHS[m.group(2).lower()],
                   int(m.group(1))), m.group(0), "month_name")
    for m in re.finditer(rf"\b({month_alt})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b",
                         t, re.IGNORECASE):
        add(_valid(int(m.group(3)), MONTHS[m.group(1).lower()],
                   int(m.group(2))), m.group(0), "month_name")
    # Relative days
    if re.search(r"\bاليوم\b|\btoday\b", t, re.IGNORECASE):
        add(reference, "اليوم/today", "relative")
    if re.search(r"\bغداً\b|\bغدا\b|\btomorrow\b", t, re.IGNORECASE):
        add(reference + timedelta(days=1), "غداً/tomorrow", "relative")
    if re.search(r"بعد غد|day after tomorrow", t, re.IGNORECASE):
        add(reference + timedelta(days=2), "بعد غد", "relative")

    return sorted(found.values(), key=lambda x: x["date"])


def extract_times(text: str) -> list[dict]:
    t = normalize(text)
    out: list[dict] = []
    seen: set[str] = set()
    pat = re.compile(
        r"\b(\d{1,2})(?::(\d{2}))?\s*"
        r"(صباحاً|صباحا|مساءً|مساء|ظهراً|ظهرا|am|pm|a\.m\.|p\.m\.)?",
        re.IGNORECASE)
    for m in re.finditer(r"(?:الساعة|at)\s+" + pat.pattern, t, re.IGNORECASE):
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        suffix = (m.group(3) or "").lower()
        if hour > 23 or minute > 59:
            continue
        if suffix in ("مساءً", "مساء", "pm", "p.m.") and hour < 12:
            hour += 12
        if suffix in ("ظهراً", "ظهرا") and hour < 12:
            hour += 12
        if suffix in ("صباحاً", "صباحا", "am", "a.m.") and hour == 12:
            hour = 0
        key = f"{hour:02d}:{minute:02d}"
        if key not in seen:
            seen.add(key)
            out.append({"time_24h": key, "raw": m.group(0).strip(),
                        "meridiem_stated": bool(suffix)})
    return out


def extract_amounts(text: str) -> list[dict]:
    t = normalize(text)
    out: list[dict] = []
    pat = re.compile(
        r"(?:AED|د\.إ|درهم(?:اً|ا)?)\s*(\d[\d,]*(?:\.\d{1,2})?)"
        r"|(\d[\d,]*(?:\.\d{1,2})?)\s*(?:AED|د\.إ|درهم(?:اً|ا)?)",
        re.IGNORECASE)
    for m in pat.finditer(t):
        raw_num = m.group(1) or m.group(2)
        try:
            value = float(raw_num.replace(",", ""))
        except ValueError:
            continue
        out.append({"amount_aed": value, "raw": m.group(0).strip()})
    return out


def extract_classes(text: str) -> list[str]:
    t = normalize(text)
    out: list[str] = []
    for m in re.finditer(
            r"(?:للصف|الصف|صف|grade|class)\s+([0-9]{1,2}|الأول|الثاني|الثالث|"
            r"الرابع|الخامس|السادس|السابع|الثامن|التاسع|العاشر|"
            r"الحادي عشر|الثاني عشر)(?:\s*[-/]\s*([A-Za-zأ-ي]))?",
            t, re.IGNORECASE):
        label = m.group(0).strip()
        if label not in out:
            out.append(label)
    return out


def classify(text: str) -> str:
    low = normalize(text).lower()
    best, best_hits = "general", 0
    for name, keys in CATEGORIES:
        hits = sum(1 for k in keys if k.lower() in low)
        if hits > best_hits:
            best, best_hits = name, hits
    return best


def extract_actions(text: str) -> list[str]:
    low = normalize(text).lower()
    return [name for name, keys in ACTION_PATTERNS
            if any(k.lower() in low for k in keys)]


def extract_items(text: str) -> list[str]:
    low = normalize(text).lower()
    return [k for k in ITEM_KEYWORDS if k.lower() in low]


def extract_locations(text: str) -> list[str]:
    out: list[str] = []
    for pat in LOCATION_PATTERNS:
        for m in re.finditer(pat, text, re.IGNORECASE):
            loc = m.group(1).strip()
            if loc not in out:
                out.append(loc)
    return out


def _title(text: str) -> str:
    for line in text.splitlines():
        line = line.strip(" -*•\t")
        if len(line) >= 4:
            return line[:120]
    return "School notice"


def parent_messages(result: dict) -> dict:
    dates = result["dates"]
    times = result["times"]
    amounts = result["amounts"]
    date_ar = (f"{dates[0]['weekday_ar']} {dates[0]['date']}"
               if dates else "سيُؤكَّد التاريخ من المدرسة")
    date_en = (f"{dates[0]['weekday_en']} {dates[0]['date']}"
               if dates else "date to be confirmed by the school")
    time_ar = f" الساعة {times[0]['time_24h']}" if times else ""
    time_en = f" at {times[0]['time_24h']}" if times else ""
    amount_ar = (f" المبلغ: {amounts[0]['amount_aed']:g} درهم."
                 if amounts else "")
    amount_en = (f" Amount: AED {amounts[0]['amount_aed']:g}."
                 if amounts else "")
    items_ar = (" يرجى إحضار: " + "، ".join(result["items_to_bring"]) + "."
                if result["items_to_bring"] else "")
    items_en = (" Please bring: " + ", ".join(result["items_to_bring"]) + "."
                if result["items_to_bring"] else "")
    return {
        "ar": (f"أولياء الأمور الكرام، نود إعلامكم بشأن: {result['title']}. "
               f"الموعد: {date_ar}{time_ar}.{amount_ar}{items_ar} "
               f"يرجى التأكيد بعد مراجعة المعلم لهذه الرسالة."),
        "en": (f"Dear parents, please note: {result['title']}. "
               f"Date: {date_en}{time_en}.{amount_en}{items_en} "
               f"Please confirm after the teacher reviews this message."),
    }


def extract_notice(text: str, reference_date: str | None = None,
                   locale: str = "ar") -> dict:
    """Extract structured fields from one school notice.

    reference_date: ISO date used to resolve اليوم/غداً (defaults to today).
    Output is deterministic and contains no stored/personal data: detected
    phone/email/ID-like strings are redacted from echoed text.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    if len(text) > 20000:
        raise ValueError("text exceeds 20000 characters")
    reference = (date.fromisoformat(reference_date)
                 if reference_date else date.today())
    clean, pii_found = redact_pii(text)

    dates = extract_dates(clean, reference)
    result: dict = {
        "title": _title(clean),
        "category": classify(clean),
        "dates": dates,
        "times": extract_times(clean),
        "amounts": extract_amounts(clean),
        "classes": extract_classes(clean),
        "actions": extract_actions(clean),
        "items_to_bring": extract_items(clean),
        "locations": extract_locations(clean),
        "pii_redacted": pii_found,
        "reference_date": reference.isoformat(),
        "locale": locale,
    }
    warnings: list[str] = []
    if not dates:
        warnings.append("no_date_found")
    if any(d["ambiguous"] for d in dates):
        warnings.append("ambiguous_numeric_date_day_first_assumed")
    if any(d["days_from_reference"] < 0 for d in dates):
        warnings.append("date_in_past_check_year")
    if pii_found:
        warnings.append("personal_data_redacted_do_not_forward_original")
    result["warnings"] = warnings
    result["confidence"] = round(
        0.35
        + (0.25 if dates else 0)
        + (0.1 if result["times"] else 0)
        + (0.1 if result["category"] != "general" else 0)
        + (0.1 if result["actions"] else 0)
        - (0.15 if "ambiguous_numeric_date_day_first_assumed" in warnings else 0),
        2)
    result["needs_human_review"] = True
    result["teacher_checklist"] = [
        "Verify date, time, amount and class against the original notice.",
        "Approve or edit the parent message before sending.",
        "Never forward the original if personal data was redacted.",
    ]
    result["parent_message_draft"] = parent_messages(result)
    return result
