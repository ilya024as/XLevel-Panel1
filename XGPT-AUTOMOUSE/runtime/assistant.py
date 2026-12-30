"""XGPT AUTOMOUSE · High-level Assistant Coordinator.

Glues together:
- Conversation and Persian Intelligence
- Planning and Execution
- Capability Registry and Live Probes
- Self-awareness, Diagnostics, and Greeting
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from core.intelligence import intent, persian
from core.planning import planner
from core.self_awareness import advisor, diagnostics, probes, report
from core.self_awareness.registry import CapabilityRegistry


class AssistantContext:
    def __init__(self, workspace_root: Path, store: Any, settings: dict):
        self.workspace_root = workspace_root
        self.store = store
        self.settings = settings


class XGPTAssistant:
    def __init__(self, workspace_root: Path, store: Any, registry: CapabilityRegistry, gateway: Any, settings: dict):
        self.workspace_root = workspace_root
        self.store = store
        self.registry = registry
        self.gateway = gateway
        self.settings = settings
        self.ctx = AssistantContext(workspace_root, store, settings)
        self.diagnostic_engine = diagnostics.DiagnosticEngine(store, gateway, workspace_root)
        self.upgrade_advisor = advisor.UpgradeAdvisor(registry)

    def run_all_probes(self) -> Dict[str, Any]:
        """Execute real capability probes for all registered capabilities and record results."""
        results = {}
        for cap in self.registry.all():
            cap_id = cap["id"]
            probe_name = None
            for defn in probes.CAPABILITY_DEFINITIONS if hasattr(probes, "CAPABILITY_DEFINITIONS") else []:
                if defn["id"] == cap_id:
                    probe_name = defn.get("probe")
                    break
            
            # Map known probes
            fn = getattr(probes, f"probe_{cap_id.replace('.', '_')}", None)
            if not fn:
                # Try parts
                part = cap_id.split(".")[0]
                fn = getattr(probes, f"probe_{part}", None)

            if fn:
                try:
                    res = fn(self.ctx)
                    self.registry.record_test(
                        cap_id,
                        res.get("state", "UNKNOWN"),
                        res,
                        res.get("performance"),
                        res.get("version", "")
                    )
                    results[cap_id] = res
                except Exception as e:
                    fail_res = {"state": "FAILED", "detail": f"استثنا در پروب: {e}"}
                    self.registry.record_test(cap_id, "FAILED", fail_res)
                    results[cap_id] = fail_res
        return results

    def get_greeting(self, since_iso: str | None = None) -> str:
        """Produce the Intelligent Capability Greeting based on events since user's last session."""
        if since_iso:
            events = self.registry.events_since(since_iso)
        else:
            events = self.registry.events_since("1970-01-01T00:00:00")
        
        greeting = report.change_greeting(self.registry, events)
        if not greeting:
            greeting = (
                "سلام! من دستیار هوشمند مهندسی XGPT AUTOMOUSE هستم.\n"
                "محیط آماده به کار است. می‌توانید قابلیت‌های من را بپرسید یا دستوری بفرستید."
            )
        return greeting

    def handle_message(self, text: str, conversation_id: str | None = None) -> Dict[str, Any]:
        """Process an incoming Persian or English message."""
        detected_intent = intent.detect(text)
        
        # Build immediate response based on intent and live state
        if detected_intent.intent == "capability_query":
            reply = report.capability_report(self.registry)
            return {"reply": reply, "intent": detected_intent.intent, "plan": []}

        if detected_intent.intent == "upgrade_advice":
            recs = self.upgrade_advisor.generate_recommendations()
            if not recs:
                reply = "در حال حاضر هیچ ارتقای فوری پیشنهاد نمی‌شود. تمام قابلیت‌های اصلی بررسی شده‌اند."
            else:
                lines = ["پیشنهادات ارتقای مهندسی بر اساس شواهد زنده سیستم:\n"]
                for i, r in enumerate(recs, 1):
                    lines.append(f"{i}. **{r['title']}**")
                    lines.append(f"   علت: {r['problem']}")
                    lines.append(f"   راهکار: {r['proposed_upgrade']}")
                    lines.append(f"   بهبود مورد انتظار: {r['expected_improvement']}\n")
                reply = "\n".join(lines)
            return {"reply": reply, "intent": detected_intent.intent, "plan": []}

        if detected_intent.intent == "model_status":
            freetoken_cap = self.registry.get("freetoken.gateway") or {}
            state = freetoken_cap.get("state", "UNKNOWN")
            detail = (freetoken_cap.get("test_result") or {}).get("detail", "تستی ثبت نشده است.")
            reply = (
                f"وضعیت گیت‌وی مدل FreeToken:\n"
                f"• وضعیت: **{state}**\n"
                f"• جزئیات زنده: {detail}\n\n"
                "مدل ترجیحی XGPT AUTOMOUSE برای استدلال مهندسی `auto-smart` است. "
                "در صورتی که FreeToken در دسترس نباشد، سیستم به شما اطلاع داده و عملکردهای مستقل از مدل را ادامه می‌دهد."
            )
            return {"reply": reply, "intent": detected_intent.intent, "plan": []}

        # General plan
        task_plan = planner.plan_for(detected_intent, text)
        plan_summary = planner.summarize(task_plan)
        
        reply = (
            f"پیام شما بررسی شد.\n"
            f"قصد تشخیص داده شده: **{detected_intent.intent}** (اطمینان: {detected_intent.confidence})\n\n"
            f"{plan_summary}\n\n"
            "من در حال حاضر برای هرگونه اقدام با ریسک متوسط یا بالا از شما تأیید خواهم گرفت."
        )
        return {"reply": reply, "intent": detected_intent.intent, "plan": task_plan}
