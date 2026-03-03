"""
DeerFlow Pro — Notification System
Uses Resend for email (free tier: 3,000 emails/month, no credit card).
Notifies you when tasks complete, need input, or hit errors.
"""

import os
import json
import urllib.request
import urllib.parse
from datetime import datetime


RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
FROM_EMAIL = os.getenv("NOTIFY_FROM_EMAIL", "deerflow@yourdomain.com")
TO_EMAIL = os.getenv("USER_EMAIL", "")


def _send_via_resend(to: str, subject: str, html: str) -> dict:
    """Send email via Resend API."""
    if not RESEND_API_KEY:
        return {"error": "RESEND_API_KEY not configured"}

    payload = json.dumps({
        "from": FROM_EMAIL,
        "to": [to],
        "subject": subject,
        "html": html
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


def _base_template(title: str, content: str, color: str = "#7C3AED") -> str:
    """Base HTML email template."""
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #0f0f0f; color: #e0e0e0; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #1a1a1a;
                  border-radius: 12px; overflow: hidden; }}
    .header {{ background: {color}; padding: 24px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 22px; }}
    .header p {{ color: rgba(255,255,255,0.8); margin: 8px 0 0; font-size: 14px; }}
    .body {{ padding: 24px; }}
    .body p {{ line-height: 1.6; margin: 0 0 16px; }}
    .detail-box {{ background: #252525; border-radius: 8px; padding: 16px;
                   margin: 16px 0; border-left: 3px solid {color}; }}
    .detail-box pre {{ margin: 0; font-size: 13px; color: #a0a0a0;
                        white-space: pre-wrap; word-break: break-word; }}
    .footer {{ text-align: center; padding: 16px; color: #555; font-size: 12px;
               border-top: 1px solid #2a2a2a; }}
    .badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px;
              font-size: 12px; font-weight: 600; background: {color};
              color: white; margin-bottom: 12px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>🦌 DeerFlow Pro</h1>
      <p>{title}</p>
    </div>
    <div class="body">
      {content}
    </div>
    <div class="footer">
      DeerFlow Pro · {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
    </div>
  </div>
</body>
</html>
"""


# ============================================================
# NOTIFICATION TYPES
# ============================================================

def notify_task_complete(
    task_id: str,
    task_summary: str,
    manager_used: str,
    total_cost: str,
    output_url: str = "",
    duration_minutes: float = 0
) -> dict:
    """Send email when a task completes successfully."""
    if not TO_EMAIL:
        return {"skipped": "USER_EMAIL not configured"}

    content = f"""
    <div class="badge">✅ Task Complete</div>
    <p><strong>Task:</strong> {task_summary}</p>
    <div class="detail-box">
      <pre>Manager:    {manager_used}
Duration:   {duration_minutes:.1f} minutes
Cost:       {total_cost}
Task ID:    {task_id}</pre>
    </div>
    {"<p>📥 <a href='" + output_url + "' style='color:#7C3AED'>View your output</a></p>" if output_url else ""}
    <p>Your task is ready. Log in to DeerFlow Pro to view the full results.</p>
    """

    return _send_via_resend(
        to=TO_EMAIL,
        subject=f"✅ DeerFlow: Task Complete — {task_summary[:50]}",
        html=_base_template("Task Completed Successfully", content, "#059669")
    )


def notify_needs_input(
    task_id: str,
    task_summary: str,
    question: str,
    options: list = None
) -> dict:
    """Send email when agent needs user input to continue."""
    if not TO_EMAIL:
        return {"skipped": "USER_EMAIL not configured"}

    options_html = ""
    if options:
        options_html = "<ul>" + "".join(f"<li>{o}</li>" for o in options) + "</ul>"

    content = f"""
    <div class="badge">❓ Input Needed</div>
    <p>DeerFlow is paused and needs your decision to continue.</p>
    <div class="detail-box">
      <pre>{question}</pre>
    </div>
    {options_html}
    <p>Task: <strong>{task_summary}</strong></p>
    <p>Log in to DeerFlow Pro to respond and resume the task.</p>
    """

    return _send_via_resend(
        to=TO_EMAIL,
        subject=f"❓ DeerFlow needs your input — {task_summary[:50]}",
        html=_base_template("Agent Needs Your Input", content, "#D97706")
    )


def notify_task_failed(
    task_id: str,
    task_summary: str,
    error_message: str,
    retry_possible: bool = True
) -> dict:
    """Send email when a task fails."""
    if not TO_EMAIL:
        return {"skipped": "USER_EMAIL not configured"}

    content = f"""
    <div class="badge">❌ Task Failed</div>
    <p>A DeerFlow task encountered an error and could not complete.</p>
    <div class="detail-box">
      <pre>Task:   {task_summary}
ID:     {task_id}
Error:  {error_message[:300]}</pre>
    </div>
    {"<p>✅ This task can be retried. Log in to DeerFlow Pro to try again.</p>" if retry_possible else ""}
    """

    return _send_via_resend(
        to=TO_EMAIL,
        subject=f"❌ DeerFlow task failed — {task_summary[:50]}",
        html=_base_template("Task Failed", content, "#DC2626")
    )


def notify_scheduled_task_starting(
    task_summary: str,
    scheduled_time: str,
    manager: str
) -> dict:
    """Send email when a scheduled task is about to start."""
    if not TO_EMAIL:
        return {"skipped": "USER_EMAIL not configured"}

    content = f"""
    <div class="badge">⏰ Scheduled Task Starting</div>
    <p>A scheduled DeerFlow task is now running.</p>
    <div class="detail-box">
      <pre>Task:       {task_summary}
Manager:    {manager}
Scheduled:  {scheduled_time}
Started:    {datetime.now().strftime('%Y-%m-%d %H:%M')}</pre>
    </div>
    <p>You'll receive another email when it completes.</p>
    """

    return _send_via_resend(
        to=TO_EMAIL,
        subject=f"⏰ DeerFlow scheduled task started — {task_summary[:50]}",
        html=_base_template("Scheduled Task Running", content, "#7C3AED")
    )


def notify_cost_alert(
    current_spend: float,
    threshold: float,
    task_summary: str
) -> dict:
    """Alert user if spending exceeds threshold."""
    if not TO_EMAIL:
        return {"skipped": "USER_EMAIL not configured"}

    content = f"""
    <div class="badge">💰 Cost Alert</div>
    <p>Your current task has exceeded your cost threshold.</p>
    <div class="detail-box">
      <pre>Task:       {task_summary}
Current:    ${current_spend:.4f}
Threshold:  ${threshold:.4f}</pre>
    </div>
    <p>The task is continuing. Log in to DeerFlow Pro to pause or review.</p>
    """

    return _send_via_resend(
        to=TO_EMAIL,
        subject=f"💰 DeerFlow cost alert — ${current_spend:.2f} spent",
        html=_base_template("Cost Threshold Exceeded", content, "#D97706")
    )
