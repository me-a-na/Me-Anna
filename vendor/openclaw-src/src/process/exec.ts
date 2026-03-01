import { spawn } from "node:child_process";

export type RunCommandWithTimeoutOptions = {
  cwd?: string;
  timeoutMs?: number;
  env?: NodeJS.ProcessEnv;
};

export type RunCommandWithTimeoutResult = {
  code: number;
  stdout: string;
  stderr: string;
};

export async function runCommandWithTimeout(
  command: string[],
  options: RunCommandWithTimeoutOptions = {},
): Promise<RunCommandWithTimeoutResult> {
  if (!Array.isArray(command) || command.length === 0) {
    throw new Error("runCommandWithTimeout requires a non-empty command array");
  }

  const [bin, ...args] = command;
  return await new Promise<RunCommandWithTimeoutResult>((resolve, reject) => {
    const child = spawn(bin, args, {
      cwd: options.cwd,
      env: options.env,
      stdio: ["ignore", "pipe", "pipe"],
      windowsHide: true,
    });

    let stdout = "";
    let stderr = "";
    let settled = false;

    const finish = (handler: () => void) => {
      if (settled) {
        return;
      }
      settled = true;
      handler();
    };

    const timer =
      typeof options.timeoutMs === "number" && options.timeoutMs > 0
        ? setTimeout(() => {
            try {
              child.kill();
            } catch {}
            finish(() => reject(new Error(`Command timed out after ${options.timeoutMs}ms`)));
          }, options.timeoutMs)
        : null;

    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString();
    });

    child.stderr.on("data", (chunk) => {
      stderr += chunk.toString();
    });

    child.on("error", (err) => {
      if (timer) {
        clearTimeout(timer);
      }
      finish(() => reject(err));
    });

    child.on("close", (code) => {
      if (timer) {
        clearTimeout(timer);
      }
      finish(() =>
        resolve({
          code: code ?? 0,
          stdout,
          stderr,
        }),
      );
    });
  });
}
