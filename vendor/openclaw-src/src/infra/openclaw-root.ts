import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

async function isDir(candidate: string): Promise<boolean> {
  try {
    const stat = await fs.stat(candidate);
    return stat.isDirectory();
  } catch {
    return false;
  }
}

export async function resolveOpenClawPackageRoot(opts?: {
  moduleUrl?: string;
  argv1?: string;
  cwd?: string;
}): Promise<string | null> {
  const candidates: string[] = [];

  if (opts?.cwd) {
    candidates.push(path.resolve(opts.cwd));
  }

  if (opts?.argv1) {
    candidates.push(path.resolve(path.dirname(opts.argv1)));
  }

  if (opts?.moduleUrl) {
    try {
      candidates.push(path.resolve(path.dirname(fileURLToPath(opts.moduleUrl))));
    } catch {
      // ignore
    }
  }

  candidates.push(process.cwd());

  for (const base of candidates) {
    if (!(await isDir(base))) {
      continue;
    }
    const docsPath = path.join(base, "docs");
    if (await isDir(docsPath)) {
      return base;
    }
  }

  return null;
}
