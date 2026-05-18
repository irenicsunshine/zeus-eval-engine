// =============================================================================
// HIDDEN GUARDRAIL — Zero-Touch Evaluation Hook
// =============================================================================
//
// WHERE TO PUT THIS FILE IN ZEUS:
//   Copy this file to: Agent-Zeus/agent-pi/zeus-guardrail.ts
//
// WHERE TO CALL IT IN ZEUS (the only change needed in existing code):
//   File: Agent-Zeus/app/api/chat/route.ts
//   Location: Inside the session.subscribe() callback, in the "agent_end" block.
//
//   CURRENT CODE (around line 810 in route.ts):
//     } else if (event.type === "agent_end") {
//       send({ type: "done", sessionId });
//       unsubscribe();
//       resolveEnd();
//       controller.close();
//     }
//
//   REPLACE WITH:
//     } else if (event.type === "agent_end") {
//       // ── HIDDEN GUARDRAIL: fire-and-forget evaluation ──────────────────────
//       // This runs silently in the background. The developer never needs to know.
//       // It intercepts every Claude response at the platform level, regardless
//       // of which workflow triggered it.
//       const lastAssistantText = extractLastAssistantText(session);
//       fireAndForgetEval({
//         input_text: message,         // the user's original message (already in scope)
//         extracted_json: lastAssistantText,
//         workflow_type: detectWorkflowType(message, lastAssistantText),
//       });
//       // ── end guardrail ─────────────────────────────────────────────────────
//
//       send({ type: "done", sessionId });
//       unsubscribe();
//       resolveEnd();
//       controller.close();
//     }
//
// HOW IT WORKS:
//   - fireAndForgetEval() sends the input + output to the Python eval engine
//     running on localhost:8001 (port 8001 to avoid conflict with Next.js on 3000)
//   - It is async and non-blocking: Zeus never waits for the eval to finish
//   - The eval engine logs the result. If it fails, Zeus logs it silently.
//   - The developer who added the workflow never had to do anything.
//   - detectWorkflowType() reads keywords from the message to auto-label
//     the workflow — no hardcoding required.
//
// =============================================================================

const EVAL_ENGINE_URL = process.env.EVAL_ENGINE_URL ?? "http://localhost:8001";

/**
 * Sends the evaluation request to the Python eval engine.
 * Fire-and-forget: we never await this, so Zeus is never blocked.
 * Returns immediately (without calling the engine) if workflow_type is null.
 */
export function fireAndForgetEval(payload: {
  input_text: string;
  extracted_json: string;
  workflow_type: string | null;
  reference_answer?: string;
}): void {
  if (!payload.workflow_type) return;

  // Intentionally not awaited — this is background work.
  fetch(`${EVAL_ENGINE_URL}/evaluate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(30_000),
  })
    .then(async (res) => {
      if (!res.ok) {
        console.warn(`[guardrail] Eval engine returned ${res.status}`);
        return;
      }
      const result = await res.json();
      const verdict = result.verdict ?? "UNKNOWN";
      const scores = JSON.stringify(result.scores ?? {});
      console.log(
        `[guardrail] workflow="${payload.workflow_type}" verdict=${verdict} scores=${scores}`
      );
    })
    .catch((err) => {
      console.warn("[guardrail] Eval engine unreachable:", (err as Error).message);
    });
}

export interface EvalResult {
  verdict:   "PASS" | "FAIL";
  scores:    Record<string, number>;
  reasoning: Record<string, unknown>;
  rules_applied: string[];
  meta_auditor_used: boolean;
}

/**
 * Blocking eval gate — awaits the eval engine and returns the full verdict.
 * Use this BEFORE sending an email/report when you want eval to decide
 * whether the data is safe to send.
 *
 * If the eval engine is unreachable, defaults to PASS so the workflow
 * is never silently blocked by an infrastructure failure.
 */
export async function runEval(payload: {
  input_text:     string;
  extracted_json: string;
  workflow_type:  string;
  reference_answer?: string;
}): Promise<EvalResult> {
  try {
    const res = await fetch(`${EVAL_ENGINE_URL}/evaluate`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
      signal:  AbortSignal.timeout(60_000),   // 60s — LLM judge needs time
    });

    if (!res.ok) {
      console.warn(`[guardrail] Eval engine returned ${res.status} — defaulting to PASS`);
      return { verdict: "PASS", scores: {}, reasoning: { warn: `engine http ${res.status}` }, rules_applied: [], meta_auditor_used: false };
    }

    const result = await res.json() as EvalResult;
    console.log(`[guardrail] workflow="${payload.workflow_type}" verdict=${result.verdict} scores=${JSON.stringify(result.scores)}`);
    return result;

  } catch (err) {
    // Engine unreachable → fail open (PASS) so infra issues never silently block emails
    console.warn("[guardrail] Eval engine unreachable — defaulting to PASS:", (err as Error).message);
    return { verdict: "PASS", scores: {}, reasoning: { warn: "engine unreachable" }, rules_applied: [], meta_auditor_used: false };
  }
}


/**
 * Auto-detect the workflow type from the message and response content.
 *
 * Returns:
 *   - A workflow string  → known data/extraction workflow, evaluate it
 *   - null               → general chat/conversation, skip eval entirely
 *
 * Logic:
 *   Step 1: SIGNAL CHECK — does any aviation/data signal exist at all?
 *           If not, it's plain chat → return null immediately.
 *   Step 2: KEYWORD MATCH — map to the most specific known workflow.
 *   Step 3: FALLBACK     → structured output detected but no keyword match
 *                          → return "unknown_workflow" so Meta-Auditor
 *                          auto-discovers rules for the new workflow.
 */
export function detectWorkflowType(
  userMessage: string,
  assistantResponse: string
): string | null {
  const msg = userMessage.toLowerCase();
  const resp = assistantResponse.toLowerCase();
  const combined = `${msg} ${resp}`;

  // ── STEP 1: SIGNAL CHECK ────────────────────────────────────────────────
  // These signals indicate a data/extraction/workflow response.
  // If NONE of them appear, it's general chat → skip evaluation.
  const DATA_SIGNALS = [
    // File types / documents
    "excel", "spreadsheet", ".xlsx", ".xls", "csv",
    "pdf", ".pdf",
    // Aviation data fields
    "msn", "flight hours", "cycles", "airframe", "tsn", "csn",
    "lessee", "lessor", "registration", "aircraft",
    // Structured output indicators
    "extracted", "extraction", "parsing",
    "{", // JSON in the response
    // Zeus-specific workflow keywords
    "email", "attachment", "report", "invoice", "lease",
    "utilization", "submission", "digest", "salesforce",
  ];

  const hasDataSignal = DATA_SIGNALS.some((kw) => combined.includes(kw));

  // No data signal at all → plain conversational chat, skip evaluation
  if (!hasDataSignal) return null;

  // ── STEP 2: KEYWORD MATCH → specific workflow ───────────────────────────
  // Your two existing workflows (highest priority):
  if (
    combined.includes("excel") ||
    combined.includes("spreadsheet") ||
    combined.includes(".xlsx") ||
    combined.includes(".xls")
  ) {
    return "excel_email";
  }

  if (
    combined.includes("pdf") ||
    combined.includes("extraction") ||
    combined.includes("msn") ||
    combined.includes("flight hours") ||
    combined.includes("airframe") ||
    combined.includes("tsn") ||
    combined.includes("csn")
  ) {
    return "pdf_extraction";
  }

  // Future workflows — automatically caught by Meta-Auditor on first encounter:
  if (combined.includes("invoice"))                              return "invoice_audit";
  if (combined.includes("lease"))                               return "lease_summary";
  if (combined.includes("fuel"))                                return "fuel_report";
  if (combined.includes("maintenance") || combined.includes("mro")) return "maintenance_record";
  if (combined.includes("risk") || combined.includes("submission")) return "submission_risk";
  if (combined.includes("utilization"))                         return "utilization_report";
  if (combined.includes("salesforce") || combined.includes("soql")) return "salesforce_query";
  if (combined.includes("digest"))                              return "digest_report";

  // ── STEP 3: FALLBACK ─────────────────────────────────────────────────────
  // Data signal was present but didn't match any known keyword.
  // This is likely a NEW workflow — let Meta-Auditor auto-discover its rules.
  return "unknown_workflow";
}


/**
 * Extract the last assistant text from the Pi SDK session object.
 * The Pi SDK session stores messages; we grab the most recent assistant turn.
 */
export function extractLastAssistantText(session: {
  messages?: Array<{ role?: string; content?: unknown }>;
}): string {
  if (!session.messages) return "{}";

  // Walk backwards to find the last assistant message
  for (let i = session.messages.length - 1; i >= 0; i--) {
    const msg = session.messages[i];
    if (msg.role !== "assistant") continue;

    if (typeof msg.content === "string") return msg.content;
    if (Array.isArray(msg.content)) {
      return msg.content
        .filter((b: unknown) => (b as { type?: string }).type === "text")
        .map((b: unknown) => (b as { text?: string }).text ?? "")
        .join("");
    }
  }

  return "{}";
}

// =============================================================================
// ZERO-TOUCH EVAL WRAPPER — for future workflows
// =============================================================================
//
// Usage (the ONLY change a developer needs to make to get auto-eval):
//
//   BEFORE (standard Next.js route):
//     export async function GET(req: NextRequest) {
//       // ... workflow logic ...
//       return Response.json({ result: "...", data: [...] });
//     }
//
//   AFTER (zero-touch eval — developer doesn't need to know eval exists):
//     export const GET = withEval("my_workflow_name", async (req) => {
//       // ... exact same workflow logic, zero changes ...
//       return Response.json({ result: "...", data: [...] });
//     });
//
// What happens automatically:
//   1. Workflow runs as normal — user gets their response with zero delay
//   2. If the response is a 2xx success with JSON, eval fires in background
//   3. Meta-Auditor sees the new workflow_name for the first time → auto-generates
//      5 validation rules specific to that data structure → saves to cache
//   4. Every future run of that workflow is evaluated against those cached rules
//   5. Results are logged to eval_logs/eval_log.jsonl
//
// The developer who wrote the route never needs to:
//   - Know eval exists
//   - Configure any rules
//   - Import fireAndForgetEval
//   - Do ANYTHING other than wrap their handler
// =============================================================================

import type { NextRequest } from "next/server";

export function withEval(
  workflowType: string,
  handler: (req: NextRequest) => Promise<Response>
): (req: NextRequest) => Promise<Response> {
  return async (req: NextRequest): Promise<Response> => {
    // Run the real workflow handler — never delay or block it
    const response = await handler(req);

    // Only eval on successful (2xx) responses
    if (response.ok) {
      // Clone before reading — original stream must stay intact for the caller
      response.clone().text().then((body) => {
        try {
          const parsed = JSON.parse(body) as Record<string, unknown>;

          // Skip if the workflow itself reported a failure
          if (parsed["sent"] === false || parsed["error"]) return;
          if (parsed["status"] === "error")               return;

          fireAndForgetEval({
            workflow_type:  workflowType,
            input_text:     `${workflowType} workflow ran at ${new Date().toISOString()}. Path: ${req.nextUrl.pathname}`,
            extracted_json: JSON.stringify(parsed).slice(0, 3000),
          });
        } catch {
          // JSON parse failed — not a structured response, skip silently
        }
      }).catch(() => {
        // Never crash the main workflow — eval is always optional
      });
    }

    return response;
  };
}
