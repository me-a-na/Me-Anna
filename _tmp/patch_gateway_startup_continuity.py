from pathlib import Path

path = Path(r"C:\OpenClaw Brain FastLane\workspace\.openclaw\extensions\brain-autorecall\index.ts")
text = path.read_text(encoding="utf-8")


def replace_once(src: str, old: str, new: str) -> str:
    if old not in src:
        raise RuntimeError(f"pattern not found:\n{old[:200]}")
    return src.replace(old, new, 1)

# 1) RunLogDraft continuity shape: add startup fields.
text = replace_once(
    text,
    """    readFallbackMinOverlap?: number;\n    readFallbackMaxRunCountDrift?: number;\n    readFallbackMaxMissingCritical?: number;\n  };\n};""",
    """    readFallbackMinOverlap?: number;\n    readFallbackMaxRunCountDrift?: number;\n    readFallbackMaxMissingCritical?: number;\n    startupInjectedLineCount?: number;\n    startupTurnCount?: number;\n    startupSessionFile?: string;\n    startupBootAt?: string;\n  };\n};""",
)

# 2) Add startup continuity types after SessionContinuitySummary.
text = replace_once(
    text,
    """type SessionContinuitySummary = {\n  enabled: boolean;\n  canonicalSessionKey: string;\n  injectedLineCount: number;\n  runCount: number;\n  episodeRefsCount: number;\n  transitionRefsCount: number;\n  episodeIdsCount: number;\n  transitionIdsCount: number;\n};\n\ntype SignatureThresholds = {""",
    """type SessionContinuitySummary = {\n  enabled: boolean;\n  canonicalSessionKey: string;\n  injectedLineCount: number;\n  runCount: number;\n  episodeRefsCount: number;\n  transitionRefsCount: number;\n  episodeIdsCount: number;\n  transitionIdsCount: number;\n};\n\ntype GatewayStartupContinuityContext = {\n  text: string;\n  lineCount: number;\n  turnCount: number;\n  sessionFile?: string;\n};\n\ntype GatewayStartupTranscriptTurn = {\n  role: \"user\" | \"assistant\";\n  at: string;\n  text: string;\n};\n\ntype GatewayStartupContinuitySnapshot = {\n  builtAt: string;\n  bootAt: string;\n  localTimezone: string;\n  sessionFile?: string;\n  turns: GatewayStartupTranscriptTurn[];\n  diagnostics: string;\n  diagnosticsEvidence?: string;\n  nearestTurnAt?: string;\n  nearestTurnDeltaSec?: number;\n};\n\ntype SignatureThresholds = {""",
)

# 3) Add startup constants.
text = replace_once(
    text,
    """const DEFAULT_CONTINUITY_EPISODE_MAX = 8;\nconst DEFAULT_CONTINUITY_TRANSITION_MAX = 8;\nconst DEFAULT_CONTINUITY_SESSION_TTL_DAYS = 45;\nconst TOOL_RESULT_FINGERPRINT_DEDUPE_WINDOW_MS = 2_500;""",
    """const DEFAULT_CONTINUITY_EPISODE_MAX = 8;\nconst DEFAULT_CONTINUITY_TRANSITION_MAX = 8;\nconst DEFAULT_CONTINUITY_SESSION_TTL_DAYS = 45;\nconst DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED = true;\nconst DEFAULT_GATEWAY_STARTUP_CONTINUITY_TURNS = 10;\nconst DEFAULT_GATEWAY_STARTUP_CONTINUITY_MAX_LINES = 8;\nconst DEFAULT_GATEWAY_STARTUP_TIMEZONE = \"Europe/Bucharest\";\nconst DEFAULT_GATEWAY_LOG_DIR = \"C:/tmp/openclaw\";\nconst GATEWAY_STARTUP_DIAGNOSTIC_LOOKBACK_MS = 45 * 60_000;\nconst TOOL_RESULT_FINGERPRINT_DEDUPE_WINDOW_MS = 2_500;""",
)

# 4) Add startup cache globals.
text = replace_once(
    text,
    """const pendingPathAccessBySession = new Map<string, Array<{ path: string; atMs: number; source: string }>>();\nconst continuityCanonicalBySession = new Map<string, string>();\nconst telegramMirrorRecentByKey = new Map<string, number>();""",
    """const pendingPathAccessBySession = new Map<string, Array<{ path: string; atMs: number; source: string }>>();\nconst continuityCanonicalBySession = new Map<string, string>();\nconst gatewayBootAtIso = nowIso();\nconst gatewayStartupContinuityBySession = new Map<string, GatewayStartupContinuitySnapshot | null>();\nconst telegramMirrorRecentByKey = new Map<string, number>();""",
)

# 5) Expand injected-artifact detection for startup section.
text = replace_once(
    text,
    """function isContinuityAutoInjectedArtifact(text: string) {\n  const t = text.trim();\n  if (!t) {\n    return false;\n  }\n  if (/\\b(accessed memory|session continuity|operational policies)\\s*\\(auto\\)\\s*:/i.test(t)) {\n    return true;\n  }\n  if (\n    /^-?\\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes):/i.test(\n      t,\n    )\n  ) {\n    return true;\n  }\n  return false;\n}\n""",
    """function isContinuityAutoInjectedArtifact(text: string) {\n  const t = text.trim();\n  if (!t) {\n    return false;\n  }\n  if (\n    /\\b(accessed memory|session continuity|gateway startup continuity|operational policies)\\s*\\(auto\\)\\s*:/i.test(\n      t,\n    )\n  ) {\n    return true;\n  }\n  if (\n    /^-?\\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes|gateway restart status|restart diagnostics|timestamp note|transcript source|latest \\d+ transcript turns|nearest turn to boot):/i.test(\n      t,\n    )\n  ) {\n    return true;\n  }\n  return false;\n}\n""",
)

# 6) Insert startup helper functions before normalizeWorkspaceRelPath.
helper_block = """

function resolveOpenClawStateDirFromEnv() {
  const fromEnv = typeof process.env.OPENCLAW_STATE_DIR === "string" ? process.env.OPENCLAW_STATE_DIR.trim() : "";
  if (fromEnv) {
    return fromEnv;
  }
  const configPath = typeof process.env.OPENCLAW_CONFIG_PATH === "string" ? process.env.OPENCLAW_CONFIG_PATH.trim() : "";
  if (configPath) {
    return path.dirname(configPath);
  }
  return "";
}

async function resolveGatewayLogDirFromEnv() {
  const candidates = compactUniqueTail(
    [
      typeof process.env.OPENCLAW_LOG_DIR === "string" ? process.env.OPENCLAW_LOG_DIR.trim() : "",
      typeof process.env.TEMP === "string" && process.env.TEMP.trim()
        ? path.join(process.env.TEMP.trim(), "openclaw")
        : "",
      DEFAULT_GATEWAY_LOG_DIR,
    ],
    8,
  );
  for (const candidate of candidates) {
    if (!candidate) {
      continue;
    }
    try {
      const stat = await fs.stat(candidate);
      if (stat.isDirectory()) {
        return candidate;
      }
    } catch {
      // skip
    }
  }
  return "";
}

function formatIsoInTimezone(iso: string, timezone: string) {
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) {
    return iso;
  }
  try {
    return new Intl.DateTimeFormat("sv-SE", {
      timeZone: timezone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    })
      .format(new Date(ms))
      .replace("T", " ");
  } catch {
    return new Date(ms).toISOString().replace("T", " ").replace("Z", "");
  }
}

function formatUtcAndLocal(iso: string, timezone: string) {
  return `${iso} (local ${formatIsoInTimezone(iso, timezone)} ${timezone})`;
}

function clipForStartup(value: string, maxChars: number) {
  const cleaned = value.replace(/\s+/g, " ").trim();
  if (!cleaned) {
    return "";
  }
  const safe = Math.max(8, maxChars);
  return cleaned.length <= safe ? cleaned : `${cleaned.slice(0, safe - 3)}...`;
}

function extractUserTranscriptPrompt(text: string) {
  const cleaned = stripAutoInjectedContextFromPrompt(text).trim();
  if (!cleaned) {
    return "";
  }
  const lines = cleaned
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
  if (lines.length === 0) {
    return "";
  }

  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i] ?? "";
    if (!/^\[telegram\s+/i.test(line)) {
      continue;
    }
    const sanitized = line.replace(/\[message_id:[^\]]+\]\s*$/i, "").trim();
    if (sanitized) {
      return sanitized;
    }
  }

  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i] ?? "";
    if (!line || /^\[message_id:/i.test(line) || /^system:/i.test(line) || isContinuityAutoInjectedArtifact(line)) {
      continue;
    }
    const sanitized = line.replace(/\[message_id:[^\]]+\]\s*$/i, "").trim();
    if (sanitized) {
      return sanitized;
    }
  }

  return "";
}

function extractTranscriptTurnTextForStartup(role: "user" | "assistant", message: Record<string, unknown>) {
  const content = Array.isArray((message as any)?.content) ? ((message as any).content as unknown[]) : [];
  const textParts: string[] = [];
  for (const part of content) {
    if (!part || typeof part !== "object") {
      continue;
    }
    const p = part as Record<string, unknown>;
    const kind = typeof p.type === "string" ? p.type : "";
    if (kind === "text" && typeof p.text === "string") {
      textParts.push(p.text);
    }
  }

  let text = textParts.join("\n").trim();
  if (!text) {
    const fallback = extractTextFromUnknown((message as any)?.content ?? message);
    text = typeof fallback === "string" ? fallback : "";
  }

  if (!text) {
    return "";
  }

  if (role === "user") {
    text = extractUserTranscriptPrompt(text);
  } else {
    text = stripAutoInjectedContextFromPrompt(text).trim();
  }

  text = text.replace(/\s+/g, " ").trim();
  if (!text || isContinuityAutoInjectedArtifact(text) || /^(NO_REPLY|HEARTBEAT_OK)$/i.test(text)) {
    return "";
  }

  return clipForStartup(text, 180);
}

function parseIsoFromSessionRow(row: Record<string, unknown>, message: Record<string, unknown>) {
  if (typeof row.timestamp === "string" && Number.isFinite(Date.parse(row.timestamp))) {
    return row.timestamp;
  }
  const msgTs = (message as any)?.timestamp;
  if (typeof msgTs === "number" && Number.isFinite(msgTs)) {
    return new Date(msgTs).toISOString();
  }
  if (typeof msgTs === "string" && Number.isFinite(Date.parse(msgTs))) {
    return new Date(msgTs).toISOString();
  }
  return "";
}

async function readLatestTranscriptTurnsForStartup(sessionFile: string, maxTurns: number) {
  const out: GatewayStartupTranscriptTurn[] = [];
  const safeMax = Math.max(1, maxTurns);
  let raw = "";
  try {
    raw = await fs.readFile(sessionFile, "utf8");
  } catch {
    return out;
  }

  const lines = raw.split(/\r?\n/);
  for (let i = lines.length - 1; i >= 0 && out.length < safeMax; i -= 1) {
    const line = (lines[i] ?? "").trim();
    if (!line || line[0] !== "{") {
      continue;
    }

    let row: Record<string, unknown>;
    try {
      row = JSON.parse(line) as Record<string, unknown>;
    } catch {
      continue;
    }

    if (row.type !== "message" || !row.message || typeof row.message !== "object") {
      continue;
    }

    const message = row.message as Record<string, unknown>;
    const roleRaw = typeof message.role === "string" ? message.role.toLowerCase() : "";
    if (roleRaw !== "user" && roleRaw !== "assistant") {
      continue;
    }

    const at = parseIsoFromSessionRow(row, message);
    if (!at) {
      continue;
    }

    const text = extractTranscriptTurnTextForStartup(roleRaw as "user" | "assistant", message);
    if (!text) {
      continue;
    }

    out.push({
      role: roleRaw as "user" | "assistant",
      at,
      text,
    });
  }

  out.reverse();
  return out;
}

function sessionEntryMatchesProvider(entry: Record<string, unknown>, provider: string) {
  const providerNorm = provider.trim().toLowerCase();
  if (!providerNorm) {
    return true;
  }
  const values = [
    typeof entry.lastChannel === "string" ? entry.lastChannel : "",
    typeof (entry as any)?.origin?.provider === "string" ? (entry as any).origin.provider : "",
    typeof (entry as any)?.deliveryContext?.channel === "string" ? (entry as any).deliveryContext.channel : "",
  ];
  return values.some((value) => value.trim().toLowerCase() === providerNorm);
}

function sessionEntryUpdatedAtMs(entry: Record<string, unknown>) {
  const raw = entry.updatedAt;
  if (typeof raw === "number" && Number.isFinite(raw)) {
    return raw;
  }
  if (typeof raw === "string" && raw.trim()) {
    const parsed = Date.parse(raw);
    if (Number.isFinite(parsed)) {
      return parsed;
    }
  }
  return 0;
}

async function resolveStartupSessionFileFromState(stateDir: string, sessionKey: string, provider: string) {
  if (!stateDir) {
    return "";
  }
  const indexPath = path.join(stateDir, "agents", "main", "sessions", "sessions.json");
  let parsed: Record<string, unknown>;
  try {
    const raw = await fs.readFile(indexPath, "utf8");
    const json = JSON.parse(raw);
    if (!json || typeof json !== "object") {
      return "";
    }
    parsed = json as Record<string, unknown>;
  } catch {
    return "";
  }

  const records = Object.entries(parsed)
    .map(([key, value]) => ({ key, entry: value }))
    .filter((item): item is { key: string; entry: Record<string, unknown> } => Boolean(item.entry && typeof item.entry === "object"));

  if (records.length === 0) {
    return "";
  }

  const target = sessionKey.trim().toLowerCase();
  if (target) {
    const direct = records
      .filter(({ key, entry }) => {
        const sid = typeof entry.sessionId === "string" ? entry.sessionId.toLowerCase() : "";
        const file = typeof entry.sessionFile === "string" ? entry.sessionFile.toLowerCase() : "";
        return key.toLowerCase() === target || sid === target || file.includes(target);
      })
      .sort((a, b) => sessionEntryUpdatedAtMs(b.entry) - sessionEntryUpdatedAtMs(a.entry))[0];

    const file = direct && typeof direct.entry.sessionFile === "string" ? direct.entry.sessionFile.trim() : "";
    if (file) {
      try {
        const stat = await fs.stat(file);
        if (stat.isFile()) {
          return file;
        }
      } catch {
        // continue
      }
    }
  }

  const byProvider = records
    .filter(({ entry }) => sessionEntryMatchesProvider(entry, provider))
    .sort((a, b) => sessionEntryUpdatedAtMs(b.entry) - sessionEntryUpdatedAtMs(a.entry));

  for (const record of byProvider) {
    const file = typeof record.entry.sessionFile === "string" ? record.entry.sessionFile.trim() : "";
    if (!file) {
      continue;
    }
    try {
      const stat = await fs.stat(file);
      if (stat.isFile()) {
        return file;
      }
    } catch {
      // continue
    }
  }

  return "";
}

async function inferGatewayRestartDiagnostics(bootAtIso: string) {
  const bootMs = Date.parse(bootAtIso);
  if (!Number.isFinite(bootMs)) {
    return { summary: "Gateway boot timestamp unavailable." };
  }

  const logDir = await resolveGatewayLogDirFromEnv();
  if (!logDir) {
    return { summary: "Gateway log directory unavailable." };
  }

  let names: string[] = [];
  try {
    names = await fs.readdir(logDir);
  } catch {
    return { summary: "Gateway log directory unreadable." };
  }

  const logFiles = names
    .filter((name) => /^openclaw-\d{4}-\d{2}-\d{2}\.log$/i.test(name))
    .sort()
    .slice(-3)
    .map((name) => path.join(logDir, name));

  if (logFiles.length === 0) {
    return { summary: "No openclaw-YYYY-MM-DD.log files found." };
  }

  type LogHit = { at: string; line: string };
  const nearby: LogHit[] = [];
  const timeoutHits: LogHit[] = [];
  const notRunningHits: LogHit[] = [];
  const listeningHits: LogHit[] = [];
  const windowStart = bootMs - GATEWAY_STARTUP_DIAGNOSTIC_LOOKBACK_MS;
  const windowEnd = bootMs + 5 * 60_000;

  for (const abs of logFiles) {
    let raw = "";
    try {
      raw = await fs.readFile(abs, "utf8");
    } catch {
      continue;
    }
    const lines = raw.split(/\r?\n/);
    for (const line of lines) {
      const m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z)\s+(.*)$/.exec(line.trim());
      if (!m) {
        continue;
      }
      const at = m[1] ?? "";
      const body = (m[2] ?? "").trim();
      if (!at || !body) {
        continue;
      }
      const atMs = Date.parse(at);
      if (!Number.isFinite(atMs) || atMs < windowStart || atMs > windowEnd) {
        continue;
      }
      const lower = body.toLowerCase();
      const hit: LogHit = { at, line: body };
      nearby.push(hit);
      if (lower.includes("gateway timeout")) {
        timeoutHits.push(hit);
      }
      if (lower.includes("loaded but not running") || lower.includes("exited immediately")) {
        notRunningHits.push(hit);
      }
      if (lower.includes("listening on ws://")) {
        listeningHits.push(hit);
      }
    }
  }

  if (nearby.length === 0) {
    return { summary: "No gateway log lines found near boot window." };
  }

  const parts: string[] = [];
  if (timeoutHits.length > 0) {
    parts.push(`${timeoutHits.length} gateway timeout event(s) before boot`);
  }
  if (notRunningHits.length > 0) {
    parts.push("service reported loaded/not running");
  }
  if (listeningHits.length > 0) {
    parts.push("listener recovered");
  }
  if (parts.length === 0) {
    parts.push(`${nearby.length} nearby gateway log line(s)`);
  }

  const evidenceHit =
    notRunningHits[notRunningHits.length - 1] ??
    timeoutHits[timeoutHits.length - 1] ??
    listeningHits[listeningHits.length - 1] ??
    nearby[nearby.length - 1];

  return {
    summary: parts.join("; "),
    evidence: evidenceHit ? `${evidenceHit.at} ${clipForStartup(evidenceHit.line, 180)}` : undefined,
  };
}

function formatTurnCompactForStartup(turn: GatewayStartupTranscriptTurn, timezone: string) {
  const utc = turn.at.slice(11, 19);
  const local = formatIsoInTimezone(turn.at, timezone).slice(11, 19);
  const role = turn.role === "user" ? "U" : "A";
  return `[${role} ${utc}Z/${local}] ${clipForStartup(turn.text, 72)}`;
}

function renderGatewayStartupContinuityContext(
  snapshot: GatewayStartupContinuitySnapshot,
  maxLines: number,
  timezone: string,
): GatewayStartupContinuityContext {
  const lines: string[] = [];
  lines.push(`- Gateway restart status: boot detected at ${formatUtcAndLocal(snapshot.bootAt, timezone)}.`);
  lines.push(
    `- Restart diagnostics: ${snapshot.diagnostics}${snapshot.diagnosticsEvidence ? ` | ${snapshot.diagnosticsEvidence}` : ""}`,
  );
  lines.push(`- Timestamp note: gateway logs use UTC (Z); local ${timezone} time is shown in parentheses.`);
  if (snapshot.sessionFile) {
    lines.push(`- Transcript source: ${snapshot.sessionFile}`);
  }
  if (snapshot.turns.length > 0) {
    const joinedTurns = snapshot.turns.map((turn) => formatTurnCompactForStartup(turn, timezone)).join(" | ");
    lines.push(`- Latest ${snapshot.turns.length} transcript turns: ${clipForStartup(joinedTurns, 2000)}`);
  } else {
    lines.push("- Latest transcript turns: unavailable.");
  }
  if (snapshot.nearestTurnAt && typeof snapshot.nearestTurnDeltaSec === "number") {
    const delta = snapshot.nearestTurnDeltaSec;
    lines.push(
      `- Nearest turn to boot: ${formatUtcAndLocal(snapshot.nearestTurnAt, timezone)} (${delta >= 0 ? "+" : ""}${delta}s).`,
    );
  }

  const bounded = lines.slice(0, Math.max(0, maxLines));
  if (bounded.length === 0) {
    return { text: "", lineCount: 0, turnCount: snapshot.turns.length, sessionFile: snapshot.sessionFile };
  }

  return {
    text: ["Gateway Startup Continuity (auto):", ...bounded].join("\n"),
    lineCount: bounded.length,
    turnCount: snapshot.turns.length,
    sessionFile: snapshot.sessionFile,
  };
}

async function buildGatewayStartupContinuitySnapshot(params: {
  sessionKey: string;
  provider: string;
  maxTurns: number;
  timezone: string;
  logger?: { debug?: (msg: string) => void };
}): Promise<GatewayStartupContinuitySnapshot> {
  const diagnostics = await inferGatewayRestartDiagnostics(gatewayBootAtIso);
  const stateDir = resolveOpenClawStateDirFromEnv();
  const sessionFile = stateDir
    ? await resolveStartupSessionFileFromState(stateDir, params.sessionKey, params.provider)
    : "";
  const turns = sessionFile ? await readLatestTranscriptTurnsForStartup(sessionFile, params.maxTurns) : [];

  let nearestTurnAt: string | undefined;
  let nearestTurnDeltaSec: number | undefined;
  const bootMs = Date.parse(gatewayBootAtIso);
  if (Number.isFinite(bootMs) && turns.length > 0) {
    let best: GatewayStartupTranscriptTurn | null = null;
    let bestAbs = Number.POSITIVE_INFINITY;
    for (const turn of turns) {
      const atMs = Date.parse(turn.at);
      if (!Number.isFinite(atMs)) {
        continue;
      }
      const delta = atMs - bootMs;
      const abs = Math.abs(delta);
      if (abs < bestAbs) {
        bestAbs = abs;
        best = turn;
        nearestTurnDeltaSec = Math.round(delta / 1000);
      }
    }
    nearestTurnAt = best?.at;
  }

  if (!sessionFile) {
    params.logger?.debug?.("[brain-autorecall] startup continuity session file not found from state index");
  }

  return {
    builtAt: nowIso(),
    bootAt: gatewayBootAtIso,
    localTimezone: params.timezone,
    sessionFile: sessionFile || undefined,
    turns,
    diagnostics: diagnostics.summary,
    diagnosticsEvidence: diagnostics.evidence,
    nearestTurnAt,
    nearestTurnDeltaSec,
  };
}

async function getGatewayStartupContinuityContext(params: {
  sessionKey: string;
  provider: string;
  enabled: boolean;
  maxTurns: number;
  maxLines: number;
  timezone: string;
  logger?: { debug?: (msg: string) => void };
}): Promise<GatewayStartupContinuityContext> {
  if (!params.enabled) {
    return { text: "", lineCount: 0, turnCount: 0 };
  }
  const providerNorm = params.provider.trim().toLowerCase();
  if (providerNorm && providerNorm !== "telegram") {
    return { text: "", lineCount: 0, turnCount: 0 };
  }
  const key = params.sessionKey.trim();
  if (!key || key === "__no_session__") {
    return { text: "", lineCount: 0, turnCount: 0 };
  }

  if (!gatewayStartupContinuityBySession.has(key)) {
    try {
      const snapshot = await buildGatewayStartupContinuitySnapshot({
        sessionKey: key,
        provider: providerNorm,
        maxTurns: params.maxTurns,
        timezone: params.timezone,
        logger: params.logger,
      });
      gatewayStartupContinuityBySession.set(key, snapshot);
    } catch (err) {
      params.logger?.debug?.(`[brain-autorecall] startup continuity build failed: ${String(err)}`);
      gatewayStartupContinuityBySession.set(key, null);
    }
  }

  const snapshot = gatewayStartupContinuityBySession.get(key);
  if (!snapshot) {
    return { text: "", lineCount: 0, turnCount: 0 };
  }

  return renderGatewayStartupContinuityContext(
    snapshot,
    Math.max(0, params.maxLines),
    params.timezone,
  );
}
"""

text = replace_once(
    text,
    """function normalizeWorkspaceRelPath(workspaceDir: string, candidatePath: unknown): string {""",
    helper_block + "\nfunction normalizeWorkspaceRelPath(workspaceDir: string, candidatePath: unknown): string {",
)

# 7) before_agent_start continuity vars: add startup vars.
text = replace_once(
    text,
    """      let continuityReadFallbackMinOverlap = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP;\n      let continuityReadFallbackMaxRunCountDrift = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT;\n      let continuityReadFallbackMaxMissingCritical = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL;\n      const continuitySessionEnabled = continuityEnabled && !bodySession;""",
    """      let continuityReadFallbackMinOverlap = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP;\n      let continuityReadFallbackMaxRunCountDrift = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT;\n      let continuityReadFallbackMaxMissingCritical = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL;\n      let startupContinuityContext = \"\";\n      let startupContinuityLineCount = 0;\n      let startupContinuityTurnCount = 0;\n      let startupContinuitySessionFile = \"\";\n      const continuitySessionEnabled = continuityEnabled && !bodySession;""",
)

# 8) Inject startup continuity build and include in prepend context.
text = replace_once(
    text,
    """      const prependContext = [recall, continuityContext, policyContext]\n        .filter((s) => typeof s === \"string\" && s.trim().length > 0)\n        .join(\"\\n\\n\");""",
    """      if (DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED && continuitySessionEnabled) {\n        try {\n          const startup = await getGatewayStartupContinuityContext({\n            sessionKey: continuityCanonicalSessionKey,\n            provider,\n            enabled: DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED,\n            maxTurns: DEFAULT_GATEWAY_STARTUP_CONTINUITY_TURNS,\n            maxLines: DEFAULT_GATEWAY_STARTUP_CONTINUITY_MAX_LINES,\n            timezone: DEFAULT_GATEWAY_STARTUP_TIMEZONE,\n            logger: api.logger,\n          });\n          startupContinuityContext = startup.text;\n          startupContinuityLineCount = startup.lineCount;\n          startupContinuityTurnCount = startup.turnCount;\n          startupContinuitySessionFile = startup.sessionFile ?? \"\";\n        } catch (err) {\n          api.logger?.debug?.(`[brain-autorecall] startup continuity context load failed: ${String(err)}`);\n        }\n      }\n\n      const prependContext = [recall, continuityContext, startupContinuityContext, policyContext]\n        .filter((s) => typeof s === \"string\" && s.trim().length > 0)\n        .join(\"\\n\\n\");""",
)

# 9) Run log continuity payload includes startup details.
text = replace_once(
    text,
    """            readFallbackMinOverlap: continuityReadFallbackMinOverlap,\n            readFallbackMaxRunCountDrift: continuityReadFallbackMaxRunCountDrift,\n            readFallbackMaxMissingCritical: continuityReadFallbackMaxMissingCritical,\n          },""",
    """            readFallbackMinOverlap: continuityReadFallbackMinOverlap,\n            readFallbackMaxRunCountDrift: continuityReadFallbackMaxRunCountDrift,\n            readFallbackMaxMissingCritical: continuityReadFallbackMaxMissingCritical,\n            startupInjectedLineCount: startupContinuityLineCount,\n            startupTurnCount: startupContinuityTurnCount,\n            startupSessionFile: startupContinuitySessionFile || undefined,\n            startupBootAt: gatewayBootAtIso,\n          },""",
)

# 10) Auto prompt section type + headers include startup section.
text = replace_once(
    text,
    """type AutoPromptContextSection = \"accessed-memory\" | \"session-continuity\" | \"operational-policies\" | null;\n\nconst AUTO_PROMPT_CONTEXT_HEADERS: Record<Exclude<AutoPromptContextSection, null>, string> = {\n  \"accessed-memory\": \"accessed memory (auto):\",\n  \"session-continuity\": \"session continuity (auto):\",\n  \"operational-policies\": \"operational policies (auto):\",\n};""",
    """type AutoPromptContextSection =\n  | \"accessed-memory\"\n  | \"session-continuity\"\n  | \"gateway-startup-continuity\"\n  | \"operational-policies\"\n  | null;\n\nconst AUTO_PROMPT_CONTEXT_HEADERS: Record<Exclude<AutoPromptContextSection, null>, string> = {\n  \"accessed-memory\": \"accessed memory (auto):\",\n  \"session-continuity\": \"session continuity (auto):\",\n  \"gateway-startup-continuity\": \"gateway startup continuity (auto):\",\n  \"operational-policies\": \"operational policies (auto):\",\n};""",
)

# 11) Auto prompt section line matcher for startup section.
text = replace_once(
    text,
    """  if (section === \"session-continuity\") {\n    return /^-?\\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes):/i.test(\n      t,\n    );\n  }\n\n  if (section === \"operational-policies\") {""",
    """  if (section === \"session-continuity\") {\n    return /^-?\\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes):/i.test(\n      t,\n    );\n  }\n\n  if (section === \"gateway-startup-continuity\") {\n    return /^-?\\s*(gateway restart status|restart diagnostics|timestamp note|transcript source|latest \\d+ transcript turns|nearest turn to boot):/i.test(\n      t,\n    );\n  }\n\n  if (section === \"operational-policies\") {""",
)

path.write_text(text, encoding="utf-8")
print("patched")
