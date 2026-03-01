import path from "node:path";

export function resolveStateDir(
  env: NodeJS.ProcessEnv = process.env,
  homeDir: string = process.env.HOME ?? process.env.USERPROFILE ?? process.cwd(),
): string {
  const explicit = env.OPENCLAW_STATE_DIR?.trim();
  if (explicit) {
    return path.resolve(explicit);
  }
  return path.join(homeDir, ".openclaw");
}
