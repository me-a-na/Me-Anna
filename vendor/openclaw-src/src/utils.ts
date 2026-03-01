import os from "node:os";
import path from "node:path";

export function resolveUserPath(input: string): string {
  const value = input?.trim() ?? "";
  if (!value) {
    return value;
  }
  if (value.startsWith("~/")) {
    return path.resolve(os.homedir(), value.slice(2));
  }
  if (value === "~") {
    return os.homedir();
  }
  return path.resolve(value);
}
