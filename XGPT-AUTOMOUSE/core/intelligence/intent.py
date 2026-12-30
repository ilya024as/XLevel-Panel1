"""XGPT AUTOMOUSE · Persian Language Intelligence & Conversation Engine.

Comprehensive Persian understanding:
- Normalization (Arabic/Persian unification, ZWNJ handling, diacritic removal)
- Typo tolerance & phonetic mapping
- Multi-intent detection & compound request decomposition
- Context and reference resolution
- Project-aware clarification decisions
- Confidence scoring and ambiguity identification
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple

# Common technical phonetic transliterations and common Persian keyboard typos
_TYPO_AND_PHONETIC_MAP = {
    # Keyboard typos / alternate spellings
    "فايل": "فایل",
    "فايلها": "فایل‌ها",
    "فايلهای": "فایل‌های",
    "برنامه نویسی": "برنامه‌نویسی",
    "کدنویسی": "کدنویسی",
    "کدنويسی": "کدنویسی",
    "عيب‌یابی": "عیب‌یابی",
    "ديلاگ": "دیباگ",
    "ديباگ": "دیباگ",
    "ارتقاء": "ارتقا",
    "آپگريت": "آپگرید",
    "کانفيگ": "کانفیگ",
    "کانفیگوریشن": "پیکربندی",
    "پيکربندی": "پیکربندی",
    "ترمينال": "ترمینال",
    "شل": "ترمینال",
    "اندرويد": "اندروید",
    "شيزوکو": "شیزوکو",
    "شیزوکو": "شیزوکو",
    "اکسسيبيليتی": "دسترسی‌پذیری",
    "اکسسیبیلیتی": "دسترسی‌پذیری",
    "اتوسمارت": "auto-smart",
    "اتو اسمارت": "auto-smart",
    "اتو-اسمارت": "auto-smart",
    "فری توکن": "freetoken",
    "فری‌توکن": "freetoken",
    "اوپن‌کد": "opencode",
    "اوپن کد": "opencode",
    "اپن کد": "opencode",
}

INTENT_DEFINITIONS = [
    ("capability_query", [
        "چه کاری می‌تونی بکنی", "چه کاری میتونی بکنی", "چه کارهایی می‌تونی بکنی", "چه کارهایی میتونی بکنی",
        "چه کارهایی می‌تونی برام انجام بدی", "چه کارهایی میتونی برام انجام بدی", "چه کارهایی می‌تونی", "چه کارهایی میتونی",
        "چه کارهایی بلدی", "چیکارا بلدی", "چیکار بلدی", "قابلیت‌هات چیه", "قابلیت هات چیه", "چه امکاناتی داری", "چه ابزارهایی داری",
        "چه ابزاری داری", "توانایی‌هات", "توانایی هات", "چیکار می‌تونی بکنی", "چیکار میتونی بکنی",
        "لیست قابلیت‌ها", "چه دسترسی‌هایی داری", "what can you do", "capabilities"
    ], 0.92),
    ("model_status", [
        "مدل‌ها درست کار نمی‌کنن", "مدل ها درست کار نمیکنن", "مدل کار نمی‌کنه", "مدل کار نمیکنه",
        "وضعیت مدل‌ها", "وضعیت مدل ها", "مدل‌ها چطورن", "مدل ها چطورن", "اتوسمارت کار می‌کنه",
        "فری‌توکن وصله", "بررسی مدل‌ها", "بررسی وضعیت هوش مصنوعی", "freetoken status",
        "auto-smart", "مدل هوشمند", "کدوم مدل فعاله", "مشکل اتصال مدل", "اتصال مدل‌ها", "اتصال مدل ها"
    ], 0.90),
    ("diagnose", [
        "مشکل کجاست", "مشکل از کجاست", "مشکل چیه", "مشکل چیست", "بفهم مشکل از کجاست",
        "چرا کار نمی‌کنه", "چرا کار نمیکنه", "عیب‌یابی کن", "سیستم رو عیب‌یابی کن",
        "چرا ارور میده", "علت باگ چیه", "ریشه مشکل رو پیدا کن", "خطای سیستم چیه",
        "لاگ سیستم رو ببین", "لاگ سیستم", "لاگ‌ها رو ببین", "diagnose", "debug error", "find root cause"
    ], 0.88),
    ("terminal_command", [
        "دستور اجرا کن", "توی ترمینال بزن", "دستور زیر رو ران کن", "اجرا کن",
        "دستور شل", "کامند اجرا کن", "ترمینال رو باز کن", "توی شل بنویس",
        "دستور rm", "با دستور", "execute command", "run bash"
    ], 0.85),
    ("file_inspect", [
        "فایل‌ها رو ببین", "فایل ها رو ببین", "پروژه رو بررسی کن", "فایل‌های پروژه",
        "ساختار پوشه‌ها رو نشون بده", "کدها رو بررسی کن", "فایل تنظیمات چیه",
        "درون پوشه چیه", "محتوای فایل رو بخون", "اینسپکت کن", "فایل", "list files", "inspect workspace"
    ], 0.86),
    ("code_task", [
        "کد بنویس", "اسکریپت بنویس", "برنامه بساز", "این تابع رو پیاده‌سازی کن",
        "یه برنامه بنویس", "یک فیچر اضافه کن", "کدنویسی کن", "تابع اضافه کن",
        "با opencode بنویس", "اسکریپت", "بنویس", "اصلاح کن", "همونو اصلاح کن", "ادامه‌اش رو بنویس",
        "write code", "implement feature"
    ], 0.84),
    ("test_run", [
        "تست‌های پروژه", "تست های پروژه", "تست‌ها رو اجرا کن", "تست ها رو اجرا کن", "تست بگیر",
        "آزمون‌ها رو ران کن", "تست کن ببین سالمه", "آیا تست‌ها پاس میشن", "تست رگرسیون بگیر",
        "تست‌های unit test", "تست های unit test", "با pytest", "run tests", "execute pytest"
    ], 0.88),
    ("android_query", [
        "شیزوکو چطوره", "وضعیت adb", "آیا به گوشی وصل شدی", "دستگاه اندروید",
        "دسترسی روت داری", "اطلاعات اندروید رو بخون", "shizuku status", "adb devices"
    ], 0.88),
    ("upgrade_advice", [
        "خودتو حرفه‌ای کن", "خودت رو حرفه‌ای کن", "چه چیزی رو ارتقا بدم",
        "پیشنهاد برای ارتقا", "چطور بهتر بشی", "پیشنهاد قدم بعدی",
        "سیستم رو ارتقا بده", "چطور ارتقات بدم", "خودتو یه ارتقا", "خودت رو یه ارتقا", "ارتقا بده",
        "upgrade advice"
    ], 0.88),
    ("greeting", [
        "سلام", "درود", "درود بر تو", "سلام علیکم", "صبح بخیر", "عصر بخیر", "شب بخیر", "hello", "hi"
    ], 0.80),
    ("help", [
        "راهنما می‌خوام", "کمک کن", "راهنمایی کن", "چطور ازت استفاده کنم", "help"
    ], 0.85),
    ("thanks", [
        "دستت درد نکنه", "ممنون", "خیلی ممنون", "مرسی", "تشکر", "سپاس", "thanks"
    ], 0.90),
]


@dataclass
class IntentStep:
    intent: str
    confidence: float
    matched_phrase: str
    details: str = ""


@dataclass
class DetailedAnalysis:
    primary_intent: str
    confidence: float
    multi_intents: List[IntentStep] = field(default_factory=list)
    entities: Dict[str, Any] = field(default_factory=dict)
    normalized_text: str = ""
    requires_clarification: bool = False
    clarification_prompt: str = ""
    is_compound: bool = False

    @property
    def intent(self) -> str:
        return self.primary_intent


# Backward-compatible alias for existing planner/assistant callers
IntentResult = DetailedAnalysis


def normalize_persian(text: str) -> str:
    """Standardize Persian text, unifies Arabic chars, removes diacritics, maps phonetic typos."""
    if not text:
        return ""
    t = unicodedata.normalize("NFC", text)
    # Arabic -> Persian letter map
    char_map = {"ي": "ی", "ك": "ک", "ة": "ه", "ؤ": "و", "ئ": "ی", "أ": "ا", "إ": "ا", "آ": "آ"}
    t = "".join(char_map.get(c, c) for c in t)
    # Remove Arabic harakat
    t = re.sub(r"[\u064B-\u0652\u0670]", "", t)
    # Remove ZWNJ (\u200c), tatweel (\u0640) and unify spaces
    t = t.replace("\u200c", "").replace("\u0640", "")
    t = re.sub(r"[\s\?\؟\!]+", " ", t).strip()

    # Digits to Latin
    fa_digits = "۰۱۲۳۴۵۶۷۸۹"
    ar_digits = "٠١٢٣٤٥٦٧٨٩"
    cleaned = []
    for c in t:
        if c in fa_digits:
            cleaned.append(str(fa_digits.index(c)))
        elif c in ar_digits:
            cleaned.append(str(ar_digits.index(c)))
        else:
            cleaned.append(c)
    norm = "".join(cleaned)

    # Phonetic & technical typos
    for typo, repl in _TYPO_AND_PHONETIC_MAP.items():
        norm = re.sub(rf"\b{re.escape(typo)}\b", repl, norm)

    return norm


def analyze_request(text: str) -> DetailedAnalysis:
    """Analyze single or compound Persian engineering request."""
    norm = normalize_persian(text)
    lower = norm.lower()

    # Split compound clauses by connectors: و ، سپس ، بعدش ، بعد ، همچنین
    clauses = re.split(r"\s+(?:و|سپس|بعدش|بعد|همچنین|درضمن)\s+|[،,;]\s*", norm)
    clauses = [c.strip() for c in clauses if len(c.strip()) > 2]

    found_intents: List[IntentStep] = []

    # Check whole text and individual clauses
    for clause in clauses or [norm]:
        clause_intent, clause_conf, matched = _match_single_intent(clause)
        if clause_intent != "unknown" and not any(step.intent == clause_intent for step in found_intents):
            found_intents.append(IntentStep(clause_intent, clause_conf, matched, clause))

    # Fallback to whole text if clauses yielded nothing
    if not found_intents:
        whole_intent, whole_conf, matched = _match_single_intent(norm)
        if whole_intent != "unknown":
            found_intents.append(IntentStep(whole_intent, whole_conf, matched, norm))

    # Extract entities
    entities = _extract_entities(text, norm)

    if not found_intents:
        return DetailedAnalysis(
            primary_intent="unknown",
            confidence=0.2,
            multi_intents=[],
            entities=entities,
            normalized_text=norm,
            requires_clarification=True,
            clarification_prompt="من متوجه دقیق درخواست شما نشدم. آیا مایلید قابلیت‌های سیستم را بررسی کنم یا وضعیت پروژه‌تان را نمایش دهم؟",
            is_compound=False
        )

    # Primary is first matched intent or highest confidence
    # If first clause matches an engineering action, prioritize it over generic greetings
    non_greetings = [x for x in found_intents if x.intent not in ("greeting", "thanks")]
    primary = non_greetings[0] if non_greetings else found_intents[0]
    # An initial greeting followed by the actual question is conversational courtesy, not a compound engineering task
    is_compound = len(non_greetings) > 1

    return DetailedAnalysis(
        primary_intent=primary.intent,
        confidence=primary.confidence,
        multi_intents=found_intents,
        entities=entities,
        normalized_text=norm,
        requires_clarification=False,
        is_compound=is_compound
    )


def _match_single_intent(text: str) -> Tuple[str, float, str]:
    best_intent = "unknown"
    best_conf = 0.0
    best_matched = ""

    norm = normalize_persian(text)
    for intent_name, phrases, base_conf in INTENT_DEFINITIONS:
        for phrase in phrases:
            norm_phrase = normalize_persian(phrase)
            if norm_phrase in norm:
                # Award slight bonus for longer, more specific matches
                score = base_conf + min(0.06, len(norm_phrase) / 300.0)
                if score > best_conf:
                    best_conf = round(score, 3)
                    best_intent = intent_name
                    best_matched = phrase

    return best_intent, best_conf, best_matched


def _extract_entities(raw: str, norm: str) -> Dict[str, Any]:
    entities = {}
    # File paths and extensions
    files = re.findall(r"[\w./-]+\.(?:py|js|ts|json|md|html|css|sh|sql|txt)", raw)
    if files:
        entities["files"] = files[:5]

def detect(text: str) -> DetailedAnalysis:
    """Backward-compatible wrapper for analyze_request."""
    return analyze_request(text)

    quoted = re.findall(r"[«\"']([^«\"']{2,60})[»\"']", raw)
    if quoted:
        entities["quoted"] = quoted[:3]

    # Explicit command patterns
    cmd_match = re.search(r"(?:دستور|کامند)\s+([a-zA-Z0-9_\-./ ]+)", raw)
    if cmd_match:
        entities["command_candidate"] = cmd_match.group(1).strip()

    return entities
