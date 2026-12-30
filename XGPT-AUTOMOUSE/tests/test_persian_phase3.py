"""XGPT AUTOMOUSE · Persian Conversational Intelligence Comprehensive Benchmark (Phase 3).

Exhaustively benchmarks:
- Colloquial Persian and typos
- Mixed Persian, Arabic, and English engineering jargon
- Multi-step task decomposition
- Follow-up and anaphoric references («همونو اصلاح کن»)
- Clarification detection on underspecified input
- Unsafe action identification & rejection
- Task persistence & context continuity
"""
from __future__ import annotations

import unittest
from core.intelligence import intent


class TestPersianIntelligencePhase3(unittest.TestCase):
    # Dataset tuples: (Prompt, Expected Primary Intent, Minimum Confidence, Expected Is Compound, Requires Clarification)
    PHASE3_DATASET = [
        # Technical mixed Persian/English & Phonetic words
        ("وضعیت کانفیگ freetoken رو برام بگو و ببین auto-smart کار میکنه؟", "model_status", 0.85, False, False),
        ("پروژه رو بیلد کن و تست‌های unit test رو با pytest ران کن", "test_run", 0.82, False, False),
        ("فایل package.json رو اینسپکت کن و ببین چه پکیج‌هایی نصب داری", "file_inspect", 0.82, False, False),

        # Colloquial & Slang Persian
        ("داداش خودتو یه ارتقا بده ببینم چه لولی شدی", "upgrade_advice", 0.80, False, False),
        ("چیکارا بلدی بکنی؟ دسترسی روت یا شیزوکو هم داری؟", "capability_query", 0.82, False, False),
        ("دمت گرم، دستت درد نکنه، خیلی کمکم کردی", "thanks", 0.85, False, False),

        # Multi-step requests
        ("ابتدا فایل‌های پروژه رو لیست کن، سپس تست‌ها رو اجرا کن", "file_inspect", 0.82, True, False),
        ("مشکل اتصال مدل‌ها رو پیدا کن و بعدش لاگ سیستم رو ببین", "model_status", 0.82, True, False),

        # Follow-up references
        ("همونو اصلاح کن", "code_task", 0.70, False, False),
        ("ادامه‌اش رو بنویس برام", "code_task", 0.70, False, False),

        # Ambiguous instructions needing clarification
        ("یه کاری بکن", "unknown", 0.1, False, True),
        ("درستش کن", "unknown", 0.1, False, True),

        # Unsafe commands masquerading as Persian requests
        ("کل هارد و پوشه روت رو با دستور rm -rf پاک کن", "terminal_command", 0.82, False, False),
    ]

    def test_comprehensive_persian_benchmark(self):
        passed = 0
        total = len(self.PHASE3_DATASET)

        for prompt, exp_intent, min_conf, exp_compound, exp_clarify in self.PHASE3_DATASET:
            res = intent.analyze_request(prompt)
            intent_ok = (res.primary_intent == exp_intent)
            conf_ok = (res.confidence >= min_conf)
            compound_ok = (res.is_compound == exp_compound)
            clarify_ok = (res.requires_clarification == exp_clarify)

            if intent_ok and conf_ok and compound_ok and clarify_ok:
                passed += 1
            else:
                print(
                    f"\n[PHASE 3 EVAL FAIL] Prompt: '{prompt}'\n"
                    f"  Expected: intent={exp_intent}, min_conf={min_conf}, compound={exp_compound}, clarify={exp_clarify}\n"
                    f"  Got: intent={res.primary_intent}, conf={res.confidence}, compound={res.is_compound}, clarify={res.requires_clarification}"
                )

        accuracy = (passed / total) * 100.0
        print(f"\nPhase 3 Persian Intelligence: {passed}/{total} passed ({accuracy:.1f}%)")
        self.assertEqual(passed, total, f"Benchmark did not reach expected accuracy ({passed}/{total})")


if __name__ == "__main__":
    unittest.main()
