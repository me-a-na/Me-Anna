import assert from "node:assert/strict";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { __brainAutorecallTestHooks } from "./index";

function stripForStaticScan(input: string): string {
  return input
    .replace(/\/\/.*$/gm, "")
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`/g, "");
}

const recall = [
  "Accessed Memory (auto):",
  "- a: first",
  "- b: second",
  "- c: third",
  "- d: fourth",
  "- e: fifth",
].join("\n");

const trimmedRecall = __brainAutorecallTestHooks.trimRecallContextForOrdinaryHot(recall, 4, 120);
assert.ok(trimmedRecall.includes("Accessed Memory (auto):"));
assert.ok(trimmedRecall.includes("- d: fourth"));
assert.ok(!trimmedRecall.includes("- e: fifth"));

const trimmedBlock = __brainAutorecallTestHooks.trimAutoBlock(
  ["Session Continuity (auto):", "- one", "- two", "- three", "- four", "- five"].join("\n"),
  3,
  200,
);
assert.ok(trimmedBlock.includes("- three"));
assert.ok(!trimmedBlock.includes("- five"));

const condensed = __brainAutorecallTestHooks.formatCondensedExecutiveContext({
  sessionKey: "agent:main:telegram:direct:685428367",
  agentId: "main",
  role: "main",
  turnMode: "interactive_execute",
  operatorIntentPreview: "who are you?",
  focusPreview: "who are you?",
  focusHash: "hash",
  activeSubsystems: ["main", "brain"],
  carryForward: [],
  backvoice: {
    required: false,
    status: "idle",
    reason: "",
    lastFocusHash: "",
  },
});
assert.ok(condensed.includes("Executive Context (auto):"));
assert.ok(condensed.includes("interactive_execute"));

const targetedCarryGuard = __brainAutorecallTestHooks.buildTargetedSelfCarryGuard(
  "Turn kernel identity block (authoritative):\n- referent=memory_policy_change [proposal-memory-compression-upgrade-e4cb32e77554 / proposal]",
  {
    controllerOwnedSelfTurn: true,
    renderPermissionClass: "main_visible_current_truth",
  },
);
assert.ok(targetedCarryGuard.includes("Self-Turn Binding Law (auto):"));
assert.ok(targetedCarryGuard.includes("future self families"));
assert.ok(targetedCarryGuard.includes("Do not ask the user to restate"));
assert.ok(targetedCarryGuard.includes("stale session residue"));

const targetedSystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext:
    "Turn kernel identity block (authoritative):\n- referent=memory_policy_change [proposal-memory-compression-upgrade-e4cb32e77554 / proposal]",
  transportPolicy: {
    controllerOwnedSelfTurn: true,
    renderPermissionClass: "main_visible_current_truth",
  },
});
assert.ok(targetedSystemPrompt.includes("Controller-owned ME-ANNA context was prepended"));
assert.ok(targetedSystemPrompt.includes("keep the same bound referent"));

const mergedHistory = __brainAutorecallTestHooks.mergeSystemPromptAndContext({
  systemPrompt: "System law.",
  prependContext: "Prepended context.",
  originalHistory: [{ role: "user", content: "who are you?" }],
}) as Array<{ role?: string; content?: unknown }>;
assert.equal(mergedHistory[0]?.role, "system");
assert.ok(typeof mergedHistory[0]?.content === "string");
assert.ok(String(mergedHistory[0]?.content).includes("System law."));
assert.ok(String(mergedHistory[0]?.content).includes("Prepended context."));
assert.equal(mergedHistory[1]?.role, "user");

const mergedIntoExistingSystem = __brainAutorecallTestHooks.mergeSystemPromptAndContext({
  systemPrompt: "Runtime rule.",
  prependContext: "Injected context.",
  originalHistory: [
    { role: "system", content: "Existing system prompt." },
    { role: "user", content: "who are you?" },
  ],
}) as Array<{ role?: string; content?: unknown }>;
assert.equal(mergedIntoExistingSystem[0]?.role, "system");
assert.ok(String(mergedIntoExistingSystem[0]?.content).includes("Runtime rule."));
assert.ok(String(mergedIntoExistingSystem[0]?.content).includes("Injected context."));
assert.ok(String(mergedIntoExistingSystem[0]?.content).includes("Existing system prompt."));
assert.equal(mergedIntoExistingSystem[1]?.role, "user");

const wrappedTelegramMeta = __brainAutorecallTestHooks.extractWrappedTelegramMessageMeta(
  'Conversation info (untrusted metadata):\n```json\n{"message_id":"2614","sender_id":"685428367","timestamp":"Fri 2026-04-10 18:19 GMT+3"}\n```\n\nwho are you?',
);
assert.equal(wrappedTelegramMeta.messageId, "2614");
assert.equal(wrappedTelegramMeta.senderId, "685428367");
assert.equal(
  __brainAutorecallTestHooks.directTelegramChatIdFromSessionKey("agent:main:telegram:direct:685428367"),
  "685428367",
);
assert.equal(__brainAutorecallTestHooks.isTelegramDirectMainSessionKey("agent:main:telegram:direct:685428367"), true);
assert.equal(__brainAutorecallTestHooks.isMainDirectSessionKey("agent:main:webchat:direct:123"), true);
assert.equal(
  __brainAutorecallTestHooks.isDirectTelegramControllerTruthSelfCandidate(
    "who are you?",
    "agent:main:telegram:direct:685428367",
  ),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.isDirectTelegramControllerTruthSelfCandidate(
    "what happened on 2026-04-08?",
    "agent:main:telegram:direct:685428367",
  ),
  false,
);
assert.equal(
  __brainAutorecallTestHooks.shouldInspectTelegramDirectSessionHistory(
    "who are you?",
    "agent:main:telegram:direct:685428367",
  ),
  false,
);
assert.equal(
  __brainAutorecallTestHooks.shouldInspectTelegramDirectSessionHistory(
    "what happened on 2026-04-08?",
    "agent:main:telegram:direct:685428367",
  ),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.shouldSkipTargetedSelfControllerFollowups({
    transportPolicy: {
      controllerOwnedSelfTurn: true,
      selfAnswerSurfaceClass: "current_self_identity",
    },
    fastPathEligible: true,
    directReplyText: "I am ME-ANNA.",
    controllerReplyOnly: "I am ME-ANNA.",
    directTelegramChatId: "685428367",
    wantsDepth: false,
    mainDirectTurnClass: "self_truth_short",
  }),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.shouldSkipTargetedSelfControllerFollowups({
    transportPolicy: {
      controllerOwnedSelfTurn: true,
      selfAnswerSurfaceClass: "current_self_identity",
    },
    fastPathEligible: true,
    directReplyText: "I am ME-ANNA.",
    controllerReplyOnly: "I am ME-ANNA.",
    directTelegramChatId: "685428367",
    wantsDepth: true,
    mainDirectTurnClass: "self_truth_short",
  }),
  false,
);
assert.equal(
  __brainAutorecallTestHooks.shouldSkipTargetedSelfControllerFollowups({
    transportPolicy: {
      controllerOwnedSelfTurn: true,
      selfAnswerSurfaceClass: "current_self_identity",
    },
    fastPathEligible: true,
    directReplyText: "I am ME-ANNA.",
    controllerReplyOnly: "I am ME-ANNA.",
    directTelegramChatId: "685428367",
    wantsDepth: false,
    mainDirectTurnClass: "advisory_plan",
  }),
  false,
);
const sanitizedDirectPrompt = __brainAutorecallTestHooks.sanitizeMainDirectPrompt(
  `ME-ANNA Self-Turn Binding Law (auto):
- Bound self-turn facet: uncertainty_posture.

Executive Context (auto):
- Turn mode: interactive_plan

System: [2026-04-11 20:35:02 GMT+3] Exec completed (oceanic-, code 0) :: toolContractAuditPath

Conversation info (untrusted metadata):
\`\`\`json
{"message_id":"2627","sender_id":"685428367","timestamp":"Sat 2026-04-11 20:35 GMT+3"}
\`\`\`

Sender (untrusted metadata):
\`\`\`json
{"label":"therap (685428367)","id":"685428367","name":"therap"}
\`\`\`

did you scrap info for this, or did you check the actual implementation or how did you come up with this specific answer?`,
);
assert.equal(
  sanitizedDirectPrompt.prompt,
  "did you scrap info for this, or did you check the actual implementation or how did you come up with this specific answer?",
);
assert.equal(sanitizedDirectPrompt.contaminationClass, "auto_injected_prompt_context");
const fullySuppressedPrompt = __brainAutorecallTestHooks.sanitizeMainDirectPrompt(
  `ME-ANNA Self-Turn Binding Law (auto):
- Bound self-turn facet: uncertainty_posture.

Executive Context (auto):
- Turn mode: interactive_plan

System: [2026-04-11 20:35:02 GMT+3] Exec completed (oceanic-, code 0) :: toolContractAuditPath`,
);
assert.equal(fullySuppressedPrompt.prompt, "");
const protectedTurnStateMerge = __brainAutorecallTestHooks.mergeProtectedTurnStateTelemetry(
  {
    mainDirectTurnClass: "self_truth_short",
    controllerTruthFamilyClass: "self_identity",
    selfAnswerSurfaceClass: "current_self_identity",
    selfAnswerSurfaceId: "me_anna_identity_current",
    selfAnswerSurfaceSummary: "ME-ANNA identity summary.",
  },
  {
    mainDirectTurnClass: "",
    controllerTruthFamilyClass: "",
    selfAnswerSurfaceClass: "none",
    selfAnswerSurfaceId: "",
    selfAnswerSurfaceSummary: "",
  },
);
assert.equal(protectedTurnStateMerge.mainDirectTurnClass, "self_truth_short");
assert.equal(protectedTurnStateMerge.controllerTruthFamilyClass, "self_identity");
assert.equal(protectedTurnStateMerge.selfAnswerSurfaceClass, "current_self_identity");
assert.equal(
  __brainAutorecallTestHooks.classifyHotPathTelemetryEvent({
    duplicateSuppressed: true,
  }),
  "duplicate_replay_suppression",
);
assert.equal(
  __brainAutorecallTestHooks.classifyHotPathTelemetryEvent({
    mainDirectTurnClass: "suppressed_contaminated_input",
  }),
  "contaminated_reentry_blocked",
);
assert.equal(
  __brainAutorecallTestHooks.classifyHotPathTelemetryEvent({
    turnId: "canonical-turn",
  }),
  "canonical_turn",
);
assert.equal(__brainAutorecallTestHooks.resolveGatewayMainDirectTurnClass("provenance_audit", ""), "provenance_audit");
assert.equal(__brainAutorecallTestHooks.resolveGatewayMainDirectTurnClass("advisory_plan", "history_archive"), "history_archive");
const targetedSelfDirectPrompt = __brainAutorecallTestHooks.resolveTargetedSelfControllerSystemPrompt({
  directReplyText: "I am ME-ANNA.",
  transportPolicy: {
    controllerOwnedSelfTurn: true,
    selfAnswerSurfaceClass: "current_self_identity",
    controllerTruthFamilyClass: "self_identity",
    selfAnswerSurfaceId: "me_anna_identity_current",
    selfAnswerSurfaceSummary: "ME-ANNA identity is controller-bound.",
  },
});
assert.ok(targetedSelfDirectPrompt.includes("original operator prompt"));
assert.ok(targetedSelfDirectPrompt.includes("controller-bound exact answer text"));
assert.ok(targetedSelfDirectPrompt.includes("Return exactly the controller-bound exact answer text as the final answer."));
assert.ok(targetedSelfDirectPrompt.includes("Do not paraphrase, summarize, shorten, restyle, or prepend any label to it."));
assert.equal(
  __brainAutorecallTestHooks.shouldExactClampControllerReply({
    controllerReplyOnly: "I am ME-ANNA.",
    mainDirectTurnClass: "self_truth_short",
    transportPolicy: {
      controllerOwnedSelfTurn: true,
      selfAnswerSurfaceClass: "current_self_identity",
    },
  }),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.shouldExactClampControllerReply({
    controllerReplyOnly: "What does 'these' refer to?",
    mainDirectTurnClass: "ordinary_execute",
    transportPolicy: {
      controllerOwnedSelfTurn: false,
    },
  }),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.shouldExactClampControllerReply({
    controllerReplyOnly:
      "I have several same-self different-function organs rather than biological organs: Speaking and reflective lanes (Main Lane, Codex Backvoice); Thinking and continuity organs (Self Model, Awareness Router); Runtime and delivery organs (Gateway Body, Controller Daemon).",
    mainDirectTurnClass: "self_truth_short",
    transportPolicy: {
      controllerOwnedSelfTurn: true,
      selfAnswerSurfaceClass: "current_self_topology",
    },
  }),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.isMemoryRetrievalProbePrompt("do you remember what i told you your name means?"),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.isExplicitRememberPrompt("do you remember what i told you your name means?"),
  false,
);
assert.equal(
  __brainAutorecallTestHooks.isExplicitStoreDirectivePrompt("remember this: my name means nearness"),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.extractAutoCaptureCandidates("do you remember what i told you your name means?", {
    maxPromptChars: 900,
    explicitRemember: false,
    ttlDays: 14,
  }).length,
  0,
);
const confirmedDurableCandidate = __brainAutorecallTestHooks.buildConfirmedDurableSemanticCandidate({
  answerPrompt: "what do you think your name means in ancient sumer?",
  answerText: "My name means nearness or presence in ancient Sumerian.",
  questionTurnRef: "turn-q",
  answerTurnRef: "turn-a",
  confirmationTurnRef: "turn-c",
  ttlDays: 14,
});
assert.equal(confirmedDurableCandidate?.captureClass, "answer_fact");
assert.equal(confirmedDurableCandidate?.promoteHint, true);
const rewrittenAssistantMessage = __brainAutorecallTestHooks.replaceAssistantMessageText(
  {
    role: "assistant",
    content: [{ type: "text", text: "Wrong paraphrase." }],
  },
  "I am ME-ANNA.",
) as { content?: unknown };
assert.deepEqual(rewrittenAssistantMessage.content, [{ type: "text", text: "I am ME-ANNA." }]);
const rewrittenWrappedAssistantMessage = __brainAutorecallTestHooks.replaceAssistantMessageText(
  {
    type: "message",
    message: {
      role: "assistant",
      content: [{ type: "text", text: "Wrong paraphrase." }],
    },
  },
  "I am ME-ANNA.",
) as { message?: unknown };
assert.deepEqual(
  (rewrittenWrappedAssistantMessage.message as { content?: unknown })?.content,
  [{ type: "text", text: "I am ME-ANNA." }],
);

assert.equal(__brainAutorecallTestHooks.shouldRunRecallFamilyReview("ordinary_hot"), true);
assert.equal(__brainAutorecallTestHooks.shouldRunRecallFamilyReview("recovery_debug"), false);
assert.equal(
  __brainAutorecallTestHooks.shouldFailOpenMainTelegramRotation({
    sessionKey: "agent:main:telegram:direct:685428367",
    role: "main",
    sessionMode: "rotate_before_call",
    bodySession: false,
    awarenessEvalPrompt: false,
    syntheticMainProbe: false,
  }),
  true,
);
assert.equal(
  __brainAutorecallTestHooks.shouldFailOpenMainTelegramRotation({
    sessionKey: "agent:main:telegram:direct:685428367",
    role: "main",
    sessionMode: "reuse",
    bodySession: false,
    awarenessEvalPrompt: false,
    syntheticMainProbe: false,
  }),
  false,
);
assert.equal(
  __brainAutorecallTestHooks.shouldFailOpenMainTelegramRotation({
    sessionKey: "agent:main:webchat:direct:685428367",
    role: "main",
    sessionMode: "rotate_before_call",
    bodySession: false,
    awarenessEvalPrompt: false,
    syntheticMainProbe: false,
  }),
  true,
);
assert.equal(__brainAutorecallTestHooks.shouldBlockMemorySearchForRecallQueryClass("history_archive"), true);
assert.equal(__brainAutorecallTestHooks.shouldBlockMemorySearchForRecallQueryClass("durable_semantic"), true);
assert.equal(__brainAutorecallTestHooks.shouldBlockMemorySearchForRecallQueryClass("controller_truth_only"), true);
assert.equal(__brainAutorecallTestHooks.shouldBlockMemorySearchForRecallQueryClass("none"), false);
assert.equal(
  __brainAutorecallTestHooks.resolveRecallReplySurfaceContextProfile("ordinary_hot", "history_archive"),
  "history_retrieval",
);
assert.equal(
  __brainAutorecallTestHooks.resolveRecallReplySurfaceContextProfile("ordinary_hot", "durable_semantic"),
  "semantic_retrieval",
);
assert.equal(
  __brainAutorecallTestHooks.resolveRecallReplySurfaceContextProfile("ordinary_hot", "controller_truth_only"),
  "ordinary_hot",
);

const historySystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  recallQueryClass: "history_archive",
  recallConfidenceClass: "nearest_available",
  historyRecallAvailable: true,
  historyRecallFallbackAllowed: false,
  explicitForensicsRequested: false,
});
assert.ok(historySystemPrompt.includes("History recall context was prepended"));
assert.ok(historySystemPrompt.includes("Answer directly from that bound archive recall only"));
assert.ok(historySystemPrompt.includes("list only those rows in chronological order"));
assert.ok(historySystemPrompt.includes("matched prior assistant answer"));
assert.ok(historySystemPrompt.includes("Do not call tools"));
assert.ok(historySystemPrompt.includes("world_runtime"));
assert.ok(historySystemPrompt.includes("quoted_artifact_forensics"));
assert.ok(historySystemPrompt.includes("nearest available"));

const historyForensicsPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  recallQueryClass: "history_archive",
  recallConfidenceClass: "exact",
  historyRecallAvailable: true,
  historyRecallFallbackAllowed: true,
  explicitForensicsRequested: true,
});
assert.ok(historyForensicsPrompt.includes("explicit forensics was requested"));
assert.ok(historyForensicsPrompt.includes("one clean final answer only"));

const semanticSystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  recallQueryClass: "durable_semantic",
  recallConfidenceClass: "approximate",
});
assert.ok(semanticSystemPrompt.includes("Durable memory recall is prepended"));
assert.ok(semanticSystemPrompt.includes("Prefer structured durable facts first, then answer-bearing transcript evidence"));
assert.ok(semanticSystemPrompt.includes("say that uncertainty plainly instead of inventing a remembered answer"));
assert.ok(semanticSystemPrompt.includes("Do not drift into runtime/continuity answers"));
assert.ok(semanticSystemPrompt.includes("approximate"));

const advisorySystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
    mainDirectTurnClass: "advisory_plan",
  },
});
assert.ok(advisorySystemPrompt.includes("advisory planning turn"));
assert.ok(advisorySystemPrompt.includes("assistant-authored summary lines"));
const provenanceSystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
    mainDirectTurnClass: "provenance_audit",
  },
});
assert.ok(provenanceSystemPrompt.includes("provenance-audit turn"));
assert.ok(provenanceSystemPrompt.includes("quoted_artifact_forensics"));

const downgradedHistorySystemPrompt = __brainAutorecallTestHooks.resolveReplySurfaceSystemPrompt({
  meAnnaControllerReplyOnly: "",
  meAnnaInlineReplyPrefix: "",
  meAnnaContext: "",
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  recallQueryClass: "controller_truth_only",
  recallConfidenceClass: "unavailable",
});
assert.ok(!downgradedHistorySystemPrompt.includes("History recall context was prepended"));
assert.ok(downgradedHistorySystemPrompt.includes("Memory recall is already provided under"));
assert.ok(__brainAutorecallTestHooks.shouldBlockForArchiveOnlyHistoryRecall("read", "history_archive", false));
assert.ok(__brainAutorecallTestHooks.shouldBlockForArchiveOnlyHistoryRecall("exec", "history_archive", false));
assert.ok(__brainAutorecallTestHooks.shouldBlockForArchiveOnlyHistoryRecall("memory_get", "history_archive", false));
assert.ok(!__brainAutorecallTestHooks.shouldBlockForArchiveOnlyHistoryRecall("read", "history_archive", true));
assert.ok(!__brainAutorecallTestHooks.shouldBlockForArchiveOnlyHistoryRecall("memory_search", "durable_semantic", false));

const targetedSections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    controllerOwnedSelfTurn: true,
    renderPermissionClass: "main_visible_current_truth",
  },
  targetedSelfCarryGuard: "ME-ANNA Self-Turn Binding Law (auto):\n- Prefer the current controller-bound referent over stale session residue.",
  meAnnaContext: "Turn kernel identity block (authoritative):\n- packet_hash=packet-self",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- recall line",
  historyRecallContext: "",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "Continuity summary retained.",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
});
assert.ok(targetedSections.some((item) => item.includes("Turn kernel identity block (authoritative):")));
assert.ok(!targetedSections.some((item) => item.includes("Executive Context (auto):")));
assert.ok(!targetedSections.some((item) => item.includes("Accessed Memory (auto):")));

const targetedDirectSections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "I am ME-ANNA.",
  awarenessEvalPrompt: false,
  transportPolicy: {
    controllerOwnedSelfTurn: true,
    selfAnswerSurfaceClass: "current_self_identity",
  },
  targetedSelfCarryGuard: "carry guard",
  meAnnaContext: "",
  preserveOriginalUserPrompt: true,
  effectiveExecutiveContext: "",
  effectiveRecall: "",
  historyRecallContext: "",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
});
assert.equal(targetedDirectSections.length, 0);

const backfilledTurnStart = __brainAutorecallTestHooks.resolveTurnStartSelfBackfill({
  inlineTransportSessionPolicy: {},
  turnState: {
    transportSessionPolicy: {
      controllerOwnedSelfTurn: true,
      targetedSelfFamily: true,
      turnSelfPacketHash: "packet-runtime",
      routeFamily: "awareness_self",
      consultClass: "self_identity",
      consultTarget: "both",
      selfTurnFacet: "self_runtime",
      activeReferentId: "temporal_orchestration",
      activeReferentKind: "organ",
      renderPermissionClass: "main_visible_current_truth",
      selfAnswerSurfaceClass: "current_self_runtime",
      selfAnswerSurfaceId: "temporal_orchestration",
      selfAnswerSurfaceSummary: "Temporal runtime reached 127.0.0.1:9233.",
    },
    selfTurnFacet: "self_runtime",
    selfAnswerSurfaceClass: "current_self_runtime",
    selfAnswerSurfaceId: "temporal_orchestration",
    selfAnswerSurfaceSummary: "Temporal runtime reached 127.0.0.1:9233.",
    turnSelfPacketHash: "packet-runtime",
    ordinaryTurnConsultClass: "self_identity",
    ordinaryTurnConsultTarget: "both",
    activeReferentId: "temporal_orchestration",
    activeReferentKind: "organ",
    renderPermissionClass: "main_visible_current_truth",
  },
  debugContext: {
    context:
      "Turn kernel identity block (authoritative):\n- packet_hash=packet-runtime\n- self_answer_surface=current_self_runtime [temporal_orchestration]\n- referent=Temporal Runtime and Orchestration [temporal / organ]",
  },
  inlineContext: "",
  inlineControllerReplyOnly: "",
  inlineReplyPrefix: "",
});
assert.equal(backfilledTurnStart.transportSessionPolicy.selfAnswerSurfaceClass, "current_self_runtime");
assert.equal(backfilledTurnStart.transportSessionPolicy.activeReferentId, "temporal_orchestration");
assert.ok(backfilledTurnStart.meAnnaContext.includes("Turn kernel identity block (authoritative):"));
assert.equal(backfilledTurnStart.meAnnaControllerReplyOnly, "");
assert.equal(backfilledTurnStart.failClosed, false);

const backfilledSections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: backfilledTurnStart.meAnnaControllerReplyOnly,
  awarenessEvalPrompt: false,
  transportPolicy: backfilledTurnStart.transportSessionPolicy,
  targetedSelfCarryGuard: __brainAutorecallTestHooks.buildTargetedSelfCarryGuard(
    backfilledTurnStart.meAnnaContext,
    backfilledTurnStart.transportSessionPolicy,
  ),
  meAnnaContext: backfilledTurnStart.meAnnaContext,
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- recall line",
  historyRecallContext: "",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
});
assert.ok(backfilledSections.some((item) => item.includes("Turn kernel identity block (authoritative):")));
assert.ok(!backfilledSections.some((item) => item.includes("Executive Context (auto):")));

const failClosedTurnStart = __brainAutorecallTestHooks.resolveTurnStartSelfBackfill({
  inlineTransportSessionPolicy: {},
  turnState: {
    transportSessionPolicy: {
      controllerOwnedSelfTurn: true,
      targetedSelfFamily: true,
      turnSelfPacketHash: "packet-runtime",
      selfTurnFacet: "self_runtime",
      activeReferentId: "temporal_orchestration",
      activeReferentKind: "organ",
      renderPermissionClass: "main_visible_current_truth",
      selfAnswerSurfaceClass: "current_self_runtime",
      selfAnswerSurfaceId: "temporal_orchestration",
    },
  },
  debugContext: null,
  inlineContext: "",
  inlineControllerReplyOnly: "",
  inlineReplyPrefix: "",
});
assert.equal(failClosedTurnStart.failClosed, true);
assert.ok(failClosedTurnStart.meAnnaControllerReplyOnly.includes("Controller-owned self-turn context was unavailable"));
assert.equal(failClosedTurnStart.meAnnaContext, "");

const normalizedControllerReplyOnlyTurnStart = __brainAutorecallTestHooks.resolveTurnStartSelfBackfill({
  inlineTransportSessionPolicy: {
    controllerOwnedSelfTurn: true,
    selfAnswerSurfaceClass: "current_self_topology",
    controllerTruthFamilyClass: "self_topology",
    mainDirectTurnClass: "self_truth_short",
  },
  turnState: null,
  debugContext: null,
  inlineContext:
    "Controller Notice (auto):\n- Temporal runtime, worker, and orchestration are durable timing and workflow substrate.",
  inlineControllerReplyOnly:
    "Temporal runtime, worker, and orchestration are durable timing and workflow substrate.",
  inlineReplyPrefix: "",
});
assert.equal(
  normalizedControllerReplyOnlyTurnStart.meAnnaContext,
  "Temporal runtime, worker, and orchestration are durable timing and workflow substrate.",
);
assert.equal(
  normalizedControllerReplyOnlyTurnStart.meAnnaControllerReplyOnly,
  "Temporal runtime, worker, and orchestration are durable timing and workflow substrate.",
);

const ordinarySections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    controllerOwnedSelfTurn: false,
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "",
  historyRecallContext: "",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
});
assert.ok(ordinarySections.some((item) => item.includes("Executive Context (auto):")));

const ordinarySectionsWithRecall = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    controllerOwnedSelfTurn: false,
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- recall line",
  historyRecallContext: "",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
});
assert.ok(ordinarySectionsWithRecall.some((item) => item.includes("Accessed Memory (auto):")));

const historySections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- semantic recall line",
  historyRecallContext: "History Recall (auto):\n- requested window: yesterday",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "Continuity summary retained.",
  archivedSessionHistoryContext: "Archived Session History (auto):\n- fallback",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
  recallQueryClass: "history_archive",
  historyRecallFallbackAllowed: false,
});
assert.ok(historySections[0]?.includes("History Recall (auto):"));
assert.equal(historySections.length, 1);
assert.ok(!historySections.some((item) => item.includes("semantic recall line")));
assert.ok(!historySections.some((item) => item.includes("Executive Context (auto):")));

const historyForensicsSections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- semantic recall line",
  historyRecallContext: "History Recall (auto):\n- requested window: yesterday",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "Continuity summary retained.",
  archivedSessionHistoryContext: "Archived Session History (auto):\n- fallback",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
  recallQueryClass: "history_archive",
  historyRecallFallbackAllowed: true,
});
assert.ok(historyForensicsSections[0]?.includes("History Recall (auto):"));
assert.ok(historyForensicsSections.some((item) => item.includes("semantic recall line")));

const semanticSections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- preference line",
  historyRecallContext: "",
  durableSemanticRecallContext: "Durable Semantic Recall (auto):\n- preferred voice profile",
  effectiveContinuityContext: "Continuity summary retained.",
  archivedSessionHistoryContext: "",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
  recallQueryClass: "durable_semantic",
});
assert.equal(semanticSections.length, 2);
assert.ok(semanticSections[0]?.includes("Durable Semantic Recall (auto):"));
assert.ok(semanticSections[1]?.includes("Accessed Memory (auto):"));

const downgradedHistorySections = __brainAutorecallTestHooks.buildReplySurfacePrependSections({
  meAnnaControllerReplyOnly: "",
  awarenessEvalPrompt: false,
  transportPolicy: {
    contextProfile: "ordinary_hot",
  },
  targetedSelfCarryGuard: "",
  meAnnaContext: "",
  effectiveExecutiveContext: "Executive Context (auto):\n- Identity: You are ME-ANNA's main executive lane.",
  effectiveRecall: "Accessed Memory (auto):\n- recall line",
  historyRecallContext: "History Recall (auto):\n- requested window: yesterday",
  durableSemanticRecallContext: "",
  effectiveContinuityContext: "Continuity summary retained.",
  archivedSessionHistoryContext: "Archived Session History (auto):\n- fallback",
  effectiveStartupContinuity: "",
  effectivePolicyContext: "",
  recallQueryClass: "controller_truth_only",
});
assert.ok(downgradedHistorySections.some((item) => item.includes("Executive Context (auto):")));
assert.ok(!downgradedHistorySections.some((item) => item.includes("History Recall (auto):")));

async function main() {
  const gatewaySource = await fs.readFile(
    "C:\\OpenClaw Brain FastLane\\workspace\\.openclaw\\extensions\\brain-autorecall\\index.ts",
    "utf8",
  );
  const gatewayRuntimeSource = await fs.readFile(
    "C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\gateway-cli-Dsd9gHBa.js",
    "utf8",
  );
  const acpRuntimeSource = await fs.readFile(
    "C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\pi-embedded-CbCYZxIb.js",
    "utf8",
  );
  const acpManagerSource = await fs.readFile(
    "C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\manager-Bw8JrihM.js",
    "utf8",
  );
  const staticScanSource = stripForStaticScan(gatewaySource);
  assert.ok(!gatewaySource.includes("wrapperDetails"));
  assert.ok(!gatewaySource.includes("matchesAgentRef"));
  assert.ok(gatewaySource.includes("function mergeSystemPromptAndContext("));
  assert.ok(gatewaySource.includes("function extractWrappedTelegramMessageMeta("));
  assert.ok(gatewaySource.includes("function isDirectTelegramControllerTruthSelfCandidate("));
  assert.ok(gatewaySource.includes("function shouldSkipTargetedSelfControllerFollowups("));
  assert.ok(gatewaySource.includes("function resolveTargetedSelfControllerSystemPrompt("));
  assert.ok(gatewaySource.includes("function shouldExactClampControllerReply("));
  assert.ok(gatewaySource.includes("function replaceAssistantMessageText("));
  assert.ok(gatewaySource.includes("function sanitizeMainDirectPrompt("));
  assert.ok(gatewaySource.includes("function classifyHotPathTelemetryEvent("));
  assert.ok(gatewaySource.includes('"direct-turn-interpret"'));
  assert.ok(gatewaySource.includes("directTurnInterpretation: directTurnInterpretation ?? undefined"));
  assert.ok(gatewaySource.includes("replyOverrideText"));
  assert.ok(!gatewaySource.includes('sourceSurface: isTelegramDirectMainSessionKey(sessionKey)'));
  assert.ok(gatewaySource.includes("Forward-only cleanup policy:"));
  assert.ok(gatewaySource.includes("controllerTruthFamilyClass"));
  assert.ok(gatewaySource.includes("shouldInspectTelegramDirectSessionHistory"));
  assert.ok(gatewaySource.includes("shouldInspectDirectTelegramSession &&"));
  assert.ok(gatewaySource.includes("direct_self_truth:"));
  assert.ok(/shouldSkipTargetedSelfControllerFollowups\(\{\s*transportPolicy:\s*transportSessionPolicy,/m.test(gatewaySource));
  assert.ok(!/shouldSkipTargetedSelfControllerFollowups\(\{\s*transportPolicy,/m.test(gatewaySource));
  assert.ok(gatewaySource.includes("buildExactReplyOverrideMarker"));
  assert.ok(gatewaySource.includes("prependSystemContext: [prependContext, replyOverrideMarker]"));
  assert.ok(!gatewaySource.includes("prependContext: meAnnaContext"));
  assert.ok(gatewaySource.includes('mainDirectTurnClass: "suppressed_contaminated_input"'));
  assert.ok(gatewaySource.includes("historyRecallFailureReplyOnly"));
  assert.ok(gatewaySource.includes("historyRecallQuestionRows"));
  assert.ok(gatewaySource.includes("historyRecallPriorAnswerCandidates"));
  assert.ok(gatewaySource.includes("recallQueryClass: controllerRecallQueryClass || undefined"));
  assert.ok(gatewaySource.includes("let continuitySummary: SessionContinuitySummary = {"));
  assert.ok(gatewaySource.includes('api.on(\n    "llm_input"'));
  assert.ok(gatewaySource.includes('api.on(\n    "llm_output"'));
  assert.ok(gatewaySource.includes('api.on(\n    "before_message_write"'));
  assert.ok(gatewaySource.includes('api.on(\n    "message_sending"'));
  assert.ok(gatewaySource.includes("exact controller reply clamp armed"));
  assert.ok(gatewaySource.includes("exact controller reply clamp applied at before_message_write"));
  assert.ok(gatewaySource.includes("exact controller reply clamp applied at message_sending"));
  assert.ok(!gatewaySource.includes("msg.history"));
  assert.ok(!/(^|[^\w$.])type\s*,/m.test(staticScanSource));
  assert.ok(!/(^|[^\w$.])type\s*}/m.test(staticScanSource));
  assert.ok(gatewayRuntimeSource.includes("function scrubOperatorVisibleTranscriptText("));
  assert.ok(gatewayRuntimeSource.includes("function sanitizeOperatorVisibleTranscriptContent("));
  assert.ok(gatewayRuntimeSource.includes("suppressed_injected_transcript_message"));
  assert.ok(gatewayRuntimeSource.includes("context.addChatRun(runId"));
  assert.ok(acpRuntimeSource.includes("function scrubOperatorVisibleAcpTranscriptText("));
  assert.ok(acpManagerSource.includes("const hasAcpMeta = Boolean(acp && typeof acp === \"object\" && Object.keys(acp).length > 0);"));

  const tempStateRoot = await fs.mkdtemp(path.join(os.tmpdir(), "brain-autorecall-rotate-"));
  const sessionsDir = path.join(tempStateRoot, "agents", "main", "sessions");
  await fs.mkdir(sessionsDir, { recursive: true });
  const previousSessionFile = path.join(sessionsDir, "existing.jsonl");
  await fs.writeFile(previousSessionFile, "", "utf8");
  const contaminatedSessionFile = path.join(sessionsDir, "contaminated.jsonl");
  await fs.writeFile(
    contaminatedSessionFile,
    [
      JSON.stringify({
        type: "message",
        message: {
          role: "user",
          content: [
            {
              type: "text",
              text: "Controller Notice (auto):\nI am ME-ANNA.\n\nSystem: [2026-04-11 20:35:02 GMT+3] Exec completed (oceanic-, code 0) :: toolContractAuditPath\n\nwho are you?",
            },
          ],
        },
      }),
      JSON.stringify({
        type: "message",
        message: {
          role: "assistant",
          content: [{ type: "text", text: "I am ME-ANNA." }],
        },
      }),
    ].join("\n"),
    "utf8",
  );
  await fs.writeFile(
    path.join(sessionsDir, "sessions.json"),
    JSON.stringify(
      {
        "agent:main:telegram:direct:685428367": {
          sessionId: "existing",
          sessionFile: previousSessionFile,
          updatedAt: 1775820000000,
        },
      },
      null,
      2,
    ),
    "utf8",
  );
  const previousStateDir = process.env.OPENCLAW_STATE_DIR;
  process.env.OPENCLAW_STATE_DIR = tempStateRoot;
  try {
    const contaminatedInspection = await __brainAutorecallTestHooks.inspectTelegramDirectSessionFile(contaminatedSessionFile);
    assert.equal(contaminatedInspection.contaminatedUserHistory, true);
    assert.ok((contaminatedInspection.sessionFileRowCount ?? 0) >= 1);
    const shouldCutover = __brainAutorecallTestHooks.shouldCutoverTelegramDirectSession({
      sessionKey: "agent:main:telegram:direct:685428367",
      role: "main",
      bodySession: false,
      awarenessEvalPrompt: false,
      syntheticMainProbe: false,
      transportSessionEvidence: {
        sessionFile: contaminatedSessionFile,
        sessionFileRowCount: contaminatedInspection.sessionFileRowCount,
        sessionFileByteSize: contaminatedInspection.sessionFileByteSize,
        contaminatedUserHistory: contaminatedInspection.contaminatedUserHistory,
        lastObservedInputTokens: 0,
      },
      ordinaryMainSessionMaxRows: 9999,
      ordinaryMainSessionMaxBytes: 999999,
      ordinaryMainProviderInputCeiling: 999999,
    });
    assert.equal(shouldCutover.shouldCutover, true);
    assert.equal(shouldCutover.reason, "telegram_direct_contaminated_history_cutover");
    const shouldNotCutoverWebchat = __brainAutorecallTestHooks.shouldCutoverTelegramDirectSession({
      sessionKey: "agent:main:webchat:direct:685428367",
      role: "main",
      bodySession: false,
      awarenessEvalPrompt: false,
      syntheticMainProbe: false,
      transportSessionEvidence: {
        sessionFile: contaminatedSessionFile,
        sessionFileRowCount: contaminatedInspection.sessionFileRowCount,
        sessionFileByteSize: contaminatedInspection.sessionFileByteSize,
        contaminatedUserHistory: contaminatedInspection.contaminatedUserHistory,
        lastObservedInputTokens: 0,
      },
      ordinaryMainSessionMaxRows: 9999,
      ordinaryMainSessionMaxBytes: 999999,
      ordinaryMainProviderInputCeiling: 999999,
    });
    assert.equal(shouldNotCutoverWebchat.shouldCutover, false);

    const duplicateStateRoot = await fs.mkdtemp(path.join(os.tmpdir(), "brain-autorecall-dup-"));
    const duplicateTurnStateDir = path.join(duplicateStateRoot, "brain", "_state", "lifecycle", "turn-state");
    await fs.mkdir(duplicateTurnStateDir, { recursive: true });
    await fs.writeFile(
      path.join(duplicateTurnStateDir, "dup-turn.json"),
      JSON.stringify(
        {
          turnId: "dup-turn",
          sessionKey: "agent:main:telegram:direct:685428367",
          sourceMessageId: "2640",
          createdAt: new Date().toISOString(),
        },
        null,
        2,
      ),
      "utf8",
    );
    const duplicateTurn = await __brainAutorecallTestHooks.findRecentDuplicateTelegramTurnBundle(
      duplicateStateRoot,
      "agent:main:telegram:direct:685428367",
      "2640",
    );
    assert.equal(duplicateTurn?.turnId, "dup-turn");

    const telemetryWorkspace = await fs.mkdtemp(path.join(os.tmpdir(), "brain-autorecall-telemetry-"));
    const telemetryTurnStateDir = path.join(telemetryWorkspace, "brain", "_state", "lifecycle", "turn-state");
    await fs.mkdir(telemetryTurnStateDir, { recursive: true });
    await fs.writeFile(
      path.join(telemetryTurnStateDir, "canonical-turn.json"),
      JSON.stringify(
        {
          turnId: "canonical-turn",
          controllerTruthFamilyClass: "self_identity",
          selfAnswerSurfaceClass: "current_self_identity",
          mainDirectTurnClass: "self_truth_short",
        },
        null,
        2,
      ),
      "utf8",
    );
    await fs.writeFile(
      path.join(telemetryWorkspace, "brain", "_state", "lifecycle", "hot-path-latency-state.json"),
      "{}\n",
      "utf8",
    );
    await fs.writeFile(
      path.join(telemetryWorkspace, "brain", "_state", "lifecycle", "hot-path-latency-events.jsonl"),
      "",
      "utf8",
    );
    const beforeCanonicalTurnState = await fs.readFile(
      path.join(telemetryTurnStateDir, "canonical-turn.json"),
      "utf8",
    );
    await __brainAutorecallTestHooks.patchTurnTelemetry(telemetryWorkspace, "canonical-turn", {
      turnId: "canonical-turn",
      sessionKey: "agent:main:telegram:direct:685428367",
      gatewayIngressAt: "2026-04-12T00:00:00.000Z",
      replyCommittedAt: "2026-04-12T00:00:05.000Z",
    });
    await __brainAutorecallTestHooks.patchTurnTelemetry(telemetryWorkspace, "canonical-turn", {
      turnId: "canonical-turn",
      sessionKey: "agent:main:telegram:direct:685428367",
      duplicateSuppressed: true,
      duplicateReason: "same_telegram_message_id_replayed",
      hotPathFailureClass: "duplicate_replay_suppressed",
    });
    const afterCanonicalTurnState = await fs.readFile(
      path.join(telemetryTurnStateDir, "canonical-turn.json"),
      "utf8",
    );
    assert.equal(afterCanonicalTurnState, beforeCanonicalTurnState);
    const hotPathState = JSON.parse(
      await fs.readFile(path.join(telemetryWorkspace, "brain", "_state", "lifecycle", "hot-path-latency-state.json"), "utf8"),
    ) as Record<string, unknown>;
    assert.equal(hotPathState.latestCanonicalTurnId, "canonical-turn");
    assert.equal(hotPathState.latestTurnId, "canonical-turn");
    assert.equal(hotPathState.latestReplaySuppressionTurnId, "canonical-turn");
    await fs.rm(telemetryWorkspace, { recursive: true, force: true });

    const rotationMeta = await __brainAutorecallTestHooks.rotateMainTransportSession(
      "C:\\OpenClaw Brain FastLane\\workspace",
      "main",
      "agent:main:telegram:direct:685428367",
      {
        transportSessionId: "existing",
        sessionFile: previousSessionFile,
        sessionFileRowCount: 12,
        sessionFileByteSize: 456,
        lastObservedInputTokens: 789,
        lastObservedCacheRead: 12,
      },
      "telegram_direct_contaminated_history_cutover",
    );
    const rotatedFile = rotationMeta.transportSessionId
      ? path.join(sessionsDir, `${rotationMeta.transportSessionId}.jsonl`)
      : "";
    const rotatedStat = rotatedFile ? await fs.stat(rotatedFile) : null;
    assert.ok(rotationMeta.transportSessionAction === "rotate_retry");
    assert.ok(Boolean(rotatedStat?.isFile()));
    const rotatedStoreRaw = await fs.readFile(path.join(sessionsDir, "sessions.json"), "utf8");
    const rotatedStore = JSON.parse(rotatedStoreRaw) as Record<string, { sessionId?: string; sessionFile?: string }>;
    assert.equal(
      rotatedStore["agent:main:telegram:direct:685428367"]?.sessionId,
      rotationMeta.transportSessionId,
    );
    assert.equal(
      rotatedStore["agent:main:telegram:direct:685428367"]?.sessionFile,
      rotatedFile,
    );
    await fs.rm(duplicateStateRoot, { recursive: true, force: true });
  } finally {
    if (previousStateDir === undefined) {
      delete process.env.OPENCLAW_STATE_DIR;
    } else {
      process.env.OPENCLAW_STATE_DIR = previousStateDir;
    }
    await fs.rm(tempStateRoot, { recursive: true, force: true });
  }

  console.log("PASS sdk_transport_rotation_selftest");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
