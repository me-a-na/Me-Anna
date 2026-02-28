import { describe, expect, it } from "vitest";
import {
  classifyContract,
  parseHeartbeat,
  validateAndNormalizeFinalText,
  validateMissionLabels,
} from "./outbound-contracts.js";

describe("outbound contracts", () => {
  it("accepts exact heartbeat ok after trim", () => {
    const parsed = parseHeartbeat("  HEARTBEAT_OK  \n");
    expect(parsed.ok).toBe(true);
    if (parsed.ok) {
      expect(parsed.normalized).toBe("HEARTBEAT_OK");
    }
  });

  it("rejects heartbeat with suffix", () => {
    expect(parseHeartbeat("HEARTBEAT_OK ✅").ok).toBe(false);
  });

  it("accepts pure fenced heartbeat json", () => {
    const parsed = parseHeartbeat("```json\n{\"kind\":\"heartbeat_alert\",\"path\":\"x\",\"symptom\":\"y\",\"next_action\":\"z\"}\n```");
    expect(parsed.ok).toBe(true);
  });

  it("requires mission labels including IF PASS", () => {
    expect(
      validateMissionLabels(
        "MAIN MISSION CHECKPOINT: x\nSTATE: y\nNOW ACTION: z\nIF FAIL: a",
      ).ok,
    ).toBe(false);
  });

  it("classifies heartbeat by runMode", () => {
    expect(classifyContract({ runMode: "heartbeat" }, { text: "x" })).toBe("heartbeat");
  });

  it("falls back to blocked template when mission labels missing", () => {
    const payload = validateAndNormalizeFinalText({
      payload: { text: "hello" },
      ctx: { runMode: "normal", sessionTarget: "main" },
    });
    expect(payload.text).toContain("STATE:\nBLOCKED");
    expect(payload.text).toContain("IF PASS:");
  });
});
