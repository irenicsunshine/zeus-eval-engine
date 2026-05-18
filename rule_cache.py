# =============================================================================
# PERSISTENT RULE CACHE
# =============================================================================
#
# WHERE THIS FILE GOES IN ZEUS:
#   Agent-Zeus/eval-engine/rule_cache.py
#
# WHAT IT DOES:
#   Replaces the in-memory dict in zeus_eval_bridge.py with a JSON-backed cache
#   that survives server restarts. Auto-discovered rules for new workflows are
#   saved to disk immediately after discovery and reloaded on startup.
#
# HOW IT'S USED:
#   The bridge imports `RuleCache` from this file instead of using a plain dict.
#   The API is identical — just dict-like access — so the bridge code barely changes.
#
# CACHE FILE LOCATION:
#   Defaults to ./eval_rule_cache.json (next to main.py in eval-engine/).
#   Override with env var: EVAL_CACHE_PATH=/path/to/your/cache.json
#
# =============================================================================

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

CACHE_FILE = Path(os.getenv("EVAL_CACHE_PATH", "./eval_rule_cache.json"))


class RuleCache:
    """
    A JSON-backed persistent cache for workflow evaluation rules.

    On startup: loads all previously discovered rules from disk.
    On write:   immediately flushes to disk so nothing is lost on crash/restart.

    Usage (identical to a dict):
        cache = RuleCache()
        if "fuel_report" not in cache:
            cache["fuel_report"] = ["rule 1", "rule 2"]
        rules = cache["fuel_report"]
    """

    # Pre-seeded rules for known workflows.
    # These are always present regardless of what's on disk.
    _BUILTIN_RULES: Dict[str, List[str]] = {
        "excel_email": [
            "Ensure all required columns and rows are present in the JSON data.",
            "Verify that no data points contradict the original source text.",
            "Check for completely hallucinated or anomalous data.",
            "Confirm that numeric metrics sum up correctly if aggregates are present.",
            "STRICT REQUIREMENT: If ANY data is incorrect, missing, or hallucinated, the score must be a FAIL.",
        ],
        "pdf_extraction": [
            "Compare the extracted JSON to the source text.",
            "Ensure numbers like Cycles and Hours match exactly.",
            "Check if the MSN (Serial Number) is correctly identified.",
            "Flag any hallucinated values not present in the source.",
        ],
    }

    def __init__(self) -> None:
        # Start with built-in rules
        self._data: Dict[str, List[str]] = dict(self._BUILTIN_RULES)
        self._load()

    def _load(self) -> None:
        """Load persisted rules from disk, merging with built-ins."""
        if not CACHE_FILE.exists():
            print(f"[rule-cache] No cache file found at {CACHE_FILE} — starting fresh")
            return

        try:
            raw = CACHE_FILE.read_text(encoding="utf-8")
            saved: Dict[str, List[str]] = json.loads(raw)

            # Merge: disk rules take precedence over built-ins for custom workflows,
            # but built-ins are never overwritten (they are the source of truth).
            for workflow, rules in saved.items():
                if workflow not in self._BUILTIN_RULES:
                    self._data[workflow] = rules

            custom_count = len(saved) - len(
                set(saved.keys()) & set(self._BUILTIN_RULES.keys())
            )
            print(
                f"[rule-cache] Loaded {custom_count} custom workflow(s) from {CACHE_FILE}"
            )
        except (json.JSONDecodeError, OSError) as e:
            print(f"[rule-cache] WARNING: Could not load cache file: {e}")

    def _flush(self) -> None:
        """Write the current cache to disk immediately."""
        try:
            # Only persist non-builtin rules to keep the file clean
            to_save = {
                k: v for k, v in self._data.items() if k not in self._BUILTIN_RULES
            }
            CACHE_FILE.write_text(
                json.dumps(to_save, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        except OSError as e:
            print(f"[rule-cache] WARNING: Could not write cache file: {e}")

    # ── Dict-like interface ───────────────────────────────────────────────────

    def __contains__(self, workflow_type: str) -> bool:
        return workflow_type in self._data

    def __getitem__(self, workflow_type: str) -> List[str]:
        return self._data[workflow_type]

    def __setitem__(self, workflow_type: str, rules: List[str]) -> None:
        self._data[workflow_type] = rules
        self._flush()  # Persist immediately after every write
        print(f"[rule-cache] Saved rules for '{workflow_type}' → {CACHE_FILE}")

    def keys(self) -> List[str]:
        return list(self._data.keys())

    def all_rules(self) -> Dict[str, List[str]]:
        """Return a copy of all cached rules (for the /cache endpoint)."""
        return dict(self._data)

    def workflow_count(self) -> int:
        return len(self._data)

    def delete(self, workflow_type: str) -> bool:
        """Remove a workflow's rules from cache (and disk). Returns True if existed."""
        if workflow_type in self._BUILTIN_RULES:
            print(f"[rule-cache] Cannot delete built-in workflow '{workflow_type}'")
            return False
        if workflow_type in self._data:
            del self._data[workflow_type]
            self._flush()
            return True
        return False

    def get(self, workflow_type: str, default: Optional[List[str]] = None) -> Optional[List[str]]:
        return self._data.get(workflow_type, default)
