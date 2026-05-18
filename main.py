# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/main.py
# Run this with: uvicorn main:app --host 0.0.0.0 --port 8001
#
# DEPENDENCIES:
#   pip3 install fastapi uvicorn pydantic litellm httpx python-dotenv mcp jq
#
# ENVIRONMENT VARIABLES:
#   All loaded automatically from Agent-Zeus/.env.local on startup.
#   Required keys (already present in Zeus):
#     ANTHROPIC_ENDPOINT   <- Azure AI Foundry Anthropic base URL
#     ANTHROPIC_API_KEY    <- Azure API key for Claude
#     ANTHROPIC_DEPLOYMENT <- e.g. "claude-haiku-4-5"
#
#   Optional - Slack alerts:
#     EVAL_SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXX/YYY/ZZZ
#
#   Optional - Email alerts:
#     EVAL_SMTP_HOST, EVAL_SMTP_PORT, EVAL_SMTP_USER, EVAL_SMTP_PASSWORD
#     EVAL_ALERT_FROM, EVAL_ALERT_TO
#
#   Optional - Alert threshold (default: alert on every FAIL):
#     EVAL_FAIL_RATE_THRESHOLD=0.20
#     EVAL_FAIL_RATE_WINDOW=10
#
#   Optional - Cache file location (default: ./eval_rule_cache.json):
#     EVAL_CACHE_PATH=/path/to/cache.json

import asyncio
import json
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

import litellm
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Load Zeus credentials from .env.local before anything else.
# The eval engine runs as a separate Python process and does not inherit
# Next.js env vars automatically. This pulls the same file Zeus uses.
_env_path = Path(__file__).parent.parent / ".env.local"
load_dotenv(dotenv_path=_env_path)
print(f"[eval-engine] Loaded credentials from {_env_path}")

from alert_manager import get_stats as alert_stats  # noqa: E402
from alert_manager import notify_fail, notify_pass  # noqa: E402
from rule_cache import RuleCache  # noqa: E402

app = FastAPI(title="Agent Zeus Eval Engine")

# Azure Anthropic judge credentials - read after dotenv loads .env.local
_JUDGE_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
_JUDGE_API_BASE = os.environ.get("ANTHROPIC_ENDPOINT", "")
_JUDGE_DEPLOYMENT = os.environ.get("ANTHROPIC_DEPLOYMENT", "claude-haiku-4-5")
_JUDGE_MODEL = f"anthropic/{_JUDGE_DEPLOYMENT}"

# Persistent rule cache - loads from disk on startup, flushes on every write
_rule_cache = RuleCache()

# Eval log directory — a new dated file is created each day automatically
_LOG_DIR = Path(os.environ.get("EVAL_LOG_DIR", "eval_logs"))
_LOG_DIR.mkdir(parents=True, exist_ok=True)


def _get_log_path() -> Path:
    """Returns today's log file path: eval_logs/eval_log_DD-MM-YYYY.jsonl"""
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).strftime("%d-%m-%Y")
    return _LOG_DIR / f"eval_log_{today}.jsonl"


def _save_eval_log(entry: dict) -> None:
    """Append one eval result to today's dated log file."""
    from datetime import datetime, timezone
    entry["timestamp"] = datetime.now(timezone.utc).isoformat()
    log_path = _get_log_path()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[eval-log] Written to {log_path}")


# =============================================================================
# LLM HELPER - both Meta-Auditor and Judge use the same Azure Claude
# =============================================================================

async def _call_claude(prompt: str, max_tokens: int = 1000) -> str:
    """Single shared function for all LLM calls - uses Zeus's Azure Claude."""
    response = await litellm.acompletion(
        model=_JUDGE_MODEL,
        messages=[{"role": "user", "content": prompt}],
        api_key=_JUDGE_API_KEY,
        api_base=_JUDGE_API_BASE,
        max_tokens=max_tokens,
        temperature=0.1,
    )
    return response.choices[0].message.content.strip()


def _extract_json(raw: str) -> dict:
    """
    Robustly extract a JSON object from Claude's response.
    Handles: plain JSON, ```json fences, mixed text + JSON, nested fences.
    """
    # Method 1: JSON inside code fences  ```json { ... } ```
    fence = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw, re.DOTALL)
    if fence:
        return json.loads(fence.group(1))

    # Method 2: Any JSON object anywhere in the response
    obj = re.search(r'\{[^{}]*\}', raw, re.DOTALL)
    if obj:
        return json.loads(obj.group(0))

    # Method 3: Try the whole string as-is
    return json.loads(raw)


# =============================================================================
# PHASE 2 - Meta-Auditor (auto rule discovery for unknown workflows)
# =============================================================================

async def discover_eval_steps(
    workflow_type: str,
    input_text: str,
    extracted_json: str,
) -> List[str]:
    """
    Called only once per new workflow_type.
    Asks Claude to generate 5 domain-specific validation rules.
    Results saved to disk via RuleCache - never called again for same workflow.
    """
    prompt = f"""You are a senior AI systems auditor specializing in data quality validation.

A new workflow called "{workflow_type}" has produced the following output.

User input / source document:
<source>
{input_text[:3000]}
</source>

Extracted JSON output:
<output>
{extracted_json[:2000]}
</output>

You have never seen this workflow before. Analyze the data structure and content carefully.

Generate exactly 5 critical validation rules that a human data quality expert would use to verify
this output is 100% accurate and not hallucinated. Each rule should be:
- Specific to the data structure you see
- Actionable (a judge LLM can apply it)
- Focused on catching hallucinations, missing data, or factual errors

Return ONLY a JSON array of 5 strings. Example format:
["Rule 1 text", "Rule 2 text", "Rule 3 text", "Rule 4 text", "Rule 5 text"]
"""
    try:
        raw = await _call_claude(prompt, max_tokens=800)
        rules: List[str] = json.loads(raw)
        if isinstance(rules, list) and all(isinstance(r, str) for r in rules):
            print(f"[meta-auditor] Auto-discovered {len(rules)} rules for '{workflow_type}'")
            return rules
    except Exception as e:
        print(f"[meta-auditor] Rule discovery failed for '{workflow_type}': {e}")

    return [
        "Ensure the extracted JSON accurately reflects the source text without contradictions.",
        "Flag any completely hallucinated or missing data.",
        "Verify all numeric values are present in the source document.",
        "Check that no fields are empty when data is available in the source.",
        "If data is incorrect or hallucinated, the score must be a FAIL.",
    ]


# =============================================================================
# PHASE 3 - LLM-as-Judge (direct litellm, no GEval adapter needed)
# =============================================================================

async def run_llm_judge(
    input_text: str,
    extracted_json: str,
    eval_steps: List[str],
    workflow_type: str,
    reference_answer: Optional[str] = None,
) -> Tuple[dict, dict]:
    """LLM-as-Judge using the same Azure Claude that Zeus uses."""
    rules_text = "\n".join(f"{i + 1}. {rule}" for i, rule in enumerate(eval_steps))

    ref_section = ""
    if reference_answer:
        ref_section = f"""
Reference (correct) answer:
<reference>
{reference_answer[:2000]}
</reference>
"""

    prompt = f"""You are a data quality auditor for the Agent Zeus aviation data extraction system.

Workflow: {workflow_type}

Validation rules you MUST apply:
{rules_text}

Source input / document:
<source>
{input_text[:3000]}
</source>
{ref_section}
Extracted output to evaluate:
<output>
{extracted_json[:2000]}
</output>

Evaluate the extracted output against every rule above. Think step by step.

Then respond with ONLY valid JSON in this exact format:
{{"score": 1.0, "reasoning": "your detailed step-by-step reasoning here"}}

score must be 1.0 (PASS) or 0.0 (FAIL). No other values.
PASS only if ALL rules are satisfied. If ANY rule is violated, score must be 0.0.
"""

    try:
        raw = await _call_claude(prompt, max_tokens=1200)
        print(f"[judge] Raw Claude response ({len(raw)} chars): {raw[:200]}")

        result = _extract_json(raw)
        score = float(result.get("score", 0.0))
        reasoning_text = result.get("reasoning", "")
        print(f"[judge] Parsed score={score}")
        return {"accuracy": score}, {"thinking": reasoning_text}

    except Exception as e:
        print(f"[judge] LLM call or parse failed: {e}")
        print(f"[judge] Raw was: {raw[:500] if 'raw' in dir() else 'not set'}")
        return {"accuracy": 0.0}, {"error": str(e)}


# =============================================================================
# REQUEST MODEL
# =============================================================================

class EvalRequest(BaseModel):
    input_text: str
    extracted_json: str
    reference_answer: Optional[str] = None
    workflow_type: Optional[str] = "pdf_extraction"


# =============================================================================
# ENDPOINTS
# =============================================================================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "project": "Agent Zeus",
        "judge_model": _JUDGE_MODEL,
        "judge_api_base": _JUDGE_API_BASE,
        "credentials_loaded": bool(_JUDGE_API_KEY),
        "cached_workflows": _rule_cache.keys(),
        "total_known": _rule_cache.workflow_count(),
        "alerts": alert_stats(),
    }


@app.get("/cache")
def get_cache():
    """Inspect all cached workflow rules."""
    return {"cached_workflows": _rule_cache.all_rules()}


@app.delete("/cache/{workflow_type}")
def delete_cached_workflow(workflow_type: str):
    """Force Meta-Auditor to rediscover rules for this workflow on next call."""
    deleted = _rule_cache.delete(workflow_type)
    return {"deleted": deleted, "workflow_type": workflow_type}


@app.get("/logs")
def get_logs(last: int = 50, date: str = ""):
    """Read the last N evaluation results from today's log (or a specific date: DD-MM-YYYY)."""
    log_path = _LOG_DIR / f"eval_log_{date}.jsonl" if date else _get_log_path()
    if not log_path.exists():
        return {"logs": [], "total": 0, "file": str(log_path)}
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    entries = [json.loads(l) for l in lines[-last:]]
    return {"logs": list(reversed(entries)), "total": len(lines), "file": str(log_path)}


@app.get("/logs/all")
def list_log_files():
    """List all available eval log files (one per day)."""
    files = sorted(_LOG_DIR.glob("eval_log_*.jsonl"), reverse=True)
    return {
        "files": [
            {"filename": f.name, "size_bytes": f.stat().st_size, "lines": sum(1 for _ in f.open())}
            for f in files
        ]
    }


@app.delete("/logs/clear")
def clear_logs(date: str = ""):
    """Wipe today's log file (or a specific date: ?date=DD-MM-YYYY)."""
    log_path = _LOG_DIR / f"eval_log_{date}.jsonl" if date else _get_log_path()
    log_path.write_text("", encoding="utf-8")
    return {"cleared": True, "file": str(log_path)}


@app.post("/evaluate")
async def evaluate_extraction(request: EvalRequest):
    """
    Universal evaluation endpoint.
    - Known workflows:   uses cached rules instantly
    - Unknown workflows: Meta-Auditor auto-discovers rules, saves to disk, evaluates
    - On FAIL:          Slack/Email alerts fire in background
    """
    try:
        # PHASE 1: DETERMINISTIC - fast, free, no LLM
        try:
            data = json.loads(request.extracted_json)
        except json.JSONDecodeError:
            entry = {
                "scores": {"accuracy": 0},
                "reasoning": {"error": "Claude returned plain text, not JSON — no structured extraction found."},
                "verdict": "FAIL",
                "workflow_type": request.workflow_type,
                "meta_auditor_used": False,
                "rules_applied": [],
                "input_snippet": request.input_text[:300],
                "output_snippet": request.extracted_json[:300],
            }
            _save_eval_log(entry)
            return entry

        # PHASE 2: RULE RESOLUTION
        workflow_type = request.workflow_type or "unknown_workflow"
        meta_auditor_used = False

        if workflow_type not in _rule_cache:
            print(f"[eval-engine] Unknown workflow '{workflow_type}' - triggering Meta-Auditor")
            meta_auditor_used = True
            discovered_rules = await discover_eval_steps(
                workflow_type, request.input_text, request.extracted_json
            )
            _rule_cache[workflow_type] = discovered_rules  # persists to disk immediately

        eval_steps = _rule_cache[workflow_type]

        # PHASE 3: LLM-AS-JUDGE
        scores, reasoning = await run_llm_judge(
            input_text=request.input_text,
            extracted_json=request.extracted_json,
            eval_steps=eval_steps,
            workflow_type=workflow_type,
            reference_answer=request.reference_answer,
        )

        verdict = "PASS" if all(s >= 0.8 for s in scores.values()) else "FAIL"

        # PHASE 4: ALERTING - fire-and-forget, never blocks response
        if verdict == "FAIL":
            asyncio.create_task(
                notify_fail(
                    workflow_type=workflow_type,
                    scores=scores,
                    reasoning=reasoning,
                    rules_applied=eval_steps,
                )
            )
        else:
            notify_pass(verdict_is_pass=True)

        print(f"[guardrail] workflow=\"{workflow_type}\" verdict={verdict} scores={scores}")

        # Save every result to eval_log.jsonl so you can audit them later
        _save_eval_log({
            "workflow_type": workflow_type,
            "verdict": verdict,
            "scores": scores,
            "reasoning": reasoning,
            "rules_applied": eval_steps,
            "meta_auditor_used": meta_auditor_used,
            "input_snippet": request.input_text[:300],
            "output_snippet": request.extracted_json[:300],
        })

        return {
            "scores": scores,
            "reasoning": reasoning,
            "verdict": verdict,
            "workflow_type": workflow_type,
            "meta_auditor_used": meta_auditor_used,
            "rules_applied": eval_steps,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
