import { __brainAutorecallTestHooks } from "./index";

function assert(condition: unknown, message: string) {
  if (!condition) {
    throw new Error(message);
  }
}

const fixture = {
  type: "message",
  id: "test-assistant-message",
  timestamp: "2026-04-01T17:12:32.000Z",
  message: {
    role: "assistant",
    provider: "openai-codex",
    api: "openai-codex-responses",
    model: "gpt-5.4",
    usage: {
      input: 685111,
      output: 247,
      totalTokens: 685358,
    },
    responseId: "resp_test_123",
    content: [{ type: "text", text: "hello" }],
  },
};

const payload = __brainAutorecallTestHooks.extractCallMetadataFromMessage(fixture);

assert(payload, "call metadata payload should exist");
assert(payload?.providerRef === "openai-codex", "providerRef should come from the final assistant message");
assert(payload?.modelRef === "gpt-5.4", "modelRef should come from the final assistant message");
assert(payload?.callId === "resp_test_123", "callId should come from responseId");
assert(payload?.inputTokens === 685111, "inputTokens should come from usage.input");
assert(payload?.outputTokens === 247, "outputTokens should come from usage.output");
assert(payload?.totalTokens === 685358, "totalTokens should come from usage.totalTokens");

console.log("PASS: call_metadata_selftest");
