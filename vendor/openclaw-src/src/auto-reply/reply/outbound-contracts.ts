import type { ReplyPayload } from "../types.js";
import { isSilentReplyText } from "../tokens.js";

export type RunMode = "normal" | "heartbeat" | "audit_ro";
export type ContractClass = "heartbeat" | "main_human" | "bypass";

export type OutboundCtx = {
  runMode?: RunMode;
  isHeartbeat?: boolean;
  sessionKey?: string;
  sessionTarget?: "main" | "isolated";
  rawInboundText?: string;
};

export type ProtocolViolation =
  | "heartbeat_invalid"
  | "mission_labels_missing"
  | "mission_labels_empty";

const HEARTBEAT_OK = "HEARTBEAT_OK";
const HEARTBEAT_ALERT_KIND = "heartbeat_alert";
const HEARTBEAT_REQUIRED_KEYS = ["kind", "path", "symptom", "next_action"] as const;
const MISSION_LABELS = [
  "MAIN MISSION CHECKPOINT:",
  "STATE:",
  "NOW ACTION:",
  "IF FAIL:",
  "IF PASS:",
] as const;

function isMainSessionAlias(sessionKey?: string): boolean {
  const normalized = sessionKey?.trim().toLowerCase();
  if (!normalized) {
    return false;
  }
  return (
    normalized === "main" ||
    normalized === "agent:main" ||
    normalized.startsWith("agent:main:") ||
    normalized.includes(":main:")
  );
}

export function classifyContract(ctx: OutboundCtx, payload: ReplyPayload): ContractClass {
  if ((ctx.runMode ?? "normal") === "heartbeat" || ctx.isHeartbeat === true) {
    return "heartbeat";
  }

  if (!payload.text?.trim()) {
    return "bypass";
  }

  // Allow silent sentinel payloads to pass untouched (actual delivery happened via tool path).
  if (isSilentReplyText(payload.text)) {
    return "bypass";
  }

  if (ctx.rawInboundText?.trim().startsWith("/")) {
    return "bypass";
  }

  const isMain = ctx.sessionTarget === "main" || isMainSessionAlias(ctx.sessionKey);
  if (!isMain) {
    return "bypass";
  }

  return (ctx.runMode ?? "normal") === "audit_ro" ? "main_human" : "bypass";
}

export function parseHeartbeat(raw: string): { ok: true; normalized: string } | { ok: false } {
  const trimmed = raw.trim();
  if (trimmed === HEARTBEAT_OK) {
    return { ok: true, normalized: HEARTBEAT_OK };
  }

  const parsedDirect = safeParseHeartbeatAlert(trimmed);
  if (parsedDirect) {
    return { ok: true, normalized: JSON.stringify(parsedDirect) };
  }

  const fenced = parseFencedJson(trimmed);
  if (fenced) {
    const parsedFenced = safeParseHeartbeatAlert(fenced);
    if (parsedFenced) {
      return { ok: true, normalized: JSON.stringify(parsedFenced) };
    }
  }

  return { ok: false };
}

function parseFencedJson(raw: string): string | undefined {
  const match = raw.match(/^```(?:json)?\s*\n([\s\S]*?)\n```$/i);
  return match?.[1]?.trim();
}

function safeParseHeartbeatAlert(raw: string): Record<string, string> | undefined {
  try {
    const value = JSON.parse(raw) as Record<string, unknown>;
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      return undefined;
    }
    for (const key of HEARTBEAT_REQUIRED_KEYS) {
      const field = value[key];
      if (typeof field !== "string" || !field.trim()) {
        return undefined;
      }
    }
    if (value.kind !== HEARTBEAT_ALERT_KIND) {
      return undefined;
    }
    return {
      kind: HEARTBEAT_ALERT_KIND,
      path: String(value.path).trim(),
      symptom: String(value.symptom).trim(),
      next_action: String(value.next_action).trim(),
    };
  } catch {
    return undefined;
  }
}

export function validateMissionLabels(raw: string):
  | { ok: true }
  | { ok: false; violation: ProtocolViolation } {
  const text = raw.trim();
  if (!text) {
    return { ok: false, violation: "mission_labels_missing" };
  }

  const lower = text.toLowerCase();
  const positions = MISSION_LABELS.map((label) => lower.indexOf(label.toLowerCase()));
  if (positions.some((pos) => pos < 0)) {
    return { ok: false, violation: "mission_labels_missing" };
  }

  for (let i = 0; i < positions.length; i += 1) {
    const start = positions[i] + MISSION_LABELS[i].length;
    const end = i + 1 < positions.length ? positions[i + 1] : text.length;
    const body = text.slice(start, end).trim();
    if (!body) {
      return { ok: false, violation: "mission_labels_empty" };
    }
  }

  return { ok: true };
}

export function renderBlockedFallback(reason: ProtocolViolation, missionVector: string): string {
  return [
    "MAIN MISSION CHECKPOINT:",
    `- Vector: ${missionVector}`,
    `- Delta: NONE (protocol violation: ${reason})`,
    "- Unblock: regenerate response with full mission checkpoint labels",
    "STATE:",
    "BLOCKED",
    "NOW ACTION:",
    "Re-run the last step with format guard enabled and inspect validator logs.",
    "IF FAIL:",
    "Disable tool actions for this turn and escalate with raw output + violation reason.",
    "IF PASS:",
    "Resume mission plan from the last valid checkpoint.",
  ].join("\n");
}

export function renderHeartbeatFallbackAlert(reason: ProtocolViolation): string {
  return JSON.stringify({
    kind: HEARTBEAT_ALERT_KIND,
    path: "protocol/heartbeat",
    symptom: `invalid_heartbeat_output:${reason}`,
    next_action: "inspect validator logs + model raw output",
  });
}

export function validateAndNormalizeFinalText(params: {
  payload: ReplyPayload;
  ctx: OutboundCtx;
  missionVector?: string;
}): ReplyPayload {
  const { payload, ctx } = params;
  const text = payload.text ?? "";
  const contract = classifyContract(ctx, payload);

  if (contract === "bypass") {
    return payload;
  }

  if (contract === "heartbeat") {
    const heartbeat = parseHeartbeat(text);
    if (heartbeat.ok) {
      return { ...payload, text: heartbeat.normalized };
    }
    return { ...payload, text: renderHeartbeatFallbackAlert("heartbeat_invalid") };
  }

  const mission = validateMissionLabels(text);
  if (mission.ok) {
    return payload;
  }

  return {
    ...payload,
    text: renderBlockedFallback(mission.violation, params.missionVector ?? "body + selective memory"),
  };
}
