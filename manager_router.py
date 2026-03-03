"""
DeerFlow Pro — Auto Manager Router
Detects task type from user input and assigns the best manager model.
Falls back to Claude Opus if unclear.
Always allows manual override.
"""

from dataclasses import dataclass
from typing import Optional
import re

@dataclass
class ManagerDecision:
    model_name: str
    display_name: str
    reason: str
    confidence: float  # 0.0 - 1.0
    auto_selected: bool


# ============================================================
# MANAGER PROFILES
# ============================================================
MANAGERS = {
    "claude-opus": {
        "display_name": "Claude Opus",
        "emoji": "🧠",
        "specialty": "Research, writing, deep analysis",
        "color": "#7C3AED",
        "keywords": [
            "research", "analyze", "analysis", "report", "write", "writing",
            "investigate", "summarize", "summary", "compare", "comparison",
            "explain", "academic", "journal", "literature", "review",
            "history", "essay", "thesis", "paper", "study", "findings",
            "interview", "article", "blog", "news", "investigate", "brief"
        ],
        "weight": 1.0
    },
    "gpt-4o": {
        "display_name": "GPT-4o (Copilot)",
        "emoji": "⚡",
        "specialty": "Software, mobile, technical architecture",
        "color": "#059669",
        "keywords": [
            "build", "code", "coding", "app", "application", "android",
            "ios", "mobile", "software", "debug", "debugging", "program",
            "develop", "development", "deploy", "deployment", "api",
            "database", "function", "class", "method", "script", "backend",
            "frontend", "react", "python", "javascript", "kotlin", "swift",
            "fix", "bug", "error", "crash", "feature", "implement", "website"
        ],
        "weight": 1.0
    },
    "gemini-flash": {
        "display_name": "Gemini Flash",
        "emoji": "✨",
        "specialty": "Content creation, creative work, multimedia",
        "color": "#D97706",
        "keywords": [
            "create", "generate", "content", "video", "image", "photo",
            "blog", "social", "social media", "marketing", "campaign",
            "design", "creative", "story", "storytelling", "script",
            "caption", "post", "tweet", "instagram", "tiktok", "youtube",
            "podcast", "brand", "copy", "copywriting", "advertisement",
            "promotional", "visual", "graphic", "presentation", "slides"
        ],
        "weight": 1.0
    },
    "deepseek-r1": {
        "display_name": "DeepSeek R1",
        "emoji": "🔬",
        "specialty": "Science, math, deep logical reasoning",
        "color": "#DC2626",
        "keywords": [
            "science", "scientific", "math", "mathematics", "calculate",
            "calculation", "hypothesis", "experiment", "formula", "proof",
            "statistics", "statistical", "data science", "machine learning",
            "algorithm", "neural", "quantum", "physics", "chemistry",
            "biology", "genomics", "protein", "molecular", "theorem",
            "equation", "optimization", "regression", "probability"
        ],
        "weight": 1.0
    }
}


# ============================================================
# ROUTING LOGIC
# ============================================================
def detect_manager(user_task: str) -> ManagerDecision:
    """
    Analyze user task and return the best manager model.
    Uses keyword scoring with confidence weighting.
    """
    task_lower = user_task.lower()
    scores = {}

    for model_name, profile in MANAGERS.items():
        score = 0
        matched_keywords = []

        for keyword in profile["keywords"]:
            if keyword in task_lower:
                # Longer keywords = more specific = higher weight
                keyword_weight = len(keyword.split()) * 1.5
                score += keyword_weight
                matched_keywords.append(keyword)

        scores[model_name] = {
            "score": score,
            "keywords": matched_keywords
        }

    # Find winner
    best_model = max(scores, key=lambda m: scores[m]["score"])
    best_score = scores[best_model]["score"]

    # Calculate confidence (normalize against max possible)
    max_possible = len(MANAGERS[best_model]["keywords"]) * 2
    confidence = min(best_score / max_possible, 1.0) if max_possible > 0 else 0.0

    # Low confidence → fall back to Claude Opus
    if best_score == 0 or confidence < 0.05:
        return ManagerDecision(
            model_name="claude-opus",
            display_name=MANAGERS["claude-opus"]["display_name"],
            reason="Task type unclear — defaulting to Claude Opus for best general reasoning",
            confidence=0.5,
            auto_selected=True
        )

    profile = MANAGERS[best_model]
    matched = scores[best_model]["keywords"]
    reason = f"Detected keywords: {', '.join(matched[:3])} → best fit for {profile['specialty']}"

    return ManagerDecision(
        model_name=best_model,
        display_name=profile["display_name"],
        reason=reason,
        confidence=round(confidence, 2),
        auto_selected=True
    )


def get_all_managers() -> list:
    """Return all available managers for the UI selector."""
    return [
        {
            "name": name,
            "display_name": f"{p['emoji']} {p['display_name']}",
            "specialty": p["specialty"],
            "color": p["color"]
        }
        for name, p in MANAGERS.items()
    ]


def manual_override(model_name: str) -> ManagerDecision:
    """User manually selects a manager."""
    if model_name not in MANAGERS:
        raise ValueError(f"Unknown manager: {model_name}")

    profile = MANAGERS[model_name]
    return ManagerDecision(
        model_name=model_name,
        display_name=profile["display_name"],
        reason=f"Manually selected by user",
        confidence=1.0,
        auto_selected=False
    )


def generate_handoff_document(
    current_manager: str,
    new_manager: str,
    task_state: dict
) -> str:
    """
    Generate a handoff document when switching managers mid-task.
    This preserves all reasoning context for the incoming manager.
    """
    return f"""
# MANAGER HANDOFF DOCUMENT
## Generated automatically on manager switch

**Outgoing Manager:** {MANAGERS[current_manager]['display_name']}
**Incoming Manager:** {MANAGERS[new_manager]['display_name']}

---

## Original Task
{task_state.get('original_task', 'Not recorded')}

## What Has Been Completed
{task_state.get('completed_steps', 'Nothing completed yet')}

## Decisions Made (and WHY)
{task_state.get('decisions', 'No decisions recorded yet')}

## Approaches That FAILED (Do Not Retry)
{task_state.get('failed_approaches', 'None')}

## Current State of Files
{task_state.get('file_state', 'No files created yet')}

## What Is Still Pending
{task_state.get('pending_steps', 'All steps pending')}

## Sub-Agent Status
{task_state.get('subagent_status', 'No sub-agents spawned yet')}

## Recommended Next Action
{task_state.get('next_action', 'Review above and continue from pending steps')}

---
*Read this entire document before taking any action.*
*Do not retry failed approaches listed above.*
*Continue from pending steps only.*
"""


# ============================================================
# COST TRACKER INTEGRATION
# ============================================================
MANAGER_COSTS_PER_1M_TOKENS = {
    "claude-opus":   {"input": 15.00,  "output": 75.00},
    "gpt-4o":        {"input": 5.00,   "output": 15.00},
    "gemini-flash":  {"input": 0.10,   "output": 0.40},
    "deepseek-r1":   {"input": 0.55,   "output": 2.19},
}

WORKER_COSTS_PER_1M_TOKENS = {
    "worker-research":  {"input": 0.14,  "output": 0.28},   # deepseek-chat
    "worker-code":      {"input": 5.00,  "output": 15.00},  # gpt-4o
    "worker-write":     {"input": 0.25,  "output": 1.25},   # claude-haiku
    "worker-data":      {"input": 0.14,  "output": 0.28},   # deepseek-chat
    "worker-factcheck": {"input": 0.25,  "output": 1.25},   # claude-haiku
}

def estimate_task_cost(
    manager: str,
    manager_tokens: int,
    worker_usage: dict  # {"worker-research": 50000, "worker-code": 30000, ...}
) -> dict:
    """Estimate total cost of a task before/during execution."""
    breakdown = {}
    total = 0.0

    # Manager cost (split 40% input, 60% output estimate)
    m_cost = MANAGER_COSTS_PER_1M_TOKENS.get(manager, {"input": 5.0, "output": 15.0})
    m_input = (manager_tokens * 0.4 / 1_000_000) * m_cost["input"]
    m_output = (manager_tokens * 0.6 / 1_000_000) * m_cost["output"]
    breakdown[f"Manager ({manager})"] = round(m_input + m_output, 4)
    total += m_input + m_output

    # Worker costs
    for worker, tokens in worker_usage.items():
        w_cost = WORKER_COSTS_PER_1M_TOKENS.get(worker, {"input": 0.25, "output": 1.25})
        w_input = (tokens * 0.4 / 1_000_000) * w_cost["input"]
        w_output = (tokens * 0.6 / 1_000_000) * w_cost["output"]
        breakdown[f"Worker ({worker})"] = round(w_input + w_output, 4)
        total += w_input + w_output

    return {
        "breakdown": breakdown,
        "total_usd": round(total, 4),
        "total_display": f"${total:.4f}"
    }
