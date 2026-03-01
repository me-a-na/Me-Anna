import fs from "node:fs/promises";
import path from "node:path";
import type { OpenClawConfig } from "../config/config.js";
import type { EmbeddedContextFile } from "./pi-embedded-helpers.js";
import { applyBootstrapHookOverrides } from "./bootstrap-hooks.js";
import { buildBootstrapContextFiles, resolveBootstrapMaxChars } from "./pi-embedded-helpers.js";
import {
  filterBootstrapFilesForSession,
  loadWorkspaceBootstrapFiles,
  type WorkspaceBootstrapFile,
  DEFAULT_HEARTBEAT_FILENAME,
  DEFAULT_MEMORY_FILENAME,
  DEFAULT_MEMORY_ALT_FILENAME,
} from "./workspace.js";

export type BootstrapRunMode = "normal" | "heartbeat" | "cron" | "subagent";

// Hard caps to prevent sudden prompt explosions from oversized workspace files or hook overrides.
// These are defense-in-depth on top of config-driven resolveBootstrapMaxChars(...).
const HARD_MAX_BOOTSTRAP_CHARS_NORMAL = 120_000;
const HARD_MAX_BOOTSTRAP_CHARS_SUBAGENT = 24_000;
const HARD_MAX_BOOTSTRAP_CHARS_HEARTBEAT = 12_000;

const HARD_PER_FILE_CHARS = 24_000;
const HARD_PER_MEMORY_FILE_CHARS = 16_000;

const BODY_STATUS_RELATIVE_PATH = path.join("brain", "_state", "body", "live-supervisor-latest.md");
const BODY_STATUS_CONTEXT_MAX_CHARS = 6_000;

const HEARTBEAT_BOOTSTRAP_ALLOWLIST = new Set<string>([DEFAULT_HEARTBEAT_FILENAME]);

function inferRunModeFromSessionLabel(sessionLabel?: string): BootstrapRunMode {
  const key = (sessionLabel ?? "").toLowerCase();
  if (key.includes(":cron:") || key.includes("agent:main:cron:") || key.startsWith("cron:")) {
    return "cron";
  }
  if (key.includes("heartbeat")) {
    return "heartbeat";
  }
  return "normal";
}

function clampBootstrapMaxChars(maxChars: number, runMode: BootstrapRunMode): number {
  const base = Number.isFinite(maxChars) && maxChars > 0 ? maxChars : 0;
  if (runMode === "heartbeat") {
    return Math.min(base, HARD_MAX_BOOTSTRAP_CHARS_HEARTBEAT);
  }
  if (runMode === "subagent") {
    return Math.min(base, HARD_MAX_BOOTSTRAP_CHARS_SUBAGENT);
  }
  return Math.min(base, HARD_MAX_BOOTSTRAP_CHARS_NORMAL);
}

function truncateHead(text: string, maxChars: number): string {
  if (text.length <= maxChars) {
    return text;
  }
  return `${text.slice(0, maxChars)}\n\n[...TRUNCATED...]`;
}

function truncateTail(text: string, maxChars: number): string {
  if (text.length <= maxChars) {
    return text;
  }
  return `[...TRUNCATED...]\n\n${text.slice(Math.max(0, text.length - maxChars))}`;
}

function isMemoryBootstrapFile(file: WorkspaceBootstrapFile): boolean {
  return file.name === DEFAULT_MEMORY_FILENAME || file.name === DEFAULT_MEMORY_ALT_FILENAME;
}

function capBootstrapFileContent(
  file: WorkspaceBootstrapFile,
  params: { warn?: (message: string) => void },
): WorkspaceBootstrapFile {
  if (!file.content) {
    return file;
  }
  const cap = isMemoryBootstrapFile(file) ? HARD_PER_MEMORY_FILE_CHARS : HARD_PER_FILE_CHARS;
  if (file.content.length <= cap) {
    return file;
  }
  const truncated = isMemoryBootstrapFile(file)
    ? truncateTail(file.content, cap)
    : truncateHead(file.content, cap);
  params.warn?.(
    `Bootstrap file content truncated: ${file.name} ${file.content.length} -> ${truncated.length}`,
  );
  return { ...file, content: truncated };
}

function filterBootstrapFilesForRunMode(
  files: WorkspaceBootstrapFile[],
  runMode: BootstrapRunMode,
): WorkspaceBootstrapFile[] {
  if (runMode !== "heartbeat") {
    return files;
  }
  // Heartbeat runs should be minimal and should not drag in full workspace identity/memory blocks.
  return files.filter((file) => HEARTBEAT_BOOTSTRAP_ALLOWLIST.has(file.name));
}

function shouldInjectBodyStatusContext(runMode: BootstrapRunMode): boolean {
  return runMode === "normal";
}

async function maybeLoadBodyStatusContext(params: {
  workspaceDir: string;
  runMode: BootstrapRunMode;
  warn?: (message: string) => void;
}): Promise<EmbeddedContextFile | null> {
  if (!shouldInjectBodyStatusContext(params.runMode)) {
    return null;
  }

  const bodyStatusPath = path.join(params.workspaceDir, BODY_STATUS_RELATIVE_PATH);
  let raw: string;
  try {
    raw = await fs.readFile(bodyStatusPath, "utf-8");
  } catch {
    return null;
  }

  const trimmed = raw.trim();
  if (!trimmed) {
    return null;
  }

  const content =
    trimmed.length > BODY_STATUS_CONTEXT_MAX_CHARS
      ? truncateTail(trimmed, BODY_STATUS_CONTEXT_MAX_CHARS)
      : trimmed;
  if (content.length !== trimmed.length) {
    params.warn?.(
      `Body status context truncated: ${BODY_STATUS_RELATIVE_PATH} ${trimmed.length} -> ${content.length}`,
    );
  }

  return {
    path: BODY_STATUS_RELATIVE_PATH,
    content,
  };
}

export function makeBootstrapWarn(params: {
  sessionLabel: string;
  warn?: (message: string) => void;
}): ((message: string) => void) | undefined {
  if (!params.warn) {
    return undefined;
  }
  return (message: string) => params.warn?.(`${message} (sessionKey=${params.sessionLabel})`);
}

export async function resolveBootstrapFilesForRun(params: {
  workspaceDir: string;
  config?: OpenClawConfig;
  sessionKey?: string;
  sessionId?: string;
  agentId?: string;
  runMode?: BootstrapRunMode;
  warn?: (message: string) => void;
}): Promise<WorkspaceBootstrapFile[]> {
  const sessionKey = params.sessionKey ?? params.sessionId;
  const resolvedRunMode =
    params.runMode ?? inferRunModeFromSessionLabel(params.sessionKey ?? params.sessionId);
  const bootstrapFiles = filterBootstrapFilesForSession(
    await loadWorkspaceBootstrapFiles(params.workspaceDir),
    sessionKey,
  );
  const hookAdjusted = await applyBootstrapHookOverrides({
    files: bootstrapFiles,
    workspaceDir: params.workspaceDir,
    config: params.config,
    sessionKey: params.sessionKey,
    sessionId: params.sessionId,
    agentId: params.agentId,
  });
  return filterBootstrapFilesForRunMode(hookAdjusted, resolvedRunMode);
}

export async function resolveBootstrapContextForRun(params: {
  workspaceDir: string;
  config?: OpenClawConfig;
  sessionKey?: string;
  sessionId?: string;
  agentId?: string;
  warn?: (message: string) => void;
  runMode?: BootstrapRunMode;
}): Promise<{
  bootstrapFiles: WorkspaceBootstrapFile[];
  contextFiles: EmbeddedContextFile[];
}> {
  const sessionLabel = params.sessionKey ?? params.sessionId;
  const resolvedRunMode = params.runMode ?? inferRunModeFromSessionLabel(sessionLabel);
  const bootstrapFilesRaw = await resolveBootstrapFilesForRun({
    ...params,
    runMode: resolvedRunMode,
  });
  const bootstrapFiles = bootstrapFilesRaw.map((file) =>
    capBootstrapFileContent(file, { warn: params.warn }),
  );
  const maxChars = clampBootstrapMaxChars(resolveBootstrapMaxChars(params.config), resolvedRunMode);
  const contextFiles = buildBootstrapContextFiles(bootstrapFiles, {
    maxChars,
    warn: params.warn,
  });

  const bodyStatusContext = await maybeLoadBodyStatusContext({
    workspaceDir: params.workspaceDir,
    runMode: resolvedRunMode,
    warn: params.warn,
  });
  if (bodyStatusContext && !contextFiles.some((file) => file.path === bodyStatusContext.path)) {
    contextFiles.push(bodyStatusContext);
  }

  return { bootstrapFiles, contextFiles };
}
