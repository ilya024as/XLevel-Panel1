"""XGPT AUTOMOUSE · Persian Conversational Intelligence Evaluation Suite.

Evaluates Persian normalization, typo tolerance, single-intent accuracy,
compound multi-intent decomposition, and ambiguity handling against
comprehensive real-world engineering user prompts.
"""
from __future__ import annotations

import unittest
from core.intelligence import intent


class TestPersianIntelligenceEval(unittest.TestCase):
    # Dataset: (Input Prompt, Expected Primary Intent, Expected Minimum Confidence, Is Compound)
    BENCHMARK_DATASET = [
        # Capability Queries
        ("سلام، دقیقاً چه کارهایی می‌تونی برام انجام بدی؟", "capability_query", 0.85, False),
        ("لیست ابزارها و قابلیت‌هات چیه؟", "capability_query", 0.85, False),
        ("چیکار میتونی بکنی؟ چه دسترسی‌هایی داری؟", "capability_query", 0.85, False),

        # Model Status & Diagnostics
        ("مدل‌ها درست کار نمیکنن، اتوسمارت کار می‌کنه؟", "model_status", 0.85, False),
        ("وضعیت مدل‌ها چطوره؟ فری‌توکن وصله یا نه؟", "model_status", 0.85, False),
        ("مشکل کجاست؟ چرا سیستم ارور میده؟", "diagnose", 0.85, False),
        ("سیستم رو عیب‌یابی کن و بفهم مشکل از کجاست", "diagnose", 0.85, False),

        # Terminal & Files
        ("دستور زیر رو توی شل اجرا کن: ls -la", "terminal_command", 0.82, False),
        ("فایل‌های پروژه و ساختار پوشه‌ها رو نشون بده", "file_inspect", 0.82, False),

        # Coding & Tests
        ("یه اسکریپت پایتون برای پردازش لاگ‌ها بنویس", "code_task", 0.82, False),
        ("تست‌های پروژه رو اجرا کن ببین سالمه یا نه", "test_run", 0.82, False),

        # Upgrades & Android
        ("سیستم رو ارتقا بده و بگو چه چیزی رو بهتر کنم؟", "upgrade_advice", 0.82, False),
        ("خودتو حرفه‌ای کن، پیشنهاد قدم بعدیت چیه؟", "upgrade_advice", 0.82, False),
        ("وضعیت adb و اتصال شیزوکو چطوره؟", "android_query", 0.82, False),

        # Compound Multi-intent Requests
        ("مدل‌ها درست کار نمی‌کنن، سپس تست‌ها رو اجرا کن", "model_status", 0.80, True),
        ("فایل‌های پروژه رو بررسی کن و همچنین وضعیت مدل‌ها رو چک کن", "file_inspect", 0.80, True),
    ]

    def test_persian_benchmark_evaluation(self):
        passed = 0
        total = len(self.BENCHMARK_DATASET)

        for prompt, expected_intent, min_conf, expected_compound in self.BENCHMARK_DATASET:
            analysis = intent.analyze_request(prompt)
            matched = (analysis.primary_intent == expected_intent)
            conf_ok = (analysis.confidence >= min_conf)
            compound_ok = (analysis.is_compound == expected_compound)

            if matched and conf_ok and compound_ok:
                passed += 1
            else:
                print(
                    f"\n[EVAL FAILED] Prompt: '{prompt}'\n"
                    f"  Expected: intent={expected_intent}, min_conf={min_conf}, compound={expected_compound}\n"
                    f"  Got: intent={analysis.primary_intent}, conf={analysis.confidence}, compound={analysis.is_compound}"
                )

        accuracy = (passed / total) * 100.0
        print(f"\nPersian Intelligence Benchmark: {passed}/{total} passed ({accuracy:.1f}%)")
        self.assertEqual(passed, total, f"Evaluation benchmark failed ({passed}/{total})")


if __name__ == "__main__":
    unittest.main()
