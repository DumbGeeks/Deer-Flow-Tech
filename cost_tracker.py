"""
DeerFlow Pro — Cost Tracker
Real-time token and dollar tracking per task, per agent, per session.
Stores history so you can see cumulative spend over time.
"""

import json
import os
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional

COST_DB_PATH = "/mnt/user-data/memory/cost_history.json"

# Cost per 1M tokens (USD) — update as pricing changes
PRICING = {
    # Managers
    "claude-opus":       {"input": 15.00,  "output": 75.00},
    "gpt-4o":            {"input": 5.00,   "output": 15.00},
    "gemini-flash":      {"input": 0.10,   "output": 0.40},
    "deepseek-r1":       {"input": 0.55,   "output": 2.19},
    # Workers
    "worker-research":   {"input": 0.14,   "output": 0.28},
    "worker-code":       {"input": 5.00,   "output": 15.00},
    "worker-write":      {"input": 0.25,   "output": 1.25},
    "worker-data":       {"input": 0.14,   "output": 0.28},
    "worker-factcheck":  {"input": 0.25,   "output": 1.25},
}


@dataclass
class TokenUsage:
    model: str
    role: str           # manager or worker
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def calculate_cost(self):
        pricing = PRICING.get(self.model, {"input": 1.0, "output": 3.0})
        input_cost = (self.input_tokens / 1_000_000) * pricing["input"]
        output_cost = (self.output_tokens / 1_000_000) * pricing["output"]
        self.cost_usd = round(input_cost + output_cost, 6)
        return self.cost_usd


@dataclass
class TaskCost:
    task_id: str
    task_summary: str
    manager: str
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None
    usages: list = field(default_factory=list)
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    status: str = "running"  # running, completed, failed

    def add_usage(self, model: str, role: str, input_tokens: int, output_tokens: int):
        usage = TokenUsage(
            model=model,
            role=role,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )
        usage.calculate_cost()
        self.usages.append(asdict(usage))
        self.total_tokens += input_tokens + output_tokens
        self.total_cost_usd = round(self.total_cost_usd + usage.cost_usd, 6)
        _save_task(self)
        return usage

    def complete(self):
        self.completed_at = datetime.now().isoformat()
        self.status = "completed"
        _save_task(self)

    def to_display(self) -> dict:
        """Return formatted display data for the UI."""
        by_model = {}
        for u in self.usages:
            m = u["model"]
            if m not in by_model:
                by_model[m] = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
            by_model[m]["input_tokens"] += u["input_tokens"]
            by_model[m]["output_tokens"] += u["output_tokens"]
            by_model[m]["cost_usd"] += u["cost_usd"]

        return {
            "task_id": self.task_id,
            "task_summary": self.task_summary,
            "manager": self.manager,
            "status": self.status,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "total_tokens": f"{self.total_tokens:,}",
            "total_cost": f"${self.total_cost_usd:.4f}",
            "by_model": {
                m: {
                    "tokens": f"{v['input_tokens'] + v['output_tokens']:,}",
                    "cost": f"${v['cost_usd']:.4f}"
                }
                for m, v in by_model.items()
            }
        }


# ============================================================
# PERSISTENCE
# ============================================================
def _load_db() -> dict:
    if not os.path.exists(COST_DB_PATH):
        return {"tasks": {}, "lifetime_cost_usd": 0.0}
    try:
        with open(COST_DB_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {"tasks": {}, "lifetime_cost_usd": 0.0}


def _save_db(db: dict):
    os.makedirs(os.path.dirname(COST_DB_PATH), exist_ok=True)
    with open(COST_DB_PATH, "w") as f:
        json.dump(db, f, indent=2)


def _save_task(task: TaskCost):
    db = _load_db()
    db["tasks"][task.task_id] = asdict(task)
    db["lifetime_cost_usd"] = round(
        sum(t.get("total_cost_usd", 0) for t in db["tasks"].values()), 6
    )
    _save_db(db)


# ============================================================
# PUBLIC API
# ============================================================
def start_task(task_id: str, task_summary: str, manager: str) -> TaskCost:
    """Start tracking a new task."""
    task = TaskCost(
        task_id=task_id,
        task_summary=task_summary,
        manager=manager
    )
    _save_task(task)
    return task


def get_task(task_id: str) -> Optional[TaskCost]:
    """Retrieve a tracked task by ID."""
    db = _load_db()
    data = db["tasks"].get(task_id)
    if not data:
        return None
    task = TaskCost(**{k: v for k, v in data.items() if k != "usages"})
    task.usages = data.get("usages", [])
    return task


def get_session_summary() -> dict:
    """Get spending summary across all tasks."""
    db = _load_db()
    tasks = list(db["tasks"].values())
    completed = [t for t in tasks if t.get("status") == "completed"]
    running = [t for t in tasks if t.get("status") == "running"]

    return {
        "lifetime_cost": f"${db.get('lifetime_cost_usd', 0):.4f}",
        "total_tasks": len(tasks),
        "completed_tasks": len(completed),
        "running_tasks": len(running),
        "recent_tasks": [
            {
                "id": t["task_id"],
                "summary": t["task_summary"][:60] + "..." if len(t.get("task_summary","")) > 60 else t.get("task_summary",""),
                "cost": f"${t.get('total_cost_usd', 0):.4f}",
                "status": t.get("status", "unknown")
            }
            for t in sorted(tasks, key=lambda x: x.get("started_at",""), reverse=True)[:10]
        ]
    }


def estimate_cost(manager: str, estimated_total_tokens: int) -> dict:
    """
    Quick estimate before running a task.
    Assumes 30% manager tokens, 70% split across workers.
    """
    manager_tokens = int(estimated_total_tokens * 0.3)
    worker_tokens = estimated_total_tokens - manager_tokens

    m_pricing = PRICING.get(manager, {"input": 5.0, "output": 15.0})
    m_cost = (manager_tokens / 1_000_000) * ((m_pricing["input"] + m_pricing["output"]) / 2)

    # Average worker cost
    w_cost_avg = sum(
        (p["input"] + p["output"]) / 2
        for k, p in PRICING.items()
        if k.startswith("worker")
    ) / len([k for k in PRICING if k.startswith("worker")])

    w_cost = (worker_tokens / 1_000_000) * w_cost_avg
    total = round(m_cost + w_cost, 4)

    return {
        "estimated_tokens": f"{estimated_total_tokens:,}",
        "estimated_cost": f"${total:.4f}",
        "manager_cost": f"${m_cost:.4f}",
        "worker_cost": f"${w_cost:.4f}",
        "note": "Estimate only — actual cost may vary based on task complexity"
    }
