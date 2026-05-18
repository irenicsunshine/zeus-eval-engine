# =============================================================================
# ALERT MANAGER — FAIL Notifications via Email (SMTP) and/or Slack
# =============================================================================
#
# WHERE THIS FILE GOES IN ZEUS:
#   Agent-Zeus/eval-engine/alert_manager.py
#
# WHAT IT DOES:
#   Sends notifications when the evaluation engine produces a FAIL verdict.
#   Supports two channels, independently configurable:
#     1. Slack  — via incoming webhook URL (fastest, recommended)
#     2. Email  — via SMTP (works with Gmail, Outlook, SES, any SMTP provider)
#
# CONFIGURATION (add these to Agent-Zeus/.env.local):
#
#   # ── Slack ─────────────────────────────────────────────────
#   EVAL_SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXX/YYY/ZZZ
#
#   # ── Email (SMTP) ──────────────────────────────────────────
#   EVAL_SMTP_HOST=smtp.gmail.com          # or smtp.office365.com, etc.
#   EVAL_SMTP_PORT=587
#   EVAL_SMTP_USER=your-email@domain.com
#   EVAL_SMTP_PASSWORD=your-app-password
#   EVAL_ALERT_FROM=alerts@yourdomain.com  # "From" address
#   EVAL_ALERT_TO=team@yourdomain.com      # comma-separated recipients
#
#   # ── Threshold (optional, default: alert on every FAIL) ────
#   EVAL_FAIL_RATE_THRESHOLD=0.20          # alert if >20% of last N evals fail
#   EVAL_FAIL_RATE_WINDOW=10              # rolling window of N evaluations
#
# HOW IT'S USED:
#   Import and call `alert_manager.notify_fail(...)` from zeus_eval_bridge.py
#   after any FAIL verdict. Fire-and-forget — never blocks the response.
#
# =============================================================================

import asyncio
import json
import os
import smtplib
import ssl
from collections import deque
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Deque, Dict, List, Optional

import httpx

# ── Slack config ──────────────────────────────────────────────────────────────
SLACK_WEBHOOK_URL: Optional[str] = os.getenv("EVAL_SLACK_WEBHOOK_URL")

# ── SMTP / Email config ───────────────────────────────────────────────────────
SMTP_HOST: Optional[str] = os.getenv("EVAL_SMTP_HOST")
SMTP_PORT: int = int(os.getenv("EVAL_SMTP_PORT", "587"))
SMTP_USER: Optional[str] = os.getenv("EVAL_SMTP_USER")
SMTP_PASSWORD: Optional[str] = os.getenv("EVAL_SMTP_PASSWORD")
ALERT_FROM: Optional[str] = os.getenv("EVAL_ALERT_FROM", SMTP_USER)
ALERT_TO_RAW: Optional[str] = os.getenv("EVAL_ALERT_TO")
ALERT_TO: List[str] = [e.strip() for e in ALERT_TO_RAW.split(",")] if ALERT_TO_RAW else []

# ── Threshold config ──────────────────────────────────────────────────────────
# If 0.0, every single FAIL triggers an alert.
# If 0.20, only alerts when >20% of recent evals fail.
FAIL_RATE_THRESHOLD: float = float(os.getenv("EVAL_FAIL_RATE_THRESHOLD", "0.0"))
FAIL_RATE_WINDOW: int = int(os.getenv("EVAL_FAIL_RATE_WINDOW", "10"))

# Rolling window of recent verdicts (True=FAIL, False=PASS) for rate tracking
_recent_verdicts: Deque[bool] = deque(maxlen=FAIL_RATE_WINDOW)


def _should_alert(is_fail: bool) -> bool:
    """
    Decide whether to fire an alert based on the configured threshold.

    If FAIL_RATE_THRESHOLD == 0.0: alert on every FAIL (default).
    If FAIL_RATE_THRESHOLD > 0.0:  alert only when rolling fail rate exceeds threshold.
    """
    _recent_verdicts.append(is_fail)

    if not is_fail:
        return False

    if FAIL_RATE_THRESHOLD == 0.0:
        return True  # Alert on every FAIL

    if len(_recent_verdicts) < FAIL_RATE_WINDOW:
        return False  # Not enough data yet for rate-based alerting

    fail_rate = sum(_recent_verdicts) / len(_recent_verdicts)
    return fail_rate > FAIL_RATE_THRESHOLD


# ── Slack ─────────────────────────────────────────────────────────────────────

async def _send_slack_alert(
    workflow_type: str,
    scores: Dict[str, float],
    reasoning: Optional[Dict],
    rules_applied: Optional[List[str]],
) -> None:
    if not SLACK_WEBHOOK_URL:
        return

    score_str = ", ".join(f"{k}: {v:.2f}" for k, v in scores.items())
    thinking = ""
    if reasoning and isinstance(reasoning, dict):
        thinking = reasoning.get("thinking") or reasoning.get("chain_of_thought") or ""
        thinking = thinking[:400] + "..." if len(thinking) > 400 else thinking

    fail_rate = (
        f"{sum(_recent_verdicts)}/{len(_recent_verdicts)} recent evals failed"
        if len(_recent_verdicts) > 0 else ""
    )

    payload = {
        "text": f":red_circle: *Zeus Eval FAIL* — `{workflow_type}`",
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔴 Evaluation FAIL: {workflow_type}",
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Workflow:*\n`{workflow_type}`"},
                    {"type": "mrkdwn", "text": f"*Scores:*\n`{score_str}`"},
                ],
            },
            *(
                [
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"*Judge Reasoning:*\n_{thinking}_",
                        },
                    }
                ]
                if thinking
                else []
            ),
            *(
                [
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"*Trend:* {fail_rate}",
                        },
                    }
                ]
                if fail_rate
                else []
            ),
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": "Zeus Evaluation Engine • Auto-generated alert",
                    }
                ],
            },
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(SLACK_WEBHOOK_URL, json=payload)
            if resp.status_code != 200:
                print(f"[alert] Slack webhook returned {resp.status_code}: {resp.text}")
            else:
                print(f"[alert] Slack alert sent for workflow '{workflow_type}'")
    except Exception as e:
        print(f"[alert] Slack send failed: {e}")


# ── Email (SMTP) ──────────────────────────────────────────────────────────────

def _build_email_html(
    workflow_type: str,
    scores: Dict[str, float],
    reasoning: Optional[Dict],
    rules_applied: Optional[List[str]],
) -> str:
    score_rows = "".join(
        f"<tr><td style='padding:4px 12px;'>{k}</td><td style='padding:4px 12px; color:#e53e3e; font-weight:bold;'>{v:.2f}</td></tr>"
        for k, v in scores.items()
    )
    thinking = ""
    if reasoning and isinstance(reasoning, dict):
        thinking = reasoning.get("thinking") or reasoning.get("chain_of_thought") or ""

    rules_html = ""
    if rules_applied:
        rules_html = "<ul>" + "".join(f"<li>{r}</li>" for r in rules_applied) + "</ul>"

    fail_rate_html = ""
    if len(_recent_verdicts) >= 3:
        rate = sum(_recent_verdicts) / len(_recent_verdicts)
        fail_rate_html = f"<p><strong>Rolling Fail Rate:</strong> {rate:.0%} ({sum(_recent_verdicts)}/{len(_recent_verdicts)} recent evaluations)</p>"

    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#1a202c;max-width:600px;margin:auto;padding:24px;">
      <div style="background:#e53e3e;color:white;padding:16px 24px;border-radius:8px 8px 0 0;">
        <h2 style="margin:0;">🔴 Zeus Evaluation FAIL</h2>
      </div>
      <div style="border:1px solid #e2e8f0;border-top:none;padding:24px;border-radius:0 0 8px 8px;">
        <p><strong>Workflow:</strong> <code style="background:#edf2f7;padding:2px 6px;border-radius:4px;">{workflow_type}</code></p>

        <h3>Scores</h3>
        <table style="border-collapse:collapse;width:100%;">
          <tr style="background:#fed7d7;">
            <th style="text-align:left;padding:4px 12px;">Metric</th>
            <th style="text-align:left;padding:4px 12px;">Score</th>
          </tr>
          {score_rows}
        </table>

        {fail_rate_html}

        {"<h3>Judge Reasoning</h3><p style='background:#f7fafc;padding:12px;border-left:4px solid #e53e3e;'>" + thinking[:800] + "</p>" if thinking else ""}

        {"<h3>Rules Applied</h3>" + rules_html if rules_applied else ""}

        <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0;" />
        <p style="color:#718096;font-size:12px;">Zeus Evaluation Engine — Automated alert</p>
      </div>
    </html></body>
    """


def _send_email_alert(
    workflow_type: str,
    scores: Dict[str, float],
    reasoning: Optional[Dict],
    rules_applied: Optional[List[str]],
) -> None:
    if not all([SMTP_HOST, SMTP_USER, SMTP_PASSWORD, ALERT_TO]):
        return

    subject = f"[Zeus Eval] FAIL — {workflow_type}"
    html_body = _build_email_html(workflow_type, scores, reasoning, rules_applied)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = ALERT_FROM or SMTP_USER
    msg["To"] = ", ".join(ALERT_TO)
    msg.attach(MIMEText(html_body, "html"))

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(ALERT_FROM or SMTP_USER, ALERT_TO, msg.as_string())
        print(f"[alert] Email alert sent to {ALERT_TO} for workflow '{workflow_type}'")
    except Exception as e:
        print(f"[alert] Email send failed: {e}")


# ── Public API ────────────────────────────────────────────────────────────────

async def notify_fail(
    workflow_type: str,
    scores: Dict[str, float],
    reasoning: Optional[Dict] = None,
    rules_applied: Optional[List[str]] = None,
) -> None:
    """
    Called from zeus_eval_bridge.py after any FAIL verdict.
    Fire-and-forget — do not await this from the main evaluation flow.

    Checks the configured threshold, then sends Slack + Email alerts
    in parallel if the threshold is exceeded.
    """
    is_fail = True
    if not _should_alert(is_fail):
        return  # Below threshold — skip alerting

    # Run Slack and email in parallel, neither blocks the other
    await asyncio.gather(
        _send_slack_alert(workflow_type, scores, reasoning, rules_applied),
        asyncio.to_thread(
            _send_email_alert, workflow_type, scores, reasoning, rules_applied
        ),
        return_exceptions=True,  # Never crash if one channel fails
    )


def notify_pass(verdict_is_pass: bool) -> None:
    """
    Call this for PASS verdicts too, so the rolling rate tracker stays accurate.
    Does NOT send any alert.
    """
    _recent_verdicts.append(False)  # False = PASS


def get_stats() -> Dict:
    """Return current alert stats for the /health endpoint."""
    total = len(_recent_verdicts)
    fails = sum(_recent_verdicts)
    return {
        "slack_configured": bool(SLACK_WEBHOOK_URL),
        "email_configured": bool(SMTP_HOST and ALERT_TO),
        "threshold": FAIL_RATE_THRESHOLD,
        "window": FAIL_RATE_WINDOW,
        "recent_fail_rate": round(fails / total, 2) if total > 0 else None,
        "recent_window": f"{fails}/{total} failed",
    }
