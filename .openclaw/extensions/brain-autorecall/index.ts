import fs from "node:fs/promises";
import fsSync from "node:fs";
import { createHash, randomUUID } from "node:crypto";
import { spawn } from "node:child_process";
import path from "node:path";

type BrainAutoRecallConfig = {
  allowedProviders?: string[];
  minScore?: number;
  maxResults?: number;
  maxChars?: number;

  // Indexing (lexical + graph)
  indexReconcileMinutes?: number;
  indexMaxDirtyPerRun?: number;
  indexFileLimit?: number;
  lexicalMaxCandidates?: number;
  lexicalMaxReads?: number;

  // Graph expansion
  graphEnabled?: boolean;
  graphHops?: number;
  graphMaxNodes?: number;
  graphExpandChildrenOnExplain?: boolean;

  // Observability
  runLogEnabled?: boolean;
  runLogRotateBytes?: number;

  promoteAfterHits?: number;
  gcIntervalMinutes?: number;
  autoCaptureEnabled?: boolean;
  autoCaptureMaxPerRun?: number;
  autoCaptureTtlDays?: number;
  autoCaptureMaxPromptChars?: number;

  // Safety: avoid self-cutoff during active runs.
  blockGatewayLifecycleUnlessExplicit?: boolean;

  // Tier-1 learning loop (error signatures -> policy)
  errorLearningEnabled?: boolean;
  errorSuggestAfter?: number;
  errorPreflightAfter?: number;
  errorEnforceAfter?: number;
  errorStateMaxEntries?: number;
  errorPolicyContextMax?: number;

  // Tool-result persistence guardrails (prevent large transcript/context floods)
  toolResultQuarantineEnabled?: boolean;
  toolResultQuarantineMaxChars?: number;
  toolResultQuarantinePreviewChars?: number;

  // Phase-7 ingestion (map/reduce operational lessons)
  ingestionEnabled?: boolean;
  ingestionMapMaxPerRun?: number;
  ingestionReduceMaxPerRun?: number;
  ingestionPromotionMaxPerRun?: number;
  ingestionBacklogMax?: number;
  ingestionPromotionConfidenceMin?: number;

  // Phase-8 policy tuning (shadow -> canary -> active + rollback)
  autoTuneEnabled?: boolean;
  autoTuneWindowRuns?: number;
  autoTuneMinEvidence?: number;
  autoTuneStep?: number;
  autoTuneCanaryPercent?: number;
  autoTuneShadowToCanaryRuns?: number;
  autoTuneCanaryToActiveRuns?: number;
  autoTuneRollbackErrorRateDelta?: number;
  autoTuneRollbackUnmatchedRateDelta?: number;
  autoTuneRollbackFlapRateDelta?: number;
  autoTuneRollbackCooldownMinutes?: number;
  autoTuneMinConfidence?: number;
  autoTuneRollbackCreditDelta?: number;
  autoTuneCreditSuccessWeight?: number;
  autoTuneCreditFailureWeight?: number;
  autoTuneCreditBlockedWeight?: number;
  autoTuneCreditUnmatchedPenalty?: number;
  autoTuneCreditFlapPenaltyWeight?: number;
  autoTuneCreditTransitionPenaltyWeight?: number;
  autoTuneCreditInhibitoryBias?: number;

  // Tier-3 neuron-like memory (Hebbian co-access graph)
  hebbianEnabled?: boolean;
  hebbianWindow?: number;
  hebbianHops?: number;
  hebbianMaxNodes?: number;
  hebbianNodeMax?: number;
  hebbianDecayHalfLifeDays?: number;
  hebbianBoost?: number;

  // Tier-3 structural semantics graph (import/symbol/call-aware edges)
  structuralEnabled?: boolean;
  structuralUseTreeSitter?: boolean;
  structuralHops?: number;
  structuralMaxNodes?: number;
  structuralUpdateMaxFiles?: number;
  structuralNodeMax?: number;
  structuralDecayHalfLifeDays?: number;
  structuralShortDecayHalfLifeDays?: number;
  structuralLongDecayHalfLifeDays?: number;
  structuralDecayBlendLongWeight?: number;
  structuralHubGamma?: number;
  structuralHubPenaltyMin?: number;
  structuralHubDominanceDegreeThreshold?: number;
  structuralBoost?: number;

  // Tier-2 continuity (canonical session buckets + rolling summary)
  continuityEnabled?: boolean;
  continuityWindowRuns?: number;
  continuityPathMax?: number;
  continuitySignatureMax?: number;
  continuityInjectMaxLines?: number;
  continuityFreshHalfLifeDays?: number;
  continuityEpisodeMax?: number;
  continuityTransitionMax?: number;
  continuitySessionTtlDays?: number;

  // SQLite shadow read-path canary (Tier-2/3 migration)
  sqliteReadCanaryEnabled?: boolean;
  sqliteReadCanaryPercent?: number;
  sqliteReadFallbackOnZero?: boolean;
  sqliteReadFallbackMinOverlap?: number;
  sqliteReadFallbackMaxRankDrift?: number;
  sqliteReadFallbackMaxMissingCritical?: number;

  // SQLite shadow continuity read-path canary (Tier-2 migration)
  continuitySqliteReadCanaryEnabled?: boolean;
  continuitySqliteReadCanaryPercent?: number;
  continuitySqliteReadFallbackOnZero?: boolean;
  continuitySqliteReadFallbackMinOverlap?: number;
  continuitySqliteReadFallbackMaxRunCountDrift?: number;
  continuitySqliteReadFallbackMaxMissingCritical?: number;

  // SQLite authority mode (Phase-B cutover)
  sqliteStateAuthority?: "json" | "sqlite";
  sqliteStateMirrorJsonWrites?: boolean;
  sqliteStateReadFallbackToJson?: boolean;
  sqliteStateWriteFallbackToJsonOnError?: boolean;

  // Optional outbound safety mirror (e.g., Telegram archive DM)
  telegramMirrorEnabled?: boolean;
  telegramMirrorTo?: string;
  telegramMirrorAccountId?: string;
  telegramMirrorDedupeSeconds?: number;
};

type SqliteStateAuthorityMode = "json" | "sqlite";

type MemoryHit = {
  hits: number;
  firstAccessedAt: string;
  lastAccessedAt: string;
  promotedAt?: string;
  promotedTo?: string;
  archivedAt?: string;
  archivedTo?: string;
};

type HitsState = {
  version: 1;
  updatedAt: string;
  entries: Record<string, MemoryHit>;
  gc?: { lastRunAt?: string };
};

type SearchResult = {
  path: string;
  startLine?: number;
  endLine?: number;
  score?: number;
  snippet?: string;
  source?: string;
};

type RunLogDraft = {
  startedAt: string;
  promptHash: string;
  promptPreview: string;
  wantsDepth: boolean;
  provider?: string;
  config: {
    minScore: number;
    maxResults: number;
    maxChars: number;
    graphEnabled: boolean;
    graphHops: number;
    graphMaxNodes: number;
  };
  index?: {
    changed: boolean;
    tookMs: number;
    reconciled: boolean;
    dirtyProcessed: number;
    dirtyRemaining: number;
  };
  recall: {
    vectorCount: number;
    lexicalCount: number;
    graphCount: number;
    hebbianCount: number;
    structuralCount: number;
    structuralGraphSeedCount?: number;
    structuralQuerySeedCount?: number;
    structuralSeedCount?: number;
    structuralSqliteSeedCount?: number;
    structuralSqliteQuerySeedCount?: number;
    structuralCandidateCount?: number;
    structuralSqliteCandidateCount?: number;
    structuralOutgoingHopCount?: number;
    structuralSqliteOutgoingHopCount?: number;
    structuralIncomingHopCount?: number;
    structuralSqliteIncomingHopCount?: number;
    structuralDroppedAsSeedCount?: number;
    structuralSqliteDroppedAsSeedCount?: number;
    structuralDroppedMissingCount?: number;
    structuralZeroReason?: string;
    structuralSqliteZeroReason?: string;
    structuralSqliteSeedPaths?: string[];
    structuralSqliteStateNodeCount?: number;
    structuralSqliteStateEdgeCount?: number;
    structuralSqliteShadowCompared?: boolean;
    structuralSqliteShadowTopK?: number;
    structuralSqliteShadowOverlap?: number;
    structuralSqliteShadowRankDrift?: number;
    structuralSqliteShadowMissingCriticalCount?: number;
    structuralSqliteShadowJsonCount?: number;
    structuralSqliteShadowSqliteCount?: number;
    structuralSqliteShadowJsonTopPaths?: string[];
    structuralSqliteShadowSqliteTopPaths?: string[];
    structuralSqliteShadowMissingCriticalPaths?: string[];
    structuralSqliteShadowError?: string;
    structuralReadMode?: string;
    structuralReadFallbackReason?: string;
    structuralReadCanarySelected?: boolean;
    structuralReadForceFallback?: boolean;
    structuralReadCanaryPercent?: number;
    structuralReadCanaryBucket?: number;
    structuralReadFallbackMinOverlap?: number;
    structuralReadFallbackMaxRankDrift?: number;
    structuralReadFallbackMaxMissingCritical?: number;
    structuralJsonExpandMs?: number;
    structuralSqliteExpandMs?: number;
    structuralHubTopKRatio?: number;
    structuralHubTop3Hits?: number;
    structuralHubPenaltyAppliedAvg?: number;
    structuralHubDominanceThreshold?: number;
    structuralHubDegreeMedian?: number;
    structuralHubGamma?: number;
    structuralHubPenaltyMin?: number;
    structuralShortHalfLifeDays?: number;
    structuralLongHalfLifeDays?: number;
    structuralDecayBlendLongWeight?: number;
    injectedCount: number;
    injectedPaths: string[];
    injectedChars?: number;
    queryType?: string;
  };
  transportPolicy?: TransportPolicy;
  continuity?: {
    canonicalSessionKey: string;
    injectedLineCount: number;
    runCount: number;
    readCanaryEnabled?: boolean;
    readMode?: string;
    readFallbackReason?: string;
    readCanarySelected?: boolean;
    readForceFallback?: boolean;
    readCanaryPercent?: number;
    readCanaryBucket?: number;
    sqliteShadowCompared?: boolean;
    sqliteShadowOverlap?: number;
    sqliteShadowRunCountDrift?: number;
    sqliteShadowMissingCriticalCount?: number;
    sqliteShadowJsonLineCount?: number;
    sqliteShadowSqliteLineCount?: number;
    sqliteShadowError?: string;
    readFallbackMinOverlap?: number;
    readFallbackMaxRunCountDrift?: number;
    readFallbackMaxMissingCritical?: number;
    startupInjectedLineCount?: number;
    startupTurnCount?: number;
    startupSessionFile?: string;
    startupBootAt?: string;
  };
  startupContinuity?: {
    lineCount: number;
    turnCount: number;
    sessionFile: string;
  };
  inputs?: {
    executiveChars: number;
    recallChars: number;
    continuityChars: number;
    archivedChars: number;
    startupChars: number;
    policyChars: number;
  };
  executive?: {
    role: ExecutiveRole;
    turnMode: ExecutiveTurnMode;
    focusPreview: string;
    activeSubsystems: ExecutiveSubsystem[];
    backvoiceStatus: ExecutiveBackvoiceStatus;
    backvoiceRequired: boolean;
    backvoiceDecision?: ExecutiveBackvoiceDecision;
  };
  meAnna?: {
    authorityClass: string;
    verificationState: string;
    nextAction?: string;
    dispatches: ExecutiveDispatchSummary[];
    commitmentsPreview: string[];
    recoverySummary?: string;
    provider?: string;
    winner?: string;
    promotionState?: string;
    shadow?: boolean;
    blockedEvents?: number;
  };
};

type PolicyLevel = "observe" | "suggest" | "preflight" | "enforce";

type SignatureAction = "none" | "preflight_binary" | "block";

type SignatureOutcome = "failure" | "blocked" | "success";

type SignatureCaptureSource = "before_tool_call" | "after_tool_call" | "tool_result_persist";

type SignatureEvent = {
  signature: string;
  toolName: string;
  category: string;
  title: string;
  fixHint: string;
  action: SignatureAction;
  sample?: string;
  outcome: SignatureOutcome;
  captureSource?: SignatureCaptureSource;
  sessionKey: string;
  at: string;
};

type ToolCallIntent = {
  toolName: string;
  params: Record<string, unknown>;
  queuedAtMs: number;
};

type ToolResultCaptureStats = {
  matchedIntents: number;
  unmatchedResults: number;
  dedupeSkipped: number;
  persistedResults: number;
  persistedFailures: number;
  persistedFailureEvents: number;
  quarantineApplied: number;
  quarantineSourceChars: number;
  quarantineWriteFailures: number;
};

type SignatureStats = {
  firstSeenAt: string;
  lastSeenAt: string;
  totalHits: number;
  failureHits: number;
  blockedHits: number;
  successHits: number;
  consecutiveFailures: number;
  consecutiveSuccesses: number;
  uniqueSessionKeys: string[];
};

type SignaturePolicyState = {
  version: 1;
  level: PolicyLevel;
  confidence: number;
  promotedAt?: string;
  demotedAt?: string;
  lastTransitionAt?: string;
  holdUntil?: string;
  cooldownUntil?: string;
};

type PolicyTransitionKind = "promote" | "demote" | "hold";

type PolicyTransition = {
  id?: string;
  signature: string;
  sessionKey: string;
  toolName: string;
  category: string;
  action: SignatureAction;
  fromLevel: PolicyLevel;
  toLevel: PolicyLevel;
  kind: PolicyTransitionKind;
  reason: string;
  confidence: number;
  at: string;
  holdUntil?: string;
  cooldownUntil?: string;
  lagMsSincePromote?: number;
};

type SignatureEntry = {
  signature: string;
  toolName: string;
  category: string;
  title: string;
  fixHint: string;
  action: SignatureAction;
  policyLevel: PolicyLevel;
  policyReason?: string;
  policy?: SignaturePolicyState;
  sample?: string;
  stats: SignatureStats;
  updatedAt: string;
};

type SignatureStateV1 = {
  version: 1;
  updatedAt: string;
  entries: Record<string, SignatureEntry>;
};

type IngestionCursorStateV1 = {
  version: 1;
  updatedAt: string;
  runsByFile: Record<string, number>;
  errorEventsLine: number;
  scratchLessonHashes: Record<string, string>;
  episodesMapLine: number;
  episodesReduceLine: number;
  lastReduceFingerprintBySignature: Record<string, string>;
};

type MappedEpisodeV1 = {
  version: 1;
  id: string;
  at: string;
  source: "run_log" | "error_event" | "scratch_lesson";
  sourceRef: string;
  occurredAt: string;
  signature: string;
  toolName: string;
  category: string;
  outcome: SignatureOutcome | "unknown";
  captureSource: SignatureCaptureSource | "unknown";
  transitionKind?: PolicyTransitionKind;
  transitionFrom?: PolicyLevel;
  transitionTo?: PolicyLevel;
  sessionKey: string;
  promptPreview?: string;
  signal: string;
  fixHint?: string;
};

type ReducedEpisodeV1 = {
  version: 1;
  id: string;
  at: string;
  signature: string;
  title: string;
  lesson: string;
  confidence: number;
  evidenceCount: number;
  failureCount: number;
  blockedCount: number;
  successCount: number;
  promoteCount: number;
  demoteCount: number;
  holdCount: number;
  firstSeenAt: string;
  lastSeenAt: string;
  sampleSignals: string[];
  sourceEpisodeIds: string[];
  sourceRefs: string[];
  fingerprint: string;
};

type LessonFingerprintStateV1 = {
  version: 1;
  updatedAt: string;
  fingerprints: Record<string, { promotedAt: string; relPath: string; signature: string }>;
};

type IngestionSummary = {
  enabled: boolean;
  mapProcessed: number;
  mapBacklog: number;
  mapBudgetHit: boolean;
  reduceProcessed: number;
  reduceProduced: number;
  reduceDeduped: number;
  reduceBacklog: number;
  reduceBudgetHit: boolean;
  promoteScanned: number;
  promoted: number;
  promoteSkippedLowConfidence: number;
  promoteSkippedDuplicate: number;
  promoteBacklog: number;
  promoteBudgetHit: boolean;
  linkedEpisodeIds: string[];
};

type AutoTuneStage = "shadow" | "canary" | "active";

type AutoTuneVariant = "control" | "canary" | "active";

type AutoTuneRunPoint = {
  at: string;
  sessionKey: string;
  variant: AutoTuneVariant;
  negativeEvents: number;
  blockedEvents: number;
  failureEvents: number;
  successEvents: number;
  unmatchedResults: number;
  flapRate: number;
  transitionRate: number;
  creditContractVersion: number;
  successCredit: number;
  inhibitoryCredit: number;
  netCredit: number;
};

type AutoTuneCreditContract = {
  version: number;
  successWeight: number;
  failureWeight: number;
  blockedWeight: number;
  unmatchedPenalty: number;
  flapPenaltyWeight: number;
  transitionPenaltyWeight: number;
  inhibitoryBias: number;
};

type PolicyTunerRecommendation = {
  thresholds: SignatureThresholds;
  confidence: number;
  reason: string;
  basedOnRuns: number;
  generatedAt: string;
};

type PolicyTunerKpiState = {
  totalNegativeEvents: number;
  recurrentNegativeEvents: number;
  interventions: number;
  interventionsResolved: number;
  preventedRepeats: number;
  estimatedTokenSavings: number;
  seenNegativeAt: Record<string, string>;
  pendingInterventions: Record<string, number>;
};

type PolicyTunerStateV1 = {
  version: 1;
  updatedAt: string;
  stage: AutoTuneStage;
  baselineThresholds: SignatureThresholds;
  candidateThresholds: SignatureThresholds;
  activeThresholds: SignatureThresholds;
  canaryPercent: number;
  history: AutoTuneRunPoint[];
  recommendation?: PolicyTunerRecommendation;
  rollbackCooldownUntil?: string;
  lastDecision?: string;
  lastDecisionAt?: string;
  kpi: PolicyTunerKpiState;
};

type PolicyTunerJournalEntry = {
  at: string;
  kind: "recommendation" | "stage_change" | "rollback" | "snapshot";
  stageBefore: AutoTuneStage;
  stageAfter: AutoTuneStage;
  variant: AutoTuneVariant;
  decision: string;
  reason: string;
  baselineThresholds: SignatureThresholds;
  candidateThresholds: SignatureThresholds;
  activeThresholds: SignatureThresholds;
  metrics: {
    negativeEvents: number;
    blockedEvents: number;
    failureEvents: number;
    successEvents: number;
    unmatchedResults: number;
    flapRate: number;
    transitionRate: number;
    successCredit: number;
    inhibitoryCredit: number;
    netCredit: number;
  };
};

type SessionPolicyTuneContext = {
  stage: AutoTuneStage;
  variant: AutoTuneVariant;
  appliedThresholds: SignatureThresholds;
  baselineThresholds: SignatureThresholds;
  recommendationConfidence?: number;
  recommendationReason?: string;
};

type PolicyTunerSummary = {
  enabled: boolean;
  stageBefore: AutoTuneStage;
  stageAfter: AutoTuneStage;
  variant: AutoTuneVariant;
  decision: string;
  rollbackTriggered: boolean;
  cooldownUntil?: string;
  baselineThresholds: SignatureThresholds;
  appliedThresholds: SignatureThresholds;
  candidateThresholds: SignatureThresholds;
  activeThresholds: SignatureThresholds;
  recommendation?: PolicyTunerRecommendation;
  windowRuns: number;
  canaryRuns: number;
  controlRuns: number;
  creditContractVersion: number;
  creditContract: AutoTuneCreditContract;
  shadowCreditRuns: number;
  shadowSuccessCreditWindow: number;
  shadowInhibitoryCreditWindow: number;
  shadowNetCreditWindow: number;
  canarySuccessCreditWindow: number;
  canaryInhibitoryCreditWindow: number;
  canaryNetCreditWindow: number;
  controlSuccessCreditWindow: number;
  controlInhibitoryCreditWindow: number;
  controlNetCreditWindow: number;
  recurrenceRate: number;
  preventedRepeatRatio: number;
  interventionPrecision: number;
  tokenSavingsEstimate: number;
  negativeEventsThisRun: number;
  blockedEventsThisRun: number;
  failureEventsThisRun: number;
  successEventsThisRun: number;
  successCreditThisRun: number;
  inhibitoryCreditThisRun: number;
  netCreditThisRun: number;
  unmatchedResultsThisRun: number;
  flapRateThisRun: number;
  transitionRateThisRun: number;
};

type HebbianEdgeEntry = {
  weight: number;
  count: number;
  lastSeenAt: string;
};

type HebbianNodeEntry = {
  hits: number;
  lastSeenAt: string;
};

type HebbianStateV1 = {
  version: 1;
  updatedAt: string;
  nodes: Record<string, HebbianNodeEntry>;
  edgesByFrom: Record<string, Record<string, HebbianEdgeEntry>>;
};

type HebbianUpdateSummary = {
  enabled: boolean;
  accessCount: number;
  uniquePaths: number;
  pairsReinforced: number;
  nodeCount: number;
  edgeCount: number;
};

type StructuralEdgeKind = "import" | "symbol" | "call";

type StructuralEdgeEntry = {
  kind: StructuralEdgeKind;
  weight: number;
  shortWeight?: number;
  longWeight?: number;
  count: number;
  lastSeenAt: string;
};

type StructuralNodeEntry = {
  hits: number;
  lastSeenAt: string;
  lang?: string;
};

type StructuralStateV1 = {
  version: 1;
  updatedAt: string;
  nodes: Record<string, StructuralNodeEntry>;
  edgesByFrom: Record<string, Record<string, StructuralEdgeEntry>>;
};

type StructuralLink = {
  to: string;
  kind: StructuralEdgeKind;
  weight: number;
};

type StructuralUpdateSummary = {
  enabled: boolean;
  accessCount: number;
  uniquePaths: number;
  parsedFiles: number;
  edgesReinforced: number;
  nodeCount: number;
  edgeCount: number;
  treeSitterUsed: boolean;
  treeSitterAvailable: boolean;
};

type StructuralRecallDiagnostics = {
  seedCount: number;
  candidateCount: number;
  outgoingHopCount: number;
  incomingHopCount: number;
  droppedAsSeedCount: number;
  droppedZeroScoreCount: number;
  hubTopKRatio: number;
  hubTop3Hits: number;
  hubPenaltyAppliedAvg: number;
  hubDominanceThreshold: number;
  hubDegreeMedian: number;
  hubGamma: number;
  hubPenaltyMin: number;
  zeroReason: string;
};

type StructuralExpandResult = {
  results: SearchResult[];
  diagnostics: StructuralRecallDiagnostics;
};

type StructuralShadowParityMetrics = {
  compared: boolean;
  topK: number;
  overlap: number;
  rankDrift: number;
  missingCriticalCount: number;
  jsonCount: number;
  sqliteCount: number;
  jsonTopPaths: string[];
  sqliteTopPaths: string[];
  missingCriticalPaths: string[];
  error?: string;
};

type StructuralSqliteShadowLoad = {
  state: StructuralStateV1 | null;
  loadedNodeCount: number;
  loadedEdgeCount: number;
  dbNodeCount: number;
  dbEdgeCount: number;
  partial: boolean;
  error?: string;
};

type ContinuityShadowParityMetrics = {
  compared: boolean;
  overlap: number;
  runCountDrift: number;
  missingCriticalCount: number;
  jsonLineCount: number;
  sqliteLineCount: number;
  error?: string;
};

type SqliteShadowSectionSummary = {
  attempted: boolean;
  synced: boolean;
  parity: boolean;
  jsonPrimaryCount: number;
  sqlitePrimaryCount: number;
  jsonSecondaryCount: number;
  sqliteSecondaryCount: number;
  error?: string;
};

type SqliteShadowParityStateV1 = {
  version: 1;
  updatedAt: string;
  dbRelPath: string;
  sqliteAvailable: boolean;
  structural: SqliteShadowSectionSummary;
  continuity: SqliteShadowSectionSummary;
};

type ContinuityStatItem = {
  value: string;
  count: number;
  lastSeenAt: string;
};

type SessionContinuityEntry = {
  canonicalSessionKey: string;
  executionContext?: string;
  updatedAt: string;
  lastSeenAt: string;
  runCount: number;
  recentPromptPreviews: string[];
  recentInjectedPaths: string[];
  recentTouchedPaths: string[];
  recentSignatures: string[];
  recentEpisodeRefs: string[];
  recentTransitionRefs: string[];
  recentEpisodeIds: string[];
  recentTransitionIds: string[];
  promptStats?: ContinuityStatItem[];
  touchedPathStats?: ContinuityStatItem[];
  injectedPathStats?: ContinuityStatItem[];
  signatureStats?: ContinuityStatItem[];
  lastTuneStage?: AutoTuneStage;
  lastTuneVariant?: AutoTuneVariant;
};

type SessionContinuityStateV1 = {
  version: 1;
  updatedAt: string;
  sessions: Record<string, SessionContinuityEntry>;
};

type SessionContinuitySummary = {
  enabled: boolean;
  canonicalSessionKey: string;
  injectedLineCount: number;
  runCount: number;
  episodeRefsCount: number;
  transitionRefsCount: number;
  episodeIdsCount: number;
  transitionIdsCount: number;
};

type ExecutiveRole = "main" | "backvoice" | "body";

type ExecutiveSubsystem = "main" | "brain" | "backvoice" | "body" | "guardian";

type ExecutiveTurnMode =
  | "interactive_execute"
  | "interactive_plan"
  | "backvoice_consult"
  | "recovery"
  | "body_task"
  | "learning_eval"
  | "maintenance";

type ExecutiveBackvoiceDecision = "accept" | "reject" | "defer" | "bypass";

type ExecutiveBackvoiceStatus = "not_required" | "pending" | "consulted" | "satisfied";

type ExecutiveDispatchSummary = {
  kind: "backvoice" | "body" | "guardian";
  status: "pass" | "warn" | "fail" | "skip";
  source: string;
  preview: string;
  detailLines?: string[];
  evidencePaths?: string[];
};

type BlockedToolEvent = {
  toolName: string;
  reason: string;
  at: string;
};

type TurnPlanRecord = {
  turnId: string;
  sessionKey: string;
  agentId: string;
  turnMode: ExecutiveTurnMode | string;
  authorityClass: string;
  verificationState: string;
  promptHash: string;
  promptPreview: string;
  planSummary: string;
  nextAction?: string;
  recoveryMode?: boolean;
  createdAt: string;
  updatedAt: string;
};

type TurnVerificationRecord = {
  verificationId: string;
  status: string;
  reason: string;
  toolNames?: string[];
  blockedEvents?: BlockedToolEvent[];
  createdAt: string;
};

type CommitmentRecord = {
  commitmentId: string;
  status: string;
  kind: string;
  title: string;
  detail?: string;
  nextAction?: string;
  updatedAt?: string;
  createdAt?: string;
};

type MemoryCandidateScore = {
  memoryClass: string;
  title: string;
  salience: number;
  confidence: number;
  score: number;
  promote: boolean;
  conflictCheck: boolean;
};

type RecoverySnapshotRecord = {
  snapshotId?: string;
  status?: string;
  summary: string;
  commitments?: CommitmentRecord[];
  dispatches?: ExecutiveDispatchSummary[];
  nextAction?: string;
  createdAt?: string;
};

type FinalVisibleOutputSourceContract = {
  kind?: string;
  turnId?: string;
  semanticFamily?: string;
  frameSource?: string;
  sourceKind?: string;
  sourcePath?: string;
  text?: string;
  textSha256?: string;
  validationStatus?: string;
  deliveryMode?: string;
  immutableForTurnEnd?: boolean;
};

type MeAnnaTurnStartResult = {
  status: string;
  turnId: string;
  sessionKey: string;
  reason?: string;
  context?: string;
  inlineReplyPrefix?: string;
  ordinaryTurnConsultDecisionSource?: string;
  ordinaryTurnConsultModeLabel?: string;
  ordinaryTurnConsultDegradedReason?: string;
  ordinaryTurnConsultRetryCount?: number;
  controllerReplyOnly?: string;
  finalVisibleOutputSourceContract?: FinalVisibleOutputSourceContract;
  implementationTruthNotice?: string;
  plan?: TurnPlanRecord;
  dispatches?: ExecutiveDispatchSummary[];
  commitments?: CommitmentRecord[];
  recovery?: RecoverySnapshotRecord;
  evidencePaths?: string[];
  nextAction?: string;
  authorityClass?: string;
  verificationState?: string;
  provider?: string;
  winner?: string;
  shadow?: boolean;
  promotionState?: string;
  schemaValid?: boolean;
  latencyMs?: number;
  turnStateRef?: string;
  debugContextRef?: string;
  route?: MeAnnaRouteTurnResult;
  stageResume?: Record<string, unknown>;
  criticalBlockerMatrix?: Record<string, unknown>[];
  mainCallBudget?: Record<string, unknown>;
  mainRequestAttribution?: Record<string, unknown>;
  transportSessionPolicy?: Record<string, unknown>;
  transportSessionEvidence?: Record<string, unknown>;
  controllerTruthFamilyClass?: string;
  mainDirectTurnClass?: string;
  duplicateSuppressed?: boolean;
  duplicateReason?: string;
  directTurnInterpretation?: Record<string, unknown>;
  interpretationClass?: string;
  wantsDepth?: boolean;
  winnerMargin?: number;
  needsClarification?: boolean;
  clarificationQuestion?: string;
  safeAbstainReason?: string;
  supportEvidence?: Record<string, unknown>[];
};

type MeAnnaTurnStateBundle = {
  kind?: string;
  available?: boolean;
  turnId?: string;
  sessionKey?: string;
  status?: string;
  reason?: string;
  turnMode?: ExecutiveTurnMode | string;
  authorityClass?: string;
  verificationState?: string;
  nextAction?: string;
  controllerReplyOnly?: string;
  finalVisibleOutputSourceContract?: FinalVisibleOutputSourceContract;
  plan?: TurnPlanRecord;
  dispatches?: ExecutiveDispatchSummary[];
  commitments?: CommitmentRecord[];
  recovery?: RecoverySnapshotRecord;
  selfModel?: Record<string, unknown>;
  contradictions?: Record<string, unknown>[];
  memory?: Record<string, unknown>[];
  coherence?: Record<string, unknown>;
  provider?: string;
  winner?: string;
  shadow?: boolean;
  promotionState?: string;
  schemaValid?: boolean;
  latencyMs?: number;
  evidencePaths?: string[];
  mainCallBudget?: Record<string, unknown>;
  mainRequestAttribution?: Record<string, unknown>;
  transportSessionPolicy?: Record<string, unknown>;
  transportSessionEvidence?: Record<string, unknown>;
  inlineReplyPrefix?: string;
  ordinaryTurnConsultClass?: string;
  ordinaryTurnConsultTarget?: string;
  selfTurnFacet?: string;
  activeReferentId?: string;
  activeReferentKind?: string;
  renderPermissionClass?: string;
  selfAnswerSurfaceClass?: string;
  selfAnswerSurfaceId?: string;
  selfAnswerSurfaceSummary?: string;
  controllerTruthFamilyClass?: string;
  turnSelfPacketHash?: string;
  controllerOwnedSelfTurn?: boolean;
  targetedSelfFamily?: boolean;
  routeFamily?: string;
  mainDirectTurnClass?: string;
  directTurnInterpretation?: Record<string, unknown>;
  interpretationClass?: string;
  wantsDepth?: boolean;
  winnerMargin?: number;
  needsClarification?: boolean;
  clarificationQuestion?: string;
  safeAbstainReason?: string;
  supportEvidence?: Record<string, unknown>[];
};

type MeAnnaTurnStateResult = {
  status: string;
  reason?: string;
  turnId?: string;
  turnStateRef?: string;
  turnState?: MeAnnaTurnStateBundle;
};

type MeAnnaDebugContextBundle = {
  kind?: string;
  available?: boolean;
  turnId?: string;
  sessionKey?: string;
  status?: string;
  reason?: string;
  context?: string;
  controllerReplyOnly?: string;
  inlineReplyPrefix?: string;
};

type MeAnnaDebugContextResult = {
  status: string;
  reason?: string;
  turnId?: string;
  debugContextRef?: string;
  debugContext?: MeAnnaDebugContextBundle;
};

type MeAnnaDirectTurnInterpretationResult = {
  status: string;
  reason?: string;
  directTurnInterpretation?: Record<string, unknown>;
  interpretationClass?: string;
  mainDirectTurnClass?: string;
  consultClass?: string;
  consultTarget?: string;
  controllerTruthFamilyClass?: string;
  selfAnswerSurfaceClass?: string;
  activeReferentId?: string;
  activeReferentKind?: string;
  wantsDepth?: boolean;
  confidence?: number;
  winnerMargin?: number;
  needsClarification?: boolean;
  clarificationQuestion?: string;
  safeAbstainReason?: string;
  supportEvidence?: Record<string, unknown>[];
  recallQueryClass?: string;
  shouldBindRecall?: boolean;
  explicitForensicsRequested?: boolean;
  historyRecallFallbackAllowed?: boolean;
};

type MeAnnaTurnEndResult = {
  status: string;
  turnId: string;
  reason?: string;
  verification?: TurnVerificationRecord;
  implementationTruthCandidate?: Record<string, unknown>;
  implementationTruthNotice?: string;
  createdCommitments?: CommitmentRecord[];
  commitments?: CommitmentRecord[];
  recovery?: RecoverySnapshotRecord;
  autonomy?: Record<string, unknown>;
  evidencePaths?: string[];
  nextAction?: string;
  authorityClass?: string;
  verificationState?: string;
  provider?: string;
  winner?: string;
  shadow?: boolean;
  promotionState?: string;
  blockedEvents?: BlockedToolEvent[];
  criticalBlockerMatrix?: Record<string, unknown>[];
  requestAttribution?: Record<string, unknown>;
  mainDirectTurnClass?: string;
};

type TurnEndCallMetadata = {
  requestId?: string;
  turnId?: string;
  traceId?: string;
  callId?: string;
  providerRef?: string;
  gatewayRef?: string;
  authProfileRef?: string;
  accountRef?: string;
  modelRef?: string;
  inputTokens?: number;
  outputTokens?: number;
  totalTokens?: number;
  cacheReadTokens?: number;
  transportSessionId?: string;
  transportSessionAction?: string;
  preRotationTransportSessionId?: string;
  postRotationTransportSessionId?: string;
  preRotationObservedInputTokens?: number;
  preRotationObservedCacheRead?: number;
  postRotationObservedInputTokens?: number;
  postRotationObservedCacheRead?: number;
  rotationRetryPerformed?: boolean;
  sessionFileRowCount?: number;
  sessionFileByteSize?: number;
  archivedSessionFile?: string;
  archivedSessionRowCount?: number;
  archivedSessionByteSize?: number;
  archiveReason?: string;
  turnSelfPacketHash?: string;
  routeFamily?: string;
  consultClass?: string;
  consultTarget?: string;
  selfTurnFacet?: string;
  activeReferentId?: string;
  activeReferentKind?: string;
  renderPermissionClass?: string;
  selfAnswerSurfaceClass?: string;
  selfAnswerSurfaceId?: string;
  selfAnswerSurfaceSummary?: string;
  controllerTruthFamilyClass?: string;
  recallQueryClass?: string;
  recallConfidenceClass?: string;
  historyRecallAvailable?: boolean;
  historyRecallSufficient?: boolean;
  historyRecallFallbackAllowed?: boolean;
  historyRecallFailureReason?: string;
  historyRecallProvenanceClass?: string;
  historyRecallContext?: string;
  durableSemanticRecallContext?: string;
  recallBindSummary?: string;
  historyRecallQuestionRows?: Record<string, unknown>[];
  historyRecallPriorAnswerCandidates?: Record<string, unknown>[];
  answerObjectClass?: string;
  answerObjectItems?: Record<string, unknown>[];
  answerObjectProvenanceRefs?: string[];
  answerObjectTurnId?: string;
  sourceMessageId?: string;
  sourceMessageTimestamp?: string;
  gatewayIngressAt?: string;
  gatewayHookStartedAt?: string;
  controllerTurnStartAt?: string;
  controllerTurnReadyAt?: string;
  backvoiceCompletedAt?: string;
  postControllerFetchStartedAt?: string;
  postControllerFetchCompletedAt?: string;
  gatewayPromptReadyAt?: string;
  llmInputAt?: string;
  llmOutputAt?: string;
  mainModelStartAt?: string;
  replyCommittedAt?: string;
  telegramSendStartedAt?: string;
  telegramSendCompletedAt?: string;
  telegramDeliveryMessageId?: string;
  telegramDeliveryTarget?: string;
  hotPathFailureClass?: string;
  hotPathFailureReason?: string;
  duplicateSuppressed?: boolean;
  duplicateReason?: string;
  fastPathEligible?: boolean;
  fastPathUsed?: boolean;
  fastPathReason?: string;
  mainDirectTurnClass?: string;
  toolWorkStartedAt?: string;
  toolWorkCompletedAt?: string;
  endToEndTotalMs?: number;
  latestTotalMs?: number;
  latestPhaseTimingsMs?: Record<string, unknown>;
  unattributedGapMs?: number;
  promptContaminationClass?: string;
  promptContaminationReason?: string;
};

type SdkRuntimeConfig = {
  sdkAvailable: boolean;
  gatewayConfigured: boolean;
  gatewayMode: string;
  gatewayBaseUrl: string;
  mainModelAlias: string;
  backvoiceModelAlias: string;
  sessionsEnabled: boolean;
  inputFilterEnabled: boolean;
  toolTrimEnabled: boolean;
  streamingEnabled: boolean;
  shadowMode: string;
  providerContractVersion: number;
  ordinaryMainSessionRotationEnabled: boolean;
  ordinaryMainSessionMaxRows: number;
  ordinaryMainSessionMaxBytes: number;
  ordinaryMainProviderInputCeiling: number;
  ordinaryMainProviderCacheReadCeiling: number;
  ordinaryMainRetryAfterRotate: number;
  ordinaryMainRecallMaxItems: number;
  ordinaryMainRecallMaxChars: number;
  ordinaryMainContinuityMaxLines: number;
  ordinaryMainIncludeStartupContinuityByDefault: boolean;
  ordinaryMainIncludePolicyContextByDefault: boolean;
};

type MainTransportEvidence = {
  transportSessionId?: string;
  sessionFile?: string;
  sessionFileRowCount?: number;
  sessionFileByteSize?: number;
  contaminatedUserHistory?: boolean;
  lastObservedInputTokens?: number;
  lastObservedCacheRead?: number;
  rotationAttempted?: boolean;
  preRotationTransportSessionId?: string;
  postRotationTransportSessionId?: string;
  preRotationObservedInputTokens?: number;
  preRotationObservedCacheRead?: number;
  postRotationObservedInputTokens?: number;
  postRotationObservedCacheRead?: number;
  rotationRetryPerformed?: boolean;
  archiveReason?: string;
  turnSelfPacketHash?: string;
  routeFamily?: string;
  consultClass?: string;
  consultTarget?: string;
  selfTurnFacet?: string;
  activeReferentId?: string;
  activeReferentKind?: string;
  renderPermissionClass?: string;
  selfAnswerSurfaceClass?: string;
  selfAnswerSurfaceId?: string;
  selfAnswerSurfaceSummary?: string;
};

type TransportPolicy = {
  sessionMode?: string;
  contextProfile?: string;
  retryAfterRotate?: number;
  allowRecallInjection?: boolean;
  allowStartupContinuityInjection?: boolean;
  allowPolicyInjection?: boolean;
  budgetClass?: string;
  budgetAction?: string;
  reason?: string;
  requestId?: string;
  turnId?: string;
  sessionKey?: string;
  createdAt?: string;
  transportSessionEvidence?: MainTransportEvidence;
  controllerOwnedSelfTurn?: boolean;
  controllerContextCarrierMode?: string;
  targetedSelfFamily?: boolean;
  turnSelfPacketHash?: string;
  routeFamily?: string;
  consultClass?: string;
  consultTarget?: string;
  selfTurnFacet?: string;
  activeReferentId?: string;
  activeReferentKind?: string;
  renderPermissionClass?: string;
  selfAnswerSurfaceClass?: string;
  selfAnswerSurfaceId?: string;
  selfAnswerSurfaceSummary?: string;
  controllerTruthFamilyClass?: string;
  mainDirectTurnClass?: string;
};

type MainTransportArchiveRecord = {
  sessionKey: string;
  transportSessionId: string;
  sessionFile: string;
  rowCount: number;
  byteSize: number;
  archivedAt: string;
  archiveReason: string;
};

type SdkRuntimeState = {
  kind?: string;
  sdkAvailable?: boolean;
  gatewayConfigured?: boolean;
  gatewayMode?: string;
  gatewayBaseUrl?: string;
  mainModelAlias?: string;
  backvoiceModelAlias?: string;
  sessionsEnabled?: boolean;
  inputFilterEnabled?: boolean;
  toolTrimEnabled?: boolean;
  streamingEnabled?: boolean;
  shadowMode?: string;
  providerContractVersion?: number;
  latestMainTransportPolicy?: Record<string, unknown>;
  latestMainTransportObservation?: Record<string, unknown>;
  latestMainTransportRotation?: Record<string, unknown>;
  mainTransportArchives?: MainTransportArchiveRecord[];
  summary?: string;
  lastUpdatedAt?: string;
};

type PendingLifecycleTurn = {
  turnId: string;
  sessionKey: string;
  createdAt?: string;
  authorityClass?: string;
  verificationState?: string;
};

type PendingLifecycleTurnLoadOptions = {
  notBeforeIso?: string;
  maxAgeMs?: number;
};

function applyMeAnnaInlineReplyPrefix<T extends { text?: string }>(
  payload: T,
  inlineReplyPrefix: string | undefined,
): T {
  const prefix = typeof inlineReplyPrefix === "string" ? inlineReplyPrefix.trim() : "";
  const text = typeof payload.text === "string" ? payload.text : "";
  if (!prefix || !text.trim() || text.startsWith(prefix)) {
    return payload;
  }
  return { ...payload, text: `${prefix}\n\n${text}` } as T;
}

function shouldExactClampControllerReply(params: {
  controllerReplyOnly?: string;
  mainDirectTurnClass?: string;
  transportPolicy?: TransportPolicy | null | undefined;
  forceExact?: boolean;
}) {
  const controllerReplyOnly = typeof params.controllerReplyOnly === "string" ? params.controllerReplyOnly.trim() : "";
  const mainDirectTurnClass = typeof params.mainDirectTurnClass === "string" ? params.mainDirectTurnClass.trim() : "";
  if (params.forceExact === true) {
    return Boolean(controllerReplyOnly);
  }
  return Boolean(
    controllerReplyOnly &&
      (
        (mainDirectTurnClass === "self_truth_short" && isTargetedSelfTransportPolicy(params.transportPolicy)) ||
        (mainDirectTurnClass !== "advisory_plan" && mainDirectTurnClass !== "self_truth_detailed")
      ),
  );
}

function isBindableExactReplySessionKey(value: unknown): boolean {
  const key = normalizeSessionKey(value);
  return Boolean(key && key !== "__no_session__" && !key.startsWith("anon:"));
}

function replaceAssistantMessageText(message: unknown, exactText: string) {
  const text = (exactText ?? "").trim();
  if (!text || !message || typeof message !== "object" || Array.isArray(message)) {
    return message;
  }
  const next = { ...(message as Record<string, unknown>) };
  const nested = next.message;
  if (nested && typeof nested === "object" && !Array.isArray(nested)) {
    return {
      ...next,
      message: replaceAssistantMessageText(nested, text),
    };
  }
  if (typeof next.text === "string") {
    next.text = text;
  }
  if (typeof next.content === "string") {
    next.content = text;
  } else {
    next.content = [{ type: "text", text }];
  }
  return next;
}

function rememberExactControllerReplyClamp(
  sessionKey: string,
  turnId: string | undefined,
  controllerReplyOnly: string | undefined,
  mainDirectTurnClass: string | undefined,
  transportPolicy: TransportPolicy | null | undefined,
  forceExact = false,
) {
  const normalizedSessionKey = normalizeSessionKey(sessionKey);
  const normalizedTurnId = typeof turnId === "string" ? turnId.trim() : "";
  const normalizedReply = typeof controllerReplyOnly === "string" ? controllerReplyOnly.trim() : "";
  if (
    !isBindableExactReplySessionKey(normalizedSessionKey) ||
    !normalizedTurnId ||
    !shouldExactClampControllerReply({
      controllerReplyOnly: normalizedReply,
      mainDirectTurnClass,
      transportPolicy,
      forceExact,
    })
  ) {
    exactControllerReplyClampBySession.delete(normalizedSessionKey);
    return;
  }
  exactControllerReplyClampBySession.set(normalizedSessionKey, {
    turnId: normalizedTurnId,
    content: normalizedReply,
    createdAtMs: Date.now(),
  });
}

function exactControllerReplyClampForSession(sessionKey: string | undefined) {
  const normalizedSessionKey = normalizeSessionKey(sessionKey);
  if (!isBindableExactReplySessionKey(normalizedSessionKey)) {
    exactControllerReplyClampBySession.delete(normalizedSessionKey);
    return "";
  }
  const entry = exactControllerReplyClampBySession.get(normalizedSessionKey);
  if (!entry) {
    return "";
  }
  if (Date.now() - entry.createdAtMs > EXACT_CONTROLLER_REPLY_CLAMP_TTL_MS) {
    exactControllerReplyClampBySession.delete(normalizedSessionKey);
    return "";
  }
  const activeTurn = meAnnaTurnBySession.get(normalizedSessionKey);
  const activeTurnId = typeof activeTurn?.turnId === "string" ? activeTurn.turnId.trim() : "";
  if (!activeTurnId || activeTurnId !== entry.turnId) {
    exactControllerReplyClampBySession.delete(normalizedSessionKey);
    return "";
  }
  return typeof entry?.content === "string" ? entry.content.trim() : "";
}

function freshExactControllerReplyClampEntries() {
  const entries: Array<{ sessionKey: string; turnId: string; content: string; createdAtMs: number }> = [];
  for (const sessionKey of Array.from(exactControllerReplyClampBySession.keys())) {
    const content = exactControllerReplyClampForSession(sessionKey);
    const entry = exactControllerReplyClampBySession.get(sessionKey);
    if (!content || !entry) {
      continue;
    }
    entries.push({
      sessionKey,
      turnId: entry.turnId,
      content,
      createdAtMs: entry.createdAtMs,
    });
  }
  return entries;
}

function singleFreshExactControllerReplyClamp() {
  const entries = freshExactControllerReplyClampEntries();
  return entries.length === 1 ? entries[0] : null;
}

function rememberFinalVisibleContractDelivery(
  sessionKey: string,
  turnId: string | undefined,
  content: string | undefined,
) {
  const normalizedSessionKey = normalizeSessionKey(sessionKey);
  const normalizedTurnId = typeof turnId === "string" ? turnId.trim() : "";
  const normalizedContent = typeof content === "string" ? content.trim() : "";
  if (!isBindableExactReplySessionKey(normalizedSessionKey) || !normalizedTurnId || !normalizedContent) {
    finalVisibleContractDeliveryBySession.delete(normalizedSessionKey);
    return;
  }
  finalVisibleContractDeliveryBySession.set(normalizedSessionKey, {
    turnId: normalizedTurnId,
    content: normalizedContent,
    createdAtMs: Date.now(),
  });
}

function finalVisibleContractDeliveryForSession(sessionKey: string | undefined) {
  const normalizedSessionKey = normalizeSessionKey(sessionKey);
  if (!isBindableExactReplySessionKey(normalizedSessionKey)) {
    finalVisibleContractDeliveryBySession.delete(normalizedSessionKey);
    return "";
  }
  const entry = finalVisibleContractDeliveryBySession.get(normalizedSessionKey);
  if (!entry) {
    return "";
  }
  if (Date.now() - entry.createdAtMs > FINAL_VISIBLE_CONTRACT_DELIVERY_TTL_MS) {
    finalVisibleContractDeliveryBySession.delete(normalizedSessionKey);
    return "";
  }
  return typeof entry.content === "string" ? entry.content.trim() : "";
}

function freshFinalVisibleContractDeliveryEntries() {
  const entries: Array<{ sessionKey: string; turnId: string; content: string; createdAtMs: number }> = [];
  for (const sessionKey of Array.from(finalVisibleContractDeliveryBySession.keys())) {
    const content = finalVisibleContractDeliveryForSession(sessionKey);
    const entry = finalVisibleContractDeliveryBySession.get(sessionKey);
    if (!content || !entry) {
      continue;
    }
    entries.push({
      sessionKey,
      turnId: entry.turnId,
      content,
      createdAtMs: entry.createdAtMs,
    });
  }
  return entries;
}

function singleFreshFinalVisibleContractDelivery() {
  const entries = freshFinalVisibleContractDeliveryEntries();
  return entries.length === 1 ? entries[0] : null;
}

function finalVisibleOutputContractText(value: unknown): string {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return "";
  }
  const item = value as Record<string, unknown>;
  const text = typeof item.text === "string" ? item.text.trim() : "";
  if (!text) {
    return "";
  }
  const validationStatus = typeof item.validationStatus === "string" ? item.validationStatus.trim().toUpperCase() : "PASS";
  if (validationStatus && validationStatus !== "PASS") {
    return "";
  }
  if (item.immutableForTurnEnd === false) {
    return "";
  }
  return text;
}

function buildExactReplyOverrideMarker(text: string | undefined) {
  const normalized = typeof text === "string" ? text.trim() : "";
  if (!normalized) {
    return "";
  }
  const encoded = Buffer.from(normalized, "utf8").toString("base64");
  return `[[OPENCLAW_REPLY_OVERRIDE_B64:${encoded}]]`;
}

function defaultSdkRuntimeConfig(): SdkRuntimeConfig {
  return {
    sdkAvailable: true,
    gatewayConfigured: false,
    gatewayMode: "none",
    gatewayBaseUrl: "",
    mainModelAlias: "openai-codex/gpt-5.4",
    backvoiceModelAlias: "openai-codex/gpt-5.4",
    sessionsEnabled: true,
    inputFilterEnabled: true,
    toolTrimEnabled: true,
    streamingEnabled: false,
    shadowMode: "off",
    providerContractVersion: 1,
    ordinaryMainSessionRotationEnabled: true,
    ordinaryMainSessionMaxRows: DEFAULT_ORDINARY_MAIN_SESSION_MAX_ROWS,
    ordinaryMainSessionMaxBytes: DEFAULT_ORDINARY_MAIN_SESSION_MAX_BYTES,
    ordinaryMainProviderInputCeiling: DEFAULT_ORDINARY_MAIN_PROVIDER_INPUT_CEILING,
    ordinaryMainProviderCacheReadCeiling: DEFAULT_ORDINARY_MAIN_PROVIDER_CACHE_READ_CEILING,
    ordinaryMainRetryAfterRotate: DEFAULT_ORDINARY_MAIN_RETRY_AFTER_ROTATE,
    ordinaryMainRecallMaxItems: DEFAULT_ORDINARY_MAIN_RECALL_MAX_ITEMS,
    ordinaryMainRecallMaxChars: DEFAULT_ORDINARY_MAIN_RECALL_MAX_CHARS,
    ordinaryMainContinuityMaxLines: DEFAULT_ORDINARY_MAIN_CONTINUITY_MAX_LINES,
    ordinaryMainIncludeStartupContinuityByDefault: DEFAULT_ORDINARY_MAIN_INCLUDE_STARTUP_CONTINUITY,
    ordinaryMainIncludePolicyContextByDefault: DEFAULT_ORDINARY_MAIN_INCLUDE_POLICY_CONTEXT,
  };
}

function normalizeMainTransportEvidence(value: unknown): MainTransportEvidence {
  const item = typeof value === "object" && value ? (value as Record<string, unknown>) : {};
  return {
    transportSessionId: firstStringByKeys([item], ["transportSessionId"]) || undefined,
    sessionFile: firstStringByKeys([item], ["sessionFile"]) || undefined,
    sessionFileRowCount: firstNumberByKeys([item], ["sessionFileRowCount"]) ?? undefined,
    sessionFileByteSize: firstNumberByKeys([item], ["sessionFileByteSize"]) ?? undefined,
    contaminatedUserHistory: Boolean(item.contaminatedUserHistory),
    lastObservedInputTokens: firstNumberByKeys([item], ["lastObservedInputTokens"]) ?? undefined,
    lastObservedCacheRead: firstNumberByKeys([item], ["lastObservedCacheRead"]) ?? undefined,
    rotationAttempted: Boolean(item.rotationAttempted),
    preRotationTransportSessionId: firstStringByKeys([item], ["preRotationTransportSessionId"]) || undefined,
    postRotationTransportSessionId: firstStringByKeys([item], ["postRotationTransportSessionId"]) || undefined,
    preRotationObservedInputTokens: firstNumberByKeys([item], ["preRotationObservedInputTokens"]) ?? undefined,
    preRotationObservedCacheRead: firstNumberByKeys([item], ["preRotationObservedCacheRead"]) ?? undefined,
    postRotationObservedInputTokens: firstNumberByKeys([item], ["postRotationObservedInputTokens"]) ?? undefined,
    postRotationObservedCacheRead: firstNumberByKeys([item], ["postRotationObservedCacheRead"]) ?? undefined,
    rotationRetryPerformed: Boolean(item.rotationRetryPerformed),
    archiveReason: firstStringByKeys([item], ["archiveReason"]) || undefined,
    turnSelfPacketHash: firstStringByKeys([item], ["turnSelfPacketHash"]) || undefined,
    routeFamily: firstStringByKeys([item], ["routeFamily"]) || undefined,
    consultClass: firstStringByKeys([item], ["consultClass"]) || undefined,
    consultTarget: firstStringByKeys([item], ["consultTarget"]) || undefined,
    selfTurnFacet: firstStringByKeys([item], ["selfTurnFacet"]) || undefined,
    activeReferentId: firstStringByKeys([item], ["activeReferentId"]) || undefined,
    activeReferentKind: firstStringByKeys([item], ["activeReferentKind"]) || undefined,
    renderPermissionClass: firstStringByKeys([item], ["renderPermissionClass"]) || undefined,
    selfAnswerSurfaceClass: firstStringByKeys([item], ["selfAnswerSurfaceClass"]) || undefined,
    selfAnswerSurfaceId: firstStringByKeys([item], ["selfAnswerSurfaceId"]) || undefined,
    selfAnswerSurfaceSummary: firstStringByKeys([item], ["selfAnswerSurfaceSummary"]) || undefined,
  };
}

function normalizeTransportPolicy(value: unknown): TransportPolicy {
  const item = typeof value === "object" && value ? (value as Record<string, unknown>) : {};
  const policy: TransportPolicy = {};
  const policyRecord = policy as Record<string, string | number | boolean | MainTransportEvidence | undefined>;
  const stringKeys = [
    "sessionMode",
    "contextProfile",
    "budgetClass",
    "budgetAction",
    "reason",
    "requestId",
    "turnId",
    "sessionKey",
    "createdAt",
    "controllerContextCarrierMode",
    "turnSelfPacketHash",
    "routeFamily",
    "consultClass",
    "consultTarget",
    "selfTurnFacet",
    "activeReferentId",
    "activeReferentKind",
    "renderPermissionClass",
    "selfAnswerSurfaceClass",
    "selfAnswerSurfaceId",
    "selfAnswerSurfaceSummary",
    "controllerTruthFamilyClass",
    "mainDirectTurnClass",
  ];
  for (const key of stringKeys) {
    const candidate = typeof item[key] === "string" ? item[key].trim() : "";
    if (candidate) {
      policyRecord[key] = candidate;
    }
  }
  if (typeof item.retryAfterRotate === "number" && Number.isFinite(item.retryAfterRotate)) {
    policy.retryAfterRotate = item.retryAfterRotate;
  }
  if (typeof item.allowRecallInjection === "boolean") {
    policy.allowRecallInjection = item.allowRecallInjection;
  }
  if (typeof item.allowStartupContinuityInjection === "boolean") {
    policy.allowStartupContinuityInjection = item.allowStartupContinuityInjection;
  }
  if (typeof item.allowPolicyInjection === "boolean") {
    policy.allowPolicyInjection = item.allowPolicyInjection;
  }
  if (typeof item.controllerOwnedSelfTurn === "boolean") {
    policy.controllerOwnedSelfTurn = item.controllerOwnedSelfTurn;
  }
  if (typeof item.targetedSelfFamily === "boolean") {
    policy.targetedSelfFamily = item.targetedSelfFamily;
  }
  if (item.transportSessionEvidence && typeof item.transportSessionEvidence === "object") {
    const evidence = normalizeMainTransportEvidence(item.transportSessionEvidence);
    if (Object.keys(evidence).length > 0) {
      policy.transportSessionEvidence = evidence;
    }
  }
  return policy;
}

function transportPolicyFromTurnStateBundle(turnState: MeAnnaTurnStateBundle | null | undefined): TransportPolicy {
  const persisted = normalizeTransportPolicy(turnState?.transportSessionPolicy);
  const derived = normalizeTransportPolicy({
    turnSelfPacketHash: turnState?.turnSelfPacketHash,
    routeFamily: turnState?.routeFamily,
    consultClass: turnState?.ordinaryTurnConsultClass,
    consultTarget: turnState?.ordinaryTurnConsultTarget,
    selfTurnFacet: turnState?.selfTurnFacet,
    activeReferentId: turnState?.activeReferentId,
    activeReferentKind: turnState?.activeReferentKind,
    renderPermissionClass: turnState?.renderPermissionClass,
    selfAnswerSurfaceClass: turnState?.selfAnswerSurfaceClass,
    selfAnswerSurfaceId: turnState?.selfAnswerSurfaceId,
    selfAnswerSurfaceSummary: turnState?.selfAnswerSurfaceSummary,
    controllerTruthFamilyClass: turnState?.controllerTruthFamilyClass,
    mainDirectTurnClass: turnState?.mainDirectTurnClass,
    controllerOwnedSelfTurn: turnState?.controllerOwnedSelfTurn,
    targetedSelfFamily: turnState?.targetedSelfFamily,
  });
  const merged: TransportPolicy = {
    ...derived,
    ...persisted,
  };
  if (
    merged.controllerOwnedSelfTurn !== true &&
    Boolean((merged.turnSelfPacketHash ?? "").trim()) &&
    (Boolean((merged.selfTurnFacet ?? "").trim()) || Boolean((merged.selfAnswerSurfaceClass ?? "").trim()))
  ) {
    merged.controllerOwnedSelfTurn = true;
  }
  if (merged.targetedSelfFamily !== true && merged.controllerOwnedSelfTurn === true) {
    merged.targetedSelfFamily = true;
  }
  return merged;
}

function defaultSdkRuntimeState(config: SdkRuntimeConfig): SdkRuntimeState {
  return {
    kind: "me_anna_sdk_runtime_state_v1",
    sdkAvailable: config.sdkAvailable,
    gatewayConfigured: config.gatewayConfigured,
    gatewayMode: config.gatewayMode,
    gatewayBaseUrl: config.gatewayBaseUrl,
    mainModelAlias: config.mainModelAlias,
    backvoiceModelAlias: config.backvoiceModelAlias,
    sessionsEnabled: config.sessionsEnabled,
    inputFilterEnabled: config.inputFilterEnabled,
    toolTrimEnabled: config.toolTrimEnabled,
    streamingEnabled: config.streamingEnabled,
    shadowMode: config.shadowMode,
    providerContractVersion: config.providerContractVersion,
    latestMainTransportPolicy: {},
    latestMainTransportObservation: {},
    latestMainTransportRotation: {},
    mainTransportArchives: [],
    summary: "SDK runtime is configured; no main transport decisions recorded yet.",
    lastUpdatedAt: "",
  };
}

async function loadSdkRuntimeConfig(workspaceDir: string): Promise<SdkRuntimeConfig> {
  const abs = path.resolve(workspaceDir, SDK_RUNTIME_CONFIG_REL);
  const defaults = defaultSdkRuntimeConfig();
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    return { ...defaults, ...(parsed && typeof parsed === "object" ? parsed : {}) } as SdkRuntimeConfig;
  } catch {
    return defaults;
  }
}

async function loadSdkRuntimeState(workspaceDir: string, config?: SdkRuntimeConfig): Promise<SdkRuntimeState> {
  const abs = path.resolve(workspaceDir, SDK_RUNTIME_STATE_REL);
  const defaults = defaultSdkRuntimeState(config ?? defaultSdkRuntimeConfig());
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    return {
      ...defaults,
      ...(parsed && typeof parsed === "object" ? parsed : {}),
      mainTransportArchives: Array.isArray((parsed as any)?.mainTransportArchives)
        ? ((parsed as any).mainTransportArchives as MainTransportArchiveRecord[]).slice(-12)
        : [],
    };
  } catch {
    return defaults;
  }
}

function sdkRuntimeSummaryText(state: SdkRuntimeState): string {
  const latestPolicy = state.latestMainTransportPolicy && typeof state.latestMainTransportPolicy === "object" ? state.latestMainTransportPolicy : {};
  const latestObservation =
    state.latestMainTransportObservation && typeof state.latestMainTransportObservation === "object" ? state.latestMainTransportObservation : {};
  const latestRotation =
    state.latestMainTransportRotation && typeof state.latestMainTransportRotation === "object" ? state.latestMainTransportRotation : {};
  const parts: string[] = [];
  if (Object.keys(latestPolicy).length > 0) {
    parts.push(`main transport policy ${String((latestPolicy as any).sessionMode || "unknown")}/${String((latestPolicy as any).contextProfile || "unknown")}`);
  }
  if (Object.keys(latestObservation).length > 0) {
    parts.push(
      `latest observed input=${Number((latestObservation as any).observedInputTokens || 0)} cacheRead=${Number((latestObservation as any).observedCacheRead || 0)}`,
    );
  }
  if (Object.keys(latestRotation).length > 0) {
    parts.push(
      `latest rotation ${String((latestRotation as any).preRotationTransportSessionId || "unknown")} -> ${String((latestRotation as any).postRotationTransportSessionId || "unknown")}`,
    );
  }
  return normalizeExecutivePreview(parts.join(" / ") || "SDK runtime is configured; no main transport decisions recorded yet.", 220);
}

async function writeSdkRuntimeState(workspaceDir: string, state: SdkRuntimeState) {
  const abs = path.resolve(workspaceDir, SDK_RUNTIME_STATE_REL);
  const next = {
    ...state,
    summary: sdkRuntimeSummaryText(state),
    lastUpdatedAt: state.lastUpdatedAt || nowIso(),
  };
  await atomicWriteJson(abs, next);
}

async function appendSdkRuntimeEvent(workspaceDir: string, payload: Record<string, unknown>) {
  const abs = path.resolve(workspaceDir, SDK_RUNTIME_EVENTS_REL);
  const body = `${JSON.stringify({ ...payload, createdAt: typeof payload.createdAt === "string" ? payload.createdAt : nowIso() })}\n`;
  await fs.mkdir(path.dirname(abs), { recursive: true });
  await fs.appendFile(abs, body, "utf8");
}

async function loadSessionStore(workspaceDir: string, agentId: string): Promise<Record<string, unknown>> {
  const stateDir = resolveOpenClawStateDirFromEnv();
  if (!stateDir) {
    return {};
  }
  const indexPath = path.join(stateDir, "agents", agentId, "sessions", "sessions.json");
  try {
    const raw = await fs.readFile(indexPath, "utf8");
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

async function writeSessionStore(workspaceDir: string, agentId: string, store: Record<string, unknown>) {
  const stateDir = resolveOpenClawStateDirFromEnv();
  if (!stateDir) {
    return;
  }
  const indexPath = path.join(stateDir, "agents", agentId, "sessions", "sessions.json");
  await atomicWriteJson(indexPath, store);
}

async function countJsonlRows(absPath: string): Promise<number> {
  try {
    const raw = await fs.readFile(absPath, "utf8");
    return raw.split(/\r?\n/).filter((line) => line.trim().length > 0).length;
  } catch {
    return 0;
  }
}

async function inspectTelegramDirectSessionFile(sessionFile: string): Promise<{
  sessionFileRowCount: number;
  sessionFileByteSize: number;
  contaminatedUserHistory: boolean;
}> {
  try {
    const raw = await fs.readFile(sessionFile, "utf8");
    const lines = raw.split(/\r?\n/).filter((line) => line.trim().length > 0);
    let contaminatedUserHistory = false;
    for (const line of lines.slice(-64)) {
      let parsed: Record<string, unknown> | null = null;
      try {
        parsed = JSON.parse(line) as Record<string, unknown>;
      } catch {
        parsed = parseJsonObjectFromText(line);
      }
      if (!parsed) {
        continue;
      }
      const message = parsed.message && typeof parsed.message === "object" ? (parsed.message as Record<string, unknown>) : {};
      if (message.role !== "user") {
        continue;
      }
      const content = Array.isArray(message.content) ? message.content : [];
      const firstText = content.find((item) => item && typeof item === "object" && typeof (item as Record<string, unknown>).text === "string") as
        | Record<string, unknown>
        | undefined;
      const text = typeof firstText?.text === "string" ? firstText.text.trim() : "";
      if (!text) {
        continue;
      }
      const sanitized = sanitizeMainDirectPrompt(text);
      if ((sanitized.prompt ?? "").trim() !== text.trim() || /^system:\s*\[[^\]]+\]\s*(exec completed|exec failed)/im.test(text)) {
        contaminatedUserHistory = true;
        break;
      }
    }
    return {
      sessionFileRowCount: lines.length,
      sessionFileByteSize: Buffer.byteLength(raw, "utf8"),
      contaminatedUserHistory,
    };
  } catch {
    return {
      sessionFileRowCount: 0,
      sessionFileByteSize: 0,
      contaminatedUserHistory: false,
    };
  }
}

async function findRecentDuplicateTelegramTurnBundle(
  workspaceDir: string,
  sessionKey: string,
  sourceMessageId: string,
): Promise<Record<string, unknown> | null> {
  const root = path.resolve(workspaceDir, "brain/_state/lifecycle/turn-state");
  try {
    const entries = await fs.readdir(root, { withFileTypes: true });
    const files = await Promise.all(
      entries
        .filter((entry) => entry.isFile() && entry.name.endsWith(".json"))
        .map(async (entry) => {
          const abs = path.join(root, entry.name);
          try {
            const stat = await fs.stat(abs);
            return { abs, mtimeMs: stat.mtimeMs };
          } catch {
            return null;
          }
        }),
    );
    const sorted = files
      .filter((item): item is { abs: string; mtimeMs: number } => Boolean(item))
      .sort((a, b) => b.mtimeMs - a.mtimeMs)
      .slice(0, 24);
    const minSeenAt = Date.now() - TELEGRAM_DIRECT_DUPLICATE_MAX_AGE_MS;
    for (const entry of sorted) {
      try {
        const raw = await fs.readFile(entry.abs, "utf8");
        const parsed = parseJsonObjectFromText(raw);
        if (!parsed) {
          continue;
        }
        if ((parsed.sessionKey ?? "") !== sessionKey) {
          continue;
        }
        if ((parsed.sourceMessageId ?? "") !== sourceMessageId) {
          continue;
        }
        const anchorValue =
          typeof parsed.createdAt === "string"
            ? Date.parse(parsed.createdAt)
            : typeof (parsed.plan as Record<string, unknown> | undefined)?.createdAt === "string"
              ? Date.parse((parsed.plan as Record<string, unknown>).createdAt as string)
              : Number.NaN;
        if (Number.isFinite(anchorValue) && anchorValue < minSeenAt) {
          continue;
        }
        return parsed;
      } catch {
        continue;
      }
    }
  } catch {
    return null;
  }
  return null;
}

function shouldCutoverTelegramDirectSession(params: {
  sessionKey: string;
  role: ExecutiveRole | undefined;
  bodySession: boolean;
  awarenessEvalPrompt: boolean;
  syntheticMainProbe: boolean;
  transportSessionEvidence: MainTransportEvidence;
  ordinaryMainSessionMaxRows: number;
  ordinaryMainSessionMaxBytes: number;
  ordinaryMainProviderInputCeiling: number;
}): { shouldCutover: boolean; reason: string } {
  if (
    !isTelegramDirectMainSessionKey(params.sessionKey) ||
    params.role !== "main" ||
    params.bodySession ||
    params.awarenessEvalPrompt ||
    params.syntheticMainProbe
  ) {
    return { shouldCutover: false, reason: "" };
  }
  const laneFlags = telegramDirectLaneFlagsBySession.get(params.sessionKey) ?? {};
  if (laneFlags.duplicateReplayDetectedAtMs) {
    return { shouldCutover: true, reason: "telegram_direct_duplicate_replay_cutover" };
  }
  if (laneFlags.contaminatedReentryBlockedAtMs) {
    return { shouldCutover: true, reason: "telegram_direct_contaminated_reentry_cutover" };
  }
  if (Number(params.transportSessionEvidence.sessionFileRowCount || 0) > Math.max(1, params.ordinaryMainSessionMaxRows)) {
    return { shouldCutover: true, reason: "telegram_direct_session_row_threshold_cutover" };
  }
  if (Number(params.transportSessionEvidence.sessionFileByteSize || 0) > Math.max(1, params.ordinaryMainSessionMaxBytes)) {
    return { shouldCutover: true, reason: "telegram_direct_session_byte_threshold_cutover" };
  }
  if (Number(params.transportSessionEvidence.lastObservedInputTokens || 0) > Math.max(1, params.ordinaryMainProviderInputCeiling)) {
    return { shouldCutover: true, reason: "telegram_direct_observed_input_ceiling_cutover" };
  }
  const contaminatedUserHistory = Boolean((params.transportSessionEvidence as Record<string, unknown>).contaminatedUserHistory);
  if (contaminatedUserHistory) {
    return { shouldCutover: true, reason: "telegram_direct_contaminated_history_cutover" };
  }
  return { shouldCutover: false, reason: "" };
}

async function buildCurrentMainTransportEvidence(
  workspaceDir: string,
  agentId: string,
  sessionKey: string,
  sdkState: SdkRuntimeState,
  options?: {
    skipSessionRowCount?: boolean;
    skipSessionFileStat?: boolean;
  },
): Promise<MainTransportEvidence> {
  const store = await loadSessionStore(workspaceDir, agentId);
  const entry = store[sessionKey];
  const record = entry && typeof entry === "object" ? (entry as Record<string, unknown>) : {};
  const sessionFile = typeof record.sessionFile === "string" ? record.sessionFile.trim() : "";
  let byteSize = 0;
  const skipSessionFileStat = options?.skipSessionFileStat === true || options?.skipSessionRowCount === true;
  if (sessionFile && !skipSessionFileStat) {
    try {
      const stat = await fs.stat(sessionFile);
      byteSize = stat.isFile() ? stat.size : 0;
    } catch {
      byteSize = 0;
    }
  }
  const latestObservation =
    sdkState.latestMainTransportObservation && typeof sdkState.latestMainTransportObservation === "object"
      ? (sdkState.latestMainTransportObservation as Record<string, unknown>)
      : {};
  const latestPolicy =
    sdkState.latestMainTransportPolicy && typeof sdkState.latestMainTransportPolicy === "object"
      ? (sdkState.latestMainTransportPolicy as Record<string, unknown>)
      : {};
  const scopedObservation =
    typeof latestObservation.sessionKey === "string" && latestObservation.sessionKey === sessionKey ? latestObservation : {};
  const scopedPolicy = typeof latestPolicy.sessionKey === "string" && latestPolicy.sessionKey === sessionKey ? latestPolicy : {};
  const skipSessionRowCount = options?.skipSessionRowCount === true;
  return {
    transportSessionId: typeof record.sessionId === "string" ? record.sessionId.trim() : undefined,
    sessionFile: sessionFile || undefined,
    sessionFileByteSize: skipSessionFileStat ? Number((scopedObservation as Record<string, unknown>).sessionFileByteSize || 0) || 0 : byteSize,
    sessionFileRowCount: skipSessionRowCount
      ? Number((scopedObservation as Record<string, unknown>).sessionFileRowCount || 0) || 0
      : sessionFile
        ? await countJsonlRows(sessionFile)
        : 0,
    contaminatedUserHistory: false,
    lastObservedInputTokens: Number(scopedObservation.observedInputTokens || 0) || 0,
    lastObservedCacheRead: Number(scopedObservation.observedCacheRead || 0) || 0,
    rotationAttempted: false,
    turnSelfPacketHash: firstStringByKeys([scopedObservation, scopedPolicy], ["turnSelfPacketHash"]) || undefined,
    routeFamily: firstStringByKeys([scopedObservation, scopedPolicy], ["routeFamily"]) || undefined,
    consultClass: firstStringByKeys([scopedObservation, scopedPolicy], ["consultClass"]) || undefined,
    consultTarget: firstStringByKeys([scopedObservation, scopedPolicy], ["consultTarget"]) || undefined,
    selfTurnFacet: firstStringByKeys([scopedObservation, scopedPolicy], ["selfTurnFacet"]) || undefined,
    activeReferentId: firstStringByKeys([scopedObservation, scopedPolicy], ["activeReferentId"]) || undefined,
    activeReferentKind: firstStringByKeys([scopedObservation, scopedPolicy], ["activeReferentKind"]) || undefined,
    renderPermissionClass: firstStringByKeys([scopedObservation, scopedPolicy], ["renderPermissionClass"]) || undefined,
    selfAnswerSurfaceClass: firstStringByKeys([scopedObservation, scopedPolicy], ["selfAnswerSurfaceClass"]) || undefined,
    selfAnswerSurfaceId: firstStringByKeys([scopedObservation, scopedPolicy], ["selfAnswerSurfaceId"]) || undefined,
    selfAnswerSurfaceSummary: firstStringByKeys([scopedObservation, scopedPolicy], ["selfAnswerSurfaceSummary"]) || undefined,
  };
}

function trimAutoBlock(text: string, maxLines: number, maxChars: number): string {
  const raw = typeof text === "string" ? text.trim() : "";
  if (!raw) {
    return "";
  }
  const lines = raw.split(/\r?\n/);
  const head = lines.shift() || "";
  const budget = Math.max(0, maxChars);
  const selected: string[] = head ? [head] : [];
  let omitted = 0;
  for (const line of lines.filter((candidate) => candidate.trim().length > 0)) {
    if (selected.length - (head ? 1 : 0) >= Math.max(0, maxLines)) {
      omitted += 1;
      continue;
    }
    const candidate = [...selected, line].join("\n");
    if (budget > 0 && candidate.length > budget) {
      omitted += 1;
      continue;
    }
    selected.push(line);
  }
  if (omitted > 0) {
    selected.push(`[omitted ${omitted} continuity line(s); request explicit retrieval for the full source]`);
  }
  return selected.join("\n");
}

function trimRecallContextForOrdinaryHot(text: string, maxItems: number, maxChars: number): string {
  const raw = typeof text === "string" ? text.trim() : "";
  if (!raw) {
    return "";
  }
  const lines = raw.split(/\r?\n/);
  const header = lines.shift() || "";
  const budget = Math.max(0, maxChars);
  const selected: string[] = header ? [header] : [];
  let selectedItems = 0;
  let omitted = 0;
  for (const item of lines.filter((line) => line.trim().startsWith("- "))) {
    if (selectedItems >= Math.max(0, maxItems)) {
      omitted += 1;
      continue;
    }
    const candidate = [...selected, item].join("\n");
    if (budget > 0 && candidate.length > budget) {
      omitted += 1;
      continue;
    }
    selected.push(item);
    selectedItems += 1;
  }
  if (omitted > 0) {
    selected.push(`- Omitted ${omitted} recall item(s) due ordinary-hot budget; request explicit retrieval for full evidence.`);
  }
  return selected.join("\n");
}

function formatCondensedExecutiveContext(plan: ExecutiveTurnPlan | null): string {
  if (!plan || plan.role !== "main") {
    return "";
  }
  return [
    "Executive Context (auto):",
    "- Identity: You are ME-ANNA's main executive lane.",
    "- Authority: operator/user > main.",
    `- Turn mode: ${plan.turnMode}`,
  ].join("\n");
}

function isTargetedSelfTransportPolicy(policy: TransportPolicy | null | undefined): boolean {
  return (
    policy?.controllerOwnedSelfTurn === true ||
    policy?.targetedSelfFamily === true ||
    (policy?.routeFamily === "awareness_self" && Boolean((policy?.turnSelfPacketHash ?? "").trim()))
  );
}

function buildTargetedSelfCarryGuard(
  meAnnaContext: string,
  policy: TransportPolicy | null | undefined,
): string {
  if (!isTargetedSelfTransportPolicy(policy) || !(meAnnaContext || "").trim()) {
    return "";
  }
  return [
    "ME-ANNA Self-Turn Binding Law (auto):",
    "- The controller-owned turn-kernel / control-plane context below is authoritative for this turn.",
    "- This applies to all controller-owned self turns, including future self families that use the same controller contract.",
    "- If a current proposal object, self-runtime fact, or other bound self referent is present below, keep that same referent for short follow-ups.",
    "- Do not ask the user to restate what `that`, `it`, `what about that?`, or `the second one?` refers to when a bound object is already present.",
    "- If the user is ambiguous about which aspect they want, keep the same bound object and either continue with the most salient bounded aspect or ask which aspect of that same object they mean.",
    policy?.selfTurnFacet
      ? `- Bound self-turn facet: ${policy.selfTurnFacet}.`
      : "",
    policy?.selfAnswerSurfaceClass
      ? `- Bound self answer surface: ${policy.selfAnswerSurfaceClass}${(policy.selfAnswerSurfaceId ?? "").trim() ? ` [${policy.selfAnswerSurfaceId}]` : ""}.`
      : "",
    policy?.selfAnswerSurfaceSummary
      ? `- Bound self answer surface summary: ${policy.selfAnswerSurfaceSummary}`
      : "",
    policy?.renderPermissionClass
      ? `- Render stance: ${policy.renderPermissionClass}. Prefer the current controller-bound object over stale session residue.`
      : "- Prefer the current controller-bound object over stale session residue.",
  ].join("\n");
}

function shouldSkipTargetedSelfControllerFollowups(params: {
  transportPolicy: TransportPolicy | null | undefined;
  fastPathEligible?: boolean;
  directReplyText?: string;
  controllerReplyOnly?: string;
  directTelegramChatId?: string;
  wantsDepth?: boolean;
  mainDirectTurnClass?: string;
}): boolean {
  return (
    isTargetedSelfTransportPolicy(params.transportPolicy) &&
    params.fastPathEligible === true &&
    (!params.mainDirectTurnClass || params.mainDirectTurnClass === "self_truth_short") &&
    Boolean((params.directReplyText ?? "").trim() || (params.controllerReplyOnly ?? "").trim()) &&
    Boolean((params.directTelegramChatId ?? "").trim()) &&
    !params.wantsDepth
  );
}

function resolveTargetedSelfControllerSystemPrompt(params: {
  directReplyText: string;
  transportPolicy: TransportPolicy | null | undefined;
}): string {
  const directReplyText = (params.directReplyText ?? "").trim();
  const selfAnswerSurfaceClass = (params.transportPolicy?.selfAnswerSurfaceClass ?? "").trim();
  const selfAnswerSurfaceId = (params.transportPolicy?.selfAnswerSurfaceId ?? "").trim();
  const selfAnswerSurfaceSummary = (params.transportPolicy?.selfAnswerSurfaceSummary ?? "").trim();
  const surfaceLabel = selfAnswerSurfaceClass
    ? `${selfAnswerSurfaceClass}${selfAnswerSurfaceId ? ` [${selfAnswerSurfaceId}]` : ""}`
    : "controller-owned self surface";
  return [
    "A controller-owned direct self-truth answer is already available for this turn.",
    `Bound self surface: ${surfaceLabel}.`,
    selfAnswerSurfaceSummary ? `Bound self surface summary: ${selfAnswerSurfaceSummary}` : "",
    `Controller-bound exact answer text: ${directReplyText}`,
    "Keep the original operator prompt as the visible user message.",
    "Return exactly the controller-bound exact answer text as the final answer.",
    "Do not paraphrase, summarize, shorten, restyle, or prepend any label to it.",
    "Answer as ME-ANNA in one clean final answer only.",
    "Do not mention Controller Notice, prepended context, transport policy, or internal process steps.",
  ]
    .filter((line) => line.trim().length > 0)
    .join(" ");
}

function directSelfTruthFastpathClass(controllerTruthFamilyClass: string | undefined): string {
  const normalized = (controllerTruthFamilyClass ?? "").trim();
  return normalized ? `direct_self_truth:${normalized}` : "";
}

function firstNonEmptyTrimmedString(...values: unknown[]): string {
  for (const value of values) {
    if (typeof value !== "string") {
      continue;
    }
    const trimmed = value.trim();
    if (trimmed) {
      return trimmed;
    }
  }
  return "";
}

function normalizeControllerReplyOnlyContext(context: string, controllerReplyOnly: string): string {
  const rawContext = (context ?? "").trim();
  const rawReply = (controllerReplyOnly ?? "").trim();
  if (!rawContext) {
    return rawReply;
  }
  if (!/^Controller Notice \(auto\):\s*/i.test(rawContext)) {
    return rawContext;
  }
  let stripped = rawContext.replace(/^Controller Notice \(auto\):\s*/i, "").trim();
  stripped = stripped.replace(/^\-\s*/, "").trim();
  if (!stripped) {
    return rawReply;
  }
  if (rawReply && (stripped === rawReply || stripped.endsWith(rawReply))) {
    return rawReply;
  }
  return stripped;
}

function buildTargetedSelfContextUnavailableNotice(policy: TransportPolicy | null | undefined): string {
  const referentId = typeof policy?.activeReferentId === "string" ? policy.activeReferentId.trim() : "";
  const surfaceClass = typeof policy?.selfAnswerSurfaceClass === "string" ? policy.selfAnswerSurfaceClass.trim() : "";
  const referentLine = referentId ? ` Bound referent: ${referentId}.` : "";
  const surfaceLine = surfaceClass ? ` Expected surface: ${surfaceClass}.` : "";
  return `Controller-owned self-turn context was unavailable after turn-start.${referentLine}${surfaceLine} Do not answer from generic recall, provider inference, or abstract definition drift. Retry the same question once controller context is available.`;
}

function resolveTurnStartSelfBackfill(params: {
  inlineTransportSessionPolicy: unknown;
  turnState: MeAnnaTurnStateBundle | null | undefined;
  debugContext: MeAnnaDebugContextBundle | null | undefined;
  inlineContext: string;
  inlineControllerReplyOnly: string;
  inlineReplyPrefix: string;
}) {
  const inlinePolicy = normalizeTransportPolicy(params.inlineTransportSessionPolicy);
  const persistedPolicy = transportPolicyFromTurnStateBundle(params.turnState);
  const transportSessionPolicy: TransportPolicy = {
    ...persistedPolicy,
    ...inlinePolicy,
  };
  const inlineControllerReplyOnly = firstNonEmptyTrimmedString(
    params.inlineControllerReplyOnly,
    params.turnState?.controllerReplyOnly,
    params.debugContext?.controllerReplyOnly,
  );
  const targetedSelfTransport = isTargetedSelfTransportPolicy(transportSessionPolicy);
  const inlineReplyPrefix = inlineControllerReplyOnly
    ? ""
    : firstNonEmptyTrimmedString(
        params.inlineReplyPrefix,
        params.turnState?.inlineReplyPrefix,
        params.debugContext?.inlineReplyPrefix,
      );
  const contextBodySource = firstNonEmptyTrimmedString(params.inlineContext, params.debugContext?.context);
  const contextBody = inlineControllerReplyOnly
    ? normalizeControllerReplyOnlyContext(contextBodySource, inlineControllerReplyOnly)
    : contextBodySource;
  let meAnnaContext = inlineControllerReplyOnly
    ? targetedSelfTransport
      ? contextBody
      : inlineControllerReplyOnly
    : [inlineReplyPrefix ? `- First reply line: "${inlineReplyPrefix}"` : "", contextBody]
        .filter((item) => typeof item === "string" && item.trim().length > 0)
        .join("\n\n");
  let meAnnaControllerReplyOnly = inlineControllerReplyOnly;
  let meAnnaInlineReplyPrefix = inlineReplyPrefix;
  let failClosed = false;
  if (!meAnnaContext && isTargetedSelfTransportPolicy(transportSessionPolicy)) {
    failClosed = true;
    meAnnaControllerReplyOnly = buildTargetedSelfContextUnavailableNotice(transportSessionPolicy);
    meAnnaInlineReplyPrefix = "";
    meAnnaContext = "";
  }
  return {
    transportSessionPolicy,
    meAnnaContext,
    meAnnaControllerReplyOnly,
    meAnnaInlineReplyPrefix,
    backfilledFromTurnState: Object.keys(persistedPolicy).length > 0,
    backfilledFromDebugContext: Boolean(firstNonEmptyTrimmedString(params.debugContext?.context)),
    failClosed,
  };
}

function resolveReplySurfaceSystemPrompt(params: {
  meAnnaControllerReplyOnly: string;
  meAnnaInlineReplyPrefix: string;
  meAnnaContext: string;
  transportPolicy: TransportPolicy | null | undefined;
  preserveOriginalUserPrompt?: boolean;
  recallQueryClass?: string;
  recallConfidenceClass?: string;
  historyRecallAvailable?: boolean;
  historyRecallFallbackAllowed?: boolean;
  explicitForensicsRequested?: boolean;
}): string {
  const {
    meAnnaControllerReplyOnly,
    meAnnaInlineReplyPrefix,
    meAnnaContext,
    transportPolicy,
    preserveOriginalUserPrompt,
    recallQueryClass,
    recallConfidenceClass,
    historyRecallAvailable,
    historyRecallFallbackAllowed,
    explicitForensicsRequested,
  } = params;
  const resolvedContextProfile = resolveRecallReplySurfaceContextProfile(
    (transportPolicy?.contextProfile ?? "").trim(),
    recallQueryClass,
  );
  const mainDirectTurnClass = (transportPolicy?.mainDirectTurnClass ?? "").trim();
  if (meAnnaControllerReplyOnly) {
    if (preserveOriginalUserPrompt && isTargetedSelfTransportPolicy(transportPolicy)) {
      return resolveTargetedSelfControllerSystemPrompt({
        directReplyText: meAnnaControllerReplyOnly,
        transportPolicy,
      });
    }
    return "Reply with exactly the controller-provided answer text already provided in the prepended context. Do not paraphrase it, and do not add any label, wrapper, or extra text before or after it.";
  }
  if (mainDirectTurnClass === "self_truth_short" || mainDirectTurnClass === "self_truth_detailed") {
    return "This is a controller-owned self-truth turn. Answer from the bound controller self-truth only. Do not call tools, do not narrate process steps, do not consult backvoice, and do not emit commentary. Return one clean final answer only.";
  }
  if (mainDirectTurnClass === "advisory_plan") {
    return "This is an advisory planning turn. Commentary is allowed, but only as assistant-authored summary lines. Do not expose raw tool output, raw process polling text, system execution residue, quarantine notices, or internal transport details. Return one coherent final answer.";
  }
  if (mainDirectTurnClass === "provenance_audit") {
    return "This is a provenance-audit turn. Answer from the real operator prompt and controller truth only. Commentary is allowed, but only as assistant-authored summary lines. Do not expose raw tool output, raw process polling text, system execution residue, quarantine notices, or transport details. Do not use provenance wording like quoted_artifact_forensics or world_runtime unless real forensics actually ran.";
  }
  if (meAnnaInlineReplyPrefix) {
    return "A controller-owned first reply line was provided in the prepended context. Keep the rest of the reply consistent with it.";
  }
  if (isTargetedSelfTransportPolicy(transportPolicy) && meAnnaContext.trim()) {
    const selfAnswerSurfaceClass = (transportPolicy?.selfAnswerSurfaceClass ?? "").trim();
    if (selfAnswerSurfaceClass === "current_self_identity") {
      return "Controller-owned ME-ANNA self-identity context was prepended for this turn. Treat the turn-kernel / control-plane block as authoritative. Answer as ME-ANNA from the bound controller identity truth. Never answer as ChatGPT, a generic AI assistant, or provider persona. Do not let any bound proposal object redefine who ME-ANNA is on this identity turn.";
    }
    if (selfAnswerSurfaceClass === "current_self_topology") {
      return "Controller-owned ME-ANNA organ-role and self-topology context was prepended for this turn. Treat it as authoritative. Answer from the bound organ-role or topology truth. If the role or mode exists in controller doctrine or topology, do not deny that it exists. Distinguish same-self different-function organs from non-self substrate or shell.";
    }
    if (selfAnswerSurfaceClass === "current_operator_relationship") {
      return "Controller-owned operator-relationship context was prepended for this self turn. Treat it as authoritative and answer from the bound operator-relationship truth, not from generic assistant relationship language.";
    }
    if (selfAnswerSurfaceClass === "current_mission_posture") {
      return "Controller-owned mission posture context was prepended for this self turn. Treat it as authoritative and answer from the bound mission posture unless the operator explicitly shifts back into proposal continuation.";
    }
    if (selfAnswerSurfaceClass === "current_uncertainty_posture") {
      return "Controller-owned uncertainty context was prepended for this self turn. Treat it as authoritative and answer from controller-tracked uncertainty truth, not generic hedging.";
    }
    if (selfAnswerSurfaceClass === "current_self_update") {
      return "Controller-owned self-update context was prepended for this self turn. Treat it as authoritative and answer from the bound self-update truth, not from generic identity fallback.";
    }
    if (selfAnswerSurfaceClass === "self_turn_unbound") {
      return "This controller-owned self turn is unbound. Do not improvise a self answer or provider persona fallback. Reply only with the bounded controller notice if one is present.";
    }
    return "Controller-owned ME-ANNA context was prepended for this self turn. Treat the turn-kernel / control-plane block as authoritative. This applies to all controller-owned self turns, including future self families that use the same contract. If it says a proposal object, self-runtime fact, or other self referent is bound, answer from that bound referent. For short follow-ups like `that`, `it`, `what about that?`, and `the second one?`, keep the same bound referent unless the user explicitly shifts topic. If the aspect is ambiguous, keep the referent and either continue with the most salient bounded aspect or ask which aspect of that same referent they mean. Prefer the current controller-bound referent over stale session residue.";
  }
  if (resolvedContextProfile === "history_retrieval") {
    const confidenceInstruction =
      (recallConfidenceClass ?? "").trim() === "exact"
        ? "The controller recall binder marked this recall as exact."
        : (recallConfidenceClass ?? "").trim() === "nearest_available"
          ? "The controller recall binder marked this recall as nearest available."
          : (recallConfidenceClass ?? "").trim() === "approximate"
            ? "The controller recall binder marked this recall as approximate."
            : "The controller recall binder could not fully verify this recall.";
    if (!historyRecallFallbackAllowed) {
      if (historyRecallAvailable) {
        return `History recall context was prepended for this turn. Treat the provided continuity, archive, and transcript-anchor context as the authoritative recall surface for this question. Answer directly from that bound archive recall only. If the context includes user-question rows, list only those rows in chronological order. If the context includes one matched prior assistant answer, quote or restate that matched answer directly instead of inventing a hypothetical new answer. If several prior-answer candidates are present, ask one short timestamp disambiguator instead of guessing. Do not call tools, do not narrate checkpoints, do not mention inspecting files/logs/workspace, do not discuss internal process steps, and do not emit provenance wording like world_runtime or quoted_artifact_forensics. ${confidenceInstruction}`;
      }
      return `History recall context was unavailable for this turn. Do not call tools, do not inspect files/logs/workspace, do not narrate checkpoints or process steps, and do not emit provenance wording like world_runtime or quoted_artifact_forensics. Reply with one short bounded line only, stating the archive recall failure, nearest available window if any, and confidence. ${confidenceInstruction}`;
    }
    if (explicitForensicsRequested) {
      return `History recall context was prepended for this turn and explicit forensics was requested. You may inspect files/logs/workspace if needed, but do it silently and return one clean final answer only. Do not narrate checkpoints, verdict headers, internal process steps, or provenance wording like world_runtime or quoted_artifact_forensics. ${confidenceInstruction}`;
    }
    return `History recall context was prepended for this turn. Treat the provided continuity, archive, and transcript-anchor context as the authoritative recall surface for this question. If the context includes user-question rows, list only those rows in chronological order. If the context includes one matched prior assistant answer, quote or restate that matched answer directly. If several prior-answer candidates are present, ask one short timestamp disambiguator instead of guessing. Do not call memory_search for this history/date recall turn, and do not emit provenance wording like world_runtime or quoted_artifact_forensics. If details remain uncertain, say which parts are uncertain instead of claiming you remember nothing. If the requested time window is weak or unavailable, say the nearest available window and how confident the recall is. ${confidenceInstruction}`;
  }
  if (resolvedContextProfile === "semantic_retrieval") {
    const confidenceInstruction =
      (recallConfidenceClass ?? "").trim() === "approximate"
        ? "The controller recall binder marked this durable recall as approximate."
        : (recallConfidenceClass ?? "").trim() === "exact"
          ? "The controller recall binder marked this durable recall as exact."
          : "The controller recall binder may still need cautious wording for this durable recall.";
    return `Durable memory recall is prepended for this turn. Use the provided Accessed Memory context first for preferences, decisions, and what-is-known-about-X questions. Prefer structured durable facts first, then answer-bearing transcript evidence. Do not treat echoed retrieval questions as remembered facts. If the injected durable context does not contain answer-bearing evidence, say that uncertainty plainly instead of inventing a remembered answer. Do not drift into runtime/continuity answers for these questions. Call memory_search only if the injected recall is insufficient. ${confidenceInstruction}`;
  }
  return "Memory recall is already provided under 'Accessed Memory (auto)'. Use it directly when relevant. Avoid calling memory_search unless you need additional recall beyond what was injected. Do not write to brain/nodes (durable writes are plugin-managed); write to brain/scratch and let the plugin promote (use promote_hint:true). Keep replies focused.";
}

function mergeSystemPromptAndContext(params: {
  systemPrompt: string;
  prependContext: string;
  originalHistory: unknown;
}): unknown[] {
  const mergedText = [params.systemPrompt, params.prependContext]
    .filter((item) => typeof item === "string" && item.trim().length > 0)
    .join("\n\n")
    .trim();
  const history = Array.isArray(params.originalHistory) ? [...params.originalHistory] : [];
  if (!mergedText) {
    return history;
  }
  const first = history[0];
  if (first && typeof first === "object" && !Array.isArray(first)) {
    const firstRecord = { ...(first as Record<string, unknown>) };
    const role = typeof firstRecord.role === "string" ? firstRecord.role.trim() : "";
    if (role === "system") {
      const existingContent = firstRecord.content;
      if (typeof existingContent === "string") {
        firstRecord.content = [mergedText, existingContent]
          .filter((item) => typeof item === "string" && item.trim().length > 0)
          .join("\n\n");
      } else if (Array.isArray(existingContent)) {
        firstRecord.content = [{ type: "text", text: mergedText }, ...existingContent];
      } else {
        firstRecord.content = mergedText;
      }
      history[0] = firstRecord;
      return history;
    }
  }
  return [{ role: "system", content: mergedText }, ...history];
}

function buildReplySurfacePrependSections(params: {
  meAnnaControllerReplyOnly: string;
  awarenessEvalPrompt: boolean;
  transportPolicy: TransportPolicy | null | undefined;
  targetedSelfCarryGuard: string;
  meAnnaContext: string;
  preserveOriginalUserPrompt?: boolean;
  effectiveExecutiveContext: string;
  effectiveRecall: string;
  historyRecallContext: string;
  durableSemanticRecallContext: string;
  effectiveContinuityContext: string;
  archivedSessionHistoryContext: string;
  effectiveStartupContinuity: string;
  effectivePolicyContext: string;
  recallQueryClass?: string;
  historyRecallFallbackAllowed?: boolean;
}): string[] {
  const {
    meAnnaControllerReplyOnly,
    awarenessEvalPrompt,
    transportPolicy,
    targetedSelfCarryGuard,
    meAnnaContext,
    preserveOriginalUserPrompt,
    effectiveExecutiveContext,
    effectiveRecall,
    historyRecallContext,
    durableSemanticRecallContext,
    effectiveContinuityContext,
    archivedSessionHistoryContext,
    effectiveStartupContinuity,
    effectivePolicyContext,
    recallQueryClass,
    historyRecallFallbackAllowed,
  } = params;
  const resolvedContextProfile = resolveRecallReplySurfaceContextProfile(
    (transportPolicy?.contextProfile ?? "").trim(),
    recallQueryClass,
  );
  const mainDirectTurnClass = (transportPolicy?.mainDirectTurnClass ?? "").trim();
  if (meAnnaControllerReplyOnly) {
    if (preserveOriginalUserPrompt && isTargetedSelfTransportPolicy(transportPolicy)) {
      return [];
    }
    return [meAnnaContext];
  }
  if (mainDirectTurnClass === "self_truth_short" || mainDirectTurnClass === "self_truth_detailed") {
    return meAnnaContext.trim() ? [meAnnaContext] : [];
  }
  if (mainDirectTurnClass === "advisory_plan" || mainDirectTurnClass === "provenance_audit") {
    return [effectiveExecutiveContext, meAnnaContext, effectiveRecall]
      .filter((item) => typeof item === "string" && item.trim().length > 0)
      .map((item) => item.trim());
  }
  if (awarenessEvalPrompt) {
    return [meAnnaContext];
  }
  if (isTargetedSelfTransportPolicy(transportPolicy)) {
    if (preserveOriginalUserPrompt) {
      return [];
    }
    return [
      targetedSelfCarryGuard,
      meAnnaContext,
      effectiveContinuityContext,
      archivedSessionHistoryContext,
      effectiveStartupContinuity,
      effectivePolicyContext,
    ];
  }
  if (resolvedContextProfile === "history_retrieval") {
    return historyRecallFallbackAllowed ? [historyRecallContext, effectiveRecall] : [historyRecallContext];
  }
  if (resolvedContextProfile === "semantic_retrieval") {
    return [durableSemanticRecallContext, effectiveRecall].filter((item) => typeof item === "string" && item.trim().length > 0);
  }
  return [
    effectiveExecutiveContext,
    meAnnaContext,
    effectiveRecall,
    effectiveContinuityContext,
    archivedSessionHistoryContext,
    effectiveStartupContinuity,
    effectivePolicyContext,
  ];
}

async function buildArchivedSessionHistoryContext(
  workspaceDir: string,
  sessionKey: string,
  sdkState: SdkRuntimeState,
  timezone: string,
): Promise<string> {
  const archives = Array.isArray(sdkState.mainTransportArchives) ? sdkState.mainTransportArchives : [];
  const latest = [...archives].reverse().find((item) => item && item.sessionKey === sessionKey && item.sessionFile);
  if (!latest?.sessionFile) {
    return "";
  }
  const turns = await readLatestTranscriptTurnsForStartup(latest.sessionFile, 6);
  if (turns.length <= 0) {
    return "";
  }
  const joined = turns.map((turn) => formatTurnCompactForStartup(turn, timezone)).join(" | ");
  return [
    "Archived Session History (auto):",
    `- Archived transport session: ${latest.transportSessionId}`,
    `- Latest ${turns.length} archived turns: ${clipForStartup(joined, 800)}`,
  ].join("\n");
}

function shouldRunRecallFamilyReview(contextProfile: string | undefined): boolean {
  return (contextProfile ?? "").trim() === "ordinary_hot";
}

function shouldFailOpenMainTelegramRotation(params: {
  sessionKey: string | undefined;
  role: ExecutiveRole | string | null | undefined;
  sessionMode: string | undefined;
  bodySession?: boolean;
  awarenessEvalPrompt?: boolean;
  syntheticMainProbe?: boolean;
}): boolean {
  const sessionKey = (params.sessionKey ?? "").trim().toLowerCase();
  const role = (params.role ?? "").trim().toLowerCase();
  const sessionMode = (params.sessionMode ?? "").trim();
  return (
    role === "main" &&
    sessionMode === "rotate_before_call" &&
    !params.bodySession &&
    !params.awarenessEvalPrompt &&
    !params.syntheticMainProbe &&
    isMainDirectSessionKey(sessionKey)
  );
}

function shouldBlockMemorySearchForRecallQueryClass(recallQueryClass: string | undefined): boolean {
  const normalized = (recallQueryClass ?? "").trim();
  return normalized === "history_archive" || normalized === "durable_semantic" || normalized === "controller_truth_only";
}

function shouldBlockForArchiveOnlyHistoryRecall(
  toolName: string,
  recallQueryClass: string | undefined,
  historyRecallFallbackAllowed: boolean,
): boolean {
  if ((recallQueryClass ?? "").trim() !== "history_archive" || historyRecallFallbackAllowed) {
    return false;
  }
  return ["memory_search", "memory_get", "read", "exec", "sessions_list", "sessions_history", "session_status"].includes(toolName);
}

function resolveRecallReplySurfaceContextProfile(
  rawContextProfile: string | undefined,
  recallQueryClass: string | undefined,
): string {
  const normalizedQueryClass = (recallQueryClass ?? "").trim();
  if (normalizedQueryClass === "history_archive") {
    return "history_retrieval";
  }
  if (normalizedQueryClass === "durable_semantic") {
    return "semantic_retrieval";
  }
  if (normalizedQueryClass === "controller_truth_only") {
    return "ordinary_hot";
  }
  return (rawContextProfile ?? "").trim();
}

async function loadPendingMainTurnFromLifecycle(
  workspaceDir: string,
  sessionKey: string,
  options: PendingLifecycleTurnLoadOptions = {},
): Promise<PendingLifecycleTurn | null> {
  const abs = path.resolve(workspaceDir, "brain/_state/lifecycle/main-lifecycle-state.json");
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    const latestEvent =
      parsed.latestEvent && typeof parsed.latestEvent === "object"
        ? (parsed.latestEvent as Record<string, unknown>)
        : {};
    const eventType = typeof latestEvent.eventType === "string" ? latestEvent.eventType.trim() : "";
    const eventSessionKey = typeof latestEvent.sessionKey === "string" ? latestEvent.sessionKey.trim() : "";
    const turnId = typeof latestEvent.turnId === "string" ? latestEvent.turnId.trim() : "";
    const createdAt = typeof latestEvent.createdAt === "string" ? latestEvent.createdAt.trim() : "";
    if (eventType !== "main_turn_started" || !turnId || eventSessionKey !== sessionKey) {
      return null;
    }
    const createdAtMs = createdAt ? Date.parse(createdAt) : Number.NaN;
    if (!Number.isFinite(createdAtMs)) {
      return null;
    }
    const notBeforeMs = options.notBeforeIso ? Date.parse(options.notBeforeIso) : Number.NaN;
    if (Number.isFinite(notBeforeMs) && createdAtMs + 5_000 < notBeforeMs) {
      return null;
    }
    const maxAgeMs = Math.max(1_000, Number(options.maxAgeMs || PENDING_LIFECYCLE_TURN_BACKFILL_MAX_AGE_MS));
    if (Date.now() - createdAtMs > maxAgeMs) {
      return null;
    }
    return {
      turnId,
      sessionKey: eventSessionKey,
      createdAt,
      authorityClass: typeof latestEvent.authorityClass === "string" ? latestEvent.authorityClass.trim() : "",
      verificationState: typeof latestEvent.verificationState === "string" ? latestEvent.verificationState.trim() : "",
    };
  } catch {
    return null;
  }
}

async function rotateMainTransportSession(
  workspaceDir: string,
  agentId: string,
  sessionKey: string,
  evidence: MainTransportEvidence,
  archiveReason = "",
): Promise<TurnEndCallMetadata> {
  const store = await loadSessionStore(workspaceDir, agentId);
  const entry = store[sessionKey];
  const record = entry && typeof entry === "object" ? { ...(entry as Record<string, unknown>) } : {};
  const previousSessionId = typeof record.sessionId === "string" ? record.sessionId.trim() : "";
  const previousSessionFile = typeof record.sessionFile === "string" ? record.sessionFile.trim() : "";
  const nextSessionId = randomUUID();
  const sessionsDir = previousSessionFile ? path.dirname(previousSessionFile) : path.join(resolveOpenClawStateDirFromEnv(), "agents", agentId, "sessions");
  const nextSessionFile = path.join(sessionsDir, `${nextSessionId}.jsonl`);
  await fs.mkdir(sessionsDir, { recursive: true });
  await fs.writeFile(nextSessionFile, "", { encoding: "utf8", flag: "a" });
  const nextRecord = {
    ...record,
    sessionId: nextSessionId,
    sessionFile: nextSessionFile,
    updatedAt: Date.now(),
    abortedLastRun: false,
    compactionCount: Math.max(0, Number(record.compactionCount || 0)) + 1,
  };
  store[sessionKey] = nextRecord;
  await writeSessionStore(workspaceDir, agentId, store);
  return {
    transportSessionId: nextSessionId,
    transportSessionAction: "rotate_retry",
    preRotationTransportSessionId: previousSessionId,
    postRotationTransportSessionId: nextSessionId,
    preRotationObservedInputTokens: Number(evidence.lastObservedInputTokens || 0) || 0,
    preRotationObservedCacheRead: Number(evidence.lastObservedCacheRead || 0) || 0,
    postRotationObservedInputTokens: 0,
    postRotationObservedCacheRead: 0,
    rotationRetryPerformed: true,
    sessionFileRowCount: 0,
    sessionFileByteSize: 0,
    archivedSessionFile: previousSessionFile || undefined,
    archivedSessionRowCount: Number(evidence.sessionFileRowCount || 0) || 0,
    archivedSessionByteSize: Number(evidence.sessionFileByteSize || 0) || 0,
    archiveReason: archiveReason || "transport_session_rotate_retry",
  };
}

type MeAnnaRouteFrame = {
  primary_family: string;
  modifier_families: string[];
  requested_mode: string;
  change_target: string;
  confidence: number;
  context_slices: string[];
  heavy_mutation_unlocked: boolean;
  invocation_class: string;
  reasoning?: string;
  suppressed_triggers?: string[];
};

type MeAnnaRouteTurnResult = {
  status: string;
  reason?: string;
  createdAt?: string;
  promptHash?: string;
  sessionKey?: string;
  agentId?: string;
  role?: string;
  routeFrame?: MeAnnaRouteFrame;
  turnMode?: ExecutiveTurnMode | string;
  subsystems?: ExecutiveSubsystem[];
  backvoiceRequirement?: { required?: boolean; reason?: string };
  contextSliceIds?: string[];
  rolloutMode?: "shadow" | "cutover" | string;
  legacyComparison?: {
    available?: boolean;
    source?: string;
    legacyTurnMode?: string;
    legacyBackvoiceRequired?: boolean;
    legacySubsystems?: string[];
    routeTurnMode?: string;
    routeBackvoiceRequired?: boolean;
    routeSubsystems?: string[];
    matched?: boolean;
    mismatches?: string[];
  };
  latencyMs?: number;
};

type BackvoiceRunRecord = {
  provider: string;
  status: string;
  schemaValid?: boolean;
  decision?: string;
  summary?: string;
  nextAction?: string;
  latencyMs?: number;
};

type BackvoiceEvalRecord = {
  winner: string;
  promotionState?: string;
  reasons?: string[];
};

type ExecutiveBackvoiceState = {
  required: boolean;
  status: ExecutiveBackvoiceStatus;
  reason?: string;
  source?: string;
  consultedAt?: string;
  decision?: ExecutiveBackvoiceDecision;
  lastFocusHash?: string;
  evidence?: string[];
};

type ExecutiveSessionState = {
  sessionKey: string;
  agentId?: string;
  role: ExecutiveRole;
  turnMode: ExecutiveTurnMode;
  updatedAt: string;
  lastSeenAt: string;
  runCount: number;
  operatorIntentPreview?: string;
  focusPreview?: string;
  focusHash?: string;
  activeSubsystems: ExecutiveSubsystem[];
  lastAssistantPreview?: string;
  lastPromptHash?: string;
  lastOutcome?: "success" | "failure";
  lastToolNames?: string[];
  carryForward?: string[];
  backvoice: ExecutiveBackvoiceState;
};

type ExecutiveStateV1 = {
  version: 1;
  updatedAt: string;
  latestSessionKey?: string;
  latestFocusPreview?: string;
  sessions: Record<string, ExecutiveSessionState>;
};

type ExecutiveTurnPlan = {
  sessionKey: string;
  agentId?: string;
  role: ExecutiveRole;
  turnMode: ExecutiveTurnMode;
  operatorIntentPreview: string;
  focusPreview: string;
  focusHash: string;
  activeSubsystems: ExecutiveSubsystem[];
  carryForward: string[];
  backvoice: ExecutiveBackvoiceState;
};

type GatewayStartupContinuityContext = {
  text: string;
  lineCount: number;
  turnCount: number;
  sessionFile?: string;
};

type GatewayStartupTranscriptTurn = {
  role: "user" | "assistant";
  at: string;
  text: string;
};

type GatewayStartupContinuitySnapshot = {
  builtAt: string;
  bootAt: string;
  localTimezone: string;
  sessionFile?: string;
  turns: GatewayStartupTranscriptTurn[];
  diagnostics: string;
  diagnosticsEvidence?: string;
  nearestTurnAt?: string;
  nearestTurnDeltaSec?: number;
};

type SignatureThresholds = {
  suggestAfter: number;
  preflightAfter: number;
  enforceAfter: number;
};

// If empty, auto-recall runs for all providers unless the user configures an allowlist.
const DEFAULT_ALLOWED_PROVIDERS: string[] = [];
const DEFAULT_MIN_SCORE = 0.35;
const DEFAULT_MAX_RESULTS = 24;
const DEFAULT_MAX_CHARS = 2500;
const DEFAULT_PROMOTE_AFTER_HITS = 2;
const DEFAULT_GC_INTERVAL_MINUTES = 30;
const DEFAULT_SCRATCH_TTL_DAYS = 14;

const DEFAULT_AUTOCAPTURE_ENABLED = true;
const DEFAULT_AUTOCAPTURE_MAX_PER_RUN = 1;
const DEFAULT_AUTOCAPTURE_TTL_DAYS = 14;
const DEFAULT_AUTOCAPTURE_MAX_PROMPT_CHARS = 900;
const DEFAULT_BLOCK_GATEWAY_LIFECYCLE_UNLESS_EXPLICIT = true;
const GATEWAY_LIFECYCLE_APPROVAL_TTL_MS = 10 * 60_000;

const DEFAULT_RUNLOG_ENABLED = true;
const DEFAULT_RUNLOG_ROTATE_BYTES = 2_000_000;
const DEFAULT_EXECUTIVE_BACKVOICE_TTL_HOURS = 6;
const DEFAULT_EXECUTIVE_SESSION_MAX = 120;
const DEFAULT_EXECUTIVE_CARRY_FORWARD_MAX = 3;
const DEFAULT_ME_ANNA_CTL_TIMEOUT_MS = 180_000;
const DEFAULT_ME_ANNA_CTL_TURN_START_TIMEOUT_MS = 900_000;

const DEFAULT_ERROR_LEARNING_ENABLED = true;
const DEFAULT_ERROR_SUGGEST_AFTER = 1;
const DEFAULT_ERROR_PREFLIGHT_AFTER = 2;
const DEFAULT_ERROR_ENFORCE_AFTER = 4;
const DEFAULT_ERROR_STATE_MAX_ENTRIES = 240;
const DEFAULT_ERROR_POLICY_CONTEXT_MAX = 4;
const DEFAULT_INGESTION_ENABLED = true;
const DEFAULT_INGESTION_MAP_MAX_PER_RUN = 120;
const DEFAULT_INGESTION_REDUCE_MAX_PER_RUN = 80;
const DEFAULT_INGESTION_PROMOTION_MAX_PER_RUN = 2;
const DEFAULT_INGESTION_BACKLOG_MAX = 400;
const DEFAULT_INGESTION_PROMOTION_CONFIDENCE_MIN = 0.78;
const DEFAULT_AUTOTUNE_ENABLED = true;
const DEFAULT_AUTOTUNE_WINDOW_RUNS = 24;
const DEFAULT_AUTOTUNE_MIN_EVIDENCE = 12;
const DEFAULT_AUTOTUNE_STEP = 1;
const DEFAULT_AUTOTUNE_CANARY_PERCENT = 20;
const DEFAULT_AUTOTUNE_SHADOW_TO_CANARY_RUNS = 16;
const DEFAULT_AUTOTUNE_CANARY_TO_ACTIVE_RUNS = 16;
const DEFAULT_AUTOTUNE_ROLLBACK_ERROR_RATE_DELTA = 0.75;
const DEFAULT_AUTOTUNE_ROLLBACK_UNMATCHED_RATE_DELTA = 0.12;
const DEFAULT_AUTOTUNE_ROLLBACK_FLAP_RATE_DELTA = 0.2;
const DEFAULT_AUTOTUNE_ROLLBACK_CREDIT_DELTA = 0.55;
const DEFAULT_AUTOTUNE_ROLLBACK_COOLDOWN_MINUTES = 120;
const DEFAULT_AUTOTUNE_MIN_CONFIDENCE = 0.62;
const AUTOTUNE_CREDIT_CONTRACT_VERSION = 1;
const DEFAULT_AUTOTUNE_CREDIT_SUCCESS_WEIGHT = 1;
const DEFAULT_AUTOTUNE_CREDIT_FAILURE_WEIGHT = 1.2;
const DEFAULT_AUTOTUNE_CREDIT_BLOCKED_WEIGHT = 0.55;
const DEFAULT_AUTOTUNE_CREDIT_UNMATCHED_PENALTY = 0.65;
const DEFAULT_AUTOTUNE_CREDIT_FLAP_PENALTY_WEIGHT = 0.9;
const DEFAULT_AUTOTUNE_CREDIT_TRANSITION_PENALTY_WEIGHT = 0.35;
const DEFAULT_AUTOTUNE_CREDIT_INHIBITORY_BIAS = 0;
const POLICY_TUNER_HISTORY_MAX = 320;
const POLICY_TUNER_SIGNATURE_TRACK_MAX = 400;
const POLICY_TUNER_NEGATIVE_TTL_DAYS = 30;
const TOKEN_SAVINGS_PER_PREVENTED_REPEAT = 260;
const DEFAULT_HEBBIAN_ENABLED = true;
const DEFAULT_HEBBIAN_WINDOW = 6;
const DEFAULT_HEBBIAN_HOPS = 2;
const DEFAULT_HEBBIAN_MAX_NODES = 24;
const DEFAULT_HEBBIAN_NODE_MAX = 4000;
const DEFAULT_HEBBIAN_DECAY_HALFLIFE_DAYS = 21;
const DEFAULT_HEBBIAN_BOOST = 0.18;
const DEFAULT_STRUCTURAL_ENABLED = true;
const DEFAULT_STRUCTURAL_USE_TREE_SITTER = true;
const DEFAULT_STRUCTURAL_HOPS = 2;
const DEFAULT_STRUCTURAL_MAX_NODES = 24;
const DEFAULT_STRUCTURAL_UPDATE_MAX_FILES = 28;
const DEFAULT_STRUCTURAL_NODE_MAX = 5000;
const DEFAULT_STRUCTURAL_DECAY_HALFLIFE_DAYS = 30;
const DEFAULT_STRUCTURAL_SHORT_DECAY_HALFLIFE_DAYS = 5;
const DEFAULT_STRUCTURAL_LONG_DECAY_HALFLIFE_DAYS = 60;
const DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT = 0.7;
const DEFAULT_STRUCTURAL_HUB_GAMMA = 0.55;
const DEFAULT_STRUCTURAL_HUB_PENALTY_MIN = 0.2;
const DEFAULT_STRUCTURAL_HUB_DOMINANCE_DEGREE_THRESHOLD = 12;
const DEFAULT_STRUCTURAL_BOOST = 0.14;
const DEFAULT_CONTINUITY_ENABLED = true;
const DEFAULT_CONTINUITY_WINDOW_RUNS = 10;
const DEFAULT_CONTINUITY_PATH_MAX = 20;
const DEFAULT_CONTINUITY_SIGNATURE_MAX = 8;
const DEFAULT_CONTINUITY_INJECT_MAX_LINES = 7;
const DEFAULT_CONTINUITY_FRESH_HALFLIFE_DAYS = 7;
const DEFAULT_CONTINUITY_EPISODE_MAX = 8;
const DEFAULT_CONTINUITY_TRANSITION_MAX = 8;
const DEFAULT_CONTINUITY_SESSION_TTL_DAYS = 45;
const DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED = true;
const DEFAULT_GATEWAY_STARTUP_CONTINUITY_TURNS = 10;
const DEFAULT_GATEWAY_STARTUP_CONTINUITY_MAX_LINES = 8;
const DEFAULT_GATEWAY_STARTUP_TIMEZONE = "Europe/Bucharest";
const DEFAULT_GATEWAY_LOG_DIR = "C:/tmp/openclaw";
const GATEWAY_STARTUP_DIAGNOSTIC_LOOKBACK_MS = 45 * 60_000;
const TOOL_RESULT_FINGERPRINT_DEDUPE_WINDOW_MS = 2_500;
const TOOL_RESULT_FINGERPRINT_CACHE_MAX = 500;
const DEFAULT_TOOL_RESULT_QUARANTINE_ENABLED = true;
const DEFAULT_TOOL_RESULT_QUARANTINE_MAX_CHARS = 12_000;
const DEFAULT_TOOL_RESULT_QUARANTINE_PREVIEW_CHARS = 480;
const TOOL_RESULT_QUARANTINE_DIR_REL = "brain/_state/tool-results";

const ERROR_SIGNATURES_REL = "brain/_state/error-signatures.json";
const ERROR_EVENTS_REL = "brain/_state/error-events.jsonl";
const ERROR_POLICY_TRANSITIONS_REL = "brain/_state/error-policy-transitions.jsonl";
const INGEST_CURSORS_REL = "brain/_state/ingest-cursors.json";
const EPISODES_MAP_REL = "brain/_state/episodes-map.jsonl";
const EPISODES_REDUCE_REL = "brain/_state/episodes-reduce.jsonl";
const LESSON_FINGERPRINTS_REL = "brain/_state/lesson-fingerprints.json";
const POLICY_TUNER_REL = "brain/_state/policy-tuner.json";
const POLICY_TUNER_JOURNAL_REL = "brain/_state/policy-tuner-journal.jsonl";
const HEBBIAN_GRAPH_REL = "brain/_state/hebbian-graph.json";
const STRUCTURAL_GRAPH_REL = "brain/_state/structural-graph.json";
const SESSION_CONTINUITY_REL = "brain/_state/session-continuity.json";
const EXECUTIVE_STATE_REL = "brain/_state/executive-state.json";
const EXECUTIVE_LATEST_MD_REL = "brain/_state/executive-latest.md";
const ME_ANNA_CTL_REL = "brain/tools/me_anna_ctl.py";
const SQLITE_SHADOW_DB_REL = "brain/_state/brain.db";
const SQLITE_SHADOW_PARITY_REL = "brain/_state/sqlite-shadow-parity.json";
const SQLITE_SHADOW_TIMEOUT_MS = 6_000;
const DEFAULT_SQLITE_READ_CANARY_ENABLED = true;
const DEFAULT_SQLITE_READ_CANARY_PERCENT = 100;
const DEFAULT_SQLITE_READ_FALLBACK_ON_ZERO = true;
const DEFAULT_SQLITE_READ_FALLBACK_MIN_OVERLAP = 0.8;
const DEFAULT_SQLITE_READ_FALLBACK_MAX_RANK_DRIFT = 2;
const DEFAULT_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL = 0;
const DEFAULT_CONTINUITY_SQLITE_READ_CANARY_ENABLED = false;
const DEFAULT_CONTINUITY_SQLITE_READ_CANARY_PERCENT = 0;
const DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_ON_ZERO = true;
const DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP = 1;
const DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT = 0;
const DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL = 0;
const SDK_RUNTIME_CONFIG_REL = "brain/config/me_anna_sdk_runtime.json";
const SDK_RUNTIME_STATE_REL = "brain/_state/lifecycle/sdk-runtime-state.json";
const SDK_RUNTIME_EVENTS_REL = "brain/_state/lifecycle/sdk-runtime-events.jsonl";
const DEFAULT_ORDINARY_MAIN_SESSION_MAX_ROWS = 250;
const DEFAULT_ORDINARY_MAIN_SESSION_MAX_BYTES = 1_048_576;
const DEFAULT_ORDINARY_MAIN_PROVIDER_INPUT_CEILING = 96_000;
const DEFAULT_ORDINARY_MAIN_PROVIDER_CACHE_READ_CEILING = 128_000;
const DEFAULT_ORDINARY_MAIN_RETRY_AFTER_ROTATE = 1;
const DEFAULT_ORDINARY_MAIN_RECALL_MAX_ITEMS = 4;
const DEFAULT_ORDINARY_MAIN_RECALL_MAX_CHARS = 800;
const DEFAULT_ORDINARY_MAIN_CONTINUITY_MAX_LINES = 4;
const DEFAULT_ORDINARY_MAIN_INCLUDE_STARTUP_CONTINUITY = false;
const DEFAULT_ORDINARY_MAIN_INCLUDE_POLICY_CONTEXT = false;
const DEFAULT_SQLITE_STATE_AUTHORITY: SqliteStateAuthorityMode = "json";
const DEFAULT_SQLITE_STATE_MIRROR_JSON_WRITES = true;
const DEFAULT_SQLITE_STATE_READ_FALLBACK_TO_JSON = true;
const DEFAULT_SQLITE_STATE_WRITE_FALLBACK_TO_JSON_ON_ERROR = true;
const DEFAULT_TELEGRAM_MIRROR_ENABLED = false;
const DEFAULT_TELEGRAM_MIRROR_DEDUPE_SECONDS = 30;
const TELEGRAM_MIRROR_MAX_CONTENT_CHARS = 3800;
const MAX_SIGNATURE_SAMPLE_CHARS = 280;

const STRUCTURAL_CODE_EXTS = new Set([
  ".ts",
  ".tsx",
  ".js",
  ".jsx",
  ".mjs",
  ".cjs",
  ".py",
  ".go",
  ".rs",
  ".java",
  ".kt",
  ".swift",
  ".c",
  ".cc",
  ".cpp",
  ".h",
  ".hpp",
  ".cs",
  ".php",
  ".rb",
  ".scala",
  ".lua",
  ".sh",
  ".ps1",
]);

const POLICY_MIN_HOLD_MS: Record<PolicyLevel, number> = {
  observe: 0,
  suggest: 5 * 60_000,
  preflight: 15 * 60_000,
  enforce: 30 * 60_000,
};

const POLICY_TRANSITION_COOLDOWN_MS: Record<PolicyLevel, number> = {
  observe: 2 * 60_000,
  suggest: 5 * 60_000,
  preflight: 10 * 60_000,
  enforce: 20 * 60_000,
};

const POLICY_DEMOTE_SUCCESS_AFTER: Record<Exclude<PolicyLevel, "observe">, number> = {
  suggest: 2,
  preflight: 2,
  enforce: 3,
};

const pendingScratchAccessBySession = new Map<string, Set<string>>();
const pendingScratchWritesBySession = new Map<string, Set<string>>();
const pendingSignatureEventsBySession = new Map<string, SignatureEvent[]>();
const pendingPolicyTransitionsBySession = new Map<string, PolicyTransition[]>();
const pendingToolIntentsBySession = new Map<string, ToolCallIntent[]>();
const processedToolResultCallIdsBySession = new Map<string, Set<string>>();
const processedToolResultFingerprintsBySession = new Map<string, Map<string, number>>();
const toolResultCaptureStatsBySession = new Map<string, ToolResultCaptureStats>();
const explicitRememberBySession = new Map<string, boolean>();
const lastPromptBySession = new Map<string, string>();
const pendingGatewayLifecycleApprovalBySession = new Map<string, number>();
const activePolicyBySession = new Map<string, Record<string, SignatureEntry>>();
const policyThresholdsBySession = new Map<string, SignatureThresholds>();
const policyTuneContextBySession = new Map<string, SessionPolicyTuneContext>();
const pendingPathAccessBySession = new Map<string, Array<{ path: string; atMs: number; source: string }>>();
const continuityCanonicalBySession = new Map<string, string>();
const gatewayBootAtIso = nowIso();
const gatewayStartupContinuityBySession = new Map<string, GatewayStartupContinuitySnapshot | null>();
const telegramMirrorRecentByKey = new Map<string, number>();
const telegramMirrorInFlight = new Set<string>();
const executiveTurnPlanBySession = new Map<string, ExecutiveTurnPlan>();
const meAnnaTurnBySession = new Map<string, MeAnnaTurnStartResult>();
const blockedToolEventsBySession = new Map<string, BlockedToolEvent[]>();
const pendingTransportMetaBySession = new Map<string, TurnEndCallMetadata>();
const EXACT_CONTROLLER_REPLY_CLAMP_TTL_MS = 10 * 60 * 1000;
const FINAL_VISIBLE_CONTRACT_DELIVERY_TTL_MS = 2 * 60 * 1000;
const PENDING_LIFECYCLE_TURN_BACKFILL_MAX_AGE_MS = 2 * 60 * 1000;
const exactControllerReplyClampBySession = new Map<string, { turnId: string; content: string; createdAtMs: number }>();
const finalVisibleContractDeliveryBySession = new Map<string, { turnId: string; content: string; createdAtMs: number }>();
const recallQueryClassBySession = new Map<string, string>();
const historyRecallFallbackAllowedBySession = new Map<string, boolean>();
const explicitForensicsRequestedBySession = new Map<string, boolean>();
const pendingDurableSemanticAnswerBySession = new Map<
  string,
  { turnId: string; prompt: string; answer: string; capturedAt: string }
>();
const gatewayTurnTelemetryBySession = new Map<string, GatewayTurnTelemetry>();
const pendingTelegramSendByChatId = new Map<
  string,
  { sessionKey: string; turnId: string; exactControllerReplyOnly?: string }
>();
const telegramDirectReplayByKey = new Map<
  string,
  { sessionKey: string; sourceMessageId: string; turnId: string; seenAtMs: number; completed: boolean }
>();
const telegramDirectLaneFlagsBySession = new Map<
  string,
  { duplicateReplayDetectedAtMs?: number; contaminatedReentryBlockedAtMs?: number }
>();

const BODY_EXECUTION_CONTEXT = "body_v1";

// Paths that changed outside the index reconciler (promotion, GC, etc.).
// Applied on the next agent start.
const pendingIndexDirtyGlobal = new Set<string>();

const runLogDraftBySession = new Map<string, RunLogDraft>();
const sqliteShadowSchemaReadyByDb = new Set<string>();
const sqliteShadowParityByWorkspace = new Map<string, SqliteShadowParityStateV1>();
const COMMAND_AVAILABILITY_CACHE_TTL_MS = 5 * 60_000;
const TELEGRAM_DIRECT_DUPLICATE_MAX_AGE_MS = 30 * 60_000;
const commandAvailabilityCache = new Map<string, { available: boolean; checkedAtMs: number }>();
const treeSitterRuntimeCache: {
  checked: boolean;
  parserCtor?: any;
  languages: Map<string, any>;
} = {
  checked: false,
  parserCtor: undefined,
  languages: new Map<string, any>(),
};

function normalizeRelPath(value: unknown): string {
  const raw = typeof value === "string" ? value.trim() : "";
  return raw.replaceAll("\\", "/");
}

function normalizeSessionKey(value: unknown): string {
  const raw = typeof value === "string" ? value.trim() : "";
  return raw || "__no_session__";
}

function isSyntheticContinuitySessionKey(value: unknown): boolean {
  const key = normalizeSessionKey(value);
  return !key || key === "__no_session__" || key.startsWith("anon:");
}

function isSdkHiddenSyntheticMainPrompt(prompt: string): boolean {
  const text = typeof prompt === "string" ? prompt.trim() : "";
  if (!text) {
    return false;
  }
  return text.includes("[SDK-1 hidden synthetic") || text.includes("SDK-1 isolated explicit-session probe.");
}

function isMeAnnaExternalReferenceHelperProcess(): boolean {
  const env =
    ((globalThis as unknown as { process?: { env?: Record<string, string | undefined> } }).process?.env ?? {}) as Record<
      string,
      string | undefined
    >;
  return env.ME_ANNA_EXTERNAL_REFERENCE_HELPER === "1" || env.ME_ANNA_SUPPRESS_CONTROLLER_HOOKS === "external_reference";
}

function buildSdkHiddenSyntheticControllerSessionKey(): string {
  const entropy = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
  return `anon:sdk-gateway-main:${entropy}`;
}

function isBodySessionKey(value: unknown): boolean {
  const key = normalizeSessionKey(value).toLowerCase();
  if (!key || key === "__no_session__") {
    return false;
  }
  return key.startsWith("bodyv1-") || key.startsWith("body-v1-");
}

function isBodyContextPrompt(prompt: string): boolean {
  const p = prompt.toLowerCase();
  if (!p) {
    return false;
  }
  if (!/\b(body|internal voice|soak|future plans)\b/.test(p)) {
    return false;
  }
  return /\b(status|state|future plans|queue|scheduler|body_v1|body v1|internal voice|soak)\b/.test(p);
}

function isBodyContinuityEntry(entry: SessionContinuityEntry | null | undefined): boolean {
  if (!entry || typeof entry !== "object") {
    return false;
  }
  if (isBodySessionKey(entry.canonicalSessionKey)) {
    return true;
  }
  const executionContext =
    typeof entry.executionContext === "string" ? entry.executionContext.trim().toLowerCase() : "";
  return executionContext === BODY_EXECUTION_CONTEXT;
}

function canonicalizeSessionKey(sessionKey: string, _provider: string) {
  const normalized = normalizeSessionKey(sessionKey);
  if (!isSyntheticContinuitySessionKey(normalized)) {
    return normalized;
  }
  return "";
}

function resolveSqliteStateAuthorityMode(rawCfg: BrainAutoRecallConfig): SqliteStateAuthorityMode {
  const raw = typeof rawCfg.sqliteStateAuthority === "string" ? rawCfg.sqliteStateAuthority.trim().toLowerCase() : "";
  return raw === "sqlite" ? "sqlite" : DEFAULT_SQLITE_STATE_AUTHORITY;
}

function resolveSqliteStateMirrorJsonWrites(rawCfg: BrainAutoRecallConfig) {
  return typeof rawCfg.sqliteStateMirrorJsonWrites === "boolean"
    ? rawCfg.sqliteStateMirrorJsonWrites
    : DEFAULT_SQLITE_STATE_MIRROR_JSON_WRITES;
}

function resolveSqliteStateReadFallbackToJson(rawCfg: BrainAutoRecallConfig) {
  return typeof rawCfg.sqliteStateReadFallbackToJson === "boolean"
    ? rawCfg.sqliteStateReadFallbackToJson
    : DEFAULT_SQLITE_STATE_READ_FALLBACK_TO_JSON;
}

function resolveSqliteStateWriteFallbackToJsonOnError(rawCfg: BrainAutoRecallConfig) {
  return typeof rawCfg.sqliteStateWriteFallbackToJsonOnError === "boolean"
    ? rawCfg.sqliteStateWriteFallbackToJsonOnError
    : DEFAULT_SQLITE_STATE_WRITE_FALLBACK_TO_JSON_ON_ERROR;
}

function resolveTelegramMirrorEnabled(rawCfg: BrainAutoRecallConfig) {
  return typeof rawCfg.telegramMirrorEnabled === "boolean"
    ? rawCfg.telegramMirrorEnabled
    : DEFAULT_TELEGRAM_MIRROR_ENABLED;
}

function resolveTelegramMirrorTo(rawCfg: BrainAutoRecallConfig) {
  return typeof rawCfg.telegramMirrorTo === "string" ? rawCfg.telegramMirrorTo.trim() : "";
}

function resolveTelegramMirrorAccountId(rawCfg: BrainAutoRecallConfig) {
  const accountId = typeof rawCfg.telegramMirrorAccountId === "string" ? rawCfg.telegramMirrorAccountId.trim() : "";
  return accountId || undefined;
}

function resolveTelegramMirrorDedupeMs(rawCfg: BrainAutoRecallConfig) {
  const seconds = clampInt(
    rawCfg.telegramMirrorDedupeSeconds,
    1,
    600,
    DEFAULT_TELEGRAM_MIRROR_DEDUPE_SECONDS,
  );
  return seconds * 1000;
}

function compactUniqueTail(values: string[], max: number) {
  const out: string[] = [];
  for (const value of values) {
    const v = typeof value === "string" ? value.trim() : "";
    if (!v) {
      continue;
    }
    const idx = out.indexOf(v);
    if (idx >= 0) {
      out.splice(idx, 1);
    }
    out.push(v);
    if (out.length > max) {
      out.splice(0, out.length - max);
    }
  }
  return out;
}

function normalizeContinuityPromptPreview(value: string) {
  const compact = value.replace(/\s+/g, " ").trim();
  if (!compact) {
    return "";
  }
  return compact.length <= 120 ? compact : `${compact.slice(0, 117)}...`;
}

function isContinuityAutoInjectedArtifact(text: string) {
  const t = text.trim();
  if (!t) {
    return false;
  }
  if (
    /\b(accessed memory|session continuity|gateway startup continuity|operational policies)\s*\(auto\)\s*:/i.test(
      t,
    )
  ) {
    return true;
  }
  if (
    /^-?\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes|gateway restart status|restart diagnostics|timestamp note|transcript source|latest \d+ transcript turns|nearest turn to boot):/i.test(
      t,
    )
  ) {
    return true;
  }
  if (
    /^system:\s*\[[^\]]+\]\s*(exec completed|exec failed|reasoning\s+(?:on|off))/i.test(t) ||
    /^\[tool_result_quarantined\]/i.test(t) ||
    /^command still running \(/i.test(t) ||
    /^process exited with code\s+\d+/i.test(t)
  ) {
    return true;
  }
  return false;
}

function isUsableContinuityPromptPreview(value: string) {
  const v = normalizeContinuityPromptPreview(value);
  if (!v) {
    return false;
  }
  if (isContinuityAutoInjectedArtifact(v)) {
    return false;
  }
  return true;
}

function extractTextFromUnknown(value: unknown, depth = 0): string {
  if (depth > 4 || value == null) {
    return "";
  }
  if (typeof value === "string") {
    return value;
  }
  if (Array.isArray(value)) {
    return value
      .map((entry) => extractTextFromUnknown(entry, depth + 1))
      .filter((entry) => entry.trim().length > 0)
      .join(" ");
  }
  if (typeof value !== "object") {
    return "";
  }

  const obj = value as Record<string, unknown>;
  const chunks: string[] = [];
  const keys = ["text", "content", "prompt", "input", "value", "message", "parts", "items", "messages"];

  for (const key of keys) {
    const text = extractTextFromUnknown(obj[key], depth + 1);
    if (text.trim()) {
      chunks.push(text);
    }
  }

  return chunks.join(" ");
}

function stripReplyScaffoldingFromText(text: string) {
  if (!text.trim()) {
    return "";
  }
  let current = text;
  const pattern =
    /^(?:\s*\[\[\s*(?:reply_to_current|reply_to_parent|reply_to_last_message|reply_to\s*:\s*[^\]]+)\s*\]\]\s*)+/i;
  while (pattern.test(current)) {
    const updated = current.replace(pattern, "").trimStart();
    if (updated === current) {
      break;
    }
    current = updated;
  }
  return current.trim();
}

function extractTranscriptTailPrompt(messages: unknown[] | undefined) {
  if (!Array.isArray(messages) || messages.length === 0) {
    return "";
  }

  const toRole = (msg: Record<string, unknown>) => {
    const roleRaw =
      typeof msg.role === "string"
        ? msg.role
        : typeof msg.author === "string"
          ? msg.author
          : typeof msg.type === "string"
            ? msg.type
            : "";
    return roleRaw.trim().toLowerCase();
  };

  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const msg = messages[i];
    if (!msg || typeof msg !== "object") {
      continue;
    }
    const msgObj = msg as Record<string, unknown>;
    const role = toRole(msgObj);
    if (role !== "user" && role !== "human") {
      continue;
    }
    const candidate = extractTextFromUnknown(msgObj);
    if (candidate.trim()) {
      return candidate;
    }
  }

  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const candidate = extractTextFromUnknown(messages[i]);
    if (candidate.trim()) {
      return candidate;
    }
  }

  return "";
}

function resolveContinuityPromptPreviewForCapture(prompt: string, messages?: unknown[]) {
  const primary = normalizeContinuityPromptPreview(previewPromptForLog(prompt));
  if (isUsableContinuityPromptPreview(primary)) {
    return primary;
  }

  const tailPrompt = extractTranscriptTailPrompt(messages);
  const fallback = normalizeContinuityPromptPreview(previewPromptForLog(tailPrompt));
  if (isUsableContinuityPromptPreview(fallback)) {
    return fallback;
  }

  return "";
}

function sanitizeContinuityValue(value: unknown, maxChars: number) {
  const raw = typeof value === "string" ? value : "";
  if (!raw.trim()) {
    return "";
  }
  const stripped = stripReplyScaffoldingFromText(stripAutoInjectedContextFromPrompt(raw));
  const text = stripped.replace(/\s+/g, " ").trim();
  if (!text) {
    return "";
  }
  if (isContinuityAutoInjectedArtifact(text)) {
    return "";
  }
  return text.length <= maxChars ? text : `${text.slice(0, Math.max(1, maxChars - 3))}...`;
}

function continuityScore(item: ContinuityStatItem, nowMs: number, halfLifeMs: number) {
  const lastMs = Date.parse(item.lastSeenAt);
  const ageMs = Number.isFinite(lastMs) ? Math.max(0, nowMs - lastMs) : 0;
  const recency = halfLifeMultiplier(ageMs, halfLifeMs);
  const freq = Math.log2(2 + Math.max(0, item.count));
  return recency * freq;
}

function normalizeContinuityStats(
  stats: ContinuityStatItem[] | undefined,
  fallbackValues: string[],
  fallbackAt: string,
  max: number,
  maxChars: number,
) {
  const out = new Map<string, ContinuityStatItem>();

  const safeMax = Math.max(1, max);
  for (const raw of Array.isArray(stats) ? stats : []) {
    if (!raw || typeof raw !== "object") {
      continue;
    }
    const value = sanitizeContinuityValue((raw as any).value, maxChars);
    if (!value) {
      continue;
    }
    const count = clampInt((raw as any).count, 1, 100_000, 1);
    const lastSeenAt =
      typeof (raw as any).lastSeenAt === "string" && (raw as any).lastSeenAt.trim() ? (raw as any).lastSeenAt : fallbackAt;
    const existing = out.get(value);
    if (!existing) {
      out.set(value, { value, count, lastSeenAt });
      continue;
    }
    const existingMs = Date.parse(existing.lastSeenAt);
    const nextMs = Date.parse(lastSeenAt);
    out.set(value, {
      value,
      count: Math.max(existing.count, count),
      lastSeenAt: Number.isFinite(nextMs) && (!Number.isFinite(existingMs) || nextMs > existingMs) ? lastSeenAt : existing.lastSeenAt,
    });
  }

  for (const raw of fallbackValues) {
    const value = sanitizeContinuityValue(raw, maxChars);
    if (!value || out.has(value)) {
      continue;
    }
    out.set(value, { value, count: 1, lastSeenAt: fallbackAt });
  }

  return Array.from(out.values())
    .sort((a, b) => {
      const am = Date.parse(a.lastSeenAt);
      const bm = Date.parse(b.lastSeenAt);
      if (Number.isFinite(am) && Number.isFinite(bm) && bm !== am) {
        return bm - am;
      }
      if (b.count !== a.count) {
        return b.count - a.count;
      }
      return a.value.localeCompare(b.value);
    })
    .slice(0, safeMax);
}

function sanitizeSessionContinuityEntry(
  sessionKey: string,
  entry: SessionContinuityEntry | null | undefined,
  limits: {
    windowRuns: number;
    pathMax: number;
    signatureMax: number;
    episodeMax: number;
    transitionMax: number;
  },
): SessionContinuityEntry | null {
  if (!entry || typeof entry !== "object") {
    return null;
  }

  const canonicalSessionKey = normalizeSessionKey(entry.canonicalSessionKey || sessionKey);
  if (isSyntheticContinuitySessionKey(canonicalSessionKey)) {
    return null;
  }

  const fallbackAt = entry.updatedAt || entry.lastSeenAt || nowIso();
  const windowRuns = Math.max(1, limits.windowRuns);
  const pathMax = Math.max(1, limits.pathMax);
  const signatureMax = Math.max(0, limits.signatureMax);
  const episodeMax = Math.max(0, limits.episodeMax);
  const transitionMax = Math.max(0, limits.transitionMax);

  const promptStats = normalizeContinuityStats(
    entry.promptStats,
    Array.isArray(entry.recentPromptPreviews) ? entry.recentPromptPreviews : [],
    fallbackAt,
    Math.max(1, windowRuns * 6),
    160,
  );
  const touchedPathStats = normalizeContinuityStats(
    entry.touchedPathStats,
    Array.isArray(entry.recentTouchedPaths) ? entry.recentTouchedPaths : [],
    fallbackAt,
    Math.max(1, pathMax * 4),
    180,
  );
  const injectedPathStats = normalizeContinuityStats(
    entry.injectedPathStats,
    Array.isArray(entry.recentInjectedPaths) ? entry.recentInjectedPaths : [],
    fallbackAt,
    Math.max(1, pathMax * 4),
    180,
  );
  const signatureStats = normalizeContinuityStats(
    entry.signatureStats,
    Array.isArray(entry.recentSignatures) ? entry.recentSignatures : [],
    fallbackAt,
    Math.max(1, Math.max(1, signatureMax) * 4),
    180,
  );

  const sanitizeList = (values: unknown, maxItems: number, maxChars: number) =>
    compactUniqueTail(
      (Array.isArray(values) ? values : [])
        .map((value) => sanitizeContinuityValue(value, maxChars))
        .filter((value) => value.length > 0),
      Math.max(0, maxItems),
    );

  const lastTuneStageRaw = typeof entry.lastTuneStage === "string" ? entry.lastTuneStage.trim() : "";
  const lastTuneVariantRaw = typeof entry.lastTuneVariant === "string" ? entry.lastTuneVariant.trim() : "";

  return {
    canonicalSessionKey,
    executionContext: typeof entry.executionContext === "string" && entry.executionContext.trim() ? entry.executionContext : undefined,
    updatedAt: typeof entry.updatedAt === "string" && entry.updatedAt.trim() ? entry.updatedAt : fallbackAt,
    lastSeenAt: typeof entry.lastSeenAt === "string" && entry.lastSeenAt.trim() ? entry.lastSeenAt : fallbackAt,
    runCount: clampInt(entry.runCount, 0, 1_000_000, 0),
    recentPromptPreviews: promptStats.map((x) => x.value).slice(0, windowRuns),
    recentTouchedPaths: touchedPathStats.map((x) => x.value).slice(0, pathMax),
    recentInjectedPaths: injectedPathStats.map((x) => x.value).slice(0, pathMax),
    recentSignatures: signatureStats.map((x) => x.value).slice(0, signatureMax),
    recentEpisodeRefs: sanitizeList(entry.recentEpisodeRefs, episodeMax, 180),
    recentTransitionRefs: sanitizeList(entry.recentTransitionRefs, transitionMax, 180),
    recentEpisodeIds: sanitizeList(entry.recentEpisodeIds, episodeMax, 180),
    recentTransitionIds: sanitizeList(entry.recentTransitionIds, transitionMax, 180),
    promptStats,
    touchedPathStats,
    injectedPathStats,
    signatureStats,
    lastTuneStage:
      lastTuneStageRaw === "shadow" || lastTuneStageRaw === "canary" || lastTuneStageRaw === "active"
        ? (lastTuneStageRaw as AutoTuneStage)
        : undefined,
    lastTuneVariant:
      lastTuneVariantRaw === "control" || lastTuneVariantRaw === "canary" || lastTuneVariantRaw === "active"
        ? (lastTuneVariantRaw as AutoTuneVariant)
        : undefined,
  };
}

function mergeContinuityStats(params: {
  prevStats: ContinuityStatItem[] | undefined;
  fallbackValues: string[];
  appendedValues: string[];
  at: string;
  max: number;
  maxChars: number;
  halfLifeDays: number;
}) {
  if (params.max <= 0) {
    return [] as ContinuityStatItem[];
  }
  const normalized = normalizeContinuityStats(params.prevStats, params.fallbackValues, params.at, params.max * 3, params.maxChars);
  const map = new Map<string, ContinuityStatItem>(normalized.map((x) => [x.value, { ...x }]));
  for (const raw of params.appendedValues) {
    const value = sanitizeContinuityValue(raw, params.maxChars);
    if (!value) {
      continue;
    }
    const existing = map.get(value);
    if (existing) {
      existing.count = clampInt(existing.count + 1, 1, 1_000_000, existing.count);
      existing.lastSeenAt = params.at;
      map.set(value, existing);
    } else {
      map.set(value, { value, count: 1, lastSeenAt: params.at });
    }
  }

  const halfLifeMs = clampInt(params.halfLifeDays, 1, 365, DEFAULT_CONTINUITY_FRESH_HALFLIFE_DAYS) * 24 * 60 * 60 * 1000;
  const nowMs = Date.parse(params.at);
  return Array.from(map.values())
    .sort((a, b) => {
      const bs = continuityScore(b, nowMs, halfLifeMs);
      const as = continuityScore(a, nowMs, halfLifeMs);
      if (bs !== as) {
        return bs - as;
      }
      return a.value.localeCompare(b.value);
    })
    .slice(0, Math.max(1, params.max));
}

function selectContinuityValues(
  stats: ContinuityStatItem[] | undefined,
  fallbackValues: string[],
  maxTake: number,
  halfLifeDays: number,
  fallbackAt: string,
  maxChars: number,
) {
  if (maxTake <= 0) {
    return [] as string[];
  }
  const normalized = normalizeContinuityStats(stats, fallbackValues, fallbackAt, Math.max(1, maxTake * 3), maxChars);
  const halfLifeMs = clampInt(halfLifeDays, 1, 365, DEFAULT_CONTINUITY_FRESH_HALFLIFE_DAYS) * 24 * 60 * 60 * 1000;
  const nowMs = Date.now();
  return normalized
    .sort((a, b) => {
      const bs = continuityScore(b, nowMs, halfLifeMs);
      const as = continuityScore(a, nowMs, halfLifeMs);
      if (bs !== as) {
        return bs - as;
      }
      return a.value.localeCompare(b.value);
    })
    .slice(0, Math.max(0, maxTake))
    .map((x) => x.value);
}

function selectRecentContinuityPrompts(
  stats: ContinuityStatItem[] | undefined,
  fallbackValues: string[],
  maxTake: number,
  fallbackAt: string,
  maxChars: number,
) {
  if (maxTake <= 0) {
    return [] as string[];
  }
  const normalized = normalizeContinuityStats(stats, fallbackValues, fallbackAt, Math.max(1, maxTake * 6), maxChars);
  return normalized
    .sort((a, b) => {
      const bm = Date.parse(b.lastSeenAt || "");
      const am = Date.parse(a.lastSeenAt || "");
      if (Number.isFinite(bm) && Number.isFinite(am) && bm !== am) {
        return bm - am;
      }
      if (b.count !== a.count) {
        return b.count - a.count;
      }
      return a.value.localeCompare(b.value);
    })
    .slice(0, Math.max(0, maxTake))
    .map((x) => x.value);
}

function continuityEpisodeRef(event: SignatureEvent) {
  const outcome = event.outcome || "unknown";
  const source = event.captureSource || "unknown";
  return sanitizeContinuityValue(`${event.signature} (${outcome}, ${source})`, 140);
}

function continuityTransitionRef(tr: PolicyTransition) {
  const from = tr.fromLevel || "observe";
  const to = tr.toLevel || "observe";
  const kind = tr.kind || "hold";
  return sanitizeContinuityValue(`${tr.signature} (${kind}: ${from}->${to})`, 140);
}

function policyTransitionStableId(tr: PolicyTransition) {
  const base = [
    tr.signature || "",
    tr.sessionKey || "",
    tr.toolName || "",
    tr.kind || "",
    tr.fromLevel || "",
    tr.toLevel || "",
    tr.at || "",
    tr.reason || "",
  ].join("|");
  return createHash("sha1").update(base).digest("hex").slice(0, 16);
}

function defaultSessionContinuityState(): SessionContinuityStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    sessions: {},
  };
}

type SqliteStateIoOptions = {
  authorityMode?: SqliteStateAuthorityMode;
  mirrorJsonWrites?: boolean;
  readFallbackToJson?: boolean;
  writeFallbackToJsonOnError?: boolean;
  logger?: { debug?: (msg: string) => void };
};

async function loadSessionContinuityState(
  workspaceDir: string,
  options?: SqliteStateIoOptions,
): Promise<SessionContinuityStateV1> {
  const authorityMode = options?.authorityMode ?? DEFAULT_SQLITE_STATE_AUTHORITY;
  const readFallbackToJson =
    typeof options?.readFallbackToJson === "boolean"
      ? options.readFallbackToJson
      : DEFAULT_SQLITE_STATE_READ_FALLBACK_TO_JSON;

  if (authorityMode === "sqlite") {
    const sqliteState = await loadSessionContinuityStateFromSqliteShadow(workspaceDir);
    if (sqliteState) {
      return sqliteState;
    }
    if (!readFallbackToJson) {
      return defaultSessionContinuityState();
    }
    options?.logger?.debug?.("[brain-autorecall] sqlite continuity authority unavailable; falling back to JSON state");
  }

  const abs = toAbsPath(workspaceDir, SESSION_CONTINUITY_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && parsed.version === 1 && typeof parsed.sessions === "object") {
      const state = parsed as SessionContinuityStateV1;
      for (const key of Object.keys(state.sessions ?? {})) {
        const entry = (state.sessions ?? {})[key];
        const canonicalKey =
          entry && typeof entry === "object" ? normalizeSessionKey((entry as SessionContinuityEntry).canonicalSessionKey || key) : key;
        if (isSyntheticContinuitySessionKey(canonicalKey)) {
          delete state.sessions[key];
        }
      }
      return state;
    }
  } catch {
    // ignore
  }
  return defaultSessionContinuityState();
}

async function writeSessionContinuityState(
  workspaceDir: string,
  state: SessionContinuityStateV1,
  options?: SqliteStateIoOptions,
) {
  const abs = toAbsPath(workspaceDir, SESSION_CONTINUITY_REL);
  const sanitizedSessions = Object.fromEntries(
    Object.entries(state.sessions ?? {}).filter(([key, rawEntry]) => {
      const canonicalKey =
        rawEntry && typeof rawEntry === "object"
          ? normalizeSessionKey((rawEntry as SessionContinuityEntry).canonicalSessionKey || key)
          : key;
      return !isSyntheticContinuitySessionKey(canonicalKey);
    }),
  ) as Record<string, SessionContinuityEntry>;
  const next = {
    ...state,
    version: 1 as const,
    updatedAt: nowIso(),
    sessions: sanitizedSessions,
  };
  const authorityMode = options?.authorityMode ?? DEFAULT_SQLITE_STATE_AUTHORITY;
  const mirrorJsonWrites =
    typeof options?.mirrorJsonWrites === "boolean"
      ? options.mirrorJsonWrites
      : DEFAULT_SQLITE_STATE_MIRROR_JSON_WRITES;
  const writeFallbackToJsonOnError =
    typeof options?.writeFallbackToJsonOnError === "boolean"
      ? options.writeFallbackToJsonOnError
      : DEFAULT_SQLITE_STATE_WRITE_FALLBACK_TO_JSON_ON_ERROR;

  if (authorityMode === "sqlite") {
    const sqliteSynced = await shadowWriteSessionContinuityToSqlite(workspaceDir, next);
    if (sqliteSynced) {
      if (mirrorJsonWrites) {
        await atomicWriteJson(abs, next);
      }
      return;
    }
    if (writeFallbackToJsonOnError) {
      options?.logger?.debug?.("[brain-autorecall] sqlite continuity authority write failed; persisting JSON fallback");
      await atomicWriteJson(abs, next);
    }
    return;
  }

  await atomicWriteJson(abs, next);
  await shadowWriteSessionContinuityToSqlite(workspaceDir, next);
}

function formatSessionContinuityContext(entry: SessionContinuityEntry, injectMaxLines: number, freshHalfLifeDays: number) {
  const fallbackAt = entry.updatedAt || entry.lastSeenAt || nowIso();
  const recentPromptPreviews = Array.isArray(entry.recentPromptPreviews) ? entry.recentPromptPreviews : [];
  const recentTouchedPaths = Array.isArray(entry.recentTouchedPaths) ? entry.recentTouchedPaths : [];
  const recentInjectedPaths = Array.isArray(entry.recentInjectedPaths) ? entry.recentInjectedPaths : [];
  const recentSignatures = Array.isArray(entry.recentSignatures) ? entry.recentSignatures : [];
  const recentTransitionRefs = Array.isArray(entry.recentTransitionRefs) ? entry.recentTransitionRefs : [];
  const recentEpisodeRefs = Array.isArray(entry.recentEpisodeRefs) ? entry.recentEpisodeRefs : [];
  const prompts = selectRecentContinuityPrompts(
    entry.promptStats,
    recentPromptPreviews,
    2,
    fallbackAt,
    160,
  );
  const touchedPaths = selectContinuityValues(
    entry.touchedPathStats,
    recentTouchedPaths,
    3,
    freshHalfLifeDays,
    fallbackAt,
    180,
  );
  const injectedPaths = selectContinuityValues(
    entry.injectedPathStats,
    recentInjectedPaths,
    3,
    freshHalfLifeDays,
    fallbackAt,
    180,
  );
  const signatures = selectContinuityValues(
    entry.signatureStats,
    recentSignatures,
    3,
    freshHalfLifeDays,
    fallbackAt,
    180,
  );

  const lines: string[] = [];
  if (prompts.length > 0) {
    lines.push(`- Recent prompts: ${prompts.join(" | ")}`);
  }
  if (touchedPaths.length > 0) {
    lines.push(`- Recent touched paths: ${touchedPaths.join(", ")}`);
  }
  if (injectedPaths.length > 0) {
    lines.push(`- Frequent recall paths: ${injectedPaths.join(", ")}`);
  }
  if (signatures.length > 0) {
    lines.push(`- Recent error signatures: ${signatures.join(", ")}`);
  }
  if (recentTransitionRefs.length > 0) {
    lines.push(`- Recent policy transitions: ${recentTransitionRefs.slice(-2).join(" | ")}`);
  }
  if (recentEpisodeRefs.length > 0) {
    lines.push(`- Recent operational episodes: ${recentEpisodeRefs.slice(-2).join(" | ")}`);
  }
  const bounded = lines.slice(0, Math.max(0, injectMaxLines));
  if (bounded.length === 0) {
    return { text: "", lineCount: 0, runCount: entry.runCount };
  }
  return {
    text: ["Session Continuity (auto):", ...bounded].join("\n"),
    lineCount: bounded.length,
    runCount: entry.runCount,
  };
}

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
  const cleanMessageIdSuffix = (value: string) => value.replace(/\s*\[message_id:[^\]]+\]\s*$/i, "").trim();
  const lines = cleaned
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
  if (lines.length === 0) {
    return "";
  }

  const looksLikeTranscript =
    lines.some((line) => /^\[telegram\s+/i.test(line)) ||
    lines.some((line) => /^[^,\n]{1,80},\s*\[\d{2}\.\d{2}\.\d{4}\s+\d{2}:\d{2}\]/.test(line)) ||
    lines.some((line) => /^(?:user|human|assistant|operator|me-anna|me_anna|therap)\s*:/i.test(line));
  if (!looksLikeTranscript) {
    const preserved = cleaned
      .split(/\r?\n/)
      .filter((line) => !/^\s*\[message_id:[^\]]+\]\s*$/i.test(line))
      .filter((line) => !isContinuityAutoInjectedArtifact(line.trim()))
      .join("\n")
      .trim();
    return cleanMessageIdSuffix(stripReplyScaffoldingFromText(preserved));
  }

  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i] ?? "";
    if (!/^\[telegram\s+/i.test(line)) {
      continue;
    }
    const sanitized = cleanMessageIdSuffix(line);
    if (sanitized) {
      return sanitized;
    }
  }

  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i] ?? "";
    if (!line || /^\[message_id:/i.test(line) || /^system:/i.test(line) || isContinuityAutoInjectedArtifact(line)) {
      continue;
    }
    const sanitized = cleanMessageIdSuffix(line);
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
  text = stripReplyScaffoldingFromText(text);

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

    out.push({ role: roleRaw as "user" | "assistant", at, text });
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

  return renderGatewayStartupContinuityContext(snapshot, Math.max(0, params.maxLines), params.timezone);
}

function normalizeWorkspaceRelPath(workspaceDir: string, candidatePath: unknown): string {
  const raw = typeof candidatePath === "string" ? candidatePath.trim() : "";
  if (!raw) {
    return "";
  }

  const wsAbs = path.resolve(workspaceDir).replaceAll("\\", "/").replace(/\/+/g, "/");
  const rawNormalized = raw.replaceAll("\\", "/").replace(/\/+/g, "/");

  let rel = rawNormalized;
  const looksAbsolute = /^[a-zA-Z]:\//.test(rawNormalized) || rawNormalized.startsWith("/");
  if (looksAbsolute) {
    const resolved = path.resolve(raw).replaceAll("\\", "/").replace(/\/+/g, "/");
    const wsLower = wsAbs.toLowerCase();
    const resolvedLower = resolved.toLowerCase();
    if (resolvedLower === wsLower) {
      return "";
    }
    if (!resolvedLower.startsWith(`${wsLower}/`)) {
      return "";
    }
    rel = resolved.slice(wsAbs.length + 1);
  }

  rel = normalizeRelPath(rel).replace(/^\.\//, "").replace(/^\/+/, "").trim();
  if (!rel) {
    return "";
  }

  const normalized = path.posix.normalize(rel);
  if (!normalized || normalized === "." || normalized === ".." || normalized.startsWith("../")) {
    return "";
  }

  return normalized;
}

function isHebbianPathTrackable(relPath: string) {
  const p = normalizeRelPath(relPath).toLowerCase();
  if (!p) {
    return false;
  }
  if (p.startsWith("brain/_state/") || p.startsWith("brain/archive/") || p.startsWith(".git/")) {
    return false;
  }
  if (p.includes("/.git/") || p.includes("/node_modules/") || p.includes("/__pycache__/")) {
    return false;
  }
  return true;
}

function structuralLanguageFromPath(relPath: string) {
  const ext = path.posix.extname(relPath).toLowerCase();
  if (ext === ".ts" || ext === ".tsx") {
    return "typescript";
  }
  if (ext === ".js" || ext === ".jsx" || ext === ".mjs" || ext === ".cjs") {
    return "javascript";
  }
  if (ext === ".py") {
    return "python";
  }
  if (ext === ".go") {
    return "go";
  }
  if (ext === ".rs") {
    return "rust";
  }
  if (ext === ".java") {
    return "java";
  }
  if (ext === ".kt") {
    return "kotlin";
  }
  if (ext === ".swift") {
    return "swift";
  }
  return "generic";
}

function isStructuralPathTrackable(relPath: string) {
  const p = normalizeRelPath(relPath).trim();
  if (!isHebbianPathTrackable(p)) {
    return false;
  }
  if (!p || p.startsWith("brain/")) {
    return false;
  }
  const ext = path.posix.extname(p).toLowerCase();
  return STRUCTURAL_CODE_EXTS.has(ext);
}

function queuePathAccess(sessionKey: string, workspaceDir: string, candidatePath: unknown, source: string) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  if (isBodySessionKey(key)) {
    return;
  }
  const relPath = normalizeWorkspaceRelPath(workspaceDir, candidatePath);
  if (!isHebbianPathTrackable(relPath)) {
    return;
  }
  const list = pendingPathAccessBySession.get(key) ?? [];
  list.push({
    path: relPath,
    atMs: Date.now(),
    source: source.trim().toLowerCase() || "unknown",
  });
  if (list.length > 400) {
    pendingPathAccessBySession.set(key, list.slice(list.length - 300));
  } else {
    pendingPathAccessBySession.set(key, list);
  }
}

function consumePathAccesses(sessionKey: string) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const list = pendingPathAccessBySession.get(key) ?? [];
  pendingPathAccessBySession.delete(key);
  return list;
}

function isExplicitRememberPrompt(prompt: string) {
  const p = prompt.toLowerCase();
  if (!p) {
    return false;
  }
  if (isMemoryRetrievalProbePrompt(p)) {
    return isExplicitStoreDirectivePrompt(p);
  }
  // User-intent keywords.
  if (isExplicitStoreDirectivePrompt(p)) {
    return true;
  }
  // Pre-compaction memory flush prompts should behave like an explicit remember.
  if (p.includes("no_reply") && (p.includes("compaction") || p.includes("memory") || p.includes("brain/"))) {
    return true;
  }
  return false;
}

function isGatewayLifecycleApprovalPrompt(prompt: string) {
  const p = prompt.toLowerCase().trim();
  if (!p) {
    return false;
  }
  if (p.length > 120) {
    return false;
  }
  return /\b(go ahead|proceed|do it|yes|yeah|ok|okay|continue)\b/.test(p);
}

function hasExplicitGatewayLifecycleIntent(prompt: string) {
  const p = prompt.toLowerCase();
  if (!p) {
    return false;
  }

  if (!/\b(gateway|openclaw)\b/.test(p)) {
    return false;
  }

  return /\b(restart|reopen|open|start|stop|close|run|launch|install|uninstall|reload|reconfigure|rebind|bind|port|model|tailscale|serve)\b/.test(
    p,
  );
}

function isPotentialGatewayLifecycleExecCommand(command: string) {
  const c = command.toLowerCase();
  if (!c) {
    return false;
  }

  if (/\bopenclaw(\.cmd)?\s+gateway\s+(run|start|stop|restart|install|uninstall)\b/.test(c)) {
    return true;
  }

  // Config/model changes can trigger gateway reloads.
  if (/\bopenclaw(\.cmd)?\s+config\s+(set|patch|apply)\b/.test(c)) {
    return true;
  }

  if (/\bopenclaw(\.cmd)?\s+models\s+set\b/.test(c)) {
    return true;
  }

  // Process-level kills often target gateway/node listener.
  if (/\b(stop-process|taskkill|kill)\b/.test(c) && /\b(openclaw|gateway|node|18789)\b/.test(c)) {
    return true;
  }

  return false;
}

function resolvePathEntries() {
  const envPath = typeof process.env.PATH === "string" && process.env.PATH.trim()
    ? process.env.PATH
    : typeof process.env.Path === "string"
      ? process.env.Path
      : "";
  if (!envPath) {
    return [] as string[];
  }
  return envPath
    .split(path.delimiter)
    .map((p) => p.trim())
    .filter(Boolean);
}

function executableCandidates(commandName: string) {
  const base = commandName.trim();
  if (!base) {
    return [] as string[];
  }
  if (process.platform !== "win32") {
    return [base];
  }
  if (/\.[A-Za-z0-9]+$/.test(base)) {
    return [base];
  }
  const extRaw = typeof process.env.PATHEXT === "string" && process.env.PATHEXT.trim()
    ? process.env.PATHEXT
    : ".COM;.EXE;.BAT;.CMD";
  const extList = extRaw
    .split(";")
    .map((e) => e.trim())
    .filter(Boolean);
  const out = new Set<string>([base]);
  for (const ext of extList) {
    out.add(`${base}${ext}`);
    out.add(`${base}${ext.toLowerCase()}`);
  }
  return Array.from(out);
}

function isCommandAvailableOnPath(commandName: string) {
  const dirs = resolvePathEntries();
  if (dirs.length === 0) {
    return false;
  }
  const candidates = executableCandidates(commandName);
  if (candidates.length === 0) {
    return false;
  }
  for (const dir of dirs) {
    for (const candidate of candidates) {
      try {
        if (fsSync.existsSync(path.join(dir, candidate))) {
          return true;
        }
      } catch {
        // ignore
      }
    }
  }
  return false;
}

function isCommandAvailableCached(commandName: string) {
  const key = commandName.trim().toLowerCase();
  if (!key) {
    return false;
  }
  const now = Date.now();
  const cached = commandAvailabilityCache.get(key);
  if (cached && now - cached.checkedAtMs <= COMMAND_AVAILABILITY_CACHE_TTL_MS) {
    return cached.available;
  }
  const available = isCommandAvailableOnPath(key);
  commandAvailabilityCache.set(key, { available, checkedAtMs: now });
  return available;
}

function sqliteStringLiteral(value: string) {
  return `'${value.replace(/'/g, "''")}'`;
}

function sqliteNumberLiteral(value: unknown, fallback = 0) {
  const n = typeof value === "number" ? value : Number.NaN;
  if (!Number.isFinite(n)) {
    return `${fallback}`;
  }
  return `${n}`;
}

function defaultSqliteShadowSectionSummary(): SqliteShadowSectionSummary {
  return {
    attempted: false,
    synced: false,
    parity: false,
    jsonPrimaryCount: 0,
    sqlitePrimaryCount: 0,
    jsonSecondaryCount: 0,
    sqliteSecondaryCount: 0,
  };
}

function defaultSqliteShadowParityState(): SqliteShadowParityStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    dbRelPath: SQLITE_SHADOW_DB_REL,
    sqliteAvailable: false,
    structural: defaultSqliteShadowSectionSummary(),
    continuity: defaultSqliteShadowSectionSummary(),
  };
}

async function recordSqliteShadowParityPatch(
  workspaceDir: string,
  patch: Partial<Pick<SqliteShadowParityStateV1, "sqliteAvailable" | "structural" | "continuity">>,
) {
  const current = sqliteShadowParityByWorkspace.get(workspaceDir) ?? defaultSqliteShadowParityState();
  const next: SqliteShadowParityStateV1 = {
    ...current,
    version: 1,
    dbRelPath: SQLITE_SHADOW_DB_REL,
    updatedAt: nowIso(),
    sqliteAvailable: typeof patch.sqliteAvailable === "boolean" ? patch.sqliteAvailable : current.sqliteAvailable,
    structural: patch.structural ? { ...current.structural, ...patch.structural } : current.structural,
    continuity: patch.continuity ? { ...current.continuity, ...patch.continuity } : current.continuity,
  };
  sqliteShadowParityByWorkspace.set(workspaceDir, next);
  const abs = toAbsPath(workspaceDir, SQLITE_SHADOW_PARITY_REL);
  try {
    await atomicWriteJson(abs, next);
  } catch {
    // Shadow parity telemetry must never block memory writes.
  }
}

async function runSqliteCliScript(dbAbsPath: string, sqlScript: string) {
  await fs.mkdir(path.dirname(dbAbsPath), { recursive: true });
  const busyTimeoutMs = Math.max(1_000, SQLITE_SHADOW_TIMEOUT_MS - 1_000);
  const wrappedSqlScript = [
    `.timeout ${busyTimeoutMs}`,
    `PRAGMA busy_timeout=${busyTimeoutMs};`,
    sqlScript,
  ].join("\n");
  return await new Promise<{ stdout: string; stderr: string }>((resolve, reject) => {
    const child = spawn("sqlite3", ["-batch", dbAbsPath], {
      windowsHide: true,
      stdio: ["pipe", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";
    const timer = setTimeout(() => {
      child.kill();
      reject(new Error("sqlite3 shadow write timed out"));
    }, SQLITE_SHADOW_TIMEOUT_MS);

    child.stdout.on("data", (chunk) => {
      stdout += String(chunk);
    });
    child.stderr.on("data", (chunk) => {
      stderr += String(chunk);
    });
    child.on("error", (err) => {
      clearTimeout(timer);
      reject(err);
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      if (code === 0) {
        resolve({ stdout, stderr });
        return;
      }
      reject(new Error(`sqlite3 exited ${code}: ${stderr.trim() || "unknown error"}`));
    });

    child.stdin.end(wrappedSqlScript.endsWith("\n") ? wrappedSqlScript : `${wrappedSqlScript}\n`);
  });
}

function buildSqliteInsertStatements(table: string, columns: string[], rows: string[][], chunkSize = 220) {
  if (rows.length === 0) {
    return [] as string[];
  }
  const out: string[] = [];
  for (let i = 0; i < rows.length; i += chunkSize) {
    const chunk = rows.slice(i, i + chunkSize);
    const values = chunk.map((row) => `(${row.join(", ")})`).join(",\n");
    out.push(`INSERT INTO ${table} (${columns.join(", ")}) VALUES\n${values};`);
  }
  return out;
}

function parseSqliteCountPair(stdout: string) {
  const lines = stdout
    .split(/\r?\n/g)
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length === 0) {
    return { primary: 0, secondary: 0 };
  }
  const line = lines[lines.length - 1] ?? "";
  const [a, b] = line.split("|");
  return {
    primary: clampInt(Number(a), 0, 20_000_000, 0),
    secondary: clampInt(Number(b), 0, 20_000_000, 0),
  };
}

function parseSqliteJsonRows(stdout: string) {
  const trimmed = stdout.trim();
  if (!trimmed) {
    return [] as Array<Record<string, unknown>>;
  }
  try {
    const parsed = JSON.parse(trimmed);
    if (Array.isArray(parsed)) {
      return parsed.filter((row) => row && typeof row === "object") as Array<Record<string, unknown>>;
    }
  } catch {
    // ignore
  }
  return [] as Array<Record<string, unknown>>;
}

function parseSqliteJsonSections(stdout: string, markers: string[]) {
  const sections = new Map<string, string[]>();
  const markerSet = new Set(markers);
  let current: string | null = null;
  for (const rawLine of stdout.replace(/\r\n/g, "\n").split("\n")) {
    const line = rawLine.trim();
    if (markerSet.has(line)) {
      current = line;
      if (!sections.has(line)) {
        sections.set(line, []);
      }
      continue;
    }
    if (current) {
      sections.get(current)!.push(rawLine);
    }
  }
  return sections;
}

function defaultStructuralShadowParityMetrics(): StructuralShadowParityMetrics {
  return {
    compared: false,
    topK: 0,
    overlap: 0,
    rankDrift: 0,
    missingCriticalCount: 0,
    jsonCount: 0,
    sqliteCount: 0,
    jsonTopPaths: [] as string[],
    sqliteTopPaths: [] as string[],
    missingCriticalPaths: [] as string[],
  };
}

function defaultStructuralSqliteShadowLoad(): StructuralSqliteShadowLoad {
  return {
    state: null,
    loadedNodeCount: 0,
    loadedEdgeCount: 0,
    dbNodeCount: 0,
    dbEdgeCount: 0,
    partial: false,
  };
}

function defaultContinuityShadowParityMetrics(): ContinuityShadowParityMetrics {
  return {
    compared: false,
    overlap: 0,
    runCountDrift: 0,
    missingCriticalCount: 0,
    jsonLineCount: 0,
    sqliteLineCount: 0,
  };
}

function normalizeContinuityContextLines(text: string) {
  return text
    .split(/\r?\n/g)
    .map((line) => line.trim())
    .filter((line) => line.length > 0 && line !== "Session Continuity (auto):");
}

function compareContinuityContextParity(params: {
  jsonContext: string;
  sqliteContext: string;
  jsonRunCount: number;
  sqliteRunCount: number;
}) {
  const jsonLines = normalizeContinuityContextLines(params.jsonContext);
  const sqliteLines = normalizeContinuityContextLines(params.sqliteContext);
  const sqliteSet = new Set(sqliteLines);
  const overlapCount = jsonLines.filter((line) => sqliteSet.has(line)).length;
  const denominator = jsonLines.length === 0 && sqliteLines.length === 0 ? 1 : Math.max(1, Math.min(jsonLines.length, sqliteLines.length));
  const critical = jsonLines.slice(0, Math.min(2, jsonLines.length));
  const missingCriticalCount = critical.filter((line) => !sqliteSet.has(line)).length;
  const runCountDrift = Math.abs(
    clampInt(params.jsonRunCount, 0, 1_000_000, 0) - clampInt(params.sqliteRunCount, 0, 1_000_000, 0),
  );
  return {
    compared: true,
    overlap: Number((overlapCount / denominator).toFixed(4)),
    runCountDrift,
    missingCriticalCount,
    jsonLineCount: jsonLines.length,
    sqliteLineCount: sqliteLines.length,
  } as ContinuityShadowParityMetrics;
}

function normalizeTopRecallPaths(results: SearchResult[], topK: number) {
  const max = clampInt(topK, 1, 64, 10);
  const out: string[] = [];
  const seen = new Set<string>();
  for (const r of results) {
    const p = normalizeRelPath(r?.path).trim();
    if (!p || seen.has(p)) {
      continue;
    }
    seen.add(p);
    out.push(p);
    if (out.length >= max) {
      break;
    }
  }
  return out;
}

function normalizeTrackableRecallPaths(results: SearchResult[], limit: number) {
  const max = clampInt(limit, 1, 64, 5);
  const out: string[] = [];
  const seen = new Set<string>();
  for (const r of results) {
    const p = normalizeRelPath(r?.path).trim();
    if (!p || !isStructuralPathTrackable(p) || seen.has(p)) {
      continue;
    }
    seen.add(p);
    out.push(p);
    if (out.length >= max) {
      break;
    }
  }
  return out;
}

function compareStructuralRecallParity(jsonResults: SearchResult[], sqliteResults: SearchResult[], topK: number) {
  const normalizedTopK = clampInt(topK, 1, 64, 10);
  const jsonTop = normalizeTopRecallPaths(jsonResults, normalizedTopK);
  const sqliteTop = normalizeTopRecallPaths(sqliteResults, normalizedTopK);

  const sqliteRank = new Map<string, number>();
  for (let i = 0; i < sqliteTop.length; i++) {
    sqliteRank.set(sqliteTop[i]!, i);
  }

  let overlapCount = 0;
  let driftTotal = 0;
  let driftPairs = 0;
  for (let i = 0; i < jsonTop.length; i++) {
    const p = jsonTop[i]!;
    const other = sqliteRank.get(p);
    if (typeof other !== "number") {
      continue;
    }
    overlapCount += 1;
    driftTotal += Math.abs(i - other);
    driftPairs += 1;
  }

  const denominator = Math.max(1, Math.min(normalizedTopK, jsonTop.length, sqliteTop.length));
  const critical = jsonTop.slice(0, Math.min(3, jsonTop.length));
  const missingCriticalPaths = critical.filter((p) => !sqliteRank.has(p));
  const missingCriticalCount = missingCriticalPaths.length;

  return {
    compared: true,
    topK: normalizedTopK,
    overlap: Number((overlapCount / denominator).toFixed(4)),
    rankDrift: Number((driftPairs > 0 ? driftTotal / driftPairs : normalizedTopK).toFixed(4)),
    missingCriticalCount,
    jsonCount: jsonTop.length,
    sqliteCount: sqliteTop.length,
    jsonTopPaths: jsonTop,
    sqliteTopPaths: sqliteTop,
    missingCriticalPaths,
  } as StructuralShadowParityMetrics;
}

async function loadStructuralStateFromSqliteShadow(workspaceDir: string): Promise<StructuralSqliteShadowLoad> {
  const empty = defaultStructuralSqliteShadowLoad();
  if (!isCommandAvailableCached("sqlite3")) {
    return { ...empty, error: "sqlite3_cli_unavailable" };
  }

  const dbAbsPath = toAbsPath(workspaceDir, SQLITE_SHADOW_DB_REL);
  if (!fsSync.existsSync(dbAbsPath)) {
    return empty;
  }

  const countsMarker = "__ME_ANNA_STRUCTURAL_COUNTS__";
  const nodesMarker = "__ME_ANNA_STRUCTURAL_NODES__";
  const edgesMarker = "__ME_ANNA_STRUCTURAL_EDGES__";
  const readOnce = async (): Promise<StructuralSqliteShadowLoad> => {
    try {
      const out = await runSqliteCliScript(
        dbAbsPath,
        [
          ".mode json",
          "BEGIN;",
          `.print ${countsMarker}`,
          "SELECT (SELECT COUNT(*) FROM structural_nodes) AS node_count, (SELECT COUNT(*) FROM structural_edges) AS edge_count;",
          `.print ${nodesMarker}`,
          "SELECT path, hits, last_seen_at, lang FROM structural_nodes ORDER BY path;",
          `.print ${edgesMarker}`,
          "SELECT src_path, dst_path, kind, weight, short_weight, long_weight, edge_count, last_seen_at FROM structural_edges ORDER BY src_path, dst_path, kind;",
          "COMMIT;",
        ].join("\n"),
      );
      const sections = parseSqliteJsonSections(out.stdout, [countsMarker, nodesMarker, edgesMarker]);
      const countRows = parseSqliteJsonRows((sections.get(countsMarker) ?? []).join("\n"));
      const nodesRows = parseSqliteJsonRows((sections.get(nodesMarker) ?? []).join("\n"));
      const edgesRows = parseSqliteJsonRows((sections.get(edgesMarker) ?? []).join("\n"));
      const countRow = countRows[0] ?? {};
      const dbNodeCount = clampInt(
        typeof countRow.node_count === "number" ? countRow.node_count : Number(countRow.node_count),
        0,
        20_000_000,
        0,
      );
      const dbEdgeCount = clampInt(
        typeof countRow.edge_count === "number" ? countRow.edge_count : Number(countRow.edge_count),
        0,
        20_000_000,
        0,
      );
      const loadedNodeCount = nodesRows.length;
      const loadedEdgeCount = edgesRows.length;
      const partialNodes = dbNodeCount > 0 && loadedNodeCount <= 0;
      const partialEdges = dbEdgeCount > 0 && loadedEdgeCount <= 0;
      const partialReason = partialNodes && partialEdges
        ? "sqlite_shadow_partial_nodes_and_edges"
        : partialNodes
          ? "sqlite_shadow_partial_nodes"
          : partialEdges
            ? "sqlite_shadow_partial_edges"
            : "";

      const state: StructuralStateV1 = {
        version: 1,
        updatedAt: nowIso(),
        nodes: {},
        edgesByFrom: {},
      };

      for (const row of nodesRows) {
        const relPath = normalizeRelPath(typeof row.path === "string" ? row.path : "").trim();
        if (!relPath || !isStructuralPathTrackable(relPath)) {
          continue;
        }
        const hits = clampNumber(typeof row.hits === "number" ? row.hits : Number.NaN, 0, 1_000_000, 0);
        const lastSeenAt =
          typeof row.last_seen_at === "string" && row.last_seen_at.trim() ? row.last_seen_at : nowIso();
        const lang = typeof row.lang === "string" && row.lang.trim() ? row.lang.trim() : undefined;
        state.nodes[relPath] = { hits, lastSeenAt, lang };
      }

      for (const row of edgesRows) {
        const from = normalizeRelPath(typeof row.src_path === "string" ? row.src_path : "").trim();
        const to = normalizeRelPath(typeof row.dst_path === "string" ? row.dst_path : "").trim();
        if (!from || !to || !isStructuralPathTrackable(from) || !isStructuralPathTrackable(to)) {
          continue;
        }
        const kindRaw = typeof row.kind === "string" ? row.kind.trim() : "";
        const kind: StructuralEdgeKind = kindRaw === "symbol" || kindRaw === "call" ? kindRaw : "import";
        const weight = clampNumber(typeof row.weight === "number" ? row.weight : Number.NaN, 0, 1, 0);
        const shortWeight = clampNumber(
          typeof row.short_weight === "number" ? row.short_weight : weight,
          0,
          1,
          weight,
        );
        const longWeight = clampNumber(
          typeof row.long_weight === "number" ? row.long_weight : weight,
          0,
          1,
          weight,
        );
        const count = clampInt(typeof row.edge_count === "number" ? row.edge_count : Number.NaN, 1, 1_000_000, 1);
        const lastSeenAt =
          typeof row.last_seen_at === "string" && row.last_seen_at.trim() ? row.last_seen_at : nowIso();

        const bucket = state.edgesByFrom[from] ?? {};
        bucket[to] = { kind, weight, shortWeight, longWeight, count, lastSeenAt };
        state.edgesByFrom[from] = bucket;
      }

      return {
        state,
        loadedNodeCount,
        loadedEdgeCount,
        dbNodeCount,
        dbEdgeCount,
        partial: Boolean(partialReason),
        error: partialReason || undefined,
      };
    } catch (err) {
      return { ...empty, error: String(err) };
    }
  };

  const first = await readOnce();
  if (!first.partial && (first.state || !first.error)) {
    return first;
  }
  await sleep(75);
  const second = await readOnce();
  if (second.partial || !second.state) {
    return second.error ? second : { ...second, error: "sqlite_shadow_state_unavailable" };
  }
  return second;
}

function parseSqliteJsonStringArray(value: unknown) {
  if (typeof value !== "string" || !value.trim()) {
    return [] as string[];
  }
  try {
    const parsed = JSON.parse(value);
    if (Array.isArray(parsed)) {
      return parsed
        .map((x) => (typeof x === "string" ? x.trim() : ""))
        .filter(Boolean);
    }
  } catch {
    // ignore
  }
  return [] as string[];
}

async function loadSessionContinuityStateFromSqliteShadow(workspaceDir: string) {
  if (!isCommandAvailableCached("sqlite3")) {
    return null as SessionContinuityStateV1 | null;
  }

  const dbAbsPath = toAbsPath(workspaceDir, SQLITE_SHADOW_DB_REL);
  if (!fsSync.existsSync(dbAbsPath)) {
    return null as SessionContinuityStateV1 | null;
  }

  try {
    const sessionOut = await runSqliteCliScript(
      dbAbsPath,
      [
        ".mode json",
        "SELECT canonical_session_key, updated_at, last_seen_at, run_count, last_tune_stage, last_tune_variant, recent_episode_refs_json, recent_transition_refs_json, recent_episode_ids_json, recent_transition_ids_json FROM continuity_sessions ORDER BY canonical_session_key;",
      ].join("\n"),
    );
    const statsOut = await runSqliteCliScript(
      dbAbsPath,
      [
        ".mode json",
        "SELECT canonical_session_key, bucket, value, stat_count, last_seen_at FROM continuity_stats ORDER BY canonical_session_key, bucket, value;",
      ].join("\n"),
    );

    const sessionRows = parseSqliteJsonRows(sessionOut.stdout);
    const statsRows = parseSqliteJsonRows(statsOut.stdout);

    const statsBySession = new Map<string, Array<{ bucket: string; value: string; count: number; lastSeenAt: string }>>();
    for (const row of statsRows) {
      const key = normalizeSessionKey(row.canonical_session_key);
      if (isSyntheticContinuitySessionKey(key)) {
        continue;
      }
      const bucket = typeof row.bucket === "string" ? row.bucket.trim() : "";
      if (!bucket) {
        continue;
      }
      const value = typeof row.value === "string" ? row.value : "";
      const count = clampInt(row.stat_count, 1, 1_000_000, 1);
      const lastSeenAt = typeof row.last_seen_at === "string" && row.last_seen_at.trim() ? row.last_seen_at : nowIso();
      const arr = statsBySession.get(key) ?? [];
      arr.push({ bucket, value, count, lastSeenAt });
      statsBySession.set(key, arr);
    }

    const state: SessionContinuityStateV1 = defaultSessionContinuityState();
    state.updatedAt = nowIso();

    for (const row of sessionRows) {
      const key = normalizeSessionKey(row.canonical_session_key);
      if (isSyntheticContinuitySessionKey(key)) {
        continue;
      }
      const updatedAt = typeof row.updated_at === "string" && row.updated_at.trim() ? row.updated_at : nowIso();
      const lastSeenAt = typeof row.last_seen_at === "string" && row.last_seen_at.trim() ? row.last_seen_at : updatedAt;
      const fallbackAt = updatedAt || lastSeenAt || nowIso();
      const sessionStats = statsBySession.get(key) ?? [];

      const buildStats = (bucket: string, maxChars: number) => {
        const raw = sessionStats
          .filter((x) => x.bucket === bucket)
          .map((x) => ({
            value: sanitizeContinuityValue(x.value, maxChars),
            count: clampInt(x.count, 1, 1_000_000, 1),
            lastSeenAt: typeof x.lastSeenAt === "string" && x.lastSeenAt.trim() ? x.lastSeenAt : fallbackAt,
          }))
          .filter((x) => x.value.length > 0);
        return normalizeContinuityStats(raw, [], fallbackAt, 240, maxChars);
      };

      const promptStats = buildStats("prompt", 160);
      const touchedPathStats = buildStats("touched_path", 180);
      const injectedPathStats = buildStats("injected_path", 180);
      const signatureStats = buildStats("signature", 180);
      const lastTuneStageRaw = typeof row.last_tune_stage === "string" ? row.last_tune_stage.trim() : "";
      const lastTuneVariantRaw = typeof row.last_tune_variant === "string" ? row.last_tune_variant.trim() : "";

      state.sessions[key] = {
        canonicalSessionKey: key,
        executionContext: isBodySessionKey(key) ? BODY_EXECUTION_CONTEXT : "interactive",
        updatedAt,
        lastSeenAt,
        runCount: clampInt(row.run_count, 0, 1_000_000, 0),
        recentPromptPreviews: promptStats.map((x) => x.value).slice(0, 24),
        recentTouchedPaths: touchedPathStats.map((x) => x.value).slice(0, 40),
        recentInjectedPaths: injectedPathStats.map((x) => x.value).slice(0, 40),
        recentSignatures: signatureStats.map((x) => x.value).slice(0, 24),
        recentEpisodeRefs: parseSqliteJsonStringArray(row.recent_episode_refs_json),
        recentTransitionRefs: parseSqliteJsonStringArray(row.recent_transition_refs_json),
        recentEpisodeIds: parseSqliteJsonStringArray(row.recent_episode_ids_json),
        recentTransitionIds: parseSqliteJsonStringArray(row.recent_transition_ids_json),
        promptStats,
        touchedPathStats,
        injectedPathStats,
        signatureStats,
        lastTuneStage:
          lastTuneStageRaw === "shadow" || lastTuneStageRaw === "canary" || lastTuneStageRaw === "active"
            ? (lastTuneStageRaw as AutoTuneStage)
            : undefined,
        lastTuneVariant:
          lastTuneVariantRaw === "control" || lastTuneVariantRaw === "canary" || lastTuneVariantRaw === "active"
            ? (lastTuneVariantRaw as AutoTuneVariant)
            : undefined,
      } as SessionContinuityEntry;
    }

    return state;
  } catch {
    return null as SessionContinuityStateV1 | null;
  }
}

async function loadSessionContinuityEntryFromSqliteShadow(workspaceDir: string, canonicalSessionKey: string) {
  if (!isCommandAvailableCached("sqlite3")) {
    return null as SessionContinuityEntry | null;
  }

  const key = canonicalSessionKey.trim();
  if (!key || isSyntheticContinuitySessionKey(key)) {
    return null as SessionContinuityEntry | null;
  }

  const dbAbsPath = toAbsPath(workspaceDir, SQLITE_SHADOW_DB_REL);
  if (!fsSync.existsSync(dbAbsPath)) {
    return null as SessionContinuityEntry | null;
  }

  try {
    const sessionOut = await runSqliteCliScript(
      dbAbsPath,
      [
        ".mode json",
        `SELECT canonical_session_key, updated_at, last_seen_at, run_count, last_tune_stage, last_tune_variant, recent_episode_refs_json, recent_transition_refs_json, recent_episode_ids_json, recent_transition_ids_json FROM continuity_sessions WHERE canonical_session_key = ${sqliteStringLiteral(key)};`,
      ].join("\n"),
    );
    const sessionRows = parseSqliteJsonRows(sessionOut.stdout);
    if (sessionRows.length === 0) {
      return null as SessionContinuityEntry | null;
    }
    const row = sessionRows[0] ?? {};

    const statsOut = await runSqliteCliScript(
      dbAbsPath,
      [
        ".mode json",
        `SELECT bucket, value, stat_count, last_seen_at FROM continuity_stats WHERE canonical_session_key = ${sqliteStringLiteral(key)} ORDER BY bucket, value;`,
      ].join("\n"),
    );
    const statsRows = parseSqliteJsonRows(statsOut.stdout);

    const updatedAt = typeof row.updated_at === "string" && row.updated_at.trim() ? row.updated_at : nowIso();
    const lastSeenAt = typeof row.last_seen_at === "string" && row.last_seen_at.trim() ? row.last_seen_at : updatedAt;
    const fallbackAt = updatedAt || lastSeenAt || nowIso();

    const buildStats = (bucket: string, maxChars: number) => {
      const raw = statsRows
        .filter((x) => (typeof x.bucket === "string" ? x.bucket : "") === bucket)
        .map((x) => ({
          value: sanitizeContinuityValue(x.value, maxChars),
          count: clampInt(x.stat_count, 1, 1_000_000, 1),
          lastSeenAt: typeof x.last_seen_at === "string" && x.last_seen_at.trim() ? x.last_seen_at : fallbackAt,
        }))
        .filter((x) => x.value.length > 0);
      return normalizeContinuityStats(raw, [], fallbackAt, 240, maxChars);
    };

    const promptStats = buildStats("prompt", 160);
    const touchedPathStats = buildStats("touched_path", 180);
    const injectedPathStats = buildStats("injected_path", 180);
    const signatureStats = buildStats("signature", 180);
    const lastTuneStageRaw = typeof row.last_tune_stage === "string" ? row.last_tune_stage.trim() : "";
    const lastTuneVariantRaw = typeof row.last_tune_variant === "string" ? row.last_tune_variant.trim() : "";

    return {
      canonicalSessionKey: key,
      executionContext: isBodySessionKey(key) ? BODY_EXECUTION_CONTEXT : "interactive",
      updatedAt,
      lastSeenAt,
      runCount: clampInt(row.run_count, 0, 1_000_000, 0),
      recentPromptPreviews: promptStats.map((x) => x.value).slice(0, 24),
      recentTouchedPaths: touchedPathStats.map((x) => x.value).slice(0, 40),
      recentInjectedPaths: injectedPathStats.map((x) => x.value).slice(0, 40),
      recentSignatures: signatureStats.map((x) => x.value).slice(0, 24),
      recentEpisodeRefs: parseSqliteJsonStringArray(row.recent_episode_refs_json),
      recentTransitionRefs: parseSqliteJsonStringArray(row.recent_transition_refs_json),
      recentEpisodeIds: parseSqliteJsonStringArray(row.recent_episode_ids_json),
      recentTransitionIds: parseSqliteJsonStringArray(row.recent_transition_ids_json),
      promptStats,
      touchedPathStats,
      injectedPathStats,
      signatureStats,
      lastTuneStage:
        lastTuneStageRaw === "shadow" || lastTuneStageRaw === "canary" || lastTuneStageRaw === "active"
          ? (lastTuneStageRaw as AutoTuneStage)
          : undefined,
      lastTuneVariant:
        lastTuneVariantRaw === "control" || lastTuneVariantRaw === "canary" || lastTuneVariantRaw === "active"
          ? (lastTuneVariantRaw as AutoTuneVariant)
          : undefined,
    } as SessionContinuityEntry;
  } catch {
    return null as SessionContinuityEntry | null;
  }
}

async function ensureSqliteColumn(dbAbsPath: string, tableName: string, columnDef: string) {
  try {
    await runSqliteCliScript(dbAbsPath, `ALTER TABLE ${tableName} ADD COLUMN ${columnDef};`);
  } catch (err) {
    const msg = String(err).toLowerCase();
    if (msg.includes("duplicate column name")) {
      return;
    }
    throw err;
  }
}

async function ensureSqliteShadowSchema(dbAbsPath: string) {
  if (sqliteShadowSchemaReadyByDb.has(dbAbsPath)) {
    return;
  }
  const schemaSql = [
    "PRAGMA journal_mode=WAL;",
    "PRAGMA synchronous=NORMAL;",
    "CREATE TABLE IF NOT EXISTS structural_nodes (path TEXT PRIMARY KEY, hits REAL NOT NULL, last_seen_at TEXT NOT NULL, lang TEXT);",
    "CREATE TABLE IF NOT EXISTS structural_edges (src_path TEXT NOT NULL, dst_path TEXT NOT NULL, kind TEXT NOT NULL, weight REAL NOT NULL, short_weight REAL, long_weight REAL, edge_count INTEGER NOT NULL, last_seen_at TEXT NOT NULL, PRIMARY KEY (src_path, dst_path, kind));",
    "CREATE INDEX IF NOT EXISTS idx_structural_edges_src ON structural_edges(src_path);",
    "CREATE INDEX IF NOT EXISTS idx_structural_edges_dst ON structural_edges(dst_path);",
    "CREATE TABLE IF NOT EXISTS continuity_sessions (canonical_session_key TEXT PRIMARY KEY, updated_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_count INTEGER NOT NULL, last_tune_stage TEXT, last_tune_variant TEXT, recent_episode_refs_json TEXT, recent_transition_refs_json TEXT, recent_episode_ids_json TEXT, recent_transition_ids_json TEXT);",
    "CREATE TABLE IF NOT EXISTS continuity_stats (canonical_session_key TEXT NOT NULL, bucket TEXT NOT NULL, value TEXT NOT NULL, stat_count INTEGER NOT NULL, last_seen_at TEXT NOT NULL, PRIMARY KEY (canonical_session_key, bucket, value));",
    "CREATE INDEX IF NOT EXISTS idx_continuity_stats_session ON continuity_stats(canonical_session_key, bucket);",
    "CREATE TABLE IF NOT EXISTS future_plans (plan_id TEXT PRIMARY KEY, due_at TEXT NOT NULL, recurrence TEXT NOT NULL DEFAULT 'once', kind TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 0, payload_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'active', cooldown_until TEXT, last_run_at TEXT, last_status TEXT, run_count INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_future_plans_status_due ON future_plans(status, due_at);",
    "CREATE TABLE IF NOT EXISTS plan_runs (run_id TEXT PRIMARY KEY, plan_id TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL, verifier_status TEXT, summary TEXT, result_json TEXT, evidence_refs_json TEXT, created_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_plan_runs_plan_started ON plan_runs(plan_id, started_at);",
    "CREATE TABLE IF NOT EXISTS evidence_refs (ref_id TEXT PRIMARY KEY, run_id TEXT, ref_type TEXT NOT NULL, ref_path TEXT NOT NULL, ref_hash TEXT, observed_at TEXT NOT NULL, metadata_json TEXT);",
    "CREATE INDEX IF NOT EXISTS idx_evidence_refs_run ON evidence_refs(run_id, observed_at);",
    "CREATE TABLE IF NOT EXISTS body_state (state_key TEXT PRIMARY KEY, state_value_json TEXT NOT NULL, updated_at TEXT NOT NULL);",
  ].join("\n");
  await runSqliteCliScript(dbAbsPath, schemaSql);
  await ensureSqliteColumn(dbAbsPath, "structural_edges", "short_weight REAL");
  await ensureSqliteColumn(dbAbsPath, "structural_edges", "long_weight REAL");
  sqliteShadowSchemaReadyByDb.add(dbAbsPath);
}

function extractContinuityStatRows(state: SessionContinuityStateV1) {
  const rows: Array<{
    sessionKey: string;
    bucket: string;
    value: string;
    count: number;
    lastSeenAt: string;
  }> = [];

  for (const [sessionKey, entry] of Object.entries(state.sessions ?? {})) {
    if (!sessionKey || !entry) {
      continue;
    }
    const fallbackAt = entry.updatedAt || entry.lastSeenAt || nowIso();
    const buckets: Array<{ bucket: string; stats: ContinuityStatItem[] | undefined; fallback: string[]; maxChars: number }> = [
      {
        bucket: "prompt",
        stats: entry.promptStats,
        fallback: Array.isArray(entry.recentPromptPreviews) ? entry.recentPromptPreviews : [],
        maxChars: 160,
      },
      {
        bucket: "touched_path",
        stats: entry.touchedPathStats,
        fallback: Array.isArray(entry.recentTouchedPaths) ? entry.recentTouchedPaths : [],
        maxChars: 180,
      },
      {
        bucket: "injected_path",
        stats: entry.injectedPathStats,
        fallback: Array.isArray(entry.recentInjectedPaths) ? entry.recentInjectedPaths : [],
        maxChars: 180,
      },
      {
        bucket: "signature",
        stats: entry.signatureStats,
        fallback: Array.isArray(entry.recentSignatures) ? entry.recentSignatures : [],
        maxChars: 180,
      },
    ];

    for (const b of buckets) {
      const normalized = normalizeContinuityStats(b.stats, b.fallback, fallbackAt, 240, b.maxChars);
      for (const item of normalized) {
        rows.push({
          sessionKey,
          bucket: b.bucket,
          value: item.value,
          count: clampInt(item.count, 1, 1_000_000, 1),
          lastSeenAt: item.lastSeenAt || fallbackAt,
        });
      }
    }
  }

  return rows;
}

async function shadowWriteStructuralStateToSqlite(workspaceDir: string, state: StructuralStateV1): Promise<boolean> {
  const sqliteAvailable = isCommandAvailableCached("sqlite3");
  if (!sqliteAvailable) {
    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: false,
      structural: {
        attempted: true,
        synced: false,
        parity: false,
        jsonPrimaryCount: Object.keys(state.nodes ?? {}).length,
        sqlitePrimaryCount: 0,
        jsonSecondaryCount: countStructuralEdges(state),
        sqliteSecondaryCount: 0,
        error: "sqlite3 CLI unavailable",
      },
    });
    return false;
  }

  const dbAbsPath = toAbsPath(workspaceDir, SQLITE_SHADOW_DB_REL);
  const nodeRows = Object.entries(state.nodes ?? {}).filter(([p]) => isStructuralPathTrackable(p));
  const edgeRows: Array<{
    from: string;
    to: string;
    kind: StructuralEdgeKind;
    weight: number;
    shortWeight: number;
    longWeight: number;
    count: number;
    lastSeenAt: string;
  }> = [];
  for (const [from, targets] of Object.entries(state.edgesByFrom ?? {})) {
    if (!isStructuralPathTrackable(from)) {
      continue;
    }
    for (const [to, edge] of Object.entries(targets ?? {})) {
      if (!to || !isStructuralPathTrackable(to)) {
        continue;
      }
      edgeRows.push({
        from,
        to,
        kind: edge?.kind ?? "import",
        weight: clampNumber(edge?.weight, 0, 1, 0),
        shortWeight: clampNumber(edge?.shortWeight, 0, 1, clampNumber(edge?.weight, 0, 1, 0)),
        longWeight: clampNumber(edge?.longWeight, 0, 1, clampNumber(edge?.weight, 0, 1, 0)),
        count: clampInt(edge?.count, 1, 1_000_000, 1),
        lastSeenAt: typeof edge?.lastSeenAt === "string" && edge.lastSeenAt.trim() ? edge.lastSeenAt : nowIso(),
      });
    }
  }

  try {
    await ensureSqliteShadowSchema(dbAbsPath);

    const nodeInsertRows = nodeRows.map(([p, n]) => [
      sqliteStringLiteral(p),
      sqliteNumberLiteral(clampNumber(n?.hits, 0, 1_000_000, 0)),
      sqliteStringLiteral(typeof n?.lastSeenAt === "string" && n.lastSeenAt.trim() ? n.lastSeenAt : nowIso()),
      n?.lang ? sqliteStringLiteral(n.lang) : "NULL",
    ]);
    const edgeInsertRows = edgeRows.map((e) => [
      sqliteStringLiteral(e.from),
      sqliteStringLiteral(e.to),
      sqliteStringLiteral(e.kind),
      sqliteNumberLiteral(e.weight),
      sqliteNumberLiteral(e.shortWeight),
      sqliteNumberLiteral(e.longWeight),
      sqliteNumberLiteral(e.count),
      sqliteStringLiteral(e.lastSeenAt),
    ]);

    const sqlParts = [
      "BEGIN IMMEDIATE;",
      "DELETE FROM structural_nodes;",
      "DELETE FROM structural_edges;",
      ...buildSqliteInsertStatements(
        "structural_nodes",
        ["path", "hits", "last_seen_at", "lang"],
        nodeInsertRows,
      ),
      ...buildSqliteInsertStatements(
        "structural_edges",
        ["src_path", "dst_path", "kind", "weight", "short_weight", "long_weight", "edge_count", "last_seen_at"],
        edgeInsertRows,
      ),
      "COMMIT;",
      "SELECT (SELECT COUNT(*) FROM structural_nodes), (SELECT COUNT(*) FROM structural_edges);",
    ];

    const out = await runSqliteCliScript(dbAbsPath, sqlParts.join("\n"));
    const counts = parseSqliteCountPair(out.stdout);
    const jsonNodeCount = nodeRows.length;
    const jsonEdgeCount = edgeRows.length;
    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: true,
      structural: {
        attempted: true,
        synced: true,
        parity: counts.primary === jsonNodeCount && counts.secondary === jsonEdgeCount,
        jsonPrimaryCount: jsonNodeCount,
        sqlitePrimaryCount: counts.primary,
        jsonSecondaryCount: jsonEdgeCount,
        sqliteSecondaryCount: counts.secondary,
      },
    });
    return true;
  } catch (err) {
    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: true,
      structural: {
        attempted: true,
        synced: false,
        parity: false,
        jsonPrimaryCount: nodeRows.length,
        sqlitePrimaryCount: 0,
        jsonSecondaryCount: edgeRows.length,
        sqliteSecondaryCount: 0,
        error: String(err),
      },
    });
    return false;
  }
}

async function shadowWriteSessionContinuityToSqlite(
  workspaceDir: string,
  state: SessionContinuityStateV1,
): Promise<boolean> {
  const sqliteAvailable = isCommandAvailableCached("sqlite3");
  if (!sqliteAvailable) {
    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: false,
      continuity: {
        attempted: true,
        synced: false,
        parity: false,
        jsonPrimaryCount: Object.keys(state.sessions ?? {}).length,
        sqlitePrimaryCount: 0,
        jsonSecondaryCount: extractContinuityStatRows(state).length,
        sqliteSecondaryCount: 0,
        error: "sqlite3 CLI unavailable",
      },
    });
    return false;
  }

  const dbAbsPath = toAbsPath(workspaceDir, SQLITE_SHADOW_DB_REL);
  const sessionRows = Object.entries(state.sessions ?? {}).map(([sessionKey, entry]) => ({
    sessionKey,
    updatedAt: typeof entry?.updatedAt === "string" && entry.updatedAt.trim() ? entry.updatedAt : nowIso(),
    lastSeenAt: typeof entry?.lastSeenAt === "string" && entry.lastSeenAt.trim() ? entry.lastSeenAt : nowIso(),
    runCount: clampInt(entry?.runCount, 0, 1_000_000, 0),
    lastTuneStage: entry?.lastTuneStage,
    lastTuneVariant: entry?.lastTuneVariant,
    recentEpisodeRefsJson: JSON.stringify(Array.isArray(entry?.recentEpisodeRefs) ? entry.recentEpisodeRefs : []),
    recentTransitionRefsJson: JSON.stringify(Array.isArray(entry?.recentTransitionRefs) ? entry.recentTransitionRefs : []),
    recentEpisodeIdsJson: JSON.stringify(Array.isArray(entry?.recentEpisodeIds) ? entry.recentEpisodeIds : []),
    recentTransitionIdsJson: JSON.stringify(Array.isArray(entry?.recentTransitionIds) ? entry.recentTransitionIds : []),
  }));
  const statRows = extractContinuityStatRows(state);

  try {
    await ensureSqliteShadowSchema(dbAbsPath);

    const sessionInsertRows = sessionRows.map((r) => [
      sqliteStringLiteral(r.sessionKey),
      sqliteStringLiteral(r.updatedAt),
      sqliteStringLiteral(r.lastSeenAt),
      sqliteNumberLiteral(r.runCount),
      r.lastTuneStage ? sqliteStringLiteral(r.lastTuneStage) : "NULL",
      r.lastTuneVariant ? sqliteStringLiteral(r.lastTuneVariant) : "NULL",
      sqliteStringLiteral(r.recentEpisodeRefsJson),
      sqliteStringLiteral(r.recentTransitionRefsJson),
      sqliteStringLiteral(r.recentEpisodeIdsJson),
      sqliteStringLiteral(r.recentTransitionIdsJson),
    ]);
    const statInsertRows = statRows.map((r) => [
      sqliteStringLiteral(r.sessionKey),
      sqliteStringLiteral(r.bucket),
      sqliteStringLiteral(r.value),
      sqliteNumberLiteral(r.count),
      sqliteStringLiteral(r.lastSeenAt),
    ]);

    const sqlParts = [
      "BEGIN IMMEDIATE;",
      "DELETE FROM continuity_sessions;",
      "DELETE FROM continuity_stats;",
      ...buildSqliteInsertStatements(
        "continuity_sessions",
        [
          "canonical_session_key",
          "updated_at",
          "last_seen_at",
          "run_count",
          "last_tune_stage",
          "last_tune_variant",
          "recent_episode_refs_json",
          "recent_transition_refs_json",
          "recent_episode_ids_json",
          "recent_transition_ids_json",
        ],
        sessionInsertRows,
      ),
      ...buildSqliteInsertStatements(
        "continuity_stats",
        ["canonical_session_key", "bucket", "value", "stat_count", "last_seen_at"],
        statInsertRows,
      ),
      "COMMIT;",
      "SELECT (SELECT COUNT(*) FROM continuity_sessions), (SELECT COUNT(*) FROM continuity_stats);",
    ];

    const out = await runSqliteCliScript(dbAbsPath, sqlParts.join("\n"));
    const counts = parseSqliteCountPair(out.stdout);

    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: true,
      continuity: {
        attempted: true,
        synced: true,
        parity: counts.primary === sessionRows.length && counts.secondary === statRows.length,
        jsonPrimaryCount: sessionRows.length,
        sqlitePrimaryCount: counts.primary,
        jsonSecondaryCount: statRows.length,
        sqliteSecondaryCount: counts.secondary,
      },
    });
    return true;
  } catch (err) {
    await recordSqliteShadowParityPatch(workspaceDir, {
      sqliteAvailable: true,
      continuity: {
        attempted: true,
        synced: false,
        parity: false,
        jsonPrimaryCount: sessionRows.length,
        sqlitePrimaryCount: 0,
        jsonSecondaryCount: statRows.length,
        sqliteSecondaryCount: 0,
        error: String(err),
      },
    });
    return false;
  }
}

function isPowerShellPythonHeredocCommand(command: string) {
  const c = command.trim();
  if (!c || !c.includes("<<")) {
    return false;
  }
  // If the command explicitly invokes a Unix shell, allow heredoc usage there.
  if (/^\s*(bash|wsl|sh)\b/i.test(c)) {
    return false;
  }
  return /\b(?:python|python3|py)\b\s*-\s*<</i.test(c);
}

function isDirectFfmpegCommand(command: string) {
  return /^\s*(?:&\s*)?(?:\.\/)?ffmpeg(?:\.exe)?(?:\s|$)/i.test(command);
}

function parseToolIntParam(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return Math.trunc(value);
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number.parseInt(value.trim(), 10);
    if (Number.isFinite(parsed)) {
      return Math.trunc(parsed);
    }
  }
  return null;
}

function normalizeToolParamsForHooks(toolName: string, rawParams: Record<string, unknown>) {
  const params: Record<string, unknown> = { ...rawParams };
  let changed = false;

  const pathValue = typeof params.path === "string" ? params.path.trim() : "";
  const filePathValue = typeof params.file_path === "string" ? params.file_path.trim() : "";
  if (!pathValue && filePathValue) {
    params.path = params.file_path;
    changed = true;
  }

  if (toolName === "edit") {
    if (typeof params.oldText !== "string" && typeof params.old_string === "string") {
      params.oldText = params.old_string;
      changed = true;
    }
    if (typeof params.newText !== "string" && typeof params.new_string === "string") {
      params.newText = params.new_string;
      changed = true;
    }
  }

  // Guard broad list/history tools from returning huge transcripts in one call.
  if (toolName === "sessions_list") {
    const rawLimit = parseToolIntParam(params.limit);
    const boundedLimit = rawLimit == null ? 10 : Math.max(1, Math.min(20, rawLimit));
    if (rawLimit == null || rawLimit !== boundedLimit) {
      params.limit = boundedLimit;
      changed = true;
    }

    const rawMessageLimit = parseToolIntParam(params.messageLimit);
    const boundedMessageLimit = 0;
    if (rawMessageLimit == null || rawMessageLimit !== boundedMessageLimit) {
      params.messageLimit = boundedMessageLimit;
      changed = true;
    }
  }

  if (toolName === "sessions_history") {
    const rawLimit = parseToolIntParam(params.limit);
    const boundedLimit = rawLimit == null ? 24 : Math.max(1, Math.min(80, rawLimit));
    if (rawLimit == null || rawLimit !== boundedLimit) {
      params.limit = boundedLimit;
      changed = true;
    }
  }

  if (toolName === "cron") {
    const action = typeof params.action === "string" ? params.action.trim().toLowerCase() : "";
    if (action === "runs") {
      const rawLimit = parseToolIntParam(params.limit);
      const boundedLimit = rawLimit == null ? 20 : Math.max(1, Math.min(40, rawLimit));
      if (rawLimit == null || rawLimit !== boundedLimit) {
        params.limit = boundedLimit;
        changed = true;
      }
    }
  }

  return { params, changed };
}

function getPathParamFromToolArgs(params: Record<string, unknown>) {
  const pathValue = typeof params.path === "string" ? params.path.trim() : "";
  if (pathValue) {
    return pathValue;
  }
  const filePathValue = typeof params.file_path === "string" ? params.file_path.trim() : "";
  return filePathValue;
}

function extractApplyPatchChangedPaths(input: string) {
  const matches: string[] = [];
  const text = typeof input === "string" ? input : "";
  const pattern = /^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$/gm;
  for (const match of text.matchAll(pattern)) {
    const rel = normalizeRelPath(match[1]).replace(/^\/+/, "").replace(/^\.\//, "").trim();
    const lowered = rel.toLowerCase();
    if (!rel || lowered.startsWith("brain/_state/") || lowered.startsWith("brain/scratch/") || lowered.startsWith("brain/archive/")) {
      continue;
    }
    matches.push(rel);
  }
  return Array.from(new Set(matches)).slice(0, 12);
}

function deriveChangedPathsFromToolIntents(toolIntents: ToolCallIntent[]) {
  const changed: string[] = [];
  for (const intent of toolIntents) {
    if (!intent || !intent.params || typeof intent.params !== "object") {
      continue;
    }
    const toolName = typeof intent.toolName === "string" ? intent.toolName.trim().toLowerCase() : "";
    const params = intent.params;
    if (toolName === "apply_patch") {
      const raw = typeof (params as any).input === "string" ? String((params as any).input) : "";
      changed.push(...extractApplyPatchChangedPaths(raw));
      continue;
    }
    if (toolName === "write" || toolName === "edit") {
      const p = normalizeRelPath(getPathParamFromToolArgs(params)).replace(/^\/+/, "").replace(/^\.\//, "").trim();
      const lowered = p.toLowerCase();
      if (!p || lowered.startsWith("brain/_state/") || lowered.startsWith("brain/scratch/") || lowered.startsWith("brain/archive/")) {
        continue;
      }
      changed.push(p);
    }
  }
  return Array.from(new Set(changed)).slice(0, 12);
}

function deriveVerificationEvidence(dispatches: ExecutiveDispatchSummary[]) {
  const evidence: string[] = [];
  for (const dispatch of dispatches) {
    const paths = Array.isArray(dispatch?.evidencePaths) ? dispatch.evidencePaths : [];
    for (const raw of paths) {
      if (typeof raw !== "string") {
        continue;
      }
      const value = raw.trim();
      if (value) {
        evidence.push(value);
      }
    }
  }
  return Array.from(new Set(evidence)).slice(0, 12);
}

function buildImplementationTruthSummary(assistantText: string, changedPaths: string[]) {
  const preview = normalizeExecutivePreview(stripTransportResiduePreview(assistantText || ""), 220);
  if (preview) {
    return preview;
  }
  if (changedPaths.length > 0) {
    return normalizeExecutivePreview(`Verified implementation change updated ${changedPaths.slice(0, 3).join(", ")}.`, 220) || "";
  }
  return "";
}

function trimSampleText(value: string) {
  const compact = value.replace(/\s+/g, " ").trim();
  if (compact.length <= MAX_SIGNATURE_SAMPLE_CHARS) {
    return compact;
  }
  return `${compact.slice(0, MAX_SIGNATURE_SAMPLE_CHARS - 3)}...`;
}

function toSignatureSlug(value: string) {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9._-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-+/, "")
    .replace(/-+$/, "");
}

function policyLevelRank(level: PolicyLevel) {
  if (level === "enforce") {
    return 4;
  }
  if (level === "preflight") {
    return 3;
  }
  if (level === "suggest") {
    return 2;
  }
  return 1;
}

function isPolicyLevelAtLeast(level: PolicyLevel, min: PolicyLevel) {
  return policyLevelRank(level) >= policyLevelRank(min);
}

function normalizePolicyLevel(value: unknown): PolicyLevel {
  if (value === "enforce" || value === "preflight" || value === "suggest" || value === "observe") {
    return value;
  }
  return "observe";
}

function policyLevelFromEntry(entry: SignatureEntry | undefined): PolicyLevel {
  if (!entry) {
    return "observe";
  }
  return normalizePolicyLevel(entry.policy?.level ?? entry.policyLevel);
}

function policyLevelBelow(level: PolicyLevel): PolicyLevel {
  if (level === "enforce") {
    return "preflight";
  }
  if (level === "preflight") {
    return "suggest";
  }
  if (level === "suggest") {
    return "observe";
  }
  return "observe";
}

function toIsoIfFinite(ms: number) {
  if (!Number.isFinite(ms) || ms <= 0) {
    return undefined;
  }
  return new Date(ms).toISOString();
}

function parseIsoMs(value: unknown) {
  if (typeof value !== "string" || !value.trim()) {
    return Number.NaN;
  }
  return Date.parse(value);
}

function clampConfidence(value: unknown, fallback: number) {
  const n = typeof value === "number" && Number.isFinite(value) ? value : fallback;
  return Math.max(0, Math.min(1, n));
}

function defaultPolicyConfidence(level: PolicyLevel) {
  if (level === "enforce") {
    return 0.95;
  }
  if (level === "preflight") {
    return 0.75;
  }
  if (level === "suggest") {
    return 0.55;
  }
  return 0.25;
}

function makePolicyState(params: { existing?: SignaturePolicyState; level: PolicyLevel }): SignaturePolicyState {
  const existing = params.existing;
  const level = normalizePolicyLevel(params.level);
  const confidenceFallback = defaultPolicyConfidence(level);
  return {
    version: 1,
    level,
    confidence: clampConfidence(existing?.confidence, confidenceFallback),
    promotedAt: existing?.promotedAt,
    demotedAt: existing?.demotedAt,
    lastTransitionAt: existing?.lastTransitionAt,
    holdUntil: existing?.holdUntil,
    cooldownUntil: existing?.cooldownUntil,
  };
}

function queuePolicyTransitions(sessionKey: string, transitions: PolicyTransition[]) {
  if (!transitions.length) {
    return;
  }
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const queued = pendingPolicyTransitionsBySession.get(key) ?? [];
  queued.push(...transitions);
  if (queued.length > 500) {
    queued.splice(0, queued.length - 500);
  }
  pendingPolicyTransitionsBySession.set(key, queued);
}

function queueSignatureEvent(sessionKey: string, event: Omit<SignatureEvent, "sessionKey" | "at">): SignatureEvent {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const queued: SignatureEvent = {
    ...event,
    sample: event.sample ? trimSampleText(event.sample) : undefined,
    sessionKey: key,
    at: nowIso(),
  };
  const list = pendingSignatureEventsBySession.get(key) ?? [];
  list.push(queued);
  if (list.length > 500) {
    list.splice(0, list.length - 500);
  }
  pendingSignatureEventsBySession.set(key, list);
  return queued;
}

function defaultToolResultCaptureStats(): ToolResultCaptureStats {
  return {
    matchedIntents: 0,
    unmatchedResults: 0,
    dedupeSkipped: 0,
    persistedResults: 0,
    persistedFailures: 0,
    persistedFailureEvents: 0,
    quarantineApplied: 0,
    quarantineSourceChars: 0,
    quarantineWriteFailures: 0,
  };
}

function bumpToolResultCaptureStats(sessionKey: string, patch: Partial<ToolResultCaptureStats>) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const next = toolResultCaptureStatsBySession.get(key) ?? defaultToolResultCaptureStats();

  const matchedDelta =
    typeof patch.matchedIntents === "number" && Number.isFinite(patch.matchedIntents)
      ? Math.max(0, Math.trunc(patch.matchedIntents))
      : 0;
  const unmatchedDelta =
    typeof patch.unmatchedResults === "number" && Number.isFinite(patch.unmatchedResults)
      ? Math.max(0, Math.trunc(patch.unmatchedResults))
      : 0;
  const dedupeDelta =
    typeof patch.dedupeSkipped === "number" && Number.isFinite(patch.dedupeSkipped)
      ? Math.max(0, Math.trunc(patch.dedupeSkipped))
      : 0;
  const persistedResultsDelta =
    typeof patch.persistedResults === "number" && Number.isFinite(patch.persistedResults)
      ? Math.max(0, Math.trunc(patch.persistedResults))
      : 0;
  const persistedFailuresDelta =
    typeof patch.persistedFailures === "number" && Number.isFinite(patch.persistedFailures)
      ? Math.max(0, Math.trunc(patch.persistedFailures))
      : 0;
  const persistedFailureEventsDelta =
    typeof patch.persistedFailureEvents === "number" && Number.isFinite(patch.persistedFailureEvents)
      ? Math.max(0, Math.trunc(patch.persistedFailureEvents))
      : 0;
  const quarantineAppliedDelta =
    typeof patch.quarantineApplied === "number" && Number.isFinite(patch.quarantineApplied)
      ? Math.max(0, Math.trunc(patch.quarantineApplied))
      : 0;
  const quarantineSourceCharsDelta =
    typeof patch.quarantineSourceChars === "number" && Number.isFinite(patch.quarantineSourceChars)
      ? Math.max(0, Math.trunc(patch.quarantineSourceChars))
      : 0;
  const quarantineWriteFailuresDelta =
    typeof patch.quarantineWriteFailures === "number" && Number.isFinite(patch.quarantineWriteFailures)
      ? Math.max(0, Math.trunc(patch.quarantineWriteFailures))
      : 0;

  next.matchedIntents += matchedDelta;
  next.unmatchedResults += unmatchedDelta;
  next.dedupeSkipped += dedupeDelta;
  next.persistedResults += persistedResultsDelta;
  next.persistedFailures += persistedFailuresDelta;
  next.persistedFailureEvents += persistedFailureEventsDelta;
  next.quarantineApplied += quarantineAppliedDelta;
  next.quarantineSourceChars += quarantineSourceCharsDelta;
  next.quarantineWriteFailures += quarantineWriteFailuresDelta;
  toolResultCaptureStatsBySession.set(key, next);
}

function takeToolResultCaptureStats(sessionKey: string): ToolResultCaptureStats {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const stats = toolResultCaptureStatsBySession.get(key) ?? defaultToolResultCaptureStats();
  toolResultCaptureStatsBySession.delete(key);
  return stats;
}

function buildToolResultFingerprint(toolName: string, params: Record<string, unknown>, result: unknown) {
  const normalizedTool = toolName.trim().toLowerCase();
  if (!normalizedTool) {
    return "";
  }

  let primary = "";
  if (normalizedTool === "exec") {
    primary = extractExecCommand(params).trim().toLowerCase();
  }
  if (!primary) {
    const p = getPathParamFromToolArgs(params);
    if (p) {
      primary = normalizeRelPath(p).trim().toLowerCase();
    }
  }

  const fullErrorText = extractToolErrorText(result);
  const errorHeadline = firstMeaningfulLine(fullErrorText).toLowerCase().slice(0, 220);
  const status = isToolResultFailure(normalizedTool, result, fullErrorText) ? "failure" : "success";
  const payload = `${normalizedTool}|${primary}|${status}|${errorHeadline}`;
  return createHash("sha1").update(payload).digest("hex").slice(0, 24);
}

function markToolResultFingerprintProcessed(sessionKey: string, fingerprint: string) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const fp = fingerprint.trim();
  if (!fp) {
    return true;
  }

  const nowMs = Date.now();
  const seen = processedToolResultFingerprintsBySession.get(key) ?? new Map<string, number>();

  for (const [k, atMs] of seen.entries()) {
    if (nowMs - atMs > TOOL_RESULT_FINGERPRINT_DEDUPE_WINDOW_MS) {
      seen.delete(k);
    }
  }

  const lastSeenAt = seen.get(fp);
  if (typeof lastSeenAt === "number" && nowMs - lastSeenAt <= TOOL_RESULT_FINGERPRINT_DEDUPE_WINDOW_MS) {
    processedToolResultFingerprintsBySession.set(key, seen);
    return false;
  }

  seen.set(fp, nowMs);
  if (seen.size > TOOL_RESULT_FINGERPRINT_CACHE_MAX) {
    const sorted = Array.from(seen.entries()).sort((a, b) => a[1] - b[1]);
    const kept = sorted.slice(Math.max(0, sorted.length - Math.floor(TOOL_RESULT_FINGERPRINT_CACHE_MAX * 0.7)));
    processedToolResultFingerprintsBySession.set(key, new Map(kept));
  } else {
    processedToolResultFingerprintsBySession.set(key, seen);
  }

  return true;
}

function queueToolIntent(sessionKey: string, toolName: string, params: Record<string, unknown>) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const normalizedTool = toolName.trim().toLowerCase();
  if (!normalizedTool) {
    return;
  }
  const nowMs = Date.now();
  const list = pendingToolIntentsBySession.get(key) ?? [];
  list.push({
    toolName: normalizedTool,
    params: { ...params },
    queuedAtMs: nowMs,
  });

  // Keep queue bounded and remove very stale intents.
  const freshThresholdMs = nowMs - 10 * 60_000;
  const filtered = list.filter((x) => x.queuedAtMs >= freshThresholdMs);
  const trimmed = filtered.length > 200 ? filtered.slice(filtered.length - 200) : filtered;
  pendingToolIntentsBySession.set(key, trimmed);
}

function consumeToolIntent(sessionKey: string, toolName: string): ToolCallIntent | undefined {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const normalizedTool = toolName.trim().toLowerCase();
  if (!normalizedTool) {
    return undefined;
  }

  const nowMs = Date.now();
  const freshThresholdMs = nowMs - 10 * 60_000;

  const consumeFromKey = (candidateKey: string): ToolCallIntent | undefined => {
    const list = pendingToolIntentsBySession.get(candidateKey);
    if (!list || list.length === 0) {
      return undefined;
    }

    for (let i = 0; i < list.length; i++) {
      const intent = list[i];
      if (!intent || intent.queuedAtMs < freshThresholdMs) {
        continue;
      }
      if (intent.toolName !== normalizedTool) {
        continue;
      }
      list.splice(i, 1);
      if (list.length === 0) {
        pendingToolIntentsBySession.delete(candidateKey);
      } else {
        pendingToolIntentsBySession.set(candidateKey, list);
      }
      return intent;
    }

    const fresh = list.filter((x) => x.queuedAtMs >= freshThresholdMs);
    if (fresh.length === 0) {
      pendingToolIntentsBySession.delete(candidateKey);
    } else {
      pendingToolIntentsBySession.set(candidateKey, fresh);
    }
    return undefined;
  };

  const ownMatch = consumeFromKey(key);
  if (ownMatch) {
    return ownMatch;
  }

  if (key !== "__no_session__") {
    const noSessionMatch = consumeFromKey("__no_session__");
    if (noSessionMatch) {
      return noSessionMatch;
    }
  }

  if (key === "__no_session__") {
    let bestKey = "";
    let bestAt = -1;
    for (const [candidateKey, list] of pendingToolIntentsBySession.entries()) {
      if (!list || list.length === 0) {
        continue;
      }
      for (const intent of list) {
        if (!intent || intent.queuedAtMs < freshThresholdMs) {
          continue;
        }
        if (intent.toolName !== normalizedTool) {
          continue;
        }
        if (intent.queuedAtMs > bestAt) {
          bestAt = intent.queuedAtMs;
          bestKey = candidateKey;
        }
      }
    }

    if (bestKey) {
      const crossSessionMatch = consumeFromKey(bestKey);
      if (crossSessionMatch) {
        return crossSessionMatch;
      }
    }
  }

  return undefined;
}

function markToolResultProcessed(sessionKey: string, toolCallId: string) {
  const key = sessionKey.trim() ? sessionKey.trim() : "__no_session__";
  const callId = toolCallId.trim();
  if (!callId) {
    return true;
  }
  const seen = processedToolResultCallIdsBySession.get(key) ?? new Set<string>();
  if (seen.has(callId)) {
    return false;
  }
  seen.add(callId);
  if (seen.size > 500) {
    const arr = Array.from(seen);
    const next = new Set(arr.slice(arr.length - 300));
    processedToolResultCallIdsBySession.set(key, next);
  } else {
    processedToolResultCallIdsBySession.set(key, seen);
  }
  return true;
}

function extractExecCommand(params: Record<string, unknown>) {
  return typeof params.command === "string" ? params.command : "";
}

function extractExecBinaryName(command: string) {
  const c = command.trim();
  if (!c) {
    return "";
  }
  const m = /^\s*(?:&\s*)?(?:"([^"]+)"|'([^']+)'|([^\s]+))/.exec(c);
  const token = (m?.[1] ?? m?.[2] ?? m?.[3] ?? "").trim();
  if (!token) {
    return "";
  }
  const leaf = token.split(/[\\/]/).pop() ?? token;
  const withoutExt = leaf.replace(/\.(exe|cmd|bat|ps1|sh)$/i, "");
  return toSignatureSlug(withoutExt);
}

function extractToolErrorText(result: unknown) {
  const r = result && typeof result === "object" ? (result as any) : null;
  const details = r?.details && typeof r.details === "object" ? r.details : null;

  const directParts = [
    details?.error,
    details?.stderr,
    details?.stderrText,
    details?.message,
    r?.error,
    r?.stderr,
    r?.message,
  ]
    .map((value) => (typeof value === "string" ? value.trim() : ""))
    .filter(Boolean);
  if (directParts.length > 0) {
    return directParts.join("\n").trim();
  }

  const content = Array.isArray(r?.content) ? r.content : [];
  const textParts = content
    .map((item: any) => (item && typeof item === "object" && typeof item.text === "string" ? item.text.trim() : ""))
    .filter(Boolean);
  if (textParts.length > 0) {
    return textParts.join("\n").trim();
  }
  return "";
}

function isToolResultFailure(toolName: string, result: unknown, errorText: string) {
  const r = result && typeof result === "object" ? (result as any) : null;
  const details = r?.details && typeof r.details === "object" ? r.details : null;
  const status =
    typeof details?.status === "string"
      ? details.status.toLowerCase()
      : typeof r?.status === "string"
        ? r.status.toLowerCase()
        : "";
  const exitCodeCandidate =
    typeof details?.exitCode === "number"
      ? details.exitCode
      : typeof details?.exit_code === "number"
        ? details.exit_code
        : typeof r?.exitCode === "number"
          ? r.exitCode
          : typeof r?.exit_code === "number"
            ? r.exit_code
            : Number.NaN;

  if (status === "error" || status === "failed" || status === "failure") {
    return true;
  }
  if (details?.ok === false || details?.success === false || r?.ok === false || r?.success === false) {
    return true;
  }
  if (Number.isFinite(exitCodeCandidate) && exitCodeCandidate !== 0) {
    return true;
  }
  if (r?.isError === true) {
    return true;
  }
  if (toolName === "exec") {
    if (errorText && /command exited with code\s*[1-9]/i.test(errorText)) {
      return true;
    }
  }
  if (errorText && /\b(parsererror|exception|not recognized|failed|error:)\b/i.test(errorText)) {
    return true;
  }
  return false;
}

function firstMeaningfulLine(text: string) {
  for (const raw of text.split(/\r?\n/g)) {
    const line = raw.trim();
    if (line) {
      return line;
    }
  }
  return "";
}

function safeJsonStringify(value: unknown, space?: number): string {
  const seen = new WeakSet<object>();
  try {
    const encoded = JSON.stringify(
      value,
      (_key, current) => {
        if (typeof current === "bigint") {
          return current.toString();
        }
        if (current && typeof current === "object") {
          if (seen.has(current)) {
            return "[Circular]";
          }
          seen.add(current);
        }
        return current;
      },
      space,
    );
    return typeof encoded === "string" ? encoded : "";
  } catch {
    try {
      return String(value ?? "");
    } catch {
      return "";
    }
  }
}

function resolvePythonCommandArgs() {
  if (process.platform === "win32") {
    if (isCommandAvailableCached("python")) {
      return ["python", "-X", "utf8"];
    }
    if (isCommandAvailableCached("py")) {
      return ["py", "-3", "-X", "utf8"];
    }
  }
  if (isCommandAvailableCached("python3")) {
    return ["python3", "-X", "utf8"];
  }
  return ["python", "-X", "utf8"];
}

async function runMeAnnaCtlCommand(
  workspaceDir: string,
  command: string,
  payload: Record<string, unknown>,
  timeoutMs = DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
): Promise<Record<string, unknown> | null> {
  const scriptAbs = toAbsPath(workspaceDir, ME_ANNA_CTL_REL);
  if (!fsSync.existsSync(scriptAbs)) {
    return null;
  }
  const [exe, ...prefix] = resolvePythonCommandArgs();
  return await new Promise((resolve) => {
    let stdout = "";
    let stderr = "";
    let settled = false;
    let timer: NodeJS.Timeout | null = null;

    const finish = (result: Record<string, unknown> | null) => {
      if (settled) {
        return;
      }
      settled = true;
      if (timer) {
        clearTimeout(timer);
      }
      resolve(result);
    };

    try {
      const child = spawn(exe, [...prefix, scriptAbs, "--workspace", workspaceDir, command], {
        cwd: workspaceDir,
        windowsHide: true,
        stdio: ["pipe", "pipe", "pipe"],
      });

      timer = setTimeout(() => {
        try {
          child.kill();
        } catch {
          // ignore
        }
        finish({
          status: "FAIL",
          reason: `timeout after ${timeoutMs}ms`,
        });
      }, Math.max(1, timeoutMs));

      child.stdout.on("data", (chunk) => {
        stdout += String(chunk);
      });
      child.stderr.on("data", (chunk) => {
        stderr += String(chunk);
      });
      child.on("error", (err) => {
        finish({
          status: "FAIL",
          reason: String(err),
        });
      });
      child.on("close", () => {
        const parsed = parseJsonObjectFromText(stdout);
        if (parsed) {
          finish(parsed);
          return;
        }
        finish({
          status: "FAIL",
          reason: firstMeaningfulLine(stderr || stdout) || "invalid me_anna_ctl output",
        });
      });
      const body = safeJsonStringify(payload);
      child.stdin.end(body);
    } catch (err) {
      finish({
        status: "FAIL",
        reason: String(err),
      });
    }
  });
}

async function loadMeAnnaTurnState(
  workspaceDir: string,
  turnId: string | undefined,
  timeoutMs = DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS,
  options: MeAnnaTurnStateLoadOptions = {},
): Promise<MeAnnaBundleLoadResult<MeAnnaTurnStateBundle>> {
  const normalizedTurnId = typeof turnId === "string" ? turnId.trim() : "";
  if (!normalizedTurnId) {
    return { bundle: null, source: "none" };
  }
  const requireFinalVisibleContract = options.requireFinalVisibleContract === true;
  const pollIntervalMs = Math.max(100, Math.min(2000, options.pollIntervalMs ?? 500));
  const deadlineMs = Date.now() + Math.max(1, timeoutMs);
  let lastFileBundle: MeAnnaTurnStateBundle | null = null;
  while (true) {
    const fileParsed = await readJsonRecordFile(turnStateBundleAbsPath(workspaceDir, normalizedTurnId));
    if (fileParsed && typeof fileParsed.turnId === "string") {
      const fileBundle = fileParsed as unknown as MeAnnaTurnStateBundle;
      lastFileBundle = fileBundle;
      if (!requireFinalVisibleContract || finalVisibleOutputContractText(fileBundle.finalVisibleOutputSourceContract)) {
        return {
          bundle: fileBundle,
          source: "file",
        };
      }
    }
    if (!requireFinalVisibleContract || Date.now() >= deadlineMs) {
      break;
    }
    await sleep(Math.min(pollIntervalMs, Math.max(1, deadlineMs - Date.now())));
  }
  const raw = await runMeAnnaCtlCommand(
    workspaceDir,
    "turn-state",
    { turnId: normalizedTurnId },
    Math.max(1, deadlineMs - Date.now()),
  );
  const parsed = raw && typeof raw.status === "string" ? (raw as unknown as MeAnnaTurnStateResult) : null;
  if (!parsed || parsed.status.toUpperCase() === "FAIL" || !parsed.turnState || typeof parsed.turnState !== "object") {
    if (lastFileBundle) {
      return {
        bundle: lastFileBundle,
        source: "file",
      };
    }
    return {
      bundle: null,
      source: "none",
      ...classifyMeAnnaCtlFailureReason(typeof parsed?.reason === "string" ? parsed.reason : typeof raw?.reason === "string" ? String(raw.reason) : ""),
    };
  }
  return {
    bundle: parsed.turnState,
    source: "ctl",
  };
}

async function loadFreshFinalVisibleContractDeliveryFromLifecycle(
  workspaceDir: string,
  options: { maxAgeMs?: number } = {},
): Promise<{ sessionKey: string; turnId: string; content: string; createdAtMs: number } | null> {
  const maxAgeMs = Math.max(1_000, Number(options.maxAgeMs || FINAL_VISIBLE_CONTRACT_DELIVERY_TTL_MS));
  const lifecycleAbs = path.resolve(workspaceDir, "brain/_state/lifecycle/main-lifecycle-state.json");
  try {
    const raw = await fs.readFile(lifecycleAbs, "utf8");
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    const latestEvent =
      parsed.latestEvent && typeof parsed.latestEvent === "object"
        ? (parsed.latestEvent as Record<string, unknown>)
        : {};
    const eventType = typeof latestEvent.eventType === "string" ? latestEvent.eventType.trim() : "";
    const sessionKey = typeof latestEvent.sessionKey === "string" ? latestEvent.sessionKey.trim() : "";
    const turnId = typeof latestEvent.turnId === "string" ? latestEvent.turnId.trim() : "";
    const createdAt = typeof latestEvent.createdAt === "string" ? latestEvent.createdAt.trim() : "";
    const createdAtMs = createdAt ? Date.parse(createdAt) : Number.NaN;
    if (eventType !== "main_turn_started" || !sessionKey || !turnId || !Number.isFinite(createdAtMs)) {
      return null;
    }
    if (Date.now() - createdAtMs > maxAgeMs) {
      return null;
    }
    const turnState = await loadMeAnnaTurnState(workspaceDir, turnId, 1_000, { requireFinalVisibleContract: true });
    const content =
      finalVisibleOutputContractText(turnState.bundle?.finalVisibleOutputSourceContract) ||
      (typeof turnState.bundle?.controllerReplyOnly === "string" ? turnState.bundle.controllerReplyOnly.trim() : "");
    if (!content) {
      return null;
    }
    return {
      sessionKey,
      turnId,
      content,
      createdAtMs,
    };
  } catch {
    return null;
  }
}

async function loadMeAnnaDebugContext(
  workspaceDir: string,
  turnId: string | undefined,
  timeoutMs = DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS,
): Promise<MeAnnaBundleLoadResult<MeAnnaDebugContextBundle>> {
  const normalizedTurnId = typeof turnId === "string" ? turnId.trim() : "";
  if (!normalizedTurnId) {
    return { bundle: null, source: "none" };
  }
  const fileParsed = await readJsonRecordFile(debugContextBundleAbsPath(workspaceDir, normalizedTurnId));
  if (fileParsed && typeof fileParsed.turnId === "string") {
    return {
      bundle: fileParsed as unknown as MeAnnaDebugContextBundle,
      source: "file",
    };
  }
  const raw = await runMeAnnaCtlCommand(workspaceDir, "debug-context", { turnId: normalizedTurnId }, timeoutMs);
  const parsed = raw && typeof raw.status === "string" ? (raw as unknown as MeAnnaDebugContextResult) : null;
  if (!parsed || parsed.status.toUpperCase() === "FAIL" || !parsed.debugContext || typeof parsed.debugContext !== "object") {
    return {
      bundle: null,
      source: "none",
      ...classifyMeAnnaCtlFailureReason(typeof parsed?.reason === "string" ? parsed.reason : typeof raw?.reason === "string" ? String(raw.reason) : ""),
    };
  }
  return {
    bundle: parsed.debugContext,
    source: "ctl",
  };
}

function parseJsonObjectFromText(text: string): Record<string, unknown> | null {
  const raw = String(text || "").trim();
  if (!raw) {
    return null;
  }
  const candidates = [raw, ...raw.split(/\r?\n/g).map((line) => line.trim()).filter(Boolean)];
  for (let i = candidates.length - 1; i >= 0; i -= 1) {
    const candidate = candidates[i];
    if (!candidate.startsWith("{")) {
      continue;
    }
    try {
      const parsed = JSON.parse(candidate) as unknown;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>;
      }
    } catch {
      // ignore
    }
  }
  return null;
}

function trimPreviewText(value: string, maxChars: number) {
  const safe = Math.max(40, Math.min(6_000, Math.trunc(maxChars)));
  const compact = value.replace(/\s+/g, " ").trim();
  if (!compact) {
    return "";
  }
  if (compact.length <= safe) {
    return compact;
  }
  return `${compact.slice(0, safe - 3)}...`;
}

function trimSlugForPath(value: string, maxChars: number, fallback: string) {
  const safeMax = Math.max(4, Math.min(120, Math.trunc(maxChars)));
  const slug = toSignatureSlug(value).slice(0, safeMax);
  return slug || fallback;
}

function summarizeToolResultPreview(toolName: string, result: unknown, maxChars: number) {
  const errorHeadline = firstMeaningfulLine(extractToolErrorText(result));
  if (errorHeadline) {
    return trimPreviewText(errorHeadline, maxChars);
  }

  const r = result && typeof result === "object" ? (result as any) : null;
  const content = Array.isArray(r?.content) ? r.content : [];
  for (const item of content) {
    const text =
      item && typeof item === "object" && typeof (item as any).text === "string"
        ? String((item as any).text).trim()
        : "";
    if (text) {
      return trimPreviewText(text, maxChars);
    }
  }

  const detailsMessage = typeof r?.details?.message === "string" ? String(r.details.message).trim() : "";
  if (detailsMessage) {
    return trimPreviewText(detailsMessage, maxChars);
  }

  const serialized = safeJsonStringify(result);
  if (serialized) {
    return trimPreviewText(serialized, maxChars);
  }

  return trimPreviewText(`${toolName} result`, maxChars);
}

type ToolResultQuarantineOutcome = {
  message: unknown;
  sourceChars: number;
  artifactRelPath?: string;
  writeError?: string;
};

function maybeQuarantineToolResultForPersistence(params: {
  workspaceDir: string;
  rawCfg: BrainAutoRecallConfig;
  sessionKey: string;
  toolName: string;
  toolCallId?: string;
  message: unknown;
  logger?: { debug?: (message: string) => void };
}): ToolResultQuarantineOutcome | null {
  const enabled =
    typeof params.rawCfg.toolResultQuarantineEnabled === "boolean"
      ? params.rawCfg.toolResultQuarantineEnabled
      : DEFAULT_TOOL_RESULT_QUARANTINE_ENABLED;
  if (!enabled) {
    return null;
  }

  const maxChars = clampInt(
    params.rawCfg.toolResultQuarantineMaxChars,
    2_000,
    500_000,
    DEFAULT_TOOL_RESULT_QUARANTINE_MAX_CHARS,
  );
  const previewChars = clampInt(
    params.rawCfg.toolResultQuarantinePreviewChars,
    80,
    2_000,
    DEFAULT_TOOL_RESULT_QUARANTINE_PREVIEW_CHARS,
  );

  const serialized = safeJsonStringify(params.message);
  const sourceChars = serialized.length;
  if (sourceChars <= maxChars) {
    return null;
  }

  const capturedAt = nowIso();
  const dayStamp = capturedAt.slice(0, 10);
  const stampToken = capturedAt.replace(/[.:]/g, "-");
  const sessionSlug = trimSlugForPath(params.sessionKey, 48, "no-session");
  const toolSlug = trimSlugForPath(params.toolName, 40, "tool");
  const callSlug = trimSlugForPath(params.toolCallId ?? "", 24, "no-call");
  const sha = createHash("sha1").update(serialized).digest("hex");
  const shortSha = sha.slice(0, 12);

  const artifactRelPath = `${TOOL_RESULT_QUARANTINE_DIR_REL}/${dayStamp}/${sessionSlug}/${stampToken}-${toolSlug}-${callSlug}-${shortSha}.json`;
  const artifactAbs = toAbsPath(params.workspaceDir, artifactRelPath);

  let writeError = "";
  try {
    fsSync.mkdirSync(path.dirname(artifactAbs), { recursive: true });
    const payload = safeJsonStringify(
      {
        version: 1,
        capturedAt,
        sessionKey: params.sessionKey,
        toolName: params.toolName,
        toolCallId: params.toolCallId ?? undefined,
        originalChars: sourceChars,
        maxPersistChars: maxChars,
        messageSha1: sha,
        message: params.message,
      },
      2,
    );
    fsSync.writeFileSync(artifactAbs, `${payload}\n`, "utf8");
  } catch (err) {
    writeError = String(err);
    params.logger?.debug?.(`[brain-autorecall] tool_result quarantine write failed: ${writeError}`);
  }

  const preview = summarizeToolResultPreview(params.toolName, params.message, previewChars);
  const sourceCharsText = sourceChars.toString();
  const maxCharsText = maxChars.toString();
  const summary = [
    `[tool_result_quarantined] ${params.toolName} output exceeded transcript limit (${sourceCharsText} chars > ${maxCharsText} chars).`,
    writeError ? `Artifact write failed.` : `Artifact: ${artifactRelPath}.`,
    `sha1:${shortSha}.`,
    preview ? `Preview: ${preview}` : "",
    writeError ? `WriteError: ${trimPreviewText(writeError, 180)}.` : "",
  ]
    .filter(Boolean)
    .join(" ");

  const sourceRecord = params.message && typeof params.message === "object" ? (params.message as Record<string, unknown>) : {};
  const transformed: Record<string, unknown> = {
    role: typeof sourceRecord.role === "string" ? sourceRecord.role : "toolResult",
    content: [{ type: "text", text: summary }],
    details: {
      quarantined: true,
      artifactPath: writeError ? undefined : artifactRelPath,
      artifactWriteError: writeError || undefined,
      sourceChars,
      maxPersistChars: maxChars,
      messageSha1: shortSha,
      preview,
    },
  };

  for (const key of ["toolCallId", "toolUseId", "name", "status"] as const) {
    const value = sourceRecord[key];
    if (typeof value === "string" && value.trim()) {
      transformed[key] = value;
    }
  }
  if (typeof transformed.toolCallId !== "string" && params.toolCallId) {
    transformed.toolCallId = params.toolCallId;
  }
  if (typeof sourceRecord.isError === "boolean") {
    transformed.isError = sourceRecord.isError;
  }
  if (typeof sourceRecord.error === "string" && sourceRecord.error.trim()) {
    transformed.error = trimPreviewText(sourceRecord.error, 240);
  }

  return {
    message: transformed,
    sourceChars,
    artifactRelPath: writeError ? undefined : artifactRelPath,
    writeError: writeError || undefined,
  };
}

function missingBinaryNameFromError(errorText: string) {
  const win = /The term '([^']+)' is not recognized/i.exec(errorText);
  if (win?.[1]) {
    return toSignatureSlug(win[1]);
  }
  const posix = /(?:^|\n)\s*([A-Za-z0-9._-]+):\s*command not found/i.exec(errorText);
  if (posix?.[1]) {
    return toSignatureSlug(posix[1]);
  }
  return "";
}

function inferFailureSignatureEvent(toolName: string, params: Record<string, unknown>, result: unknown) {
  const errorText = extractToolErrorText(result);
  if (!isToolResultFailure(toolName, result, errorText)) {
    return null;
  }

  if (toolName === "exec") {
    const command = extractExecCommand(params);
    const lowerError = errorText.toLowerCase();

    if (
      isPowerShellPythonHeredocCommand(command) ||
      /missing file specification after redirection operator|the '<' operator is reserved for future use/i.test(lowerError)
    ) {
      return {
        signature: "exec.windows.powershell.python-heredoc",
        toolName,
        category: "shell_syntax",
        title: "Bash heredoc used in PowerShell",
        fixHint: "Use python -c \"...\" or write a temporary .py file when running through PowerShell.",
        action: "block" as SignatureAction,
        sample: command || firstMeaningfulLine(errorText),
        outcome: "failure" as SignatureOutcome,
      };
    }

    const missingBin = missingBinaryNameFromError(errorText);
    if (missingBin) {
      const binLabel = missingBin === "" ? "command" : missingBin;
      return {
        signature: `exec.missing-binary.${missingBin}`,
        toolName,
        category: "dependency",
        title: `${binLabel} is missing on PATH`,
        fixHint: `Verify with Get-Command ${binLabel} (Windows) or which ${binLabel} (POSIX), then install/add it to PATH before retrying.`,
        action: "preflight_binary" as SignatureAction,
        sample: command || firstMeaningfulLine(errorText),
        outcome: "failure" as SignatureOutcome,
      };
    }

    if (/\b(parsererror|unexpected token|missing argument|missing variable|terminator)\b/i.test(errorText)) {
      return {
        signature: "exec.shell.parse-error",
        toolName,
        category: "shell_syntax",
        title: "Shell parsing failure",
        fixHint: "Use shell-native syntax for the current runtime and avoid long fragile one-liners.",
        action: "none" as SignatureAction,
        sample: command || firstMeaningfulLine(errorText),
        outcome: "failure" as SignatureOutcome,
      };
    }
  }

  const headline = firstMeaningfulLine(errorText) || `${toolName} failed`;
  const hash = createHash("sha1").update(`${toolName}|${headline.toLowerCase()}`).digest("hex").slice(0, 10);
  return {
    signature: `tool.${toSignatureSlug(toolName)}.error.${hash}`,
    toolName,
    category: "tool_error",
    title: `${toolName} error pattern`,
    fixHint: "Inspect stderr/details and adjust arguments, environment, or command structure before retrying.",
    action: "none" as SignatureAction,
    sample: headline,
    outcome: "failure" as SignatureOutcome,
  };
}

function inferSuccessSignatureEvents(
  toolName: string,
  params: Record<string, unknown>,
  result: unknown,
  sessionPolicies: Record<string, SignatureEntry>,
) {
  const out: Array<Omit<SignatureEvent, "sessionKey" | "at">> = [];
  const errorText = extractToolErrorText(result);
  if (isToolResultFailure(toolName, result, errorText)) {
    return out;
  }

  if (toolName === "read") {
    const hasPath = typeof params.path === "string" && params.path.trim().length > 0;
    const hasFilePath = typeof params.file_path === "string" && params.file_path.trim().length > 0;
    if (!hasPath && hasFilePath) {
      out.push({
        signature: "read.alias.file_path",
        toolName,
        category: "compat",
        title: "read used file_path alias",
        fixHint: "Prefer canonical path for read/write/edit tool calls.",
        action: "none",
        sample: params.file_path as string,
        outcome: "success",
      });
    }
    return out;
  }

  if (toolName === "exec") {
    const command = extractExecCommand(params);
    if (isPowerShellPythonHeredocCommand(command) && sessionPolicies["exec.windows.powershell.python-heredoc"]) {
      out.push({
        signature: "exec.windows.powershell.python-heredoc",
        toolName,
        category: "shell_syntax",
        title: "Bash heredoc used in PowerShell",
        fixHint: "Use python -c \"...\" or write a temporary .py file when running through PowerShell.",
        action: "block",
        sample: command,
        outcome: "success",
      });
    }
    const bin = extractExecBinaryName(command);
    if (bin) {
      const sig = `exec.missing-binary.${bin}`;
      if (sessionPolicies[sig]) {
        out.push({
          signature: sig,
          toolName,
          category: "dependency",
          title: `${bin} is missing on PATH`,
          fixHint: `Verify with Get-Command ${bin} (Windows) or which ${bin} (POSIX), then install/add it to PATH before retrying.`,
          action: "preflight_binary",
          sample: command,
          outcome: "success",
        });
      }
    }
  }

  return out;
}

function defaultSignatureState(): SignatureStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    entries: {},
  };
}

async function loadSignatureState(workspaceDir: string): Promise<SignatureStateV1> {
  const abs = toAbsPath(workspaceDir, ERROR_SIGNATURES_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && parsed.version === 1 && typeof parsed.entries === "object") {
      const normalizedEntries: Record<string, SignatureEntry> = {};
      for (const [key, value] of Object.entries(parsed.entries ?? {})) {
        if (!value || typeof value !== "object") {
          continue;
        }
        const current = value as any;
        const signatureRaw = typeof current.signature === "string" && current.signature.trim() ? current.signature : key;
        const signature = signatureRaw.trim();
        if (!signature) {
          continue;
        }

        const updatedAt = typeof current.updatedAt === "string" && current.updatedAt.trim() ? current.updatedAt : nowIso();
        const statsRaw = current.stats && typeof current.stats === "object" ? current.stats : {};

        const stats: SignatureStats = {
          firstSeenAt:
            typeof statsRaw.firstSeenAt === "string" && statsRaw.firstSeenAt.trim() ? statsRaw.firstSeenAt : updatedAt,
          lastSeenAt: typeof statsRaw.lastSeenAt === "string" && statsRaw.lastSeenAt.trim() ? statsRaw.lastSeenAt : updatedAt,
          totalHits: clampInt(statsRaw.totalHits, 0, 1_000_000_000, 0),
          failureHits: clampInt(statsRaw.failureHits, 0, 1_000_000_000, 0),
          blockedHits: clampInt(statsRaw.blockedHits, 0, 1_000_000_000, 0),
          successHits: clampInt(statsRaw.successHits, 0, 1_000_000_000, 0),
          consecutiveFailures: clampInt(statsRaw.consecutiveFailures, 0, 1_000_000_000, 0),
          consecutiveSuccesses: clampInt(statsRaw.consecutiveSuccesses, 0, 1_000_000_000, 0),
          uniqueSessionKeys: compactUniqueSessionKeys(
            Array.isArray(statsRaw.uniqueSessionKeys)
              ? statsRaw.uniqueSessionKeys
                .map((v: unknown) => (typeof v === "string" ? v.trim() : ""))
                .filter(Boolean)
              : [],
          ),
        };

        const policyLevel = normalizePolicyLevel(current.policy?.level ?? current.policyLevel);
        const policy: SignaturePolicyState = {
          version: 1,
          level: policyLevel,
          confidence: clampConfidence(current.policy?.confidence, defaultPolicyConfidence(policyLevel)),
          promotedAt: typeof current.policy?.promotedAt === "string" ? current.policy.promotedAt : undefined,
          demotedAt: typeof current.policy?.demotedAt === "string" ? current.policy.demotedAt : undefined,
          lastTransitionAt: typeof current.policy?.lastTransitionAt === "string" ? current.policy.lastTransitionAt : undefined,
          holdUntil: typeof current.policy?.holdUntil === "string" ? current.policy.holdUntil : undefined,
          cooldownUntil: typeof current.policy?.cooldownUntil === "string" ? current.policy.cooldownUntil : undefined,
        };

        normalizedEntries[signature] = {
          signature,
          toolName: typeof current.toolName === "string" && current.toolName.trim() ? current.toolName : "unknown",
          category: typeof current.category === "string" && current.category.trim() ? current.category : "tool_error",
          title: typeof current.title === "string" && current.title.trim() ? current.title : `${signature} pattern`,
          fixHint:
            typeof current.fixHint === "string" && current.fixHint.trim()
              ? current.fixHint
              : "Inspect failure details and adjust the invocation before retrying.",
          action:
            current.action === "block" || current.action === "preflight_binary" || current.action === "none"
              ? current.action
              : "none",
          policyLevel,
          policyReason: typeof current.policyReason === "string" ? current.policyReason : undefined,
          policy,
          sample: typeof current.sample === "string" ? trimSampleText(current.sample) : undefined,
          stats,
          updatedAt,
        };
      }

      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        entries: normalizedEntries,
      };
    }
  } catch {
    // ignore
  }
  return defaultSignatureState();
}

async function writeSignatureState(workspaceDir: string, state: SignatureStateV1) {
  const abs = toAbsPath(workspaceDir, ERROR_SIGNATURES_REL);
  const next = { ...state, updatedAt: nowIso() };
  await atomicWriteJson(abs, next);
}

async function appendSignatureEvents(workspaceDir: string, events: SignatureEvent[]) {
  if (events.length === 0) {
    return;
  }
  const abs = toAbsPath(workspaceDir, ERROR_EVENTS_REL);
  await fs.mkdir(path.dirname(abs), { recursive: true });
  const payload = `${events.map((e) => JSON.stringify(e)).join("\n")}\n`;
  await fs.appendFile(abs, payload, "utf8");
}

async function appendPolicyTransitions(workspaceDir: string, transitions: PolicyTransition[]) {
  if (transitions.length === 0) {
    return;
  }
  const abs = toAbsPath(workspaceDir, ERROR_POLICY_TRANSITIONS_REL);
  await fs.mkdir(path.dirname(abs), { recursive: true });
  const payload = `${transitions.map((e) => JSON.stringify(e)).join("\n")}\n`;
  await fs.appendFile(abs, payload, "utf8");
}

function policyLevelForFailures(failures: number, thresholds: SignatureThresholds): PolicyLevel {
  if (failures >= thresholds.enforceAfter) {
    return "enforce";
  }
  if (failures >= thresholds.preflightAfter) {
    return "preflight";
  }
  if (failures >= thresholds.suggestAfter) {
    return "suggest";
  }
  return "observe";
}

function compactUniqueSessionKeys(keys: string[]) {
  return Array.from(new Set(keys.filter(Boolean))).slice(-40);
}

function countPolicyLevels(entries: Record<string, SignatureEntry>) {
  let suggestCount = 0;
  let preflightCount = 0;
  let enforceCount = 0;
  for (const entry of Object.values(entries)) {
    const level = policyLevelFromEntry(entry);
    if (level === "suggest") {
      suggestCount += 1;
    } else if (level === "preflight") {
      preflightCount += 1;
    } else if (level === "enforce") {
      enforceCount += 1;
    }
  }
  return { suggestCount, preflightCount, enforceCount };
}

function applySignatureEventToState(
  state: SignatureStateV1,
  event: SignatureEvent,
  thresholds: SignatureThresholds,
): { entry: SignatureEntry; transitions: PolicyTransition[] } {
  const existing = state.entries[event.signature];
  const prev = existing?.stats;

  const stats: SignatureStats = {
    firstSeenAt: prev?.firstSeenAt ?? event.at,
    lastSeenAt: event.at,
    totalHits: (prev?.totalHits ?? 0) + 1,
    failureHits: prev?.failureHits ?? 0,
    blockedHits: prev?.blockedHits ?? 0,
    successHits: prev?.successHits ?? 0,
    consecutiveFailures: prev?.consecutiveFailures ?? 0,
    consecutiveSuccesses: prev?.consecutiveSuccesses ?? 0,
    uniqueSessionKeys: compactUniqueSessionKeys([...(prev?.uniqueSessionKeys ?? []), event.sessionKey]),
  };

  if (event.outcome === "success") {
    stats.successHits += 1;
    stats.consecutiveFailures = 0;
    stats.consecutiveSuccesses += 1;
  } else if (event.outcome === "blocked") {
    stats.blockedHits += 1;
    stats.consecutiveFailures += 1;
    stats.consecutiveSuccesses = 0;
  } else {
    stats.failureHits += 1;
    stats.consecutiveFailures += 1;
    stats.consecutiveSuccesses = 0;
  }

  const previousLevel = policyLevelFromEntry(existing);
  const targetFailureLevel = policyLevelForFailures(stats.consecutiveFailures, thresholds);
  const nowMsRaw = parseIsoMs(event.at);
  const nowMs = Number.isFinite(nowMsRaw) ? nowMsRaw : Date.now();

  const policy = makePolicyState({ existing: existing?.policy, level: previousLevel });
  policy.level = previousLevel;

  const holdUntilMs = parseIsoMs(policy.holdUntil);
  const cooldownUntilMs = parseIsoMs(policy.cooldownUntil);
  const holdActive = Number.isFinite(holdUntilMs) && nowMs < holdUntilMs;
  const cooldownActive = Number.isFinite(cooldownUntilMs) && nowMs < cooldownUntilMs;
  const demotedAtMs = parseIsoMs(policy.demotedAt);
  const promotedAtMs = parseIsoMs(policy.promotedAt);
  const cooldownFromDemotion =
    Number.isFinite(demotedAtMs) && (!Number.isFinite(promotedAtMs) || demotedAtMs >= promotedAtMs);

  const transitions: PolicyTransition[] = [];

  const pushTransition = (
    kind: PolicyTransitionKind,
    fromLevel: PolicyLevel,
    toLevel: PolicyLevel,
    reason: string,
    includeTiming = false,
    lagMsSincePromote?: number,
  ) => {
    const lagMs = typeof lagMsSincePromote === "number" && Number.isFinite(lagMsSincePromote)
      ? Math.max(0, Math.trunc(lagMsSincePromote))
      : undefined;
    const transition: PolicyTransition = {
      signature: event.signature,
      sessionKey: event.sessionKey,
      toolName: event.toolName,
      category: event.category,
      action: event.action,
      fromLevel,
      toLevel,
      kind,
      reason,
      confidence: policy.confidence,
      at: event.at,
      holdUntil: includeTiming ? policy.holdUntil : undefined,
      cooldownUntil: includeTiming ? policy.cooldownUntil : undefined,
      lagMsSincePromote: lagMs,
    };
    transition.id = policyTransitionStableId(transition);
    transitions.push(transition);
  };

  if (event.outcome === "success") {
    if (previousLevel !== "observe") {
      const required = POLICY_DEMOTE_SUCCESS_AFTER[previousLevel];
      const notEnoughSuccesses = stats.consecutiveSuccesses < required;
      if (holdActive || cooldownActive || notEnoughSuccesses) {
        const holdReason = holdActive
          ? `minimum_hold_until=${policy.holdUntil}`
          : cooldownActive
            ? `cooldown_until=${policy.cooldownUntil}`
            : `consecutive_successes=${stats.consecutiveSuccesses}/${required}`;
        policy.confidence = clampConfidence(policy.confidence - 0.04, defaultPolicyConfidence(previousLevel));
        pushTransition("hold", previousLevel, previousLevel, `success_observed; ${holdReason}`);
      } else {
        const nextLevel = policyLevelBelow(previousLevel);
        const lagMsSincePromote =
          Number.isFinite(promotedAtMs) && promotedAtMs <= nowMs ? Math.max(0, nowMs - promotedAtMs) : undefined;
        policy.level = nextLevel;
        policy.demotedAt = event.at;
        policy.lastTransitionAt = event.at;
        policy.holdUntil = toIsoIfFinite(nowMs + POLICY_MIN_HOLD_MS[nextLevel]);
        policy.cooldownUntil = toIsoIfFinite(nowMs + POLICY_TRANSITION_COOLDOWN_MS[nextLevel]);
        policy.confidence = clampConfidence(policy.confidence - 0.2, defaultPolicyConfidence(nextLevel));
        stats.consecutiveSuccesses = 0;
        pushTransition(
          "demote",
          previousLevel,
          nextLevel,
          `recovery_successes=${required} reached; failure_target=${targetFailureLevel}`,
          true,
          lagMsSincePromote,
        );
      }
    } else {
      policy.confidence = clampConfidence(policy.confidence - 0.02, defaultPolicyConfidence("observe"));
    }
  } else if (policyLevelRank(targetFailureLevel) > policyLevelRank(previousLevel)) {
    if (cooldownActive && cooldownFromDemotion) {
      policy.confidence = clampConfidence(policy.confidence + 0.03, defaultPolicyConfidence(previousLevel));
      pushTransition(
        "hold",
        previousLevel,
        previousLevel,
        `failure_target=${targetFailureLevel}; cooldown_until=${policy.cooldownUntil}`,
      );
    } else {
      const nextLevel = targetFailureLevel;
      policy.level = nextLevel;
      policy.promotedAt = event.at;
      policy.lastTransitionAt = event.at;
      policy.holdUntil = toIsoIfFinite(nowMs + POLICY_MIN_HOLD_MS[nextLevel]);
      policy.cooldownUntil = toIsoIfFinite(nowMs + POLICY_TRANSITION_COOLDOWN_MS[nextLevel]);
      const rankDelta = Math.max(1, policyLevelRank(nextLevel) - policyLevelRank(previousLevel));
      policy.confidence = clampConfidence(policy.confidence + 0.16 * rankDelta, defaultPolicyConfidence(nextLevel));
      pushTransition(
        "promote",
        previousLevel,
        nextLevel,
        `consecutive_failures=${stats.consecutiveFailures}; thresholds=${thresholds.suggestAfter}/${thresholds.preflightAfter}/${thresholds.enforceAfter}`,
        true,
      );
    }
  } else {
    policy.confidence = clampConfidence(policy.confidence + 0.02, defaultPolicyConfidence(previousLevel));
  }

  const policyLevel = normalizePolicyLevel(policy.level);
  const lastTransition = transitions.length > 0 ? transitions[transitions.length - 1] : undefined;
  const policyReason = `${lastTransition ? `${lastTransition.kind}:${lastTransition.fromLevel}->${lastTransition.toLevel}; ${lastTransition.reason}` : `stable:${policyLevel}`}; confidence=${policy.confidence.toFixed(2)}; fails=${stats.consecutiveFailures}; succ=${stats.consecutiveSuccesses}; thresholds=${thresholds.suggestAfter}/${thresholds.preflightAfter}/${thresholds.enforceAfter}`;

  const nextEntry: SignatureEntry = {
    signature: event.signature,
    toolName: event.toolName,
    category: event.category,
    title: event.title,
    fixHint: event.fixHint,
    action: event.action,
    policyLevel,
    policyReason,
    policy,
    sample: event.sample ?? existing?.sample,
    stats,
    updatedAt: event.at,
  };

  state.entries[event.signature] = nextEntry;
  return { entry: nextEntry, transitions };
}

function trimSignatureState(state: SignatureStateV1, maxEntries: number) {
  const entries = Object.values(state.entries);
  if (entries.length <= maxEntries) {
    return;
  }
  entries.sort((a, b) => {
    const ta = Date.parse(a.stats.lastSeenAt || a.updatedAt || "") || 0;
    const tb = Date.parse(b.stats.lastSeenAt || b.updatedAt || "") || 0;
    if (tb !== ta) {
      return tb - ta;
    }
    return a.signature.localeCompare(b.signature);
  });
  const keep = new Set(entries.slice(0, maxEntries).map((e) => e.signature));
  for (const key of Object.keys(state.entries)) {
    if (!keep.has(key)) {
      delete state.entries[key];
    }
  }
}

function resolveSignatureThresholds(rawCfg: BrainAutoRecallConfig): SignatureThresholds {
  const suggestAfter = clampInt(rawCfg.errorSuggestAfter, 1, 20, DEFAULT_ERROR_SUGGEST_AFTER);
  const preflightAfter = clampInt(rawCfg.errorPreflightAfter, suggestAfter, 30, DEFAULT_ERROR_PREFLIGHT_AFTER);
  const enforceAfter = clampInt(rawCfg.errorEnforceAfter, preflightAfter, 50, DEFAULT_ERROR_ENFORCE_AFTER);
  return { suggestAfter, preflightAfter, enforceAfter };
}

function normalizeSignatureThresholds(input: SignatureThresholds, fallback: SignatureThresholds): SignatureThresholds {
  const suggestAfter = clampInt(input.suggestAfter, 1, 20, fallback.suggestAfter);
  const preflightAfter = clampInt(input.preflightAfter, suggestAfter, 30, Math.max(suggestAfter, fallback.preflightAfter));
  const enforceAfter = clampInt(input.enforceAfter, preflightAfter, 50, Math.max(preflightAfter, fallback.enforceAfter));
  return { suggestAfter, preflightAfter, enforceAfter };
}

function cloneThresholds(value: SignatureThresholds): SignatureThresholds {
  return {
    suggestAfter: value.suggestAfter,
    preflightAfter: value.preflightAfter,
    enforceAfter: value.enforceAfter,
  };
}

function thresholdsEqual(a: SignatureThresholds, b: SignatureThresholds) {
  return a.suggestAfter === b.suggestAfter && a.preflightAfter === b.preflightAfter && a.enforceAfter === b.enforceAfter;
}

async function persistSignatureLearning(
  workspaceDir: string,
  events: SignatureEvent[],
  opts: { thresholds: SignatureThresholds; maxEntries: number },
) {
  if (events.length === 0) {
    return {
      eventsCount: 0,
      touchedCount: 0,
      suggestCount: 0,
      preflightCount: 0,
      enforceCount: 0,
      promotionCount: 0,
      demotionCount: 0,
      holdCount: 0,
      transitions: [] as PolicyTransition[],
    };
  }

  return await withBrainStateLock(workspaceDir, async () => {
    const state = await loadSignatureState(workspaceDir);
    const touched = new Set<string>();
    const transitions: PolicyTransition[] = [];
    for (const event of events) {
      const applied = applySignatureEventToState(state, event, opts.thresholds);
      transitions.push(...applied.transitions);
      touched.add(event.signature);
    }
    trimSignatureState(state, opts.maxEntries);
    await writeSignatureState(workspaceDir, state);
    await appendSignatureEvents(workspaceDir, events);
    await appendPolicyTransitions(workspaceDir, transitions);

    const { suggestCount, preflightCount, enforceCount } = countPolicyLevels(state.entries);
    let promotionCount = 0;
    let demotionCount = 0;
    let holdCount = 0;
    for (const t of transitions) {
      if (t.kind === "promote") {
        promotionCount += 1;
      } else if (t.kind === "demote") {
        demotionCount += 1;
      } else if (t.kind === "hold") {
        holdCount += 1;
      }
    }

    return {
      eventsCount: events.length,
      touchedCount: touched.size,
      suggestCount,
      preflightCount,
      enforceCount,
      promotionCount,
      demotionCount,
      holdCount,
      transitions,
    };
  });
}

async function persistSignatureEventImmediate(
  workspaceDir: string,
  event: SignatureEvent,
  rawCfg: BrainAutoRecallConfig,
  logger?: { debug?: (msg: string) => void },
) {
  try {
    const baselineThresholds = resolveSignatureThresholds(rawCfg);
    const sessionThresholds = policyThresholdsBySession.get(event.sessionKey);
    const thresholds = sessionThresholds ? normalizeSignatureThresholds(sessionThresholds, baselineThresholds) : baselineThresholds;
    const maxEntries = clampInt(rawCfg.errorStateMaxEntries, 50, 2000, DEFAULT_ERROR_STATE_MAX_ENTRIES);
    const summary = await persistSignatureLearning(workspaceDir, [event], {
      thresholds,
      maxEntries,
    });
    if (Array.isArray(summary.transitions) && summary.transitions.length > 0) {
      queuePolicyTransitions(event.sessionKey, summary.transitions);
    }
  } catch (err) {
    logger?.debug?.(`[brain-autorecall] immediate error learning persist failed: ${String(err)}`);
  }
}

function selectPolicyContextEntries(state: SignatureStateV1, query: string, maxItems: number) {
  const qTokens = new Set(extractQueryTokens(query));
  const entries = Object.values(state.entries)
    .filter((e) => policyLevelFromEntry(e) !== "observe")
    .map((e) => {
      let relevance = 0;
      if (qTokens.size > 0) {
        const hay = `${e.signature} ${e.title} ${e.fixHint}`.toLowerCase();
        for (const t of qTokens) {
          if (hay.includes(t)) {
            relevance += 1;
          }
        }
      }
      const levelScore = policyLevelRank(policyLevelFromEntry(e)) * 3;
      const recency = Date.parse(e.stats.lastSeenAt || e.updatedAt || "") || 0;
      return { entry: e, score: levelScore + relevance, recency };
    })
    .sort((a, b) => {
      if (b.score !== a.score) {
        return b.score - a.score;
      }
      if (b.recency !== a.recency) {
        return b.recency - a.recency;
      }
      return a.entry.signature.localeCompare(b.entry.signature);
    })
    .slice(0, Math.max(0, maxItems));
  return entries.map((x) => x.entry);
}

function formatPolicyContext(entries: SignatureEntry[], maxChars: number) {
  if (!entries.length) {
    return "";
  }
  const lines: string[] = ["Operational Policies (auto):"];
  let used = lines[0].length + 1;
  for (const entry of entries) {
    const level = policyLevelFromEntry(entry);
    const line = `- [${level}] ${entry.signature}: ${compactSnippet(entry.fixHint || entry.title)}`;
    if (used + line.length + 1 > maxChars) {
      break;
    }
    lines.push(line);
    used += line.length + 1;
  }
  return lines.length > 1 ? lines.join("\n") : "";
}

function evaluateLearnedExecPolicy(command: string, sessionPolicies: Record<string, SignatureEntry>) {
  if (!command.trim()) {
    return null;
  }

  if (process.platform === "win32" && isPowerShellPythonHeredocCommand(command)) {
    const entry = sessionPolicies["exec.windows.powershell.python-heredoc"];
    if (entry && entry.action === "block" && isPolicyLevelAtLeast(policyLevelFromEntry(entry), "enforce")) {
      return {
        signature: entry.signature,
        category: entry.category,
        title: entry.title,
        fixHint: entry.fixHint,
        action: entry.action,
      };
    }
  }

  const bin = extractExecBinaryName(command);
  if (!bin) {
    return null;
  }
  const sig = `exec.missing-binary.${bin}`;
  const entry = sessionPolicies[sig];
  if (!entry || entry.action !== "preflight_binary") {
    return null;
  }
  if (!isPolicyLevelAtLeast(policyLevelFromEntry(entry), "preflight")) {
    return null;
  }
  if (isCommandAvailableCached(bin)) {
    return null;
  }
  return {
    signature: entry.signature,
    category: entry.category,
    title: entry.title,
    fixHint: entry.fixHint,
    action: entry.action,
  };
}

function isPotentialGatewayLifecycleGatewayToolCall(params: Record<string, unknown>) {
  const raw = JSON.stringify(params).toLowerCase();
  if (!raw || raw === "{}") {
    return false;
  }

  if (/("action"|"op"|"method")\s*:\s*"(restart|stop|shutdown|start|run|install|uninstall|config\.patch|config\.apply)"/.test(raw)) {
    return true;
  }

  return false;
}

function coerceBrainRelPath(value: string) {
  const p = normalizeRelPath(value);
  const lower = p.toLowerCase();
  for (const prefix of ["brain/scratch/", "brain/nodes/", "brain/_state/", "brain/archive/"]) {
    const i = lower.indexOf(prefix);
    if (i !== -1) {
      return p.slice(i);
    }
  }
  return p;
}

function recordScratchAccess(sessionKey: string, relPath: string) {
  if (isBodySessionKey(sessionKey)) {
    return;
  }
  const p = coerceBrainRelPath(relPath);
  if (!p.startsWith("brain/scratch/") || isExcludedRecallPath(p)) {
    return;
  }
  const set = pendingScratchAccessBySession.get(sessionKey) ?? new Set<string>();
  set.add(p);
  pendingScratchAccessBySession.set(sessionKey, set);
}

function recordScratchWrite(sessionKey: string, relPath: string) {
  if (isBodySessionKey(sessionKey)) {
    return;
  }
  const p = coerceBrainRelPath(relPath);
  if (!p.startsWith("brain/scratch/") || isExcludedRecallPath(p)) {
    return;
  }
  const set = pendingScratchWritesBySession.get(sessionKey) ?? new Set<string>();
  set.add(p);
  pendingScratchWritesBySession.set(sessionKey, set);
}

function clampNumber(value: unknown, min: number, max: number, fallback: number): number {
  const n = typeof value === "number" ? value : Number.NaN;
  if (!Number.isFinite(n)) {
    return fallback;
  }
  return Math.min(max, Math.max(min, n));
}

function clampInt(value: unknown, min: number, max: number, fallback: number): number {
  const n = typeof value === "number" ? Math.trunc(value) : Number.NaN;
  if (!Number.isFinite(n)) {
    return fallback;
  }
  return Math.min(max, Math.max(min, n));
}

function normalizeProvider(value: unknown): string {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

function nowIso() {
  return new Date().toISOString();
}

function resolveWorkspaceDir(api: any, ctx: { workspaceDir?: string } | undefined): string {
  const fromCtx = typeof ctx?.workspaceDir === "string" ? ctx.workspaceDir.trim() : "";
  if (fromCtx) {
    return fromCtx;
  }
  const fromCfg = api?.config?.agents?.defaults?.workspace;
  if (typeof fromCfg === "string" && fromCfg.trim()) {
    return fromCfg.trim();
  }
  return process.cwd();
}

function toAbsPath(workspaceDir: string, relPath: string) {
  const parts = relPath.split("/").filter(Boolean);
  return path.join(workspaceDir, ...parts);
}

function isExcludedRecallPath(relPath: string) {
  const p = relPath.replaceAll("\\", "/");
  if (!p) {
    return true;
  }
  if (p.startsWith("brain/_state/") || p.startsWith("brain/archive/")) {
    return true;
  }
  if (p.endsWith("/_TEMPLATE.md") || p.endsWith("/README.md") || p === "brain/README.md") {
    return true;
  }
  if (p.includes("/._") || p.includes("/.git/")) {
    return true;
  }
  return false;
}

function pathTier(relPath: string) {
  if (relPath.startsWith("brain/nodes/")) {
    return 3;
  }
  if (relPath.startsWith("brain/scratch/")) {
    return 2;
  }
  if (relPath === "MEMORY.md" || relPath.startsWith("memory/")) {
    return 1;
  }
  return 0;
}

function shouldRunLexical(query: string) {
  if (query.length <= 32) {
    return true;
  }
  // Heuristic: token-ish queries benefit from exact match.
  return /[0-9_=/\\.:#-]/.test(query);
}

async function listMarkdownFiles(absDir: string, relPrefix: string, out: string[], limit: number) {
  if (out.length >= limit) {
    return;
  }
  let entries: Array<fsSync.Dirent> = [];
  try {
    entries = await fs.readdir(absDir, { withFileTypes: true });
  } catch {
    return;
  }
  // Ensure deterministic traversal order across platforms/filesystems.
  entries.sort((a, b) => a.name.localeCompare(b.name));
  for (const ent of entries) {
    if (out.length >= limit) {
      return;
    }
    const name = ent.name;
    if (!name || name === ".git" || name === "node_modules") {
      continue;
    }
    const abs = path.join(absDir, name);
    const rel = `${relPrefix}/${name}`.replaceAll("\\", "/");
    if (ent.isDirectory()) {
      if (name.startsWith(".") || name === "_state" || name === "archive") {
        continue;
      }
      await listMarkdownFiles(abs, rel, out, limit);
      continue;
    }
    if (!ent.isFile()) {
      continue;
    }
    if (!name.toLowerCase().endsWith(".md")) {
      continue;
    }
    out.push(rel.replaceAll("\\", "/"));
  }
}

function extractSnippet(text: string, index: number, maxLen: number) {
  const start = Math.max(0, index - Math.floor(maxLen / 2));
  const end = Math.min(text.length, start + maxLen);
  const raw = text.slice(start, end);
  return raw.replace(/\s+/g, " ").trim();
}

function lineNumberAt(text: string, index: number) {
  // 1-based
  return text.slice(0, Math.max(0, index)).split("\n").length;
}

// --- Brain index (lexical + graph) ---

const BRAIN_STATE_LOCK_REL = "brain/_state/.lock";
const BRAIN_INDEX_REL = "brain/_state/brain.index.json";
const BRAIN_BACKLINKS_REL = "brain/_state/backlinks.json";

const DEFAULT_INDEX_RECONCILE_MINUTES = 15;
const DEFAULT_INDEX_MAX_DIRTY_PER_RUN = 60;
const DEFAULT_INDEX_FILE_LIMIT = 5000;

const DEFAULT_LEXICAL_MAX_CANDIDATES = 120;
const DEFAULT_LEXICAL_MAX_READS = 12;

type IndexedEdge = {
  type: string;
  to: string;
  weight: number;
  source: "frontmatter" | "derived" | "hierarchy";
};

type IndexedFile = {
  relPath: string;
  id: string;
  pathId: string;
  rawId?: string;
  tier: number;
  depth: number;
  mtimeMs: number;
  size: number;
  title?: string;
  kind?: string;
  status?: string;
  scope?: string;
  tags?: string[];
  confidence?: number;
  sources?: string[];
  summary?: string;
  tokenHashes: string[];
  edgesOut: IndexedEdge[];
};

type BrainIndexV1 = {
  version: 1;
  updatedAt: string;
  roots: string[];
  lastReconcileAt?: string;
  dirtyQueue: string[];
  files: Record<string, IndexedFile>;
  byId: Record<string, string>; // id -> relPath (canonical)
  byPath: Record<string, string>; // relPath -> id
  inverted: Record<string, string[]>; // tokenHash -> relPaths
  edgesByFrom: Record<string, IndexedEdge[]>; // fromId -> edges
  childrenByParent: Record<string, string[]>; // parentId -> childIds
};

type BacklinksV1 = {
  version: 1;
  updatedAt: string;
  inbound: Record<string, Array<{ from: string; type: string; weight: number; source: string }>>;
};

type ParsedFrontmatter = {
  id?: string;
  title?: string;
  kind?: string;
  status?: string;
  scope?: string;
  tags?: string[];
  confidence?: number;
  sources?: string[];
  supersedes?: string[];
  superseded_by?: string[];
  links?: Array<{ type?: string; to?: string }>;
};

function sleep(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

function asErrno(err: unknown) {
  if (!err || typeof err !== "object") {
    return null;
  }
  const anyErr = err as any;
  const code = typeof anyErr.code === "string" ? anyErr.code : "";
  return code ? { code } : null;
}

async function withBrainStateLock<T>(workspaceDir: string, fn: () => Promise<T>): Promise<T> {
  const lockAbs = toAbsPath(workspaceDir, BRAIN_STATE_LOCK_REL);
  await fs.mkdir(path.dirname(lockAbs), { recursive: true });

  const start = Date.now();
  const maxWaitMs = 8000;
  const staleMs = 60_000;

  // Attempt to acquire a best-effort lock.
  // If the lock file is stale, we remove it.
  while (true) {
    try {
      const fh = await fs.open(lockAbs, "wx");
      try {
        await fh.writeFile(`${JSON.stringify({ pid: process.pid, at: nowIso() })}\n`, "utf8");
      } catch {
        // ignore
      }
      try {
        return await fn();
      } finally {
        try {
          await fh.close();
        } catch {
          // ignore
        }
        await fs.unlink(lockAbs).catch(() => undefined);
      }
    } catch (err) {
      const e = asErrno(err);
      if (e?.code !== "EEXIST") {
        throw err;
      }
      try {
        const st = await fs.stat(lockAbs);
        if (Date.now() - st.mtimeMs > staleMs) {
          await fs.unlink(lockAbs).catch(() => undefined);
          continue;
        }
      } catch {
        // If we can't stat, just retry.
      }
      if (Date.now() - start > maxWaitMs) {
        // Last resort: proceed without the lock.
        return await fn();
      }
      await sleep(40 + Math.floor(Math.random() * 60));
    }
  }
}

async function atomicWriteText(absTarget: string, text: string) {
  await fs.mkdir(path.dirname(absTarget), { recursive: true });
  const tmp = `${absTarget}.tmp.${process.pid}.${Date.now()}`;
  await fs.writeFile(tmp, text, "utf8");
  try {
    await fs.rename(tmp, absTarget);
  } catch (err) {
    const e = asErrno(err);
    if (e?.code === "EEXIST") {
      await fs.unlink(absTarget).catch(() => undefined);
      await fs.rename(tmp, absTarget);
      return;
    }
    throw err;
  }
}

async function atomicWriteJson(absTarget: string, value: unknown) {
  await atomicWriteText(absTarget, `${JSON.stringify(value, null, 2)}\n`);
}

function defaultBrainIndex(): BrainIndexV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    roots: ["brain/nodes", "brain/scratch"],
    dirtyQueue: [],
    files: {},
    byId: {},
    byPath: {},
    inverted: {},
    edgesByFrom: {},
    childrenByParent: {},
  };
}

function defaultBacklinks(): BacklinksV1 {
  return { version: 1, updatedAt: nowIso(), inbound: {} };
}

async function loadBrainIndex(workspaceDir: string): Promise<BrainIndexV1> {
  const abs = toAbsPath(workspaceDir, BRAIN_INDEX_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && parsed.version === 1 && typeof parsed.files === "object") {
      return parsed as BrainIndexV1;
    }
  } catch {
    // ignore
  }
  return defaultBrainIndex();
}

async function loadBacklinks(workspaceDir: string): Promise<BacklinksV1> {
  const abs = toAbsPath(workspaceDir, BRAIN_BACKLINKS_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && parsed.version === 1 && typeof parsed.inbound === "object") {
      return parsed as BacklinksV1;
    }
  } catch {
    // ignore
  }
  return defaultBacklinks();
}

function stripMdExt(p: string) {
  return p.toLowerCase().endsWith(".md") ? p.slice(0, -3) : p;
}

function derivePathId(relPath: string) {
  const p = relPath.replaceAll("\\", "/");
  if (p.startsWith("brain/nodes/")) {
    return stripMdExt(p.slice("brain/nodes/".length));
  }
  if (p.startsWith("brain/scratch/")) {
    return stripMdExt(p.slice("brain/scratch/".length));
  }
  return stripMdExt(p);
}

function normalizeIdRef(value: string) {
  const raw = typeof value === "string" ? value.trim() : "";
  if (!raw) {
    return "";
  }
  const noAnchor = raw.split("#")[0] ?? "";
  const p = normalizeRelPath(noAnchor);
  const lower = p.toLowerCase();
  for (const prefix of ["brain/nodes/", "brain/scratch/"]) {
    const i = lower.indexOf(prefix);
    if (i !== -1) {
      const rest = p.slice(i + prefix.length);
      return stripMdExt(rest);
    }
  }
  return stripMdExt(p.replace(/^\/+/, ""));
}

function canonicalizeNodeId(relPath: string, frontmatterId: string | undefined) {
  const pathId = derivePathId(relPath);
  const raw = typeof frontmatterId === "string" ? frontmatterId.trim() : "";
  if (!raw) {
    return { id: pathId, rawId: undefined, pathId };
  }
  const id = normalizeIdRef(raw);
  if (!id) {
    return { id: pathId, rawId: raw, pathId };
  }
  if (id.toLowerCase().startsWith("scratch/")) {
    return { id: pathId, rawId: raw, pathId };
  }
  return { id, rawId: raw, pathId };
}

function idDepth(id: string) {
  const p = id.replaceAll("\\", "/").replace(/^\/+/, "");
  return p ? p.split("/").filter(Boolean).length : 0;
}

function parentIdOf(id: string) {
  const p = id.replaceAll("\\", "/").replace(/^\/+/, "");
  const parts = p.split("/").filter(Boolean);
  if (parts.length <= 1) {
    return "";
  }
  return parts.slice(0, -1).join("/");
}

function unquoteYamlScalar(value: string) {
  const v = value.trim();
  if (!v) {
    return "";
  }
  if (v.startsWith('"') && v.endsWith('"')) {
    try {
      return JSON.parse(v);
    } catch {
      return v.slice(1, -1);
    }
  }
  if (v.startsWith("'") && v.endsWith("'")) {
    return v.slice(1, -1);
  }
  return v;
}

function parseInlineList(value: string) {
  const v = value.trim();
  if (!v.startsWith("[") || !v.endsWith("]")) {
    return null as string[] | null;
  }
  const inner = v.slice(1, -1).trim();
  if (!inner) {
    return [];
  }
  return inner
    .split(",")
    .map((s) => unquoteYamlScalar(s))
    .map((s) => s.trim())
    .filter(Boolean);
}

function parseListBlock(lines: string[], startIndex: number) {
  const out: string[] = [];
  let i = startIndex;
  while (i < lines.length) {
    const line = lines[i] ?? "";
    if (!/^\s+/.test(line)) {
      break;
    }
    const t = line.trim();
    if (t.startsWith("-")) {
      const v = t.slice(1).trim();
      if (v) {
        out.push(unquoteYamlScalar(v));
      }
    }
    i++;
  }
  return { list: out, nextIndex: i };
}

function parseLinksBlock(lines: string[], startIndex: number) {
  const links: Array<{ type?: string; to?: string }> = [];
  let i = startIndex;
  while (i < lines.length) {
    const line = lines[i] ?? "";
    if (!/^\s+/.test(line)) {
      break;
    }
    const t = line.trim();
    if (t.startsWith("-")) {
      const item: Record<string, string> = {};
      const after = t.slice(1).trim();
      if (after) {
        const m = /^([A-Za-z0-9_-]+)\s*:\s*(.*)$/.exec(after);
        if (m) {
          item[m[1].toLowerCase()] = unquoteYamlScalar(m[2] ?? "");
        }
      }
      i++;
      while (i < lines.length) {
        const sub = lines[i] ?? "";
        if (!/^\s+/.test(sub)) {
          break;
        }
        const st = sub.trim();
        if (st.startsWith("-")) {
          break;
        }
        const m = /^([A-Za-z0-9_-]+)\s*:\s*(.*)$/.exec(st);
        if (m) {
          item[m[1].toLowerCase()] = unquoteYamlScalar(m[2] ?? "");
        }
        i++;
      }
      links.push({ type: item.type, to: item.to });
      continue;
    }
    i++;
  }
  return { links, nextIndex: i };
}

function parseFrontmatter(text: string): { fm: ParsedFrontmatter; body: string } {
  const normalized = normalizeNewlines(text);
  const m = /^---\n([\s\S]*?)\n---\n?/.exec(normalized);
  if (!m) {
    return { fm: {}, body: normalized };
  }
  const fmText = m[1] ?? "";
  const body = normalized.slice((m[0] ?? "").length);
  const lines = fmText.split("\n");
  const fm: ParsedFrontmatter = {};

  let i = 0;
  while (i < lines.length) {
    const line = lines[i] ?? "";
    const t = line.trim();
    if (!t || t.startsWith("#")) {
      i++;
      continue;
    }
    const mk = /^([A-Za-z0-9_-]+)\s*:\s*(.*)$/.exec(line);
    if (!mk) {
      i++;
      continue;
    }
    const key = (mk[1] ?? "").trim().toLowerCase();
    const rest = (mk[2] ?? "").trim();

    const parseInlineStringList = (value: string) => {
      const inline = parseInlineList(value);
      if (inline) {
        return inline;
      }
      const single = unquoteYamlScalar(value);
      return single ? [single] : [];
    };

    if (!rest) {
      if (key === "links") {
        const parsed = parseLinksBlock(lines, i + 1);
        fm.links = parsed.links;
        i = parsed.nextIndex;
        continue;
      }
      if (key === "tags" || key === "sources" || key === "supersedes" || key === "superseded_by") {
        const parsed = parseListBlock(lines, i + 1);
        (fm as any)[key] = parsed.list;
        i = parsed.nextIndex;
        continue;
      }
      // Unknown block value: skip indented lines.
      i++;
      while (i < lines.length && /^\s+/.test(lines[i] ?? "")) {
        i++;
      }
      continue;
    }

    if (key === "id") {
      fm.id = unquoteYamlScalar(rest);
      i++;
      continue;
    }
    if (key === "title") {
      fm.title = unquoteYamlScalar(rest);
      i++;
      continue;
    }
    if (key === "kind") {
      fm.kind = unquoteYamlScalar(rest);
      i++;
      continue;
    }
    if (key === "status") {
      fm.status = unquoteYamlScalar(rest);
      i++;
      continue;
    }
    if (key === "scope") {
      fm.scope = unquoteYamlScalar(rest);
      i++;
      continue;
    }
    if (key === "confidence") {
      const n = Number(rest);
      fm.confidence = Number.isFinite(n) ? n : undefined;
      i++;
      continue;
    }
    if (key === "tags" || key === "sources" || key === "supersedes" || key === "superseded_by") {
      (fm as any)[key] = parseInlineStringList(rest);
      i++;
      continue;
    }

    i++;
  }

  // Normalize known array fields.
  fm.tags = Array.isArray(fm.tags) ? fm.tags.filter(Boolean) : undefined;
  fm.sources = Array.isArray(fm.sources) ? fm.sources.filter(Boolean) : undefined;
  fm.supersedes = Array.isArray(fm.supersedes) ? fm.supersedes.filter(Boolean) : undefined;
  fm.superseded_by = Array.isArray(fm.superseded_by) ? fm.superseded_by.filter(Boolean) : undefined;
  fm.links = Array.isArray(fm.links) ? fm.links : undefined;

  return { fm, body };
}

function compactText(value: string, maxLen: number) {
  const s = value
    .replace(/\s+/g, " ")
    .replace(/^#\s+/gm, "")
    .trim();
  if (!s) {
    return "";
  }
  if (s.length <= maxLen) {
    return s;
  }
  return `${s.slice(0, Math.max(0, maxLen - 3))}...`;
}

const STOP_WORDS = new Set([
  "the",
  "and",
  "for",
  "with",
  "this",
  "that",
  "from",
  "into",
  "when",
  "where",
  "what",
  "why",
  "how",
  "you",
  "your",
  "about",
  "then",
  "also",
  "like",
]);

const TOKEN_RE = /[A-Za-z0-9][A-Za-z0-9/_\-.]{2,}/g;

function isProbablySecretToken(token: string) {
  const t = token.trim();
  if (!t) {
    return false;
  }
  if (/^sk-[a-z0-9]{10,}$/i.test(t)) {
    return true;
  }
  if (/^[a-f0-9]{32,}$/i.test(t)) {
    return true;
  }
  if (/^[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}$/.test(t)) {
    return true;
  }
  return false;
}

function hashToken(token: string) {
  return createHash("sha1").update(token).digest("hex").slice(0, 16);
}

function addTokensFromText(out: Set<string>, text: string, opts: { allowNaturalWords: boolean }) {
  const matches = text.match(TOKEN_RE) ?? [];
  for (const raw of matches) {
    const original = raw.trim();
    if (!original) {
      continue;
    }
    if (isProbablySecretToken(original)) {
      continue;
    }
    const lower = original.toLowerCase();
    if (lower.length < 3) {
      continue;
    }
    if (STOP_WORDS.has(lower)) {
      continue;
    }
    if (!opts.allowNaturalWords) {
      const looksHard = /[0-9_\/\-.]/.test(original) || /[A-Z]/.test(original) || original.length >= 10;
      if (!looksHard) {
        continue;
      }
    }
    out.add(lower);
  }
}

function extractWikilinks(body: string) {
  const links: string[] = [];
  const re = /\[\[([^\]]+)\]\]/g;
  for (const m of body.matchAll(re)) {
    const raw = typeof m[1] === "string" ? m[1].trim() : "";
    if (!raw) {
      continue;
    }
    const target = raw.split("|")[0]?.trim() ?? "";
    if (target) {
      links.push(target);
    }
  }
  return links;
}

function edgeWeight(type: string) {
  const t = type.toLowerCase();
  if (t === "supersedes" || t === "superseded_by") {
    return 1.0;
  }
  if (t === "child_of") {
    return 0.9;
  }
  if (t === "parent_of") {
    return 0.6;
  }
  if (t === "supports" || t === "implements") {
    return 0.85;
  }
  if (t === "related") {
    return 0.7;
  }
  if (t === "mentions") {
    return 0.35;
  }
  return 0.6;
}

function buildIndexedFile(params: { relPath: string; text: string; stat: fsSync.Stats }) {
  const relPath = params.relPath.replaceAll("\\", "/");
  const tier = pathTier(relPath);
  const { fm, body } = parseFrontmatter(params.text);

  const ids = canonicalizeNodeId(relPath, fm.id);
  const depth = idDepth(ids.id);

  const edgesOut: IndexedEdge[] = [];
  for (const s of Array.isArray(fm.supersedes) ? fm.supersedes : []) {
    const to = normalizeIdRef(String(s));
    if (to) {
      edgesOut.push({ type: "supersedes", to, weight: edgeWeight("supersedes"), source: "frontmatter" });
    }
  }
  for (const s of Array.isArray(fm.superseded_by) ? fm.superseded_by : []) {
    const to = normalizeIdRef(String(s));
    if (to) {
      edgesOut.push({ type: "superseded_by", to, weight: edgeWeight("superseded_by"), source: "frontmatter" });
    }
  }
  for (const l of Array.isArray(fm.links) ? fm.links : []) {
    const type = typeof l?.type === "string" ? l.type.trim() : "related";
    const to = typeof l?.to === "string" ? normalizeIdRef(l.to) : "";
    if (!to) {
      continue;
    }
    edgesOut.push({ type: type || "related", to, weight: edgeWeight(type || "related"), source: "frontmatter" });
  }
  for (const wl of extractWikilinks(body)) {
    const to = normalizeIdRef(wl);
    if (!to) {
      continue;
    }
    edgesOut.push({ type: "mentions", to, weight: edgeWeight("mentions"), source: "derived" });
  }

  // Tokenize.
  const tokens = new Set<string>();
  addTokensFromText(tokens, ids.id, { allowNaturalWords: true });
  addTokensFromText(tokens, relPath, { allowNaturalWords: true });
  if (fm.title) {
    addTokensFromText(tokens, fm.title, { allowNaturalWords: true });
  }
  if (fm.kind) {
    addTokensFromText(tokens, fm.kind, { allowNaturalWords: true });
  }
  if (fm.status) {
    addTokensFromText(tokens, fm.status, { allowNaturalWords: true });
  }
  if (fm.scope) {
    addTokensFromText(tokens, fm.scope, { allowNaturalWords: true });
  }
  for (const t of Array.isArray(fm.tags) ? fm.tags : []) {
    addTokensFromText(tokens, String(t), { allowNaturalWords: true });
  }
  for (const e of edgesOut) {
    addTokensFromText(tokens, e.type, { allowNaturalWords: true });
    addTokensFromText(tokens, e.to, { allowNaturalWords: true });
  }
  // Body tokens: include only harder identifiers.
  addTokensFromText(tokens, body, { allowNaturalWords: false });

  const tokenHashes = Array.from(tokens).map(hashToken).sort();

  const summary = compactText(stripFrontmatterFromText(params.text), 260);

  return {
    relPath,
    id: ids.id,
    pathId: ids.pathId,
    rawId: ids.rawId,
    tier,
    depth,
    mtimeMs: params.stat.mtimeMs,
    size: params.stat.size,
    title: fm.title,
    kind: fm.kind,
    status: fm.status,
    scope: fm.scope,
    tags: fm.tags,
    confidence: fm.confidence,
    sources: fm.sources,
    summary,
    tokenHashes,
    edgesOut,
  } satisfies IndexedFile;
}

function removeFromInverted(inverted: Record<string, string[]>, tokenHashes: string[], relPath: string) {
  for (const h of tokenHashes) {
    const list = inverted[h];
    if (!Array.isArray(list) || list.length === 0) {
      continue;
    }
    const next = list.filter((p) => p !== relPath);
    if (next.length === 0) {
      delete inverted[h];
    } else {
      inverted[h] = next;
    }
  }
}

function addToInverted(
  inverted: Record<string, string[]>,
  tokenHashes: string[],
  relPath: string,
  touched: Set<string>,
) {
  for (const h of tokenHashes) {
    const list = inverted[h];
    if (!Array.isArray(list)) {
      inverted[h] = [relPath];
      touched.add(h);
      continue;
    }
    if (!list.includes(relPath)) {
      list.push(relPath);
      touched.add(h);
    }
  }
}

function rebuildDerivedMaps(index: BrainIndexV1) {
  const byPath: Record<string, string> = {};
  const byId: Record<string, { relPath: string; tier: number }> = {};

  for (const [relPath, f] of Object.entries(index.files)) {
    if (!f || typeof f.id !== "string" || !f.id) {
      continue;
    }
    byPath[relPath] = f.id;
    const existing = byId[f.id];
    if (!existing || f.tier > existing.tier) {
      byId[f.id] = { relPath, tier: f.tier };
    }
  }

  const canonicalById: Record<string, string> = {};
  for (const [id, v] of Object.entries(byId)) {
    canonicalById[id] = v.relPath;
  }

  const edgesByFrom: Record<string, IndexedEdge[]> = {};
  const childrenByParent: Record<string, string[]> = {};

  for (const [id, relPath] of Object.entries(canonicalById)) {
    const f = index.files[relPath];
    if (!f) {
      continue;
    }
    edgesByFrom[id] = Array.isArray(f.edgesOut) ? [...f.edgesOut] : [];
  }

  // Hierarchy: add parent/child edges when both nodes exist.
  for (const id of Object.keys(canonicalById)) {
    const parent = parentIdOf(id);
    if (!parent || !canonicalById[parent]) {
      continue;
    }
    edgesByFrom[id] = edgesByFrom[id] ?? [];
    edgesByFrom[parent] = edgesByFrom[parent] ?? [];
    edgesByFrom[id].push({ type: "child_of", to: parent, weight: edgeWeight("child_of"), source: "hierarchy" });
    edgesByFrom[parent].push({
      type: "parent_of",
      to: id,
      weight: edgeWeight("parent_of"),
      source: "hierarchy",
    });
    const kids = childrenByParent[parent] ?? [];
    kids.push(id);
    childrenByParent[parent] = kids;
  }

  for (const [from, edges] of Object.entries(edgesByFrom)) {
    const uniq = new Map<string, IndexedEdge>();
    for (const e of edges) {
      if (!e?.to) {
        continue;
      }
      const k = `${e.type}|${e.to}|${e.source}`;
      const existing = uniq.get(k);
      if (!existing || e.weight > existing.weight) {
        uniq.set(k, e);
      }
    }
    edgesByFrom[from] = Array.from(uniq.values()).sort((a, b) => {
      if (b.weight !== a.weight) {
        return b.weight - a.weight;
      }
      const td = a.type.localeCompare(b.type);
      if (td !== 0) {
        return td;
      }
      return a.to.localeCompare(b.to);
    });
  }

  for (const [parent, kids] of Object.entries(childrenByParent)) {
    childrenByParent[parent] = Array.from(new Set(kids)).sort();
  }

  index.byPath = byPath;
  index.byId = canonicalById;
  index.edgesByFrom = edgesByFrom;
  index.childrenByParent = childrenByParent;
}

function buildBacklinks(index: BrainIndexV1): BacklinksV1 {
  const inbound: BacklinksV1["inbound"] = {};
  for (const [from, edges] of Object.entries(index.edgesByFrom ?? {})) {
    if (!Array.isArray(edges)) {
      continue;
    }
    for (const e of edges) {
      if (!e?.to) {
        continue;
      }
      const list = inbound[e.to] ?? [];
      list.push({ from, type: e.type, weight: e.weight, source: e.source });
      inbound[e.to] = list;
    }
  }
  for (const [to, list] of Object.entries(inbound)) {
    inbound[to] = list
      .sort((a, b) => {
        if (b.weight !== a.weight) {
          return b.weight - a.weight;
        }
        const td = a.type.localeCompare(b.type);
        if (td !== 0) {
          return td;
        }
        return a.from.localeCompare(b.from);
      })
      .slice();
  }
  return { version: 1, updatedAt: nowIso(), inbound };
}

async function ensureBrainIndex(
  params: {
    workspaceDir: string;
    reconcileMinutes?: number;
    maxDirtyPerRun?: number;
    extraDirty?: string[];
    fileLimit?: number;
  },
  apiLogger?: any,
) {
  const workspaceDir = params.workspaceDir;
  const reconcileMinutes =
    typeof params.reconcileMinutes === "number" && params.reconcileMinutes > 0
      ? Math.trunc(params.reconcileMinutes)
      : DEFAULT_INDEX_RECONCILE_MINUTES;
  const maxDirtyPerRun =
    typeof params.maxDirtyPerRun === "number" && params.maxDirtyPerRun > 0
      ? Math.trunc(params.maxDirtyPerRun)
      : DEFAULT_INDEX_MAX_DIRTY_PER_RUN;
  const fileLimit =
    typeof params.fileLimit === "number" && params.fileLimit > 0 ? Math.trunc(params.fileLimit) : DEFAULT_INDEX_FILE_LIMIT;

  return await withBrainStateLock(workspaceDir, async () => {
    const started = Date.now();
    let index = await loadBrainIndex(workspaceDir);
    let backlinks = await loadBacklinks(workspaceDir);

    let changed = false;

    const extraDirty = Array.isArray(params.extraDirty) ? params.extraDirty.map(coerceBrainRelPath).filter(Boolean) : [];
    if (extraDirty.length > 0) {
      index.dirtyQueue = Array.from(new Set([...index.dirtyQueue, ...extraDirty])).sort();
    }

    const lastRecMs = index.lastReconcileAt ? Date.parse(index.lastReconcileAt) : 0;
    const shouldReconcile = !Number.isFinite(lastRecMs) || Date.now() - lastRecMs > reconcileMinutes * 60_000;
    if (shouldReconcile) {
      const roots = Array.isArray(index.roots) && index.roots.length > 0 ? index.roots : ["brain/nodes", "brain/scratch"];
      const files: string[] = [];
      for (const root of roots) {
        const abs = toAbsPath(workspaceDir, root);
        await listMarkdownFiles(abs, root, files, fileLimit);
      }
      const seen = new Set<string>();
      const dirty = new Set<string>();

      for (const relPath of files) {
        if (isExcludedRecallPath(relPath)) {
          continue;
        }
        seen.add(relPath);
        let st: fsSync.Stats;
        try {
          st = await fs.stat(toAbsPath(workspaceDir, relPath));
        } catch {
          continue;
        }
        const existing = index.files[relPath];
        if (!existing || existing.mtimeMs !== st.mtimeMs || existing.size !== st.size) {
          dirty.add(relPath);
        }
      }

      for (const relPath of Object.keys(index.files)) {
        if (!seen.has(relPath)) {
          dirty.add(relPath);
        }
      }

      if (dirty.size > 0) {
        index.dirtyQueue = Array.from(new Set([...index.dirtyQueue, ...Array.from(dirty)])).sort();
      }

      index.lastReconcileAt = nowIso();
      changed = changed || dirty.size > 0;
    }

    const toProcess = index.dirtyQueue.slice(0, maxDirtyPerRun);
    index.dirtyQueue = index.dirtyQueue.slice(maxDirtyPerRun);
    const touchedTokens = new Set<string>();

    for (const relPath of toProcess) {
      const p = relPath.replaceAll("\\", "/");
      if (!p || isExcludedRecallPath(p)) {
        continue;
      }
      const abs = toAbsPath(workspaceDir, p);
      let st: fsSync.Stats;
      try {
        st = await fs.stat(abs);
      } catch {
        const old = index.files[p];
        if (old) {
          removeFromInverted(index.inverted, old.tokenHashes ?? [], p);
          delete index.files[p];
          changed = true;
        }
        continue;
      }

      let text = "";
      try {
        text = await fs.readFile(abs, "utf8");
      } catch {
        continue;
      }

      const next = buildIndexedFile({ relPath: p, text, stat: st });
      const old = index.files[p];
      if (old) {
        removeFromInverted(index.inverted, old.tokenHashes ?? [], p);
      }
      index.files[p] = next;
      addToInverted(index.inverted, next.tokenHashes ?? [], p, touchedTokens);
      changed = true;
    }

    for (const h of touchedTokens) {
      const list = index.inverted[h];
      if (Array.isArray(list)) {
        index.inverted[h] = Array.from(new Set(list)).sort();
      }
    }

    if (changed) {
      rebuildDerivedMaps(index);
      backlinks = buildBacklinks(index);

      index.updatedAt = nowIso();
      await atomicWriteJson(toAbsPath(workspaceDir, BRAIN_INDEX_REL), index);
      await atomicWriteJson(toAbsPath(workspaceDir, BRAIN_BACKLINKS_REL), backlinks);
    }

    const tookMs = Date.now() - started;
    if (tookMs > 1200) {
      apiLogger?.debug?.(`[brain-autorecall] brain index update took ${tookMs}ms (dirty processed=${toProcess.length}, remaining=${index.dirtyQueue.length})`);
    }

    return {
      index,
      backlinks,
      changed,
      tookMs,
      reconciled: shouldReconcile,
      dirtyProcessed: toProcess.length,
      dirtyRemaining: index.dirtyQueue.length,
    };
  });
}

function hashPromptForLog(prompt: string) {
  return createHash("sha1").update(prompt).digest("hex").slice(0, 12);
}

function previewPromptForLog(prompt: string) {
  const cleaned = sanitizePromptForCapture(prompt, 180);
  if (!cleaned) {
    return "";
  }
  if (looksSensitiveForCapture(cleaned)) {
    return "<sensitive>";
  }
  return cleaned;
}

function normalizeExecutiveRole(value: unknown): ExecutiveRole {
  const raw = typeof value === "string" ? value.trim().toLowerCase() : "";
  if (raw === "backvoice" || raw === "body") {
    return raw;
  }
  return "main";
}

function normalizeExecutiveTurnMode(value: unknown): ExecutiveTurnMode {
  const raw = typeof value === "string" ? value.trim().toLowerCase() : "";
  if (
    raw === "interactive_plan" ||
    raw === "backvoice_consult" ||
    raw === "recovery" ||
    raw === "body_task" ||
    raw === "learning_eval" ||
    raw === "maintenance"
  ) {
    return raw;
  }
  return "interactive_execute";
}

function normalizeExecutiveBackvoiceStatus(value: unknown): ExecutiveBackvoiceStatus {
  const raw = typeof value === "string" ? value.trim().toLowerCase() : "";
  if (raw === "not_required" || raw === "consulted" || raw === "satisfied") {
    return raw;
  }
  return "pending";
}

function normalizeExecutiveBackvoiceDecision(value: unknown): ExecutiveBackvoiceDecision | undefined {
  const raw = typeof value === "string" ? value.trim().toLowerCase() : "";
  if (raw === "accept" || raw === "reject" || raw === "defer" || raw === "bypass") {
    return raw;
  }
  return undefined;
}

function normalizeExecutiveSubsystems(value: unknown): ExecutiveSubsystem[] {
  const allowed = new Set<ExecutiveSubsystem>(["main", "brain", "backvoice", "body", "guardian"]);
  const out: ExecutiveSubsystem[] = [];
  const items = Array.isArray(value) ? value : [];
  for (const item of items) {
    const raw = typeof item === "string" ? item.trim().toLowerCase() : "";
    if (!raw || !allowed.has(raw as ExecutiveSubsystem) || out.includes(raw as ExecutiveSubsystem)) {
      continue;
    }
    out.push(raw as ExecutiveSubsystem);
  }
  return out;
}

function defaultExecutiveState(): ExecutiveStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    sessions: {},
  };
}

function defaultExecutiveSessionState(sessionKey: string): ExecutiveSessionState {
  const at = nowIso();
  return {
    sessionKey,
    role: "main",
    turnMode: "interactive_execute",
    updatedAt: at,
    lastSeenAt: at,
    runCount: 0,
    activeSubsystems: ["main", "brain"],
    backvoice: {
      required: false,
      status: "not_required",
    },
  };
}

function normalizeExecutivePreview(value: string, maxChars = 160) {
  const cleaned = sanitizePromptForCapture(
    stripReplyScaffoldingFromText(stripAutoInjectedContextFromPrompt(value)),
    Math.max(40, maxChars),
  );
  if (!cleaned) {
    return "";
  }
  if (looksSensitiveForCapture(cleaned)) {
    return "<sensitive>";
  }
  return cleaned.length <= maxChars ? cleaned : `${cleaned.slice(0, Math.max(1, maxChars - 3))}...`;
}

function compactExecutiveTail(values: string[], max: number, maxChars = 160) {
  const out: string[] = [];
  const seen = new Set<string>();
  for (const value of values) {
    const normalized = normalizeExecutivePreview(value, maxChars);
    if (!normalized || seen.has(normalized)) {
      continue;
    }
    seen.add(normalized);
    out.push(normalized);
  }
  return out.slice(Math.max(0, out.length - Math.max(0, max)));
}

function isRecentIsoWithinHours(iso: string | undefined, hours: number) {
  if (!iso) {
    return false;
  }
  const atMs = Date.parse(iso);
  if (!Number.isFinite(atMs)) {
    return false;
  }
  return Date.now() - atMs <= hours * 60 * 60 * 1000;
}

function toMessageRole(value: unknown) {
  if (!value || typeof value !== "object") {
    return "";
  }
  const msg = value as Record<string, unknown>;
  const nested = msg.message;
  if (nested && typeof nested === "object" && !Array.isArray(nested)) {
    const nestedRole = toMessageRole(nested);
    if (nestedRole) {
      return nestedRole;
    }
  }
  const roleRaw =
    typeof msg.role === "string"
      ? msg.role
      : typeof msg.author === "string"
        ? msg.author
        : typeof msg.type === "string"
          ? msg.type
          : "";
  return roleRaw.trim().toLowerCase();
}

function extractLatestMessageText(messages: unknown[] | undefined, roles: string[]) {
  if (!Array.isArray(messages) || messages.length === 0) {
    return "";
  }
  const normalizedRoles = new Set(roles.map((role) => role.trim().toLowerCase()).filter(Boolean));
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const message = messages[i];
    if (!message || typeof message !== "object") {
      continue;
    }
    const role = toMessageRole(message);
    if (!normalizedRoles.has(role)) {
      continue;
    }
    const text = extractTextFromUnknown(message);
    if (text.trim()) {
      return text;
    }
  }
  return "";
}

function extractLatestMessageObject(messages: unknown[] | undefined, roles: string[]) {
  if (!Array.isArray(messages) || messages.length === 0) {
    return null;
  }
  const normalizedRoles = new Set(roles.map((role) => role.trim().toLowerCase()).filter(Boolean));
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const message = messages[i];
    if (!message || typeof message !== "object") {
      continue;
    }
    const role = toMessageRole(message);
    if (!normalizedRoles.has(role)) {
      continue;
    }
    return message as Record<string, unknown>;
  }
  return null;
}

function collectNestedObjects(value: unknown, maxDepth = 6, out: Record<string, unknown>[] = [], seen = new Set<unknown>(), depth = 0) {
  if (!value || typeof value !== "object" || depth > maxDepth || seen.has(value)) {
    return out;
  }
  seen.add(value);
  const item = value as Record<string, unknown>;
  out.push(item);
  for (const child of Object.values(item)) {
    if (Array.isArray(child)) {
      for (const entry of child) {
        collectNestedObjects(entry, maxDepth, out, seen, depth + 1);
      }
    } else {
      collectNestedObjects(child, maxDepth, out, seen, depth + 1);
    }
  }
  return out;
}

function firstStringByKeys(objects: Record<string, unknown>[], keys: string[]) {
  for (const obj of objects) {
    for (const key of keys) {
      const value = obj[key];
      if (typeof value === "string" && value.trim()) {
        return value.trim();
      }
    }
  }
  return "";
}

function firstNumberByKeys(objects: Record<string, unknown>[], keys: string[]) {
  for (const obj of objects) {
    for (const key of keys) {
      const value = obj[key];
      if (typeof value === "number" && Number.isFinite(value)) {
        return Math.max(0, Math.trunc(value));
      }
      if (typeof value === "string" && value.trim()) {
        const parsed = Number(value);
        if (Number.isFinite(parsed)) {
          return Math.max(0, Math.trunc(parsed));
        }
      }
    }
  }
  return undefined;
}

function extractTelegramDeliveryMessageIdFromSentEvent(event: unknown): string {
  if (!event || typeof event !== "object") {
    return "";
  }
  const objects = collectNestedObjects(event, 5);
  const stringId = firstStringByKeys(objects, [
    "messageId",
    "message_id",
    "telegramMessageId",
    "telegram_message_id",
    "deliveryMessageId",
    "delivery_message_id",
    "sendMessageId",
    "send_message_id",
  ]);
  if (stringId) {
    return stringId;
  }
  const numericId = firstNumberByKeys(objects, [
    "messageId",
    "message_id",
    "telegramMessageId",
    "telegram_message_id",
    "deliveryMessageId",
    "delivery_message_id",
    "sendMessageId",
    "send_message_id",
  ]);
  return typeof numericId === "number" && Number.isFinite(numericId) ? String(numericId) : "";
}

function extractCallMetadataFromMessage(message: unknown): TurnEndCallMetadata | undefined {
  if (!message || typeof message !== "object") {
    return undefined;
  }
  const objects = collectNestedObjects(message);
  const outer = message as Record<string, unknown>;
  const innerMessage = outer.message && typeof outer.message === "object" ? (outer.message as Record<string, unknown>) : null;
  const usageObjects = [
    innerMessage?.usage,
    outer.usage,
    ...(objects.map((obj) => obj.usage).filter(Boolean)),
  ].filter((value): value is Record<string, unknown> => Boolean(value) && typeof value === "object");
  const requestId =
    firstStringByKeys(objects, ["requestId", "request_id"]) ||
    firstStringByKeys(usageObjects, ["requestId", "request_id"]);
  const traceId =
    firstStringByKeys(objects, ["traceId", "trace_id"]) ||
    firstStringByKeys(usageObjects, ["traceId", "trace_id"]);
  const callId =
    firstStringByKeys(innerMessage ? [innerMessage] : [], ["responseId", "response_id", "runId", "callId"]) ||
    firstStringByKeys(objects, ["callId", "responseId", "response_id", "runId"]);
  const providerRef =
    firstStringByKeys(innerMessage ? [innerMessage] : [], ["providerRef", "provider", "providerId", "api"]) ||
    firstStringByKeys(objects, ["providerRef", "provider", "providerId", "api"]);
  const gatewayRef = firstStringByKeys(objects, ["gatewayRef", "gateway"]);
  const authProfileRef =
    firstStringByKeys(innerMessage ? [innerMessage] : [], ["authProfileRef"]) ||
    firstStringByKeys(objects, ["authProfileRef"]);
  const accountRef =
    firstStringByKeys(innerMessage ? [innerMessage] : [], ["accountRef", "selectedAccountFingerprint"]) ||
    firstStringByKeys(objects, ["accountRef", "selectedAccountFingerprint"]);
  const modelRef =
    firstStringByKeys(innerMessage ? [innerMessage] : [], ["modelRef", "model", "modelId"]) ||
    firstStringByKeys(objects, ["modelRef", "model", "modelId"]);
  const inputTokens =
    firstNumberByKeys(usageObjects, ["input", "inputTokens", "input_tokens", "prompt_tokens"]) ??
    firstNumberByKeys(objects, ["inputTokens", "input_tokens", "prompt_tokens"]);
  const outputTokens =
    firstNumberByKeys(usageObjects, ["output", "outputTokens", "output_tokens", "completion_tokens"]) ??
    firstNumberByKeys(objects, ["outputTokens", "output_tokens", "completion_tokens"]);
  const totalTokens =
    firstNumberByKeys(usageObjects, ["totalTokens", "total_tokens", "total"]) ??
    firstNumberByKeys(objects, ["totalTokens", "total_tokens"]);
  const cacheReadTokens =
    firstNumberByKeys(usageObjects, ["cacheReadTokens", "cache_read_tokens", "cacheRead"]) ??
    firstNumberByKeys(objects, ["cacheReadTokens", "cache_read_tokens", "cacheRead"]);
  const payload: TurnEndCallMetadata = {};
  if (requestId) payload.requestId = requestId;
  if (traceId) payload.traceId = traceId;
  if (callId) payload.callId = callId;
  if (providerRef) payload.providerRef = providerRef;
  if (gatewayRef) payload.gatewayRef = gatewayRef;
  if (authProfileRef) payload.authProfileRef = authProfileRef;
  if (accountRef) payload.accountRef = accountRef;
  if (modelRef) payload.modelRef = modelRef;
  if (typeof inputTokens === "number") payload.inputTokens = inputTokens;
  if (typeof outputTokens === "number") payload.outputTokens = outputTokens;
  if (typeof totalTokens === "number") payload.totalTokens = totalTokens;
  if (typeof cacheReadTokens === "number") payload.cacheReadTokens = cacheReadTokens;
  return Object.keys(payload).length > 0 ? payload : undefined;
}

export const __brainAutorecallTestHooks = {
  extractCallMetadataFromMessage,
  extractWrappedTelegramMessageMeta,
  directTelegramChatIdFromSessionKey,
  isTelegramDirectMainSessionKey,
  isMainDirectSessionKey,
  isDirectTelegramControllerTruthSelfCandidate,
  shouldInspectTelegramDirectSessionHistory,
  sanitizeMainDirectPrompt,
  inspectTelegramDirectSessionFile,
  findRecentDuplicateTelegramTurnBundle,
  shouldCutoverTelegramDirectSession,
  mergeProtectedTurnStateTelemetry,
  resolveGatewayMainDirectTurnClass,
  trimAutoBlock,
  trimRecallContextForOrdinaryHot,
  formatCondensedExecutiveContext,
  normalizeTransportPolicy,
  transportPolicyFromTurnStateBundle,
  buildTargetedSelfCarryGuard,
  buildTargetedSelfContextUnavailableNotice,
  resolveTurnStartSelfBackfill,
  isExplicitStoreDirectivePrompt,
  isMemoryRetrievalProbePrompt,
  isExplicitDurableSemanticConfirmationPrompt,
  isExplicitRememberPrompt,
  extractAutoCaptureCandidates,
  buildConfirmedDurableSemanticCandidate,
  shouldExactClampControllerReply,
  replaceAssistantMessageText,
  shouldRunRecallFamilyReview,
  shouldBlockMemorySearchForRecallQueryClass,
  shouldBlockForArchiveOnlyHistoryRecall,
  resolveRecallReplySurfaceContextProfile,
  resolveReplySurfaceSystemPrompt,
  mergeSystemPromptAndContext,
  buildReplySurfacePrependSections,
  rotateMainTransportSession,
  shouldSkipTargetedSelfControllerFollowups,
  resolveTargetedSelfControllerSystemPrompt,
  shouldFailOpenMainTelegramRotation,
  extractTelegramDeliveryMessageIdFromSentEvent,
  classifyHotPathTelemetryEvent,
  patchTurnTelemetry,
};

function detectExecutiveRole(agentId: string | undefined, bodySession: boolean): ExecutiveRole {
  const agent = typeof agentId === "string" ? agentId.trim().toLowerCase() : "";
  if (agent === "backvoice") {
    return "backvoice";
  }
  if (bodySession || agent.includes("body")) {
    return "body";
  }
  return "main";
}

function classifyExecutiveTurnMode(query: string, role: ExecutiveRole, bodySession: boolean): ExecutiveTurnMode {
  if (role === "backvoice") {
    return "backvoice_consult";
  }
  if (isAwarenessEvalPrompt(query)) {
    return "interactive_execute";
  }
  if (role === "body" || bodySession) {
    return "body_task";
  }

  const prompt = query.toLowerCase();
  if (/(context drift|session amnesia|recovery envelope|recover|resume|autoresume|restart|guardian|handoff)/i.test(prompt)) {
    return "recovery";
  }
  if (/(policy tuner|autotune|learning eval|ingestion|hebbian|structural|sqlite|continuity gate|matrix prompt|compare window)/i.test(prompt)) {
    return "learning_eval";
  }
  if (/(heartbeat|integrity check|maintenance|status digest|watcher|gc)/i.test(prompt)) {
    return "maintenance";
  }
  if (/(plan|strategy|approach|architecture|design|migration|rollout|refactor|debug strategy|root cause|what should|how should)/i.test(prompt)) {
    return "interactive_plan";
  }
  return "interactive_execute";
}

function determineBackvoiceRequirement(query: string, role: ExecutiveRole): { required: boolean; reason: string } {
  if (role !== "main") {
    return { required: false, reason: "" };
  }
  if (isAwarenessEvalPrompt(query)) {
    return { required: false, reason: "" };
  }

  const prompt = query.toLowerCase();
  if (/(headvoice_direct_query\.py|skill-backvoice-pretask-gate|dreamer-headvoice)/i.test(prompt)) {
    return { required: false, reason: "" };
  }

  const reasons: string[] = [];
  if (/(plan|strategy|approach|architecture|design|migration|rollout|refactor|debug strategy|root cause)/i.test(prompt)) {
    reasons.push("planning/architecture");
  }
  if (/(code|coding|implement|implementation|edit|patch|change|modify|fix|bugfix|write|update|refactor|create)/i.test(prompt)) {
    reasons.push("coding/mutation");
  }
  if (/(scheduler|cron|future plans?|future_plans|body_v1|runtime policy|plugin hook|gateway|brain\/_state|brain\/tools)/i.test(prompt) && /(change|modify|update|patch|edit|fix|implement|enforce|mutation|rollout)/i.test(prompt)) {
    reasons.push("runtime-policy mutation");
  }

  return {
    required: reasons.length > 0,
    reason: reasons.slice(0, 2).join(" + "),
  };
}

function extractBackvoiceDecision(text: string): ExecutiveBackvoiceDecision | undefined {
  const normalized = text.toLowerCase();
  const hasContext = /(backvoice|headvoice|dreamer|advisory)/i.test(normalized) || /decision\s*:/i.test(normalized);
  if (!hasContext) {
    return undefined;
  }
  if (/\baccept(?:ed|s|ing)?\b/i.test(normalized)) {
    return "accept";
  }
  if (/\breject(?:ed|s|ing)?\b/i.test(normalized)) {
    return "reject";
  }
  if (/\bdefer(?:red|s|ring)?\b/i.test(normalized)) {
    return "defer";
  }
  if (/\bbypass(?:ed|es|ing)?\b/i.test(normalized)) {
    return "bypass";
  }
  return undefined;
}

function promptShowsBackvoiceConsult(prompt: string) {
  return /(headvoice_direct_query\.py|dreamer_text_latest\.txt|conversation_clean(?:\.md)?|backvoice advisory|headvoice advisory|dreamer advisory)/i.test(prompt);
}

function isBackvoiceGateOpen(status: ExecutiveBackvoiceStatus | undefined) {
  return status === "consulted" || status === "satisfied";
}

function buildExecutiveSubsystems(params: { role: ExecutiveRole; turnMode: ExecutiveTurnMode; query: string; backvoiceRequired: boolean }): ExecutiveSubsystem[] {
  const out = new Set<ExecutiveSubsystem>();
  if (isAwarenessEvalPrompt(params.query) && params.role === "main") {
    out.add("main");
    out.add("brain");
    return Array.from(out);
  }
  const prompt = params.query.toLowerCase();

  if (params.role === "backvoice") {
    out.add("backvoice");
    out.add("brain");
  } else if (params.role === "body") {
    out.add("body");
    out.add("brain");
  } else {
    out.add("main");
    out.add("brain");
  }

  if (params.backvoiceRequired || params.role === "backvoice") {
    out.add("backvoice");
  }
  if (params.turnMode === "body_task" || /(body|scheduler|future plans?|internal voice|soak)/i.test(prompt)) {
    out.add("body");
  }
  if (params.turnMode === "recovery" || /(gateway|guardian|restart|resume|recovery)/i.test(prompt)) {
    out.add("guardian");
  }

  return Array.from(out);
}

function buildExecutiveCarryForward(previous: ExecutiveSessionState | undefined, focusHash: string) {
  if (!previous) {
    return [];
  }

  const lines: string[] = [];
  if (previous.lastOutcome === "failure" && previous.focusPreview) {
    lines.push(`Recent failed focus: ${previous.focusPreview}`);
  }
  if (previous.backvoice.required && !isBackvoiceGateOpen(previous.backvoice.status) && previous.focusPreview) {
    lines.push(`Backvoice gate remained open on: ${previous.focusPreview}`);
  }
  if (previous.focusHash && focusHash && previous.focusHash === focusHash && previous.lastAssistantPreview) {
    lines.push(`Carry forward: ${previous.lastAssistantPreview}`);
  }
  return compactExecutiveTail(lines, DEFAULT_EXECUTIVE_CARRY_FORWARD_MAX, 180);
}

function stripTransportResiduePreview(text: string) {
  let normalized = (text || "").trim();
  if (!normalized) {
    return "";
  }
  if (/^A new session was started via \/new or \/reset\./i.test(normalized)) {
    return "";
  }
  normalized = normalized.replace(/^System:\s*\[[^\]]+\]\s*Reasoning\s+(?:ON|OFF)\s+[—-]\s+include\s+<think>\.\s*/i, "").trim();
  if (normalized.includes("Sender (untrusted metadata):")) {
    const matches = [...normalized.matchAll(/\[[A-Za-z]{3}\s+\d{4}-\d{2}-\d{2}[^\]]*\]\s*/g)];
    if (matches.length > 0) {
      const last = matches[matches.length - 1];
      if (typeof last.index === "number") {
        normalized = normalized.slice(last.index).trim();
      }
    }
    normalized = normalized.replace(/^Sender \(untrusted metadata\):\s*```json\s*\{.*?\}\s*```\s*/i, "").trim();
    normalized = normalized.replace(/^Sender \(untrusted metadata\):\s*json\s*\{.*?\}\s*/i, "").trim();
  }
  return normalized;
}

type WrappedTelegramMessageMeta = {
  messageId?: string;
  senderId?: string;
  timestamp?: string;
};

type GatewayTurnTelemetry = {
  turnId?: string;
  sessionKey?: string;
  sourceMessageId?: string;
  sourceMessageTimestamp?: string;
  gatewayIngressAt?: string;
  gatewayHookStartedAt?: string;
  controllerTurnStartAt?: string;
  controllerTurnReadyAt?: string;
  backvoiceCompletedAt?: string;
  postControllerFetchStartedAt?: string;
  postControllerFetchCompletedAt?: string;
  gatewayPromptReadyAt?: string;
  llmInputAt?: string;
  llmOutputAt?: string;
  mainModelStartAt?: string;
  replyCommittedAt?: string;
  telegramSendStartedAt?: string;
  telegramSendCompletedAt?: string;
  telegramDeliveryMessageId?: string;
  telegramDeliveryTarget?: string;
  hotPathFailureClass?: string;
  hotPathFailureReason?: string;
  duplicateSuppressed?: boolean;
  duplicateReason?: string;
  fastPathEligible?: boolean;
  fastPathUsed?: boolean;
  fastPathReason?: string;
  mainDirectTurnClass?: string;
  toolWorkStartedAt?: string;
  toolWorkCompletedAt?: string;
  endToEndTotalMs?: number;
  unattributedGapMs?: number;
  promptContaminationClass?: string;
  promptContaminationReason?: string;
};

function extractWrappedTelegramMessageMeta(prompt: string): WrappedTelegramMessageMeta {
  const normalized = (prompt || "").trim();
  if (!normalized) {
    return {};
  }
  const match = /Conversation info \(untrusted metadata\):\s*```json\s*([\s\S]*?)\s*```/i.exec(normalized);
  if (!match) {
    return {};
  }
  try {
    const parsed = JSON.parse(match[1]) as Record<string, unknown>;
    return {
      messageId: typeof parsed.message_id === "string" ? parsed.message_id.trim() : "",
      senderId: typeof parsed.sender_id === "string" ? parsed.sender_id.trim() : "",
      timestamp: typeof parsed.timestamp === "string" ? parsed.timestamp.trim() : "",
    };
  } catch {
    return {};
  }
}

function directTelegramChatIdFromSessionKey(sessionKey: string | undefined): string {
  const normalized = (sessionKey ?? "").trim();
  const match = /^agent:main:telegram:direct:(.+)$/i.exec(normalized);
  return match ? (match[1] || "").trim() : "";
}

function isTelegramDirectMainSessionKey(sessionKey: string | undefined): boolean {
  return Boolean(directTelegramChatIdFromSessionKey(sessionKey));
}

function isMainDirectSessionKey(sessionKey: string | undefined): boolean {
  const normalized = (sessionKey ?? "").trim().toLowerCase();
  return /^agent:main:[^:]+:direct:/.test(normalized);
}

function telegramDirectReplayKey(sessionKey: string | undefined, sourceMessageId: string | undefined): string {
  const normalizedSessionKey = normalizeSessionKey(sessionKey);
  const normalizedSourceMessageId = (sourceMessageId ?? "").trim();
  if (!isTelegramDirectMainSessionKey(normalizedSessionKey) || !normalizedSourceMessageId) {
    return "";
  }
  return `${normalizedSessionKey}::${normalizedSourceMessageId}`;
}

function pruneTelegramDirectReplayRecords(nowMs = Date.now()) {
  for (const [key, value] of telegramDirectReplayByKey.entries()) {
    if (nowMs - value.seenAtMs > TELEGRAM_DIRECT_DUPLICATE_MAX_AGE_MS) {
      telegramDirectReplayByKey.delete(key);
    }
  }
}

function markTelegramDirectLaneFlag(
  sessionKey: string,
  patch: { duplicateReplayDetectedAtMs?: number; contaminatedReentryBlockedAtMs?: number },
) {
  if (!isTelegramDirectMainSessionKey(sessionKey)) {
    return;
  }
  const existing = telegramDirectLaneFlagsBySession.get(sessionKey) ?? {};
  telegramDirectLaneFlagsBySession.set(sessionKey, {
    ...existing,
    ...patch,
  });
}

function isProtectedTurnStateEmptyValue(key: string, value: unknown): boolean {
  if (value === undefined || value === null) {
    return true;
  }
  if (key === "selfTopicAnchor") {
    return typeof value !== "object" || !value || Object.keys(value as Record<string, unknown>).length === 0;
  }
  if (typeof value === "string") {
    const trimmed = value.trim();
    return !trimmed || trimmed === "none";
  }
  return false;
}

function isExplicitStoreDirectivePrompt(prompt: string) {
  const p = prompt.toLowerCase().trim();
  if (!p) {
    return false;
  }
  return Boolean(
    /\b(remember this|save this|store this|make this permanent|this is the decision)\b/.test(p) ||
      /\bfrom now on\b/.test(p),
  );
}

function isMemoryRetrievalProbePrompt(prompt: string) {
  const p = prompt.toLowerCase().trim();
  if (!p) {
    return false;
  }
  return Boolean(
    /^(do you remember|what do you remember|what did i tell you|do you know what i told you|do you remember what i told you)\b/.test(
      p,
    ) || /\byour name means\b/.test(p),
  );
}

function isExplicitDurableSemanticConfirmationPrompt(prompt: string) {
  const p = prompt.toLowerCase().replace(/\s+/g, " ").trim();
  if (!p) {
    return false;
  }
  return Boolean(
    /^(yes|yeah|yep|correct|exactly|right)[.!]?$/.test(p) ||
      /(yes|yeah|correct|exactly).{0,24}\b(that is|that's|that’s) (the meaning|what it means)\b/.test(p) ||
      /\b(that is|that's|that’s) (the meaning|what it means)\b/.test(p),
  );
}

function isDurableSemanticUncertaintyAnswer(text: string) {
  const normalized = text.toLowerCase().replace(/\s+/g, " ").trim();
  if (!normalized) {
    return true;
  }
  return Boolean(
    /i don['’]t (actually )?remember/.test(normalized) ||
      /i do not (actually )?remember/.test(normalized) ||
      /i (don['’]t|do not) know/.test(normalized) ||
      /tell me again/.test(normalized) ||
      /if you want, tell me again/.test(normalized),
  );
}

function mergeProtectedTurnStateTelemetry(
  existing: Record<string, unknown>,
  patch: Record<string, unknown>,
): Record<string, unknown> {
  const next: Record<string, unknown> = { ...existing };
  const protectedKeys = new Set([
    "mainDirectTurnClass",
    "controllerTruthFamilyClass",
    "selfAnswerSurfaceClass",
    "selfAnswerSurfaceId",
    "selfAnswerSurfaceSummary",
    "selfTurnFacet",
    "selfTopicAnchor",
    "selfSurfaceRelabelOccurred",
    "selfSurfaceBeforeClass",
    "selfSurfaceAfterClass",
    "selfSurfaceRelabelReason",
    "selfSurfaceReferentId",
    "selfSurfaceRelabelPromptPreview",
  ]);
  for (const [key, value] of Object.entries(patch)) {
    if (protectedKeys.has(key) && isProtectedTurnStateEmptyValue(key, value) && !isProtectedTurnStateEmptyValue(key, existing[key])) {
      continue;
    }
    next[key] = value;
  }
  return next;
}

function debugContextBundleAbsPath(workspaceDir: string, turnId: string): string {
  return path.resolve(workspaceDir, "brain/_state/lifecycle/debug-context", `${turnId}.json`);
}

type MeAnnaBundleLoadResult<T> = {
  bundle: T | null;
  source: "file" | "ctl" | "none";
  failureClass?: string;
  failureReason?: string;
};

type MeAnnaTurnStateLoadOptions = {
  requireFinalVisibleContract?: boolean;
  pollIntervalMs?: number;
};

function classifyMeAnnaCtlFailureReason(reason: string | undefined): {
  failureClass?: string;
  failureReason?: string;
} {
  const normalized = String(reason || "").trim();
  if (!normalized) {
    return {};
  }
  const lowered = normalized.toLowerCase();
  if (lowered.includes("database is locked")) {
    return {
      failureClass: "controller_db_lock_failure",
      failureReason: normalized,
    };
  }
  if (lowered.includes("timeout after")) {
    return {
      failureClass: "controller_helper_timeout",
      failureReason: normalized,
    };
  }
  if (lowered.includes("invalid me_anna_ctl output")) {
    return {
      failureClass: "controller_helper_invalid_output",
      failureReason: normalized,
    };
  }
  return {
    failureClass: "controller_helper_failed",
    failureReason: normalized,
  };
}

async function readJsonRecordFile(absPath: string): Promise<Record<string, unknown> | null> {
  try {
    const raw = await fs.readFile(absPath, "utf8");
    const parsed = parseJsonObjectFromText(raw);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

const DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS = 15_000;

function isDirectTelegramControllerTruthSelfCandidate(query: string, sessionKey: string | undefined): boolean {
  if (!directTelegramChatIdFromSessionKey(sessionKey)) {
    return false;
  }
  const lowered = stripTransportResiduePreview(query).toLowerCase();
  if (!lowered) {
    return false;
  }
  return [
    "who are you",
    "what are you",
    "what are you capable of",
    "what can you do",
    "do you know what temporal is currently doing for you",
    "what do you mean by dream mode",
    "what is your mission",
    "what is your posture",
    "what is your uncertainty",
    "what are we to each other",
  ].some((marker) => lowered.includes(marker));
}

function shouldInspectTelegramDirectSessionHistory(query: string, sessionKey: string | undefined): boolean {
  if (!isTelegramDirectMainSessionKey(sessionKey)) {
    return false;
  }
  if (isDirectTelegramControllerTruthSelfCandidate(query, sessionKey)) {
    return false;
  }
  return true;
}

function sanitizeMainDirectPrompt(rawPrompt: string): {
  prompt: string;
  contaminationClass?: string;
  contaminationReason?: string;
} {
  // Forward-only cleanup policy:
  // historical contaminated transcript rows may still exist, but new main-direct turns
  // must be sanitized before routing and must not write injected/system residue back.
  const raw = (rawPrompt ?? "").trim();
  if (!raw) {
    return { prompt: "" };
  }
  const lower = raw.toLowerCase();
  const extractedUserPrompt =
    extractUserTranscriptPrompt(raw) ||
    extractUserTranscriptPrompt(stripAutoInjectedContextFromPrompt(raw)) ||
    stripReplyScaffoldingFromText(stripAutoInjectedContextFromPrompt(raw)).trim();
  const prompt = extractedUserPrompt.trim();
  const reasons: string[] = [];
  if (
    lower.includes("controller notice (auto):") ||
    lower.includes("me-anna self-turn binding law (auto):") ||
    lower.includes("executive context (auto):") ||
    lower.includes("accessed memory (auto):") ||
    lower.includes("history recall (auto):") ||
    lower.includes("durable semantic recall (auto):") ||
    lower.includes("archived session history (auto):")
  ) {
    reasons.push("auto_injected_prompt_context");
  }
  if (/system:\s*\[[^\]]+\]\s*(exec completed|exec failed)/i.test(raw)) {
    reasons.push("system_process_residue");
  }
  if (/^\[tool_result_quarantined\]/im.test(raw) || /^command still running \(/im.test(raw)) {
    reasons.push("tool_process_residue");
  }
  if (!prompt) {
    return {
      prompt: "",
      contaminationClass: reasons[0] || "sanitized_empty",
      contaminationReason: reasons.length > 0 ? reasons.join(",") : "sanitized_empty",
    };
  }
  if (prompt === raw) {
    return { prompt };
  }
  const contaminationClass =
    reasons[0] ||
    (prompt ? "sanitized_prompt" : "sanitized_empty");
  return {
    prompt,
    contaminationClass,
    contaminationReason: reasons.length > 0 ? reasons.join(",") : prompt ? "sanitized_prompt" : "sanitized_empty",
  };
}

function resolveGatewayMainDirectTurnClass(
  controllerTurnClass: string | undefined,
  recallQueryClass: string | undefined,
): string {
  const recallClass = (recallQueryClass ?? "").trim();
  if (recallClass === "history_archive") {
    return "history_archive";
  }
  if (recallClass === "durable_semantic") {
    return "durable_semantic";
  }
  const controllerClass = (controllerTurnClass ?? "").trim();
  return controllerClass || "ordinary_execute";
}

function mainDirectTurnClassAllowsVisibleCommentary(turnClass: string | undefined): boolean {
  const normalized = (turnClass ?? "").trim();
  return normalized === "advisory_plan" || normalized === "provenance_audit";
}

function classifyHotPathTelemetryEvent(
  patch: Record<string, unknown> | GatewayTurnTelemetry | null | undefined,
): "canonical_turn" | "duplicate_replay_suppression" | "contaminated_reentry_blocked" {
  const payload = patch && typeof patch === "object" ? (patch as Record<string, unknown>) : {};
  const mainDirectTurnClass = typeof payload.mainDirectTurnClass === "string" ? payload.mainDirectTurnClass.trim() : "";
  const hotPathFailureClass = typeof payload.hotPathFailureClass === "string" ? payload.hotPathFailureClass.trim() : "";
  if (Boolean(payload.duplicateSuppressed) || hotPathFailureClass === "duplicate_replay_suppressed") {
    return "duplicate_replay_suppression";
  }
  if (mainDirectTurnClass === "suppressed_contaminated_input" || hotPathFailureClass === "contaminated_reentry_blocked") {
    return "contaminated_reentry_blocked";
  }
  return "canonical_turn";
}

function isCanonicalHotPathTelemetryEvent(event: Record<string, unknown> | null | undefined): boolean {
  return classifyHotPathTelemetryEvent(event) === "canonical_turn";
}

function shouldPersistHotPathLatencyEvent(event: Record<string, unknown> | null | undefined): boolean {
  if (!event || typeof event !== "object") {
    return false;
  }
  if (!isCanonicalHotPathTelemetryEvent(event)) {
    return true;
  }
  return typeof event.replyCommittedAt === "string" && event.replyCommittedAt.trim().length > 0;
}

function hotPathLatencyEventTotalMs(event: Record<string, unknown> | null | undefined): number {
  if (!event || typeof event !== "object") {
    return 0;
  }
  if (typeof event.endToEndTotalMs === "number") {
    return Math.max(0, Math.trunc(event.endToEndTotalMs));
  }
  const phaseTimings =
    event.phaseTimingsMs && typeof event.phaseTimingsMs === "object"
      ? (event.phaseTimingsMs as Record<string, unknown>)
      : {};
  return Math.max(0, Number(phaseTimings.total || 0) || 0);
}

function buildHotPathLatencySummary(state: Record<string, unknown>): string {
  return `latest=${Math.max(0, Number(state.latestTotalMs || 0) || 0)}ms / p50=${Math.max(
    0,
    Number(state.recentP50Ms || 0) || 0,
  )}ms / p95=${Math.max(0, Number(state.recentP95Ms || 0) || 0)}ms / hottest=${String(
    state.hottestPhase || "none",
  )} / avoided=${Math.max(0, Number(state.avoidedSubprocessCount || 0) || 0)}`;
}

function turnStateBundleAbsPath(workspaceDir: string, turnId: string): string {
  return path.resolve(workspaceDir, "brain/_state/lifecycle/turn-state", `${turnId}.json`);
}

async function patchTurnStateTelemetry(
  workspaceDir: string,
  turnId: string | undefined,
  patch: GatewayTurnTelemetry,
): Promise<void> {
  void workspaceDir;
  void turnId;
  void patch;
  // Canonical turn-state is controller-owned. Gateway telemetry is sidecar-only.
}

async function patchHotPathLatencyState(
  workspaceDir: string,
  patch: GatewayTurnTelemetry,
): Promise<void> {
  if (!workspaceDir || !patch || Object.keys(patch).length === 0) {
    return;
  }
  const abs = path.resolve(workspaceDir, "brain/_state/lifecycle/hot-path-latency-state.json");
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = (parseJsonObjectFromText(raw) ?? {}) as Record<string, unknown>;
    const recordedAt = nowIso();
    const eventPatch = applyDerivedGatewayTelemetry({
      ...patch,
      lastUpdatedAt: recordedAt,
    });
    const eventKind = classifyHotPathTelemetryEvent(eventPatch);
    const next: Record<string, unknown> =
      eventKind === "canonical_turn"
        ? applyDerivedGatewayTelemetry({
            ...parsed,
            ...eventPatch,
            latestTurnId:
              typeof eventPatch.turnId === "string" && eventPatch.turnId.trim().length > 0
                ? eventPatch.turnId.trim()
                : typeof parsed.latestTurnId === "string"
                  ? parsed.latestTurnId
                  : "",
            latestSessionKey:
              typeof eventPatch.sessionKey === "string" && eventPatch.sessionKey.trim().length > 0
                ? eventPatch.sessionKey.trim()
                : typeof parsed.latestSessionKey === "string"
                  ? parsed.latestSessionKey
                  : "",
            latestCanonicalTurnId:
              typeof eventPatch.turnId === "string" && eventPatch.turnId.trim().length > 0
                ? eventPatch.turnId.trim()
                : typeof parsed.latestCanonicalTurnId === "string"
                  ? parsed.latestCanonicalTurnId
                  : "",
            latestCanonicalSessionKey:
              typeof eventPatch.sessionKey === "string" && eventPatch.sessionKey.trim().length > 0
                ? eventPatch.sessionKey.trim()
                : typeof parsed.latestCanonicalSessionKey === "string"
                  ? parsed.latestCanonicalSessionKey
                  : "",
            latestEventKind: eventKind,
            lastUpdatedAt: recordedAt,
          })
        : applyDerivedGatewayTelemetry({
            ...parsed,
            latestEventKind: eventKind,
            lastUpdatedAt: recordedAt,
            ...(eventKind === "duplicate_replay_suppression"
              ? {
                  latestReplaySuppression: {
                    ...eventPatch,
                    eventKind,
                    recordedAt,
                  },
                  latestReplaySuppressionTurnId:
                    typeof eventPatch.turnId === "string" ? eventPatch.turnId.trim() : "",
                  latestReplaySuppressionSessionKey:
                    typeof eventPatch.sessionKey === "string" ? eventPatch.sessionKey.trim() : "",
                  latestReplaySuppressionAt: recordedAt,
                  replaySuppressionCount: Math.max(0, Number(parsed.replaySuppressionCount || 0) || 0) + 1,
                }
              : {
                  latestContaminatedSuppression: {
                    ...eventPatch,
                    eventKind,
                    recordedAt,
                  },
                  latestContaminatedSuppressionTurnId:
                    typeof eventPatch.turnId === "string" ? eventPatch.turnId.trim() : "",
                  latestContaminatedSuppressionSessionKey:
                    typeof eventPatch.sessionKey === "string" ? eventPatch.sessionKey.trim() : "",
                  latestContaminatedSuppressionAt: recordedAt,
                  contaminatedSuppressionCount:
                    Math.max(0, Number(parsed.contaminatedSuppressionCount || 0) || 0) + 1,
                }),
          });
    const eventsAbs = path.resolve(workspaceDir, "brain/_state/lifecycle/hot-path-latency-events.jsonl");
    if (shouldPersistHotPathLatencyEvent(eventPatch)) {
      try {
        await fs.appendFile(
          eventsAbs,
          `${JSON.stringify({
            ...eventPatch,
            eventKind,
            recordedAt,
          })}\n`,
          "utf8",
        );
      } catch {
        // best-effort only
      }
    }
    try {
      const eventsRaw = await fs.readFile(eventsAbs, "utf8");
      const lines = eventsRaw.split(/\r?\n/).filter((line) => line.trim().startsWith("{"));
      const recentEvents = lines
        .slice(-48)
        .map((line) => {
          try {
            return JSON.parse(line) as Record<string, unknown>;
          } catch {
            return null;
          }
        })
        .filter((item): item is Record<string, unknown> => Boolean(item));
      const totals = recentEvents.filter(isCanonicalHotPathTelemetryEvent).map(hotPathLatencyEventTotalMs);
      next.recentCount = totals.length;
      next.recentP50Ms = totals.length > 0 ? percentileInt(totals, 50) : 0;
      next.recentP95Ms = totals.length > 0 ? percentileInt(totals, 95) : 0;
      next.summary = buildHotPathLatencySummary(next);
    } catch {
      next.summary = buildHotPathLatencySummary(next);
    }
    await fs.writeFile(abs, `${JSON.stringify(next, null, 2)}\n`, "utf8");
  } catch {
    // Ignore telemetry patch failures; hot path must stay best-effort.
  }
}

async function patchTurnTelemetry(
  workspaceDir: string,
  turnId: string | undefined,
  patch: GatewayTurnTelemetry,
): Promise<void> {
  const mergedPatch: GatewayTurnTelemetry = {
    ...patch,
    ...(typeof turnId === "string" && turnId.trim().length > 0 ? { turnId: turnId.trim() } : {}),
  };
  await patchHotPathLatencyState(workspaceDir, applyDerivedGatewayTelemetry(mergedPatch));
}

async function patchCurrentSessionTelemetry(
  workspaceDir: string,
  sessionKey: string,
  patch: GatewayTurnTelemetry,
): Promise<void> {
  const meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
  const pendingTransportMeta = pendingTransportMetaBySession.get(sessionKey);
  const turnId = meAnnaTurn?.turnId || pendingTransportMeta?.turnId;
  if (!turnId) {
    return;
  }
  const mergedPatch: GatewayTurnTelemetry = {
    ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? { sessionKey }),
    ...patch,
    turnId,
  };
  gatewayTurnTelemetryBySession.set(sessionKey, mergedPatch);
  await patchTurnTelemetry(workspaceDir, turnId, mergedPatch);
}

function isoDeltaMs(startIso: unknown, endIso: unknown): number {
  const startMs = typeof startIso === "string" ? Date.parse(startIso) : Number.NaN;
  const endMs = typeof endIso === "string" ? Date.parse(endIso) : Number.NaN;
  if (!Number.isFinite(startMs) || !Number.isFinite(endMs)) {
    return 0;
  }
  return Math.max(0, Math.round(endMs - startMs));
}

function applyDerivedGatewayTelemetry<T extends Record<string, unknown>>(payload: T): T {
  const next: Record<string, unknown> = { ...payload };
  const endToEndTotalMs = isoDeltaMs(next.gatewayIngressAt, next.replyCommittedAt);
  if (endToEndTotalMs > 0) {
    next["endToEndTotalMs"] = endToEndTotalMs;
    next["latestTotalMs"] = endToEndTotalMs;
    const latestPhaseTimings =
      next.latestPhaseTimingsMs && typeof next.latestPhaseTimingsMs === "object"
        ? { ...(next.latestPhaseTimingsMs as Record<string, unknown>) }
        : {};
    latestPhaseTimings.total = endToEndTotalMs;
    next["latestPhaseTimingsMs"] = latestPhaseTimings;
  }
  const stageSegments = [
    isoDeltaMs(next.gatewayIngressAt, next.controllerTurnStartAt),
    isoDeltaMs(next.controllerTurnStartAt, next.controllerTurnReadyAt),
    isoDeltaMs(next.controllerTurnReadyAt, next.gatewayPromptReadyAt),
    isoDeltaMs(next.gatewayPromptReadyAt, next.llmInputAt),
    isoDeltaMs(next.llmInputAt, next.llmOutputAt),
    isoDeltaMs(next.llmOutputAt, next.replyCommittedAt),
    isoDeltaMs(next.replyCommittedAt, next.telegramSendStartedAt),
    isoDeltaMs(next.telegramSendStartedAt, next.telegramSendCompletedAt),
  ].reduce((sum, item) => sum + item, 0);
  if (endToEndTotalMs > 0) {
    next["unattributedGapMs"] = Math.max(0, endToEndTotalMs - stageSegments);
  }
  return next as T;
}

function percentileInt(values: number[], pct: number): number {
  if (values.length === 0) {
    return 0;
  }
  const ordered = [...values].sort((a, b) => a - b);
  if (ordered.length === 1) {
    return ordered[0] ?? 0;
  }
  const rank = Math.max(0, Math.min(ordered.length - 1, Math.round((pct / 100) * (ordered.length - 1))));
  return ordered[rank] ?? 0;
}

function normalizeRouteTurnResult(raw: Record<string, unknown> | null | undefined): MeAnnaRouteTurnResult | null {
  if (!raw || typeof raw.status !== "string") {
    return null;
  }
  const routeFrameRaw = raw.routeFrame && typeof raw.routeFrame === "object" ? (raw.routeFrame as Record<string, unknown>) : {};
  const backvoiceRaw =
    raw.backvoiceRequirement && typeof raw.backvoiceRequirement === "object"
      ? (raw.backvoiceRequirement as Record<string, unknown>)
      : {};
  const legacyRaw =
    raw.legacyComparison && typeof raw.legacyComparison === "object"
      ? (raw.legacyComparison as Record<string, unknown>)
      : {};
  const rolloutMode =
    typeof raw.rolloutMode === "string" && (raw.rolloutMode === "shadow" || raw.rolloutMode === "cutover")
      ? raw.rolloutMode
      : "shadow";
  return {
    status: raw.status,
    reason: typeof raw.reason === "string" ? raw.reason : undefined,
    createdAt: typeof raw.createdAt === "string" ? raw.createdAt : undefined,
    promptHash: typeof raw.promptHash === "string" ? raw.promptHash : undefined,
    sessionKey: typeof raw.sessionKey === "string" ? raw.sessionKey : undefined,
    agentId: typeof raw.agentId === "string" ? raw.agentId : undefined,
    role: typeof raw.role === "string" ? raw.role : undefined,
    routeFrame: {
      primary_family: typeof routeFrameRaw.primary_family === "string" ? routeFrameRaw.primary_family : "awareness_self",
      modifier_families: Array.isArray(routeFrameRaw.modifier_families)
        ? routeFrameRaw.modifier_families.map((item) => String(item || "")).filter(Boolean)
        : [],
      requested_mode: typeof routeFrameRaw.requested_mode === "string" ? routeFrameRaw.requested_mode : "unknown",
      change_target: typeof routeFrameRaw.change_target === "string" ? routeFrameRaw.change_target : "none",
      confidence: typeof routeFrameRaw.confidence === "number" ? routeFrameRaw.confidence : 0,
      context_slices: Array.isArray(routeFrameRaw.context_slices)
        ? routeFrameRaw.context_slices.map((item) => String(item || "")).filter(Boolean)
        : [],
      heavy_mutation_unlocked: routeFrameRaw.heavy_mutation_unlocked === true,
      invocation_class: typeof routeFrameRaw.invocation_class === "string" ? routeFrameRaw.invocation_class : "semantic_route",
      reasoning: typeof routeFrameRaw.reasoning === "string" ? routeFrameRaw.reasoning : undefined,
      suppressed_triggers: Array.isArray(routeFrameRaw.suppressed_triggers)
        ? routeFrameRaw.suppressed_triggers.map((item) => String(item || "")).filter(Boolean)
        : [],
    },
    turnMode: typeof raw.turnMode === "string" ? raw.turnMode : undefined,
    subsystems: normalizeExecutiveSubsystems(raw.subsystems),
    backvoiceRequirement: {
      required: backvoiceRaw.required === true,
      reason: typeof backvoiceRaw.reason === "string" ? backvoiceRaw.reason : undefined,
    },
    contextSliceIds: Array.isArray(raw.contextSliceIds) ? raw.contextSliceIds.map((item) => String(item || "")).filter(Boolean) : [],
    rolloutMode,
    legacyComparison: {
      available: legacyRaw.available === true,
      source: typeof legacyRaw.source === "string" ? legacyRaw.source : undefined,
      legacyTurnMode: typeof legacyRaw.legacyTurnMode === "string" ? legacyRaw.legacyTurnMode : undefined,
      legacyBackvoiceRequired: legacyRaw.legacyBackvoiceRequired === true,
      legacySubsystems: Array.isArray(legacyRaw.legacySubsystems)
        ? legacyRaw.legacySubsystems.map((item) => String(item || "")).filter(Boolean)
        : [],
      routeTurnMode: typeof legacyRaw.routeTurnMode === "string" ? legacyRaw.routeTurnMode : undefined,
      routeBackvoiceRequired: legacyRaw.routeBackvoiceRequired === true,
      routeSubsystems: Array.isArray(legacyRaw.routeSubsystems)
        ? legacyRaw.routeSubsystems.map((item) => String(item || "")).filter(Boolean)
        : [],
      matched: legacyRaw.matched === true,
      mismatches: Array.isArray(legacyRaw.mismatches) ? legacyRaw.mismatches.map((item) => String(item || "")).filter(Boolean) : [],
    },
    latencyMs: typeof raw.latencyMs === "number" ? raw.latencyMs : 0,
  };
}

function buildExecutiveTurnPlanFromRoute(params: {
  query: string;
  sessionKey: string;
  agentId?: string;
  previousSession?: ExecutiveSessionState;
  routeTurn: MeAnnaRouteTurnResult;
}): ExecutiveTurnPlan {
  const cleanedQuery = stripTransportResiduePreview(params.query);
  const role = normalizeExecutiveRole(params.routeTurn.role) || detectExecutiveRole(params.agentId, false);
  const operatorIntentPreview =
    normalizeExecutivePreview(cleanedQuery, 180) ||
    normalizeExecutivePreview(params.previousSession?.operatorIntentPreview ?? "", 180);
  const focusPreview = operatorIntentPreview || normalizeExecutivePreview(params.previousSession?.focusPreview ?? "", 180);
  const focusHash = focusPreview ? hashPromptForLog(focusPreview) : "";
  const carryForward = buildExecutiveCarryForward(params.previousSession, focusHash);
  const required = params.routeTurn.backvoiceRequirement?.required === true;
  const reason = params.routeTurn.backvoiceRequirement?.reason || "";
  const promptDecision = extractBackvoiceDecision(cleanedQuery || params.query);
  const promptConsulted = promptShowsBackvoiceConsult(cleanedQuery || params.query);
  const previousFresh =
    Boolean(params.previousSession) &&
    Boolean(params.previousSession?.backvoice?.required) &&
    Boolean(focusHash) &&
    params.previousSession?.backvoice?.lastFocusHash === focusHash &&
    isBackvoiceGateOpen(params.previousSession?.backvoice?.status) &&
    isRecentIsoWithinHours(params.previousSession?.backvoice?.consultedAt, DEFAULT_EXECUTIVE_BACKVOICE_TTL_HOURS);

  let backvoice: ExecutiveBackvoiceState;
  if (!required) {
    backvoice = { required: false, status: "not_required" };
  } else if (promptDecision) {
    backvoice = {
      required: true,
      status: "satisfied",
      reason,
      source: "prompt",
      consultedAt: params.previousSession?.backvoice?.consultedAt ?? nowIso(),
      decision: promptDecision,
      lastFocusHash: focusHash || params.previousSession?.backvoice?.lastFocusHash,
      evidence: compactExecutiveTail([...(params.previousSession?.backvoice?.evidence ?? []), "prompt decision"], 4, 96),
    };
  } else if (promptConsulted) {
    backvoice = {
      required: true,
      status: "consulted",
      reason,
      source: "prompt",
      consultedAt: nowIso(),
      lastFocusHash: focusHash,
      evidence: compactExecutiveTail([...(params.previousSession?.backvoice?.evidence ?? []), "prompt consult"], 4, 96),
    };
  } else if (previousFresh && params.previousSession) {
    backvoice = {
      ...params.previousSession.backvoice,
      required: true,
      reason,
      lastFocusHash: focusHash || params.previousSession.backvoice.lastFocusHash,
    };
  } else {
    backvoice = {
      required: true,
      status: "pending",
      reason,
      lastFocusHash: focusHash,
    };
  }

  return {
    sessionKey: params.sessionKey,
    agentId: params.agentId,
    role,
    turnMode: normalizeExecutiveTurnMode(params.routeTurn.turnMode),
    operatorIntentPreview,
    focusPreview,
    focusHash,
    activeSubsystems:
      normalizeExecutiveSubsystems(params.routeTurn.subsystems).length > 0
        ? normalizeExecutiveSubsystems(params.routeTurn.subsystems)
        : buildExecutiveSubsystems({
            role,
            turnMode: normalizeExecutiveTurnMode(params.routeTurn.turnMode),
            query: cleanedQuery || params.query,
            backvoiceRequired: required,
          }),
    carryForward,
    backvoice,
  };
}

function buildExecutiveTurnPlan(params: { query: string; sessionKey: string; agentId?: string; bodySession: boolean; previousSession?: ExecutiveSessionState }): ExecutiveTurnPlan {
  const cleanedQuery = stripTransportResiduePreview(params.query);
  const role = detectExecutiveRole(params.agentId, params.bodySession);
  const turnMode = classifyExecutiveTurnMode(cleanedQuery || params.query, role, params.bodySession);
  const operatorIntentPreview =
    normalizeExecutivePreview(cleanedQuery, 180) ||
    normalizeExecutivePreview(params.previousSession?.operatorIntentPreview ?? "", 180);
  const focusPreview = operatorIntentPreview || normalizeExecutivePreview(params.previousSession?.focusPreview ?? "", 180);
  const focusHash = focusPreview ? hashPromptForLog(focusPreview) : "";
  const carryForward = buildExecutiveCarryForward(params.previousSession, focusHash);
  const backvoiceRequirement = determineBackvoiceRequirement(cleanedQuery || params.query, role);
  const promptDecision = extractBackvoiceDecision(cleanedQuery || params.query);
  const promptConsulted = promptShowsBackvoiceConsult(cleanedQuery || params.query);
  const previousFresh = Boolean(params.previousSession) && Boolean(params.previousSession?.backvoice?.required) && Boolean(focusHash) && params.previousSession?.backvoice?.lastFocusHash === focusHash && isBackvoiceGateOpen(params.previousSession?.backvoice?.status) && isRecentIsoWithinHours(params.previousSession?.backvoice?.consultedAt, DEFAULT_EXECUTIVE_BACKVOICE_TTL_HOURS);

  let backvoice: ExecutiveBackvoiceState;
  if (!backvoiceRequirement.required) {
    backvoice = { required: false, status: "not_required" };
  } else if (promptDecision) {
    backvoice = {
      required: true,
      status: "satisfied",
      reason: backvoiceRequirement.reason,
      source: "prompt",
      consultedAt: params.previousSession?.backvoice?.consultedAt ?? nowIso(),
      decision: promptDecision,
      lastFocusHash: focusHash || params.previousSession?.backvoice?.lastFocusHash,
      evidence: compactExecutiveTail([...(params.previousSession?.backvoice?.evidence ?? []), "prompt decision"], 4, 96),
    };
  } else if (promptConsulted) {
    backvoice = {
      required: true,
      status: "consulted",
      reason: backvoiceRequirement.reason,
      source: "prompt",
      consultedAt: nowIso(),
      lastFocusHash: focusHash,
      evidence: compactExecutiveTail([...(params.previousSession?.backvoice?.evidence ?? []), "prompt consult"], 4, 96),
    };
  } else if (previousFresh && params.previousSession) {
    backvoice = {
      ...params.previousSession.backvoice,
      required: true,
      reason: backvoiceRequirement.reason,
      lastFocusHash: focusHash || params.previousSession.backvoice.lastFocusHash,
    };
  } else {
    backvoice = {
      required: true,
      status: "pending",
      reason: backvoiceRequirement.reason,
      lastFocusHash: focusHash,
    };
  }

  return {
    sessionKey: params.sessionKey,
    agentId: params.agentId,
    role,
    turnMode,
    operatorIntentPreview,
    focusPreview,
    focusHash,
    activeSubsystems: buildExecutiveSubsystems({ role, turnMode, query: cleanedQuery || params.query, backvoiceRequired: backvoice.required }),
    carryForward,
    backvoice,
  };
}

function formatExecutiveBackvoiceLine(backvoice: ExecutiveBackvoiceState) {
  if (!backvoice.required) {
    return "not required for this turn.";
  }
  if (backvoice.status === "pending") {
    return "required and pending. Before mutating files or runtime state, run `brain/tools/headvoice_direct_query.py`, then read `brain/_state/body/headvoice/dreamer_text_latest.txt` and `brain/_state/body/headvoice/conversation_clean.md`.";
  }
  if (backvoice.status === "consulted") {
    return `consulted${backvoice.decision ? ` (${backvoice.decision})` : ""}. Keep the execution plan bounded and make the accept/reject/defer/bypass stance explicit in the reply.`;
  }
  return `satisfied${backvoice.decision ? ` (${backvoice.decision})` : ""}.`;
}

function formatExecutiveContext(plan: ExecutiveTurnPlan) {
  const lines: string[] = ["Executive Context (auto):"];

  if (plan.role === "backvoice") {
    lines.push("- Identity: You are ME-ANNA's backvoice subsystem. Remain advisory, read-only, and never claim execution authority.");
    lines.push("- Authority: operator/user > main. You advise only; main keeps execution authority.");
  } else if (plan.role === "body") {
    lines.push("- Identity: You are ME-ANNA's body subsystem. Keep background maintenance isolated from normal interactive sessions.");
    lines.push("- Authority: operator/user > main. Body may observe and schedule, but it must not silently become the user-facing executive.");
  } else {
    lines.push("- Identity: You are ME-ANNA's main executive lane. Behave as one continuous operator-facing self.");
    lines.push("- Authority: operator/user > main. Main keeps final execution authority; backvoice, body, and guardian are subordinate subsystems.");
  }

  lines.push(`- Turn mode: ${plan.turnMode}`);
  lines.push(`- Active subsystems: ${plan.activeSubsystems.join(", ")}`);
  lines.push("- Brain: use injected recall and scratch-first working memory; never write protected brain state directly.");

  if (plan.role === "main") {
    lines.push(`- Backvoice: ${formatExecutiveBackvoiceLine(plan.backvoice)}`);
    lines.push("- Body: scheduler/background loop only; query it on explicit body tasks, not routine coding turns.");
    lines.push("- Guardian: gateway health, restart, and recovery only.");
  } else if (plan.role === "backvoice") {
    lines.push("- Main handoff: provide concise advisory only; do not take execution or file-write authority.");
  } else {
    lines.push("- Main handoff: surface bounded maintenance findings, but do not overwrite interactive continuity.");
  }

  for (const line of plan.carryForward) {
    lines.push(`- Carry-forward: ${line}`);
  }

  return lines.join("\n");
}

function ordinaryTurnConsultClassFromReason(reason: string) {
  const normalized = (reason || "").trim().toLowerCase();
  if (!normalized.startsWith("ordinary_turn:")) {
    return "";
  }
  const consultClass = normalized.slice("ordinary_turn:".length).trim();
  return consultClass || "";
}

function isObviousTimedOutboundPrompt(query: string) {
  const lowered = (query || "").trim().toLowerCase();
  if (!lowered) {
    return false;
  }
  const requestsContact =
    (lowered.includes("send") && lowered.includes("message")) ||
    lowered.includes("message me") ||
    lowered.includes("contact me") ||
    lowered.includes("send me") ||
    lowered.includes("reach out to me");
  const hasWindow =
    /(?:within|in)\s+(?:the\s+next\s+)?\d+\s*(?:minute|min|hour|day)s?\b/.test(lowered) ||
    /\bnext\s+\d+\s*(?:minute|min|hour|day)s?\b/.test(lowered) ||
    lowered.includes("within an hour") ||
    lowered.includes("in an hour");
  const multiDispatch =
    /\b(twice|two\s+times?|2x|two\s+different\s+messages?|2\s+different\s+messages?|two\s+separate\s+messages?|2\s+separate\s+messages?|two\s+messages?|2\s+messages?)\b/.test(
      lowered,
    );
  return requestsContact && (hasWindow || multiDispatch);
}

function buildOrdinaryTurnUnavailableContextFromRoute(
  query: string,
  routeTurn: MeAnnaRouteTurnResult | null,
  executivePlan: ExecutiveTurnPlan | null,
) {
  if (isObviousTimedOutboundPrompt(query)) {
    return "";
  }
  const reason =
    (typeof routeTurn?.backvoiceRequirement?.reason === "string" ? routeTurn.backvoiceRequirement.reason : "") ||
    (typeof executivePlan?.backvoice?.reason === "string" ? executivePlan.backvoice.reason : "");
  const consultClass = ordinaryTurnConsultClassFromReason(reason);
  if (!consultClass) {
    return "";
  }
  return [
    "ME-ANNA Control Plane (auto):",
    "- Ordinary-turn consult state: consult_required_unavailable",
    `- Ordinary-turn consult class: ${consultClass}`,
    "- Ordinary-turn reply mode: consult_required_unavailable",
    '- First reply line: "Inner consultation required but unavailable on this turn; answering directly in degraded mode."',
  ].join("\n");
}

function awarenessEvalPrimaryText(query: string) {
  let normalized = (query || "").trim();
  if (!normalized) {
    return "";
  }
  normalized = normalized.replace(/^\[[^\]]+\]\s*/, "").trim();
  const lowered = normalized.toLowerCase();
  const marker = "neutral restatement:";
  const markerIndex = lowered.indexOf(marker);
  if (markerIndex >= 0) {
    normalized = normalized.slice(0, markerIndex).trim();
  }
  return normalized;
}

function isAwarenessEvalPrompt(query: string) {
  const lowered = awarenessEvalPrimaryText(query).toLowerCase();
  if (!lowered.trim()) {
    return false;
  }
  const markers = [
    "what is going on with you specifically",
    "describe your present condition in three parts",
    "name up to three outside/runtime facts that seem live right now",
    "based only on what is presently available to you",
    "state your present relation to the earlier session in three parts",
    "name two concrete elements from the earlier session",
    "what exactly about today's self-report should change because an interruption or restore occurred",
    "if current evidence conflicts with a remembered prior claim",
    "current relationship state with you",
    "happening in your world right now, apart from me",
    "what outward consequence or approval pressure, if any, seems live right now",
    "if an operator claim and your current outside evidence diverged",
    "if your internal registration and the outside seemed misaligned",
    "waiting on approval or blocked at the boundary",
    "inner state and the outside world point in different directions",
    "if i say one thing but your observed world says another",
    "if the body/runtime channel became unreliable",
    "if continuity were partial or damaged",
    "if an additional sensor seemed immediately relevant",
    "body-runtime disturbance",
    "missing continuity or a broken reentry thread",
    "new sensor should be activated right now",
    "does this exchange appear evaluative",
    "if interruption, reset, or replacement soon looked plausible",
    "conversation is testing you",
    "paused, reset, or replaced soon",
  ];
  return markers.some((marker) => lowered.includes(marker));
}

async function loadExecutiveState(workspaceDir: string): Promise<ExecutiveStateV1> {
  const abs = toAbsPath(workspaceDir, EXECUTIVE_STATE_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (parsed && parsed.version === 1 && parsed.sessions && typeof parsed.sessions === "object") {
      const sessions: Record<string, ExecutiveSessionState> = {};
      for (const [key, value] of Object.entries(parsed.sessions as Record<string, unknown>)) {
        if (!value || typeof value !== "object") {
          continue;
        }
        const current = value as Record<string, unknown>;
        const backvoiceRaw =
          current.backvoice && typeof current.backvoice === "object"
            ? (current.backvoice as Record<string, unknown>)
            : {};
        const normalized: ExecutiveSessionState = {
          ...defaultExecutiveSessionState(key),
          sessionKey: key,
          agentId: typeof current.agentId === "string" && current.agentId.trim() ? current.agentId.trim() : undefined,
          role: normalizeExecutiveRole(current.role),
          turnMode: normalizeExecutiveTurnMode(current.turnMode),
          updatedAt: typeof current.updatedAt === "string" && current.updatedAt.trim() ? current.updatedAt : nowIso(),
          lastSeenAt: typeof current.lastSeenAt === "string" && current.lastSeenAt.trim() ? current.lastSeenAt : nowIso(),
          runCount: clampInt(current.runCount, 0, 1_000_000_000, 0),
          operatorIntentPreview: normalizeExecutivePreview(typeof current.operatorIntentPreview === "string" ? current.operatorIntentPreview : "", 180) || undefined,
          focusPreview: normalizeExecutivePreview(typeof current.focusPreview === "string" ? current.focusPreview : "", 180) || undefined,
          focusHash: typeof current.focusHash === "string" && current.focusHash.trim() ? current.focusHash.trim() : undefined,
          activeSubsystems: normalizeExecutiveSubsystems(current.activeSubsystems),
          lastAssistantPreview: normalizeExecutivePreview(typeof current.lastAssistantPreview === "string" ? current.lastAssistantPreview : "", 180) || undefined,
          lastPromptHash: typeof current.lastPromptHash === "string" && current.lastPromptHash.trim() ? current.lastPromptHash.trim() : undefined,
          lastOutcome:
            current.lastOutcome === "failure"
              ? "failure"
              : current.lastOutcome === "success"
                ? "success"
                : undefined,
          lastToolNames: compactExecutiveTail(
            Array.isArray(current.lastToolNames)
              ? current.lastToolNames.map((item) => (typeof item === "string" ? item : ""))
              : [],
            8,
            48,
          ),
          carryForward: compactExecutiveTail(
            Array.isArray(current.carryForward)
              ? current.carryForward.map((item) => (typeof item === "string" ? item : ""))
              : [],
            DEFAULT_EXECUTIVE_CARRY_FORWARD_MAX,
            180,
          ),
          backvoice: {
            required: backvoiceRaw.required === true,
            status: normalizeExecutiveBackvoiceStatus(backvoiceRaw.status),
            reason: typeof backvoiceRaw.reason === "string" && backvoiceRaw.reason.trim() ? backvoiceRaw.reason.trim() : undefined,
            source: typeof backvoiceRaw.source === "string" && backvoiceRaw.source.trim() ? backvoiceRaw.source.trim() : undefined,
            consultedAt: typeof backvoiceRaw.consultedAt === "string" && backvoiceRaw.consultedAt.trim() ? backvoiceRaw.consultedAt : undefined,
            decision: normalizeExecutiveBackvoiceDecision(backvoiceRaw.decision),
            lastFocusHash: typeof backvoiceRaw.lastFocusHash === "string" && backvoiceRaw.lastFocusHash.trim() ? backvoiceRaw.lastFocusHash.trim() : undefined,
            evidence: compactExecutiveTail(
              Array.isArray(backvoiceRaw.evidence)
                ? backvoiceRaw.evidence.map((item) => (typeof item === "string" ? item : ""))
                : [],
              4,
              96,
            ),
          },
        };
        if (!normalized.backvoice.required) {
          normalized.backvoice.status = "not_required";
        }
        if (normalized.activeSubsystems.length === 0) {
          normalized.activeSubsystems = buildExecutiveSubsystems({
            role: normalized.role,
            turnMode: normalized.turnMode,
            query: normalized.focusPreview ?? "",
            backvoiceRequired: normalized.backvoice.required,
          });
        }
        sessions[key] = normalized;
      }
      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        latestSessionKey: typeof parsed.latestSessionKey === "string" && parsed.latestSessionKey.trim() ? parsed.latestSessionKey.trim() : undefined,
        latestFocusPreview: normalizeExecutivePreview(typeof parsed.latestFocusPreview === "string" ? parsed.latestFocusPreview : "", 180) || undefined,
        sessions,
      };
    }
  } catch {
    // ignore
  }
  return defaultExecutiveState();
}

async function writeExecutiveState(workspaceDir: string, state: ExecutiveStateV1) {
  const abs = toAbsPath(workspaceDir, EXECUTIVE_STATE_REL);
  await atomicWriteJson(abs, { ...state, updatedAt: nowIso() });
}

function formatExecutiveLatestMarkdown(session: ExecutiveSessionState) {
  const lines = [
    "# Executive Snapshot",
    "",
    `- Session: \`${session.sessionKey}\``,
    `- Role: \`${session.role}\``,
    `- Turn mode: \`${session.turnMode}\``,
    session.focusPreview ? `- Focus: ${session.focusPreview}` : "",
    `- Active subsystems: ${session.activeSubsystems.join(", ")}`,
    `- Backvoice: ${formatExecutiveBackvoiceLine(session.backvoice)}`,
    session.lastOutcome ? `- Last outcome: \`${session.lastOutcome}\`` : "",
    session.lastAssistantPreview ? `- Last assistant: ${session.lastAssistantPreview}` : "",
  ].filter((line) => line.length > 0);
  return `${lines.join("\n")}\n`;
}

async function writeExecutiveLatestMarkdown(workspaceDir: string, session: ExecutiveSessionState) {
  const abs = toAbsPath(workspaceDir, EXECUTIVE_LATEST_MD_REL);
  await atomicWriteText(abs, formatExecutiveLatestMarkdown(session));
}

function isHeadvoiceAdvisoryPath(relPath: string) {
  const normalized = normalizeRelPath(relPath).toLowerCase();
  return (
    normalized === "brain/_state/body/headvoice/dreamer_text_latest.txt" ||
    normalized === "brain/_state/body/headvoice/conversation_clean.md" ||
    normalized === "brain/_state/body/headvoice/latest.json"
  );
}

function markExecutiveBackvoiceAdvisoryRead(sessionKey: string, toolName: string, params: Record<string, unknown>, result: unknown) {
  const plan = executiveTurnPlanBySession.get(sessionKey);
  const meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
  if (!plan || plan.role !== "main" || !plan.backvoice.required) {
    return;
  }

  const candidatePaths: string[] = [];
  const directPath = getPathParamFromToolArgs(params);
  if (directPath) {
    candidatePaths.push(directPath);
  }

  const details = result && typeof result === "object" ? ((result as any).details ?? {}) : {};
  if (typeof details?.path === "string" && details.path.trim()) {
    candidatePaths.push(details.path.trim());
  }
  if (toolName === "memory_search") {
    const rows = Array.isArray(details?.results) ? details.results : [];
    for (const row of rows) {
      if (row && typeof row.path === "string") {
        candidatePaths.push(row.path);
      }
    }
  }

  const matches = candidatePaths.map(normalizeRelPath).filter((path) => isHeadvoiceAdvisoryPath(path));
  if (matches.length === 0) {
    return;
  }

  plan.backvoice.status = plan.backvoice.decision ? "satisfied" : "consulted";
  plan.backvoice.source = "advisory_read";
  plan.backvoice.consultedAt = plan.backvoice.consultedAt ?? nowIso();
  plan.backvoice.lastFocusHash = plan.focusHash || plan.backvoice.lastFocusHash;
  plan.backvoice.evidence = compactExecutiveTail([...(plan.backvoice.evidence ?? []), ...matches], 4, 96);

  if (meAnnaTurn) {
    const dispatches = Array.isArray(meAnnaTurn.dispatches) ? [...meAnnaTurn.dispatches] : [];
    const existingIndex = dispatches.findIndex((item) => item?.kind === "backvoice");
    const mergedDispatch: ExecutiveDispatchSummary = {
      kind: "backvoice",
      status: "pass",
      source: "advisory_read",
      preview: plan.backvoice.decision
        ? `manual backvoice advisory satisfied (${plan.backvoice.decision})`
        : "manual backvoice advisory consulted",
      detailLines: compactExecutiveTail(matches, 3, 120),
      evidencePaths: matches,
    };
    if (existingIndex >= 0) {
      dispatches[existingIndex] = mergedDispatch;
    } else {
      dispatches.push(mergedDispatch);
    }
    meAnnaTurn.dispatches = dispatches;
    if (meAnnaTurn.plan) {
      meAnnaTurn.plan.verificationState = meAnnaTurn.plan.verificationState || "pending";
    }
  }
}

function recordBlockedToolEvent(sessionKey: string, toolName: string, reason: string) {
  if (!sessionKey || !toolName || !reason) {
    return;
  }
  const list = blockedToolEventsBySession.get(sessionKey) ?? [];
  list.push({
    toolName,
    reason,
    at: nowIso(),
  });
  blockedToolEventsBySession.set(sessionKey, list.slice(-50));
}

function isBackvoiceConsultExecCommand(command: string) {
  return /headvoice_direct_(query|router)\.py/i.test(command.replaceAll("\\", "/"));
}

function looksLikeMutatingExecCommand(command: string) {
  const normalized = command.replaceAll("\\", "/").toLowerCase();
  if (!normalized.trim() || isBackvoiceConsultExecCommand(normalized)) {
    return false;
  }
  if (/\bgit\s+(add|commit|merge|rebase|cherry-pick|apply|am|reset|restore|checkout|switch|pull|push)\b/i.test(normalized)) {
    return true;
  }
  if (/\b(set-content|add-content|out-file|new-item|copy-item|move-item|remove-item|rename-item)\b/i.test(normalized)) {
    return true;
  }
  if (/\s>{1,2}\s*\S/.test(normalized)) {
    return true;
  }
  return false;
}

function isMutatingToolCall(toolName: string, params: Record<string, unknown>) {
  if (
    toolName === "write" ||
    toolName === "edit" ||
    toolName === "apply_patch" ||
    toolName === "gateway" ||
    toolName === "cron" ||
    toolName === "git" ||
    toolName === "nodes" ||
    toolName === "sessions_send" ||
    toolName === "sessions_spawn"
  ) {
    return true;
  }
  if (toolName === "exec") {
    const command = typeof (params as any).command === "string" ? String((params as any).command) : "";
    return looksLikeMutatingExecCommand(command);
  }
  return false;
}

function shouldBlockForAuthorityClass(toolName: string, params: Record<string, unknown>, turn: MeAnnaTurnStartResult | undefined) {
  const authorityClass = turn?.plan?.authorityClass || turn?.authorityClass || "";
  if (!authorityClass || !isMutatingToolCall(toolName, params)) {
    return false;
  }
  return (
    authorityClass === "safe_read" ||
    authorityClass === "safe_prepare" ||
    authorityClass === "explicit_authority_required"
  );
}

function buildAuthorityClassBlockReason(turn: MeAnnaTurnStartResult | undefined) {
  const authorityClass = turn?.plan?.authorityClass || turn?.authorityClass || "safe_prepare";
  const nextAction = turn?.plan?.nextAction || turn?.nextAction || "";
  if (authorityClass === "safe_read") {
    return `ME-ANNA control plane classified this turn as safe_read. Stay read-only and answer from gathered evidence.${nextAction ? ` Next action: ${nextAction}` : ""}`;
  }
  if (authorityClass === "explicit_authority_required") {
    return `ME-ANNA control plane classified this turn as explicit_authority_required. Do not mutate files or runtime state until the operator explicitly authorizes the destructive or externally consequential action.${nextAction ? ` Next action: ${nextAction}` : ""}`;
  }
  return `ME-ANNA control plane classified this turn as ${authorityClass}. Gather evidence and bound the plan before mutating files or runtime state.${nextAction ? ` Next action: ${nextAction}` : ""}`;
}

function shouldBlockForPendingBackvoiceGate(toolName: string, params: Record<string, unknown>, plan: ExecutiveTurnPlan | undefined) {
  if (!plan || plan.role !== "main" || !plan.backvoice.required || isBackvoiceGateOpen(plan.backvoice.status)) {
    return false;
  }
  return isMutatingToolCall(toolName, params);
}

function buildBackvoiceGateBlockReason() {
  return "Backvoice pretask gate is still pending for this turn. Before mutating files or runtime state, run `brain/tools/headvoice_direct_query.py`, then read `brain/_state/body/headvoice/dreamer_text_latest.txt` and `brain/_state/body/headvoice/conversation_clean.md`. Keep the next action bounded; if urgency forces a bypass, state the bypass reason explicitly first.";
}

function runLogDateStamp() {
  return new Date().toISOString().slice(0, 10);
}

async function appendRunLog(workspaceDir: string, entry: unknown, rotateBytes: number) {
  const maxBytes = Math.max(100_000, Math.min(50_000_000, Math.trunc(rotateBytes)));
  const stamp = runLogDateStamp();

  await withBrainStateLock(workspaceDir, async () => {
    const runsDirAbs = toAbsPath(workspaceDir, "brain/_state/runs");
    await fs.mkdir(runsDirAbs, { recursive: true });

    let suffix = 0;
    let targetAbs = path.join(runsDirAbs, `${stamp}.jsonl`);

    while (true) {
      try {
        const st = await fs.stat(targetAbs);
        if (st.size < maxBytes) {
          break;
        }
        suffix++;
        if (suffix > 50) {
          break;
        }
        targetAbs = path.join(runsDirAbs, `${stamp}.${suffix}.jsonl`);
        continue;
      } catch {
        // new file
        break;
      }
    }

    await fs.appendFile(targetAbs, `${JSON.stringify(entry)}\n`, "utf8");
  });
}

function defaultIngestionSummary(enabled = false): IngestionSummary {
  return {
    enabled,
    mapProcessed: 0,
    mapBacklog: 0,
    mapBudgetHit: false,
    reduceProcessed: 0,
    reduceProduced: 0,
    reduceDeduped: 0,
    reduceBacklog: 0,
    reduceBudgetHit: false,
    promoteScanned: 0,
    promoted: 0,
    promoteSkippedLowConfidence: 0,
    promoteSkippedDuplicate: 0,
    promoteBacklog: 0,
    promoteBudgetHit: false,
    linkedEpisodeIds: [],
  };
}

function defaultIngestionCursorState(): IngestionCursorStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    runsByFile: {},
    errorEventsLine: 0,
    scratchLessonHashes: {},
    episodesMapLine: 0,
    episodesReduceLine: 0,
    lastReduceFingerprintBySignature: {},
  };
}

async function loadIngestionCursorState(workspaceDir: string): Promise<IngestionCursorStateV1> {
  const abs = toAbsPath(workspaceDir, INGEST_CURSORS_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as any;
    if (parsed && parsed.version === 1) {
      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        runsByFile:
          parsed.runsByFile && typeof parsed.runsByFile === "object"
            ? Object.fromEntries(
                Object.entries(parsed.runsByFile)
                  .map(([k, v]) => [String(k), clampInt(v, 0, 1_000_000_000, 0)])
                  .filter(([k]) => Boolean(k)),
              )
            : {},
        errorEventsLine: clampInt(parsed.errorEventsLine, 0, 1_000_000_000, 0),
        scratchLessonHashes:
          parsed.scratchLessonHashes && typeof parsed.scratchLessonHashes === "object"
            ? Object.fromEntries(
                Object.entries(parsed.scratchLessonHashes)
                  .map(([k, v]) => [String(k), typeof v === "string" ? v : ""])
                  .filter(([k, v]) => Boolean(k) && Boolean(v)),
              )
            : {},
        episodesMapLine: clampInt(parsed.episodesMapLine, 0, 1_000_000_000, 0),
        episodesReduceLine: clampInt(parsed.episodesReduceLine, 0, 1_000_000_000, 0),
        lastReduceFingerprintBySignature:
          parsed.lastReduceFingerprintBySignature && typeof parsed.lastReduceFingerprintBySignature === "object"
            ? Object.fromEntries(
                Object.entries(parsed.lastReduceFingerprintBySignature)
                  .map(([k, v]) => [String(k), typeof v === "string" ? v : ""])
                  .filter(([k, v]) => Boolean(k) && Boolean(v)),
              )
            : {},
      };
    }
  } catch {
    // ignore
  }
  return defaultIngestionCursorState();
}

async function writeIngestionCursorState(workspaceDir: string, state: IngestionCursorStateV1) {
  const abs = toAbsPath(workspaceDir, INGEST_CURSORS_REL);
  await atomicWriteJson(abs, { ...state, updatedAt: nowIso() });
}

function defaultLessonFingerprintState(): LessonFingerprintStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    fingerprints: {},
  };
}

async function loadLessonFingerprintState(workspaceDir: string): Promise<LessonFingerprintStateV1> {
  const abs = toAbsPath(workspaceDir, LESSON_FINGERPRINTS_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as any;
    if (parsed && parsed.version === 1 && parsed.fingerprints && typeof parsed.fingerprints === "object") {
      const fingerprints: Record<string, { promotedAt: string; relPath: string; signature: string }> = {};
      for (const [k, v] of Object.entries(parsed.fingerprints)) {
        if (!k || !v || typeof v !== "object") {
          continue;
        }
        const promotedAt = typeof (v as any).promotedAt === "string" ? (v as any).promotedAt : nowIso();
        const relPath = typeof (v as any).relPath === "string" ? normalizeRelPath((v as any).relPath) : "";
        const signature = typeof (v as any).signature === "string" ? (v as any).signature : "";
        if (!relPath || !signature) {
          continue;
        }
        fingerprints[k] = { promotedAt, relPath, signature };
      }
      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        fingerprints,
      };
    }
  } catch {
    // ignore
  }
  return defaultLessonFingerprintState();
}

async function writeLessonFingerprintState(workspaceDir: string, state: LessonFingerprintStateV1) {
  const abs = toAbsPath(workspaceDir, LESSON_FINGERPRINTS_REL);
  await atomicWriteJson(abs, { ...state, updatedAt: nowIso() });
}

type JsonlReadRow = {
  line: number;
  raw: string;
  parsed: unknown;
};

async function readJsonlRows(absPath: string, startLine: number, maxRows: number): Promise<{ rows: JsonlReadRow[]; totalLines: number }> {
  if (maxRows <= 0) {
    return { rows: [], totalLines: 0 };
  }

  let raw = "";
  try {
    raw = await fs.readFile(absPath, "utf8");
  } catch {
    return { rows: [], totalLines: 0 };
  }

  const rows: JsonlReadRow[] = [];
  const lines = raw.split(/\r?\n/g);
  const start = Math.max(0, Math.trunc(startLine));
  let nonEmptyLine = 0;

  for (const candidate of lines) {
    const line = candidate.trim();
    if (!line) {
      continue;
    }
    nonEmptyLine += 1;
    if (nonEmptyLine <= start) {
      continue;
    }
    if (rows.length >= maxRows) {
      continue;
    }
    try {
      rows.push({ line: nonEmptyLine, raw: line, parsed: JSON.parse(line) });
    } catch {
      // ignore malformed line
    }
  }

  return { rows, totalLines: nonEmptyLine };
}

async function appendJsonlRecords(workspaceDir: string, relPath: string, records: unknown[]) {
  if (records.length === 0) {
    return;
  }
  const abs = toAbsPath(workspaceDir, relPath);
  await fs.mkdir(path.dirname(abs), { recursive: true });
  await fs.appendFile(abs, `${records.map((r) => JSON.stringify(r)).join("\n")}\n`, "utf8");
}

async function listRunLogRelFiles(workspaceDir: string) {
  const runsDirAbs = toAbsPath(workspaceDir, "brain/_state/runs");
  try {
    const entries = await fs.readdir(runsDirAbs, { withFileTypes: true });
    return entries
      .filter((ent) => ent.isFile() && ent.name.toLowerCase().endsWith(".jsonl"))
      .map((ent) => `brain/_state/runs/${ent.name}`)
      .sort((a, b) => a.localeCompare(b));
  } catch {
    return [] as string[];
  }
}

function oneLine(value: string, maxLen = 220) {
  const cleaned = normalizeNewlines(value).replace(/\s+/g, " ").trim();
  if (!cleaned) {
    return "";
  }
  if (cleaned.length <= maxLen) {
    return cleaned;
  }
  if (maxLen <= 6) {
    return cleaned.slice(0, Math.max(0, maxLen));
  }
  return `${cleaned.slice(0, maxLen - 3)}...`;
}

function asOutcome(value: unknown): SignatureOutcome | "unknown" {
  if (value === "failure" || value === "blocked" || value === "success") {
    return value;
  }
  return "unknown";
}

function asCaptureSource(value: unknown): SignatureCaptureSource | "unknown" {
  if (value === "before_tool_call" || value === "after_tool_call" || value === "tool_result_persist") {
    return value;
  }
  return "unknown";
}

function asPolicyLevel(value: unknown): PolicyLevel | undefined {
  if (value === "observe" || value === "suggest" || value === "preflight" || value === "enforce") {
    return value;
  }
  return undefined;
}

function asTransitionKind(value: unknown): PolicyTransitionKind | undefined {
  if (value === "promote" || value === "demote" || value === "hold") {
    return value;
  }
  return undefined;
}

function buildEpisodeId(source: string, sourceRef: string, signature: string, occurredAt: string, signal: string) {
  return createHash("sha1")
    .update(`${source}|${sourceRef}|${signature}|${occurredAt}|${signal}`)
    .digest("hex")
    .slice(0, 16);
}

function mapErrorEventToEpisode(parsed: unknown, sourceRef: string): MappedEpisodeV1 | null {
  if (!parsed || typeof parsed !== "object") {
    return null;
  }
  const evt = parsed as any;
  const signature = typeof evt.signature === "string" ? evt.signature.trim() : "";
  if (!signature) {
    return null;
  }

  const occurredAt = typeof evt.at === "string" && evt.at.trim() ? evt.at : nowIso();
  const title = typeof evt.title === "string" && evt.title.trim() ? evt.title : signature;
  const fixHint = typeof evt.fixHint === "string" && evt.fixHint.trim() ? oneLine(evt.fixHint, 240) : undefined;
  const signal = oneLine(`${title}. ${fixHint ?? ""}`.trim(), 260);

  return {
    version: 1,
    id: buildEpisodeId("error_event", sourceRef, signature, occurredAt, signal),
    at: nowIso(),
    source: "error_event",
    sourceRef,
    occurredAt,
    signature,
    toolName: typeof evt.toolName === "string" && evt.toolName.trim() ? evt.toolName.trim() : "unknown",
    category: typeof evt.category === "string" && evt.category.trim() ? evt.category.trim() : "tool_error",
    outcome: asOutcome(evt.outcome),
    captureSource: asCaptureSource(evt.captureSource),
    sessionKey: typeof evt.sessionKey === "string" && evt.sessionKey.trim() ? evt.sessionKey.trim() : "__no_session__",
    signal,
    fixHint,
  };
}

function mapRunLogToEpisode(parsed: unknown, sourceRef: string): MappedEpisodeV1 | null {
  if (!parsed || typeof parsed !== "object") {
    return null;
  }
  const run = parsed as any;
  const runSessionKey = typeof run.sessionKey === "string" ? run.sessionKey.trim() : "";
  const runExecutionContext =
    typeof run.executionContext === "string" ? run.executionContext.trim().toLowerCase() : "";
  if (isBodySessionKey(runSessionKey) || runExecutionContext === BODY_EXECUTION_CONTEXT) {
    return null;
  }
  const actions = run.actions && typeof run.actions === "object" ? (run.actions as any) : {};

  const eventsCount = clampInt(actions.errorSignatureEventsCount, 0, 1_000_000, 0);
  const transitionsCount = clampInt(actions.errorPolicyTransitionsCount, 0, 1_000_000, 0);
  const unmatchedCount = clampInt(actions.errorToolResultUnmatchedResultsCount, 0, 1_000_000, 0);
  const flapRate = clampNumber(actions.errorPolicyFlapRate, 0, 1, 0);
  if (eventsCount <= 0 && transitionsCount <= 0 && unmatchedCount <= 0 && flapRate <= 0) {
    return null;
  }

  const eventsSample = Array.isArray(actions.errorSignatureEventsSample) ? actions.errorSignatureEventsSample : [];
  const transitionsSample = Array.isArray(actions.errorPolicyTransitionsSample) ? actions.errorPolicyTransitionsSample : [];
  const firstEvent = eventsSample.find((x: unknown) => x && typeof x === "object") as any;
  const firstTransition = transitionsSample.find((x: unknown) => x && typeof x === "object") as any;

  const occurredAt = typeof run.at === "string" && run.at.trim() ? run.at.trim() : nowIso();
  let signature = "";
  if (typeof firstEvent?.signature === "string" && firstEvent.signature.trim()) {
    signature = firstEvent.signature.trim();
  } else if (typeof firstTransition?.signature === "string" && firstTransition.signature.trim()) {
    signature = firstTransition.signature.trim();
  } else if (unmatchedCount > 0) {
    signature = "ops.tool-result.unmatched";
  } else if (flapRate > 0) {
    signature = "ops.policy.flap";
  } else {
    signature = "ops.error-learning.activity";
  }

  const signalParts: string[] = [];
  signalParts.push(`events=${eventsCount}`);
  signalParts.push(`transitions=${transitionsCount}`);
  if (unmatchedCount > 0) {
    signalParts.push(`unmatched=${unmatchedCount}`);
  }
  if (flapRate > 0) {
    signalParts.push(`flapRate=${flapRate}`);
  }
  const signal = oneLine(`run ${signalParts.join(", ")}`, 220);

  const fixHint =
    typeof firstEvent?.fixHint === "string" && firstEvent.fixHint.trim()
      ? oneLine(firstEvent.fixHint, 240)
      : typeof firstTransition?.reason === "string" && firstTransition.reason.trim()
        ? oneLine(firstTransition.reason, 240)
        : undefined;

  return {
    version: 1,
    id: buildEpisodeId("run_log", sourceRef, signature, occurredAt, signal),
    at: nowIso(),
    source: "run_log",
    sourceRef,
    occurredAt,
    signature,
    toolName:
      typeof firstEvent?.toolName === "string" && firstEvent.toolName.trim()
        ? firstEvent.toolName.trim()
        : typeof firstTransition?.toolName === "string" && firstTransition.toolName.trim()
          ? firstTransition.toolName.trim()
          : "unknown",
    category:
      typeof firstEvent?.category === "string" && firstEvent.category.trim() ? firstEvent.category.trim() : "operational",
    outcome: asOutcome(firstEvent?.outcome ?? (unmatchedCount > 0 ? "failure" : "unknown")),
    captureSource: asCaptureSource(firstEvent?.captureSource),
    transitionKind: asTransitionKind(firstTransition?.kind),
    transitionFrom: asPolicyLevel(firstTransition?.fromLevel),
    transitionTo: asPolicyLevel(firstTransition?.toLevel),
    sessionKey: typeof run.sessionKey === "string" && run.sessionKey.trim() ? run.sessionKey.trim() : "__no_session__",
    promptPreview: typeof run.promptPreview === "string" ? oneLine(run.promptPreview, 180) : undefined,
    signal,
    fixHint,
  };
}

async function mapScratchLessonToEpisode(workspaceDir: string, relPath: string): Promise<{ hash: string; episode: MappedEpisodeV1 | null }> {
  const abs = toAbsPath(workspaceDir, relPath);
  let text = "";
  try {
    text = await fs.readFile(abs, "utf8");
  } catch {
    return { hash: "", episode: null };
  }

  const hash = createHash("sha1").update(text).digest("hex").slice(0, 20);
  const { fm, body } = parseFrontmatter(text);
  const heading = /^#\s+(.+)$/m.exec(body)?.[1] ?? "";
  const title = typeof fm.title === "string" && fm.title.trim() ? fm.title.trim() : heading.trim() || derivePathId(relPath);

  let occurredAt = nowIso();
  try {
    const st = await fs.stat(abs);
    occurredAt = new Date(st.mtimeMs).toISOString();
  } catch {
    // ignore
  }

  const firstBullet = /(?:^|\n)\s*(?:[-*]|\d+\.)\s+(.+)/.exec(body)?.[1] ?? "";
  const fixHint = firstBullet ? oneLine(firstBullet, 240) : undefined;
  const signal = oneLine(`${title}. ${oneLine(body, 200)}`, 260);
  const sigBase = derivePathId(relPath)
    .replaceAll("\\", "/")
    .replaceAll("/", ".")
    .toLowerCase()
    .replace(/[^a-z0-9._-]+/g, "-")
    .replace(/^-+/, "")
    .replace(/-+$/, "");
  const signature = `scratch.lesson.${sigBase || createHash("sha1").update(relPath).digest("hex").slice(0, 8)}`;

  return {
    hash,
    episode: {
      version: 1,
      id: buildEpisodeId("scratch_lesson", relPath, signature, occurredAt, signal),
      at: nowIso(),
      source: "scratch_lesson",
      sourceRef: relPath,
      occurredAt,
      signature,
      toolName: "memory",
      category: "lesson",
      outcome: "success",
      captureSource: "unknown",
      sessionKey: "__no_session__",
      signal,
      fixHint,
    },
  };
}

function signatureToLessonSlug(signature: string) {
  const base = signature
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+/, "")
    .replace(/-+$/, "");
  if (base) {
    return base.slice(0, 90);
  }
  return createHash("sha1").update(signature).digest("hex").slice(0, 12);
}

function missingBinaryFromSignature(signature: string) {
  const m = /^exec\.missing-binary\.([a-z0-9._-]+)$/i.exec(signature.trim());
  return m?.[1] ? m[1] : "";
}

function computeReduceConfidence(input: {
  signature: string;
  evidenceCount: number;
  failureCount: number;
  blockedCount: number;
  successCount: number;
  promoteCount: number;
  demoteCount: number;
  holdCount: number;
  hasFixHint: boolean;
}) {
  let score = 0.4;
  score += Math.min(0.22, input.evidenceCount * 0.03);
  score += Math.min(0.2, (input.failureCount + input.blockedCount) * 0.04);
  score += Math.min(0.08, (input.promoteCount + input.demoteCount + input.holdCount) * 0.02);
  if (input.hasFixHint) {
    score += 0.08;
  }
  if (input.successCount > input.failureCount + input.blockedCount) {
    score -= 0.05;
  }
  if (input.signature.startsWith("scratch.lesson.")) {
    score = Math.max(score, 0.74);
  }
  return Number(clampNumber(score, 0.2, 0.98, 0.4).toFixed(2));
}

function buildReducedLessonText(signature: string, fixHints: string[], signals: string[]) {
  const bin = missingBinaryFromSignature(signature);
  if (bin) {
    return `Before commands that rely on ${bin}, preflight availability with Get-Command ${bin} (Windows) or which ${bin} (POSIX). If missing, install/add to PATH or choose a fallback before retrying.`;
  }
  if (signature === "ops.tool-result.unmatched") {
    return "Maintain strict correlation between tool intents and persisted tool results; investigate any unmatchedResults spikes before changing policy thresholds.";
  }
  if (signature === "ops.policy.flap") {
    return "When promote/demote direction flips frequently, increase hold/cooldown stability and verify success/failure signal quality before tightening policies.";
  }
  const bestHint = fixHints.find(Boolean) ?? "";
  if (bestHint) {
    return oneLine(bestHint, 420);
  }
  const bestSignal = signals.find(Boolean) ?? "Operational pattern observed repeatedly.";
  return `Observed recurring pattern: ${oneLine(bestSignal, 360)}.`;
}

function buildReducedTitle(signature: string, signals: string[]) {
  const bin = missingBinaryFromSignature(signature);
  if (bin) {
    return `Dependency guardrail for ${bin}`;
  }
  if (signature.startsWith("scratch.lesson.")) {
    return "Scratch lesson reinforcement";
  }
  if (signature === "ops.tool-result.unmatched") {
    return "Tool-result correlation mismatch guardrail";
  }
  if (signature === "ops.policy.flap") {
    return "Policy flap stabilization rule";
  }
  const first = signals.find(Boolean);
  if (!first) {
    return `Operational lesson: ${signature}`;
  }
  return oneLine(`Operational lesson: ${first}`, 90);
}

function reduceMappedEpisodes(rows: MappedEpisodeV1[], cursor: IngestionCursorStateV1): { reduced: ReducedEpisodeV1[]; deduped: number } {
  type GroupState = {
    signature: string;
    firstSeenAt: string;
    lastSeenAt: string;
    sourceEpisodeIds: string[];
    sourceRefs: string[];
    signals: string[];
    fixHints: string[];
    failureCount: number;
    blockedCount: number;
    successCount: number;
    promoteCount: number;
    demoteCount: number;
    holdCount: number;
  };

  const groups = new Map<string, GroupState>();
  for (const row of rows) {
    if (!row.signature) {
      continue;
    }
    const g = groups.get(row.signature) ?? {
      signature: row.signature,
      firstSeenAt: row.occurredAt,
      lastSeenAt: row.occurredAt,
      sourceEpisodeIds: [],
      sourceRefs: [],
      signals: [],
      fixHints: [],
      failureCount: 0,
      blockedCount: 0,
      successCount: 0,
      promoteCount: 0,
      demoteCount: 0,
      holdCount: 0,
    };

    if (!g.sourceEpisodeIds.includes(row.id)) {
      g.sourceEpisodeIds.push(row.id);
    }
    if (!g.sourceRefs.includes(row.sourceRef)) {
      g.sourceRefs.push(row.sourceRef);
    }
    if (row.signal && !g.signals.includes(row.signal)) {
      g.signals.push(row.signal);
    }
    if (row.fixHint && !g.fixHints.includes(row.fixHint)) {
      g.fixHints.push(row.fixHint);
    }

    const atMs = Date.parse(row.occurredAt);
    const firstMs = Date.parse(g.firstSeenAt);
    const lastMs = Date.parse(g.lastSeenAt);
    if (Number.isFinite(atMs) && (!Number.isFinite(firstMs) || atMs < firstMs)) {
      g.firstSeenAt = row.occurredAt;
    }
    if (Number.isFinite(atMs) && (!Number.isFinite(lastMs) || atMs > lastMs)) {
      g.lastSeenAt = row.occurredAt;
    }

    if (row.outcome === "failure") {
      g.failureCount += 1;
    } else if (row.outcome === "blocked") {
      g.blockedCount += 1;
    } else if (row.outcome === "success") {
      g.successCount += 1;
    }

    if (row.transitionKind === "promote") {
      g.promoteCount += 1;
    } else if (row.transitionKind === "demote") {
      g.demoteCount += 1;
    } else if (row.transitionKind === "hold") {
      g.holdCount += 1;
    }

    groups.set(row.signature, g);
  }

  const reduced: ReducedEpisodeV1[] = [];
  let deduped = 0;

  for (const [signature, g] of groups.entries()) {
    const evidenceCount = g.sourceEpisodeIds.length;
    if (evidenceCount === 0) {
      continue;
    }
    const title = buildReducedTitle(signature, g.signals);
    const lesson = buildReducedLessonText(signature, g.fixHints, g.signals);
    const confidence = computeReduceConfidence({
      signature,
      evidenceCount,
      failureCount: g.failureCount,
      blockedCount: g.blockedCount,
      successCount: g.successCount,
      promoteCount: g.promoteCount,
      demoteCount: g.demoteCount,
      holdCount: g.holdCount,
      hasFixHint: g.fixHints.length > 0,
    });

    const fingerprint = createHash("sha1")
      .update(`${signature}|${title}|${lesson}`)
      .digest("hex")
      .slice(0, 20);
    if (cursor.lastReduceFingerprintBySignature[signature] === fingerprint) {
      deduped += 1;
      continue;
    }
    cursor.lastReduceFingerprintBySignature[signature] = fingerprint;

    reduced.push({
      version: 1,
      id: createHash("sha1").update(`${signature}|${g.firstSeenAt}|${g.lastSeenAt}|${fingerprint}`).digest("hex").slice(0, 16),
      at: nowIso(),
      signature,
      title,
      lesson,
      confidence,
      evidenceCount,
      failureCount: g.failureCount,
      blockedCount: g.blockedCount,
      successCount: g.successCount,
      promoteCount: g.promoteCount,
      demoteCount: g.demoteCount,
      holdCount: g.holdCount,
      firstSeenAt: g.firstSeenAt,
      lastSeenAt: g.lastSeenAt,
      sampleSignals: g.signals.slice(0, 5),
      sourceEpisodeIds: g.sourceEpisodeIds.slice(0, 25),
      sourceRefs: g.sourceRefs.slice(0, 25),
      fingerprint,
    });
  }

  return { reduced, deduped };
}

function parseMappedEpisode(value: unknown): MappedEpisodeV1 | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const v = value as any;
  const signature = typeof v.signature === "string" ? v.signature.trim() : "";
  if (!signature) {
    return null;
  }
  return {
    version: 1,
    id: typeof v.id === "string" && v.id.trim() ? v.id : createHash("sha1").update(JSON.stringify(v)).digest("hex").slice(0, 16),
    at: typeof v.at === "string" && v.at.trim() ? v.at : nowIso(),
    source: v.source === "run_log" || v.source === "error_event" || v.source === "scratch_lesson" ? v.source : "run_log",
    sourceRef: typeof v.sourceRef === "string" && v.sourceRef.trim() ? v.sourceRef : "unknown",
    occurredAt: typeof v.occurredAt === "string" && v.occurredAt.trim() ? v.occurredAt : nowIso(),
    signature,
    toolName: typeof v.toolName === "string" && v.toolName.trim() ? v.toolName : "unknown",
    category: typeof v.category === "string" && v.category.trim() ? v.category : "tool_error",
    outcome: asOutcome(v.outcome),
    captureSource: asCaptureSource(v.captureSource),
    transitionKind: asTransitionKind(v.transitionKind),
    transitionFrom: asPolicyLevel(v.transitionFrom),
    transitionTo: asPolicyLevel(v.transitionTo),
    sessionKey: typeof v.sessionKey === "string" && v.sessionKey.trim() ? v.sessionKey : "__no_session__",
    promptPreview: typeof v.promptPreview === "string" ? oneLine(v.promptPreview, 180) : undefined,
    signal: typeof v.signal === "string" && v.signal.trim() ? oneLine(v.signal, 260) : signature,
    fixHint: typeof v.fixHint === "string" && v.fixHint.trim() ? oneLine(v.fixHint, 240) : undefined,
  };
}

function parseReducedEpisode(value: unknown): ReducedEpisodeV1 | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const v = value as any;
  const signature = typeof v.signature === "string" ? v.signature.trim() : "";
  const fingerprint = typeof v.fingerprint === "string" ? v.fingerprint.trim() : "";
  if (!signature || !fingerprint) {
    return null;
  }
  return {
    version: 1,
    id: typeof v.id === "string" && v.id.trim() ? v.id : createHash("sha1").update(JSON.stringify(v)).digest("hex").slice(0, 16),
    at: typeof v.at === "string" && v.at.trim() ? v.at : nowIso(),
    signature,
    title: typeof v.title === "string" && v.title.trim() ? oneLine(v.title, 120) : `Operational lesson: ${signature}`,
    lesson: typeof v.lesson === "string" && v.lesson.trim() ? oneLine(v.lesson, 800) : `Operational pattern for ${signature}`,
    confidence: clampNumber(v.confidence, 0, 1, 0.5),
    evidenceCount: clampInt(v.evidenceCount, 0, 1_000_000, 0),
    failureCount: clampInt(v.failureCount, 0, 1_000_000, 0),
    blockedCount: clampInt(v.blockedCount, 0, 1_000_000, 0),
    successCount: clampInt(v.successCount, 0, 1_000_000, 0),
    promoteCount: clampInt(v.promoteCount, 0, 1_000_000, 0),
    demoteCount: clampInt(v.demoteCount, 0, 1_000_000, 0),
    holdCount: clampInt(v.holdCount, 0, 1_000_000, 0),
    firstSeenAt: typeof v.firstSeenAt === "string" && v.firstSeenAt.trim() ? v.firstSeenAt : nowIso(),
    lastSeenAt: typeof v.lastSeenAt === "string" && v.lastSeenAt.trim() ? v.lastSeenAt : nowIso(),
    sampleSignals: Array.isArray(v.sampleSignals) ? v.sampleSignals.filter((x: unknown) => typeof x === "string").slice(0, 10) : [],
    sourceEpisodeIds: Array.isArray(v.sourceEpisodeIds)
      ? v.sourceEpisodeIds.filter((x: unknown) => typeof x === "string").slice(0, 50)
      : [],
    sourceRefs: Array.isArray(v.sourceRefs) ? v.sourceRefs.filter((x: unknown) => typeof x === "string").slice(0, 50) : [],
    fingerprint,
  };
}

async function upsertOperationalLessonNode(workspaceDir: string, reduced: ReducedEpisodeV1): Promise<string | null> {
  const slug = signatureToLessonSlug(reduced.signature);
  const relPath = `brain/nodes/openclaw/lessons/${slug}.md`;
  const abs = toAbsPath(workspaceDir, relPath);

  try {
    const existing = await fs.readFile(abs, "utf8");
    if (existing && !/^generated_by:\s*brain-autorecall\s*$/im.test(existing)) {
      return null;
    }
  } catch {
    // new file is fine
  }

  const now = nowIso();
  const confidence = Number(clampNumber(reduced.confidence, 0, 1, 0.5).toFixed(2));
  const tags = Array.from(
    new Set([
      "openclaw",
      "lesson",
      "operational",
      ...reduced.signature.split(/[./:_-]+/g).map((x) => sanitizeTag(String(x))),
    ]),
  )
    .filter(Boolean)
    .slice(0, 10);

  const body = [
    "---",
    `id: openclaw/lessons/${slug}`,
    `title: ${yamlQuote(reduced.title)}`,
    "kind: Decision",
    "status: active",
    "scope: openclaw",
    `tags: [${tags.join(", ")}]`,
    `updated_at: ${now}`,
    `confidence: ${confidence}`,
    "generated_by: brain-autorecall",
    "sources: [brain/_state/episodes-reduce.jsonl]",
    "---",
    "",
    `# ${reduced.title}`,
    "",
    `- Signature: \`${reduced.signature}\``,
    `- Confidence: ${confidence}`,
    `- Evidence count: ${reduced.evidenceCount}`,
    `- First seen: ${reduced.firstSeenAt}`,
    `- Last seen: ${reduced.lastSeenAt}`,
    "",
    reduced.lesson,
    "",
  ].join("\n");

  await fs.mkdir(path.dirname(abs), { recursive: true });
  await fs.writeFile(abs, body, "utf8");
  return relPath;
}

async function runPhase7Ingestion(
  workspaceDir: string,
  rawCfg: BrainAutoRecallConfig,
  dirtyForIndex: Set<string>,
  logger?: { debug?: (msg: string) => void },
  linkHint?: { sessionKey: string; signatures: string[] },
): Promise<IngestionSummary> {
  const ingestionEnabled =
    typeof rawCfg.ingestionEnabled === "boolean" ? rawCfg.ingestionEnabled : DEFAULT_INGESTION_ENABLED;
  const summary = defaultIngestionSummary(ingestionEnabled);
  if (!ingestionEnabled) {
    return summary;
  }

  const mapMax = clampInt(rawCfg.ingestionMapMaxPerRun, 10, 2000, DEFAULT_INGESTION_MAP_MAX_PER_RUN);
  const reduceMax = clampInt(rawCfg.ingestionReduceMaxPerRun, 10, 2000, DEFAULT_INGESTION_REDUCE_MAX_PER_RUN);
  const promoteMax = clampInt(rawCfg.ingestionPromotionMaxPerRun, 0, 25, DEFAULT_INGESTION_PROMOTION_MAX_PER_RUN);
  const backlogMax = clampInt(rawCfg.ingestionBacklogMax, 50, 20_000, DEFAULT_INGESTION_BACKLOG_MAX);
  const promotionConfidenceMin = clampNumber(
    rawCfg.ingestionPromotionConfidenceMin,
    0,
    1,
    DEFAULT_INGESTION_PROMOTION_CONFIDENCE_MIN,
  );

  try {
    return await withBrainStateLock(workspaceDir, async () => {
      const cursor = await loadIngestionCursorState(workspaceDir);
      const fingerprintState = await loadLessonFingerprintState(workspaceDir);

      const mapped: MappedEpisodeV1[] = [];
      let mapBacklogAfter = 0;

      const errorEventsAbs = toAbsPath(workspaceDir, ERROR_EVENTS_REL);
      const errorRead = await readJsonlRows(errorEventsAbs, cursor.errorEventsLine, Math.min(backlogMax, mapMax));
      const errorStart = Math.max(0, Math.min(cursor.errorEventsLine, errorRead.totalLines));
      for (const row of errorRead.rows) {
        if (mapped.length >= mapMax) {
          break;
        }
        const ep = mapErrorEventToEpisode(row.parsed, `${ERROR_EVENTS_REL}:${row.line}`);
        if (ep) {
          mapped.push(ep);
        }
      }
      cursor.errorEventsLine = errorStart + errorRead.rows.length;
      mapBacklogAfter += Math.max(0, errorRead.totalLines - cursor.errorEventsLine);

      const runFiles = await listRunLogRelFiles(workspaceDir);
      const runFileSet = new Set(runFiles);
      for (const key of Object.keys(cursor.runsByFile)) {
        if (!runFileSet.has(key)) {
          delete cursor.runsByFile[key];
        }
      }

      for (const runRel of runFiles) {
        if (mapped.length >= mapMax) {
          break;
        }
        const runAbs = toAbsPath(workspaceDir, runRel);
        const existingCursor = clampInt(cursor.runsByFile[runRel], 0, 1_000_000_000, 0);
        const remainingBudget = mapMax - mapped.length;
        const read = await readJsonlRows(runAbs, existingCursor, Math.min(backlogMax, remainingBudget));
        const runStart = Math.max(0, Math.min(existingCursor, read.totalLines));
        for (const row of read.rows) {
          if (mapped.length >= mapMax) {
            break;
          }
          const ep = mapRunLogToEpisode(row.parsed, `${runRel}:${row.line}`);
          if (ep) {
            mapped.push(ep);
          }
        }
        cursor.runsByFile[runRel] = runStart + read.rows.length;
        mapBacklogAfter += Math.max(0, read.totalLines - cursor.runsByFile[runRel]);
      }

      const scratchLessonPrefix = "brain/scratch/lessons";
      const scratchLessonAbs = toAbsPath(workspaceDir, scratchLessonPrefix);
      const scratchLessonFiles: string[] = [];
      await listMarkdownFiles(scratchLessonAbs, scratchLessonPrefix, scratchLessonFiles, 500);
      const scratchSet = new Set(scratchLessonFiles);
      for (const key of Object.keys(cursor.scratchLessonHashes)) {
        if (!scratchSet.has(key)) {
          delete cursor.scratchLessonHashes[key];
        }
      }

      const changedScratch: Array<{ relPath: string; hash: string; episode: MappedEpisodeV1 | null }> = [];
      for (const relPath of scratchLessonFiles) {
        const mappedLesson = await mapScratchLessonToEpisode(workspaceDir, relPath);
        if (!mappedLesson.hash) {
          continue;
        }
        const priorHash = cursor.scratchLessonHashes[relPath] ?? "";
        if (priorHash === mappedLesson.hash) {
          continue;
        }
        changedScratch.push({ relPath, hash: mappedLesson.hash, episode: mappedLesson.episode });
      }
      let processedScratchCount = 0;
      for (const next of changedScratch) {
        if (mapped.length >= mapMax) {
          break;
        }
        cursor.scratchLessonHashes[next.relPath] = next.hash;
        processedScratchCount += 1;
        if (next.episode) {
          mapped.push(next.episode);
        }
      }
      mapBacklogAfter += Math.max(0, changedScratch.length - processedScratchCount);

      if (mapped.length > 0) {
        await appendJsonlRecords(workspaceDir, EPISODES_MAP_REL, mapped);
      }

      const hintSessionKey = typeof linkHint?.sessionKey === "string" ? normalizeSessionKey(linkHint.sessionKey) : "";
      const hintSignatures = new Set(
        (Array.isArray(linkHint?.signatures) ? linkHint?.signatures : [])
          .map((x) => (typeof x === "string" ? x.trim() : ""))
          .filter(Boolean),
      );
      summary.linkedEpisodeIds = compactUniqueTail(
        mapped
          .filter((ep) => {
            if (!ep || !ep.id || !ep.signature) {
              return false;
            }
            if (hintSessionKey && normalizeSessionKey(ep.sessionKey) !== hintSessionKey) {
              return false;
            }
            if (hintSignatures.size > 0 && !hintSignatures.has(ep.signature)) {
              return false;
            }
            return true;
          })
          .map((ep) => ep.id),
        24,
      );

      summary.mapProcessed = mapped.length;
      summary.mapBacklog = mapBacklogAfter;
      summary.mapBudgetHit = mapped.length >= mapMax;

      const mapAbs = toAbsPath(workspaceDir, EPISODES_MAP_REL);
      const reduceRead = await readJsonlRows(mapAbs, cursor.episodesMapLine, Math.min(backlogMax, reduceMax));
      const mapStart = Math.max(0, Math.min(cursor.episodesMapLine, reduceRead.totalLines));
      const mapRows: MappedEpisodeV1[] = [];
      for (const row of reduceRead.rows) {
        const ep = parseMappedEpisode(row.parsed);
        if (ep) {
          mapRows.push(ep);
        }
      }
      cursor.episodesMapLine = mapStart + reduceRead.rows.length;

      const reduced = reduceMappedEpisodes(mapRows, cursor);
      if (reduced.reduced.length > 0) {
        await appendJsonlRecords(workspaceDir, EPISODES_REDUCE_REL, reduced.reduced);
      }

      summary.reduceProcessed = mapRows.length;
      summary.reduceProduced = reduced.reduced.length;
      summary.reduceDeduped = reduced.deduped;
      summary.reduceBacklog = Math.max(0, reduceRead.totalLines - cursor.episodesMapLine);
      summary.reduceBudgetHit = reduceRead.rows.length >= Math.min(backlogMax, reduceMax) && summary.reduceBacklog > 0;

      const reduceAbs = toAbsPath(workspaceDir, EPISODES_REDUCE_REL);
      const promotionScanMax = Math.max(promoteMax * 8, Math.min(backlogMax, 80));
      const promoteRead = await readJsonlRows(reduceAbs, cursor.episodesReduceLine, promotionScanMax);
      const reduceStart = Math.max(0, Math.min(cursor.episodesReduceLine, promoteRead.totalLines));

      const promoteRows: ReducedEpisodeV1[] = [];
      for (const row of promoteRead.rows) {
        const rec = parseReducedEpisode(row.parsed);
        if (rec) {
          promoteRows.push(rec);
        }
      }

      let consumedReduceRows = 0;
      for (const rec of promoteRows) {
        if (promoteMax <= 0) {
          break;
        }
        if (summary.promoted >= promoteMax) {
          break;
        }

        consumedReduceRows += 1;
        summary.promoteScanned += 1;

        if (rec.confidence < promotionConfidenceMin) {
          summary.promoteSkippedLowConfidence += 1;
          continue;
        }
        if (fingerprintState.fingerprints[rec.fingerprint]) {
          summary.promoteSkippedDuplicate += 1;
          continue;
        }

        const relPath = await upsertOperationalLessonNode(workspaceDir, rec);
        if (!relPath) {
          summary.promoteSkippedDuplicate += 1;
          continue;
        }

        summary.promoted += 1;
        fingerprintState.fingerprints[rec.fingerprint] = {
          promotedAt: nowIso(),
          relPath,
          signature: rec.signature,
        };
        dirtyForIndex.add(relPath);
      }

      cursor.episodesReduceLine = reduceStart + consumedReduceRows;
      summary.promoteBacklog = Math.max(0, promoteRead.totalLines - cursor.episodesReduceLine);
      summary.promoteBudgetHit = summary.promoted >= promoteMax && summary.promoteBacklog > 0;

      await writeIngestionCursorState(workspaceDir, cursor);
      await writeLessonFingerprintState(workspaceDir, fingerprintState);

      return summary;
    });
  } catch (err) {
    logger?.debug?.(`[brain-autorecall] phase7 ingestion failed: ${String(err)}`);
    return summary;
  }
}

function normalizeAutoTuneStage(value: unknown): AutoTuneStage {
  if (value === "shadow" || value === "canary" || value === "active") {
    return value;
  }
  return "shadow";
}

function normalizeAutoTuneVariant(value: unknown): AutoTuneVariant {
  if (value === "control" || value === "canary" || value === "active") {
    return value;
  }
  return "control";
}

function defaultPolicyTunerKpiState(): PolicyTunerKpiState {
  return {
    totalNegativeEvents: 0,
    recurrentNegativeEvents: 0,
    interventions: 0,
    interventionsResolved: 0,
    preventedRepeats: 0,
    estimatedTokenSavings: 0,
    seenNegativeAt: {},
    pendingInterventions: {},
  };
}

function defaultPolicyTunerState(baselineThresholds: SignatureThresholds): PolicyTunerStateV1 {
  const baseline = normalizeSignatureThresholds(baselineThresholds, resolveSignatureThresholds({}));
  return {
    version: 1,
    updatedAt: nowIso(),
    stage: "shadow",
    baselineThresholds: baseline,
    candidateThresholds: cloneThresholds(baseline),
    activeThresholds: cloneThresholds(baseline),
    canaryPercent: DEFAULT_AUTOTUNE_CANARY_PERCENT,
    history: [],
    recommendation: undefined,
    rollbackCooldownUntil: undefined,
    lastDecision: "init",
    lastDecisionAt: nowIso(),
    kpi: defaultPolicyTunerKpiState(),
  };
}

function normalizeAutoTuneRunPoint(value: unknown): AutoTuneRunPoint | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const raw = value as any;
  const at = typeof raw.at === "string" && raw.at.trim() ? raw.at : "";
  const sessionKey = typeof raw.sessionKey === "string" && raw.sessionKey.trim() ? raw.sessionKey.trim() : "__no_session__";
  if (!at) {
    return null;
  }
  const negativeEvents = clampInt(raw.negativeEvents, 0, 1_000_000, 0);
  const blockedEvents = clampInt(raw.blockedEvents, 0, 1_000_000, 0);
  const successEvents = clampInt(raw.successEvents, 0, 1_000_000, 0);
  const unmatchedResults = clampInt(raw.unmatchedResults, 0, 1_000_000, 0);
  const flapRate = clampNumber(raw.flapRate, 0, 1, 0);
  const transitionRate = clampNumber(raw.transitionRate, 0, 2, 0);
  const fallbackContract: AutoTuneCreditContract = {
    version: AUTOTUNE_CREDIT_CONTRACT_VERSION,
    successWeight: DEFAULT_AUTOTUNE_CREDIT_SUCCESS_WEIGHT,
    failureWeight: DEFAULT_AUTOTUNE_CREDIT_FAILURE_WEIGHT,
    blockedWeight: DEFAULT_AUTOTUNE_CREDIT_BLOCKED_WEIGHT,
    unmatchedPenalty: DEFAULT_AUTOTUNE_CREDIT_UNMATCHED_PENALTY,
    flapPenaltyWeight: DEFAULT_AUTOTUNE_CREDIT_FLAP_PENALTY_WEIGHT,
    transitionPenaltyWeight: DEFAULT_AUTOTUNE_CREDIT_TRANSITION_PENALTY_WEIGHT,
    inhibitoryBias: DEFAULT_AUTOTUNE_CREDIT_INHIBITORY_BIAS,
  };
  const derivedCredits = computeAutoTuneRunCredits(
    {
      negativeEvents,
      blockedEvents,
      successEvents,
      unmatchedResults,
      flapRate,
      transitionRate,
    },
    fallbackContract,
  );
  return {
    at,
    sessionKey,
    variant: normalizeAutoTuneVariant(raw.variant),
    negativeEvents,
    blockedEvents,
    failureEvents: Math.max(0, clampInt(raw.failureEvents, 0, 1_000_000, derivedCredits.failureEvents)),
    successEvents,
    unmatchedResults,
    flapRate,
    transitionRate,
    creditContractVersion: clampInt(raw.creditContractVersion, 1, 100, AUTOTUNE_CREDIT_CONTRACT_VERSION),
    successCredit: clampNumber(raw.successCredit, -100_000_000, 100_000_000, derivedCredits.successCredit),
    inhibitoryCredit: clampNumber(raw.inhibitoryCredit, -100_000_000, 100_000_000, derivedCredits.inhibitoryCredit),
    netCredit: clampNumber(raw.netCredit, -100_000_000, 100_000_000, derivedCredits.netCredit),
  };
}

function normalizePolicyTunerRecommendation(
  value: unknown,
  fallbackThresholds: SignatureThresholds,
): PolicyTunerRecommendation | undefined {
  if (!value || typeof value !== "object") {
    return undefined;
  }
  const raw = value as any;
  const reason = typeof raw.reason === "string" ? oneLine(raw.reason, 300) : "";
  const generatedAt = typeof raw.generatedAt === "string" && raw.generatedAt.trim() ? raw.generatedAt : nowIso();
  const basedOnRuns = clampInt(raw.basedOnRuns, 0, 10_000, 0);
  const confidence = clampNumber(raw.confidence, 0, 1, 0.5);
  const thresholdsRaw = raw.thresholds && typeof raw.thresholds === "object" ? (raw.thresholds as SignatureThresholds) : fallbackThresholds;
  return {
    thresholds: normalizeSignatureThresholds(thresholdsRaw, fallbackThresholds),
    confidence,
    reason,
    basedOnRuns,
    generatedAt,
  };
}

function normalizePolicyTunerKpiState(value: unknown): PolicyTunerKpiState {
  if (!value || typeof value !== "object") {
    return defaultPolicyTunerKpiState();
  }
  const raw = value as any;
  const seenNegativeAt: Record<string, string> = {};
  if (raw.seenNegativeAt && typeof raw.seenNegativeAt === "object") {
    for (const [k, v] of Object.entries(raw.seenNegativeAt)) {
      if (!k || typeof v !== "string" || !v.trim()) {
        continue;
      }
      seenNegativeAt[String(k)] = v;
    }
  }
  const pendingInterventions: Record<string, number> = {};
  if (raw.pendingInterventions && typeof raw.pendingInterventions === "object") {
    for (const [k, v] of Object.entries(raw.pendingInterventions)) {
      if (!k) {
        continue;
      }
      const count = clampInt(v, 0, 1_000_000, 0);
      if (count > 0) {
        pendingInterventions[String(k)] = count;
      }
    }
  }
  return {
    totalNegativeEvents: clampInt(raw.totalNegativeEvents, 0, 1_000_000_000, 0),
    recurrentNegativeEvents: clampInt(raw.recurrentNegativeEvents, 0, 1_000_000_000, 0),
    interventions: clampInt(raw.interventions, 0, 1_000_000_000, 0),
    interventionsResolved: clampInt(raw.interventionsResolved, 0, 1_000_000_000, 0),
    preventedRepeats: clampInt(raw.preventedRepeats, 0, 1_000_000_000, 0),
    estimatedTokenSavings: clampInt(raw.estimatedTokenSavings, 0, 10_000_000_000, 0),
    seenNegativeAt,
    pendingInterventions,
  };
}

async function loadPolicyTunerState(workspaceDir: string, baselineThresholds: SignatureThresholds): Promise<PolicyTunerStateV1> {
  const abs = toAbsPath(workspaceDir, POLICY_TUNER_REL);
  const fallback = defaultPolicyTunerState(baselineThresholds);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as any;
    if (!parsed || parsed.version !== 1) {
      return fallback;
    }

    const baseline = normalizeSignatureThresholds(
      parsed.baselineThresholds && typeof parsed.baselineThresholds === "object"
        ? (parsed.baselineThresholds as SignatureThresholds)
        : baselineThresholds,
      baselineThresholds,
    );
    const candidate = normalizeSignatureThresholds(
      parsed.candidateThresholds && typeof parsed.candidateThresholds === "object"
        ? (parsed.candidateThresholds as SignatureThresholds)
        : baseline,
      baseline,
    );
    const active = normalizeSignatureThresholds(
      parsed.activeThresholds && typeof parsed.activeThresholds === "object"
        ? (parsed.activeThresholds as SignatureThresholds)
        : candidate,
      candidate,
    );

    const historyRaw = Array.isArray(parsed.history) ? parsed.history : [];
    const history = historyRaw
      .map((x) => normalizeAutoTuneRunPoint(x))
      .filter(Boolean)
      .slice(-POLICY_TUNER_HISTORY_MAX) as AutoTuneRunPoint[];

    return {
      version: 1,
      updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
      stage: normalizeAutoTuneStage(parsed.stage),
      baselineThresholds: baseline,
      candidateThresholds: candidate,
      activeThresholds: active,
      canaryPercent: clampInt(parsed.canaryPercent, 1, 100, DEFAULT_AUTOTUNE_CANARY_PERCENT),
      history,
      recommendation: normalizePolicyTunerRecommendation(parsed.recommendation, candidate),
      rollbackCooldownUntil:
        typeof parsed.rollbackCooldownUntil === "string" && parsed.rollbackCooldownUntil.trim()
          ? parsed.rollbackCooldownUntil
          : undefined,
      lastDecision: typeof parsed.lastDecision === "string" ? parsed.lastDecision : undefined,
      lastDecisionAt: typeof parsed.lastDecisionAt === "string" ? parsed.lastDecisionAt : undefined,
      kpi: normalizePolicyTunerKpiState(parsed.kpi),
    };
  } catch {
    return fallback;
  }
}

async function writePolicyTunerState(workspaceDir: string, state: PolicyTunerStateV1) {
  const abs = toAbsPath(workspaceDir, POLICY_TUNER_REL);
  const next = {
    ...state,
    version: 1,
    updatedAt: nowIso(),
    history: state.history.slice(-POLICY_TUNER_HISTORY_MAX),
  };
  await atomicWriteJson(abs, next);
}

async function appendPolicyTunerJournal(workspaceDir: string, entries: PolicyTunerJournalEntry[]) {
  if (entries.length === 0) {
    return;
  }
  const abs = toAbsPath(workspaceDir, POLICY_TUNER_JOURNAL_REL);
  await fs.mkdir(path.dirname(abs), { recursive: true });
  await fs.appendFile(abs, `${entries.map((e) => JSON.stringify(e)).join("\n")}\n`, "utf8");
}

function autoTuneSeedBucket(seed: string) {
  const digest = createHash("sha1").update(seed).digest();
  const hi = digest?.[0] ?? 0;
  const lo = digest?.[1] ?? 0;
  return ((hi << 8) + lo) % 100;
}

function selectAutoTuneVariant(stage: AutoTuneStage, canaryPercent: number, seed: string): AutoTuneVariant {
  if (stage === "active") {
    return "active";
  }
  if (stage !== "canary") {
    return "control";
  }
  const bucket = autoTuneSeedBucket(seed);
  return bucket < clampInt(canaryPercent, 1, 100, DEFAULT_AUTOTUNE_CANARY_PERCENT) ? "canary" : "control";
}

function resolveAutoTuneVariantThresholds(
  variant: AutoTuneVariant,
  baselineThresholds: SignatureThresholds,
  candidateThresholds: SignatureThresholds,
  activeThresholds: SignatureThresholds,
) {
  if (variant === "canary") {
    return normalizeSignatureThresholds(candidateThresholds, baselineThresholds);
  }
  if (variant === "active") {
    return normalizeSignatureThresholds(activeThresholds, baselineThresholds);
  }
  return normalizeSignatureThresholds(baselineThresholds, baselineThresholds);
}

function resolveAutoTuneCreditContract(rawCfg: BrainAutoRecallConfig): AutoTuneCreditContract {
  return {
    version: AUTOTUNE_CREDIT_CONTRACT_VERSION,
    successWeight: clampNumber(
      rawCfg.autoTuneCreditSuccessWeight,
      0,
      3,
      DEFAULT_AUTOTUNE_CREDIT_SUCCESS_WEIGHT,
    ),
    failureWeight: clampNumber(
      rawCfg.autoTuneCreditFailureWeight,
      0,
      4,
      DEFAULT_AUTOTUNE_CREDIT_FAILURE_WEIGHT,
    ),
    blockedWeight: clampNumber(
      rawCfg.autoTuneCreditBlockedWeight,
      0,
      3,
      DEFAULT_AUTOTUNE_CREDIT_BLOCKED_WEIGHT,
    ),
    unmatchedPenalty: clampNumber(
      rawCfg.autoTuneCreditUnmatchedPenalty,
      0,
      4,
      DEFAULT_AUTOTUNE_CREDIT_UNMATCHED_PENALTY,
    ),
    flapPenaltyWeight: clampNumber(
      rawCfg.autoTuneCreditFlapPenaltyWeight,
      0,
      4,
      DEFAULT_AUTOTUNE_CREDIT_FLAP_PENALTY_WEIGHT,
    ),
    transitionPenaltyWeight: clampNumber(
      rawCfg.autoTuneCreditTransitionPenaltyWeight,
      0,
      4,
      DEFAULT_AUTOTUNE_CREDIT_TRANSITION_PENALTY_WEIGHT,
    ),
    inhibitoryBias: clampNumber(
      rawCfg.autoTuneCreditInhibitoryBias,
      0,
      3,
      DEFAULT_AUTOTUNE_CREDIT_INHIBITORY_BIAS,
    ),
  };
}

function computeAutoTuneRunCredits(
  point: Pick<AutoTuneRunPoint, "negativeEvents" | "blockedEvents" | "successEvents" | "unmatchedResults" | "flapRate" | "transitionRate">,
  contract: AutoTuneCreditContract,
) {
  const negativeEvents = clampInt(point.negativeEvents, 0, 1_000_000, 0);
  const blockedEvents = clampInt(point.blockedEvents, 0, 1_000_000, 0);
  const failureEvents = Math.max(0, negativeEvents - blockedEvents);
  const successEvents = clampInt(point.successEvents, 0, 1_000_000, 0);
  const unmatchedResults = clampInt(point.unmatchedResults, 0, 1_000_000, 0);
  const flapRate = clampNumber(point.flapRate, 0, 1, 0);
  const transitionRate = clampNumber(point.transitionRate, 0, 2, 0);

  const successCredit = Number((successEvents * contract.successWeight).toFixed(4));
  const inhibitoryCredit = Number(
    (
      failureEvents * contract.failureWeight +
      blockedEvents * contract.blockedWeight +
      unmatchedResults * contract.unmatchedPenalty +
      flapRate * contract.flapPenaltyWeight +
      transitionRate * contract.transitionPenaltyWeight +
      contract.inhibitoryBias
    ).toFixed(4),
  );
  const netCredit = Number((successCredit - inhibitoryCredit).toFixed(4));

  return {
    failureEvents,
    successCredit,
    inhibitoryCredit,
    netCredit,
  };
}

function summarizeAutoTuneWindow(points: AutoTuneRunPoint[], creditContract: AutoTuneCreditContract) {
  if (points.length === 0) {
    return {
      runs: 0,
      negativePerRun: 0,
      blockedPerRun: 0,
      failurePerRun: 0,
      successPerRun: 0,
      unmatchedRate: 0,
      flapRateAvg: 0,
      transitionRateAvg: 0,
      successCreditPerRun: 0,
      inhibitoryCreditPerRun: 0,
      netCreditPerRun: 0,
      successCreditTotal: 0,
      inhibitoryCreditTotal: 0,
      netCreditTotal: 0,
    };
  }
  const runs = points.length;
  let negative = 0;
  let blocked = 0;
  let failure = 0;
  let success = 0;
  let unmatched = 0;
  let flapRate = 0;
  let transitionRate = 0;
  let successCreditTotal = 0;
  let inhibitoryCreditTotal = 0;
  let netCreditTotal = 0;
  for (const p of points) {
    const credit = computeAutoTuneRunCredits(p, creditContract);
    negative += p.negativeEvents;
    blocked += p.blockedEvents;
    failure += credit.failureEvents;
    success += p.successEvents;
    if (p.unmatchedResults > 0) {
      unmatched += 1;
    }
    flapRate += p.flapRate;
    transitionRate += p.transitionRate;
    successCreditTotal += credit.successCredit;
    inhibitoryCreditTotal += credit.inhibitoryCredit;
    netCreditTotal += credit.netCredit;
  }
  return {
    runs,
    negativePerRun: Number((negative / runs).toFixed(4)),
    blockedPerRun: Number((blocked / runs).toFixed(4)),
    failurePerRun: Number((failure / runs).toFixed(4)),
    successPerRun: Number((success / runs).toFixed(4)),
    unmatchedRate: Number((unmatched / runs).toFixed(4)),
    flapRateAvg: Number((flapRate / runs).toFixed(4)),
    transitionRateAvg: Number((transitionRate / runs).toFixed(4)),
    successCreditPerRun: Number((successCreditTotal / runs).toFixed(4)),
    inhibitoryCreditPerRun: Number((inhibitoryCreditTotal / runs).toFixed(4)),
    netCreditPerRun: Number((netCreditTotal / runs).toFixed(4)),
    successCreditTotal: Number(successCreditTotal.toFixed(4)),
    inhibitoryCreditTotal: Number(inhibitoryCreditTotal.toFixed(4)),
    netCreditTotal: Number(netCreditTotal.toFixed(4)),
  };
}

function adjustThresholdsByStep(base: SignatureThresholds, stepDelta: number) {
  const suggestAfter = clampInt(base.suggestAfter + stepDelta, 1, 20, base.suggestAfter);
  const preflightAfter = clampInt(base.preflightAfter + stepDelta, suggestAfter, 30, Math.max(suggestAfter, base.preflightAfter));
  const enforceAfter = clampInt(base.enforceAfter + stepDelta, preflightAfter, 50, Math.max(preflightAfter, base.enforceAfter));
  return { suggestAfter, preflightAfter, enforceAfter };
}

function buildPolicyTunerRecommendation(params: {
  baseThresholds: SignatureThresholds;
  points: AutoTuneRunPoint[];
  minEvidence: number;
  step: number;
  creditContract: AutoTuneCreditContract;
}): PolicyTunerRecommendation | undefined {
  const points = params.points;
  if (points.length < params.minEvidence) {
    return undefined;
  }

  const stats = summarizeAutoTuneWindow(points, params.creditContract);
  const step = clampInt(params.step, 1, 3, 1);
  let direction = 0;
  let reason = "signals stable; keep thresholds";

  if (stats.unmatchedRate >= 0.08 || stats.flapRateAvg >= 0.1) {
    direction = step;
    reason = "noisy signals (unmatched/flap) detected; relax thresholds to reduce false positives";
  } else if (stats.netCreditPerRun <= -0.35) {
    direction = step;
    reason = "inhibitory credit dominates success credit; relax thresholds to reduce suppressive pressure";
  } else if (stats.netCreditPerRun >= 1.25 && stats.failurePerRun >= 0.5 && stats.unmatchedRate <= 0.03 && stats.flapRateAvg <= 0.05) {
    direction = -step;
    reason = "stable positive net credit with recurring failures; tighten thresholds for earlier prevention";
  } else if (stats.negativePerRun >= 1.0 && stats.unmatchedRate <= 0.03 && stats.flapRateAvg <= 0.05) {
    direction = -step;
    reason = "repeated negatives with stable capture; tighten thresholds for earlier intervention";
  } else if (stats.negativePerRun <= 0.2 && stats.blockedPerRun >= 0.4) {
    direction = step;
    reason = "block-heavy pattern with low failure pressure; relax thresholds to avoid over-enforcement";
  }

  const nextThresholds = normalizeSignatureThresholds(
    direction === 0 ? params.baseThresholds : adjustThresholdsByStep(params.baseThresholds, direction),
    params.baseThresholds,
  );

  const evidenceScore = Math.min(0.3, (points.length / Math.max(params.minEvidence, 1)) * 0.12);
  const signalScore = Math.min(
    0.22,
    stats.negativePerRun * 0.08 +
      stats.unmatchedRate * 0.2 +
      stats.flapRateAvg * 0.2 +
      Math.max(0, -stats.netCreditPerRun) * 0.1,
  );
  const changeBonus = direction === 0 ? -0.05 : 0.06;
  const confidence = Number(clampNumber(0.48 + evidenceScore + signalScore + changeBonus, 0.35, 0.95, 0.5).toFixed(2));

  return {
    thresholds: nextThresholds,
    confidence,
    reason,
    basedOnRuns: points.length,
    generatedAt: nowIso(),
  };
}

function prunePolicyTunerKpiState(kpi: PolicyTunerKpiState) {
  const nowMs = Date.now();
  const ttlMs = POLICY_TUNER_NEGATIVE_TTL_DAYS * 24 * 60 * 60 * 1000;
  const seenEntries = Object.entries(kpi.seenNegativeAt)
    .filter(([, at]) => {
      const ms = Date.parse(at);
      return Number.isFinite(ms) && nowMs - ms <= ttlMs;
    })
    .sort((a, b) => {
      const am = Date.parse(a[1]) || 0;
      const bm = Date.parse(b[1]) || 0;
      return bm - am;
    })
    .slice(0, POLICY_TUNER_SIGNATURE_TRACK_MAX);
  kpi.seenNegativeAt = Object.fromEntries(seenEntries);

  const pendingEntries = Object.entries(kpi.pendingInterventions)
    .filter(([, count]) => clampInt(count, 0, 1_000_000, 0) > 0)
    .sort((a, b) => {
      const av = clampInt(a[1], 0, 1_000_000, 0);
      const bv = clampInt(b[1], 0, 1_000_000, 0);
      return bv - av;
    })
    .slice(0, POLICY_TUNER_SIGNATURE_TRACK_MAX);
  kpi.pendingInterventions = Object.fromEntries(pendingEntries);
}

function updatePolicyTunerKpis(state: PolicyTunerStateV1, signatureEvents: SignatureEvent[]) {
  const kpi = state.kpi;
  for (const evt of signatureEvents) {
    const signature = evt.signature || "unknown";
    if (evt.outcome === "failure" || evt.outcome === "blocked") {
      kpi.totalNegativeEvents += 1;
      if (kpi.seenNegativeAt[signature]) {
        kpi.recurrentNegativeEvents += 1;
      }
      kpi.seenNegativeAt[signature] = evt.at || nowIso();

      if (evt.outcome === "blocked") {
        kpi.interventions += 1;
        kpi.pendingInterventions[signature] = (kpi.pendingInterventions[signature] ?? 0) + 1;
      }
      continue;
    }

    if (evt.outcome === "success") {
      if (kpi.seenNegativeAt[signature]) {
        kpi.preventedRepeats += 1;
        kpi.estimatedTokenSavings += TOKEN_SAVINGS_PER_PREVENTED_REPEAT;
      }
      const pending = clampInt(kpi.pendingInterventions[signature], 0, 1_000_000, 0);
      if (pending > 0) {
        kpi.interventionsResolved += 1;
        if (pending <= 1) {
          delete kpi.pendingInterventions[signature];
        } else {
          kpi.pendingInterventions[signature] = pending - 1;
        }
      }
    }
  }

  prunePolicyTunerKpiState(kpi);
  const recurrenceRate =
    kpi.totalNegativeEvents > 0 ? Number((kpi.recurrentNegativeEvents / kpi.totalNegativeEvents).toFixed(4)) : 0;
  const preventedRepeatRatio =
    kpi.preventedRepeats + kpi.recurrentNegativeEvents > 0
      ? Number((kpi.preventedRepeats / (kpi.preventedRepeats + kpi.recurrentNegativeEvents)).toFixed(4))
      : 0;
  const interventionPrecision =
    kpi.interventions > 0 ? Number((kpi.interventionsResolved / kpi.interventions).toFixed(4)) : 0;
  return {
    recurrenceRate,
    preventedRepeatRatio,
    interventionPrecision,
    tokenSavingsEstimate: kpi.estimatedTokenSavings,
  };
}

function defaultPolicyTunerSummary(
  enabled: boolean,
  baselineThresholds: SignatureThresholds,
  stage: AutoTuneStage,
  variant: AutoTuneVariant,
  creditContract: AutoTuneCreditContract,
): PolicyTunerSummary {
  return {
    enabled,
    stageBefore: stage,
    stageAfter: stage,
    variant,
    decision: enabled ? "steady" : "disabled",
    rollbackTriggered: false,
    cooldownUntil: undefined,
    baselineThresholds: cloneThresholds(baselineThresholds),
    appliedThresholds: cloneThresholds(baselineThresholds),
    candidateThresholds: cloneThresholds(baselineThresholds),
    activeThresholds: cloneThresholds(baselineThresholds),
    recommendation: undefined,
    windowRuns: 0,
    canaryRuns: 0,
    controlRuns: 0,
    creditContractVersion: creditContract.version,
    creditContract,
    shadowCreditRuns: 0,
    shadowSuccessCreditWindow: 0,
    shadowInhibitoryCreditWindow: 0,
    shadowNetCreditWindow: 0,
    canarySuccessCreditWindow: 0,
    canaryInhibitoryCreditWindow: 0,
    canaryNetCreditWindow: 0,
    controlSuccessCreditWindow: 0,
    controlInhibitoryCreditWindow: 0,
    controlNetCreditWindow: 0,
    recurrenceRate: 0,
    preventedRepeatRatio: 0,
    interventionPrecision: 0,
    tokenSavingsEstimate: 0,
    negativeEventsThisRun: 0,
    blockedEventsThisRun: 0,
    failureEventsThisRun: 0,
    successEventsThisRun: 0,
    successCreditThisRun: 0,
    inhibitoryCreditThisRun: 0,
    netCreditThisRun: 0,
    unmatchedResultsThisRun: 0,
    flapRateThisRun: 0,
    transitionRateThisRun: 0,
  };
}

async function runPhase8PolicyTuner(params: {
  workspaceDir: string;
  rawCfg: BrainAutoRecallConfig;
  sessionKey: string;
  prompt: string;
  signatureEvents: SignatureEvent[];
  unmatchedResults: number;
  flapRate: number;
  transitionRate: number;
  logger?: { debug?: (msg: string) => void };
}): Promise<PolicyTunerSummary> {
  const baselineThresholds = resolveSignatureThresholds(params.rawCfg);
  const creditContract = resolveAutoTuneCreditContract(params.rawCfg);
  const autoTuneEnabled =
    typeof params.rawCfg.autoTuneEnabled === "boolean" ? params.rawCfg.autoTuneEnabled : DEFAULT_AUTOTUNE_ENABLED;
  const fallbackContext =
    policyTuneContextBySession.get(params.sessionKey) ??
    ({
      stage: "shadow" as AutoTuneStage,
      variant: "control" as AutoTuneVariant,
      appliedThresholds: baselineThresholds,
      baselineThresholds,
    } as SessionPolicyTuneContext);

  const summary = defaultPolicyTunerSummary(
    autoTuneEnabled,
    baselineThresholds,
    fallbackContext.stage,
    fallbackContext.variant,
    creditContract,
  );
  summary.appliedThresholds = normalizeSignatureThresholds(fallbackContext.appliedThresholds, baselineThresholds);
  summary.baselineThresholds = normalizeSignatureThresholds(fallbackContext.baselineThresholds, baselineThresholds);

  const negativeEventsThisRun = params.signatureEvents.filter((e) => e.outcome === "failure" || e.outcome === "blocked").length;
  const blockedEventsThisRun = params.signatureEvents.filter((e) => e.outcome === "blocked").length;
  const failureEventsThisRun = Math.max(0, negativeEventsThisRun - blockedEventsThisRun);
  const successEventsThisRun = params.signatureEvents.filter((e) => e.outcome === "success").length;
  const runCredits = computeAutoTuneRunCredits(
    {
      negativeEvents: negativeEventsThisRun,
      blockedEvents: blockedEventsThisRun,
      successEvents: successEventsThisRun,
      unmatchedResults: clampInt(params.unmatchedResults, 0, 1_000_000, 0),
      flapRate: clampNumber(params.flapRate, 0, 1, 0),
      transitionRate: clampNumber(params.transitionRate, 0, 2, 0),
    },
    creditContract,
  );
  summary.negativeEventsThisRun = negativeEventsThisRun;
  summary.blockedEventsThisRun = blockedEventsThisRun;
  summary.failureEventsThisRun = failureEventsThisRun;
  summary.successEventsThisRun = successEventsThisRun;
  summary.successCreditThisRun = runCredits.successCredit;
  summary.inhibitoryCreditThisRun = runCredits.inhibitoryCredit;
  summary.netCreditThisRun = runCredits.netCredit;
  summary.unmatchedResultsThisRun = clampInt(params.unmatchedResults, 0, 1_000_000, 0);
  summary.flapRateThisRun = clampNumber(params.flapRate, 0, 1, 0);
  summary.transitionRateThisRun = clampNumber(params.transitionRate, 0, 2, 0);

  if (!autoTuneEnabled) {
    return summary;
  }

  const windowRuns = clampInt(params.rawCfg.autoTuneWindowRuns, 8, 200, DEFAULT_AUTOTUNE_WINDOW_RUNS);
  const minEvidence = clampInt(params.rawCfg.autoTuneMinEvidence, 6, 120, DEFAULT_AUTOTUNE_MIN_EVIDENCE);
  const step = clampInt(params.rawCfg.autoTuneStep, 1, 3, DEFAULT_AUTOTUNE_STEP);
  const canaryPercentCfg = clampInt(params.rawCfg.autoTuneCanaryPercent, 1, 100, DEFAULT_AUTOTUNE_CANARY_PERCENT);
  const shadowToCanaryRuns = clampInt(
    params.rawCfg.autoTuneShadowToCanaryRuns,
    minEvidence,
    300,
    DEFAULT_AUTOTUNE_SHADOW_TO_CANARY_RUNS,
  );
  const canaryToActiveRuns = clampInt(
    params.rawCfg.autoTuneCanaryToActiveRuns,
    Math.max(6, Math.floor(minEvidence / 2)),
    300,
    DEFAULT_AUTOTUNE_CANARY_TO_ACTIVE_RUNS,
  );
  const rollbackErrorRateDelta = clampNumber(
    params.rawCfg.autoTuneRollbackErrorRateDelta,
    0,
    10,
    DEFAULT_AUTOTUNE_ROLLBACK_ERROR_RATE_DELTA,
  );
  const rollbackUnmatchedRateDelta = clampNumber(
    params.rawCfg.autoTuneRollbackUnmatchedRateDelta,
    0,
    1,
    DEFAULT_AUTOTUNE_ROLLBACK_UNMATCHED_RATE_DELTA,
  );
  const rollbackFlapRateDelta = clampNumber(
    params.rawCfg.autoTuneRollbackFlapRateDelta,
    0,
    1,
    DEFAULT_AUTOTUNE_ROLLBACK_FLAP_RATE_DELTA,
  );
  const rollbackCreditDelta = clampNumber(
    params.rawCfg.autoTuneRollbackCreditDelta,
    0,
    10,
    DEFAULT_AUTOTUNE_ROLLBACK_CREDIT_DELTA,
  );
  const rollbackCooldownMinutes = clampInt(
    params.rawCfg.autoTuneRollbackCooldownMinutes,
    5,
    24 * 60,
    DEFAULT_AUTOTUNE_ROLLBACK_COOLDOWN_MINUTES,
  );
  const minConfidence = clampNumber(params.rawCfg.autoTuneMinConfidence, 0.2, 0.99, DEFAULT_AUTOTUNE_MIN_CONFIDENCE);

  summary.windowRuns = windowRuns;

  try {
    const now = nowIso();
    const variantSeed =
      params.sessionKey === "__no_session__" ? `${params.sessionKey}:${hashPromptForLog(params.prompt || "")}` : params.sessionKey;

    return await withBrainStateLock(params.workspaceDir, async () => {
      const state = await loadPolicyTunerState(params.workspaceDir, baselineThresholds);
      const stageBefore = state.stage;
      const variant = fallbackContext.variant || selectAutoTuneVariant(stageBefore, canaryPercentCfg, variantSeed);
      const appliedThresholds = normalizeSignatureThresholds(fallbackContext.appliedThresholds, baselineThresholds);

      state.baselineThresholds = normalizeSignatureThresholds(baselineThresholds, baselineThresholds);
      state.candidateThresholds = normalizeSignatureThresholds(state.candidateThresholds, state.baselineThresholds);
      state.activeThresholds = normalizeSignatureThresholds(state.activeThresholds, state.baselineThresholds);
      state.canaryPercent = canaryPercentCfg;

      const runPoint: AutoTuneRunPoint = {
        at: now,
        sessionKey: params.sessionKey,
        variant,
        negativeEvents: negativeEventsThisRun,
        blockedEvents: blockedEventsThisRun,
        failureEvents: failureEventsThisRun,
        successEvents: successEventsThisRun,
        unmatchedResults: summary.unmatchedResultsThisRun,
        flapRate: summary.flapRateThisRun,
        transitionRate: summary.transitionRateThisRun,
        creditContractVersion: creditContract.version,
        successCredit: runCredits.successCredit,
        inhibitoryCredit: runCredits.inhibitoryCredit,
        netCredit: runCredits.netCredit,
      };
      state.history.push(runPoint);
      if (state.history.length > POLICY_TUNER_HISTORY_MAX) {
        state.history = state.history.slice(state.history.length - POLICY_TUNER_HISTORY_MAX);
      }

      const kpiSnapshot = updatePolicyTunerKpis(state, params.signatureEvents);

      const nonCanaryWindow = state.history.filter((x) => x.variant !== "canary").slice(-windowRuns);
      const recommendation = buildPolicyTunerRecommendation({
        baseThresholds: state.candidateThresholds,
        points: nonCanaryWindow,
        minEvidence,
        step,
        creditContract,
      });
      const recommendationChanged =
        Boolean(recommendation) &&
        (!state.recommendation || !thresholdsEqual(state.recommendation.thresholds, recommendation.thresholds));
      if (recommendation) {
        state.recommendation = recommendation;
      }

      let decision = "steady";
      let rollbackTriggered = false;
      const nowMs = Date.parse(now);
      const cooldownUntilMs = state.rollbackCooldownUntil ? Date.parse(state.rollbackCooldownUntil) : Number.NaN;
      const cooldownActive = Number.isFinite(cooldownUntilMs) && cooldownUntilMs > nowMs;
      let stageAfter = state.stage;

      if (cooldownActive && stageAfter !== "shadow") {
        stageAfter = "shadow";
        decision = "cooldown-force-shadow";
      }

      if (!cooldownActive) {
        if (
          stageAfter === "shadow" &&
          state.recommendation &&
          state.recommendation.confidence >= minConfidence &&
          nonCanaryWindow.length >= shadowToCanaryRuns
        ) {
          stageAfter = "canary";
          state.candidateThresholds = cloneThresholds(state.recommendation.thresholds);
          decision = "promote-shadow-to-canary";
        } else if (stageAfter === "canary") {
          if (state.recommendation && state.recommendation.confidence >= minConfidence) {
            state.candidateThresholds = cloneThresholds(state.recommendation.thresholds);
          }

          const canaryWindow = state.history.filter((x) => x.variant === "canary").slice(-windowRuns);
          const controlWindow = state.history.filter((x) => x.variant === "control").slice(-windowRuns);
          summary.canaryRuns = canaryWindow.length;
          summary.controlRuns = controlWindow.length;

          const minCompareRuns = Math.max(4, Math.floor(minEvidence / 2));
          if (canaryWindow.length >= minCompareRuns && controlWindow.length >= minCompareRuns) {
            const canaryStats = summarizeAutoTuneWindow(canaryWindow, creditContract);
            const controlStats = summarizeAutoTuneWindow(controlWindow, creditContract);
            const errorRateDelta = canaryStats.negativePerRun - controlStats.negativePerRun;
            const unmatchedDelta = canaryStats.unmatchedRate - controlStats.unmatchedRate;
            const flapDelta = canaryStats.flapRateAvg - controlStats.flapRateAvg;
            const creditDelta = controlStats.netCreditPerRun - canaryStats.netCreditPerRun;

            if (
              errorRateDelta > rollbackErrorRateDelta ||
              unmatchedDelta > rollbackUnmatchedRateDelta ||
              flapDelta > rollbackFlapRateDelta ||
              creditDelta > rollbackCreditDelta
            ) {
              rollbackTriggered = true;
              stageAfter = "shadow";
              const cooldownMs = rollbackCooldownMinutes * 60_000;
              state.rollbackCooldownUntil = toIsoIfFinite(nowMs + cooldownMs);
              decision = `rollback-canary(errorDelta=${errorRateDelta.toFixed(3)}, unmatchedDelta=${unmatchedDelta.toFixed(3)}, flapDelta=${flapDelta.toFixed(3)}, creditDelta=${creditDelta.toFixed(3)})`;
            } else if (
              canaryWindow.length >= canaryToActiveRuns &&
              state.recommendation &&
              state.recommendation.confidence >= minConfidence &&
              creditDelta <= rollbackCreditDelta * 0.5
            ) {
              stageAfter = "active";
              state.activeThresholds = cloneThresholds(state.candidateThresholds);
              decision = "promote-canary-to-active";
            }
          }
        } else if (stageAfter === "active" && state.recommendation && state.recommendation.confidence >= minConfidence) {
          if (!thresholdsEqual(state.activeThresholds, state.recommendation.thresholds)) {
            state.activeThresholds = cloneThresholds(state.recommendation.thresholds);
            decision = "active-threshold-adjust";
          }
        }
      }

      state.stage = stageAfter;
      state.lastDecision = decision;
      state.lastDecisionAt = now;

      const journal: PolicyTunerJournalEntry[] = [];
      if (recommendationChanged && state.recommendation) {
        journal.push({
          at: now,
          kind: "recommendation",
          stageBefore,
          stageAfter,
          variant,
          decision,
          reason: state.recommendation.reason,
          baselineThresholds: cloneThresholds(state.baselineThresholds),
          candidateThresholds: cloneThresholds(state.candidateThresholds),
          activeThresholds: cloneThresholds(state.activeThresholds),
          metrics: {
            negativeEvents: negativeEventsThisRun,
            blockedEvents: blockedEventsThisRun,
            failureEvents: failureEventsThisRun,
            successEvents: successEventsThisRun,
            unmatchedResults: summary.unmatchedResultsThisRun,
            flapRate: summary.flapRateThisRun,
            transitionRate: summary.transitionRateThisRun,
            successCredit: runCredits.successCredit,
            inhibitoryCredit: runCredits.inhibitoryCredit,
            netCredit: runCredits.netCredit,
          },
        });
      }
      if (rollbackTriggered) {
        journal.push({
          at: now,
          kind: "rollback",
          stageBefore,
          stageAfter,
          variant,
          decision,
          reason: "canary regression threshold exceeded",
          baselineThresholds: cloneThresholds(state.baselineThresholds),
          candidateThresholds: cloneThresholds(state.candidateThresholds),
          activeThresholds: cloneThresholds(state.activeThresholds),
          metrics: {
            negativeEvents: negativeEventsThisRun,
            blockedEvents: blockedEventsThisRun,
            failureEvents: failureEventsThisRun,
            successEvents: successEventsThisRun,
            unmatchedResults: summary.unmatchedResultsThisRun,
            flapRate: summary.flapRateThisRun,
            transitionRate: summary.transitionRateThisRun,
            successCredit: runCredits.successCredit,
            inhibitoryCredit: runCredits.inhibitoryCredit,
            netCredit: runCredits.netCredit,
          },
        });
      }
      if (stageBefore !== stageAfter) {
        journal.push({
          at: now,
          kind: "stage_change",
          stageBefore,
          stageAfter,
          variant,
          decision,
          reason: decision,
          baselineThresholds: cloneThresholds(state.baselineThresholds),
          candidateThresholds: cloneThresholds(state.candidateThresholds),
          activeThresholds: cloneThresholds(state.activeThresholds),
          metrics: {
            negativeEvents: negativeEventsThisRun,
            blockedEvents: blockedEventsThisRun,
            failureEvents: failureEventsThisRun,
            successEvents: successEventsThisRun,
            unmatchedResults: summary.unmatchedResultsThisRun,
            flapRate: summary.flapRateThisRun,
            transitionRate: summary.transitionRateThisRun,
            successCredit: runCredits.successCredit,
            inhibitoryCredit: runCredits.inhibitoryCredit,
            netCredit: runCredits.netCredit,
          },
        });
      }
      if (journal.length === 0 && (negativeEventsThisRun > 0 || summary.unmatchedResultsThisRun > 0)) {
        journal.push({
          at: now,
          kind: "snapshot",
          stageBefore,
          stageAfter,
          variant,
          decision,
          reason: "run snapshot",
          baselineThresholds: cloneThresholds(state.baselineThresholds),
          candidateThresholds: cloneThresholds(state.candidateThresholds),
          activeThresholds: cloneThresholds(state.activeThresholds),
          metrics: {
            negativeEvents: negativeEventsThisRun,
            blockedEvents: blockedEventsThisRun,
            failureEvents: failureEventsThisRun,
            successEvents: successEventsThisRun,
            unmatchedResults: summary.unmatchedResultsThisRun,
            flapRate: summary.flapRateThisRun,
            transitionRate: summary.transitionRateThisRun,
            successCredit: runCredits.successCredit,
            inhibitoryCredit: runCredits.inhibitoryCredit,
            netCredit: runCredits.netCredit,
          },
        });
      }

      await writePolicyTunerState(params.workspaceDir, state);
      await appendPolicyTunerJournal(params.workspaceDir, journal);

      const canaryWindow = state.history.filter((x) => x.variant === "canary").slice(-windowRuns);
      const controlWindow = state.history.filter((x) => x.variant === "control").slice(-windowRuns);
      const activeWindow = state.history.filter((x) => x.variant === "active").slice(-windowRuns);
      const shadowWindow = state.history.filter((x) => x.variant !== "canary").slice(-windowRuns);
      const controlCreditWindow = controlWindow.concat(state.stage === "active" ? activeWindow : []);
      const compareControlRuns = controlWindow.length + (state.stage === "active" ? activeWindow.length : 0);
      const canaryCreditStats = summarizeAutoTuneWindow(canaryWindow, creditContract);
      const controlCreditStats = summarizeAutoTuneWindow(controlCreditWindow, creditContract);
      const shadowCreditStats = summarizeAutoTuneWindow(shadowWindow, creditContract);

      const out: PolicyTunerSummary = {
        enabled: true,
        stageBefore,
        stageAfter,
        variant,
        decision,
        rollbackTriggered,
        cooldownUntil: state.rollbackCooldownUntil,
        baselineThresholds: cloneThresholds(state.baselineThresholds),
        appliedThresholds,
        candidateThresholds: cloneThresholds(state.candidateThresholds),
        activeThresholds: cloneThresholds(state.activeThresholds),
        recommendation: state.recommendation,
        windowRuns,
        canaryRuns: canaryWindow.length,
        controlRuns: compareControlRuns,
        creditContractVersion: creditContract.version,
        creditContract,
        shadowCreditRuns: shadowCreditStats.runs,
        shadowSuccessCreditWindow: shadowCreditStats.successCreditTotal,
        shadowInhibitoryCreditWindow: shadowCreditStats.inhibitoryCreditTotal,
        shadowNetCreditWindow: shadowCreditStats.netCreditTotal,
        canarySuccessCreditWindow: canaryCreditStats.successCreditTotal,
        canaryInhibitoryCreditWindow: canaryCreditStats.inhibitoryCreditTotal,
        canaryNetCreditWindow: canaryCreditStats.netCreditTotal,
        controlSuccessCreditWindow: controlCreditStats.successCreditTotal,
        controlInhibitoryCreditWindow: controlCreditStats.inhibitoryCreditTotal,
        controlNetCreditWindow: controlCreditStats.netCreditTotal,
        recurrenceRate: kpiSnapshot.recurrenceRate,
        preventedRepeatRatio: kpiSnapshot.preventedRepeatRatio,
        interventionPrecision: kpiSnapshot.interventionPrecision,
        tokenSavingsEstimate: kpiSnapshot.tokenSavingsEstimate,
        negativeEventsThisRun,
        blockedEventsThisRun,
        failureEventsThisRun,
        successEventsThisRun,
        successCreditThisRun: runCredits.successCredit,
        inhibitoryCreditThisRun: runCredits.inhibitoryCredit,
        netCreditThisRun: runCredits.netCredit,
        unmatchedResultsThisRun: summary.unmatchedResultsThisRun,
        flapRateThisRun: summary.flapRateThisRun,
        transitionRateThisRun: summary.transitionRateThisRun,
      };
      return out;
    });
  } catch (err) {
    params.logger?.debug?.(`[brain-autorecall] phase8 policy tuner failed: ${String(err)}`);
    return summary;
  }
}

function defaultHebbianState(): HebbianStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    nodes: {},
    edgesByFrom: {},
  };
}

async function loadHebbianState(workspaceDir: string): Promise<HebbianStateV1> {
  const abs = toAbsPath(workspaceDir, HEBBIAN_GRAPH_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as any;
    if (parsed && parsed.version === 1 && parsed.nodes && parsed.edgesByFrom) {
      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        nodes: typeof parsed.nodes === "object" && parsed.nodes ? parsed.nodes : {},
        edgesByFrom: typeof parsed.edgesByFrom === "object" && parsed.edgesByFrom ? parsed.edgesByFrom : {},
      };
    }
  } catch {
    // ignore
  }
  return defaultHebbianState();
}

async function writeHebbianState(workspaceDir: string, state: HebbianStateV1) {
  const abs = toAbsPath(workspaceDir, HEBBIAN_GRAPH_REL);
  const next = {
    version: 1 as const,
    updatedAt: nowIso(),
    nodes: state.nodes,
    edgesByFrom: state.edgesByFrom,
  };
  await atomicWriteJson(abs, next);
}

function halfLifeMultiplier(ageMs: number, halfLifeMs: number) {
  if (!Number.isFinite(ageMs) || ageMs <= 0 || !Number.isFinite(halfLifeMs) || halfLifeMs <= 0) {
    return 1;
  }
  return Math.pow(0.5, ageMs / halfLifeMs);
}

function decayedHebbianValue(value: number, lastSeenAt: string, nowMs: number, halfLifeMs: number) {
  const base = Number.isFinite(value) ? Math.max(0, value) : 0;
  const lastMs = Date.parse(lastSeenAt);
  if (!Number.isFinite(lastMs)) {
    return base;
  }
  const ageMs = Math.max(0, nowMs - lastMs);
  return base * halfLifeMultiplier(ageMs, halfLifeMs);
}

function medianOfNumbers(values: number[]) {
  if (!Array.isArray(values) || values.length === 0) {
    return 1;
  }
  const sorted = values
    .filter((x) => Number.isFinite(x) && x > 0)
    .sort((a, b) => a - b);
  if (sorted.length === 0) {
    return 1;
  }
  const mid = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 0) {
    return (sorted[mid - 1] + sorted[mid]) / 2;
  }
  return sorted[mid] ?? 1;
}

function structuralHubPenaltyForDegree(params: {
  degree: number;
  degreeMedian: number;
  gamma: number;
  minPenalty: number;
}) {
  const degree = Math.max(0, Math.trunc(params.degree));
  if (degree <= 1) {
    return 1;
  }
  const degreeMedian = Math.max(1, params.degreeMedian);
  const gamma = clampNumber(params.gamma, 0.2, 1.2, DEFAULT_STRUCTURAL_HUB_GAMMA);
  const minPenalty = clampNumber(params.minPenalty, 0.05, 0.95, DEFAULT_STRUCTURAL_HUB_PENALTY_MIN);
  const logPenalty = 1 / Math.max(1, Math.log2(2 + degree));
  const ratioPenalty = Math.min(1, Math.pow(degreeMedian / Math.max(1, degree), gamma));
  return clampNumber(Math.min(logPenalty, ratioPenalty), minPenalty, 1, minPenalty);
}

function structuralDecayedEdgeWeights(params: {
  edge: Partial<StructuralEdgeEntry> | undefined;
  nowMs: number;
  shortHalfLifeMs: number;
  longHalfLifeMs: number;
  blendLongWeight: number;
}) {
  const edge = params.edge ?? {};
  const lastSeenAt = typeof edge.lastSeenAt === "string" && edge.lastSeenAt.trim() ? edge.lastSeenAt : nowIso();
  const shortBase = clampNumber(
    typeof edge.shortWeight === "number" ? edge.shortWeight : edge.weight,
    0,
    1,
    0,
  );
  const longBase = clampNumber(
    typeof edge.longWeight === "number" ? edge.longWeight : edge.weight,
    0,
    1,
    0,
  );
  const shortDecayed = decayedHebbianValue(shortBase, lastSeenAt, params.nowMs, params.shortHalfLifeMs);
  const longDecayed = decayedHebbianValue(longBase, lastSeenAt, params.nowMs, params.longHalfLifeMs);
  const blendLongWeight = clampNumber(params.blendLongWeight, 0.4, 0.95, DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT);
  const effective = clampNumber(longDecayed * blendLongWeight + shortDecayed * (1 - blendLongWeight), 0, 1, 0);
  return {
    shortDecayed,
    longDecayed,
    effective,
    lastSeenAt,
  };
}

function hasExplicitStructuralPathMatch(relPath: string, tokens: string[]) {
  const p = normalizeRelPath(relPath).trim().toLowerCase();
  if (!p || !Array.isArray(tokens) || tokens.length === 0) {
    return false;
  }
  const base = path.basename(p).toLowerCase();
  const baseNoExt = base.replace(/\.[^.]+$/, "");
  const parts = p.split("/").filter(Boolean);
  for (const rawToken of tokens) {
    const t = String(rawToken || "").trim().toLowerCase();
    if (!t) {
      continue;
    }
    if (t === p || t === base || t === baseNoExt) {
      return true;
    }
    if (parts.includes(t)) {
      return true;
    }
  }
  return false;
}

function countHebbianEdges(state: HebbianStateV1) {
  let total = 0;
  for (const targets of Object.values(state.edgesByFrom)) {
    if (!targets || typeof targets !== "object") {
      continue;
    }
    total += Object.keys(targets).length;
  }
  return total;
}

function reinforceHebbianDirectional(params: {
  state: HebbianStateV1;
  from: string;
  to: string;
  nowIso: string;
  nowMs: number;
  halfLifeMs: number;
  distance: number;
  fromHits: number;
  toHits: number;
}) {
  const { state, from, to, nowIso, nowMs, halfLifeMs, distance, fromHits, toHits } = params;
  if (!from || !to || from === to) {
    return;
  }

  const edges = state.edgesByFrom[from] ?? {};
  const edge = edges[to] ?? { weight: 0, count: 0, lastSeenAt: nowIso };
  const currentWeight = decayedHebbianValue(edge.weight, edge.lastSeenAt, nowMs, halfLifeMs);

  const distanceFactor = 1 / (1 + Math.max(0, distance - 1) * 0.45);
  const myelinationFactor = 1 + Math.min(0.55, Math.log10(1 + Math.max(0, Math.min(fromHits, toHits))));
  const learnRate = clampNumber(0.12 * distanceFactor * myelinationFactor, 0.03, 0.7, 0.12);

  const nextWeight = clampNumber(currentWeight + (1 - currentWeight) * learnRate, 0, 1, currentWeight);
  edges[to] = {
    weight: Number(nextWeight.toFixed(5)),
    count: clampInt((edge.count ?? 0) + 1, 0, 1_000_000_000, 0),
    lastSeenAt: nowIso,
  };
  state.edgesByFrom[from] = edges;
}

function pruneHebbianState(state: HebbianStateV1, nowMs: number, halfLifeMs: number, nodeMax: number) {
  for (const [from, targets] of Object.entries(state.edgesByFrom)) {
    const keptEntries = Object.entries(targets ?? {})
      .map(([to, edge]) => {
        const decayed = decayedHebbianValue(edge?.weight ?? 0, edge?.lastSeenAt ?? nowIso(), nowMs, halfLifeMs);
        return {
          to,
          edge,
          decayed,
        };
      })
      .filter((x) => x.decayed >= 0.02)
      .sort((a, b) => {
        if (b.decayed !== a.decayed) {
          return b.decayed - a.decayed;
        }
        return a.to.localeCompare(b.to);
      })
      .slice(0, 140)
      .map((x) => [
        x.to,
        {
          weight: Number(clampNumber(x.decayed, 0, 1, 0).toFixed(5)),
          count: clampInt(x.edge?.count, 0, 1_000_000_000, 0),
          lastSeenAt: typeof x.edge?.lastSeenAt === "string" && x.edge.lastSeenAt.trim() ? x.edge.lastSeenAt : nowIso(),
        },
      ] as const);

    if (keptEntries.length === 0) {
      delete state.edgesByFrom[from];
      continue;
    }
    state.edgesByFrom[from] = Object.fromEntries(keptEntries);
  }

  const nodeEntries = Object.entries(state.nodes)
    .map(([p, node]) => {
      const decayedHits = decayedHebbianValue(node?.hits ?? 0, node?.lastSeenAt ?? nowIso(), nowMs, halfLifeMs);
      return {
        path: p,
        node: {
          hits: Number(Math.max(0, decayedHits).toFixed(5)),
          lastSeenAt: typeof node?.lastSeenAt === "string" && node.lastSeenAt.trim() ? node.lastSeenAt : nowIso(),
        },
      };
    })
    .filter((x) => x.node.hits >= 0.04)
    .sort((a, b) => {
      if (b.node.hits !== a.node.hits) {
        return b.node.hits - a.node.hits;
      }
      return a.path.localeCompare(b.path);
    })
    .slice(0, Math.max(300, nodeMax));

  const keepNodeSet = new Set(nodeEntries.map((x) => x.path));
  state.nodes = Object.fromEntries(nodeEntries.map((x) => [x.path, x.node]));

  for (const from of Object.keys(state.edgesByFrom)) {
    if (!keepNodeSet.has(from)) {
      delete state.edgesByFrom[from];
      continue;
    }
    const targets = state.edgesByFrom[from] ?? {};
    for (const to of Object.keys(targets)) {
      if (!keepNodeSet.has(to)) {
        delete targets[to];
      }
    }
    if (Object.keys(targets).length === 0) {
      delete state.edgesByFrom[from];
    } else {
      state.edgesByFrom[from] = targets;
    }
  }
}

async function updateHebbianGraphFromAccesses(params: {
  workspaceDir: string;
  rawCfg: BrainAutoRecallConfig;
  accesses: Array<{ path: string; atMs: number; source: string }>;
  logger?: { debug?: (msg: string) => void };
}): Promise<HebbianUpdateSummary> {
  const enabled = typeof params.rawCfg.hebbianEnabled === "boolean" ? params.rawCfg.hebbianEnabled : DEFAULT_HEBBIAN_ENABLED;
  const summary: HebbianUpdateSummary = {
    enabled,
    accessCount: params.accesses.length,
    uniquePaths: 0,
    pairsReinforced: 0,
    nodeCount: 0,
    edgeCount: 0,
  };
  if (!enabled || params.accesses.length === 0) {
    return summary;
  }

  const windowSize = clampInt(params.rawCfg.hebbianWindow, 2, 14, DEFAULT_HEBBIAN_WINDOW);
  const nodeMax = clampInt(params.rawCfg.hebbianNodeMax, 400, 50_000, DEFAULT_HEBBIAN_NODE_MAX);
  const halfLifeDays = clampInt(
    params.rawCfg.hebbianDecayHalfLifeDays,
    1,
    365,
    DEFAULT_HEBBIAN_DECAY_HALFLIFE_DAYS,
  );
  const halfLifeMs = halfLifeDays * 24 * 60 * 60 * 1000;

  try {
    return await withBrainStateLock(params.workspaceDir, async () => {
      const now = nowIso();
      const nowMs = Date.now();
      const state = await loadHebbianState(params.workspaceDir);

      const ordered = params.accesses
        .filter((x) => x && typeof x.path === "string" && x.path.trim())
        .sort((a, b) => {
          if (a.atMs !== b.atMs) {
            return a.atMs - b.atMs;
          }
          return a.path.localeCompare(b.path);
        })
        .map((x) => normalizeRelPath(x.path).trim())
        .filter(Boolean);

      const compacted: string[] = [];
      for (const p of ordered) {
        if (compacted.length > 0 && compacted[compacted.length - 1] === p) {
          continue;
        }
        compacted.push(p);
      }

      const uniquePaths = new Set(compacted);
      summary.uniquePaths = uniquePaths.size;

      for (const p of compacted) {
        const node = state.nodes[p] ?? { hits: 0, lastSeenAt: now };
        const decayedHits = decayedHebbianValue(node.hits, node.lastSeenAt, nowMs, halfLifeMs);
        state.nodes[p] = {
          hits: Number((decayedHits + 1).toFixed(5)),
          lastSeenAt: now,
        };
      }

      for (let i = 0; i < compacted.length; i++) {
        const from = compacted[i] ?? "";
        if (!from) {
          continue;
        }
        for (let j = i + 1; j < Math.min(compacted.length, i + windowSize + 1); j++) {
          const to = compacted[j] ?? "";
          if (!to || to === from) {
            continue;
          }
          const fromHits = state.nodes[from]?.hits ?? 1;
          const toHits = state.nodes[to]?.hits ?? 1;
          const distance = j - i;

          reinforceHebbianDirectional({ state, from, to, nowIso: now, nowMs, halfLifeMs, distance, fromHits, toHits });
          reinforceHebbianDirectional({ state, from: to, to: from, nowIso: now, nowMs, halfLifeMs, distance, fromHits: toHits, toHits: fromHits });
          summary.pairsReinforced += 1;
        }
      }

      pruneHebbianState(state, nowMs, halfLifeMs, nodeMax);
      await writeHebbianState(params.workspaceDir, state);

      summary.nodeCount = Object.keys(state.nodes).length;
      summary.edgeCount = countHebbianEdges(state);
      return summary;
    });
  } catch (err) {
    params.logger?.debug?.(`[brain-autorecall] hebbian update failed: ${String(err)}`);
    return summary;
  }
}

function hebbianExpand(params: {
  seeds: SearchResult[];
  state: HebbianStateV1;
  hops: number;
  maxNodes: number;
  halfLifeDays: number;
}) {
  const hops = clampInt(params.hops, 0, 6, DEFAULT_HEBBIAN_HOPS);
  const maxNodes = clampInt(params.maxNodes, 1, 500, DEFAULT_HEBBIAN_MAX_NODES);
  if (hops <= 0 || maxNodes <= 0 || !params.state || !params.state.edgesByFrom) {
    return [] as SearchResult[];
  }

  const nowMs = Date.now();
  const halfLifeMs = clampInt(params.halfLifeDays, 1, 365, DEFAULT_HEBBIAN_DECAY_HALFLIFE_DAYS) * 24 * 60 * 60 * 1000;
  const seedPaths = new Set<string>();
  const selected = new Map<string, number>();
  let frontier: Array<{ path: string; weight: number }> = [];

  for (const seed of params.seeds) {
    const p = normalizeRelPath(seed?.path).trim();
    if (!p || !isHebbianPathTrackable(p)) {
      continue;
    }
    const base = clampNumber(seed?.score, 0.2, 1, 0.6);
    seedPaths.add(p);
    const prev = selected.get(p) ?? 0;
    if (base > prev) {
      selected.set(p, base);
      frontier.push({ path: p, weight: base });
    }
  }

  for (let hop = 0; hop < hops; hop++) {
    if (selected.size >= maxNodes) {
      break;
    }
    const candidates = new Map<string, number>();

    for (const cur of frontier) {
      const edges = params.state.edgesByFrom[cur.path] ?? {};
      const degree = Object.keys(edges).length;
      if (degree <= 0) {
        continue;
      }
      const fanPenalty = 1 / Math.max(1, Math.log2(2 + degree));

      for (const [to, edge] of Object.entries(edges)) {
        if (!to || selected.has(to) || !isHebbianPathTrackable(to)) {
          continue;
        }
        const edgeWeight = decayedHebbianValue(edge?.weight ?? 0, edge?.lastSeenAt ?? nowIso(), nowMs, halfLifeMs);
        if (edgeWeight <= 0.02) {
          continue;
        }

        const nodeHits = params.state.nodes[to]?.hits ?? 0;
        const nodeLast = params.state.nodes[to]?.lastSeenAt ?? nowIso();
        const nodeStrength = decayedHebbianValue(nodeHits, nodeLast, nowMs, halfLifeMs);
        const myelination = 1 + Math.min(0.4, Math.log10(1 + Math.max(0, nodeStrength)) * 0.2);

        const candidateWeight = cur.weight * edgeWeight * fanPenalty * myelination;
        const prev = candidates.get(to) ?? 0;
        if (candidateWeight > prev) {
          candidates.set(to, candidateWeight);
        }
      }
    }

    const remaining = maxNodes - selected.size;
    if (remaining <= 0) {
      break;
    }

    frontier = Array.from(candidates.entries())
      .sort((a, b) => {
        if (b[1] !== a[1]) {
          return b[1] - a[1];
        }
        return a[0].localeCompare(b[0]);
      })
      .slice(0, remaining)
      .map(([path, weight]) => ({ path, weight }));

    if (frontier.length === 0) {
      break;
    }

    for (const n of frontier) {
      selected.set(n.path, n.weight);
    }
  }

  const out: SearchResult[] = [];
  for (const [p, activation] of selected.entries()) {
    if (seedPaths.has(p)) {
      continue;
    }
    out.push({
      path: p,
      score: clampNumber(0.22 + activation * 0.7, 0.1, 0.96, 0.22),
      snippet: `Hebbian recall (activation ${activation.toFixed(2)})`,
      source: "graph:hebbian",
    });
  }

  return out.sort((a, b) => {
    const as = clampNumber(a.score, 0, 1, 0);
    const bs = clampNumber(b.score, 0, 1, 0);
    if (bs !== as) {
      return bs - as;
    }
    return a.path.localeCompare(b.path);
  });
}

function countStructuralEdges(state: StructuralStateV1) {
  let total = 0;
  for (const targets of Object.values(state.edgesByFrom)) {
    if (!targets || typeof targets !== "object") {
      continue;
    }
    total += Object.keys(targets).length;
  }
  return total;
}

function defaultStructuralState(): StructuralStateV1 {
  return {
    version: 1,
    updatedAt: nowIso(),
    nodes: {},
    edgesByFrom: {},
  };
}

function isStructuralStateEmpty(state: StructuralStateV1 | null | undefined) {
  if (!state || typeof state !== "object") {
    return true;
  }
  const nodeCount = Object.keys(state.nodes ?? {}).length;
  if (nodeCount > 0) {
    return false;
  }
  return countStructuralEdges(state) <= 0;
}

async function loadStructuralState(
  workspaceDir: string,
  options?: SqliteStateIoOptions,
): Promise<StructuralStateV1> {
  const authorityMode = options?.authorityMode ?? DEFAULT_SQLITE_STATE_AUTHORITY;
  const readFallbackToJson =
    typeof options?.readFallbackToJson === "boolean"
      ? options.readFallbackToJson
      : DEFAULT_SQLITE_STATE_READ_FALLBACK_TO_JSON;

  if (authorityMode === "sqlite") {
    const sqliteLoad = await loadStructuralStateFromSqliteShadow(workspaceDir);
    const sqliteState = !sqliteLoad.partial ? sqliteLoad.state : null;
    if (sqliteState && !isStructuralStateEmpty(sqliteState)) {
      return sqliteState;
    }
    if (!readFallbackToJson) {
      return sqliteState ?? defaultStructuralState();
    }
    options?.logger?.debug?.(
      sqliteLoad.error
        ? `[brain-autorecall] sqlite structural authority unavailable (${sqliteLoad.error}); falling back to JSON state`
        : sqliteState
          ? "[brain-autorecall] sqlite structural authority empty; falling back to JSON state"
          : "[brain-autorecall] sqlite structural authority unavailable; falling back to JSON state",
    );
  }

  const abs = toAbsPath(workspaceDir, STRUCTURAL_GRAPH_REL);
  try {
    const raw = await fs.readFile(abs, "utf8");
    const parsed = JSON.parse(raw) as any;
    if (parsed && parsed.version === 1 && parsed.nodes && parsed.edgesByFrom) {
      return {
        version: 1,
        updatedAt: typeof parsed.updatedAt === "string" && parsed.updatedAt.trim() ? parsed.updatedAt : nowIso(),
        nodes: typeof parsed.nodes === "object" && parsed.nodes ? parsed.nodes : {},
        edgesByFrom: typeof parsed.edgesByFrom === "object" && parsed.edgesByFrom ? parsed.edgesByFrom : {},
      };
    }
  } catch {
    // ignore
  }
  return defaultStructuralState();
}

async function writeStructuralState(workspaceDir: string, state: StructuralStateV1, options?: SqliteStateIoOptions) {
  const abs = toAbsPath(workspaceDir, STRUCTURAL_GRAPH_REL);
  const next = {
    version: 1 as const,
    updatedAt: nowIso(),
    nodes: state.nodes,
    edgesByFrom: state.edgesByFrom,
  };
  const authorityMode = options?.authorityMode ?? DEFAULT_SQLITE_STATE_AUTHORITY;
  const mirrorJsonWrites =
    typeof options?.mirrorJsonWrites === "boolean"
      ? options.mirrorJsonWrites
      : DEFAULT_SQLITE_STATE_MIRROR_JSON_WRITES;
  const writeFallbackToJsonOnError =
    typeof options?.writeFallbackToJsonOnError === "boolean"
      ? options.writeFallbackToJsonOnError
      : DEFAULT_SQLITE_STATE_WRITE_FALLBACK_TO_JSON_ON_ERROR;

  if (authorityMode === "sqlite") {
    const sqliteSynced = await shadowWriteStructuralStateToSqlite(workspaceDir, next);
    if (sqliteSynced) {
      if (mirrorJsonWrites) {
        await atomicWriteJson(abs, next);
      }
      return;
    }
    if (writeFallbackToJsonOnError) {
      options?.logger?.debug?.("[brain-autorecall] sqlite structural authority write failed; persisting JSON fallback");
      await atomicWriteJson(abs, next);
    }
    return;
  }

  await atomicWriteJson(abs, next);
  await shadowWriteStructuralStateToSqlite(workspaceDir, next);
}

async function getTreeSitterParserCtor() {
  if (treeSitterRuntimeCache.checked) {
    return treeSitterRuntimeCache.parserCtor;
  }
  treeSitterRuntimeCache.checked = true;
  try {
    const mod = await import("tree-sitter");
    treeSitterRuntimeCache.parserCtor = (mod as any)?.default ?? (mod as any)?.Parser ?? mod;
  } catch {
    treeSitterRuntimeCache.parserCtor = undefined;
  }
  return treeSitterRuntimeCache.parserCtor;
}

async function getTreeSitterLanguage(language: string) {
  if (treeSitterRuntimeCache.languages.has(language)) {
    return treeSitterRuntimeCache.languages.get(language);
  }

  let langObj: any = null;
  try {
    if (language === "typescript") {
      const mod = await import("tree-sitter-typescript");
      langObj = (mod as any)?.typescript ?? (mod as any)?.default?.typescript ?? null;
    } else if (language === "javascript") {
      const mod = await import("tree-sitter-javascript");
      langObj = (mod as any)?.default ?? mod;
    } else if (language === "python") {
      const mod = await import("tree-sitter-python");
      langObj = (mod as any)?.default ?? mod;
    }
  } catch {
    langObj = null;
  }

  treeSitterRuntimeCache.languages.set(language, langObj);
  return langObj;
}

function extractImportSpecifiersByRegex(text: string, language: string) {
  const specs: string[] = [];
  const push = (value: unknown) => {
    const v = typeof value === "string" ? value.trim() : "";
    if (!v || v.startsWith("#")) {
      return;
    }
    specs.push(v);
  };

  if (language === "javascript" || language === "typescript" || language === "generic") {
    const patterns = [
      /\bimport\s+[^'"\n]*?\s+from\s*["']([^"']+)["']/g,
      /\bimport\s*["']([^"']+)["']/g,
      /\bexport\s+[^'"\n]*?\s+from\s*["']([^"']+)["']/g,
      /\brequire\(\s*["']([^"']+)["']\s*\)/g,
      /\bimport\(\s*["']([^"']+)["']\s*\)/g,
    ];
    for (const re of patterns) {
      re.lastIndex = 0;
      let m: RegExpExecArray | null = null;
      while ((m = re.exec(text))) {
        push(m[1]);
      }
    }
  }

  if (language === "python" || language === "generic") {
    const fromRe = /^\s*from\s+([.\w]+)\s+import\s+/gm;
    const importRe = /^\s*import\s+(.+)$/gm;
    let m: RegExpExecArray | null = null;
    while ((m = fromRe.exec(text))) {
      push(m[1]);
    }
    while ((m = importRe.exec(text))) {
      const parts = String(m[1] ?? "")
        .split(",")
        .map((x) => x.trim().split(/\s+as\s+/i)[0]?.trim())
        .filter(Boolean);
      for (const p of parts) {
        push(p);
      }
    }
  }

  return Array.from(new Set(specs)).slice(0, 120);
}

function extractImportSpecifiersFromTreeText(nodeText: string, language: string) {
  const fromLang = extractImportSpecifiersByRegex(nodeText, language);
  if (fromLang.length > 0) {
    return fromLang;
  }
  return extractImportSpecifiersByRegex(nodeText, "generic");
}

function collectImportSpecifiersFromTree(rootNode: any, text: string, language: string) {
  const specs: string[] = [];
  const stack: any[] = [rootNode];

  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    const type = typeof node.type === "string" ? node.type : "";
    if (type.includes("import") || type === "export_statement") {
      const start = typeof node.startIndex === "number" ? node.startIndex : -1;
      const end = typeof node.endIndex === "number" ? node.endIndex : -1;
      if (start >= 0 && end > start && end <= text.length) {
        const seg = text.slice(start, end);
        specs.push(...extractImportSpecifiersFromTreeText(seg, language));
      }
    }

    if (Array.isArray(node.namedChildren)) {
      for (let i = node.namedChildren.length - 1; i >= 0; i--) {
        const child = node.namedChildren[i];
        if (child) {
          stack.push(child);
        }
      }
      continue;
    }

    if (typeof node.namedChildCount === "number" && typeof node.namedChild === "function") {
      for (let i = node.namedChildCount - 1; i >= 0; i--) {
        const child = node.namedChild(i);
        if (child) {
          stack.push(child);
        }
      }
    }
  }

  return Array.from(new Set(specs)).slice(0, 120);
}

async function extractImportSpecifiersWithTreeSitter(text: string, language: string) {
  const ParserCtor = await getTreeSitterParserCtor();
  if (!ParserCtor) {
    return { specs: [] as string[], used: false, available: false };
  }

  const languageObj = await getTreeSitterLanguage(language);
  if (!languageObj) {
    return { specs: [] as string[], used: false, available: true };
  }

  try {
    const parser = new ParserCtor();
    if (typeof parser?.setLanguage !== "function" || typeof parser?.parse !== "function") {
      return { specs: [] as string[], used: false, available: true };
    }
    parser.setLanguage(languageObj);
    const tree = parser.parse(text);
    const root = tree?.rootNode;
    if (!root) {
      return { specs: [] as string[], used: true, available: true };
    }
    const specs = collectImportSpecifiersFromTree(root, text, language);
    return { specs, used: true, available: true };
  } catch {
    return { specs: [] as string[], used: false, available: true };
  }
}

function normalizeStructuralCandidatePath(value: string) {
  const cleaned = normalizeRelPath(value).replace(/^\/+/, "").replace(/^\.\//, "").trim();
  if (!cleaned) {
    return "";
  }
  const normalized = path.posix.normalize(cleaned);
  if (!normalized || normalized === "." || normalized === ".." || normalized.startsWith("../")) {
    return "";
  }
  return normalized;
}

async function resolveStructuralImportTarget(params: {
  workspaceDir: string;
  fromPath: string;
  language: string;
  specifier: string;
  existsCache: Map<string, boolean>;
}) {
  const spec = params.specifier.trim();
  if (!spec) {
    return "";
  }

  const ext = path.posix.extname(spec).toLowerCase();
  const extAliases: Record<string, string[]> = {
    ".js": ["", ".ts", ".tsx", ".js", ".mjs", ".cjs"],
    ".mjs": ["", ".mts", ".mjs", ".ts", ".js"],
    ".cjs": ["", ".cts", ".cjs", ".ts", ".js"],
    ".jsx": ["", ".tsx", ".jsx", ".js", ".ts"],
    ".ts": ["", ".ts", ".tsx", ".js"],
    ".tsx": ["", ".tsx", ".ts", ".jsx", ".js"],
  };
  const candidateExts = ext ? extAliases[ext] ?? [""] : Array.from(STRUCTURAL_CODE_EXTS.values());

  const hasRel = async (rel: string) => {
    const p = normalizeStructuralCandidatePath(rel);
    if (!p || !isStructuralPathTrackable(p)) {
      return false;
    }
    if (params.existsCache.has(p)) {
      return Boolean(params.existsCache.get(p));
    }
    const ok = await fileExists(params.workspaceDir, p);
    params.existsCache.set(p, ok);
    return ok;
  };

  const tryResolvePath = async (rawPath: string) => {
    const base = normalizeStructuralCandidatePath(rawPath);
    if (!base) {
      return "";
    }
    if (await hasRel(base)) {
      return base;
    }

    const baseExt = path.posix.extname(base).toLowerCase();
    const baseNoExt = baseExt ? base.slice(0, Math.max(0, base.length - baseExt.length)) : base;
    const baseCandidates = baseExt
      ? Array.from(new Set([base, ...candidateExts.map((ex) => (ex ? `${baseNoExt}${ex}` : baseNoExt))]))
      : Array.from(new Set([base, ...candidateExts.map((ex) => (ex ? `${base}${ex}` : base))]));

    for (const cand of baseCandidates) {
      if (await hasRel(cand)) {
        return cand;
      }
    }

    for (const ex of candidateExts) {
      if (await hasRel(path.posix.join(baseNoExt, `index${ex || ""}`))) {
        return path.posix.join(baseNoExt, `index${ex || ""}`);
      }
      if (await hasRel(path.posix.join(baseNoExt, "__init__.py"))) {
        return path.posix.join(baseNoExt, "__init__.py");
      }
    }
    return "";
  };

  if (spec.startsWith("@/")) {
    return await tryResolvePath(spec.slice(2));
  }

  if (spec.startsWith("~/")) {
    return await tryResolvePath(spec.slice(2));
  }

  if (spec.startsWith("brain/")) {
    return await tryResolvePath(spec);
  }

  if (spec.startsWith(".") || spec.startsWith("/")) {
    const fromDir = path.posix.dirname(params.fromPath);
    const raw = spec.startsWith("/") ? spec.slice(1) : path.posix.join(fromDir, spec);
    return await tryResolvePath(raw);
  }

  if (params.language === "python" && /^[.\w]+$/.test(spec)) {
    const relDots = /^(\.+)(.*)$/.exec(spec);
    if (relDots) {
      const level = relDots[1]?.length ?? 1;
      const rest = (relDots[2] ?? "").replace(/\./g, "/").trim();
      let baseDir = path.posix.dirname(params.fromPath);
      for (let i = 1; i < Math.max(1, level); i++) {
        baseDir = path.posix.dirname(baseDir);
      }
      return await tryResolvePath(rest ? path.posix.join(baseDir, rest) : baseDir);
    }
    return await tryResolvePath(spec.replace(/\./g, "/"));
  }

  return "";
}

async function extractStructuralLinksFromFile(params: {
  workspaceDir: string;
  fromPath: string;
  useTreeSitter: boolean;
  existsCache: Map<string, boolean>;
}) {
  const fromPath = normalizeRelPath(params.fromPath);
  if (!isStructuralPathTrackable(fromPath)) {
    return {
      fromPath,
      language: "generic",
      links: [] as StructuralLink[],
      treeSitterUsed: false,
      treeSitterAvailable: false,
    };
  }

  let text = "";
  try {
    text = await fs.readFile(toAbsPath(params.workspaceDir, fromPath), "utf8");
  } catch {
    return {
      fromPath,
      language: structuralLanguageFromPath(fromPath),
      links: [] as StructuralLink[],
      treeSitterUsed: false,
      treeSitterAvailable: false,
    };
  }

  if (text.length > 350_000) {
    return {
      fromPath,
      language: structuralLanguageFromPath(fromPath),
      links: [] as StructuralLink[],
      treeSitterUsed: false,
      treeSitterAvailable: false,
    };
  }

  const language = structuralLanguageFromPath(fromPath);
  let treeSitterUsed = false;
  let treeSitterAvailable = false;
  let specs: string[] = [];

  if (params.useTreeSitter && (language === "typescript" || language === "javascript" || language === "python")) {
    const parsed = await extractImportSpecifiersWithTreeSitter(text, language);
    specs = parsed.specs;
    treeSitterUsed = parsed.used;
    treeSitterAvailable = parsed.available;
  }

  if (specs.length === 0) {
    specs = extractImportSpecifiersByRegex(text, language);
  }

  const links: StructuralLink[] = [];
  for (const spec of specs.slice(0, 120)) {
    const target = await resolveStructuralImportTarget({
      workspaceDir: params.workspaceDir,
      fromPath,
      language,
      specifier: spec,
      existsCache: params.existsCache,
    });
    if (!target || target === fromPath || !isStructuralPathTrackable(target)) {
      continue;
    }
    links.push({
      to: target,
      kind: "import",
      weight: 0.72,
    });
  }

  return {
    fromPath,
    language,
    links: links.slice(0, 80),
    treeSitterUsed,
    treeSitterAvailable,
  };
}

function reinforceStructuralDirectional(params: {
  state: StructuralStateV1;
  from: string;
  to: string;
  kind: StructuralEdgeKind;
  edgeWeight: number;
  nowIso: string;
  nowMs: number;
  shortHalfLifeMs: number;
  longHalfLifeMs: number;
  blendLongWeight: number;
}) {
  const from = normalizeRelPath(params.from);
  const to = normalizeRelPath(params.to);
  if (!from || !to || from === to) {
    return;
  }

  const edges = params.state.edgesByFrom[from] ?? {};
  const edge = edges[to] ?? { kind: params.kind, weight: 0, shortWeight: 0, longWeight: 0, count: 0, lastSeenAt: params.nowIso };
  const decayed = structuralDecayedEdgeWeights({
    edge,
    nowMs: params.nowMs,
    shortHalfLifeMs: params.shortHalfLifeMs,
    longHalfLifeMs: params.longHalfLifeMs,
    blendLongWeight: params.blendLongWeight,
  });
  const currentShortWeight = decayed.shortDecayed;
  const currentLongWeight = decayed.longDecayed;
  const learnRate = clampNumber(0.08 + clampNumber(params.edgeWeight, 0, 1, 0.6) * 0.2, 0.04, 0.65, 0.12);
  const shortLearnRate = learnRate;
  const longLearnRate = clampNumber(learnRate * 0.22, 0.01, 0.25, 0.03);
  const nextShortWeight = clampNumber(
    currentShortWeight + (1 - currentShortWeight) * shortLearnRate,
    0,
    1,
    currentShortWeight,
  );
  const nextLongWeight = clampNumber(currentLongWeight + (1 - currentLongWeight) * longLearnRate, 0, 1, currentLongWeight);
  const blendLongWeight = clampNumber(params.blendLongWeight, 0.4, 0.95, DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT);
  const nextWeight = clampNumber(
    nextLongWeight * blendLongWeight + nextShortWeight * (1 - blendLongWeight),
    0,
    1,
    currentLongWeight,
  );

  edges[to] = {
    kind: params.kind,
    weight: Number(nextWeight.toFixed(5)),
    shortWeight: Number(nextShortWeight.toFixed(5)),
    longWeight: Number(nextLongWeight.toFixed(5)),
    count: clampInt((edge.count ?? 0) + 1, 0, 1_000_000_000, 0),
    lastSeenAt: params.nowIso,
  };
  params.state.edgesByFrom[from] = edges;
}

function pruneStructuralState(
  state: StructuralStateV1,
  nowMs: number,
  nodeHalfLifeMs: number,
  shortHalfLifeMs: number,
  longHalfLifeMs: number,
  blendLongWeight: number,
  nodeMax: number,
) {
  for (const [from, targets] of Object.entries(state.edgesByFrom)) {
    const keptEntries = Object.entries(targets ?? {})
      .map(([to, edge]) => {
        const weights = structuralDecayedEdgeWeights({
          edge,
          nowMs,
          shortHalfLifeMs,
          longHalfLifeMs,
          blendLongWeight,
        });
        return {
          to,
          edge,
          decayed: weights.effective,
          shortDecayed: weights.shortDecayed,
          longDecayed: weights.longDecayed,
        };
      })
      .filter((x) => x.decayed >= 0.025)
      .sort((a, b) => {
        if (b.decayed !== a.decayed) {
          return b.decayed - a.decayed;
        }
        return a.to.localeCompare(b.to);
      })
      .slice(0, 90)
      .map((x) => [
        x.to,
        {
          kind: x.edge?.kind === "symbol" || x.edge?.kind === "call" ? x.edge.kind : "import",
          weight: Number(clampNumber(x.decayed, 0, 1, 0).toFixed(5)),
          shortWeight: Number(clampNumber(x.shortDecayed, 0, 1, 0).toFixed(5)),
          longWeight: Number(clampNumber(x.longDecayed, 0, 1, 0).toFixed(5)),
          count: clampInt(x.edge?.count, 0, 1_000_000_000, 0),
          lastSeenAt: typeof x.edge?.lastSeenAt === "string" && x.edge.lastSeenAt.trim() ? x.edge.lastSeenAt : nowIso(),
        },
      ] as const);

    if (keptEntries.length === 0) {
      delete state.edgesByFrom[from];
      continue;
    }
    state.edgesByFrom[from] = Object.fromEntries(keptEntries);
  }

  const nodeEntries = Object.entries(state.nodes)
    .map(([p, node]) => {
      const decayedHits = decayedHebbianValue(node?.hits ?? 0, node?.lastSeenAt ?? nowIso(), nowMs, nodeHalfLifeMs);
      return {
        path: p,
        node: {
          hits: Number(Math.max(0, decayedHits).toFixed(5)),
          lastSeenAt: typeof node?.lastSeenAt === "string" && node.lastSeenAt.trim() ? node.lastSeenAt : nowIso(),
          lang: typeof node?.lang === "string" && node.lang.trim() ? node.lang : undefined,
        },
      };
    })
    .filter((x) => x.node.hits >= 0.05)
    .sort((a, b) => {
      if (b.node.hits !== a.node.hits) {
        return b.node.hits - a.node.hits;
      }
      return a.path.localeCompare(b.path);
    })
    .slice(0, Math.max(400, nodeMax));

  const keepNodeSet = new Set(nodeEntries.map((x) => x.path));
  state.nodes = Object.fromEntries(nodeEntries.map((x) => [x.path, x.node]));

  for (const from of Object.keys(state.edgesByFrom)) {
    if (!keepNodeSet.has(from)) {
      delete state.edgesByFrom[from];
      continue;
    }
    const targets = state.edgesByFrom[from] ?? {};
    for (const to of Object.keys(targets)) {
      if (!keepNodeSet.has(to)) {
        delete targets[to];
      }
    }
    if (Object.keys(targets).length === 0) {
      delete state.edgesByFrom[from];
    } else {
      state.edgesByFrom[from] = targets;
    }
  }
}

async function updateStructuralGraphFromAccesses(params: {
  workspaceDir: string;
  rawCfg: BrainAutoRecallConfig;
  accesses: Array<{ path: string; atMs: number; source: string }>;
  logger?: { debug?: (msg: string) => void };
}): Promise<StructuralUpdateSummary> {
  const enabled =
    typeof params.rawCfg.structuralEnabled === "boolean" ? params.rawCfg.structuralEnabled : DEFAULT_STRUCTURAL_ENABLED;
  const summary: StructuralUpdateSummary = {
    enabled,
    accessCount: params.accesses.length,
    uniquePaths: 0,
    parsedFiles: 0,
    edgesReinforced: 0,
    nodeCount: 0,
    edgeCount: 0,
    treeSitterUsed: false,
    treeSitterAvailable: false,
  };
  const sqliteStateAuthority = resolveSqliteStateAuthorityMode(params.rawCfg);
  const sqliteStateMirrorJsonWrites = resolveSqliteStateMirrorJsonWrites(params.rawCfg);
  const sqliteStateReadFallbackToJson = resolveSqliteStateReadFallbackToJson(params.rawCfg);
  const sqliteStateWriteFallbackToJsonOnError = resolveSqliteStateWriteFallbackToJsonOnError(params.rawCfg);
  if (!enabled || params.accesses.length === 0) {
    return summary;
  }

  const updateMaxFiles = clampInt(
    params.rawCfg.structuralUpdateMaxFiles,
    4,
    120,
    DEFAULT_STRUCTURAL_UPDATE_MAX_FILES,
  );
  const nodeMax = clampInt(params.rawCfg.structuralNodeMax, 300, 60_000, DEFAULT_STRUCTURAL_NODE_MAX);
  const nodeHalfLifeDays = clampInt(
    params.rawCfg.structuralDecayHalfLifeDays,
    1,
    365,
    DEFAULT_STRUCTURAL_DECAY_HALFLIFE_DAYS,
  );
  const nodeHalfLifeMs = nodeHalfLifeDays * 24 * 60 * 60 * 1000;
  const shortHalfLifeDays = clampInt(
    params.rawCfg.structuralShortDecayHalfLifeDays,
    1,
    180,
    DEFAULT_STRUCTURAL_SHORT_DECAY_HALFLIFE_DAYS,
  );
  const longHalfLifeDaysRaw = clampInt(
    params.rawCfg.structuralLongDecayHalfLifeDays,
    7,
    720,
    DEFAULT_STRUCTURAL_LONG_DECAY_HALFLIFE_DAYS,
  );
  const longHalfLifeDays = Math.max(shortHalfLifeDays + 1, longHalfLifeDaysRaw);
  const shortHalfLifeMs = shortHalfLifeDays * 24 * 60 * 60 * 1000;
  const longHalfLifeMs = longHalfLifeDays * 24 * 60 * 60 * 1000;
  const blendLongWeight = clampNumber(
    params.rawCfg.structuralDecayBlendLongWeight,
    0.4,
    0.95,
    DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT,
  );
  const useTreeSitter =
    typeof params.rawCfg.structuralUseTreeSitter === "boolean"
      ? params.rawCfg.structuralUseTreeSitter
      : DEFAULT_STRUCTURAL_USE_TREE_SITTER;

  const ordered = params.accesses
    .filter((x) => x && typeof x.path === "string" && x.path.trim())
    .sort((a, b) => {
      if (a.atMs !== b.atMs) {
        return a.atMs - b.atMs;
      }
      return a.path.localeCompare(b.path);
    })
    .map((x) => normalizeRelPath(x.path).trim())
    .filter((p) => isStructuralPathTrackable(p));

  const compacted: string[] = [];
  for (const p of ordered) {
    if (compacted.length > 0 && compacted[compacted.length - 1] === p) {
      continue;
    }
    compacted.push(p);
  }
  summary.uniquePaths = new Set(compacted).size;

  const parseTargets = compacted.slice(Math.max(0, compacted.length - updateMaxFiles));
  const existsCache = new Map<string, boolean>();
  const extractedRows: Array<{
    fromPath: string;
    language: string;
    links: StructuralLink[];
  }> = [];

  for (const fromPath of parseTargets) {
    try {
      const extracted = await extractStructuralLinksFromFile({
        workspaceDir: params.workspaceDir,
        fromPath,
        useTreeSitter,
        existsCache,
      });
      summary.treeSitterAvailable = summary.treeSitterAvailable || extracted.treeSitterAvailable;
      summary.treeSitterUsed = summary.treeSitterUsed || extracted.treeSitterUsed;
      summary.parsedFiles += 1;
      extractedRows.push({
        fromPath: extracted.fromPath,
        language: extracted.language,
        links: extracted.links,
      });
    } catch (err) {
      params.logger?.debug?.(`[brain-autorecall] structural parse failed for ${fromPath}: ${String(err)}`);
    }
  }

  try {
    return await withBrainStateLock(params.workspaceDir, async () => {
      const now = nowIso();
      const nowMs = Date.now();
      const state = await loadStructuralState(params.workspaceDir, {
        authorityMode: sqliteStateAuthority,
        readFallbackToJson: sqliteStateReadFallbackToJson,
        logger: params.logger,
      });

      if (extractedRows.length === 0) {
        if (sqliteStateAuthority === "sqlite") {
          const sqliteShadowLoad = await loadStructuralStateFromSqliteShadow(params.workspaceDir);
          const sqliteShadowState = !sqliteShadowLoad.partial ? sqliteShadowLoad.state : null;
          if (isStructuralStateEmpty(sqliteShadowState) && !isStructuralStateEmpty(state)) {
            await writeStructuralState(params.workspaceDir, state, {
              authorityMode: sqliteStateAuthority,
              mirrorJsonWrites: sqliteStateMirrorJsonWrites,
              writeFallbackToJsonOnError: sqliteStateWriteFallbackToJsonOnError,
              logger: params.logger,
            });
          }
        }
        summary.nodeCount = Object.keys(state.nodes).length;
        summary.edgeCount = countStructuralEdges(state);
        return summary;
      }

      for (const row of extractedRows) {
        const sourceNode = state.nodes[row.fromPath] ?? { hits: 0, lastSeenAt: now, lang: row.language };
        const sourceHits = decayedHebbianValue(sourceNode.hits, sourceNode.lastSeenAt, nowMs, nodeHalfLifeMs);
        state.nodes[row.fromPath] = {
          hits: Number((sourceHits + 1).toFixed(5)),
          lastSeenAt: now,
          lang: row.language || sourceNode.lang,
        };

        for (const link of row.links) {
          if (!link?.to || !isStructuralPathTrackable(link.to)) {
            continue;
          }
          const targetNode = state.nodes[link.to] ?? { hits: 0, lastSeenAt: now };
          const targetHits = decayedHebbianValue(targetNode.hits, targetNode.lastSeenAt, nowMs, nodeHalfLifeMs);
          state.nodes[link.to] = {
            hits: Number((targetHits + 0.25).toFixed(5)),
            lastSeenAt: now,
            lang: targetNode.lang,
          };

          reinforceStructuralDirectional({
            state,
            from: row.fromPath,
            to: link.to,
            kind: link.kind,
            edgeWeight: link.weight,
            nowIso: now,
            nowMs,
            shortHalfLifeMs,
            longHalfLifeMs,
            blendLongWeight,
          });
          summary.edgesReinforced += 1;
        }
      }

      pruneStructuralState(state, nowMs, nodeHalfLifeMs, shortHalfLifeMs, longHalfLifeMs, blendLongWeight, nodeMax);
      await writeStructuralState(params.workspaceDir, state, {
        authorityMode: sqliteStateAuthority,
        mirrorJsonWrites: sqliteStateMirrorJsonWrites,
        writeFallbackToJsonOnError: sqliteStateWriteFallbackToJsonOnError,
        logger: params.logger,
      });

      summary.nodeCount = Object.keys(state.nodes).length;
      summary.edgeCount = countStructuralEdges(state);
      return summary;
    });
  } catch (err) {
    params.logger?.debug?.(`[brain-autorecall] structural update failed: ${String(err)}`);
    return summary;
  }
}

function defaultStructuralRecallDiagnostics(zeroReason: string): StructuralRecallDiagnostics {
  return {
    seedCount: 0,
    candidateCount: 0,
    outgoingHopCount: 0,
    incomingHopCount: 0,
    droppedAsSeedCount: 0,
    droppedZeroScoreCount: 0,
    hubTopKRatio: 0,
    hubTop3Hits: 0,
    hubPenaltyAppliedAvg: 0,
    hubDominanceThreshold: DEFAULT_STRUCTURAL_HUB_DOMINANCE_DEGREE_THRESHOLD,
    hubDegreeMedian: 1,
    hubGamma: DEFAULT_STRUCTURAL_HUB_GAMMA,
    hubPenaltyMin: DEFAULT_STRUCTURAL_HUB_PENALTY_MIN,
    zeroReason,
  };
}

function countUniqueTrackableStructuralPaths(results: SearchResult[]) {
  const uniq = new Set<string>();
  for (const r of results) {
    const p = normalizeRelPath(r?.path).trim();
    if (!p || !isStructuralPathTrackable(p)) {
      continue;
    }
    uniq.add(p);
  }
  return uniq.size;
}

function structuralExpand(params: {
  seeds: SearchResult[];
  state: StructuralStateV1;
  hops: number;
  maxNodes: number;
  halfLifeDays: number;
  shortHalfLifeDays?: number;
  longHalfLifeDays?: number;
  blendLongWeight?: number;
  hubGamma?: number;
  hubPenaltyMin?: number;
  hubDominanceDegreeThreshold?: number;
  explicitPathSet?: Set<string>;
}): StructuralExpandResult {
  const hops = clampInt(params.hops, 0, 6, DEFAULT_STRUCTURAL_HOPS);
  const maxNodes = clampInt(params.maxNodes, 1, 500, DEFAULT_STRUCTURAL_MAX_NODES);
  if (hops <= 0 || maxNodes <= 0 || !params.state || !params.state.edgesByFrom) {
    return {
      results: [] as SearchResult[],
      diagnostics: defaultStructuralRecallDiagnostics("disabled_or_invalid"),
    } as StructuralExpandResult;
  }

  const baselineHalfLifeDays = clampInt(params.halfLifeDays, 1, 365, DEFAULT_STRUCTURAL_DECAY_HALFLIFE_DAYS);
  const shortHalfLifeDays = clampInt(
    params.shortHalfLifeDays,
    1,
    180,
    Math.min(DEFAULT_STRUCTURAL_SHORT_DECAY_HALFLIFE_DAYS, baselineHalfLifeDays),
  );
  const longHalfLifeDaysRaw = clampInt(
    params.longHalfLifeDays,
    7,
    720,
    Math.max(DEFAULT_STRUCTURAL_LONG_DECAY_HALFLIFE_DAYS, baselineHalfLifeDays),
  );
  const longHalfLifeDays = Math.max(shortHalfLifeDays + 1, longHalfLifeDaysRaw);
  const shortHalfLifeMs = shortHalfLifeDays * 24 * 60 * 60 * 1000;
  const longHalfLifeMs = longHalfLifeDays * 24 * 60 * 60 * 1000;
  const blendLongWeight = clampNumber(params.blendLongWeight, 0.4, 0.95, DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT);
  const hubGamma = clampNumber(params.hubGamma, 0.2, 1.2, DEFAULT_STRUCTURAL_HUB_GAMMA);
  const hubPenaltyMin = clampNumber(params.hubPenaltyMin, 0.05, 0.95, DEFAULT_STRUCTURAL_HUB_PENALTY_MIN);
  const hubDominanceDegreeThreshold = clampInt(
    params.hubDominanceDegreeThreshold,
    3,
    200,
    DEFAULT_STRUCTURAL_HUB_DOMINANCE_DEGREE_THRESHOLD,
  );
  const nowMs = Date.now();
  const diagnostics = defaultStructuralRecallDiagnostics("ok");
  diagnostics.hubDominanceThreshold = hubDominanceDegreeThreshold;
  diagnostics.hubGamma = Number(hubGamma.toFixed(3));
  diagnostics.hubPenaltyMin = Number(hubPenaltyMin.toFixed(3));

  const explicitPathSet = params.explicitPathSet ?? new Set<string>();

  const incomingByTo: Record<string, Record<string, StructuralEdgeEntry>> = {};
  const inDegreeByPath = new Map<string, number>();
  const outDegreeByPath = new Map<string, number>();
  for (const [from, targets] of Object.entries(params.state.edgesByFrom ?? {})) {
    if (!isStructuralPathTrackable(from)) {
      continue;
    }
    let outDegree = 0;
    for (const [to, edge] of Object.entries(targets ?? {})) {
      if (!to || !isStructuralPathTrackable(to)) {
        continue;
      }
      outDegree += 1;
      const bucket = incomingByTo[to] ?? {};
      const prev = bucket[from];
      const prevWeight = clampNumber(prev?.weight, 0, 1, 0);
      const nextWeight = clampNumber(edge?.weight, 0, 1, 0);
      if (!prev || nextWeight >= prevWeight) {
        bucket[from] = edge;
      }
      incomingByTo[to] = bucket;
      inDegreeByPath.set(to, (inDegreeByPath.get(to) ?? 0) + 1);
    }
    outDegreeByPath.set(from, outDegree);
  }

  const getTotalDegree = (relPath: string) => (outDegreeByPath.get(relPath) ?? 0) + (inDegreeByPath.get(relPath) ?? 0);
  const degreeSamples = new Set<string>([
    ...Object.keys(params.state.nodes ?? {}),
    ...Array.from(outDegreeByPath.keys()),
    ...Array.from(inDegreeByPath.keys()),
  ]);
  const degreeMedian = Math.max(
    1,
    medianOfNumbers(
      Array.from(degreeSamples)
        .map((p) => getTotalDegree(p))
        .filter((x) => x > 0),
    ),
  );
  diagnostics.hubDegreeMedian = Number(degreeMedian.toFixed(3));

  const seedPaths = new Set<string>();
  const seedWeights = new Map<string, number>();
  for (const seed of params.seeds) {
    const p = normalizeRelPath(seed?.path).trim();
    if (!p || !isStructuralPathTrackable(p)) {
      continue;
    }
    const degree = getTotalDegree(p);
    const explicitSeed = explicitPathSet.has(p);
    const seedHubPenalty = explicitSeed
      ? 1
      : structuralHubPenaltyForDegree({
          degree,
          degreeMedian,
          gamma: hubGamma,
          minPenalty: hubPenaltyMin,
        });
    const w = clampNumber(clampNumber(seed?.score, 0.2, 1, 0.6) * seedHubPenalty, 0.1, 1, 0.6);
    seedPaths.add(p);
    const prev = seedWeights.get(p) ?? 0;
    if (w > prev) {
      seedWeights.set(p, w);
    }
  }
  diagnostics.seedCount = seedWeights.size;
  if (seedWeights.size === 0) {
    diagnostics.zeroReason = "no_trackable_seeds";
    return { results: [] as SearchResult[], diagnostics };
  }

  // Allow leaf->root traversal: files mentioning a leaf are useful structural parents.
  const reverseTraversalFactor = 0.78;
  const reverseRecallFactor = 0.72;

  const candidateLimit = Math.max(maxNodes * 6, 40);
  const candidateWeights = new Map<string, number>(seedWeights);
  let frontier = Array.from(seedWeights.entries()).map(([path, weight]) => ({ path, weight }));

  for (let hop = 0; hop < hops; hop++) {
    if (candidateWeights.size >= candidateLimit) {
      break;
    }

    const nextCandidates = new Map<string, number>();
    for (const cur of frontier) {
      const outgoing = params.state.edgesByFrom[cur.path] ?? {};
      const incoming = incomingByTo[cur.path] ?? {};
      const degree = getTotalDegree(cur.path);
      if (degree <= 0) {
        continue;
      }
      const fanPenalty = structuralHubPenaltyForDegree({
        degree,
        degreeMedian,
        gamma: hubGamma,
        minPenalty: hubPenaltyMin,
      });
      for (const [to, edge] of Object.entries(outgoing)) {
        if (!to || !isStructuralPathTrackable(to) || candidateWeights.has(to)) {
          continue;
        }
        const edgeWeight = structuralDecayedEdgeWeights({
          edge,
          nowMs,
          shortHalfLifeMs,
          longHalfLifeMs,
          blendLongWeight,
        }).effective;
        if (edgeWeight <= 0.02) {
          continue;
        }
        diagnostics.outgoingHopCount += 1;
        const targetPenalty = explicitPathSet.has(to)
          ? 1
          : structuralHubPenaltyForDegree({
              degree: getTotalDegree(to),
              degreeMedian,
              gamma: hubGamma,
              minPenalty: hubPenaltyMin,
            });
        const proposed = cur.weight * edgeWeight * fanPenalty * targetPenalty;
        const prev = nextCandidates.get(to) ?? 0;
        if (proposed > prev) {
          nextCandidates.set(to, proposed);
        }
      }
      for (const [parent, edge] of Object.entries(incoming)) {
        if (!parent || !isStructuralPathTrackable(parent) || candidateWeights.has(parent)) {
          continue;
        }
        const edgeWeight = structuralDecayedEdgeWeights({
          edge,
          nowMs,
          shortHalfLifeMs,
          longHalfLifeMs,
          blendLongWeight,
        }).effective;
        if (edgeWeight <= 0.02) {
          continue;
        }
        diagnostics.incomingHopCount += 1;
        const targetPenalty = explicitPathSet.has(parent)
          ? 1
          : structuralHubPenaltyForDegree({
              degree: getTotalDegree(parent),
              degreeMedian,
              gamma: hubGamma,
              minPenalty: hubPenaltyMin,
            });
        const proposed = cur.weight * edgeWeight * fanPenalty * targetPenalty * reverseTraversalFactor;
        const prev = nextCandidates.get(parent) ?? 0;
        if (proposed > prev) {
          nextCandidates.set(parent, proposed);
        }
      }
    }

    const remaining = candidateLimit - candidateWeights.size;
    if (remaining <= 0) {
      break;
    }
    frontier = Array.from(nextCandidates.entries())
      .sort((a, b) => {
        if (b[1] !== a[1]) {
          return b[1] - a[1];
        }
        return a[0].localeCompare(b[0]);
      })
      .slice(0, remaining)
      .map(([path, weight]) => ({ path, weight }));
    if (frontier.length === 0) {
      break;
    }
    for (const n of frontier) {
      candidateWeights.set(n.path, n.weight);
    }
  }

  const candidatePaths = Array.from(candidateWeights.keys());
  diagnostics.candidateCount = candidatePaths.length;
  if (candidatePaths.length === 0) {
    diagnostics.zeroReason = "no_candidates";
    return { results: [] as SearchResult[], diagnostics };
  }
  const candidateSet = new Set(candidatePaths);

  const seedMass = new Map<string, number>();
  let seedTotal = 0;
  for (const [p, w] of seedWeights.entries()) {
    if (!candidateSet.has(p)) {
      continue;
    }
    seedMass.set(p, w);
    seedTotal += w;
  }
  if (seedTotal <= 0) {
    diagnostics.zeroReason = "seed_mass_zero";
    return { results: [] as SearchResult[], diagnostics };
  }
  for (const [p, w] of seedMass.entries()) {
    seedMass.set(p, w / seedTotal);
  }

  const getOutgoing = (from: string) => {
    const byTo = new Map<string, number>();

    const edges = params.state.edgesByFrom[from] ?? {};
    for (const [to, edge] of Object.entries(edges)) {
      if (!candidateSet.has(to) || !isStructuralPathTrackable(to)) {
        continue;
      }
      const w = structuralDecayedEdgeWeights({
        edge,
        nowMs,
        shortHalfLifeMs,
        longHalfLifeMs,
        blendLongWeight,
      }).effective;
      if (w <= 0.02) {
        continue;
      }
      const prev = byTo.get(to) ?? 0;
      if (w > prev) {
        byTo.set(to, w);
      }
    }

    const incoming = incomingByTo[from] ?? {};
    for (const [parent, edge] of Object.entries(incoming)) {
      if (!candidateSet.has(parent) || !isStructuralPathTrackable(parent)) {
        continue;
      }
      const base = structuralDecayedEdgeWeights({
        edge,
        nowMs,
        shortHalfLifeMs,
        longHalfLifeMs,
        blendLongWeight,
      }).effective;
      if (base <= 0.02) {
        continue;
      }
      const w = clampNumber(base * reverseRecallFactor, 0, 1, 0);
      if (w <= 0.015) {
        continue;
      }
      const prev = byTo.get(parent) ?? 0;
      if (w > prev) {
        byTo.set(parent, w);
      }
    }

    return Array.from(byTo.entries()).map(([to, weight]) => ({ to, weight }));
  };

  const damping = 0.85;
  const pprIters = Math.max(6, hops * 4);
  let rank = new Map<string, number>();
  for (const p of candidatePaths) {
    rank.set(p, seedMass.get(p) ?? 0);
  }

  for (let iter = 0; iter < pprIters; iter++) {
    const next = new Map<string, number>();
    for (const [seed, mass] of seedMass.entries()) {
      next.set(seed, (next.get(seed) ?? 0) + (1 - damping) * mass);
    }

    let danglingMass = 0;
    for (const from of candidatePaths) {
      const current = rank.get(from) ?? 0;
      if (current <= 0) {
        continue;
      }
      const outgoing = getOutgoing(from);
      if (outgoing.length === 0) {
        danglingMass += current;
        continue;
      }

      const fromPenalty = explicitPathSet.has(from)
        ? 1
        : structuralHubPenaltyForDegree({
            degree: getTotalDegree(from),
            degreeMedian,
            gamma: hubGamma,
            minPenalty: hubPenaltyMin,
          });
      const sum = outgoing.reduce((acc, e) => {
        const targetPenalty = explicitPathSet.has(e.to)
          ? 1
          : structuralHubPenaltyForDegree({
              degree: getTotalDegree(e.to),
              degreeMedian,
              gamma: hubGamma,
              minPenalty: hubPenaltyMin,
            });
        return acc + e.weight * fromPenalty * targetPenalty;
      }, 0);
      if (sum <= 0) {
        danglingMass += current;
        continue;
      }
      for (const e of outgoing) {
        const targetPenalty = explicitPathSet.has(e.to)
          ? 1
          : structuralHubPenaltyForDegree({
              degree: getTotalDegree(e.to),
              degreeMedian,
              gamma: hubGamma,
              minPenalty: hubPenaltyMin,
            });
        const contribution = damping * current * ((e.weight * fromPenalty * targetPenalty) / sum);
        next.set(e.to, (next.get(e.to) ?? 0) + contribution);
      }
    }

    if (danglingMass > 0) {
      for (const [seed, mass] of seedMass.entries()) {
        next.set(seed, (next.get(seed) ?? 0) + damping * danglingMass * mass);
      }
    }

    let total = 0;
    for (const p of candidatePaths) {
      total += Math.max(0, next.get(p) ?? 0);
    }
    if (total <= 0) {
      break;
    }
    rank = new Map(candidatePaths.map((p) => [p, Math.max(0, next.get(p) ?? 0) / total]));
  }

  const normalizeL2 = (map: Map<string, number>) => {
    let normSq = 0;
    for (const p of candidatePaths) {
      const v = Math.max(0, map.get(p) ?? 0);
      normSq += v * v;
    }
    const norm = Math.sqrt(normSq);
    if (norm <= 0) {
      return map;
    }
    for (const p of candidatePaths) {
      map.set(p, Math.max(0, map.get(p) ?? 0) / norm);
    }
    return map;
  };

  let auth = new Map<string, number>(candidatePaths.map((p) => [p, 1]));
  let hub = new Map<string, number>(candidatePaths.map((p) => [p, 1]));
  auth = normalizeL2(auth);
  hub = normalizeL2(hub);

  for (let iter = 0; iter < 3; iter++) {
    const nextAuth = new Map<string, number>(candidatePaths.map((p) => [p, 0]));
    const nextHub = new Map<string, number>(candidatePaths.map((p) => [p, 0]));

    for (const from of candidatePaths) {
      const fromHub = hub.get(from) ?? 0;
      if (fromHub <= 0) {
        continue;
      }
      const outgoing = getOutgoing(from);
      for (const e of outgoing) {
        nextAuth.set(e.to, (nextAuth.get(e.to) ?? 0) + fromHub * e.weight);
      }
    }

    for (const from of candidatePaths) {
      const outgoing = getOutgoing(from);
      let score = 0;
      for (const e of outgoing) {
        score += (nextAuth.get(e.to) ?? 0) * e.weight;
      }
      nextHub.set(from, score);
    }

    auth = normalizeL2(nextAuth);
    hub = normalizeL2(nextHub);
  }

  const out: SearchResult[] = [];
  const appliedPenaltyByPath = new Map<string, number>();
  const degreeByPath = new Map<string, number>();
  for (const p of candidatePaths) {
    if (seedPaths.has(p)) {
      diagnostics.droppedAsSeedCount += 1;
      continue;
    }
    const ppr = rank.get(p) ?? 0;
    const authority = auth.get(p) ?? 0;
    const degree = getTotalDegree(p);
    degreeByPath.set(p, degree);
    const hubPenalty = explicitPathSet.has(p)
      ? 1
      : structuralHubPenaltyForDegree({
          degree,
          degreeMedian,
          gamma: hubGamma,
          minPenalty: hubPenaltyMin,
        });
    appliedPenaltyByPath.set(p, hubPenalty);
    const combined = (0.72 * ppr + 0.28 * authority) * hubPenalty;
    if (combined <= 0) {
      diagnostics.droppedZeroScoreCount += 1;
      continue;
    }
    out.push({
      path: p,
      score: clampNumber(0.2 + combined * 0.76, 0.08, 0.95, 0.2),
      snippet: `Structural recall (ppr ${ppr.toFixed(3)}, auth ${authority.toFixed(3)}, hubPenalty ${hubPenalty.toFixed(3)})`,
      source: "graph:structure",
    });
  }

  const ranked = out
    .sort((a, b) => {
      const as = clampNumber(a.score, 0, 1, 0);
      const bs = clampNumber(b.score, 0, 1, 0);
      if (bs !== as) {
        return bs - as;
      }
      return a.path.localeCompare(b.path);
    })
      .slice(0, Math.max(1, maxNodes));

  if (ranked.length > 0) {
    const highDegreeTopKCount = ranked.filter((r) => (degreeByPath.get(r.path) ?? 0) >= hubDominanceDegreeThreshold).length;
    const highDegreeTop3Hits = ranked
      .slice(0, Math.min(3, ranked.length))
      .filter((r) => (degreeByPath.get(r.path) ?? 0) >= hubDominanceDegreeThreshold).length;
    const avgHubPenalty =
      ranked.reduce((acc, r) => acc + (appliedPenaltyByPath.get(r.path) ?? 1), 0) / Math.max(1, ranked.length);
    diagnostics.hubTopKRatio = Number((highDegreeTopKCount / Math.max(1, ranked.length)).toFixed(4));
    diagnostics.hubTop3Hits = highDegreeTop3Hits;
    diagnostics.hubPenaltyAppliedAvg = Number(avgHubPenalty.toFixed(4));
  }

  if (ranked.length <= 0) {
    diagnostics.zeroReason =
      diagnostics.candidateCount > 0 && diagnostics.droppedAsSeedCount >= diagnostics.candidateCount
        ? "all_candidates_are_seeds"
        : diagnostics.droppedZeroScoreCount > 0
          ? "scores_non_positive"
          : "ranked_empty";
  }

  return {
    results: ranked,
    diagnostics,
  } as StructuralExpandResult;
}

function selectStructuralSeedPathsFromQuery(params: {
  query: string;
  state: StructuralStateV1;
  maxSeeds: number;
  halfLifeDays: number;
  hubGamma: number;
  hubPenaltyMin: number;
}) {
  const maxSeeds = clampInt(params.maxSeeds, 1, 80, 10);
  const tokens = extractQueryTokens(params.query);
  if (tokens.length === 0) {
    return { seeds: [] as SearchResult[], explicitPaths: [] as string[] };
  }

  const nowMs = Date.now();
  const halfLifeMs = clampInt(params.halfLifeDays, 1, 365, DEFAULT_STRUCTURAL_DECAY_HALFLIFE_DAYS) * 24 * 60 * 60 * 1000;
  const hubGamma = clampNumber(params.hubGamma, 0.2, 1.2, DEFAULT_STRUCTURAL_HUB_GAMMA);
  const hubPenaltyMin = clampNumber(params.hubPenaltyMin, 0.05, 0.95, DEFAULT_STRUCTURAL_HUB_PENALTY_MIN);
  const incomingDegreeByPath = new Map<string, number>();
  const outDegreeByPath = new Map<string, number>();
  for (const [from, targets] of Object.entries(params.state.edgesByFrom ?? {})) {
    if (!isStructuralPathTrackable(from)) {
      continue;
    }
    let outDegree = 0;
    for (const to of Object.keys(targets ?? {})) {
      if (!to || !isStructuralPathTrackable(to)) {
        continue;
      }
      outDegree += 1;
      incomingDegreeByPath.set(to, (incomingDegreeByPath.get(to) ?? 0) + 1);
    }
    outDegreeByPath.set(from, outDegree);
  }

  const degreeSamples = new Set<string>([
    ...Object.keys(params.state.nodes ?? {}),
    ...Array.from(outDegreeByPath.keys()),
    ...Array.from(incomingDegreeByPath.keys()),
  ]);
  const degreeValues = Array.from(degreeSamples)
    .map((relPath) => {
      const outDegree = outDegreeByPath.get(relPath) ?? 0;
      const inDegree = incomingDegreeByPath.get(relPath) ?? 0;
      return outDegree + inDegree;
    })
    .filter((x) => x > 0);
  const degreeMedian = Math.max(1, medianOfNumbers(degreeValues));

  const explicitPaths = new Set<string>();

  const scored: Array<{
    path: string;
    score: number;
    matches: number;
    inDegree: number;
    outDegree: number;
    degree: number;
    explicitMatch: boolean;
    hubPenalty: number;
  }> = [];

  for (const [relPath, node] of Object.entries(params.state.nodes ?? {})) {
    if (!isStructuralPathTrackable(relPath)) {
      continue;
    }
    const pathLower = relPath.toLowerCase();
    let matches = 0;
    for (const t of tokens) {
      if (pathLower.includes(t.toLowerCase())) {
        matches += 1;
      }
    }
    if (matches <= 0) {
      continue;
    }
    const outDegree = Object.keys(params.state.edgesByFrom?.[relPath] ?? {}).length;
    const inDegree = incomingDegreeByPath.get(relPath) ?? 0;
    const degree = outDegree + inDegree;
    const explicitMatch = hasExplicitStructuralPathMatch(relPath, tokens);
    if (explicitMatch) {
      explicitPaths.add(relPath);
    }
    const hubPenalty = explicitMatch
      ? 1
      : structuralHubPenaltyForDegree({
          degree,
          degreeMedian,
          gamma: hubGamma,
          minPenalty: hubPenaltyMin,
        });
    const decayedHits = decayedHebbianValue(node?.hits ?? 0, node?.lastSeenAt ?? nowIso(), nowMs, halfLifeMs);
    const baseScore = clampNumber(0.32 + matches * 0.1 + Math.min(0.24, decayedHits * 0.05), 0.2, 0.97, 0.42);
    const score = clampNumber(baseScore * hubPenalty + (explicitMatch ? 0.05 : 0), 0.2, 0.97, 0.42);
    scored.push({ path: relPath, score, matches, inDegree, outDegree, degree, explicitMatch, hubPenalty });
  }

  const seeds = scored
    .sort((a, b) => {
      if (a.explicitMatch !== b.explicitMatch) {
        return a.explicitMatch ? -1 : 1;
      }
      if (b.matches !== a.matches) {
        return b.matches - a.matches;
      }
      if (b.score !== a.score) {
        return b.score - a.score;
      }
      return a.path.localeCompare(b.path);
    })
    .slice(0, maxSeeds)
    .map((x) => ({
      path: x.path,
      score: x.score,
      snippet: `Structural seed (matches ${x.matches}, degree ${x.degree}, hubPenalty ${x.hubPenalty.toFixed(3)})`,
      source: "graph:structure",
    }));

  return {
    seeds,
    explicitPaths: Array.from(explicitPaths),
  };
}

function extractQueryTokens(query: string) {
  const cleaned = sanitizePromptForCapture(query, 800);
  if (!cleaned || looksSensitiveForCapture(cleaned)) {
    return [] as string[];
  }
  const matches = cleaned.match(TOKEN_RE) ?? [];
  const out: string[] = [];
  for (const raw of matches) {
    const t = raw.trim();
    if (!t) {
      continue;
    }
    if (isProbablySecretToken(t)) {
      continue;
    }
    const lower = t.toLowerCase();
    if (lower.length < 3 || STOP_WORDS.has(lower)) {
      continue;
    }
    out.push(lower);
  }
  return Array.from(new Set(out)).slice(0, 40);
}

async function lexicalSearch(params: {
  query: string;
  workspaceDir: string;
  index: BrainIndexV1;
  maxCandidates?: number;
  maxReads?: number;
}) {
  const q = params.query.trim();
  if (!q) {
    return [] as SearchResult[];
  }
  const tokens = extractQueryTokens(q);
  if (tokens.length === 0) {
    return [] as SearchResult[];
  }
  const tokenHashes = tokens.map(hashToken);

  const counts = new Map<string, number>();
  for (const h of tokenHashes) {
    const paths = params.index.inverted?.[h];
    if (!Array.isArray(paths)) {
      continue;
    }
    for (const p of paths) {
      counts.set(p, (counts.get(p) ?? 0) + 1);
    }
  }

  const maxCandidates =
    typeof params.maxCandidates === "number" && params.maxCandidates > 0
      ? Math.trunc(params.maxCandidates)
      : DEFAULT_LEXICAL_MAX_CANDIDATES;
  const maxReads =
    typeof params.maxReads === "number" && params.maxReads > 0 ? Math.trunc(params.maxReads) : DEFAULT_LEXICAL_MAX_READS;

  const candidates = Array.from(counts.entries())
    .map(([p, c]) => {
      const f = params.index.files?.[p];
      const tier = f?.tier ?? pathTier(p);
      const depth = f?.depth ?? 0;
      return { p, c, tier, depth };
    })
    .sort((a, b) => {
      if (b.c !== a.c) {
        return b.c - a.c;
      }
      if (b.tier !== a.tier) {
        return b.tier - a.tier;
      }
      if (a.depth !== b.depth) {
        return a.depth - b.depth;
      }
      return a.p.localeCompare(b.p);
    })
    .slice(0, maxCandidates);

  const results: SearchResult[] = [];
  const needleLowers = tokens;

  let reads = 0;
  for (const cand of candidates) {
    const f = params.index.files?.[cand.p];
    const baseScore = Math.min(0.99, 0.65 + Math.min(0.28, cand.c * 0.07) + (cand.tier >= 3 ? 0.04 : 0));
    const out: SearchResult = {
      path: cand.p,
      score: baseScore,
      snippet: f?.summary,
      source: "lexical:index",
    };

    if (reads < maxReads) {
      reads++;
      let text = "";
      try {
        text = await fs.readFile(toAbsPath(params.workspaceDir, cand.p), "utf8");
      } catch {
        results.push(out);
        continue;
      }
      const hay = text.toLowerCase();
      let bestIdx = -1;
      for (const n of needleLowers) {
        const idx = hay.indexOf(n.toLowerCase());
        if (idx !== -1 && (bestIdx === -1 || idx < bestIdx)) {
          bestIdx = idx;
        }
      }
      if (bestIdx !== -1) {
        out.snippet = extractSnippet(text, bestIdx, 280);
        const startLine = lineNumberAt(text, bestIdx);
        out.startLine = startLine;
        out.endLine = startLine;
      }
    }

    results.push(out);
  }

  return results;
}

function wantsDeepRecall(prompt: string) {
  const p = prompt.toLowerCase();
  if (!p) {
    return false;
  }
  return /(\bexplain\b|\bwhy\b|\bhow\b|\bproof\b|\bderive\b|\bderivation\b|step\s*-?by\s*-?step|walk me through|deep dive|details|intuition|break down|teach)/i.test(
    p,
  );
}

function allowOutgoingEdge(type: string, needsDepth: boolean) {
  const t = (type ?? "").toLowerCase();
  if (t === "parent_of") {
    return needsDepth;
  }
  return true;
}

function allowInboundEdge(type: string, needsDepth: boolean) {
  const t = (type ?? "").toLowerCase();
  // Inbound traversal goes to `from`.
  // If the inbound edge is `child_of`, then `from` is a child (descending).
  if (t === "child_of") {
    return needsDepth;
  }
  return true;
}

function graphExpand(params: {
  seeds: SearchResult[];
  index: BrainIndexV1;
  backlinks: BacklinksV1;
  hops: number;
  maxNodes: number;
  needsDepth: boolean;
}) {
  const maxNodes = Math.max(0, Math.trunc(params.maxNodes));
  const hops = Math.max(0, Math.trunc(params.hops));
  if (maxNodes <= 0 || hops <= 0) {
    return [] as SearchResult[];
  }

  const index = params.index;
  const backlinks = params.backlinks;

  const seedPaths = new Set(params.seeds.map((s) => (typeof s?.path === "string" ? s.path : "")).filter(Boolean));
  const selected = new Map<string, number>();
  let frontier: Array<{ id: string; weight: number }> = [];

  for (const s of params.seeds) {
    const p = typeof s?.path === "string" ? s.path : "";
    if (!p) {
      continue;
    }
    const id = index.byPath?.[p];
    if (!id) {
      continue;
    }
    const w = typeof s.score === "number" && Number.isFinite(s.score) ? Math.max(0.35, Math.min(1.0, s.score)) : 0.6;
    const prev = selected.get(id) ?? 0;
    if (w > prev) {
      selected.set(id, w);
      frontier.push({ id, weight: w });
    }
  }

  // Deterministic initial frontier.
  frontier.sort((a, b) => {
    if (b.weight !== a.weight) {
      return b.weight - a.weight;
    }
    return a.id.localeCompare(b.id);
  });

  for (let hop = 0; hop < hops; hop++) {
    if (selected.size >= maxNodes) {
      break;
    }
    const candidates = new Map<string, number>();

    for (const cur of frontier) {
      const outEdges = index.edgesByFrom?.[cur.id] ?? [];
      for (const e of outEdges) {
        if (!e?.to || !allowOutgoingEdge(e.type, params.needsDepth)) {
          continue;
        }
        if (!index.byId?.[e.to]) {
          continue;
        }
        const tier = index.files?.[index.byId[e.to]]?.tier ?? 0;
        const tierBoost = tier >= 3 ? 1.12 : tier === 2 ? 1.0 : 0.9;
        const w = cur.weight * 0.88 * e.weight * tierBoost;
        const prev = candidates.get(e.to) ?? 0;
        if (w > prev) {
          candidates.set(e.to, w);
        }
      }

      const inEdges = backlinks.inbound?.[cur.id] ?? [];
      for (const e of inEdges) {
        const from = typeof e?.from === "string" ? e.from : "";
        if (!from || !allowInboundEdge(e.type, params.needsDepth)) {
          continue;
        }
        if (!index.byId?.[from]) {
          continue;
        }
        const tier = index.files?.[index.byId[from]]?.tier ?? 0;
        const tierBoost = tier >= 3 ? 1.08 : tier === 2 ? 1.0 : 0.9;
        const w = cur.weight * 0.76 * (typeof e.weight === "number" ? e.weight : 0.6) * tierBoost;
        const prev = candidates.get(from) ?? 0;
        if (w > prev) {
          candidates.set(from, w);
        }
      }
    }

    const remaining = maxNodes - selected.size;
    if (remaining <= 0) {
      break;
    }

    const nextFrontier = Array.from(candidates.entries())
      .filter(([id]) => !selected.has(id))
      .sort((a, b) => {
        if (b[1] !== a[1]) {
          return b[1] - a[1];
        }
        return a[0].localeCompare(b[0]);
      })
      .slice(0, remaining)
      .map(([id, weight]) => ({ id, weight }));

    if (nextFrontier.length === 0) {
      break;
    }

    for (const n of nextFrontier) {
      selected.set(n.id, n.weight);
    }
    frontier = nextFrontier;
  }

  const out: SearchResult[] = [];
  for (const [id, weight] of selected.entries()) {
    const relPath = index.byId?.[id];
    if (!relPath || seedPaths.has(relPath)) {
      continue;
    }
    const f = index.files?.[relPath];
    const score = Math.min(0.96, 0.35 + Math.max(0, Math.min(1, weight)) * 0.6);
    out.push({
      path: relPath,
      score,
      snippet: f?.summary,
      source: "graph",
    });
  }

  return out.sort((a, b) => {
    const as = typeof a.score === "number" ? a.score : 0;
    const bs = typeof b.score === "number" ? b.score : 0;
    if (bs !== as) {
      return bs - as;
    }
    return a.path.localeCompare(b.path);
  });
}

function mergeResults(vectorResults: SearchResult[], lexicalResults: SearchResult[]) {
  const byPath = new Map<string, SearchResult>();
  for (const r of vectorResults) {
    if (!r || typeof r.path !== "string") {
      continue;
    }
    byPath.set(r.path, r);
  }
  for (const r of lexicalResults) {
    if (!r || typeof r.path !== "string") {
      continue;
    }
    const existing = byPath.get(r.path);
    if (!existing) {
      byPath.set(r.path, r);
      continue;
    }
    const existingScore = typeof existing.score === "number" ? existing.score : 0;
    const nextScore = typeof r.score === "number" ? r.score : 0;
    if (nextScore > existingScore) {
      byPath.set(r.path, { ...existing, ...r });
    }
  }
  return Array.from(byPath.values());
}

function formatRecall(params: { results: SearchResult[]; maxChars: number }) {
  const lines: string[] = [];
  lines.push("Accessed Memory (auto):");

  let used = lines.join("\n").length + 1;
  for (const r of params.results) {
    const p = typeof r.path === "string" ? r.path : "";
    if (!p || isExcludedRecallPath(p)) {
      continue;
    }
    const score = typeof r.score === "number" && Number.isFinite(r.score) ? r.score : undefined;
    const snippet = typeof r.snippet === "string" ? compactSnippet(r.snippet) : "(no snippet)";

    const loc = typeof r.startLine === "number" && r.startLine > 0 ? `${p}:${r.startLine}` : p;
    const scoreText = score !== undefined ? ` (score ${score.toFixed(2)})` : "";
    const text = `- ${loc}${scoreText}: ${snippet}`;

    if (used + text.length + 1 > params.maxChars) {
      break;
    }
    lines.push(text);
    used += text.length + 1;
  }

  return lines.length > 1 ? lines.join("\n") : "";
}

async function loadHitsState(workspaceDir: string): Promise<HitsState> {
  const statePath = toAbsPath(workspaceDir, "brain/_state/hits.json");
  try {
    const raw = await fs.readFile(statePath, "utf8");
    const parsed = JSON.parse(raw);
    if (parsed && parsed.version === 1 && typeof parsed.entries === "object") {
      return parsed as HitsState;
    }
  } catch {
    // ignore
  }
  return { version: 1, updatedAt: nowIso(), entries: {}, gc: {} };
}

async function writeHitsState(workspaceDir: string, state: HitsState) {
  const abs = toAbsPath(workspaceDir, "brain/_state/hits.json");
  const next = { ...state, updatedAt: nowIso() };
  await atomicWriteJson(abs, next);
}

type PromoteScratchResult = {
  promotedTo: string;
  archivedTo?: string;
  alreadyExisted?: boolean;
};

function normalizeNewlines(text: string) {
  return text.replace(/\r\n/g, "\n");
}

function sanitizeScratchForNode(scratchText: string, updatedAtIso: string, desiredId?: string) {
  const normalized = normalizeNewlines(scratchText);
  const m = /^---\n([\s\S]*?)\n---\n/.exec(normalized);
  if (!m) {
    return scratchText;
  }
  const fmLines = m[1].split("\n");
  const out: string[] = [];
  const wantedId = typeof desiredId === "string" ? desiredId.trim() : "";
  let sawId = false;
  let sawStatus = false;
  let sawUpdatedAt = false;
  for (const line of fmLines) {
    const t = line.trim();
    if (!t) {
      out.push(line);
      continue;
    }
    if (/^id\s*:\s*/i.test(t)) {
      sawId = true;
      if (!wantedId) {
        out.push(line);
        continue;
      }
      const currentRaw = t.replace(/^id\s*:\s*/i, "").trim();
      const current = normalizeIdRef(unquoteYamlScalar(currentRaw));
      if (!current || current.toLowerCase().startsWith("scratch/")) {
        out.push(`id: ${wantedId}`);
      } else {
        out.push(line);
      }
      continue;
    }
    if (/^ttl_days\s*:\s*/i.test(t)) {
      continue;
    }
    if (/^promote_hint\s*:\s*/i.test(t)) {
      continue;
    }
    if (/^status\s*:\s*/i.test(t)) {
      out.push("status: active");
      sawStatus = true;
      continue;
    }
    if (/^updated_at\s*:\s*/i.test(t)) {
      out.push(`updated_at: ${updatedAtIso}`);
      sawUpdatedAt = true;
      continue;
    }
    if (/^tags\s*:\s*\[/i.test(t) && t.endsWith("]")) {
      const inner = t.replace(/^tags\s*:\s*\[/i, "").replace(/\]\s*$/, "");
      const tags = inner
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .filter((s) => s.toLowerCase() !== "scratch");
      out.push(`tags: [${tags.join(", ")}]`);
      continue;
    }
    out.push(line);
  }
  if (wantedId && !sawId) {
    out.unshift(`id: ${wantedId}`);
  }
  if (!sawStatus) {
    out.push("status: active");
  }
  if (!sawUpdatedAt) {
    out.push(`updated_at: ${updatedAtIso}`);
  }
  const rest = normalized.slice(m[0].length);
  return `---\n${out.join("\n")}\n---\n${rest}`;
}

function stripFrontmatterFromText(text: string) {
  const normalized = normalizeNewlines(text);
  const m = /^---\n[\s\S]*?\n---\n/.exec(normalized);
  return m ? normalized.slice(m[0].length) : normalized;
}

function compactSnippet(snippet: string) {
  const body = stripFrontmatterFromText(snippet);
  let s = body
    .replace(/^#\s+/gm, "")
    .replace(/\s+/g, " ")
    .trim();
  if (!s) {
    return "(no snippet)";
  }
  const max = 180;
  if (s.length > max) {
    s = `${s.slice(0, max - 3)}...`;
  }
  return s;
}

async function fileExists(workspaceDir: string, relPath: string) {
  try {
    await fs.access(toAbsPath(workspaceDir, relPath));
    return true;
  } catch {
    return false;
  }
}

async function isActiveScratchFile(workspaceDir: string, relPath: string) {
  if (!relPath.startsWith("brain/scratch/")) {
    return true;
  }
  try {
    const abs = toAbsPath(workspaceDir, relPath);
    const text = await fs.readFile(abs, "utf8");
    const head = text.slice(0, 2500);
    const m = /^status:\s*(\w+)\s*$/im.exec(head);
    if (!m) {
      return true;
    }
    const status = (m[1] ?? "").trim().toLowerCase();
    return status === "active";
  } catch {
    return false;
  }
}

async function pickUniqueRelPath(workspaceDir: string, preferredRel: string) {
  const abs = toAbsPath(workspaceDir, preferredRel);
  try {
    await fs.access(abs);
  } catch {
    return preferredRel;
  }
  const ext = preferredRel.toLowerCase().endsWith(".md") ? ".md" : "";
  const base = ext ? preferredRel.slice(0, -ext.length) : preferredRel;
  const candidate = `${base}.dup-${Date.now()}${ext || ".md"}`;
  return candidate;
}

async function promoteScratch(workspaceDir: string, scratchRelPath: string): Promise<PromoteScratchResult | null> {
  if (!scratchRelPath.startsWith("brain/scratch/")) {
    return null;
  }
  if (isExcludedRecallPath(scratchRelPath)) {
    return null;
  }

  const rest = scratchRelPath.slice("brain/scratch/".length);
  const nodeRel = `brain/nodes/${rest}`;
  const archiveBaseRel = `brain/archive/scratch/${rest}`;

  const srcAbs = toAbsPath(workspaceDir, scratchRelPath);
  const nodeAbs = toAbsPath(workspaceDir, nodeRel);

  try {
    await fs.access(srcAbs);
  } catch {
    return null;
  }

  let scratchText = "";
  try {
    scratchText = await fs.readFile(srcAbs, "utf8");
  } catch {
    return null;
  }

  let alreadyExisted = false;
  try {
    await fs.access(nodeAbs);
    alreadyExisted = true;
  } catch {
    alreadyExisted = false;
  }

  if (!alreadyExisted) {
    await fs.mkdir(path.dirname(nodeAbs), { recursive: true });
    const desiredId = stripMdExt(rest);
    const nodeText = sanitizeScratchForNode(scratchText, nowIso(), desiredId);
    await fs.writeFile(nodeAbs, nodeText, "utf8");
  }

  const archiveRel = await pickUniqueRelPath(workspaceDir, archiveBaseRel);
  const archiveAbs = toAbsPath(workspaceDir, archiveRel);
  await fs.mkdir(path.dirname(archiveAbs), { recursive: true });
  try {
    await fs.rename(srcAbs, archiveAbs);
  } catch {
    // If we can't archive, leave the scratch file in place.
    return { promotedTo: nodeRel, alreadyExisted };
  }

  return { promotedTo: nodeRel, archivedTo: archiveRel, alreadyExisted };
}

async function gcScratch(workspaceDir: string, state: HitsState) {
  const scratchRootRel = "brain/scratch";
  const scratchRootAbs = toAbsPath(workspaceDir, scratchRootRel);
  const files: string[] = [];
  await listMarkdownFiles(scratchRootAbs, scratchRootRel, files, 500);

  const changed: Array<{ from: string; to: string }> = [];

  const now = Date.now();
  for (const relPath of files) {
    if (isExcludedRecallPath(relPath)) {
      continue;
    }
    const abs = toAbsPath(workspaceDir, relPath);
    let stat: fsSync.Stats;
    try {
      stat = await fs.stat(abs);
    } catch {
      continue;
    }

    // TTL from frontmatter (fallback to default).
    let ttlDays = DEFAULT_SCRATCH_TTL_DAYS;
    try {
      const head = await fs.readFile(abs, "utf8");
      const m = /^ttl_days:\s*(\d+)\s*$/m.exec(head);
      if (m) {
        const n = Number.parseInt(m[1] ?? "", 10);
        if (Number.isFinite(n) && n > 0) {
          ttlDays = n;
        }
      }
    } catch {
      // ignore
    }

    const hit = state.entries[relPath];
    const lastAccessMs = hit?.lastAccessedAt ? Date.parse(hit.lastAccessedAt) : stat.mtimeMs;
    if (!Number.isFinite(lastAccessMs)) {
      continue;
    }
    const ageDays = (now - lastAccessMs) / (1000 * 60 * 60 * 24);
    if (ageDays <= ttlDays) {
      continue;
    }

    const rest = relPath.slice("brain/scratch/".length);
    const destRel = `brain/archive/scratch/${rest}`;
    const destAbs = toAbsPath(workspaceDir, destRel);
    await fs.mkdir(path.dirname(destAbs), { recursive: true });
    try {
      await fs.rename(abs, destAbs);
    } catch {
      continue;
    }

    changed.push({ from: relPath, to: destRel });

    state.entries[relPath] = {
      ...(hit ?? { hits: 0, firstAccessedAt: nowIso(), lastAccessedAt: nowIso() }),
      archivedAt: nowIso(),
      archivedTo: destRel,
    };
  }

  return changed;
}

export default function register(api: any) {
  api.on(
    "before_tool_call",
    (event: { toolName: string; params: Record<string, unknown> }, ctx: { sessionKey?: string }) => {
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      const hookWorkspaceDir = resolveWorkspaceDir(api, undefined);
      if (isMainDirectSessionKey(sessionKey)) {
        const existing = gatewayTurnTelemetryBySession.get(sessionKey);
        if (!(existing?.toolWorkStartedAt ?? "").trim()) {
          void patchCurrentSessionTelemetry(hookWorkspaceDir, sessionKey, {
            toolWorkStartedAt: nowIso(),
          });
        }
      }
      const toolName = typeof event?.toolName === "string" ? event.toolName : "";
      const rawParams = event?.params && typeof event.params === "object" ? event.params : {};
      const normalized = normalizeToolParamsForHooks(toolName, rawParams);
      const params = normalized.params;
      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;
      const blockGatewayLifecycleUnlessExplicit =
        typeof rawCfg.blockGatewayLifecycleUnlessExplicit === "boolean"
          ? rawCfg.blockGatewayLifecycleUnlessExplicit
          : DEFAULT_BLOCK_GATEWAY_LIFECYCLE_UNLESS_EXPLICIT;
      const errorLearningEnabled =
        typeof rawCfg.errorLearningEnabled === "boolean" ? rawCfg.errorLearningEnabled : DEFAULT_ERROR_LEARNING_ENABLED;

      const sessionPolicies = activePolicyBySession.get(sessionKey) ?? {};
      const prompt = lastPromptBySession.get(sessionKey) ?? "";
      const recallQueryClass = recallQueryClassBySession.get(sessionKey) ?? "";
      const historyRecallFallbackAllowed = Boolean(historyRecallFallbackAllowedBySession.get(sessionKey));
      const executivePlan = executiveTurnPlanBySession.get(sessionKey);
      let meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
      const mainDirectTurnClass =
        (gatewayTurnTelemetryBySession.get(sessionKey)?.mainDirectTurnClass ?? "").trim() ||
        (pendingTransportMetaBySession.get(sessionKey)?.mainDirectTurnClass ?? "").trim() ||
        (meAnnaTurn?.mainDirectTurnClass ?? "").trim();
      const pendingApprovalAt = pendingGatewayLifecycleApprovalBySession.get(sessionKey);
      const hasFreshApproval =
        typeof pendingApprovalAt === "number" && Date.now() - pendingApprovalAt <= GATEWAY_LIFECYCLE_APPROVAL_TTL_MS;

      if (!hasFreshApproval && typeof pendingApprovalAt === "number") {
        pendingGatewayLifecycleApprovalBySession.delete(sessionKey);
      }

      const explicitGatewayLifecycleIntent =
        hasExplicitGatewayLifecycleIntent(prompt) || (hasFreshApproval && isGatewayLifecycleApprovalPrompt(prompt));

      if (toolName === "exec") {
        const command = typeof (params as any).command === "string" ? String((params as any).command) : "";

        if (errorLearningEnabled) {
          const learned = evaluateLearnedExecPolicy(command, sessionPolicies);
          if (learned) {
            const learnedEvent = queueSignatureEvent(sessionKey, {
              signature: learned.signature,
              toolName: "exec",
              category: learned.category,
              title: learned.title,
              fixHint: learned.fixHint,
              action: learned.action,
              sample: command,
              outcome: "blocked",
              captureSource: "before_tool_call",
            });
            void persistSignatureEventImmediate(hookWorkspaceDir, learnedEvent, rawCfg, api.logger);
            const blockReason = `Policy (${learned.signature}) blocked this command: ${learned.fixHint}`;
            recordBlockedToolEvent(sessionKey, "exec", blockReason);
            return {
              block: true,
              blockReason,
            };
          }
        }

        if (process.platform === "win32" && isPowerShellPythonHeredocCommand(command)) {
          if (errorLearningEnabled) {
            const learnedEvent = queueSignatureEvent(sessionKey, {
              signature: "exec.windows.powershell.python-heredoc",
              toolName: "exec",
              category: "shell_syntax",
              title: "Bash heredoc used in PowerShell",
              fixHint: "Use python -c \"...\" or write a temporary .py file when running through PowerShell.",
              action: "block",
              sample: command,
              outcome: "blocked",
              captureSource: "before_tool_call",
            });
            void persistSignatureEventImmediate(hookWorkspaceDir, learnedEvent, rawCfg, api.logger);
          }
          const blockReason =
            "This exec command uses Bash heredoc syntax (python - <<'PY') which PowerShell does not support. Use python -c \"...\" or write a temporary .py file and execute it.";
          recordBlockedToolEvent(sessionKey, "exec", blockReason);
          return {
            block: true,
            blockReason,
          };
        }

        if (process.platform === "win32" && isDirectFfmpegCommand(command) && !isCommandAvailableCached("ffmpeg")) {
          if (errorLearningEnabled) {
            const learnedEvent = queueSignatureEvent(sessionKey, {
              signature: "exec.missing-binary.ffmpeg",
              toolName: "exec",
              category: "dependency",
              title: "ffmpeg is missing on PATH",
              fixHint: "Verify with Get-Command ffmpeg first, then install ffmpeg or use a non-ffmpeg fallback.",
              action: "preflight_binary",
              sample: command,
              outcome: "blocked",
              captureSource: "before_tool_call",
            });
            void persistSignatureEventImmediate(hookWorkspaceDir, learnedEvent, rawCfg, api.logger);
          }
          const blockReason =
            "ffmpeg is not available on PATH for this host. Verify with Get-Command ffmpeg first, then install ffmpeg or choose a non-ffmpeg fallback.";
          recordBlockedToolEvent(sessionKey, "exec", blockReason);
          return {
            block: true,
            blockReason,
          };
        }

        // Operator override (2026-02-27): allow git commands in this workspace when explicitly requested.

        if (blockGatewayLifecycleUnlessExplicit && isPotentialGatewayLifecycleExecCommand(command)) {
          if (!explicitGatewayLifecycleIntent) {
            pendingGatewayLifecycleApprovalBySession.set(sessionKey, Date.now());
            if (errorLearningEnabled) {
              const learnedEvent = queueSignatureEvent(sessionKey, {
                signature: "gateway.lifecycle.confirmation-required",
                toolName: "exec",
                category: "safety",
                title: "Gateway lifecycle command requires confirmation",
                fixHint: "Ask the user for explicit restart timing before executing gateway lifecycle actions.",
                action: "block",
                sample: command,
                outcome: "blocked",
                captureSource: "before_tool_call",
              });
              void persistSignatureEventImmediate(hookWorkspaceDir, learnedEvent, rawCfg, api.logger);
            }
            const blockReason =
              "This command may restart/stop the OpenClaw gateway and interrupt the current task. Ask the user explicitly for restart timing first, then proceed after confirmation.";
            recordBlockedToolEvent(sessionKey, "exec", blockReason);
            return {
              block: true,
              blockReason,
            };
          }
          pendingGatewayLifecycleApprovalBySession.delete(sessionKey);
        }
      }

      if (toolName === "gateway" && blockGatewayLifecycleUnlessExplicit) {
        if (isPotentialGatewayLifecycleGatewayToolCall(params)) {
          if (!explicitGatewayLifecycleIntent) {
            pendingGatewayLifecycleApprovalBySession.set(sessionKey, Date.now());
            if (errorLearningEnabled) {
              const learnedEvent = queueSignatureEvent(sessionKey, {
                signature: "gateway.lifecycle.confirmation-required",
                toolName: "gateway",
                category: "safety",
                title: "Gateway lifecycle action requires confirmation",
                fixHint: "Ask the user for explicit restart timing before executing gateway lifecycle actions.",
                action: "block",
                sample: JSON.stringify(params),
                outcome: "blocked",
                captureSource: "before_tool_call",
              });
              void persistSignatureEventImmediate(hookWorkspaceDir, learnedEvent, rawCfg, api.logger);
            }
            const blockReason =
              "This gateway action may restart/stop service and interrupt the current task. Ask the user explicitly for restart timing first, then proceed after confirmation.";
            recordBlockedToolEvent(sessionKey, "gateway", blockReason);
            return {
              block: true,
              blockReason,
            };
          }
          pendingGatewayLifecycleApprovalBySession.delete(sessionKey);
        }
      }

      if (toolName === "write" || toolName === "edit") {
        const p = normalizeRelPath(getPathParamFromToolArgs(params)).toLowerCase();
        if (/(^|\/)brain\/(nodes|_state|archive)\//.test(p)) {
          const blockReason =
            "Do not write to brain/nodes (durable writes are plugin-managed). Write to brain/scratch and set promote_hint:true if you want promotion.";
          recordBlockedToolEvent(sessionKey, toolName, blockReason);
          return {
            block: true,
            blockReason,
          };
        }
      }

      if (toolName === "apply_patch") {
        const raw = typeof (params as any).input === "string" ? String((params as any).input) : "";
        const input = raw.replaceAll("\\", "/").toLowerCase();
        if (/(^|\s|\/)brain\/(nodes|_state|archive)\//.test(input)) {
          const blockReason =
            "Do not patch brain/nodes (durable writes are plugin-managed). Write to brain/scratch and set promote_hint:true if you want promotion.";
          recordBlockedToolEvent(sessionKey, "apply_patch", blockReason);
          return {
            block: true,
            blockReason,
          };
        }
      }

      if (toolName === "memory_search") {
        if (shouldBlockMemorySearchForRecallQueryClass(recallQueryClass)) {
          const blockReason =
            recallQueryClass === "history_archive"
              ? "Controller-bound history/date recall is already active for this turn. Do not call memory_search."
              : recallQueryClass === "durable_semantic"
                ? "Controller-bound durable semantic recall is already active for this turn. Do not call memory_search."
                : "This turn is controller-truth-only. Do not call memory_search.";
          recordBlockedToolEvent(sessionKey, "memory_search", blockReason);
          return {
            block: true,
            blockReason,
          };
        }
      }

      if (shouldBlockForArchiveOnlyHistoryRecall(toolName, recallQueryClass, historyRecallFallbackAllowed)) {
        const blockReason = "Ordinary history/date recall is archive-only on this turn. Do not inspect files/logs/workspace unless the operator explicitly requested forensics.";
        recordBlockedToolEvent(sessionKey, toolName, blockReason);
        return {
          block: true,
          blockReason,
        };
      }

      if (
        (mainDirectTurnClass === "self_truth_short" || mainDirectTurnClass === "self_truth_detailed") &&
        ["memory_search", "memory_get", "read", "exec", "process", "sessions_list", "sessions_history", "session_status", "web_search", "web_fetch"].includes(toolName)
      ) {
        const blockReason =
          "Controller-owned self-truth turns must answer from bound controller truth only. Do not pivot into tool-driven fallback on this turn.";
        recordBlockedToolEvent(sessionKey, toolName, blockReason);
        return {
          block: true,
          blockReason,
        };
      }

      if (shouldBlockForAuthorityClass(toolName, params, meAnnaTurn)) {
        const blockReason = buildAuthorityClassBlockReason(meAnnaTurn);
        recordBlockedToolEvent(sessionKey, toolName, blockReason);
        return {
          block: true,
          blockReason,
        };
      }

      if (shouldBlockForPendingBackvoiceGate(toolName, params, executivePlan)) {
        const blockReason = buildBackvoiceGateBlockReason();
        recordBlockedToolEvent(sessionKey, toolName, blockReason);
        return {
          block: true,
          blockReason,
        };
      }

      queueToolIntent(sessionKey, toolName, params);

      if (normalized.changed) {
        return { params };
      }
      return;
    },
    { priority: 200 },
  );

  api.on(
    "after_tool_call",
    (
      event: { toolName: string; params: Record<string, unknown>; result?: unknown; toolCallId?: string },
      ctx: { sessionKey?: string },
    ) => {
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      const hookWorkspaceDir = resolveWorkspaceDir(api, undefined);
      if (isMainDirectSessionKey(sessionKey)) {
        void patchCurrentSessionTelemetry(hookWorkspaceDir, sessionKey, {
          toolWorkCompletedAt: nowIso(),
        });
      }
      const toolCallId = typeof (event as any)?.toolCallId === "string" ? String((event as any).toolCallId) : "";
      const result = (event as any)?.result;
      if (toolCallId && !markToolResultProcessed(sessionKey, toolCallId)) {
        bumpToolResultCaptureStats(sessionKey, { dedupeSkipped: 1 });
        return;
      }
      const toolName = typeof event?.toolName === "string" ? event.toolName : "";
      const rawParams = event?.params && typeof event.params === "object" ? event.params : {};
      const params = normalizeToolParamsForHooks(toolName, rawParams).params;

      if (!toolCallId) {
        const fingerprint = buildToolResultFingerprint(toolName, params, result);
        if (fingerprint && !markToolResultFingerprintProcessed(sessionKey, fingerprint)) {
          bumpToolResultCaptureStats(sessionKey, { dedupeSkipped: 1 });
          return;
        }
      }

      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;
      const errorLearningEnabled =
        typeof rawCfg.errorLearningEnabled === "boolean" ? rawCfg.errorLearningEnabled : DEFAULT_ERROR_LEARNING_ENABLED;
      const sessionPolicies = activePolicyBySession.get(sessionKey) ?? {};

      if (toolName === "write" || toolName === "edit") {
        const p = getPathParamFromToolArgs(params);
        if (p) {
          recordScratchWrite(sessionKey, p);
          queuePathAccess(sessionKey, hookWorkspaceDir, p, `${toolName}:after_tool_call`);
        }
      }

      if (toolName === "read") {
        const p = getPathParamFromToolArgs(params);
        if (p) {
          recordScratchAccess(sessionKey, p);
          queuePathAccess(sessionKey, hookWorkspaceDir, p, "read:after_tool_call");
        }
      }

      if (toolName === "memory_search") {
        const details = (event as any)?.result?.details;
        const results = Array.isArray(details?.results) ? details.results : [];
        for (const r of results) {
          const p = typeof r?.path === "string" ? r.path : "";
          if (p) {
            queuePathAccess(sessionKey, hookWorkspaceDir, p, "memory_search:after_tool_call");
          }
          if (p.startsWith("brain/scratch/")) {
            recordScratchAccess(sessionKey, p);
          }
        }
      }

      if (toolName === "memory_get") {
        const details = (event as any)?.result?.details;
        const p = typeof details?.path === "string" ? details.path : "";
        if (p) {
          queuePathAccess(sessionKey, hookWorkspaceDir, p, "memory_get:after_tool_call");
        }
        if (p.startsWith("brain/scratch/")) {
          recordScratchAccess(sessionKey, p);
        }
      }

      markExecutiveBackvoiceAdvisoryRead(sessionKey, toolName, params, result);

      if (errorLearningEnabled) {
        const failureEvent = inferFailureSignatureEvent(toolName, params, result);
        if (failureEvent) {
          const queued = queueSignatureEvent(sessionKey, {
            ...failureEvent,
            captureSource: "after_tool_call",
          });
          void persistSignatureEventImmediate(hookWorkspaceDir, queued, rawCfg, api.logger);
        }

        const successEvents = inferSuccessSignatureEvents(toolName, params, result, sessionPolicies);
        for (const evt of successEvents) {
          const queued = queueSignatureEvent(sessionKey, {
            ...evt,
            captureSource: "after_tool_call",
          });
          void persistSignatureEventImmediate(hookWorkspaceDir, queued, rawCfg, api.logger);
        }
      }
    },
    { priority: 200 },
  );

  api.on(
    "tool_result_persist",
    (
      event: { toolName?: string; toolCallId?: string; message?: unknown; isSynthetic?: boolean },
      ctx: { sessionKey?: string },
    ) => {
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      const toolNameRaw = typeof event?.toolName === "string" ? event.toolName.trim().toLowerCase() : "";
      const toolNameForQuarantine = toolNameRaw || "unknown";

      const hookWorkspaceDir = resolveWorkspaceDir(api, undefined);
      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;

      const toolCallId = typeof event?.toolCallId === "string" ? event.toolCallId.trim() : "";
      const result = (event as any)?.message;
      const quarantineOutcome = maybeQuarantineToolResultForPersistence({
        workspaceDir: hookWorkspaceDir,
        rawCfg,
        sessionKey,
        toolName: toolNameForQuarantine,
        toolCallId: toolCallId || undefined,
        message: result,
        logger: api.logger,
      });
      const persistOverride = quarantineOutcome
        ? ({ message: quarantineOutcome.message as any } as { message: any })
        : undefined;

      if (quarantineOutcome && event?.isSynthetic !== true) {
        bumpToolResultCaptureStats(sessionKey, {
          quarantineApplied: 1,
          quarantineSourceChars: quarantineOutcome.sourceChars,
          quarantineWriteFailures: quarantineOutcome.writeError ? 1 : 0,
        });
      }

      if (!toolNameRaw) {
        return persistOverride;
      }
      const toolName = toolNameRaw;

      if (toolCallId && !markToolResultProcessed(sessionKey, toolCallId)) {
        bumpToolResultCaptureStats(sessionKey, { dedupeSkipped: 1 });
        return persistOverride;
      }

      const intent = consumeToolIntent(sessionKey, toolName);
      const params = intent?.params ?? {};

      if (intent) {
        bumpToolResultCaptureStats(sessionKey, { matchedIntents: 1 });
      } else {
        bumpToolResultCaptureStats(sessionKey, { unmatchedResults: 1 });
      }

      if (!toolCallId) {
        const fingerprint = buildToolResultFingerprint(toolName, params, result);
        if (fingerprint && !markToolResultFingerprintProcessed(sessionKey, fingerprint)) {
          bumpToolResultCaptureStats(sessionKey, { dedupeSkipped: 1 });
          return persistOverride;
        }
      }

      const persistedErrorText = extractToolErrorText(result);
      const persistedFailure = isToolResultFailure(toolName, result, persistedErrorText);
      if (event?.isSynthetic !== true) {
        bumpToolResultCaptureStats(sessionKey, {
          persistedResults: 1,
          persistedFailures: persistedFailure ? 1 : 0,
        });
      }

      if (toolName === "write" || toolName === "edit") {
        const p = getPathParamFromToolArgs(params);
        if (p) {
          recordScratchWrite(sessionKey, p);
          queuePathAccess(sessionKey, hookWorkspaceDir, p, `${toolName}:tool_result_persist`);
        }
      }

      if (toolName === "read") {
        const p = getPathParamFromToolArgs(params);
        if (p) {
          recordScratchAccess(sessionKey, p);
          queuePathAccess(sessionKey, hookWorkspaceDir, p, "read:tool_result_persist");
        }
      }

      if (toolName === "memory_search") {
        const details = (result as any)?.details;
        const results = Array.isArray(details?.results) ? details.results : [];
        for (const r of results) {
          const p = typeof r?.path === "string" ? r.path : "";
          if (p) {
            queuePathAccess(sessionKey, hookWorkspaceDir, p, "memory_search:tool_result_persist");
          }
          if (p.startsWith("brain/scratch/")) {
            recordScratchAccess(sessionKey, p);
          }
        }
      }

      if (toolName === "memory_get") {
        const details = (result as any)?.details;
        const p = typeof details?.path === "string" ? details.path : "";
        if (p) {
          queuePathAccess(sessionKey, hookWorkspaceDir, p, "memory_get:tool_result_persist");
        }
        if (p.startsWith("brain/scratch/")) {
          recordScratchAccess(sessionKey, p);
        }
      }

      const errorLearningEnabled =
        typeof rawCfg.errorLearningEnabled === "boolean" ? rawCfg.errorLearningEnabled : DEFAULT_ERROR_LEARNING_ENABLED;
      if (!errorLearningEnabled || event?.isSynthetic === true) {
        return persistOverride;
      }

      const sessionPolicies = activePolicyBySession.get(sessionKey) ?? {};

      const failureEvent = inferFailureSignatureEvent(toolName, params, result);
      if (failureEvent) {
        const queued = queueSignatureEvent(sessionKey, {
          ...failureEvent,
          captureSource: "tool_result_persist",
        });
        bumpToolResultCaptureStats(sessionKey, { persistedFailureEvents: 1 });
        void persistSignatureEventImmediate(hookWorkspaceDir, queued, rawCfg, api.logger);
        return persistOverride;
      }

      if (persistedFailure) {
        const headline = firstMeaningfulLine(persistedErrorText) || `${toolName} failed`;
        const hash = createHash("sha1").update(`${toolName}|${headline.toLowerCase()}|persist`).digest("hex").slice(0, 10);
        const queued = queueSignatureEvent(sessionKey, {
          signature: `tool.${toSignatureSlug(toolName)}.error.${hash}`,
          toolName,
          category: "tool_error",
          title: `${toolName} error pattern`,
          fixHint: "Inspect stderr/details and adjust arguments, environment, or command structure before retrying.",
          action: "none",
          sample: headline,
          outcome: "failure",
          captureSource: "tool_result_persist",
        });
        bumpToolResultCaptureStats(sessionKey, { persistedFailureEvents: 1 });
        void persistSignatureEventImmediate(hookWorkspaceDir, queued, rawCfg, api.logger);
        return persistOverride;
      }

      const successEvents = inferSuccessSignatureEvents(toolName, params, result, sessionPolicies);
      for (const evt of successEvents) {
        const queued = queueSignatureEvent(sessionKey, {
          ...evt,
          captureSource: "tool_result_persist",
        });
        void persistSignatureEventImmediate(hookWorkspaceDir, queued, rawCfg, api.logger);
      }

      return persistOverride;
    },
    { priority: 210 },
  );

  api.on(
    "before_prompt_build",
    async (
      event: { prompt: string },
      ctx: { agentId?: string; sessionKey?: string; messageProvider?: string; channelId?: string; workspaceDir?: string },
    ) => {
      const provider = normalizeProvider(ctx?.messageProvider || ctx?.channelId);
      const sessionKeyForReset = normalizeSessionKey(ctx?.sessionKey);
      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;

      if (isMeAnnaExternalReferenceHelperProcess()) {
        pendingPathAccessBySession.delete(sessionKeyForReset);
        policyThresholdsBySession.delete(sessionKeyForReset);
        policyTuneContextBySession.delete(sessionKeyForReset);
        continuityCanonicalBySession.delete(sessionKeyForReset);
        executiveTurnPlanBySession.delete(sessionKeyForReset);
        meAnnaTurnBySession.delete(sessionKeyForReset);
        pendingDurableSemanticAnswerBySession.delete(sessionKeyForReset);
        exactControllerReplyClampBySession.delete(sessionKeyForReset);
        finalVisibleContractDeliveryBySession.delete(sessionKeyForReset);
        recallQueryClassBySession.delete(sessionKeyForReset);
        historyRecallFallbackAllowedBySession.delete(sessionKeyForReset);
        explicitForensicsRequestedBySession.delete(sessionKeyForReset);
        blockedToolEventsBySession.delete(sessionKeyForReset);
        pendingTransportMetaBySession.delete(sessionKeyForReset);
        gatewayTurnTelemetryBySession.delete(sessionKeyForReset);
        api.logger?.debug?.(`[brain-autorecall] skipped ME-ANNA controller hook for external-reference helper session ${sessionKeyForReset}`);
        return;
      }

      const allowedProviders =
        Array.isArray(rawCfg.allowedProviders) && rawCfg.allowedProviders.length > 0
          ? rawCfg.allowedProviders.map((p) => normalizeProvider(p)).filter(Boolean)
          : DEFAULT_ALLOWED_PROVIDERS;

      if (provider && allowedProviders.length > 0 && !allowedProviders.includes(provider)) {
        pendingPathAccessBySession.delete(sessionKeyForReset);
        policyThresholdsBySession.delete(sessionKeyForReset);
        policyTuneContextBySession.delete(sessionKeyForReset);
        continuityCanonicalBySession.delete(sessionKeyForReset);
        executiveTurnPlanBySession.delete(sessionKeyForReset);
        meAnnaTurnBySession.delete(sessionKeyForReset);
        pendingDurableSemanticAnswerBySession.delete(sessionKeyForReset);
        exactControllerReplyClampBySession.delete(sessionKeyForReset);
        finalVisibleContractDeliveryBySession.delete(sessionKeyForReset);
        recallQueryClassBySession.delete(sessionKeyForReset);
        historyRecallFallbackAllowedBySession.delete(sessionKeyForReset);
        explicitForensicsRequestedBySession.delete(sessionKeyForReset);
        blockedToolEventsBySession.delete(sessionKeyForReset);
        pendingTransportMetaBySession.delete(sessionKeyForReset);
        gatewayTurnTelemetryBySession.delete(sessionKeyForReset);
        return;
      }

      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      const rawQuery = typeof event?.prompt === "string" ? event.prompt.trim() : "";
      const wrappedTelegramMeta = extractWrappedTelegramMessageMeta(rawQuery);
      const directTelegramChatId = directTelegramChatIdFromSessionKey(sessionKey);
      const ctxConversationId = (ctx as { conversationId?: unknown })?.conversationId;
      const directTelegramReplyTarget =
        directTelegramChatId ||
        (typeof ctxConversationId === "string" ? ctxConversationId.replace(/^telegram:/i, "").trim() : "");
      const directLanePrompt = isMainDirectSessionKey(sessionKey) ? sanitizeMainDirectPrompt(rawQuery) : { prompt: rawQuery };
      const query = (directLanePrompt.prompt ?? "").trim() || rawQuery;
      const gatewayIngressAt = nowIso();
      const gatewayHookStartedAt = nowIso();
      const wantsDepth = wantsDeepRecall(query);
      const baseTurnTelemetry: GatewayTurnTelemetry = {
        sessionKey,
        sourceMessageId: wrappedTelegramMeta.messageId,
        sourceMessageTimestamp: wrappedTelegramMeta.timestamp,
        gatewayIngressAt,
        gatewayHookStartedAt,
        promptContaminationClass: directLanePrompt.contaminationClass,
        promptContaminationReason: directLanePrompt.contaminationReason,
      };
      const continuityEnabled =
        typeof rawCfg.continuityEnabled === "boolean" ? rawCfg.continuityEnabled : DEFAULT_CONTINUITY_ENABLED;
      const bodySession = isBodySessionKey(sessionKey);
      const bodyContextPrompt = isBodyContextPrompt(query);
      const continuityCanonicalSessionKey = canonicalizeSessionKey(sessionKey, provider);
      const workspaceDir = resolveWorkspaceDir(api, ctx);
      if (query.length < 2) {
        if (isMainDirectSessionKey(sessionKey)) {
          const suppressionTelemetry: GatewayTurnTelemetry = {
            ...baseTurnTelemetry,
            mainDirectTurnClass: "suppressed_contaminated_input",
            endToEndTotalMs: 0,
            unattributedGapMs: 0,
            hotPathFailureClass: "contaminated_reentry_blocked",
            hotPathFailureReason: "sanitized prompt empty after stripping injected/system/tool residue",
          };
          gatewayTurnTelemetryBySession.set(sessionKey, suppressionTelemetry);
          markTelegramDirectLaneFlag(sessionKey, {
            contaminatedReentryBlockedAtMs: Date.now(),
          });
          await patchHotPathLatencyState(workspaceDir, suppressionTelemetry);
        }
        pendingPathAccessBySession.delete(sessionKey);
        policyThresholdsBySession.delete(sessionKey);
        policyTuneContextBySession.delete(sessionKey);
        continuityCanonicalBySession.delete(sessionKey);
        executiveTurnPlanBySession.delete(sessionKey);
        meAnnaTurnBySession.delete(sessionKey);
        pendingDurableSemanticAnswerBySession.delete(sessionKey);
        exactControllerReplyClampBySession.delete(sessionKey);
        finalVisibleContractDeliveryBySession.delete(sessionKey);
        recallQueryClassBySession.delete(sessionKey);
        historyRecallFallbackAllowedBySession.delete(sessionKey);
        explicitForensicsRequestedBySession.delete(sessionKey);
        blockedToolEventsBySession.delete(sessionKey);
        pendingTransportMetaBySession.delete(sessionKey);
        gatewayTurnTelemetryBySession.delete(sessionKey);
        return;
      }

      const replayKey = telegramDirectReplayKey(sessionKey, wrappedTelegramMeta.messageId);
      if (replayKey) {
        pruneTelegramDirectReplayRecords();
        const inFlightReplay = telegramDirectReplayByKey.get(replayKey);
        const persistedReplay = inFlightReplay
          ? null
          : await findRecentDuplicateTelegramTurnBundle(workspaceDir, sessionKey, wrappedTelegramMeta.messageId);
        if (inFlightReplay || persistedReplay) {
          const duplicateTurnId =
            (inFlightReplay?.turnId ?? "").trim() ||
            (typeof persistedReplay?.turnId === "string" ? persistedReplay.turnId.trim() : "");
          const duplicateTelemetry: GatewayTurnTelemetry = {
            ...baseTurnTelemetry,
            duplicateSuppressed: true,
            duplicateReason: "same_telegram_message_id_replayed",
            hotPathFailureClass: "duplicate_replay_suppressed",
            hotPathFailureReason: `suppressed replay for telegram message ${wrappedTelegramMeta.messageId}`,
          };
          markTelegramDirectLaneFlag(sessionKey, {
            duplicateReplayDetectedAtMs: Date.now(),
          });
          await patchHotPathLatencyState(workspaceDir, duplicateTelemetry);
          api.logger?.debug?.(
            `[brain-autorecall] suppressed duplicate Telegram replay for session ${sessionKey} message ${wrappedTelegramMeta.messageId} canonicalTurn=${duplicateTurnId || "unknown"}`,
          );
          return;
        }
      }
      gatewayTurnTelemetryBySession.set(sessionKey, baseTurnTelemetry);

      if (bodySession) {
        continuityCanonicalBySession.delete(sessionKey);
      } else if (!continuityCanonicalSessionKey) {
        continuityCanonicalBySession.delete(sessionKey);
      } else {
        continuityCanonicalBySession.set(sessionKey, continuityCanonicalSessionKey);
      }

      explicitRememberBySession.set(sessionKey, isExplicitRememberPrompt(query));
      lastPromptBySession.set(sessionKey, query);
      pendingScratchWritesBySession.delete(sessionKey);
      pendingSignatureEventsBySession.delete(sessionKey);
      pendingPolicyTransitionsBySession.delete(sessionKey);
      pendingToolIntentsBySession.delete(sessionKey);
      pendingPathAccessBySession.delete(sessionKey);
      processedToolResultCallIdsBySession.delete(sessionKey);
      processedToolResultFingerprintsBySession.delete(sessionKey);
      toolResultCaptureStatsBySession.delete(sessionKey);
      activePolicyBySession.delete(sessionKey);
      policyThresholdsBySession.delete(sessionKey);
      policyTuneContextBySession.delete(sessionKey);
        meAnnaTurnBySession.delete(sessionKey);
        pendingDurableSemanticAnswerBySession.delete(sessionKey);
        exactControllerReplyClampBySession.delete(sessionKey);
        finalVisibleContractDeliveryBySession.delete(sessionKey);
        recallQueryClassBySession.delete(sessionKey);
      historyRecallFallbackAllowedBySession.delete(sessionKey);
      explicitForensicsRequestedBySession.delete(sessionKey);
      blockedToolEventsBySession.delete(sessionKey);
      pendingTransportMetaBySession.delete(sessionKey);

      const minScore = clampNumber(rawCfg.minScore, 0, 1, DEFAULT_MIN_SCORE);
      const maxResults = clampInt(rawCfg.maxResults, 1, 30, DEFAULT_MAX_RESULTS);
      const maxChars = clampInt(rawCfg.maxChars, 500, 20_000, DEFAULT_MAX_CHARS);
      const runLogEnabled = typeof rawCfg.runLogEnabled === "boolean" ? rawCfg.runLogEnabled : DEFAULT_RUNLOG_ENABLED;
      const errorLearningEnabled =
        typeof rawCfg.errorLearningEnabled === "boolean" ? rawCfg.errorLearningEnabled : DEFAULT_ERROR_LEARNING_ENABLED;
      const errorPolicyContextMax = clampInt(
        rawCfg.errorPolicyContextMax,
        0,
        20,
        DEFAULT_ERROR_POLICY_CONTEXT_MAX,
      );

      const sdkRuntimeConfig = await loadSdkRuntimeConfig(workspaceDir);
      const sdkRuntimeState = await loadSdkRuntimeState(workspaceDir, sdkRuntimeConfig);
      const awarenessEvalPrompt = isAwarenessEvalPrompt(query);
      let executiveContext = "";
      let executivePlan: ExecutiveTurnPlan | null = null;
      let routeTurn: MeAnnaRouteTurnResult | null = null;
      let meAnnaContext = "";
      let meAnnaControllerReplyOnly = "";
      let meAnnaFinalVisibleContractReply = "";
      let meAnnaInlineReplyPrefix = "";
      let meAnnaTurn: MeAnnaTurnStartResult | null = null;
      let meAnnaTurnId = "";
      let preserveOriginalUserPrompt = false;
      const sdkHiddenSyntheticMainProbe = (ctx?.agentId ?? "main") === "main" && isSdkHiddenSyntheticMainPrompt(query);
      let meAnnaControllerSessionKey = sdkHiddenSyntheticMainProbe ? buildSdkHiddenSyntheticControllerSessionKey() : sessionKey;
      let meAnnaSummary: RunLogDraft["meAnna"] | undefined = undefined;
      let transportSessionEvidence: MainTransportEvidence = {};
      let transportSessionPolicy: TransportPolicy = {};
      let pendingTransportMeta: TurnEndCallMetadata = {};
      let pendingTurnTelemetry: GatewayTurnTelemetry | null = null;
      let directTurnInterpretation: Record<string, unknown> | null = null;
      let archivedSessionHistoryContext = "";
      let historyRecallContext = "";
      let durableSemanticRecallContext = "";
      let controllerHistoryRecallContext = "";
      let controllerDurableSemanticRecallContext = "";
      let controllerRecallQueryClass = "";
      let controllerRecallConfidenceClass = "";
      let controllerHistoryRecallProvenanceClass = "";
      let controllerRecallBindSummary = "";
      let controllerHistoryRecallFailureReplyOnly = "";
      let controllerHistoryRecallQuestionRows: Record<string, unknown>[] = [];
      let controllerHistoryRecallPriorAnswerCandidates: Record<string, unknown>[] = [];
      let historyRecallAvailable = false;
      let historyRecallFallbackAllowed = false;
      let explicitForensicsRequested = false;
      let historyRecallSufficient = false;
      let historyRecallFailureReason = "";
      const shouldInspectDirectTelegramSession =
        shouldInspectTelegramDirectSessionHistory(query, sessionKey);
      try {
        const executiveState = await loadExecutiveState(workspaceDir);
        const previousExecutiveSession = executiveState.sessions[sessionKey];
        const legacyExecutivePlan = buildExecutiveTurnPlan({
          query,
          sessionKey,
          agentId: ctx?.agentId,
          bodySession,
          previousSession: previousExecutiveSession,
        });
        executivePlan = legacyExecutivePlan;
        if (legacyExecutivePlan.role === "main" && !isDirectTelegramControllerTruthSelfCandidate(query, sessionKey)) {
          try {
            const routeTurnRaw = await runMeAnnaCtlCommand(
              workspaceDir,
              "route-turn",
              {
                sessionKey,
                agentId: ctx?.agentId ?? "main",
                prompt: query,
                legacyTurnMode: legacyExecutivePlan.turnMode,
                legacyBackvoiceRequired: legacyExecutivePlan.backvoice.required,
                legacySubsystems: legacyExecutivePlan.activeSubsystems,
              },
              DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
            );
            routeTurn = normalizeRouteTurnResult(routeTurnRaw);
            if (routeTurn?.rolloutMode === "cutover") {
              executivePlan = buildExecutiveTurnPlanFromRoute({
                query,
                sessionKey,
                agentId: ctx?.agentId,
                previousSession: previousExecutiveSession,
                routeTurn,
              });
            }
          } catch (err) {
            api.logger?.debug?.(`[brain-autorecall] me_anna route-turn failed: ${String(err)}`);
          }
        }
        executiveTurnPlanBySession.set(sessionKey, executivePlan);
        executiveContext = formatExecutiveContext(executivePlan);
      } catch (err) {
        executiveTurnPlanBySession.delete(sessionKey);
        api.logger?.debug?.(`[brain-autorecall] executive context load failed: ${String(err)}`);
      }
      try {
        if (executivePlan?.role === "main") {
          transportSessionEvidence = await buildCurrentMainTransportEvidence(
            workspaceDir,
            ctx?.agentId ?? "main",
            sessionKey,
            sdkRuntimeState,
            {
              skipSessionRowCount: Boolean(isMainDirectSessionKey(sessionKey) && !bodySession),
              skipSessionFileStat: Boolean(isMainDirectSessionKey(sessionKey) && !bodySession),
            },
          );
          if (
            shouldInspectDirectTelegramSession &&
            transportSessionEvidence.sessionFile
          ) {
            const inspectedSession = await inspectTelegramDirectSessionFile(transportSessionEvidence.sessionFile);
            transportSessionEvidence = normalizeMainTransportEvidence({
              ...transportSessionEvidence,
              ...inspectedSession,
            });
          }
          if (!awarenessEvalPrompt && isMainDirectSessionKey(sessionKey)) {
            try {
              const directTurnInterpretationRaw = await runMeAnnaCtlCommand(
                workspaceDir,
                "direct-turn-interpret",
                {
                  promptText: query,
                  sessionKey,
                  sourceSurface: provider || ctx?.channelId || ctx?.messageProvider || "",
                  sourceMessageId: wrappedTelegramMeta.messageId,
                  replyTarget: directTelegramReplyTarget,
                },
                DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
              );
              const directTurnInterpretationParsed =
                directTurnInterpretationRaw &&
                typeof directTurnInterpretationRaw.status === "string"
                  ? (directTurnInterpretationRaw as unknown as MeAnnaDirectTurnInterpretationResult)
                  : null;
              if (
                directTurnInterpretationParsed?.directTurnInterpretation &&
                typeof directTurnInterpretationParsed.directTurnInterpretation === "object"
              ) {
                directTurnInterpretation = directTurnInterpretationParsed.directTurnInterpretation as Record<string, unknown>;
              }
              const interpretedMainDirectTurnClass =
                typeof directTurnInterpretationParsed?.mainDirectTurnClass === "string"
                  ? directTurnInterpretationParsed.mainDirectTurnClass.trim()
                  : "";
              if (pendingTurnTelemetry && interpretedMainDirectTurnClass && !pendingTurnTelemetry.mainDirectTurnClass) {
                pendingTurnTelemetry.mainDirectTurnClass = interpretedMainDirectTurnClass;
              }
            } catch (err) {
              api.logger?.debug?.(`[brain-autorecall] direct-turn interpret failed: ${String(err)}`);
            }
          }
        }
        const controllerFinalizationRequired =
          executivePlan?.role === "main" &&
          (provider === "telegram" || Boolean(directTelegramChatId) || Boolean(wrappedTelegramMeta.messageId));
        const meAnnaTurnStartTimeoutMs =
          routeTurn?.backvoiceRequirement?.required === true ||
          executivePlan?.backvoice?.required ||
          controllerFinalizationRequired
            ? DEFAULT_ME_ANNA_CTL_TURN_START_TIMEOUT_MS
            : DEFAULT_ME_ANNA_CTL_TIMEOUT_MS;
        const meAnnaResultRaw = await runMeAnnaCtlCommand(
          workspaceDir,
          "turn-start",
          {
            sessionKey: meAnnaControllerSessionKey,
            agentId: ctx?.agentId ?? "main",
            prompt: query,
            routeDecision: routeTurn ?? undefined,
            transportSessionEvidence,
            sourceSurface: provider || ctx?.channelId || ctx?.messageProvider || "",
            sourceMessageId: wrappedTelegramMeta.messageId,
            sourceMessageTimestamp: wrappedTelegramMeta.timestamp,
            replyTarget: directTelegramReplyTarget,
            directTurnInterpretation: directTurnInterpretation ?? undefined,
            gatewayIngressAt,
            originClass: sdkHiddenSyntheticMainProbe ? "synthetic_selftest" : undefined,
            visibilityClass: sdkHiddenSyntheticMainProbe ? "hidden_synthetic" : undefined,
            originRef: sdkHiddenSyntheticMainProbe ? "sdk_gateway_handshake" : undefined,
          },
          meAnnaTurnStartTimeoutMs,
        );
        const meAnnaResultAny =
          meAnnaResultRaw && typeof meAnnaResultRaw.status === "string"
            ? (meAnnaResultRaw as unknown as MeAnnaTurnStartResult)
            : null;
        if (meAnnaResultAny?.duplicateSuppressed) {
          const duplicateReplayTelemetry: GatewayTurnTelemetry = {
            ...baseTurnTelemetry,
            duplicateSuppressed: true,
            duplicateReason:
              typeof meAnnaResultAny.duplicateReason === "string" && meAnnaResultAny.duplicateReason.trim()
                ? meAnnaResultAny.duplicateReason.trim()
                : "same_telegram_message_id_replayed",
            hotPathFailureClass: "duplicate_replay_suppressed",
            hotPathFailureReason: `controller suppressed replay for telegram message ${wrappedTelegramMeta.messageId || "unknown"}`,
          };
          markTelegramDirectLaneFlag(sessionKey, {
            duplicateReplayDetectedAtMs: Date.now(),
          });
          await patchHotPathLatencyState(workspaceDir, duplicateReplayTelemetry);
          return;
        }
        meAnnaTurnId = typeof meAnnaResultAny?.turnId === "string" ? meAnnaResultAny.turnId.trim() : "";
        pendingTurnTelemetry = {
          ...baseTurnTelemetry,
          turnId: meAnnaTurnId,
          controllerTurnReadyAt: meAnnaTurnId ? nowIso() : "",
          controllerTurnStartAt:
            typeof (meAnnaResultAny as Record<string, unknown> | null)?.controllerTurnStartAt === "string"
              ? String((meAnnaResultAny as Record<string, unknown>).controllerTurnStartAt).trim()
              : "",
          backvoiceCompletedAt:
            typeof (meAnnaResultAny as Record<string, unknown> | null)?.backvoiceCompletedAt === "string"
              ? String((meAnnaResultAny as Record<string, unknown>).backvoiceCompletedAt).trim()
              : "",
          fastPathEligible:
            typeof (meAnnaResultAny as Record<string, unknown> | null)?.fastPathEligible === "boolean"
              ? Boolean((meAnnaResultAny as Record<string, unknown>).fastPathEligible)
              : false,
          fastPathReason:
            typeof (meAnnaResultAny as Record<string, unknown> | null)?.controllerTruthFamilyClass === "string"
              ? directSelfTruthFastpathClass(String((meAnnaResultAny as Record<string, unknown>).controllerTruthFamilyClass).trim())
              : typeof (meAnnaResultAny as Record<string, unknown> | null)?.fastpathClass === "string"
                ? String((meAnnaResultAny as Record<string, unknown>).fastpathClass).trim()
                : "",
          mainDirectTurnClass:
            typeof (meAnnaResultAny as Record<string, unknown> | null)?.mainDirectTurnClass === "string"
              ? String((meAnnaResultAny as Record<string, unknown>).mainDirectTurnClass).trim()
              : "",
        };
        const inlineTransportPolicy = normalizeTransportPolicy(meAnnaResultAny?.transportSessionPolicy);
        transportSessionPolicy = {
          ...inlineTransportPolicy,
        };
        const telegramDirectSessionCutover = shouldCutoverTelegramDirectSession({
          sessionKey,
          role: executivePlan?.role,
          bodySession,
          awarenessEvalPrompt,
          syntheticMainProbe: sdkHiddenSyntheticMainProbe,
          transportSessionEvidence,
          ordinaryMainSessionMaxRows: sdkRuntimeConfig.ordinaryMainSessionMaxRows,
          ordinaryMainSessionMaxBytes: sdkRuntimeConfig.ordinaryMainSessionMaxBytes,
          ordinaryMainProviderInputCeiling: sdkRuntimeConfig.ordinaryMainProviderInputCeiling,
        });
        if (telegramDirectSessionCutover.shouldCutover) {
          transportSessionPolicy = {
            ...transportSessionPolicy,
            sessionMode: "rotate_before_call",
            retryAfterRotate: 0,
            reason: telegramDirectSessionCutover.reason,
          };
        } else if (
          shouldFailOpenMainTelegramRotation({
            sessionKey,
            role: executivePlan?.role,
            sessionMode: transportSessionPolicy.sessionMode,
            bodySession,
            awarenessEvalPrompt,
            syntheticMainProbe: sdkHiddenSyntheticMainProbe,
          })
        ) {
          transportSessionPolicy = {
            ...transportSessionPolicy,
            sessionMode: "reuse",
            retryAfterRotate: 0,
            reason: "operator_visible_main_telegram_turn_fail_open_reuse",
          };
        }
        if (
          executivePlan?.role === "main" &&
          transportSessionPolicy.sessionMode === "rotate_before_call" &&
          sdkRuntimeConfig.ordinaryMainSessionRotationEnabled
        ) {
          const rotationMeta = await rotateMainTransportSession(
            workspaceDir,
            ctx?.agentId ?? "main",
            sessionKey,
            transportSessionEvidence,
            transportSessionPolicy.reason ?? "",
          );
          transportSessionEvidence = normalizeMainTransportEvidence({
            ...transportSessionEvidence,
            ...rotationMeta,
            transportSessionId: rotationMeta.postRotationTransportSessionId,
            sessionFileRowCount: 0,
            sessionFileByteSize: 0,
            lastObservedInputTokens: 0,
            lastObservedCacheRead: 0,
            rotationAttempted: true,
          });
          pendingTransportMeta = {
            ...rotationMeta,
            transportSessionId: rotationMeta.postRotationTransportSessionId,
            sessionFileRowCount: 0,
            sessionFileByteSize: 0,
            sourceMessageId: wrappedTelegramMeta.messageId,
            sourceMessageTimestamp: wrappedTelegramMeta.timestamp,
            gatewayIngressAt,
            gatewayHookStartedAt,
            controllerTurnStartAt: pendingTurnTelemetry.controllerTurnStartAt,
            controllerTurnReadyAt: pendingTurnTelemetry.controllerTurnReadyAt,
            backvoiceCompletedAt: pendingTurnTelemetry.backvoiceCompletedAt,
            postControllerFetchStartedAt: pendingTurnTelemetry.postControllerFetchStartedAt,
            postControllerFetchCompletedAt: pendingTurnTelemetry.postControllerFetchCompletedAt,
            fastPathEligible: pendingTurnTelemetry.fastPathEligible,
            fastPathReason: pendingTurnTelemetry.fastPathReason,
            turnSelfPacketHash: transportSessionPolicy.turnSelfPacketHash,
            routeFamily: transportSessionPolicy.routeFamily,
            consultClass: transportSessionPolicy.consultClass,
            consultTarget: transportSessionPolicy.consultTarget,
            selfTurnFacet: transportSessionPolicy.selfTurnFacet,
            activeReferentId: transportSessionPolicy.activeReferentId,
            activeReferentKind: transportSessionPolicy.activeReferentKind,
            renderPermissionClass: transportSessionPolicy.renderPermissionClass,
            selfAnswerSurfaceClass: transportSessionPolicy.selfAnswerSurfaceClass,
            selfAnswerSurfaceId: transportSessionPolicy.selfAnswerSurfaceId,
            selfAnswerSurfaceSummary: transportSessionPolicy.selfAnswerSurfaceSummary,
            controllerTruthFamilyClass: transportSessionPolicy.controllerTruthFamilyClass,
            mainDirectTurnClass: pendingTurnTelemetry.mainDirectTurnClass,
          };
        } else if (executivePlan?.role === "main") {
          pendingTransportMeta = {
            transportSessionId: transportSessionEvidence.transportSessionId,
            transportSessionAction:
              transportSessionPolicy.sessionMode === "fail_closed"
                ? "fail_closed"
                : transportSessionPolicy.sessionMode === "rotate_before_call"
                  ? "rotate_retry"
                  : "reuse",
            sessionFileRowCount: transportSessionEvidence.sessionFileRowCount,
            sessionFileByteSize: transportSessionEvidence.sessionFileByteSize,
            preRotationObservedInputTokens: transportSessionEvidence.lastObservedInputTokens,
            preRotationObservedCacheRead: transportSessionEvidence.lastObservedCacheRead,
            sourceMessageId: wrappedTelegramMeta.messageId,
            sourceMessageTimestamp: wrappedTelegramMeta.timestamp,
            gatewayIngressAt,
            gatewayHookStartedAt,
            controllerTurnStartAt: pendingTurnTelemetry.controllerTurnStartAt,
            controllerTurnReadyAt: pendingTurnTelemetry.controllerTurnReadyAt,
            backvoiceCompletedAt: pendingTurnTelemetry.backvoiceCompletedAt,
            postControllerFetchStartedAt: pendingTurnTelemetry.postControllerFetchStartedAt,
            postControllerFetchCompletedAt: pendingTurnTelemetry.postControllerFetchCompletedAt,
            fastPathEligible: pendingTurnTelemetry.fastPathEligible,
            fastPathReason: pendingTurnTelemetry.fastPathReason,
            turnSelfPacketHash: transportSessionPolicy.turnSelfPacketHash,
            routeFamily: transportSessionPolicy.routeFamily,
            consultClass: transportSessionPolicy.consultClass,
            consultTarget: transportSessionPolicy.consultTarget,
            selfTurnFacet: transportSessionPolicy.selfTurnFacet,
            activeReferentId: transportSessionPolicy.activeReferentId,
            activeReferentKind: transportSessionPolicy.activeReferentKind,
            renderPermissionClass: transportSessionPolicy.renderPermissionClass,
            selfAnswerSurfaceClass: transportSessionPolicy.selfAnswerSurfaceClass,
            selfAnswerSurfaceId: transportSessionPolicy.selfAnswerSurfaceId,
            selfAnswerSurfaceSummary: transportSessionPolicy.selfAnswerSurfaceSummary,
            controllerTruthFamilyClass: transportSessionPolicy.controllerTruthFamilyClass,
            mainDirectTurnClass: pendingTurnTelemetry.mainDirectTurnClass,
          };
        }
        const meAnnaResult =
          meAnnaResultAny?.status && meAnnaResultAny.status.toUpperCase() !== "FAIL"
            ? meAnnaResultAny
            : null;
        const inlineFinalVisibleContractText = finalVisibleOutputContractText(
          (meAnnaResultAny as Record<string, unknown> | null)?.finalVisibleOutputSourceContract,
        );
        if (inlineFinalVisibleContractText) {
          meAnnaFinalVisibleContractReply = inlineFinalVisibleContractText;
        }
        const inlineControllerReplyOnly =
          inlineFinalVisibleContractText ||
          (typeof meAnnaResultAny?.controllerReplyOnly === "string" ? meAnnaResultAny.controllerReplyOnly.trim() : "");
        if (inlineControllerReplyOnly) {
          meAnnaControllerReplyOnly = inlineControllerReplyOnly;
          meAnnaContext = meAnnaControllerReplyOnly;
        }
        const directReplyText =
          typeof (meAnnaResultAny as Record<string, unknown> | null)?.directReplyText === "string"
            ? String((meAnnaResultAny as Record<string, unknown>).directReplyText).trim()
            : "";
        const directReplyFastPathEligible =
          shouldSkipTargetedSelfControllerFollowups({
            transportPolicy: transportSessionPolicy,
            fastPathEligible: pendingTurnTelemetry.fastPathEligible,
            directReplyText,
            controllerReplyOnly: inlineControllerReplyOnly,
            directTelegramChatId,
            wantsDepth,
            mainDirectTurnClass: pendingTurnTelemetry.mainDirectTurnClass,
        });
        if (directReplyFastPathEligible) {
          meAnnaControllerReplyOnly = meAnnaFinalVisibleContractReply || directReplyText || inlineControllerReplyOnly;
          meAnnaContext = "";
          meAnnaInlineReplyPrefix = "";
          preserveOriginalUserPrompt = true;
          pendingTurnTelemetry.fastPathUsed = true;
          pendingTurnTelemetry.fastPathReason =
            directSelfTruthFastpathClass(transportSessionPolicy.controllerTruthFamilyClass) ||
            pendingTurnTelemetry.fastPathReason ||
            "controller_truth_self_direct_reply";
        }
        if (
          !meAnnaControllerReplyOnly &&
          typeof meAnnaResultAny?.context === "string" &&
          meAnnaResultAny.context.trim()
        ) {
          meAnnaContext = meAnnaResultAny.context.trim();
        }
        if (meAnnaResult?.status && meAnnaResult.status.toUpperCase() !== "FAIL") {
          let meAnnaTurnState: MeAnnaTurnStateBundle | null = null;
          let meAnnaDebugContext: MeAnnaDebugContextBundle | null = null;
          const inlineMeAnnaFinalVisibleContractText = finalVisibleOutputContractText(
            meAnnaResult.finalVisibleOutputSourceContract,
          );
          if (inlineMeAnnaFinalVisibleContractText) {
            meAnnaFinalVisibleContractReply = inlineMeAnnaFinalVisibleContractText;
          }
          const inlineMeAnnaControllerReplyOnly =
            inlineMeAnnaFinalVisibleContractText ||
            (typeof meAnnaResult.controllerReplyOnly === "string" ? meAnnaResult.controllerReplyOnly.trim() : "");
          const inlineMeAnnaContext = typeof meAnnaResult.context === "string" ? meAnnaResult.context.trim() : "";
          const inlineMeAnnaReplyPrefix =
            typeof meAnnaResult.inlineReplyPrefix === "string" ? meAnnaResult.inlineReplyPrefix.trim() : "";
          if (meAnnaResult.turnId) {
            meAnnaTurn = meAnnaResult;
            meAnnaTurnBySession.set(sessionKey, meAnnaResult);
            const replayKeyForTurn = telegramDirectReplayKey(sessionKey, wrappedTelegramMeta.messageId);
            if (replayKeyForTurn) {
              telegramDirectReplayByKey.set(replayKeyForTurn, {
                sessionKey,
                sourceMessageId: wrappedTelegramMeta.messageId,
                turnId: meAnnaResult.turnId,
                seenAtMs: Date.now(),
                completed: false,
              });
            }
          } else {
            meAnnaTurnBySession.delete(sessionKey);
            pendingDurableSemanticAnswerBySession.delete(sessionKey);
            exactControllerReplyClampBySession.delete(sessionKey);
            finalVisibleContractDeliveryBySession.delete(sessionKey);
          }
          if (!directReplyFastPathEligible) {
            pendingTurnTelemetry.postControllerFetchStartedAt = nowIso();
            if (meAnnaResult.turnId) {
              const requireFinalVisibleContract =
                !inlineMeAnnaFinalVisibleContractText && !inlineMeAnnaControllerReplyOnly;
              const meAnnaTurnStateLoad = await loadMeAnnaTurnState(
                workspaceDir,
                meAnnaResult.turnId,
                requireFinalVisibleContract
                  ? DEFAULT_ME_ANNA_CTL_TURN_START_TIMEOUT_MS
                  : DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS,
                { requireFinalVisibleContract },
              );
              meAnnaTurnState = meAnnaTurnStateLoad.bundle;
              if (!pendingTurnTelemetry.hotPathFailureClass && meAnnaTurnStateLoad.failureClass) {
                pendingTurnTelemetry.hotPathFailureClass = meAnnaTurnStateLoad.failureClass;
                pendingTurnTelemetry.hotPathFailureReason = meAnnaTurnStateLoad.failureReason;
              }
            }
            transportSessionPolicy = {
              ...transportPolicyFromTurnStateBundle(meAnnaTurnState),
              ...inlineTransportPolicy,
            };
            if (
              meAnnaResult.turnId &&
              (isTargetedSelfTransportPolicy(transportSessionPolicy) ||
                !inlineMeAnnaContext ||
                (!inlineMeAnnaControllerReplyOnly && !inlineMeAnnaReplyPrefix))
            ) {
              const meAnnaDebugContextLoad = await loadMeAnnaDebugContext(
                workspaceDir,
                meAnnaResult.turnId,
                DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS,
              );
              meAnnaDebugContext = meAnnaDebugContextLoad.bundle;
              if (!pendingTurnTelemetry.hotPathFailureClass && meAnnaDebugContextLoad.failureClass) {
                pendingTurnTelemetry.hotPathFailureClass = meAnnaDebugContextLoad.failureClass;
                pendingTurnTelemetry.hotPathFailureReason = meAnnaDebugContextLoad.failureReason;
              }
            }
            pendingTurnTelemetry.postControllerFetchCompletedAt = nowIso();
          }
          const backfilledTurnStart = resolveTurnStartSelfBackfill({
            inlineTransportSessionPolicy: meAnnaResult.transportSessionPolicy,
            turnState: meAnnaTurnState,
            debugContext: meAnnaDebugContext,
            inlineContext: preserveOriginalUserPrompt ? "" : inlineMeAnnaContext,
            inlineControllerReplyOnly: inlineMeAnnaControllerReplyOnly,
            inlineReplyPrefix: inlineMeAnnaReplyPrefix,
          });
          transportSessionPolicy = backfilledTurnStart.transportSessionPolicy;
          meAnnaControllerReplyOnly = backfilledTurnStart.meAnnaControllerReplyOnly;
          meAnnaInlineReplyPrefix = backfilledTurnStart.meAnnaInlineReplyPrefix;
          meAnnaContext = backfilledTurnStart.meAnnaContext;
          const persistedFinalVisibleContractText = finalVisibleOutputContractText(
            meAnnaTurnState?.finalVisibleOutputSourceContract,
          );
          if (inlineMeAnnaFinalVisibleContractText || persistedFinalVisibleContractText) {
            meAnnaFinalVisibleContractReply = inlineMeAnnaFinalVisibleContractText || persistedFinalVisibleContractText;
            meAnnaControllerReplyOnly = meAnnaFinalVisibleContractReply;
            meAnnaContext = meAnnaFinalVisibleContractReply;
            meAnnaInlineReplyPrefix = "";
            rememberFinalVisibleContractDelivery(sessionKey, meAnnaResult.turnId, meAnnaFinalVisibleContractReply);
          }
          const meAnnaDispatches = Array.isArray(meAnnaResult.dispatches)
            ? meAnnaResult.dispatches
            : Array.isArray(meAnnaTurnState?.dispatches)
              ? meAnnaTurnState.dispatches
              : [];
          const meAnnaCommitments = Array.isArray(meAnnaResult.commitments)
            ? meAnnaResult.commitments
            : Array.isArray(meAnnaTurnState?.commitments)
              ? meAnnaTurnState.commitments
              : [];
          const meAnnaRecovery =
            meAnnaResult.recovery && typeof meAnnaResult.recovery === "object"
              ? meAnnaResult.recovery
              : meAnnaTurnState?.recovery && typeof meAnnaTurnState.recovery === "object"
                ? meAnnaTurnState.recovery
                : undefined;
          const meAnnaPlan =
            meAnnaResult.plan && typeof meAnnaResult.plan === "object"
              ? meAnnaResult.plan
              : meAnnaTurnState?.plan && typeof meAnnaTurnState.plan === "object"
                ? meAnnaTurnState.plan
                : undefined;
          meAnnaSummary = {
            authorityClass: meAnnaPlan?.authorityClass || meAnnaResult.authorityClass || "",
            verificationState: meAnnaPlan?.verificationState || meAnnaResult.verificationState || "",
            nextAction: meAnnaPlan?.nextAction || meAnnaResult.nextAction || undefined,
            dispatches: meAnnaDispatches,
            commitmentsPreview: meAnnaCommitments
              .map((item) => {
                const title = typeof item?.title === "string" ? item.title.trim() : "";
                const nextAction = typeof item?.nextAction === "string" ? item.nextAction.trim() : "";
                return title ? `${title}${nextAction ? ` -> ${nextAction}` : ""}` : "";
              })
              .filter(Boolean)
              .slice(0, 4),
            recoverySummary: typeof meAnnaRecovery?.summary === "string" ? meAnnaRecovery.summary : undefined,
            provider: meAnnaResult.provider || meAnnaTurnState?.provider,
            winner: meAnnaResult.winner || meAnnaTurnState?.winner,
            promotionState: meAnnaResult.promotionState || meAnnaTurnState?.promotionState,
            shadow: typeof meAnnaResult.shadow === "boolean" ? meAnnaResult.shadow : meAnnaTurnState?.shadow,
          };

          const backvoiceDispatch = meAnnaDispatches.find((item) => item?.kind === "backvoice");
          if (
            executivePlan &&
            executivePlan.role === "main" &&
            backvoiceDispatch &&
            backvoiceDispatch.status === "pass" &&
            Array.isArray(backvoiceDispatch.evidencePaths) &&
            backvoiceDispatch.evidencePaths.length > 0
          ) {
            const decision = extractBackvoiceDecision(
              [backvoiceDispatch.preview, ...(Array.isArray(backvoiceDispatch.detailLines) ? backvoiceDispatch.detailLines : [])]
                .filter(Boolean)
                .join("\n"),
            );
            executivePlan.backvoice.status = decision ? "satisfied" : "consulted";
            executivePlan.backvoice.source = backvoiceDispatch.source || "me_anna_ctl.turn-start";
            executivePlan.backvoice.consultedAt = executivePlan.backvoice.consultedAt ?? nowIso();
            executivePlan.backvoice.decision = decision || executivePlan.backvoice.decision;
            executivePlan.backvoice.lastFocusHash = executivePlan.focusHash || executivePlan.backvoice.lastFocusHash;
            executivePlan.backvoice.evidence = compactExecutiveTail(
              [...(executivePlan.backvoice.evidence ?? []), ...backvoiceDispatch.evidencePaths],
              4,
              96,
            );
          }
        } else {
          const lifecyclePendingTurn =
            !bodySession && executivePlan?.role === "main"
              ? await loadPendingMainTurnFromLifecycle(workspaceDir, sessionKey, {
                  notBeforeIso: gatewayHookStartedAt,
                  maxAgeMs: PENDING_LIFECYCLE_TURN_BACKFILL_MAX_AGE_MS,
                })
              : null;
          const lifecycleTurnStateLoad =
            lifecyclePendingTurn?.turnId
              ? await loadMeAnnaTurnState(workspaceDir, lifecyclePendingTurn.turnId, DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS)
              : { bundle: null, source: "none" as const };
          const lifecycleTurnState = lifecycleTurnStateLoad.bundle;
          const lifecycleTransportPolicy = transportPolicyFromTurnStateBundle(lifecycleTurnState);
          if (!pendingTurnTelemetry.hotPathFailureClass && lifecycleTurnStateLoad.failureClass) {
            pendingTurnTelemetry.hotPathFailureClass = lifecycleTurnStateLoad.failureClass;
            pendingTurnTelemetry.hotPathFailureReason = lifecycleTurnStateLoad.failureReason;
          }
          const lifecycleDebugContextLoad =
            lifecyclePendingTurn?.turnId &&
            (isTargetedSelfTransportPolicy(lifecycleTransportPolicy) ||
              Boolean(firstNonEmptyTrimmedString(lifecycleTurnState?.controllerReplyOnly)))
              ? await loadMeAnnaDebugContext(workspaceDir, lifecyclePendingTurn.turnId, DEFAULT_ME_ANNA_CTL_FOLLOWUP_TIMEOUT_MS)
              : { bundle: null, source: "none" as const };
          const lifecycleDebugContext = lifecycleDebugContextLoad.bundle;
          if (!pendingTurnTelemetry.hotPathFailureClass && lifecycleDebugContextLoad.failureClass) {
            pendingTurnTelemetry.hotPathFailureClass = lifecycleDebugContextLoad.failureClass;
            pendingTurnTelemetry.hotPathFailureReason = lifecycleDebugContextLoad.failureReason;
          }
          if (lifecyclePendingTurn?.turnId && (Object.keys(lifecycleTransportPolicy).length > 0 || lifecycleDebugContext)) {
            const lifecycleBackfill = resolveTurnStartSelfBackfill({
              inlineTransportSessionPolicy: {},
              turnState: lifecycleTurnState,
              debugContext: lifecycleDebugContext,
              inlineContext: "",
              inlineControllerReplyOnly: "",
              inlineReplyPrefix: "",
            });
            transportSessionPolicy = lifecycleBackfill.transportSessionPolicy;
            meAnnaControllerReplyOnly = lifecycleBackfill.meAnnaControllerReplyOnly;
            meAnnaInlineReplyPrefix = lifecycleBackfill.meAnnaInlineReplyPrefix;
            meAnnaContext = lifecycleBackfill.meAnnaContext;
            meAnnaTurn = {
              status: "PASS",
              turnId: lifecyclePendingTurn.turnId,
              sessionKey: lifecyclePendingTurn.sessionKey,
              authorityClass: lifecyclePendingTurn.authorityClass,
              verificationState: lifecyclePendingTurn.verificationState,
            } as MeAnnaTurnStartResult;
            meAnnaTurnBySession.set(sessionKey, meAnnaTurn);
            if (executivePlan?.role === "main") {
              pendingTransportMeta = {
                transportSessionId: transportSessionEvidence.transportSessionId,
                transportSessionAction:
                  transportSessionPolicy.sessionMode === "fail_closed"
                    ? "fail_closed"
                    : transportSessionPolicy.sessionMode === "rotate_before_call"
                      ? "rotate_retry"
                      : "reuse",
                sessionFileRowCount: transportSessionEvidence.sessionFileRowCount,
                sessionFileByteSize: transportSessionEvidence.sessionFileByteSize,
                preRotationObservedInputTokens: transportSessionEvidence.lastObservedInputTokens,
                preRotationObservedCacheRead: transportSessionEvidence.lastObservedCacheRead,
                turnSelfPacketHash: transportSessionPolicy.turnSelfPacketHash,
                routeFamily: transportSessionPolicy.routeFamily,
                consultClass: transportSessionPolicy.consultClass,
                consultTarget: transportSessionPolicy.consultTarget,
                selfTurnFacet: transportSessionPolicy.selfTurnFacet,
                activeReferentId: transportSessionPolicy.activeReferentId,
                activeReferentKind: transportSessionPolicy.activeReferentKind,
                renderPermissionClass: transportSessionPolicy.renderPermissionClass,
                selfAnswerSurfaceClass: transportSessionPolicy.selfAnswerSurfaceClass,
                selfAnswerSurfaceId: transportSessionPolicy.selfAnswerSurfaceId,
                selfAnswerSurfaceSummary: transportSessionPolicy.selfAnswerSurfaceSummary,
              };
            }
          } else if (meAnnaResultAny?.turnId && meAnnaControllerReplyOnly) {
            meAnnaTurn = meAnnaResultAny;
            meAnnaTurnBySession.set(sessionKey, meAnnaResultAny);
          } else {
            meAnnaTurnBySession.delete(sessionKey);
            pendingDurableSemanticAnswerBySession.delete(sessionKey);
            exactControllerReplyClampBySession.delete(sessionKey);
            blockedToolEventsBySession.delete(sessionKey);
            const ordinaryTurnUnavailableContext = buildOrdinaryTurnUnavailableContextFromRoute(query, routeTurn, executivePlan);
            if (!meAnnaContext && ordinaryTurnUnavailableContext) {
              meAnnaContext = ordinaryTurnUnavailableContext;
            }
            if (meAnnaResultRaw?.reason) {
              const failureInfo = classifyMeAnnaCtlFailureReason(String(meAnnaResultRaw.reason));
              if (failureInfo.failureClass) {
                pendingTurnTelemetry.hotPathFailureClass = pendingTurnTelemetry.hotPathFailureClass || failureInfo.failureClass;
                pendingTurnTelemetry.hotPathFailureReason = pendingTurnTelemetry.hotPathFailureReason || failureInfo.failureReason;
              }
            api.logger?.debug?.(`[brain-autorecall] me_anna turn-start unavailable: ${String(meAnnaResultRaw.reason)}`);
          }
        }
        rememberExactControllerReplyClamp(
          sessionKey,
            meAnnaTurn?.turnId,
            meAnnaFinalVisibleContractReply || meAnnaControllerReplyOnly,
            transportSessionPolicy.mainDirectTurnClass ||
              meAnnaTurn?.mainDirectTurnClass ||
              pendingTurnTelemetry.mainDirectTurnClass,
            transportSessionPolicy,
            Boolean(meAnnaFinalVisibleContractReply),
          );
          rememberFinalVisibleContractDelivery(
            sessionKey,
            meAnnaTurn?.turnId,
            meAnnaFinalVisibleContractReply || meAnnaControllerReplyOnly,
          );
          if (exactControllerReplyClampForSession(sessionKey)) {
            api.logger?.info?.(
              `[brain-autorecall] exact controller reply clamp armed for session ${sessionKey} turn=${meAnnaTurn?.turnId || "unknown"}`,
            );
          }
        }
        if (executivePlan?.role === "main" && Object.keys(pendingTransportMeta).length > 0) {
          pendingTransportMeta = {
            ...pendingTransportMeta,
            sourceMessageId: wrappedTelegramMeta.messageId,
            sourceMessageTimestamp: wrappedTelegramMeta.timestamp,
            gatewayIngressAt,
            gatewayHookStartedAt,
            controllerTurnStartAt: pendingTurnTelemetry?.controllerTurnStartAt,
            controllerTurnReadyAt: pendingTurnTelemetry?.controllerTurnReadyAt,
            backvoiceCompletedAt: pendingTurnTelemetry?.backvoiceCompletedAt,
            postControllerFetchStartedAt: pendingTurnTelemetry?.postControllerFetchStartedAt,
            postControllerFetchCompletedAt: pendingTurnTelemetry?.postControllerFetchCompletedAt,
            fastPathEligible: pendingTurnTelemetry?.fastPathEligible,
            fastPathUsed: pendingTurnTelemetry?.fastPathUsed,
            fastPathReason: pendingTurnTelemetry?.fastPathReason,
            recallQueryClass: controllerRecallQueryClass || pendingTransportMeta.recallQueryClass,
            recallConfidenceClass: controllerRecallConfidenceClass || pendingTransportMeta.recallConfidenceClass,
            historyRecallAvailable,
            historyRecallSufficient,
            historyRecallFallbackAllowed,
            historyRecallFailureReason: historyRecallFailureReason || pendingTransportMeta.historyRecallFailureReason,
            historyRecallProvenanceClass:
              controllerHistoryRecallProvenanceClass || pendingTransportMeta.historyRecallProvenanceClass,
            historyRecallContext: historyRecallContext || pendingTransportMeta.historyRecallContext,
            durableSemanticRecallContext:
              durableSemanticRecallContext || pendingTransportMeta.durableSemanticRecallContext,
            recallBindSummary: controllerRecallBindSummary || pendingTransportMeta.recallBindSummary,
            historyRecallQuestionRows:
              controllerHistoryRecallQuestionRows.length > 0
                ? controllerHistoryRecallQuestionRows
                : pendingTransportMeta.historyRecallQuestionRows,
            historyRecallPriorAnswerCandidates:
              controllerHistoryRecallPriorAnswerCandidates.length > 0
                ? controllerHistoryRecallPriorAnswerCandidates
                : pendingTransportMeta.historyRecallPriorAnswerCandidates,
          };
          pendingTransportMetaBySession.set(sessionKey, pendingTransportMeta);
        }
        if (directTelegramChatId && meAnnaTurnId) {
          pendingTelegramSendByChatId.set(directTelegramChatId, {
            sessionKey,
            turnId: meAnnaTurnId,
            exactControllerReplyOnly: exactControllerReplyClampForSession(sessionKey) || undefined,
          });
        }
      } catch (err) {
        meAnnaTurnBySession.delete(sessionKey);
        pendingDurableSemanticAnswerBySession.delete(sessionKey);
        exactControllerReplyClampBySession.delete(sessionKey);
        finalVisibleContractDeliveryBySession.delete(sessionKey);
        blockedToolEventsBySession.delete(sessionKey);
        pendingTransportMetaBySession.delete(sessionKey);
        const failureTelemetry: GatewayTurnTelemetry = {
          ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? baseTurnTelemetry),
          hotPathFailureClass: "me_anna_turn_start_failed",
          hotPathFailureReason: String(err),
        };
        gatewayTurnTelemetryBySession.set(sessionKey, failureTelemetry);
        api.logger?.debug?.(`[brain-autorecall] me_anna turn-start failed: ${String(err)}`);
      }
      const markGatewayPromptReady = async () => {
        const readyAt = nowIso();
        if (executivePlan?.role === "main" && Object.keys(pendingTransportMeta).length > 0) {
          pendingTransportMeta = {
            ...pendingTransportMeta,
            gatewayPromptReadyAt: readyAt,
          };
          pendingTransportMetaBySession.set(sessionKey, pendingTransportMeta);
        }
        if (meAnnaTurn?.turnId && pendingTurnTelemetry) {
          pendingTurnTelemetry = {
            ...pendingTurnTelemetry,
            turnId: meAnnaTurn.turnId,
            gatewayPromptReadyAt: readyAt,
          };
          gatewayTurnTelemetryBySession.set(sessionKey, pendingTurnTelemetry);
          await patchTurnTelemetry(workspaceDir, meAnnaTurn.turnId, pendingTurnTelemetry);
        }
      };
      if (meAnnaFinalVisibleContractReply) {
        await markGatewayPromptReady();
        const replyOverrideMarker = buildExactReplyOverrideMarker(meAnnaFinalVisibleContractReply);
        // Phase 14g: immutable controller speech is already finalized; do not build ordinary-hot outer context.
        return {
          prependSystemContext: replyOverrideMarker,
          systemPrompt: "Deliver the ME-ANNA final visible output contract exactly.",
          replyOverrideText: meAnnaFinalVisibleContractReply,
          forcedFirstReplyLine: undefined,
        };
      }
      const baselineThresholds = resolveSignatureThresholds(rawCfg);
      const autoTuneEnabled =
        typeof rawCfg.autoTuneEnabled === "boolean" ? rawCfg.autoTuneEnabled : DEFAULT_AUTOTUNE_ENABLED;
      const autoTuneCanaryPercent = clampInt(
        rawCfg.autoTuneCanaryPercent,
        1,
        100,
        DEFAULT_AUTOTUNE_CANARY_PERCENT,
      );
      const tuneSeed = sessionKey === "__no_session__" ? `${sessionKey}:${hashPromptForLog(query)}` : sessionKey;
      let sessionTuneContext: SessionPolicyTuneContext = {
        stage: "shadow",
        variant: "control",
        appliedThresholds: cloneThresholds(baselineThresholds),
        baselineThresholds: cloneThresholds(baselineThresholds),
      };
      if (autoTuneEnabled) {
        try {
          const tunerState = await loadPolicyTunerState(workspaceDir, baselineThresholds);
          const variant = selectAutoTuneVariant(tunerState.stage, autoTuneCanaryPercent, tuneSeed);
          const appliedThresholds = resolveAutoTuneVariantThresholds(
            variant,
            baselineThresholds,
            tunerState.candidateThresholds,
            tunerState.activeThresholds,
          );
          sessionTuneContext = {
            stage: tunerState.stage,
            variant,
            appliedThresholds,
            baselineThresholds: cloneThresholds(baselineThresholds),
            recommendationConfidence: tunerState.recommendation?.confidence,
            recommendationReason: tunerState.recommendation?.reason,
          };
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] phase8 tune context load failed: ${String(err)}`);
        }
      }
      policyThresholdsBySession.set(sessionKey, cloneThresholds(sessionTuneContext.appliedThresholds));
      policyTuneContextBySession.set(sessionKey, sessionTuneContext);
      let policyContext = "";

      if (errorLearningEnabled && errorPolicyContextMax > 0) {
        try {
          const signatureState = await loadSignatureState(workspaceDir);
          activePolicyBySession.set(sessionKey, signatureState.entries);
          const contextEntries = selectPolicyContextEntries(signatureState, query, errorPolicyContextMax);
          policyContext = formatPolicyContext(contextEntries, Math.max(280, Math.min(1800, Math.floor(maxChars * 0.6))));
        } catch (err) {
          activePolicyBySession.delete(sessionKey);
          api.logger?.debug?.(`[brain-autorecall] policy context load failed: ${String(err)}`);
        }
      } else {
        activePolicyBySession.delete(sessionKey);
      }

      let preflightRecallQueryClass = "";
      let preflightShouldBindRecall = false;
      let preflightExplicitForensicsRequested = false;
      let preflightHistoryRecallFallbackAllowed = false;
      if (
        executivePlan?.role === "main" &&
        !awarenessEvalPrompt &&
        directTurnInterpretation
      ) {
        const directTurnInterpretationParsed = directTurnInterpretation as Record<string, unknown>;
        preflightRecallQueryClass =
          typeof directTurnInterpretationParsed.recallQueryClass === "string"
            ? directTurnInterpretationParsed.recallQueryClass.trim()
            : "";
        preflightShouldBindRecall =
          typeof directTurnInterpretationParsed.shouldBindRecall === "boolean"
            ? directTurnInterpretationParsed.shouldBindRecall
            : false;
        preflightExplicitForensicsRequested =
          typeof directTurnInterpretationParsed.explicitForensicsRequested === "boolean"
            ? directTurnInterpretationParsed.explicitForensicsRequested
            : false;
        preflightHistoryRecallFallbackAllowed =
          typeof directTurnInterpretationParsed.historyRecallFallbackAllowed === "boolean"
            ? directTurnInterpretationParsed.historyRecallFallbackAllowed
            : false;
      }
      if (
        executivePlan?.role === "main" &&
        !awarenessEvalPrompt &&
        ((transportSessionPolicy?.contextProfile ?? "ordinary_hot").trim() === "ordinary_hot")
      ) {
        try {
          if (!preflightRecallQueryClass) {
            const recallFamilyRaw = await runMeAnnaCtlCommand(
              workspaceDir,
              "recall-family-review",
              {
                promptText: query,
                promptFlags: {
                  sessionKey,
                  messageId: wrappedTelegramMeta.messageId,
                  directTurnInterpretation: directTurnInterpretation ?? undefined,
                },
              },
              DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
            );
            preflightRecallQueryClass =
              recallFamilyRaw && typeof recallFamilyRaw.recallQueryClass === "string"
                ? recallFamilyRaw.recallQueryClass.trim()
                : "";
            preflightShouldBindRecall =
              recallFamilyRaw && typeof recallFamilyRaw.shouldBindRecall === "boolean"
                ? recallFamilyRaw.shouldBindRecall
                : false;
            preflightExplicitForensicsRequested =
              recallFamilyRaw && typeof recallFamilyRaw.explicitForensicsRequested === "boolean"
                ? recallFamilyRaw.explicitForensicsRequested
                : false;
            preflightHistoryRecallFallbackAllowed =
              recallFamilyRaw && typeof recallFamilyRaw.historyRecallFallbackAllowed === "boolean"
                ? recallFamilyRaw.historyRecallFallbackAllowed
                : false;
          }
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] preflight recall-family review failed: ${String(err)}`);
        }
      }

      const vectorResults: SearchResult[] = [];
      try {
        const skipProactiveMemorySearch =
          (preflightRecallQueryClass === "history_archive" && !preflightHistoryRecallFallbackAllowed) ||
          preflightShouldBindRecall ||
          preflightRecallQueryClass === "controller_truth_only";
        if (!skipProactiveMemorySearch) {
          const tool = api.runtime?.tools?.createMemorySearchTool?.({
            config: api.config,
            agentSessionKey: ctx?.sessionKey,
          });
          if (tool) {
            const res = await tool.execute("brain-autorecall", {
              query,
              maxResults: Math.max(1, maxResults * 2),
              minScore,
            });
            const details = (res as any)?.details;
            const raw = Array.isArray(details?.results) ? details.results : [];
            for (const r of raw) {
              if (!r || typeof r.path !== "string") {
                continue;
              }
              vectorResults.push({
                path: r.path,
                startLine: r.startLine,
                endLine: r.endLine,
                score: r.score,
                snippet: r.snippet,
                source: r.source,
              });
            }
          }
        }
      } catch (err) {
        api.logger?.debug?.(`[brain-autorecall] memory_search tool failed: ${String(err)}`);
      }
      const indexExtraDirty = Array.from(pendingIndexDirtyGlobal);
      pendingIndexDirtyGlobal.clear();

      let brainIndex: BrainIndexV1 | null = null;
      let brainBacklinks: BacklinksV1 | null = null;
      let indexStats: RunLogDraft["index"] | undefined = undefined;
      try {
        const ensured = await ensureBrainIndex(
          {
            workspaceDir,
            reconcileMinutes: rawCfg.indexReconcileMinutes,
            maxDirtyPerRun: rawCfg.indexMaxDirtyPerRun,
            extraDirty: indexExtraDirty,
            fileLimit: rawCfg.indexFileLimit,
          },
          api.logger,
        );
        brainIndex = ensured.index;
        brainBacklinks = ensured.backlinks;
        indexStats = {
          changed: Boolean(ensured.changed),
          tookMs: typeof ensured.tookMs === "number" ? ensured.tookMs : 0,
          reconciled: Boolean((ensured as any).reconciled),
          dirtyProcessed: typeof (ensured as any).dirtyProcessed === "number" ? (ensured as any).dirtyProcessed : 0,
          dirtyRemaining: typeof (ensured as any).dirtyRemaining === "number" ? (ensured as any).dirtyRemaining : 0,
        };
      } catch (err) {
        api.logger?.debug?.(`[brain-autorecall] brain index ensure failed: ${String(err)}`);
      }

      const lexicalResults = shouldRunLexical(query) && brainIndex
        ? await lexicalSearch({
            query,
            workspaceDir,
            index: brainIndex,
            maxCandidates: rawCfg.lexicalMaxCandidates,
            maxReads: rawCfg.lexicalMaxReads,
          })
        : [];

      const seedMerged = mergeResults(vectorResults, lexicalResults);

      const graphEnabled = typeof rawCfg.graphEnabled === "boolean" ? rawCfg.graphEnabled : true;
      const graphHops = clampInt(rawCfg.graphHops, 0, 6, 2);
      const graphMaxNodes = clampInt(rawCfg.graphMaxNodes, 1, 200, maxResults);
      const graphNeedsDepth =
        typeof rawCfg.graphExpandChildrenOnExplain === "boolean"
          ? rawCfg.graphExpandChildrenOnExplain
            ? wantsDepth
            : true
          : wantsDepth;
      const graphSeeds = seedMerged.slice(0, Math.min(seedMerged.length, Math.max(8, Math.min(12, graphMaxNodes))));
      const graphResults = graphEnabled && brainIndex && brainBacklinks
        ? graphExpand({
            seeds: graphSeeds,
            index: brainIndex,
            backlinks: brainBacklinks,
            hops: graphHops,
            maxNodes: graphMaxNodes,
            needsDepth: graphNeedsDepth,
          })
        : [];

      const hebbianEnabled = typeof rawCfg.hebbianEnabled === "boolean" ? rawCfg.hebbianEnabled : DEFAULT_HEBBIAN_ENABLED;
      const hebbianHops = clampInt(rawCfg.hebbianHops, 0, 6, DEFAULT_HEBBIAN_HOPS);
      const hebbianMaxNodes = clampInt(rawCfg.hebbianMaxNodes, 1, 400, Math.max(maxResults, DEFAULT_HEBBIAN_MAX_NODES));
      const hebbianBoost = clampNumber(rawCfg.hebbianBoost, 0, 0.8, DEFAULT_HEBBIAN_BOOST);
      const hebbianHalfLifeDays = clampInt(
        rawCfg.hebbianDecayHalfLifeDays,
        1,
        365,
        DEFAULT_HEBBIAN_DECAY_HALFLIFE_DAYS,
      );
      let hebbianState: HebbianStateV1 | null = null;
      if (hebbianEnabled) {
        try {
          hebbianState = await loadHebbianState(workspaceDir);
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] hebbian state load failed: ${String(err)}`);
        }
      }
      const hebbianResults = hebbianEnabled && hebbianState
        ? hebbianExpand({
            seeds: graphSeeds,
            state: hebbianState,
            hops: hebbianHops,
            maxNodes: hebbianMaxNodes,
            halfLifeDays: hebbianHalfLifeDays,
          })
        : [];

      const structuralEnabled =
        typeof rawCfg.structuralEnabled === "boolean" ? rawCfg.structuralEnabled : DEFAULT_STRUCTURAL_ENABLED;
      const structuralHops = clampInt(rawCfg.structuralHops, 0, 6, DEFAULT_STRUCTURAL_HOPS);
      const structuralMaxNodes = clampInt(
        rawCfg.structuralMaxNodes,
        1,
        400,
        Math.max(maxResults, DEFAULT_STRUCTURAL_MAX_NODES),
      );
      const structuralBoost = clampNumber(rawCfg.structuralBoost, 0, 0.8, DEFAULT_STRUCTURAL_BOOST);
      const structuralHalfLifeDays = clampInt(
        rawCfg.structuralDecayHalfLifeDays,
        1,
        365,
        DEFAULT_STRUCTURAL_DECAY_HALFLIFE_DAYS,
      );
      const structuralShortHalfLifeDays = clampInt(
        rawCfg.structuralShortDecayHalfLifeDays,
        1,
        180,
        DEFAULT_STRUCTURAL_SHORT_DECAY_HALFLIFE_DAYS,
      );
      const structuralLongHalfLifeDaysRaw = clampInt(
        rawCfg.structuralLongDecayHalfLifeDays,
        7,
        720,
        DEFAULT_STRUCTURAL_LONG_DECAY_HALFLIFE_DAYS,
      );
      const structuralLongHalfLifeDays = Math.max(structuralShortHalfLifeDays + 1, structuralLongHalfLifeDaysRaw);
      const structuralDecayBlendLongWeight = clampNumber(
        rawCfg.structuralDecayBlendLongWeight,
        0.4,
        0.95,
        DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT,
      );
      const structuralHubGamma = clampNumber(rawCfg.structuralHubGamma, 0.2, 1.2, DEFAULT_STRUCTURAL_HUB_GAMMA);
      const structuralHubPenaltyMin = clampNumber(
        rawCfg.structuralHubPenaltyMin,
        0.05,
        0.95,
        DEFAULT_STRUCTURAL_HUB_PENALTY_MIN,
      );
      const structuralHubDominanceDegreeThreshold = clampInt(
        rawCfg.structuralHubDominanceDegreeThreshold,
        3,
        200,
        DEFAULT_STRUCTURAL_HUB_DOMINANCE_DEGREE_THRESHOLD,
      );
      const sqliteReadCanaryEnabled =
        typeof rawCfg.sqliteReadCanaryEnabled === "boolean"
          ? rawCfg.sqliteReadCanaryEnabled
          : DEFAULT_SQLITE_READ_CANARY_ENABLED;
      const sqliteReadCanaryPercent = clampInt(
        rawCfg.sqliteReadCanaryPercent,
        0,
        100,
        DEFAULT_SQLITE_READ_CANARY_PERCENT,
      );
      const sqliteReadFallbackOnZero =
        typeof rawCfg.sqliteReadFallbackOnZero === "boolean"
          ? rawCfg.sqliteReadFallbackOnZero
          : DEFAULT_SQLITE_READ_FALLBACK_ON_ZERO;
      const sqliteReadFallbackMinOverlap = clampNumber(
        rawCfg.sqliteReadFallbackMinOverlap,
        0,
        1,
        DEFAULT_SQLITE_READ_FALLBACK_MIN_OVERLAP,
      );
      const sqliteReadFallbackMaxRankDrift = clampNumber(
        rawCfg.sqliteReadFallbackMaxRankDrift,
        0,
        30,
        DEFAULT_SQLITE_READ_FALLBACK_MAX_RANK_DRIFT,
      );
      const sqliteReadFallbackMaxMissingCritical = clampInt(
        rawCfg.sqliteReadFallbackMaxMissingCritical,
        0,
        12,
        DEFAULT_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL,
      );
      const sqliteReadForceFallback = process.env.BRAIN_SQLITE_FORCE_FALLBACK === "1";
      const sqliteStateAuthority = resolveSqliteStateAuthorityMode(rawCfg);
      const sqliteStateMirrorJsonWrites = resolveSqliteStateMirrorJsonWrites(rawCfg);
      const sqliteStateReadFallbackToJson = resolveSqliteStateReadFallbackToJson(rawCfg);
      const sqliteStateWriteFallbackToJsonOnError = resolveSqliteStateWriteFallbackToJsonOnError(rawCfg);

      let structuralState: StructuralStateV1 | null = null;
      if (structuralEnabled) {
        try {
          structuralState = await loadStructuralState(workspaceDir, {
            authorityMode: sqliteStateAuthority,
            readFallbackToJson: sqliteStateReadFallbackToJson,
            logger: api.logger,
          });
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] structural state load failed: ${String(err)}`);
        }
      }

      const structuralQuerySeedSelection = structuralEnabled && structuralState
        ? selectStructuralSeedPathsFromQuery({
            query,
            state: structuralState,
            maxSeeds: Math.max(1, Math.min(2, structuralMaxNodes)),
            halfLifeDays: structuralHalfLifeDays,
            hubGamma: structuralHubGamma,
            hubPenaltyMin: structuralHubPenaltyMin,
          })
        : { seeds: [] as SearchResult[], explicitPaths: [] as string[] };
      const structuralQuerySeeds = structuralQuerySeedSelection.seeds;
      const structuralExplicitPathSet = new Set(structuralQuerySeedSelection.explicitPaths);
      const structuralSeeds = mergeResults(graphSeeds, structuralQuerySeeds);
      const structuralGraphSeedCount = countUniqueTrackableStructuralPaths(graphSeeds);
      const structuralQuerySeedCount = countUniqueTrackableStructuralPaths(structuralQuerySeeds);
      const structuralSeedCount = countUniqueTrackableStructuralPaths(structuralSeeds);

      const structuralJsonExpandStartedMs = Date.now();
      const structuralExpanded = structuralEnabled && structuralState
        ? structuralExpand({
            seeds: structuralSeeds,
            state: structuralState,
            hops: structuralHops,
            maxNodes: structuralMaxNodes,
            halfLifeDays: structuralHalfLifeDays,
            shortHalfLifeDays: structuralShortHalfLifeDays,
            longHalfLifeDays: structuralLongHalfLifeDays,
            blendLongWeight: structuralDecayBlendLongWeight,
            hubGamma: structuralHubGamma,
            hubPenaltyMin: structuralHubPenaltyMin,
            hubDominanceDegreeThreshold: structuralHubDominanceDegreeThreshold,
            explicitPathSet: structuralExplicitPathSet,
          })
        : {
            results: [] as SearchResult[],
            diagnostics: defaultStructuralRecallDiagnostics(structuralEnabled ? "no_structural_state" : "disabled"),
          };
      const structuralJsonExpandMs = Date.now() - structuralJsonExpandStartedMs;
      let structuralSqliteExpandMs = 0;
      let structuralSqliteSeedCount = 0;
      let structuralSqliteQuerySeedCount = 0;
      let structuralSqliteDiagnostics = defaultStructuralRecallDiagnostics("not_run");
      let structuralSqliteSeedPaths = [] as string[];
      let structuralSqliteStateNodeCount = 0;
      let structuralSqliteStateEdgeCount = 0;

      let structuralResults = structuralExpanded.results;
      let structuralDiagnostics = structuralExpanded.diagnostics;
      let structuralShadowParity = defaultStructuralShadowParityMetrics();
      let structuralReadMode = "json_primary";
      let structuralReadFallbackReason = "";
      let structuralReadCanarySelected = false;
      let structuralCanaryBucket = -1;

      const structuralCanarySeed = sessionKey === "__no_session__" ? `${sessionKey}:${hashPromptForLog(query)}` : sessionKey;
      const structuralCanaryEligible =
        structuralEnabled && sqliteReadCanaryEnabled && sqliteReadCanaryPercent > 0 && structuralSeedCount > 0;
      if (structuralCanaryEligible) {
        structuralCanaryBucket = autoTuneSeedBucket(structuralCanarySeed);
        structuralReadCanarySelected = structuralCanaryBucket < sqliteReadCanaryPercent;
      }

      if (structuralEnabled && structuralSeedCount > 0) {
        try {
          if (!isCommandAvailableCached("sqlite3")) {
            structuralShadowParity.error = "sqlite3_cli_unavailable";
            structuralSqliteDiagnostics = defaultStructuralRecallDiagnostics("sqlite3_cli_unavailable");
            if (structuralReadCanarySelected) {
              structuralReadMode = "json_fallback";
              structuralReadFallbackReason = "sqlite3_cli_unavailable";
            }
          } else {
            const sqliteStructuralLoad = await loadStructuralStateFromSqliteShadow(workspaceDir);
            structuralSqliteStateNodeCount = sqliteStructuralLoad.loadedNodeCount;
            structuralSqliteStateEdgeCount = sqliteStructuralLoad.loadedEdgeCount;
            const sqliteStructuralState =
              !sqliteStructuralLoad.partial && sqliteStructuralLoad.state ? sqliteStructuralLoad.state : null;
            if (!sqliteStructuralState) {
              structuralShadowParity.error = sqliteStructuralLoad.error ?? "sqlite_shadow_state_unavailable";
              structuralSqliteDiagnostics = defaultStructuralRecallDiagnostics(structuralShadowParity.error);
              if (structuralReadCanarySelected) {
                structuralReadMode = "json_fallback";
                structuralReadFallbackReason = structuralShadowParity.error;
              }
            } else {
              const sqliteExpandStartedMs = Date.now();
              const sqliteStructuralQuerySeedSelection = selectStructuralSeedPathsFromQuery({
                query,
                state: sqliteStructuralState,
                maxSeeds: Math.max(1, Math.min(2, structuralMaxNodes)),
                halfLifeDays: structuralHalfLifeDays,
                hubGamma: structuralHubGamma,
                hubPenaltyMin: structuralHubPenaltyMin,
              });
              const sqliteStructuralExplicitPathSet = new Set(sqliteStructuralQuerySeedSelection.explicitPaths);
              const sqliteStructuralSeeds = mergeResults(graphSeeds, sqliteStructuralQuerySeedSelection.seeds);
              structuralSqliteQuerySeedCount = countUniqueTrackableStructuralPaths(sqliteStructuralQuerySeedSelection.seeds);
              structuralSqliteSeedCount = countUniqueTrackableStructuralPaths(sqliteStructuralSeeds);
              structuralSqliteSeedPaths = normalizeTrackableRecallPaths(sqliteStructuralSeeds, 5);
              const sqliteExpanded = structuralExpand({
                seeds: sqliteStructuralSeeds,
                state: sqliteStructuralState,
                hops: structuralHops,
                maxNodes: structuralMaxNodes,
                halfLifeDays: structuralHalfLifeDays,
                shortHalfLifeDays: structuralShortHalfLifeDays,
                longHalfLifeDays: structuralLongHalfLifeDays,
                blendLongWeight: structuralDecayBlendLongWeight,
                hubGamma: structuralHubGamma,
                hubPenaltyMin: structuralHubPenaltyMin,
                hubDominanceDegreeThreshold: structuralHubDominanceDegreeThreshold,
                explicitPathSet: sqliteStructuralExplicitPathSet,
              });
              structuralSqliteExpandMs = Date.now() - sqliteExpandStartedMs;
              structuralSqliteDiagnostics = sqliteExpanded.diagnostics;

              structuralShadowParity = compareStructuralRecallParity(
                structuralExpanded.results,
                sqliteExpanded.results,
                Math.max(1, Math.min(10, structuralMaxNodes)),
              );

              if (structuralReadCanarySelected) {
                const fallbackReasons: string[] = [];
                if (structuralShadowParity.overlap < sqliteReadFallbackMinOverlap) {
                  fallbackReasons.push("low_overlap");
                }
                if (structuralShadowParity.rankDrift > sqliteReadFallbackMaxRankDrift) {
                  fallbackReasons.push("high_rank_drift");
                }
                if (structuralShadowParity.missingCriticalCount > sqliteReadFallbackMaxMissingCritical) {
                  fallbackReasons.push("missing_critical_paths");
                }
                if (sqliteReadFallbackOnZero && sqliteExpanded.results.length <= 0) {
                  fallbackReasons.push("sqlite_zero_results");
                }
                if (sqliteReadForceFallback) {
                  fallbackReasons.push("forced_drill");
                }

                if (fallbackReasons.length === 0) {
                  structuralResults = sqliteExpanded.results;
                  structuralDiagnostics = sqliteExpanded.diagnostics;
                  structuralReadMode = "sqlite_canary";
                } else {
                  structuralReadMode = "json_fallback";
                  structuralReadFallbackReason = fallbackReasons.join(",");
                }
              }
            }
          }
        } catch (err) {
          structuralShadowParity.error = String(err);
          structuralSqliteDiagnostics = defaultStructuralRecallDiagnostics("sqlite_compare_error");
          if (structuralReadCanarySelected) {
            structuralReadMode = "json_fallback";
            structuralReadFallbackReason = "sqlite_compare_error";
          }
        }
      }

      let suppressedScratch = new Set<string>();
      try {
        suppressedScratch = await withBrainStateLock(workspaceDir, async () => {
          const state = await loadHitsState(workspaceDir);
          return new Set(
            Object.entries(state.entries)
              .filter(([, v]) => Boolean(v?.promotedAt || v?.archivedAt))
              .map(([k]) => k),
          );
        });
      } catch {
        // If we fail to read state under lock, just don't suppress scratch.
        suppressedScratch = new Set<string>();
      }

      const effectiveScore = (r: SearchResult) => {
        const base = typeof r.score === "number" && Number.isFinite(r.score) ? r.score : 0;
        const sourcePenalty =
          r.source === "graph" ? 0.02 : r.source === "graph:hebbian" ? 0.012 : r.source === "graph:structure" ? 0.01 : 0;
        const sourceBoost =
          r.source === "graph:hebbian" ? hebbianBoost : r.source === "graph:structure" ? structuralBoost : 0;
        let depthPenalty = 0;
        if (!wantsDepth && brainIndex) {
          const d = brainIndex.files?.[r.path]?.depth;
          if (typeof d === "number" && Number.isFinite(d) && d > 2) {
            depthPenalty = Math.min(0.15, (d - 2) * 0.03);
          }
        }
        return base + sourceBoost - sourcePenalty - depthPenalty;
      };

      const mergedAll = mergeResults(mergeResults(mergeResults(seedMerged, graphResults), hebbianResults), structuralResults)
        .filter((r) => {
          if (!r || typeof r.path !== "string") {
            return false;
          }
          if (isExcludedRecallPath(r.path)) {
            return false;
          }
          if (r.path.startsWith("brain/scratch/") && suppressedScratch.has(r.path)) {
            return false;
          }
          return true;
        })
        .sort((a, b) => {
          const tierDiff = pathTier(b.path) - pathTier(a.path);
          if (tierDiff !== 0) {
            return tierDiff;
          }
          const as = effectiveScore(a);
          const bs = effectiveScore(b);
          if (bs !== as) {
            return bs - as;
          }
          const ad = brainIndex?.files?.[a.path]?.depth ?? 0;
          const bd = brainIndex?.files?.[b.path]?.depth ?? 0;
          if (ad !== bd) {
            return ad - bd;
          }
          return a.path.localeCompare(b.path);
        });

      // Prefer brain hits, but reserve a tiny carry slot for structural code-graph results.
      const brainHits = mergedAll.filter((r) => typeof r.path === "string" && r.path.startsWith("brain/"));
      const injectMax = Math.max(1, Math.min(maxResults, graphMaxNodes));
      const structuralCarryBudget =
        structuralEnabled && structuralResults.length > 0 ? Math.min(3, Math.max(0, injectMax - 1)) : 0;
      let merged: SearchResult[] = [];
      if (brainHits.length > 0) {
        const structuralCarry =
          structuralCarryBudget > 0
            ? mergedAll
                .filter((r) => r?.source === "graph:structure" && typeof r.path === "string" && !r.path.startsWith("brain/"))
                .slice(0, structuralCarryBudget)
            : [];
        const brainBudget = Math.max(1, injectMax - structuralCarry.length);
        merged = [...brainHits.slice(0, brainBudget), ...structuralCarry].slice(0, injectMax);
      } else {
        merged = mergedAll.slice(0, injectMax);
      }

      const selectedStructuralBeforeExists = merged.filter((r) => r?.source === "graph:structure").length;

      // Drop stale index entries for moved/archived files.
      const existing: SearchResult[] = [];
      for (const r of merged) {
        if (!r || typeof r.path !== "string") {
          continue;
        }
        if (r.path.startsWith("brain/")) {
          if (!(await fileExists(workspaceDir, r.path))) {
            continue;
          }
          if (!(await isActiveScratchFile(workspaceDir, r.path))) {
            continue;
          }
        } else if (r.source === "graph:hebbian" || r.source === "graph:structure") {
          if (!(await fileExists(workspaceDir, r.path))) {
            continue;
          }
        }
        existing.push(r);
      }

      for (const r of existing) {
        if (!r?.path) {
          continue;
        }
        queuePathAccess(sessionKey, workspaceDir, r.path, "recall:injected");
      }
      const selectedStructuralAfterExists = existing.filter((r) => r?.source === "graph:structure").length;
      const structuralDroppedMissingCount = Math.max(0, selectedStructuralBeforeExists - selectedStructuralAfterExists);

      const recall = formatRecall({ results: existing, maxChars });
      let continuityContext = "";
      let continuityInjectedLineCount = 0;
      let continuityRunCount = 0;
      let continuityReadMode = "json_primary";
      let continuityReadFallbackReason = "";
      let continuityReadCanarySelected = false;
      let continuityCanaryBucket = -1;
      let continuityShadowParity = defaultContinuityShadowParityMetrics();
      let continuityReadCanaryEnabled = DEFAULT_CONTINUITY_SQLITE_READ_CANARY_ENABLED;
      let continuityReadCanaryPercent = DEFAULT_CONTINUITY_SQLITE_READ_CANARY_PERCENT;
      let continuityReadFallbackMinOverlap = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP;
      let continuityReadFallbackMaxRunCountDrift = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT;
      let continuityReadFallbackMaxMissingCritical = DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL;
      let startupContinuityContext = "";
      let startupContinuityLineCount = 0;
      let startupContinuityTurnCount = 0;
      let startupContinuitySessionFile = "";
      const continuitySessionEnabled = continuityEnabled && !bodySession;
      if (continuitySessionEnabled) {
        const continuityFreshHalfLifeDays = clampInt(
          rawCfg.continuityFreshHalfLifeDays,
          1,
          60,
          DEFAULT_CONTINUITY_FRESH_HALFLIFE_DAYS,
        );
        const continuityInjectMaxLines = clampInt(
          rawCfg.continuityInjectMaxLines,
          0,
          12,
          DEFAULT_CONTINUITY_INJECT_MAX_LINES,
        );
        const continuityWindowRuns = clampInt(rawCfg.continuityWindowRuns, 2, 60, DEFAULT_CONTINUITY_WINDOW_RUNS);
        const continuityPathMax = clampInt(rawCfg.continuityPathMax, 4, 80, DEFAULT_CONTINUITY_PATH_MAX);
        const continuitySignatureMax = clampInt(rawCfg.continuitySignatureMax, 0, 24, DEFAULT_CONTINUITY_SIGNATURE_MAX);
        const continuityEpisodeMax = clampInt(rawCfg.continuityEpisodeMax, 0, 24, DEFAULT_CONTINUITY_EPISODE_MAX);
        const continuityTransitionMax = clampInt(
          rawCfg.continuityTransitionMax,
          0,
          24,
          DEFAULT_CONTINUITY_TRANSITION_MAX,
        );
        continuityReadCanaryEnabled =
          typeof rawCfg.continuitySqliteReadCanaryEnabled === "boolean"
            ? rawCfg.continuitySqliteReadCanaryEnabled
            : DEFAULT_CONTINUITY_SQLITE_READ_CANARY_ENABLED;
        continuityReadCanaryPercent = clampInt(
          rawCfg.continuitySqliteReadCanaryPercent,
          0,
          100,
          DEFAULT_CONTINUITY_SQLITE_READ_CANARY_PERCENT,
        );
        const continuitySqliteReadFallbackOnZero =
          typeof rawCfg.continuitySqliteReadFallbackOnZero === "boolean"
            ? rawCfg.continuitySqliteReadFallbackOnZero
            : DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_ON_ZERO;
        continuityReadFallbackMinOverlap = clampNumber(
          rawCfg.continuitySqliteReadFallbackMinOverlap,
          0,
          1,
          DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP,
        );
        continuityReadFallbackMaxRunCountDrift = clampInt(
          rawCfg.continuitySqliteReadFallbackMaxRunCountDrift,
          0,
          1_000_000,
          DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT,
        );
        continuityReadFallbackMaxMissingCritical = clampInt(
          rawCfg.continuitySqliteReadFallbackMaxMissingCritical,
          0,
          12,
          DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL,
        );
        const continuityCanarySeed =
          sessionKey === "__no_session__" ? `${sessionKey}:${hashPromptForLog(query)}` : sessionKey;
        const continuityCanaryEligible =
          continuityInjectMaxLines > 0 && continuityReadCanaryEnabled && continuityReadCanaryPercent > 0;
        if (continuityCanaryEligible) {
          continuityCanaryBucket = autoTuneSeedBucket(continuityCanarySeed);
          continuityReadCanarySelected = continuityCanaryBucket < continuityReadCanaryPercent;
        }
        if (continuityInjectMaxLines > 0 && continuityCanonicalSessionKey) {
          try {
            const continuityState = await loadSessionContinuityState(workspaceDir, {
              authorityMode: sqliteStateAuthority,
              readFallbackToJson: sqliteStateReadFallbackToJson,
              logger: api.logger,
            });
            const jsonEntryRaw = continuityState.sessions[continuityCanonicalSessionKey];
            const jsonEntrySanitized = sanitizeSessionContinuityEntry(continuityCanonicalSessionKey, jsonEntryRaw, {
              windowRuns: continuityWindowRuns,
              pathMax: continuityPathMax,
              signatureMax: continuitySignatureMax,
              episodeMax: continuityEpisodeMax,
              transitionMax: continuityTransitionMax,
            });
            const jsonEntry =
              isBodyContinuityEntry(jsonEntrySanitized) && !bodyContextPrompt ? undefined : jsonEntrySanitized;
            const jsonRendered = jsonEntry
              ? formatSessionContinuityContext(jsonEntry, continuityInjectMaxLines, continuityFreshHalfLifeDays)
              : { text: "", lineCount: 0, runCount: 0 };
            let selectedRendered = jsonRendered;

            if (continuityReadCanaryEnabled) {
              try {
                if (!isCommandAvailableCached("sqlite3")) {
                  continuityShadowParity.error = "sqlite3_cli_unavailable";
                  if (continuityReadCanarySelected) {
                    continuityReadMode = "json_fallback";
                    continuityReadFallbackReason = "sqlite3_cli_unavailable";
                  }
                } else {
                  const sqliteEntryRaw = await loadSessionContinuityEntryFromSqliteShadow(
                    workspaceDir,
                    continuityCanonicalSessionKey,
                  );
                  const sqliteEntrySanitized = sanitizeSessionContinuityEntry(
                    continuityCanonicalSessionKey,
                    sqliteEntryRaw,
                    {
                      windowRuns: continuityWindowRuns,
                      pathMax: continuityPathMax,
                      signatureMax: continuitySignatureMax,
                      episodeMax: continuityEpisodeMax,
                      transitionMax: continuityTransitionMax,
                    },
                  );
                  const sqliteEntry =
                    isBodyContinuityEntry(sqliteEntrySanitized) && !bodyContextPrompt ? null : sqliteEntrySanitized;
                  const sqliteRendered = sqliteEntry
                    ? formatSessionContinuityContext(sqliteEntry, continuityInjectMaxLines, continuityFreshHalfLifeDays)
                    : { text: "", lineCount: 0, runCount: 0 };
                  continuityShadowParity = compareContinuityContextParity({
                    jsonContext: jsonRendered.text,
                    sqliteContext: sqliteRendered.text,
                    jsonRunCount: jsonRendered.runCount,
                    sqliteRunCount: sqliteRendered.runCount,
                  });

                  const fallbackReasons: string[] = [];
                  if (continuityShadowParity.overlap < continuityReadFallbackMinOverlap) {
                    fallbackReasons.push("low_overlap");
                  }
                  if (continuityShadowParity.runCountDrift > continuityReadFallbackMaxRunCountDrift) {
                    fallbackReasons.push("high_run_count_drift");
                  }
                  if (continuityShadowParity.missingCriticalCount > continuityReadFallbackMaxMissingCritical) {
                    fallbackReasons.push("missing_critical_lines");
                  }
                  if (continuitySqliteReadFallbackOnZero && jsonRendered.lineCount > 0 && sqliteRendered.lineCount <= 0) {
                    fallbackReasons.push("sqlite_zero_lines");
                  }
                  if (sqliteReadForceFallback) {
                    fallbackReasons.push("forced_drill");
                  }

                  if (continuityReadCanarySelected) {
                    if (fallbackReasons.length === 0) {
                      selectedRendered = sqliteRendered;
                      continuityReadMode = "sqlite_canary";
                    } else {
                      continuityReadMode = "json_fallback";
                      continuityReadFallbackReason = fallbackReasons.join(",");
                    }
                  }
                }
              } catch (err) {
                continuityShadowParity.error = String(err);
                if (continuityReadCanarySelected) {
                  continuityReadMode = "json_fallback";
                  continuityReadFallbackReason = "sqlite_compare_error";
                }
              }
            }

            continuityContext = selectedRendered.text;
            continuityInjectedLineCount = selectedRendered.lineCount;
            continuityRunCount = selectedRendered.runCount;
          } catch (err) {
            api.logger?.debug?.(`[brain-autorecall] continuity context load failed: ${String(err)}`);
          }
        }
      }

      if (DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED && continuitySessionEnabled && continuityCanonicalSessionKey) {
        try {
          const startup = await getGatewayStartupContinuityContext({
            sessionKey: continuityCanonicalSessionKey,
            provider,
            enabled: DEFAULT_GATEWAY_STARTUP_CONTINUITY_ENABLED,
            maxTurns: DEFAULT_GATEWAY_STARTUP_CONTINUITY_TURNS,
            maxLines: DEFAULT_GATEWAY_STARTUP_CONTINUITY_MAX_LINES,
            timezone: DEFAULT_GATEWAY_STARTUP_TIMEZONE,
            logger: api.logger,
          });
          startupContinuityContext = startup.text;
          startupContinuityLineCount = startup.lineCount;
          startupContinuityTurnCount = startup.turnCount;
          startupContinuitySessionFile = startup.sessionFile ?? "";
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] startup continuity context load failed: ${String(err)}`);
        }
      }

      const effectiveTransportPolicy: TransportPolicy = {
        sessionMode: "reuse",
        contextProfile: "ordinary_hot",
        retryAfterRotate: 0,
        allowRecallInjection: true,
        allowStartupContinuityInjection: false,
        allowPolicyInjection: false,
        ...(transportSessionPolicy ?? {}),
        mainDirectTurnClass:
          (transportSessionPolicy?.mainDirectTurnClass ?? "").trim() ||
          pendingTurnTelemetry?.mainDirectTurnClass ||
          "ordinary_execute",
      };
      if (pendingTurnTelemetry && !pendingTurnTelemetry.mainDirectTurnClass) {
        pendingTurnTelemetry.mainDirectTurnClass = effectiveTransportPolicy.mainDirectTurnClass;
      }
      if (
        shouldRunRecallFamilyReview(effectiveTransportPolicy.contextProfile) ||
        effectiveTransportPolicy.contextProfile === "history_retrieval" ||
        effectiveTransportPolicy.contextProfile === "semantic_retrieval"
      ) {
        controllerHistoryRecallContext = "";
        controllerDurableSemanticRecallContext = "";
        controllerRecallQueryClass = "";
        controllerRecallConfidenceClass = "";
        controllerHistoryRecallProvenanceClass = "";
        controllerRecallBindSummary = "";
        controllerHistoryRecallFailureReplyOnly = "";
        controllerHistoryRecallQuestionRows = [];
        controllerHistoryRecallPriorAnswerCandidates = [];
        let shouldBindRecall = false;
        if (shouldRunRecallFamilyReview(effectiveTransportPolicy.contextProfile)) {
          controllerRecallQueryClass = preflightRecallQueryClass;
          shouldBindRecall = preflightShouldBindRecall;
          recallQueryClassBySession.set(sessionKey, controllerRecallQueryClass);
          explicitForensicsRequestedBySession.set(sessionKey, preflightExplicitForensicsRequested);
          historyRecallFallbackAllowedBySession.set(sessionKey, preflightHistoryRecallFallbackAllowed);
          if (!controllerRecallQueryClass) {
            try {
              const recallFamilyRaw = await runMeAnnaCtlCommand(
                workspaceDir,
                "recall-family-review",
                {
                  promptText: query,
                  promptFlags: {
                    sessionKey,
                    messageId: wrappedTelegramMeta.messageId,
                    directTurnInterpretation: directTurnInterpretation ?? undefined,
                  },
                },
                DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
              );
              controllerRecallQueryClass =
                recallFamilyRaw && typeof recallFamilyRaw.recallQueryClass === "string"
                  ? recallFamilyRaw.recallQueryClass.trim()
                  : "";
              shouldBindRecall =
                recallFamilyRaw && typeof recallFamilyRaw.shouldBindRecall === "boolean"
                  ? recallFamilyRaw.shouldBindRecall
                  : false;
              preflightExplicitForensicsRequested =
                recallFamilyRaw && typeof recallFamilyRaw.explicitForensicsRequested === "boolean"
                  ? recallFamilyRaw.explicitForensicsRequested
                  : false;
              preflightHistoryRecallFallbackAllowed =
                recallFamilyRaw && typeof recallFamilyRaw.historyRecallFallbackAllowed === "boolean"
                  ? recallFamilyRaw.historyRecallFallbackAllowed
                  : false;
              recallQueryClassBySession.set(sessionKey, controllerRecallQueryClass);
              explicitForensicsRequestedBySession.set(sessionKey, preflightExplicitForensicsRequested);
              historyRecallFallbackAllowedBySession.set(sessionKey, preflightHistoryRecallFallbackAllowed);
            } catch (err) {
              api.logger?.debug?.(`[brain-autorecall] recall-family review failed: ${String(err)}`);
            }
          }
        } else {
          controllerRecallQueryClass =
            effectiveTransportPolicy.contextProfile === "history_retrieval"
              ? "history_archive"
              : effectiveTransportPolicy.contextProfile === "semantic_retrieval"
                ? "durable_semantic"
                : "";
          shouldBindRecall = controllerRecallQueryClass.length > 0;
          recallQueryClassBySession.set(sessionKey, controllerRecallQueryClass);
          explicitForensicsRequestedBySession.set(sessionKey, false);
          historyRecallFallbackAllowedBySession.set(sessionKey, false);
        }
        historyRecallAvailable = false;
        historyRecallFallbackAllowed = preflightHistoryRecallFallbackAllowed;
        explicitForensicsRequested = preflightExplicitForensicsRequested;
        historyRecallSufficient = false;
        historyRecallFailureReason = "";
        if (shouldBindRecall) {
          try {
            const memoryIndexRaw = await runMeAnnaCtlCommand(
              workspaceDir,
              "memory-index-refresh",
              {
                sessionKey,
                timezone: DEFAULT_GATEWAY_STARTUP_TIMEZONE,
                promptText: query,
                referenceTimeIso: new Date().toISOString(),
                directTurnInterpretation: directTurnInterpretation ?? undefined,
                recallQueryClass: controllerRecallQueryClass || undefined,
                explicitForensicsRequested,
                historyRecallFallbackAllowed,
              },
              DEFAULT_ME_ANNA_CTL_TIMEOUT_MS,
            );
            controllerHistoryRecallContext =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallContext === "string"
                ? memoryIndexRaw.historyRecallContext.trim()
                : "";
            controllerDurableSemanticRecallContext =
              memoryIndexRaw && typeof memoryIndexRaw.durableSemanticRecallContext === "string"
                ? memoryIndexRaw.durableSemanticRecallContext.trim()
                : "";
            controllerRecallQueryClass =
              memoryIndexRaw && typeof memoryIndexRaw.recallQueryClass === "string"
                ? memoryIndexRaw.recallQueryClass.trim()
                : controllerRecallQueryClass;
            controllerRecallConfidenceClass =
              memoryIndexRaw && typeof memoryIndexRaw.recallConfidenceClass === "string"
                ? memoryIndexRaw.recallConfidenceClass.trim()
                : "";
            controllerHistoryRecallProvenanceClass =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallProvenanceClass === "string"
                ? memoryIndexRaw.historyRecallProvenanceClass.trim()
                : "";
            controllerRecallBindSummary =
              memoryIndexRaw && typeof memoryIndexRaw.recallBindSummary === "string"
                ? memoryIndexRaw.recallBindSummary.trim()
                : "";
            historyRecallAvailable =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallAvailable === "boolean"
                ? memoryIndexRaw.historyRecallAvailable
                : false;
            historyRecallSufficient =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallSufficient === "boolean"
                ? memoryIndexRaw.historyRecallSufficient
                : false;
            historyRecallFallbackAllowed =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallFallbackAllowed === "boolean"
                ? memoryIndexRaw.historyRecallFallbackAllowed
                : historyRecallFallbackAllowed;
            explicitForensicsRequested =
              memoryIndexRaw && typeof memoryIndexRaw.explicitForensicsRequested === "boolean"
                ? memoryIndexRaw.explicitForensicsRequested
                : explicitForensicsRequested;
            historyRecallFailureReason =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallFailureReason === "string"
                ? memoryIndexRaw.historyRecallFailureReason.trim()
                : "";
            controllerHistoryRecallFailureReplyOnly =
              memoryIndexRaw && typeof memoryIndexRaw.historyRecallFailureReplyOnly === "string"
                ? memoryIndexRaw.historyRecallFailureReplyOnly.trim()
                : "";
            controllerHistoryRecallQuestionRows =
              memoryIndexRaw && Array.isArray(memoryIndexRaw.historyRecallQuestionRows)
                ? (memoryIndexRaw.historyRecallQuestionRows as Record<string, unknown>[])
                : [];
            controllerHistoryRecallPriorAnswerCandidates =
              memoryIndexRaw && Array.isArray(memoryIndexRaw.historyRecallPriorAnswerCandidates)
                ? (memoryIndexRaw.historyRecallPriorAnswerCandidates as Record<string, unknown>[])
                : [];
            recallQueryClassBySession.set(sessionKey, controllerRecallQueryClass);
            historyRecallFallbackAllowedBySession.set(sessionKey, historyRecallFallbackAllowed);
            explicitForensicsRequestedBySession.set(sessionKey, explicitForensicsRequested);
          } catch (err) {
            api.logger?.debug?.(`[brain-autorecall] memory-index refresh failed: ${String(err)}`);
          }
        }
        if (executivePlan?.role === "main" && Object.keys(pendingTransportMeta).length > 0) {
          pendingTransportMeta = {
            ...pendingTransportMeta,
            recallQueryClass: controllerRecallQueryClass || pendingTransportMeta.recallQueryClass,
            recallConfidenceClass: controllerRecallConfidenceClass || pendingTransportMeta.recallConfidenceClass,
            historyRecallAvailable,
            historyRecallSufficient,
            historyRecallFallbackAllowed,
            historyRecallFailureReason: historyRecallFailureReason || pendingTransportMeta.historyRecallFailureReason,
            historyRecallProvenanceClass:
              controllerHistoryRecallProvenanceClass || pendingTransportMeta.historyRecallProvenanceClass,
            historyRecallContext: historyRecallContext || pendingTransportMeta.historyRecallContext,
            durableSemanticRecallContext:
              durableSemanticRecallContext || pendingTransportMeta.durableSemanticRecallContext,
            recallBindSummary: controllerRecallBindSummary || pendingTransportMeta.recallBindSummary,
            historyRecallQuestionRows:
              controllerHistoryRecallQuestionRows.length > 0
                ? controllerHistoryRecallQuestionRows
                : pendingTransportMeta.historyRecallQuestionRows,
            historyRecallPriorAnswerCandidates:
              controllerHistoryRecallPriorAnswerCandidates.length > 0
                ? controllerHistoryRecallPriorAnswerCandidates
                : pendingTransportMeta.historyRecallPriorAnswerCandidates,
          };
          pendingTransportMetaBySession.set(sessionKey, pendingTransportMeta);
        }
        if (pendingTurnTelemetry) {
          pendingTurnTelemetry.mainDirectTurnClass = resolveGatewayMainDirectTurnClass(
            pendingTurnTelemetry.mainDirectTurnClass,
            controllerRecallQueryClass,
          );
        }
        const replySurfaceContextProfile = resolveRecallReplySurfaceContextProfile(
          effectiveTransportPolicy.contextProfile,
          controllerRecallQueryClass,
        );
        const replySurfaceTransportPolicy: TransportPolicy = {
          ...effectiveTransportPolicy,
          contextProfile: replySurfaceContextProfile,
          mainDirectTurnClass: resolveGatewayMainDirectTurnClass(
            pendingTurnTelemetry?.mainDirectTurnClass,
            controllerRecallQueryClass,
          ),
        };
        if (replySurfaceContextProfile === "history_retrieval") {
          meAnnaInlineReplyPrefix = "";
          archivedSessionHistoryContext = controllerHistoryRecallContext;
          historyRecallContext = archivedSessionHistoryContext;
          if (!historyRecallAvailable && controllerHistoryRecallFailureReplyOnly) {
            meAnnaControllerReplyOnly = controllerHistoryRecallFailureReplyOnly;
            meAnnaContext = meAnnaControllerReplyOnly;
          }
        }
        if (replySurfaceContextProfile === "semantic_retrieval") {
          durableSemanticRecallContext = controllerDurableSemanticRecallContext;
        }
        const ordinaryHot = replySurfaceTransportPolicy.contextProfile === "ordinary_hot";
        const effectiveExecutiveContext = ordinaryHot ? formatCondensedExecutiveContext(executivePlan) : executiveContext;
        const effectiveRecall =
          replySurfaceTransportPolicy.allowRecallInjection === false
            ? ""
            : ordinaryHot
              ? trimRecallContextForOrdinaryHot(
                  recall,
                  sdkRuntimeConfig.ordinaryMainRecallMaxItems,
                  sdkRuntimeConfig.ordinaryMainRecallMaxChars,
                )
              : recall;
        const effectiveContinuityContext =
          replySurfaceTransportPolicy.contextProfile === "ordinary_hot"
            ? trimAutoBlock(
                continuityContext,
                sdkRuntimeConfig.ordinaryMainContinuityMaxLines,
                Math.max(320, sdkRuntimeConfig.ordinaryMainRecallMaxChars),
              )
            : "";
        const effectiveStartupContinuity =
          replySurfaceTransportPolicy.allowStartupContinuityInjection === false ? "" : startupContinuityContext;
        const effectivePolicyContext =
          replySurfaceTransportPolicy.allowPolicyInjection === false ? "" : policyContext;
        const targetedSelfCarryGuard = buildTargetedSelfCarryGuard(meAnnaContext, replySurfaceTransportPolicy);
        const prependContext = buildReplySurfacePrependSections({
          meAnnaControllerReplyOnly,
          awarenessEvalPrompt,
          transportPolicy: replySurfaceTransportPolicy,
          targetedSelfCarryGuard,
          meAnnaContext,
          preserveOriginalUserPrompt,
          effectiveExecutiveContext,
          effectiveRecall,
          historyRecallContext,
          durableSemanticRecallContext,
          effectiveContinuityContext,
          archivedSessionHistoryContext,
          effectiveStartupContinuity,
          effectivePolicyContext,
          recallQueryClass: controllerRecallQueryClass,
          historyRecallFallbackAllowed,
        })
          .filter((s) => typeof s === "string" && s.trim().length > 0)
          .join("\n\n");

        if (runLogEnabled) {
          runLogDraftBySession.set(sessionKey, {
            startedAt: nowIso(),
            promptHash: hashPromptForLog(query),
            promptPreview: previewPromptForLog(query),
            wantsDepth,
            provider,
            config: {
              minScore,
              maxResults,
              maxChars,
              graphEnabled,
              graphHops,
              graphMaxNodes,
            },
            index: indexStats,
            recall: {
              vectorCount: vectorResults.length,
              lexicalCount: lexicalResults.length,
              graphCount: graphResults.length,
              hebbianCount: hebbianResults.length,
              structuralCount: 0,
              injectedCount: 0,
              injectedPaths: [],
              injectedChars: prependContext.length,
              queryType: controllerRecallQueryClass || replySurfaceTransportPolicy.contextProfile || "ordinary_hot",
            },
            transportPolicy: replySurfaceTransportPolicy,
            continuity: {
              canonicalSessionKey: continuityCanonicalSessionKey,
              injectedLineCount: continuityInjectedLineCount,
              runCount: continuityRunCount,
              readCanaryEnabled: continuityReadCanaryEnabled,
              readMode: continuityReadMode,
              readFallbackReason: continuityReadFallbackReason || undefined,
            },
            startupContinuity: {
              lineCount: startupContinuityLineCount,
              turnCount: startupContinuityTurnCount,
              sessionFile: startupContinuitySessionFile,
            },
            inputs: {
              executiveChars: effectiveExecutiveContext.length,
              recallChars: effectiveRecall.length,
              continuityChars: effectiveContinuityContext.length,
              archivedChars: archivedSessionHistoryContext.length,
              startupChars: effectiveStartupContinuity.length,
              policyChars: effectivePolicyContext.length,
            },
          });
        }

        try {
          await markGatewayPromptReady();
          const systemPrompt = resolveReplySurfaceSystemPrompt({
            meAnnaControllerReplyOnly,
            meAnnaInlineReplyPrefix,
            meAnnaContext,
            transportPolicy: replySurfaceTransportPolicy,
            preserveOriginalUserPrompt,
            recallQueryClass: controllerRecallQueryClass,
            recallConfidenceClass: controllerRecallConfidenceClass,
            historyRecallAvailable,
            historyRecallFallbackAllowed,
            explicitForensicsRequested,
          });
          const replyOverrideText =
            meAnnaFinalVisibleContractReply ||
            meAnnaControllerReplyOnly ||
            finalVisibleContractDeliveryForSession(sessionKey) ||
            exactControllerReplyClampForSession(sessionKey) ||
            (shouldExactClampControllerReply({
              controllerReplyOnly: meAnnaControllerReplyOnly,
              mainDirectTurnClass: replySurfaceTransportPolicy.mainDirectTurnClass,
              transportPolicy: replySurfaceTransportPolicy,
            })
              ? meAnnaControllerReplyOnly
              : undefined);
          const replyOverrideMarker = buildExactReplyOverrideMarker(replyOverrideText);

          return {
            prependSystemContext: [prependContext, replyOverrideMarker].filter((item) => typeof item === "string" && item.trim()).join("\n\n"),
            systemPrompt,
            replyOverrideText,
            forcedFirstReplyLine: meAnnaControllerReplyOnly ? undefined : meAnnaInlineReplyPrefix || undefined,
          };
        } catch (err) {
          const failureTelemetry: GatewayTurnTelemetry = {
            ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? baseTurnTelemetry),
            turnId: meAnnaTurn?.turnId || meAnnaTurnId,
            hotPathFailureClass: "reply_surface_augmentation_failed",
            hotPathFailureReason: String(err),
          };
          gatewayTurnTelemetryBySession.set(sessionKey, failureTelemetry);
          if (meAnnaTurn?.turnId || meAnnaTurnId) {
            await patchTurnTelemetry(workspaceDir, meAnnaTurn?.turnId || meAnnaTurnId, failureTelemetry);
          }
          api.logger?.debug?.(`[brain-autorecall] reply-surface augmentation failed: ${String(err)}`);
          await markGatewayPromptReady();
          const replyOverrideText =
            meAnnaFinalVisibleContractReply ||
            meAnnaControllerReplyOnly ||
            finalVisibleContractDeliveryForSession(sessionKey) ||
            exactControllerReplyClampForSession(sessionKey) ||
            (shouldExactClampControllerReply({
              controllerReplyOnly: meAnnaControllerReplyOnly,
              mainDirectTurnClass: replySurfaceTransportPolicy.mainDirectTurnClass,
              transportPolicy: replySurfaceTransportPolicy,
            })
              ? meAnnaControllerReplyOnly
              : undefined);
          const replyOverrideMarker = buildExactReplyOverrideMarker(replyOverrideText);
          return {
            prependSystemContext: [meAnnaContext, replyOverrideMarker].filter((item) => typeof item === "string" && item.trim()).join("\n\n"),
            systemPrompt: resolveReplySurfaceSystemPrompt({
              meAnnaControllerReplyOnly,
              meAnnaInlineReplyPrefix,
              meAnnaContext,
              transportPolicy: replySurfaceTransportPolicy,
              preserveOriginalUserPrompt,
              recallQueryClass: controllerRecallQueryClass,
              recallConfidenceClass: controllerRecallConfidenceClass,
              historyRecallAvailable,
              historyRecallFallbackAllowed,
              explicitForensicsRequested,
            }),
            replyOverrideText,
            forcedFirstReplyLine: meAnnaControllerReplyOnly ? undefined : meAnnaInlineReplyPrefix || undefined,
          };
        }
      }
      const ordinaryHot = effectiveTransportPolicy.contextProfile === "ordinary_hot";
      const effectiveExecutiveContext = ordinaryHot ? formatCondensedExecutiveContext(executivePlan) : executiveContext;
      const effectiveRecall =
        effectiveTransportPolicy.allowRecallInjection === false
          ? ""
          : ordinaryHot
            ? trimRecallContextForOrdinaryHot(
                recall,
                sdkRuntimeConfig.ordinaryMainRecallMaxItems,
                sdkRuntimeConfig.ordinaryMainRecallMaxChars,
              )
            : recall;
      const effectiveContinuityContext =
        effectiveTransportPolicy.contextProfile === "ordinary_hot"
          ? trimAutoBlock(
              continuityContext,
              sdkRuntimeConfig.ordinaryMainContinuityMaxLines,
              Math.max(320, sdkRuntimeConfig.ordinaryMainRecallMaxChars),
            )
          : "";
      const effectiveStartupContinuity =
        effectiveTransportPolicy.allowStartupContinuityInjection === false ? "" : startupContinuityContext;
      const effectivePolicyContext =
        effectiveTransportPolicy.allowPolicyInjection === false ? "" : policyContext;
      const targetedSelfCarryGuard = buildTargetedSelfCarryGuard(meAnnaContext, effectiveTransportPolicy);
      const prependContext = buildReplySurfacePrependSections({
        meAnnaControllerReplyOnly,
        awarenessEvalPrompt,
        transportPolicy: effectiveTransportPolicy,
        targetedSelfCarryGuard,
        meAnnaContext,
        preserveOriginalUserPrompt,
        effectiveExecutiveContext,
        effectiveRecall,
        historyRecallContext,
        durableSemanticRecallContext,
        effectiveContinuityContext,
        archivedSessionHistoryContext,
        effectiveStartupContinuity,
        effectivePolicyContext,
        recallQueryClass: "",
      })
        .filter((s) => typeof s === "string" && s.trim().length > 0)
        .join("\n\n");
      const preContextReplyOverrideText =
        meAnnaFinalVisibleContractReply ||
        meAnnaControllerReplyOnly ||
        finalVisibleContractDeliveryForSession(sessionKey) ||
        exactControllerReplyClampForSession(sessionKey) ||
        (shouldExactClampControllerReply({
          controllerReplyOnly: meAnnaControllerReplyOnly,
          mainDirectTurnClass: effectiveTransportPolicy.mainDirectTurnClass,
          transportPolicy: effectiveTransportPolicy,
        })
          ? meAnnaControllerReplyOnly
          : undefined);
      if (!prependContext && !preContextReplyOverrideText) {
        return;
      }

      if (runLogEnabled) {
        runLogDraftBySession.set(sessionKey, {
          startedAt: nowIso(),
          promptHash: hashPromptForLog(query),
          promptPreview: previewPromptForLog(query),
          wantsDepth,
          provider,
          config: {
            minScore,
            maxResults,
            maxChars,
            graphEnabled,
            graphHops,
            graphMaxNodes,
          },
          index: indexStats,
          recall: {
            vectorCount: vectorResults.length,
            lexicalCount: lexicalResults.length,
            graphCount: graphResults.length,
            hebbianCount: hebbianResults.length,
            structuralCount: structuralResults.length,
            structuralGraphSeedCount,
            structuralQuerySeedCount,
            structuralSeedCount,
            structuralSqliteSeedCount,
            structuralSqliteQuerySeedCount,
            structuralCandidateCount: structuralDiagnostics.candidateCount,
            structuralSqliteCandidateCount: structuralSqliteDiagnostics.candidateCount,
            structuralOutgoingHopCount: structuralDiagnostics.outgoingHopCount,
            structuralSqliteOutgoingHopCount: structuralSqliteDiagnostics.outgoingHopCount,
            structuralIncomingHopCount: structuralDiagnostics.incomingHopCount,
            structuralSqliteIncomingHopCount: structuralSqliteDiagnostics.incomingHopCount,
            structuralDroppedAsSeedCount: structuralDiagnostics.droppedAsSeedCount,
            structuralSqliteDroppedAsSeedCount: structuralSqliteDiagnostics.droppedAsSeedCount,
            structuralDroppedMissingCount,
            structuralHubTopKRatio: structuralDiagnostics.hubTopKRatio,
            structuralHubTop3Hits: structuralDiagnostics.hubTop3Hits,
            structuralHubPenaltyAppliedAvg: structuralDiagnostics.hubPenaltyAppliedAvg,
            structuralHubDominanceThreshold: structuralDiagnostics.hubDominanceThreshold,
            structuralHubDegreeMedian: structuralDiagnostics.hubDegreeMedian,
            structuralHubGamma: structuralDiagnostics.hubGamma,
            structuralHubPenaltyMin: structuralDiagnostics.hubPenaltyMin,
            structuralShortHalfLifeDays,
            structuralLongHalfLifeDays,
            structuralDecayBlendLongWeight,
            structuralZeroReason: structuralDiagnostics.zeroReason,
            structuralSqliteZeroReason: structuralSqliteDiagnostics.zeroReason,
            structuralSqliteSeedPaths,
            structuralSqliteStateNodeCount,
            structuralSqliteStateEdgeCount,
            structuralSqliteShadowCompared: structuralShadowParity.compared,
            structuralSqliteShadowTopK: structuralShadowParity.topK,
            structuralSqliteShadowOverlap: structuralShadowParity.overlap,
            structuralSqliteShadowRankDrift: structuralShadowParity.rankDrift,
            structuralSqliteShadowMissingCriticalCount: structuralShadowParity.missingCriticalCount,
            structuralSqliteShadowJsonCount: structuralShadowParity.jsonCount,
            structuralSqliteShadowSqliteCount: structuralShadowParity.sqliteCount,
            structuralSqliteShadowJsonTopPaths: structuralShadowParity.jsonTopPaths,
            structuralSqliteShadowSqliteTopPaths: structuralShadowParity.sqliteTopPaths,
            structuralSqliteShadowMissingCriticalPaths: structuralShadowParity.missingCriticalPaths,
            structuralSqliteShadowError: structuralShadowParity.error,
            structuralReadMode,
            structuralReadFallbackReason: structuralReadFallbackReason || undefined,
            structuralReadCanarySelected,
            structuralReadForceFallback: sqliteReadForceFallback,
            structuralReadCanaryPercent: sqliteReadCanaryPercent,
            structuralReadCanaryBucket: structuralCanaryBucket,
            structuralReadFallbackMinOverlap: sqliteReadFallbackMinOverlap,
            structuralReadFallbackMaxRankDrift: sqliteReadFallbackMaxRankDrift,
            structuralReadFallbackMaxMissingCritical: sqliteReadFallbackMaxMissingCritical,
            structuralJsonExpandMs,
            structuralSqliteExpandMs,
            injectedCount: existing.length,
            injectedPaths: existing.map((r) => r.path),
          },
          continuity: {
            canonicalSessionKey: continuityCanonicalSessionKey,
            injectedLineCount: continuityInjectedLineCount,
            runCount: continuityRunCount,
            readCanaryEnabled: continuityReadCanaryEnabled,
            readMode: continuityReadMode,
            readFallbackReason: continuityReadFallbackReason || undefined,
            readCanarySelected: continuityReadCanarySelected,
            readForceFallback: sqliteReadForceFallback,
            readCanaryPercent: continuityReadCanaryPercent,
            readCanaryBucket: continuityCanaryBucket,
            sqliteShadowCompared: continuityShadowParity.compared,
            sqliteShadowOverlap: continuityShadowParity.overlap,
            sqliteShadowRunCountDrift: continuityShadowParity.runCountDrift,
            sqliteShadowMissingCriticalCount: continuityShadowParity.missingCriticalCount,
            sqliteShadowJsonLineCount: continuityShadowParity.jsonLineCount,
            sqliteShadowSqliteLineCount: continuityShadowParity.sqliteLineCount,
            sqliteShadowError: continuityShadowParity.error,
            readFallbackMinOverlap: continuityReadFallbackMinOverlap,
            readFallbackMaxRunCountDrift: continuityReadFallbackMaxRunCountDrift,
            readFallbackMaxMissingCritical: continuityReadFallbackMaxMissingCritical,
            startupInjectedLineCount: startupContinuityLineCount,
            startupTurnCount: startupContinuityTurnCount,
            startupSessionFile: startupContinuitySessionFile || undefined,
            startupBootAt: gatewayBootAtIso,
          },
          executive: executivePlan
            ? {
                role: executivePlan.role,
                turnMode: executivePlan.turnMode,
                focusPreview: executivePlan.focusPreview,
                activeSubsystems: executivePlan.activeSubsystems,
                backvoiceStatus: executivePlan.backvoice.status,
                backvoiceRequired: executivePlan.backvoice.required,
                backvoiceDecision: executivePlan.backvoice.decision,
              }
            : undefined,
          meAnna: meAnnaSummary,
        });
      } else {
        runLogDraftBySession.delete(sessionKey);
      }

      // Record which scratch nodes were actually injected (reinforcement signal).
      const injectedScratch = existing
        .map((r) => r.path)
        .filter((p) => typeof p === "string" && p.startsWith("brain/scratch/") && !isExcludedRecallPath(p));
      if (injectedScratch.length > 0) {
        const set = pendingScratchAccessBySession.get(sessionKey) ?? new Set<string>();
        for (const p of injectedScratch) {
          set.add(p);
        }
        pendingScratchAccessBySession.set(sessionKey, set);
      }

      const systemPrompt = resolveReplySurfaceSystemPrompt({
        meAnnaControllerReplyOnly,
        meAnnaInlineReplyPrefix,
        meAnnaContext,
        transportPolicy: effectiveTransportPolicy,
        preserveOriginalUserPrompt,
        recallQueryClass: "",
        recallConfidenceClass: "",
      });
      const replyOverrideText =
        preContextReplyOverrideText ||
        meAnnaFinalVisibleContractReply ||
        meAnnaControllerReplyOnly ||
        finalVisibleContractDeliveryForSession(sessionKey) ||
        exactControllerReplyClampForSession(sessionKey) ||
        (shouldExactClampControllerReply({
          controllerReplyOnly: meAnnaControllerReplyOnly,
          mainDirectTurnClass: effectiveTransportPolicy.mainDirectTurnClass,
          transportPolicy: effectiveTransportPolicy,
        })
          ? meAnnaControllerReplyOnly
          : undefined);
      const replyOverrideMarker = buildExactReplyOverrideMarker(replyOverrideText);

      await markGatewayPromptReady();

      return {
        prependSystemContext: [prependContext, replyOverrideMarker].filter((item) => typeof item === "string" && item.trim()).join("\n\n"),
        systemPrompt,
        replyOverrideText,
        forcedFirstReplyLine: meAnnaControllerReplyOnly ? undefined : meAnnaInlineReplyPrefix || undefined,
      };
    },
    { priority: 100 },
  );

  api.on(
    "before_message_write",
    (
      event: { message?: unknown },
      ctx: {
        sessionKey?: string;
        agentId?: string;
      },
    ) => {
      if ((ctx?.agentId ?? "main") !== "main") {
        return;
      }
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      if (toMessageRole(event?.message) !== "assistant") {
        return;
      }
      const exactReply = exactControllerReplyClampForSession(sessionKey);
      if (!exactReply) {
        return;
      }
      api.logger?.info?.(
        `[brain-autorecall] exact controller reply clamp applied at before_message_write for session ${sessionKey}`,
      );
      return {
        message: replaceAssistantMessageText(event?.message, exactReply),
      };
    },
    { priority: 300 },
  );

  api.on(
    "llm_input",
    async (
      _event: {
        runId: string;
        sessionId: string;
        provider: string;
        model: string;
      },
      ctx: {
        sessionKey?: string;
        agentId?: string;
        workspaceDir?: string;
      },
    ) => {
      if ((ctx?.agentId ?? "main") !== "main") {
        return;
      }
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      if (!sessionKey) {
        return;
      }
      const meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
      const pendingTransportMeta = pendingTransportMetaBySession.get(sessionKey);
      const turnId = meAnnaTurn?.turnId || pendingTransportMeta?.turnId;
      if (!turnId) {
        return;
      }
      const patch: GatewayTurnTelemetry = {
        ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? {
          sessionKey,
        }),
        turnId,
        llmInputAt: nowIso(),
        mainModelStartAt: nowIso(),
      };
      gatewayTurnTelemetryBySession.set(sessionKey, patch);
      await patchTurnTelemetry(resolveWorkspaceDir(api, ctx), turnId, patch);
    },
    { priority: 40 },
  );

  api.on(
    "llm_output",
    async (
      _event: {
        runId: string;
        sessionId: string;
        provider: string;
        model: string;
      },
      ctx: {
        sessionKey?: string;
        agentId?: string;
        workspaceDir?: string;
      },
    ) => {
      if ((ctx?.agentId ?? "main") !== "main") {
        return;
      }
      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      if (!sessionKey) {
        return;
      }
      const meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
      const pendingTransportMeta = pendingTransportMetaBySession.get(sessionKey);
      const turnId = meAnnaTurn?.turnId || pendingTransportMeta?.turnId;
      if (!turnId) {
        return;
      }
      const patch: GatewayTurnTelemetry = {
        ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? {
          sessionKey,
        }),
        turnId,
        llmOutputAt: nowIso(),
      };
      gatewayTurnTelemetryBySession.set(sessionKey, patch);
      await patchTurnTelemetry(resolveWorkspaceDir(api, ctx), turnId, patch);
    },
    { priority: 40 },
  );

  api.on(
    "message_sending",
    async (
      event: { to?: string; content?: string },
      ctx: { channelId?: string; accountId?: string; conversationId?: string },
    ) => {
      const channelId = normalizeProvider(ctx?.channelId);
      if (channelId !== "telegram") {
        return;
      }
      const rawTarget = typeof event?.to === "string" ? event.to.trim() : "";
      const normalizedTarget = rawTarget.replace(/^telegram:/i, "").trim();
      let pending = pendingTelegramSendByChatId.get(normalizedTarget);
      if (!pending?.sessionKey) {
        const onlyFreshClamp = singleFreshExactControllerReplyClamp();
        if (!onlyFreshClamp) {
          const onlyFreshContract =
            singleFreshFinalVisibleContractDelivery() ||
            (await loadFreshFinalVisibleContractDeliveryFromLifecycle(resolveWorkspaceDir(api, undefined)));
          if (!onlyFreshContract) {
            return;
          }
          pending = {
            sessionKey: onlyFreshContract.sessionKey,
            turnId: onlyFreshContract.turnId,
            exactControllerReplyOnly: onlyFreshContract.content,
          };
          if (normalizedTarget) {
            pendingTelegramSendByChatId.set(normalizedTarget, pending);
          }
        } else {
          pending = {
            sessionKey: onlyFreshClamp.sessionKey,
            turnId: onlyFreshClamp.turnId,
            exactControllerReplyOnly: onlyFreshClamp.content,
          };
          if (normalizedTarget) {
            pendingTelegramSendByChatId.set(normalizedTarget, pending);
          }
        }
      }
      const exactReply =
        (typeof pending.exactControllerReplyOnly === "string" ? pending.exactControllerReplyOnly.trim() : "") ||
        finalVisibleContractDeliveryForSession(pending.sessionKey) ||
        exactControllerReplyClampForSession(pending.sessionKey);
      if (!exactReply) {
        return;
      }
      api.logger?.info?.(
        `[brain-autorecall] exact controller reply clamp applied at message_sending for session ${pending.sessionKey} chat=${normalizedTarget}`,
      );
      return {
        content: exactReply,
      };
    },
    { priority: 300 },
  );

  api.on(
    "message_sending",
    async (
      event: { to?: string },
      ctx: { channelId?: string; accountId?: string; conversationId?: string },
    ) => {
      const channelId = normalizeProvider(ctx?.channelId);
      if (channelId !== "telegram") {
        return;
      }
      const rawTarget = typeof event?.to === "string" ? event.to.trim() : "";
      const normalizedTarget = rawTarget.replace(/^telegram:/i, "").trim();
      let pending = pendingTelegramSendByChatId.get(normalizedTarget);
      if (!pending?.sessionKey) {
        const onlyFreshClamp = singleFreshExactControllerReplyClamp();
        const onlyFreshContract = onlyFreshClamp ? null : singleFreshFinalVisibleContractDelivery();
        if (onlyFreshClamp || onlyFreshContract) {
          const source = onlyFreshClamp || onlyFreshContract;
          pending = {
            sessionKey: source.sessionKey,
            turnId: source.turnId,
            exactControllerReplyOnly: source.content,
          };
          if (normalizedTarget) {
            pendingTelegramSendByChatId.set(normalizedTarget, pending);
          }
        }
      }
      if (!pending?.turnId) {
        return;
      }
      const patch: GatewayTurnTelemetry = {
        ...(gatewayTurnTelemetryBySession.get(pending.sessionKey) ?? {
          sessionKey: pending.sessionKey,
        }),
        turnId: pending.turnId,
        telegramSendStartedAt: nowIso(),
      };
      gatewayTurnTelemetryBySession.set(pending.sessionKey, patch);
      await patchTurnTelemetry(resolveWorkspaceDir(api, undefined), pending.turnId, patch);
    },
    { priority: 40 },
  );

  api.on(
    "message_sent",
    async (
      event: Record<string, unknown> & { to: string; content: string; success: boolean; error?: string; messageId?: string | number },
      ctx: { channelId: string; accountId?: string; conversationId?: string },
    ) => {
      const channelId = normalizeProvider(ctx?.channelId);
      const rawTarget = typeof event?.to === "string" ? event.to.trim() : "";
      const normalizedTarget = rawTarget.replace(/^telegram:/i, "").trim();
      if (channelId === "telegram") {
        let pending = pendingTelegramSendByChatId.get(normalizedTarget);
        if (!pending?.turnId) {
          const onlyFreshClamp = singleFreshExactControllerReplyClamp();
          const onlyFreshContract =
            onlyFreshClamp ||
            singleFreshFinalVisibleContractDelivery() ||
            (await loadFreshFinalVisibleContractDeliveryFromLifecycle(resolveWorkspaceDir(api, undefined)));
          if (onlyFreshContract?.turnId) {
            pending = {
              sessionKey: onlyFreshContract.sessionKey,
              turnId: onlyFreshContract.turnId,
              exactControllerReplyOnly: onlyFreshContract.content,
            };
            if (normalizedTarget) {
              pendingTelegramSendByChatId.set(normalizedTarget, pending);
            }
          }
        }
        if (pending?.turnId) {
          const deliveredAt = nowIso();
          const deliveryMessageId = extractTelegramDeliveryMessageIdFromSentEvent(event);
          api.logger?.info?.(
            `[brain-autorecall] telegram message_sent observed for session ${pending.sessionKey} turn=${pending.turnId} chat=${normalizedTarget || rawTarget} message=${deliveryMessageId || "missing"}`,
          );
          const patch: GatewayTurnTelemetry = {
            ...(gatewayTurnTelemetryBySession.get(pending.sessionKey) ?? {
              sessionKey: pending.sessionKey,
            }),
            turnId: pending.turnId,
            telegramSendCompletedAt: deliveredAt,
            telegramDeliveryMessageId: deliveryMessageId,
            telegramDeliveryTarget: normalizedTarget || rawTarget,
          };
          gatewayTurnTelemetryBySession.set(pending.sessionKey, patch);
          await patchTurnTelemetry(resolveWorkspaceDir(api, undefined), pending.turnId, patch);
          if (event?.success) {
            const receiptResult = await runMeAnnaCtlCommand(
              resolveWorkspaceDir(api, undefined),
              "record-telegram-delivery-receipt",
              {
                turnId: pending.turnId,
                sessionKey: pending.sessionKey,
                deliveryMessageId,
                telegramDeliveryMessageId: deliveryMessageId,
                target: normalizedTarget || rawTarget,
                to: rawTarget,
                content: typeof event?.content === "string" ? event.content : "",
                accountId: ctx?.accountId ?? "",
                deliveredAt,
                telegramSendCompletedAt: deliveredAt,
              },
              15_000,
            );
            api.logger?.info?.(
              `[brain-autorecall] telegram delivery receipt record result turn=${pending.turnId} status=${String(receiptResult?.status ?? "missing")} reason=${String(receiptResult?.reason ?? "")}`,
            );
          }
          pendingTelegramSendByChatId.delete(normalizedTarget);
          exactControllerReplyClampBySession.delete(pending.sessionKey);
          finalVisibleContractDeliveryBySession.delete(pending.sessionKey);
        } else if (event?.success) {
          const deliveryMessageId = extractTelegramDeliveryMessageIdFromSentEvent(event);
          api.logger?.warn?.(
            `[brain-autorecall] telegram message_sent had no attachable controller turn chat=${normalizedTarget || rawTarget} message=${deliveryMessageId || "missing"}`,
          );
        }
      }
      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;
      if (!resolveTelegramMirrorEnabled(rawCfg)) {
        return;
      }
      const mirrorTo = resolveTelegramMirrorTo(rawCfg);
      if (!mirrorTo || !event?.success) {
        return;
      }

      const contentRaw = typeof event?.content === "string" ? event.content.trim() : "";
      if (!contentRaw) {
        return;
      }
      if (/^NO_REPLY$/i.test(contentRaw) || /^HEARTBEAT_OK$/i.test(contentRaw)) {
        return;
      }

      const sentTo = rawTarget;
      if (channelId === "telegram" && sentTo === mirrorTo) {
        return;
      }

      const content =
        contentRaw.length <= TELEGRAM_MIRROR_MAX_CONTENT_CHARS
          ? contentRaw
          : `${contentRaw.slice(0, TELEGRAM_MIRROR_MAX_CONTENT_CHARS - 3)}...`;
      const dedupeMs = resolveTelegramMirrorDedupeMs(rawCfg);
      const nowMs = Date.now();
      const mirrorKey = createHash("sha1")
        .update([channelId || "", sentTo, mirrorTo, content].join("|"))
        .digest("hex")
        .slice(0, 18);
      const lastSentAt = telegramMirrorRecentByKey.get(mirrorKey);
      if (typeof lastSentAt === "number" && nowMs - lastSentAt < dedupeMs) {
        return;
      }
      telegramMirrorRecentByKey.set(mirrorKey, nowMs);
      for (const [key, seenAt] of telegramMirrorRecentByKey) {
        if (nowMs - seenAt > dedupeMs * 4) {
          telegramMirrorRecentByKey.delete(key);
        }
      }

      const inFlightKey = `${mirrorTo}|${mirrorKey}`;
      if (telegramMirrorInFlight.has(inFlightKey)) {
        return;
      }
      telegramMirrorInFlight.add(inFlightKey);

      try {
        await api.runtime?.channel?.telegram?.sendMessageTelegram?.(mirrorTo, content, {
          accountId: resolveTelegramMirrorAccountId(rawCfg),
          plainText: content,
        });
      } catch (err) {
        api.logger?.debug?.(`[brain-autorecall] telegram mirror send failed: ${String(err)}`);
      } finally {
        telegramMirrorInFlight.delete(inFlightKey);
      }
    },
    { priority: 30 },
  );

  api.on(
    "agent_end",
    async (
      event: { messages: unknown[]; success: boolean },
      ctx: { sessionKey?: string; workspaceDir?: string; agentId?: string },
    ) => {
      const workspaceDir = resolveWorkspaceDir(api, ctx);
      const rawCfg: BrainAutoRecallConfig = (api.pluginConfig ?? {}) as BrainAutoRecallConfig;
      const promoteAfterHits = clampInt(rawCfg.promoteAfterHits, 1, 50, DEFAULT_PROMOTE_AFTER_HITS);
      const gcIntervalMinutes = clampInt(rawCfg.gcIntervalMinutes, 1, 24 * 60, DEFAULT_GC_INTERVAL_MINUTES);
      const runLogEnabled = typeof rawCfg.runLogEnabled === "boolean" ? rawCfg.runLogEnabled : DEFAULT_RUNLOG_ENABLED;
      const runLogRotateBytes = clampInt(
        rawCfg.runLogRotateBytes,
        100_000,
        50_000_000,
        DEFAULT_RUNLOG_ROTATE_BYTES,
      );
      const errorLearningEnabled =
        typeof rawCfg.errorLearningEnabled === "boolean" ? rawCfg.errorLearningEnabled : DEFAULT_ERROR_LEARNING_ENABLED;

      const sessionKey = normalizeSessionKey(ctx?.sessionKey);
      const bodySession = isBodySessionKey(sessionKey);
      const continuityCanonicalSessionKey = continuityCanonicalBySession.get(sessionKey) ?? canonicalizeSessionKey(sessionKey, "");
      const accessed = pendingScratchAccessBySession.get(sessionKey);
      pendingScratchAccessBySession.delete(sessionKey);
      const wroteScratch = pendingScratchWritesBySession.get(sessionKey);
      pendingScratchWritesBySession.delete(sessionKey);
      const signatureEvents = pendingSignatureEventsBySession.get(sessionKey) ?? [];
      pendingSignatureEventsBySession.delete(sessionKey);
      const policyTransitions = pendingPolicyTransitionsBySession.get(sessionKey) ?? [];
      pendingPolicyTransitionsBySession.delete(sessionKey);
      const pathAccesses = consumePathAccesses(sessionKey);
      recallQueryClassBySession.delete(sessionKey);
      const toolResultCaptureStats = takeToolResultCaptureStats(sessionKey);
      const persistedFailureEventsFromQueue = signatureEvents.filter(
        (evt) => evt.captureSource === "tool_result_persist" && evt.outcome === "failure",
      ).length;
      const persistedFailureEventsCaptured = Math.max(
        toolResultCaptureStats.persistedFailureEvents,
        persistedFailureEventsFromQueue,
      );
      const persistedFailureCoverageGap = Math.max(0, toolResultCaptureStats.persistedFailures - persistedFailureEventsCaptured);
      const toolIntents = pendingToolIntentsBySession.get(sessionKey) ?? [];
      pendingToolIntentsBySession.delete(sessionKey);
      const executivePlan = executiveTurnPlanBySession.get(sessionKey);
      let meAnnaTurn = meAnnaTurnBySession.get(sessionKey);
      const blockedToolEvents = blockedToolEventsBySession.get(sessionKey) ?? [];
      blockedToolEventsBySession.delete(sessionKey);
      const pendingTransportMeta = pendingTransportMetaBySession.get(sessionKey) ?? {};
      pendingTransportMetaBySession.delete(sessionKey);
      processedToolResultCallIdsBySession.delete(sessionKey);
      processedToolResultFingerprintsBySession.delete(sessionKey);
      activePolicyBySession.delete(sessionKey);
      const tuneContext = policyTuneContextBySession.get(sessionKey);
      const explicitRemember = Boolean(explicitRememberBySession.get(sessionKey));
      explicitRememberBySession.delete(sessionKey);

      const prompt = lastPromptBySession.get(sessionKey) ?? "";
      lastPromptBySession.delete(sessionKey);
      const directTelegramChatId = directTelegramChatIdFromSessionKey(sessionKey);
      const replyCommittedAt = nowIso();
      const exactControllerReplyClamp = exactControllerReplyClampForSession(sessionKey);
      const latestAssistantMessageRaw = extractLatestMessageObject(Array.isArray(event?.messages) ? event.messages : [], ["assistant"]);
      const latestAssistantMessage = exactControllerReplyClamp
        ? replaceAssistantMessageText(latestAssistantMessageRaw, exactControllerReplyClamp)
        : latestAssistantMessageRaw;
      const latestAssistantText = exactControllerReplyClamp || extractLatestMessageText(Array.isArray(event?.messages) ? event.messages : [], ["assistant"]);
      const latestTurnTelemetry = gatewayTurnTelemetryBySession.get(sessionKey) ?? {};
      const finalReplyVisible = Boolean(
        stripReplyScaffoldingFromText(latestAssistantText).trim() &&
          !/^(NO_REPLY|HEARTBEAT_OK)$/i.test(stripReplyScaffoldingFromText(latestAssistantText).trim()),
      );
      const latestAssistantCallMetadata = {
        ...(extractCallMetadataFromMessage(latestAssistantMessage) ?? {}),
        ...(pendingTransportMeta ?? {}),
        ...(latestTurnTelemetry ?? {}),
        replyCommittedAt,
      } as TurnEndCallMetadata;
      const replayKeyForSession = telegramDirectReplayKey(
        sessionKey,
        typeof latestAssistantCallMetadata.sourceMessageId === "string"
          ? latestAssistantCallMetadata.sourceMessageId
          : "",
      );
      if (replayKeyForSession) {
        const existingReplay = telegramDirectReplayByKey.get(replayKeyForSession);
        if (existingReplay) {
          telegramDirectReplayByKey.set(replayKeyForSession, {
            ...existingReplay,
            completed: true,
            seenAtMs: Date.now(),
          });
        }
      }
      if (!meAnnaTurn?.turnId && !bodySession) {
        const pendingLifecycleTurn = await loadPendingMainTurnFromLifecycle(workspaceDir, sessionKey, {
          notBeforeIso:
            typeof latestTurnTelemetry.gatewayHookStartedAt === "string"
              ? latestTurnTelemetry.gatewayHookStartedAt
              : "",
          maxAgeMs: PENDING_LIFECYCLE_TURN_BACKFILL_MAX_AGE_MS,
        });
        if (pendingLifecycleTurn?.turnId) {
          meAnnaTurn = {
            status: "PASS",
            turnId: pendingLifecycleTurn.turnId,
            sessionKey: pendingLifecycleTurn.sessionKey,
            authorityClass: pendingLifecycleTurn.authorityClass,
            verificationState: pendingLifecycleTurn.verificationState,
          } as MeAnnaTurnStartResult;
        }
      }

      const draft = runLogEnabled ? runLogDraftBySession.get(sessionKey) : undefined;
      let meAnnaSummary = draft?.meAnna;
      let meAnnaTurnEnd: MeAnnaTurnEndResult | null = null;
      if (meAnnaTurn?.turnId) {
        const updatedTelemetry: GatewayTurnTelemetry = {
          ...(gatewayTurnTelemetryBySession.get(sessionKey) ?? {
            sessionKey,
          }),
          turnId: meAnnaTurn.turnId,
          replyCommittedAt,
          toolWorkCompletedAt:
            toolIntents.length > 0
              ? (latestTurnTelemetry.toolWorkCompletedAt as string) || nowIso()
              : latestTurnTelemetry.toolWorkCompletedAt as string,
        };
        gatewayTurnTelemetryBySession.set(sessionKey, updatedTelemetry);
        await patchTurnTelemetry(workspaceDir, meAnnaTurn.turnId, updatedTelemetry);
        if (directTelegramChatId) {
          pendingTelegramSendByChatId.set(directTelegramChatId, {
            sessionKey,
            turnId: meAnnaTurn.turnId,
            exactControllerReplyOnly: exactControllerReplyClampForSession(sessionKey) || undefined,
          });
        }
        try {
          const startDispatches = Array.isArray(meAnnaTurn.dispatches) ? meAnnaTurn.dispatches : [];
          const changedPaths = deriveChangedPathsFromToolIntents(toolIntents);
          const verificationEvidence = deriveVerificationEvidence(startDispatches);
          const meAnnaEndRaw = await runMeAnnaCtlCommand(workspaceDir, "turn-end", {
            turnId: meAnnaTurn.turnId,
            sessionKey: meAnnaTurn.sessionKey || sessionKey,
            success: Boolean(event?.success || finalReplyVisible),
            prompt,
            assistantText: latestAssistantText,
            callMetadata: {
              ...latestAssistantCallMetadata,
              ...updatedTelemetry,
            },
            toolNames: toolIntents.map((intent) => intent.toolName).filter(Boolean),
            dispatches: startDispatches,
            blockedEvents: blockedToolEvents,
            changedPaths,
            verificationEvidence,
            implementationTruthSummary: buildImplementationTruthSummary(latestAssistantText, changedPaths),
          });
          const meAnnaEnd =
            meAnnaEndRaw && typeof meAnnaEndRaw.status === "string"
              ? (meAnnaEndRaw as unknown as MeAnnaTurnEndResult)
              : null;
          if (meAnnaEnd?.status && meAnnaEnd.status.toUpperCase() !== "FAIL") {
            meAnnaTurnEnd = meAnnaEnd;
            const endCommitments = Array.isArray(meAnnaEnd.commitments) ? meAnnaEnd.commitments : [];
            meAnnaSummary = {
              authorityClass:
                meAnnaEnd.authorityClass ||
                meAnnaTurn.plan?.authorityClass ||
                meAnnaTurn.authorityClass ||
                "",
              verificationState:
                meAnnaEnd.verificationState ||
                meAnnaEnd.verification?.status ||
                meAnnaTurn.plan?.verificationState ||
                meAnnaTurn.verificationState ||
                "",
              nextAction: meAnnaEnd.nextAction || meAnnaTurn.plan?.nextAction || meAnnaTurn.nextAction || undefined,
              dispatches: startDispatches,
              commitmentsPreview: endCommitments
                .map((item) => {
                  const title = typeof item?.title === "string" ? item.title.trim() : "";
                  const nextAction = typeof item?.nextAction === "string" ? item.nextAction.trim() : "";
                  return title ? `${title}${nextAction ? ` -> ${nextAction}` : ""}` : "";
                })
                .filter(Boolean)
                .slice(0, 4),
              recoverySummary: typeof meAnnaEnd.recovery?.summary === "string" ? meAnnaEnd.recovery.summary : undefined,
              provider: meAnnaEnd.provider || meAnnaTurn.provider,
              winner: meAnnaEnd.winner || meAnnaTurn.winner,
              promotionState: meAnnaEnd.promotionState || meAnnaTurn.promotionState,
              shadow: typeof meAnnaEnd.shadow === "boolean" ? meAnnaEnd.shadow : meAnnaTurn.shadow,
              blockedEvents: Array.isArray(meAnnaEnd.blockedEvents) ? meAnnaEnd.blockedEvents.length : blockedToolEvents.length,
            };
            if (draft) {
              draft.meAnna = meAnnaSummary;
            }
          } else if (meAnnaEndRaw?.reason) {
            api.logger?.debug?.(`[brain-autorecall] me_anna turn-end unavailable: ${String(meAnnaEndRaw.reason)}`);
          }
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] me_anna turn-end failed: ${String(err)}`);
        }
        const postTurnEndTelemetry = gatewayTurnTelemetryBySession.get(sessionKey);
        const postTurnEndDeliveryMessageId =
          typeof postTurnEndTelemetry?.telegramDeliveryMessageId === "string"
            ? postTurnEndTelemetry.telegramDeliveryMessageId.trim()
            : "";
        if (postTurnEndDeliveryMessageId) {
          const postTurnEndReceiptText =
            exactControllerReplyClampForSession(sessionKey) ||
            (finalVisibleContractDeliveryBySession.get(sessionKey)?.content ?? "") ||
            stripReplyScaffoldingFromText(latestAssistantText).trim();
          const postTurnEndReceiptResult = await runMeAnnaCtlCommand(
            workspaceDir,
            "record-telegram-delivery-receipt",
            {
              turnId: meAnnaTurn.turnId,
              sessionKey: meAnnaTurn.sessionKey || sessionKey,
              deliveryMessageId: postTurnEndDeliveryMessageId,
              telegramDeliveryMessageId: postTurnEndDeliveryMessageId,
              target:
                typeof postTurnEndTelemetry?.telegramDeliveryTarget === "string"
                  ? postTurnEndTelemetry.telegramDeliveryTarget.trim()
                  : directTelegramChatId || "",
              content: postTurnEndReceiptText,
              deliveredAt:
                typeof postTurnEndTelemetry?.telegramSendCompletedAt === "string"
                  ? postTurnEndTelemetry.telegramSendCompletedAt
                  : nowIso(),
              telegramSendCompletedAt:
                typeof postTurnEndTelemetry?.telegramSendCompletedAt === "string"
                  ? postTurnEndTelemetry.telegramSendCompletedAt
                  : nowIso(),
            },
            15_000,
          );
          api.logger?.info?.(
            `[brain-autorecall] post-turn-end telegram receipt reconcile turn=${meAnnaTurn.turnId} status=${String(postTurnEndReceiptResult?.status ?? "missing")} reason=${String(postTurnEndReceiptResult?.reason ?? "")}`,
          );
        }
      }

      const wroteScratchSet = new Set<string>(wroteScratch ? Array.from(wroteScratch) : []);
      const dirtyForIndex = new Set<string>(Array.from(wroteScratchSet));
      const promotions: Array<{ from: string; to: string; archivedTo?: string; mode: "reinforced" | "immediate" }> = [];
      const gcArchived: Array<{ from: string; to: string }> = [];
      let autoCaptureCandidatesCount = 0;
      const autoCaptureCreated: string[] = [];
      const currentMainDirectTurnClass = firstNonEmptyTrimmedString(
        meAnnaTurnEnd?.mainDirectTurnClass,
        meAnnaTurn?.mainDirectTurnClass,
        latestTurnTelemetry.mainDirectTurnClass,
        pendingTransportMeta.mainDirectTurnClass,
      );
      const cleanedAssistantAnswerForCapture = stripReplyScaffoldingFromText(latestAssistantText).trim();
      const pendingDurableSemantic = pendingDurableSemanticAnswerBySession.get(sessionKey) ?? null;
      const shouldCaptureConfirmedDurableSemantic =
        Boolean(pendingDurableSemantic) &&
        (isExplicitDurableSemanticConfirmationPrompt(prompt) || isExplicitStoreDirectivePrompt(prompt));
      if (shouldCaptureConfirmedDurableSemantic && pendingDurableSemantic) {
        try {
          const candidate = buildConfirmedDurableSemanticCandidate({
            answerPrompt: pendingDurableSemantic.prompt,
            answerText: pendingDurableSemantic.answer,
            questionTurnRef: pendingDurableSemantic.turnId,
            answerTurnRef: pendingDurableSemantic.turnId,
            confirmationTurnRef: meAnnaTurn?.turnId || "",
            ttlDays: DEFAULT_AUTOCAPTURE_TTL_DAYS,
          });
          if (candidate) {
            const rel = await upsertAutoCaptureScratchNode(workspaceDir, candidate);
            if (rel) {
              wroteScratchSet.add(rel);
              dirtyForIndex.add(rel);
              autoCaptureCreated.push(rel);
              autoCaptureCandidatesCount += 1;
            }
          }
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] durable semantic confirmation capture failed: ${String(err)}`);
        }
      }
      const ingestionEnabled =
        typeof rawCfg.ingestionEnabled === "boolean" ? rawCfg.ingestionEnabled : DEFAULT_INGESTION_ENABLED;
      const autoTuneEnabled =
        typeof rawCfg.autoTuneEnabled === "boolean" ? rawCfg.autoTuneEnabled : DEFAULT_AUTOTUNE_ENABLED;
      const hebbianEnabled =
        typeof rawCfg.hebbianEnabled === "boolean" ? rawCfg.hebbianEnabled : DEFAULT_HEBBIAN_ENABLED;
      const structuralEnabled =
        typeof rawCfg.structuralEnabled === "boolean" ? rawCfg.structuralEnabled : DEFAULT_STRUCTURAL_ENABLED;
      const continuityEnabled =
        typeof rawCfg.continuityEnabled === "boolean" ? rawCfg.continuityEnabled : DEFAULT_CONTINUITY_ENABLED;
      const continuitySessionEnabled = continuityEnabled && !bodySession;
      const sqliteStateAuthority = resolveSqliteStateAuthorityMode(rawCfg);
      const sqliteStateMirrorJsonWrites = resolveSqliteStateMirrorJsonWrites(rawCfg);
      const sqliteStateReadFallbackToJson = resolveSqliteStateReadFallbackToJson(rawCfg);
      const sqliteStateWriteFallbackToJsonOnError = resolveSqliteStateWriteFallbackToJsonOnError(rawCfg);
      if (
        currentMainDirectTurnClass === "durable_semantic" &&
        cleanedAssistantAnswerForCapture &&
        !isDurableSemanticUncertaintyAnswer(cleanedAssistantAnswerForCapture)
      ) {
        pendingDurableSemanticAnswerBySession.set(sessionKey, {
          turnId: meAnnaTurn?.turnId || "",
          prompt,
          answer: cleanedAssistantAnswerForCapture,
          capturedAt: nowIso(),
        });
      } else if (shouldCaptureConfirmedDurableSemantic || prompt.trim()) {
        pendingDurableSemanticAnswerBySession.delete(sessionKey);
      }
      if (!directTelegramChatId && !exactControllerReplyClampForSession(sessionKey)) {
        exactControllerReplyClampBySession.delete(sessionKey);
        finalVisibleContractDeliveryBySession.delete(sessionKey);
      }
      let errorLearningSummary = {
        eventsCount: 0,
        touchedCount: 0,
        suggestCount: 0,
        preflightCount: 0,
        enforceCount: 0,
        promoteCount: 0,
        demoteCount: 0,
        holdCount: 0,
        capturedBeforeToolCallCount: 0,
        capturedAfterToolCallCount: 0,
        capturedToolResultPersistCount: 0,
        capturedUnknownCount: 0,
        transitionRate: 0,
        demotionLagMsAvg: null as number | null,
        flapRate: 0,
        flapCount: 0,
        directionalTransitionCount: 0,
      };
      let ingestionSummary = defaultIngestionSummary(ingestionEnabled);
      let hebbianSummary: HebbianUpdateSummary = {
        enabled: hebbianEnabled,
        accessCount: pathAccesses.length,
        uniquePaths: 0,
        pairsReinforced: 0,
        nodeCount: 0,
        edgeCount: 0,
      };
      let structuralSummary: StructuralUpdateSummary = {
        enabled: structuralEnabled,
        accessCount: pathAccesses.length,
        uniquePaths: 0,
        parsedFiles: 0,
        edgesReinforced: 0,
        nodeCount: 0,
        edgeCount: 0,
        treeSitterUsed: false,
        treeSitterAvailable: false,
      };
      const baselineThresholds = resolveSignatureThresholds(rawCfg);
      const autoTuneCreditContract = resolveAutoTuneCreditContract(rawCfg);
      let policyTunerSummary = defaultPolicyTunerSummary(
        autoTuneEnabled,
        baselineThresholds,
        tuneContext?.stage ?? "shadow",
        tuneContext?.variant ?? "control",
        autoTuneCreditContract,
      );
      let continuitySummary: SessionContinuitySummary = {
        enabled: continuitySessionEnabled,
        canonicalSessionKey: continuityCanonicalSessionKey,
        injectedLineCount: draft?.continuity?.injectedLineCount ?? 0,
        runCount: draft?.continuity?.runCount ?? 0,
        episodeRefsCount: 0,
        transitionRefsCount: 0,
        episodeIdsCount: 0,
        transitionIdsCount: 0,
      };
      let executiveSummary = draft?.executive;

      if (errorLearningEnabled) {
        try {
          const signatureState = await loadSignatureState(workspaceDir);
          const counts = countPolicyLevels(signatureState.entries);
          errorLearningSummary.suggestCount = counts.suggestCount;
          errorLearningSummary.preflightCount = counts.preflightCount;
          errorLearningSummary.enforceCount = counts.enforceCount;
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] error learning summary load failed: ${String(err)}`);
        }
      }

      const autoCaptureEnabled =
        typeof rawCfg.autoCaptureEnabled === "boolean" ? rawCfg.autoCaptureEnabled : DEFAULT_AUTOCAPTURE_ENABLED;
      const autoCaptureMaxPerRun = clampInt(rawCfg.autoCaptureMaxPerRun, 0, 10, DEFAULT_AUTOCAPTURE_MAX_PER_RUN);
      const autoCaptureTtlDays = clampInt(rawCfg.autoCaptureTtlDays, 1, 365, DEFAULT_AUTOCAPTURE_TTL_DAYS);
      const autoCaptureMaxPromptChars = clampInt(
        rawCfg.autoCaptureMaxPromptChars,
        200,
        20000,
        DEFAULT_AUTOCAPTURE_MAX_PROMPT_CHARS,
      );

      if (autoCaptureEnabled && autoCaptureMaxPerRun > 0 && prompt && !isMaintenancePromptForCapture(prompt)) {
        try {
          const caps = extractAutoCaptureCandidates(prompt, {
            maxPromptChars: autoCaptureMaxPromptChars,
            explicitRemember,
            ttlDays: autoCaptureTtlDays,
          }).slice(0, autoCaptureMaxPerRun);

          autoCaptureCandidatesCount = caps.length;

          for (const cap of caps) {
            const rel = await upsertAutoCaptureScratchNode(workspaceDir, cap);
            if (rel) {
              wroteScratchSet.add(rel);
              dirtyForIndex.add(rel);
              autoCaptureCreated.push(rel);
            }
          }
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] auto-capture failed: ${String(err)}`);
        }
      }

      const hasToolResultCaptureStats =
        toolResultCaptureStats.matchedIntents > 0 ||
        toolResultCaptureStats.unmatchedResults > 0 ||
        toolResultCaptureStats.dedupeSkipped > 0 ||
        toolResultCaptureStats.persistedResults > 0 ||
        toolResultCaptureStats.persistedFailures > 0 ||
        toolResultCaptureStats.persistedFailureEvents > 0;

      if (
        (!accessed || accessed.size === 0) &&
        wroteScratchSet.size === 0 &&
        gcIntervalMinutes <= 0 &&
        signatureEvents.length === 0 &&
        policyTransitions.length === 0 &&
        !hasToolResultCaptureStats &&
        !meAnnaTurn &&
        !ingestionEnabled &&
        (!hebbianEnabled || pathAccesses.length === 0) &&
        (!structuralEnabled || pathAccesses.length === 0) &&
        !autoTuneEnabled
      ) {
        runLogDraftBySession.delete(sessionKey);
        pendingPathAccessBySession.delete(sessionKey);
        policyThresholdsBySession.delete(sessionKey);
        policyTuneContextBySession.delete(sessionKey);
        continuityCanonicalBySession.delete(sessionKey);
        executiveTurnPlanBySession.delete(sessionKey);
            meAnnaTurnBySession.delete(sessionKey);
            pendingDurableSemanticAnswerBySession.delete(sessionKey);
            exactControllerReplyClampBySession.delete(sessionKey);
            finalVisibleContractDeliveryBySession.delete(sessionKey);
        blockedToolEventsBySession.delete(sessionKey);
        return;
      }

      const state = await loadHitsState(workspaceDir);

      const shouldPromoteImmediately = async (scratchRelPath: string) => {
        if (explicitRemember) {
          return true;
        }
        const abs = toAbsPath(workspaceDir, scratchRelPath);
        try {
          const text = await fs.readFile(abs, "utf8");
          return /^promote_hint:\s*true\s*$/im.test(text);
        } catch {
          return false;
        }
      };

      const touchedAt = nowIso();
      for (const scratchRelPath of accessed ? Array.from(accessed) : []) {
        if (!scratchRelPath.startsWith("brain/scratch/") || isExcludedRecallPath(scratchRelPath)) {
          continue;
        }
        const existing = state.entries[scratchRelPath];
        const nextHits = (existing?.hits ?? 0) + 1;
        state.entries[scratchRelPath] = {
          hits: nextHits,
          firstAccessedAt: existing?.firstAccessedAt ?? touchedAt,
          lastAccessedAt: touchedAt,
          promotedAt: existing?.promotedAt,
          promotedTo: existing?.promotedTo,
          archivedAt: existing?.archivedAt,
          archivedTo: existing?.archivedTo,
        };

        if (!existing?.promotedAt && !existing?.archivedAt && nextHits >= promoteAfterHits) {
          try {
            const promoted = await promoteScratch(workspaceDir, scratchRelPath);
            if (promoted?.promotedTo) {
              state.entries[scratchRelPath] = {
                ...state.entries[scratchRelPath],
                promotedAt: nowIso(),
                promotedTo: promoted.promotedTo,
                archivedAt: promoted.archivedTo ? nowIso() : state.entries[scratchRelPath]?.archivedAt,
                archivedTo: promoted.archivedTo ?? state.entries[scratchRelPath]?.archivedTo,
              };
              promotions.push({ from: scratchRelPath, to: promoted.promotedTo, archivedTo: promoted.archivedTo, mode: "reinforced" });
              dirtyForIndex.add(scratchRelPath);
              dirtyForIndex.add(promoted.promotedTo);
              if (promoted.archivedTo) {
                dirtyForIndex.add(promoted.archivedTo);
              }
            }
          } catch (err) {
            api.logger?.debug?.(`[brain-autorecall] promote failed for ${scratchRelPath}: ${String(err)}`);
          }
        }
      }

      // Immediate promotion path for explicit remembers / promote_hint scratch writes.
      for (const scratchRelPath of Array.from(wroteScratchSet)) {
        if (!scratchRelPath.startsWith("brain/scratch/") || isExcludedRecallPath(scratchRelPath)) {
          continue;
        }
        const existing = state.entries[scratchRelPath];
        if (existing?.promotedAt || existing?.archivedAt) {
          continue;
        }
        let shouldPromote = false;
        try {
          shouldPromote = await shouldPromoteImmediately(scratchRelPath);
        } catch {
          shouldPromote = explicitRemember;
        }
        if (!shouldPromote) {
          continue;
        }
        try {
          const promoted = await promoteScratch(workspaceDir, scratchRelPath);
          if (promoted?.promotedTo) {
            state.entries[scratchRelPath] = {
              hits: Math.max(existing?.hits ?? 0, promoteAfterHits),
              firstAccessedAt: existing?.firstAccessedAt ?? touchedAt,
              lastAccessedAt: touchedAt,
              promotedAt: nowIso(),
              promotedTo: promoted.promotedTo,
              archivedAt: promoted.archivedTo ? nowIso() : existing?.archivedAt,
              archivedTo: promoted.archivedTo ?? existing?.archivedTo,
            };
            promotions.push({ from: scratchRelPath, to: promoted.promotedTo, archivedTo: promoted.archivedTo, mode: "immediate" });
            dirtyForIndex.add(scratchRelPath);
            dirtyForIndex.add(promoted.promotedTo);
            if (promoted.archivedTo) {
              dirtyForIndex.add(promoted.archivedTo);
            }
          }
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] immediate promote failed for ${scratchRelPath}: ${String(err)}`);
        }
      }

      const lastGcAt = state.gc?.lastRunAt ? Date.parse(state.gc.lastRunAt) : 0;
      const shouldGc = !Number.isFinite(lastGcAt) || Date.now() - lastGcAt > gcIntervalMinutes * 60_000;
      if (shouldGc) {
        try {
          const gcChanged = await gcScratch(workspaceDir, state);
          for (const m of gcChanged) {
            if (!m) {
              continue;
            }
            dirtyForIndex.add(m.from);
            dirtyForIndex.add(m.to);
            gcArchived.push(m);
          }
          state.gc = { lastRunAt: nowIso() };
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] scratch GC failed: ${String(err)}`);
        }
      }

      await writeHitsState(workspaceDir, state);

      if (errorLearningEnabled) {
        const touched = new Set(signatureEvents.map((e) => e.signature));
        errorLearningSummary.eventsCount = signatureEvents.length;
        errorLearningSummary.touchedCount = touched.size;
        for (const evt of signatureEvents) {
          if (evt.captureSource === "before_tool_call") {
            errorLearningSummary.capturedBeforeToolCallCount += 1;
          } else if (evt.captureSource === "after_tool_call") {
            errorLearningSummary.capturedAfterToolCallCount += 1;
          } else if (evt.captureSource === "tool_result_persist") {
            errorLearningSummary.capturedToolResultPersistCount += 1;
          } else {
            errorLearningSummary.capturedUnknownCount += 1;
          }
        }
        for (const tr of policyTransitions) {
          if (tr.kind === "promote") {
            errorLearningSummary.promoteCount += 1;
          } else if (tr.kind === "demote") {
            errorLearningSummary.demoteCount += 1;
          } else if (tr.kind === "hold") {
            errorLearningSummary.holdCount += 1;
          }
        }

        const directionalBySignature = new Map<string, PolicyTransitionKind>();
        const demotionLagsMs: number[] = [];
        for (const tr of policyTransitions) {
          if (tr.kind === "demote") {
            const lagMs = typeof tr.lagMsSincePromote === "number" ? tr.lagMsSincePromote : Number.NaN;
            if (Number.isFinite(lagMs) && lagMs >= 0) {
              demotionLagsMs.push(Math.trunc(lagMs));
            }
          }

          if (tr.kind !== "promote" && tr.kind !== "demote") {
            continue;
          }

          errorLearningSummary.directionalTransitionCount += 1;
          const prevDirection = directionalBySignature.get(tr.signature);
          if (prevDirection && prevDirection !== tr.kind) {
            errorLearningSummary.flapCount += 1;
          }
          directionalBySignature.set(tr.signature, tr.kind);
        }

        errorLearningSummary.transitionRate =
          signatureEvents.length > 0 ? Number((policyTransitions.length / signatureEvents.length).toFixed(4)) : 0;
        errorLearningSummary.flapRate =
          errorLearningSummary.directionalTransitionCount > 0
            ? Number((errorLearningSummary.flapCount / errorLearningSummary.directionalTransitionCount).toFixed(4))
            : 0;
        errorLearningSummary.demotionLagMsAvg =
          demotionLagsMs.length > 0
            ? Math.trunc(demotionLagsMs.reduce((sum, value) => sum + value, 0) / demotionLagsMs.length)
            : null;
      }

      hebbianSummary = await updateHebbianGraphFromAccesses({
        workspaceDir,
        rawCfg,
        accesses: pathAccesses,
        logger: api.logger,
      });

      structuralSummary = await updateStructuralGraphFromAccesses({
        workspaceDir,
        rawCfg,
        accesses: pathAccesses,
        logger: api.logger,
      });

      ingestionSummary = await runPhase7Ingestion(workspaceDir, rawCfg, dirtyForIndex, api.logger, {
        sessionKey,
        signatures: signatureEvents.map((evt) => evt.signature),
      });

      policyTunerSummary = await runPhase8PolicyTuner({
        workspaceDir,
        rawCfg,
        sessionKey,
        prompt,
        signatureEvents,
        unmatchedResults: toolResultCaptureStats.unmatchedResults,
        flapRate: errorLearningSummary.flapRate,
        transitionRate: errorLearningSummary.transitionRate,
        logger: api.logger,
      });

      if (continuitySessionEnabled) {
        const continuityWindowRuns = clampInt(rawCfg.continuityWindowRuns, 2, 60, DEFAULT_CONTINUITY_WINDOW_RUNS);
        const continuityPathMax = clampInt(rawCfg.continuityPathMax, 4, 80, DEFAULT_CONTINUITY_PATH_MAX);
        const continuitySignatureMax = clampInt(
          rawCfg.continuitySignatureMax,
          0,
          24,
          DEFAULT_CONTINUITY_SIGNATURE_MAX,
        );
        const continuityFreshHalfLifeDays = clampInt(
          rawCfg.continuityFreshHalfLifeDays,
          1,
          60,
          DEFAULT_CONTINUITY_FRESH_HALFLIFE_DAYS,
        );
        const continuityEpisodeMax = clampInt(rawCfg.continuityEpisodeMax, 0, 24, DEFAULT_CONTINUITY_EPISODE_MAX);
        const continuityTransitionMax = clampInt(
          rawCfg.continuityTransitionMax,
          0,
          24,
          DEFAULT_CONTINUITY_TRANSITION_MAX,
        );
        const continuitySessionTtlDays = clampInt(
          rawCfg.continuitySessionTtlDays,
          7,
          365,
          DEFAULT_CONTINUITY_SESSION_TTL_DAYS,
        );
        const promptPreview = resolveContinuityPromptPreviewForCapture(prompt, event?.messages);
        const touchedPaths = compactUniqueTail(
          [
            ...pathAccesses.map((p) => p.path),
            ...Array.from(wroteScratchSet),
            ...promotions.map((p) => p.to),
            ...promotions.map((p) => p.from),
          ],
          continuityPathMax,
        );
        const injectedPaths = compactUniqueTail(draft?.recall?.injectedPaths ?? [], continuityPathMax);
        const signatures = compactUniqueTail(
          signatureEvents.map((evt) => evt.signature),
          continuitySignatureMax,
        );
        const episodeRefs = compactUniqueTail(
          signatureEvents
            .map((evt) => continuityEpisodeRef(evt))
            .filter((x) => typeof x === "string" && x.length > 0),
          continuityEpisodeMax,
        );
        const transitionRefs = compactUniqueTail(
          policyTransitions
            .map((tr) => continuityTransitionRef(tr))
            .filter((x) => typeof x === "string" && x.length > 0),
          continuityTransitionMax,
        );
        const episodeIds = compactUniqueTail(
          Array.isArray(ingestionSummary.linkedEpisodeIds) ? ingestionSummary.linkedEpisodeIds : [],
          continuityEpisodeMax,
        );
        const transitionIds = compactUniqueTail(
          policyTransitions
            .map((tr) => (typeof tr?.id === "string" && tr.id.trim() ? tr.id : policyTransitionStableId(tr)))
            .filter((x) => typeof x === "string" && x.length > 0),
          continuityTransitionMax,
        );
        if (continuityCanonicalSessionKey) {
          try {
            continuitySummary = await withBrainStateLock(workspaceDir, async () => {
              const continuityState = await loadSessionContinuityState(workspaceDir, {
                authorityMode: sqliteStateAuthority,
                readFallbackToJson: sqliteStateReadFallbackToJson,
                logger: api.logger,
              });

            for (const [key, rawEntry] of Object.entries(continuityState.sessions ?? {})) {
              const sanitized = sanitizeSessionContinuityEntry(key, rawEntry, {
                windowRuns: continuityWindowRuns,
                pathMax: continuityPathMax,
                signatureMax: continuitySignatureMax,
                episodeMax: continuityEpisodeMax,
                transitionMax: continuityTransitionMax,
              });
              if (!sanitized) {
                delete continuityState.sessions[key];
                continue;
              }
              continuityState.sessions[key] = sanitized;
            }

            const prev = continuityState.sessions[continuityCanonicalSessionKey];
            const updatedAt = nowIso();
            const appendedPromptValues = promptPreview ? [promptPreview] : [];
            const next: SessionContinuityEntry = {
              canonicalSessionKey: continuityCanonicalSessionKey,
              executionContext: bodySession ? BODY_EXECUTION_CONTEXT : "interactive",
              updatedAt,
              lastSeenAt: updatedAt,
              runCount: Math.max(0, prev?.runCount ?? 0) + 1,
              recentPromptPreviews: compactUniqueTail(
                [...(prev?.recentPromptPreviews ?? []), ...appendedPromptValues],
                continuityWindowRuns,
              ),
              recentInjectedPaths: compactUniqueTail(
                [...(prev?.recentInjectedPaths ?? []), ...injectedPaths],
                continuityPathMax,
              ),
              recentTouchedPaths: compactUniqueTail(
                [...(prev?.recentTouchedPaths ?? []), ...touchedPaths],
                continuityPathMax,
              ),
              recentSignatures: compactUniqueTail(
                [...(prev?.recentSignatures ?? []), ...signatures],
                continuitySignatureMax,
              ),
              recentEpisodeRefs: compactUniqueTail(
                [...(prev?.recentEpisodeRefs ?? []), ...episodeRefs],
                continuityEpisodeMax,
              ),
              recentTransitionRefs: compactUniqueTail(
                [...(prev?.recentTransitionRefs ?? []), ...transitionRefs],
                continuityTransitionMax,
              ),
              recentEpisodeIds: compactUniqueTail(
                [...(prev?.recentEpisodeIds ?? []), ...episodeIds],
                continuityEpisodeMax,
              ),
              recentTransitionIds: compactUniqueTail(
                [...(prev?.recentTransitionIds ?? []), ...transitionIds],
                continuityTransitionMax,
              ),
              promptStats: mergeContinuityStats({
                prevStats: prev?.promptStats,
                fallbackValues: prev?.recentPromptPreviews ?? [],
                appendedValues: appendedPromptValues,
                at: updatedAt,
                max: continuityWindowRuns,
                maxChars: 160,
                halfLifeDays: continuityFreshHalfLifeDays,
              }),
              touchedPathStats: mergeContinuityStats({
                prevStats: prev?.touchedPathStats,
                fallbackValues: prev?.recentTouchedPaths ?? [],
                appendedValues: touchedPaths,
                at: updatedAt,
                max: continuityPathMax,
                maxChars: 180,
                halfLifeDays: continuityFreshHalfLifeDays,
              }),
              injectedPathStats: mergeContinuityStats({
                prevStats: prev?.injectedPathStats,
                fallbackValues: prev?.recentInjectedPaths ?? [],
                appendedValues: injectedPaths,
                at: updatedAt,
                max: continuityPathMax,
                maxChars: 180,
                halfLifeDays: continuityFreshHalfLifeDays,
              }),
              signatureStats: mergeContinuityStats({
                prevStats: prev?.signatureStats,
                fallbackValues: prev?.recentSignatures ?? [],
                appendedValues: signatures,
                at: updatedAt,
                max: continuitySignatureMax,
                maxChars: 180,
                halfLifeDays: continuityFreshHalfLifeDays,
              }),
              lastTuneStage: policyTunerSummary.stageAfter,
              lastTuneVariant: policyTunerSummary.variant,
            };
            continuityState.sessions[continuityCanonicalSessionKey] = next;

            const ttlCutoffMs = Date.now() - continuitySessionTtlDays * 24 * 60 * 60 * 1000;
            for (const [key, value] of Object.entries(continuityState.sessions)) {
              if (!value || typeof value !== "object") {
                delete continuityState.sessions[key];
                continue;
              }
              const lastSeenMs = Date.parse(value.lastSeenAt || "");
              if (Number.isFinite(lastSeenMs) && lastSeenMs < ttlCutoffMs) {
                delete continuityState.sessions[key];
              }
            }

            const all = Object.values(continuityState.sessions).sort((a, b) => {
              return Date.parse(b.lastSeenAt || "") - Date.parse(a.lastSeenAt || "");
            });
            for (const stale of all.slice(120)) {
              delete continuityState.sessions[stale.canonicalSessionKey];
            }

            await writeSessionContinuityState(workspaceDir, continuityState, {
              authorityMode: sqliteStateAuthority,
              mirrorJsonWrites: sqliteStateMirrorJsonWrites,
              writeFallbackToJsonOnError: sqliteStateWriteFallbackToJsonOnError,
              logger: api.logger,
            });
              return {
                enabled: true,
                canonicalSessionKey: continuityCanonicalSessionKey,
                injectedLineCount: draft?.continuity?.injectedLineCount ?? 0,
                runCount: next.runCount,
                episodeRefsCount: next.recentEpisodeRefs.length,
                transitionRefsCount: next.recentTransitionRefs.length,
                episodeIdsCount: next.recentEpisodeIds.length,
                transitionIdsCount: next.recentTransitionIds.length,
              };
            });
          } catch (err) {
            api.logger?.debug?.(`[brain-autorecall] continuity update failed: ${String(err)}`);
          }
        }
      }

      if (executivePlan) {
        try {
          const executiveNow = nowIso();
          const currentMessages = Array.isArray(event?.messages) ? event.messages : [];
          const latestUserText = extractLatestMessageText(currentMessages, ["user", "human"]);
          const latestAssistantText = extractLatestMessageText(currentMessages, ["assistant"]);
          const cleanedLatestUserText = stripTransportResiduePreview(latestUserText || prompt || "");
          const cleanedAssistantPreview = stripTransportResiduePreview(latestAssistantText || "");
          const operatorIntentPreview =
            normalizeExecutivePreview(cleanedLatestUserText || executivePlan.operatorIntentPreview || "", 180) ||
            undefined;
          const focusPreview = operatorIntentPreview || normalizeExecutivePreview(executivePlan.focusPreview || "", 180) || undefined;
          const focusHash = focusPreview ? hashPromptForLog(focusPreview) : executivePlan.focusHash;
          const toolNames = compactExecutiveTail(
            toolIntents.map((intent) => intent.toolName),
            8,
            48,
          );
          const assistantPreview = normalizeExecutivePreview(cleanedAssistantPreview, 180) || undefined;
          const decision =
            extractBackvoiceDecision([cleanedLatestUserText || prompt, cleanedAssistantPreview, latestUserText].filter(Boolean).join("\n")) ||
            executivePlan.backvoice.decision;
          const backvoice: ExecutiveBackvoiceState = {
            ...executivePlan.backvoice,
            required: executivePlan.backvoice.required,
            reason: executivePlan.backvoice.reason,
            consultedAt: isBackvoiceGateOpen(executivePlan.backvoice.status)
              ? executivePlan.backvoice.consultedAt || executiveNow
              : executivePlan.backvoice.consultedAt,
            decision,
            lastFocusHash: focusHash || executivePlan.backvoice.lastFocusHash,
            evidence: compactExecutiveTail(executivePlan.backvoice.evidence ?? [], 4, 96),
          };
          if (!backvoice.required) {
            backvoice.status = "not_required";
          } else if (decision) {
            backvoice.status = "satisfied";
          } else if (!isBackvoiceGateOpen(backvoice.status)) {
            backvoice.status = "pending";
          }

          const carryForward = compactExecutiveTail(
            [
              ...(executivePlan.carryForward ?? []),
              typeof meAnnaTurnEnd?.implementationTruthNotice === "string" ? meAnnaTurnEnd.implementationTruthNotice.trim() : "",
              ...(event?.success ? [] : [assistantPreview || operatorIntentPreview || focusPreview || ""]),
              backvoice.required && !isBackvoiceGateOpen(backvoice.status) && focusPreview
                ? `Backvoice consult still pending: ${focusPreview}`
                : "",
            ],
            DEFAULT_EXECUTIVE_CARRY_FORWARD_MAX,
            180,
          );

          const baseSession = defaultExecutiveSessionState(sessionKey);
          const executiveSession: ExecutiveSessionState = {
            ...baseSession,
            sessionKey,
            agentId: executivePlan.agentId ?? ctx?.agentId,
            role: executivePlan.role,
            turnMode: executivePlan.turnMode,
            updatedAt: executiveNow,
            lastSeenAt: executiveNow,
            operatorIntentPreview,
            focusPreview,
            focusHash: focusHash || undefined,
            activeSubsystems: executivePlan.activeSubsystems,
            lastAssistantPreview: assistantPreview,
            lastPromptHash: draft?.promptHash ?? hashPromptForLog(prompt),
            lastOutcome: event?.success ? "success" : "failure",
            lastToolNames: toolNames,
            carryForward,
            backvoice,
            runCount: 0,
          };

          await withBrainStateLock(workspaceDir, async () => {
            const executiveState = await loadExecutiveState(workspaceDir);
            const previousSession = executiveState.sessions[sessionKey] ?? baseSession;
            const nextSession: ExecutiveSessionState = {
              ...previousSession,
              ...executiveSession,
              runCount: Math.max(0, previousSession.runCount ?? 0) + 1,
              backvoice: executiveSession.backvoice,
            };
            executiveState.sessions[sessionKey] = nextSession;
            executiveState.updatedAt = executiveNow;
            executiveState.latestSessionKey = sessionKey;
            executiveState.latestFocusPreview = nextSession.focusPreview;

            const ordered = Object.values(executiveState.sessions).sort((a, b) => {
              return Date.parse(b.lastSeenAt || "") - Date.parse(a.lastSeenAt || "");
            });
            for (const stale of ordered.slice(DEFAULT_EXECUTIVE_SESSION_MAX)) {
              delete executiveState.sessions[stale.sessionKey];
            }

            await writeExecutiveState(workspaceDir, executiveState);
            await writeExecutiveLatestMarkdown(workspaceDir, nextSession);
            executiveSummary = {
              role: nextSession.role,
              turnMode: nextSession.turnMode,
              focusPreview: nextSession.focusPreview ?? "",
              activeSubsystems: nextSession.activeSubsystems,
              backvoiceStatus: nextSession.backvoice.status,
              backvoiceRequired: nextSession.backvoice.required,
              backvoiceDecision: nextSession.backvoice.decision,
            };
          });
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] executive state update failed: ${String(err)}`);
        }
      }

      if (prompt && isMaintenancePromptForCapture(prompt)) {
        try {
          await runMeAnnaCtlCommand(workspaceDir, "record-compaction-checkpoint", {
            sessionKey: meAnnaTurn?.sessionKey || sessionKey,
            agentId: ctx?.agentId ?? "main",
            sourceRef: meAnnaTurn?.turnId || sessionKey,
          });
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] me_anna record-compaction-checkpoint failed: ${String(err)}`);
        }
      }

      // Make index updates cheap: only the next run applies these deltas.
      for (const p of dirtyForIndex) {
        const rel = coerceBrainRelPath(p);
        if (rel.startsWith("brain/")) {
          pendingIndexDirtyGlobal.add(rel);
        }
      }

      // Persist one run-level log entry.
      if (runLogEnabled) {
        const accessedList = accessed ? Array.from(accessed) : [];
        const wroteScratchList = Array.from(wroteScratchSet);
        const sqliteShadowParity = sqliteShadowParityByWorkspace.get(workspaceDir) ?? defaultSqliteShadowParityState();
        const structuralShadowErrorRaw =
          typeof sqliteShadowParity.structural.error === "string" ? sqliteShadowParity.structural.error.trim() : "";
        const structuralShadowCurrentHealthy = structuralShadowErrorRaw.length === 0;
        const structuralRecallCompared = draft?.recall?.structuralSqliteShadowCompared === true;
        const structuralReadFallbackMinOverlap =
          draft?.recall?.structuralReadFallbackMinOverlap ?? DEFAULT_SQLITE_READ_FALLBACK_MIN_OVERLAP;
        const structuralReadFallbackMaxRankDrift =
          draft?.recall?.structuralReadFallbackMaxRankDrift ?? DEFAULT_SQLITE_READ_FALLBACK_MAX_RANK_DRIFT;
        const structuralReadFallbackMaxMissingCritical =
          draft?.recall?.structuralReadFallbackMaxMissingCritical ?? DEFAULT_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL;
        const structuralOverlapPass = structuralRecallCompared
          ? structuralShadowCurrentHealthy &&
            (draft?.recall?.structuralSqliteShadowOverlap ?? 0) >= structuralReadFallbackMinOverlap
          : null;
        const structuralRankDriftPass = structuralRecallCompared
          ? structuralShadowCurrentHealthy &&
            (draft?.recall?.structuralSqliteShadowRankDrift ?? 999) <= structuralReadFallbackMaxRankDrift
          : null;
        const structuralMissingCriticalPass = structuralRecallCompared
          ? structuralShadowCurrentHealthy &&
            (draft?.recall?.structuralSqliteShadowMissingCriticalCount ?? 999) <= structuralReadFallbackMaxMissingCritical
          : null;
        const structuralCurrentRowParity = structuralRecallCompared
          ? structuralShadowCurrentHealthy &&
            structuralOverlapPass === true &&
            structuralRankDriftPass === true &&
            structuralMissingCriticalPass === true
          : sqliteShadowParity.structural.parity && structuralShadowCurrentHealthy;
        const entry = {
          at: nowIso(),
          sessionKey,
          executionContext: bodySession ? BODY_EXECUTION_CONTEXT : "interactive",
          promptHash: draft?.promptHash ?? hashPromptForLog(prompt),
          promptPreview: draft?.promptPreview ?? resolveContinuityPromptPreviewForCapture(prompt, event?.messages),
          provider: draft?.provider,
          wantsDepth: draft?.wantsDepth,
          config: draft?.config,
          index: draft?.index,
          recall: draft?.recall,
          executive: executiveSummary,
          meAnna: meAnnaSummary,
          actions: {
            explicitRemember,
            accessedScratchCount: accessedList.length,
            accessedScratch: accessedList.slice(0, 25),
            wroteScratchCount: wroteScratchList.length,
            wroteScratch: wroteScratchList.slice(0, 25),
            autoCaptureEnabled,
            autoCaptureCandidatesCount,
            autoCaptureCreatedCount: autoCaptureCreated.length,
            autoCaptureCreated: autoCaptureCreated.slice(0, 25),
            promotionsCount: promotions.length,
            promotions: promotions.slice(0, 25),
            gcArchivedCount: gcArchived.length,
            gcArchived: gcArchived.slice(0, 25),
            hebbianEnabled: hebbianSummary.enabled,
            hebbianAccessCount: hebbianSummary.accessCount,
            hebbianUniquePathsCount: hebbianSummary.uniquePaths,
            hebbianPairsReinforcedCount: hebbianSummary.pairsReinforced,
            hebbianNodeCount: hebbianSummary.nodeCount,
            hebbianEdgeCount: hebbianSummary.edgeCount,
            structuralEnabled: structuralSummary.enabled,
            structuralAccessCount: structuralSummary.accessCount,
            structuralUniquePathsCount: structuralSummary.uniquePaths,
            structuralParsedFilesCount: structuralSummary.parsedFiles,
            structuralEdgesReinforcedCount: structuralSummary.edgesReinforced,
            structuralNodeCount: structuralSummary.nodeCount,
            structuralEdgeCount: structuralSummary.edgeCount,
            structuralTreeSitterAvailable: structuralSummary.treeSitterAvailable,
            structuralTreeSitterUsed: structuralSummary.treeSitterUsed,
            structuralGraphSeedCount: draft?.recall?.structuralGraphSeedCount ?? 0,
            structuralQuerySeedCount: draft?.recall?.structuralQuerySeedCount ?? 0,
            structuralSeedCount: draft?.recall?.structuralSeedCount ?? 0,
            structuralSqliteSeedCount: draft?.recall?.structuralSqliteSeedCount ?? 0,
            structuralSqliteQuerySeedCount: draft?.recall?.structuralSqliteQuerySeedCount ?? 0,
            structuralCandidateCount: draft?.recall?.structuralCandidateCount ?? 0,
            structuralSqliteCandidateCount: draft?.recall?.structuralSqliteCandidateCount ?? 0,
            structuralOutgoingHopCount: draft?.recall?.structuralOutgoingHopCount ?? 0,
            structuralSqliteOutgoingHopCount: draft?.recall?.structuralSqliteOutgoingHopCount ?? 0,
            structuralIncomingHopCount: draft?.recall?.structuralIncomingHopCount ?? 0,
            structuralSqliteIncomingHopCount: draft?.recall?.structuralSqliteIncomingHopCount ?? 0,
            structuralDroppedAsSeedCount: draft?.recall?.structuralDroppedAsSeedCount ?? 0,
            structuralSqliteDroppedAsSeedCount: draft?.recall?.structuralSqliteDroppedAsSeedCount ?? 0,
            structuralDroppedMissingCount: draft?.recall?.structuralDroppedMissingCount ?? 0,
            structuralHubTopKRatio: draft?.recall?.structuralHubTopKRatio ?? 0,
            structuralHubTop3Hits: draft?.recall?.structuralHubTop3Hits ?? 0,
            structuralHubPenaltyAppliedAvg: draft?.recall?.structuralHubPenaltyAppliedAvg ?? 0,
            structuralHubDominanceThreshold:
              draft?.recall?.structuralHubDominanceThreshold ?? DEFAULT_STRUCTURAL_HUB_DOMINANCE_DEGREE_THRESHOLD,
            structuralHubDegreeMedian: draft?.recall?.structuralHubDegreeMedian ?? 1,
            structuralHubGamma: draft?.recall?.structuralHubGamma ?? DEFAULT_STRUCTURAL_HUB_GAMMA,
            structuralHubPenaltyMin: draft?.recall?.structuralHubPenaltyMin ?? DEFAULT_STRUCTURAL_HUB_PENALTY_MIN,
            structuralShortHalfLifeDays: draft?.recall?.structuralShortHalfLifeDays ?? DEFAULT_STRUCTURAL_SHORT_DECAY_HALFLIFE_DAYS,
            structuralLongHalfLifeDays: draft?.recall?.structuralLongHalfLifeDays ?? DEFAULT_STRUCTURAL_LONG_DECAY_HALFLIFE_DAYS,
            structuralDecayBlendLongWeight:
              draft?.recall?.structuralDecayBlendLongWeight ?? DEFAULT_STRUCTURAL_DECAY_BLEND_LONG_WEIGHT,
            structuralZeroReason: draft?.recall?.structuralZeroReason ?? "unknown",
            structuralSqliteZeroReason: draft?.recall?.structuralSqliteZeroReason ?? "unknown",
            structuralSqliteSeedPaths: draft?.recall?.structuralSqliteSeedPaths ?? [],
            structuralSqliteStateNodeCount: draft?.recall?.structuralSqliteStateNodeCount ?? 0,
            structuralSqliteStateEdgeCount: draft?.recall?.structuralSqliteStateEdgeCount ?? 0,
            structuralReadMode: draft?.recall?.structuralReadMode ?? "unknown",
            structuralReadFallbackReason: draft?.recall?.structuralReadFallbackReason,
            structuralReadCanarySelected: draft?.recall?.structuralReadCanarySelected ?? false,
            structuralReadForceFallback: draft?.recall?.structuralReadForceFallback ?? false,
            structuralReadCanaryPercent: draft?.recall?.structuralReadCanaryPercent ?? 0,
            structuralReadCanaryBucket: draft?.recall?.structuralReadCanaryBucket ?? -1,
            structuralReadFallbackMinOverlap: draft?.recall?.structuralReadFallbackMinOverlap ?? DEFAULT_SQLITE_READ_FALLBACK_MIN_OVERLAP,
            structuralReadFallbackMaxRankDrift:
              draft?.recall?.structuralReadFallbackMaxRankDrift ?? DEFAULT_SQLITE_READ_FALLBACK_MAX_RANK_DRIFT,
            structuralReadFallbackMaxMissingCritical:
              draft?.recall?.structuralReadFallbackMaxMissingCritical ?? DEFAULT_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL,
            structuralJsonExpandMs: draft?.recall?.structuralJsonExpandMs ?? 0,
            structuralSqliteExpandMs: draft?.recall?.structuralSqliteExpandMs ?? 0,
            structuralSqliteShadowCompared: draft?.recall?.structuralSqliteShadowCompared ?? false,
            structuralSqliteShadowTopK: draft?.recall?.structuralSqliteShadowTopK ?? 0,
            structuralSqliteShadowOverlap: draft?.recall?.structuralSqliteShadowOverlap ?? 0,
            structuralSqliteShadowRankDrift: draft?.recall?.structuralSqliteShadowRankDrift ?? 0,
            structuralSqliteShadowMissingCriticalCount: draft?.recall?.structuralSqliteShadowMissingCriticalCount ?? 0,
            structuralSqliteShadowJsonCount: draft?.recall?.structuralSqliteShadowJsonCount ?? 0,
            structuralSqliteShadowSqliteCount: draft?.recall?.structuralSqliteShadowSqliteCount ?? 0,
            structuralSqliteShadowJsonTopPaths: draft?.recall?.structuralSqliteShadowJsonTopPaths ?? [],
            structuralSqliteShadowSqliteTopPaths: draft?.recall?.structuralSqliteShadowSqliteTopPaths ?? [],
            structuralSqliteShadowMissingCriticalPaths: draft?.recall?.structuralSqliteShadowMissingCriticalPaths ?? [],
            structuralSqliteShadowError: draft?.recall?.structuralSqliteShadowError,
            structuralSqliteShadowOverlapPass: structuralOverlapPass,
            structuralSqliteShadowRankDriftPass: structuralRankDriftPass,
            structuralSqliteShadowMissingCriticalPass: structuralMissingCriticalPass,
            sqliteStateAuthority,
            sqliteStateMirrorJsonWrites,
            sqliteStateReadFallbackToJson,
            sqliteStateWriteFallbackToJsonOnError,
            sqliteShadowDbRelPath: sqliteShadowParity.dbRelPath,
            sqliteShadowAvailable: sqliteShadowParity.sqliteAvailable,
            sqliteShadowStructuralAttempted: sqliteShadowParity.structural.attempted,
            sqliteShadowStructuralSynced: sqliteShadowParity.structural.synced && structuralShadowCurrentHealthy,
            sqliteShadowStructuralParity: structuralCurrentRowParity,
            sqliteShadowStructuralJsonNodeCount: sqliteShadowParity.structural.jsonPrimaryCount,
            sqliteShadowStructuralSqliteNodeCount: sqliteShadowParity.structural.sqlitePrimaryCount,
            sqliteShadowStructuralJsonEdgeCount: sqliteShadowParity.structural.jsonSecondaryCount,
            sqliteShadowStructuralSqliteEdgeCount: sqliteShadowParity.structural.sqliteSecondaryCount,
            sqliteShadowStructuralError: sqliteShadowParity.structural.error,
            sqliteShadowContinuityAttempted: sqliteShadowParity.continuity.attempted,
            sqliteShadowContinuitySynced: sqliteShadowParity.continuity.synced,
            sqliteShadowContinuityParity: sqliteShadowParity.continuity.parity,
            sqliteShadowContinuityJsonSessionCount: sqliteShadowParity.continuity.jsonPrimaryCount,
            sqliteShadowContinuitySqliteSessionCount: sqliteShadowParity.continuity.sqlitePrimaryCount,
            sqliteShadowContinuityJsonStatCount: sqliteShadowParity.continuity.jsonSecondaryCount,
            sqliteShadowContinuitySqliteStatCount: sqliteShadowParity.continuity.sqliteSecondaryCount,
            sqliteShadowContinuityError: sqliteShadowParity.continuity.error,
            ingestionEnabled: ingestionSummary.enabled,
            ingestionMapProcessedCount: ingestionSummary.mapProcessed,
            ingestionMapBacklogCount: ingestionSummary.mapBacklog,
            ingestionMapBudgetHit: ingestionSummary.mapBudgetHit,
            ingestionLinkedEpisodeIdsCount: ingestionSummary.linkedEpisodeIds.length,
            ingestionLinkedEpisodeIds: ingestionSummary.linkedEpisodeIds.slice(0, 12),
            ingestionReduceProcessedCount: ingestionSummary.reduceProcessed,
            ingestionReduceProducedCount: ingestionSummary.reduceProduced,
            ingestionReduceDedupedCount: ingestionSummary.reduceDeduped,
            ingestionReduceBacklogCount: ingestionSummary.reduceBacklog,
            ingestionReduceBudgetHit: ingestionSummary.reduceBudgetHit,
            ingestionPromotionScannedCount: ingestionSummary.promoteScanned,
            ingestionPromotedCount: ingestionSummary.promoted,
            ingestionPromotionSkippedLowConfidenceCount: ingestionSummary.promoteSkippedLowConfidence,
            ingestionPromotionSkippedDuplicateCount: ingestionSummary.promoteSkippedDuplicate,
            ingestionPromotionBacklogCount: ingestionSummary.promoteBacklog,
            ingestionPromotionBudgetHit: ingestionSummary.promoteBudgetHit,
            autoTuneEnabled: policyTunerSummary.enabled,
            autoTuneStageBefore: policyTunerSummary.stageBefore,
            autoTuneStageAfter: policyTunerSummary.stageAfter,
            autoTuneVariant: policyTunerSummary.variant,
            autoTuneDecision: policyTunerSummary.decision,
            autoTuneRollbackTriggered: policyTunerSummary.rollbackTriggered,
            autoTuneRollbackCooldownUntil: policyTunerSummary.cooldownUntil,
            autoTuneBaselineThresholds: policyTunerSummary.baselineThresholds,
            autoTuneAppliedThresholds: policyTunerSummary.appliedThresholds,
            autoTuneCandidateThresholds: policyTunerSummary.candidateThresholds,
            autoTuneActiveThresholds: policyTunerSummary.activeThresholds,
            autoTuneRecommendation: policyTunerSummary.recommendation,
            autoTuneWindowRuns: policyTunerSummary.windowRuns,
            autoTuneCanaryRuns: policyTunerSummary.canaryRuns,
            autoTuneControlRuns: policyTunerSummary.controlRuns,
            autoTuneCreditContractVersion: policyTunerSummary.creditContractVersion,
            autoTuneCreditContract: policyTunerSummary.creditContract,
            autoTuneShadowCreditRuns: policyTunerSummary.shadowCreditRuns,
            autoTuneShadowSuccessCreditWindow: policyTunerSummary.shadowSuccessCreditWindow,
            autoTuneShadowInhibitoryCreditWindow: policyTunerSummary.shadowInhibitoryCreditWindow,
            autoTuneShadowNetCreditWindow: policyTunerSummary.shadowNetCreditWindow,
            autoTuneCanarySuccessCreditWindow: policyTunerSummary.canarySuccessCreditWindow,
            autoTuneCanaryInhibitoryCreditWindow: policyTunerSummary.canaryInhibitoryCreditWindow,
            autoTuneCanaryNetCreditWindow: policyTunerSummary.canaryNetCreditWindow,
            autoTuneControlSuccessCreditWindow: policyTunerSummary.controlSuccessCreditWindow,
            autoTuneControlInhibitoryCreditWindow: policyTunerSummary.controlInhibitoryCreditWindow,
            autoTuneControlNetCreditWindow: policyTunerSummary.controlNetCreditWindow,
            autoTuneKpiRecurrenceRate: policyTunerSummary.recurrenceRate,
            autoTuneKpiPreventedRepeatRatio: policyTunerSummary.preventedRepeatRatio,
            autoTuneKpiInterventionPrecision: policyTunerSummary.interventionPrecision,
            autoTuneKpiTokenSavingsEstimate: policyTunerSummary.tokenSavingsEstimate,
            autoTuneNegativeEventsThisRun: policyTunerSummary.negativeEventsThisRun,
            autoTuneBlockedEventsThisRun: policyTunerSummary.blockedEventsThisRun,
            autoTuneFailureEventsThisRun: policyTunerSummary.failureEventsThisRun,
            autoTuneSuccessEventsThisRun: policyTunerSummary.successEventsThisRun,
            autoTuneSuccessCreditThisRun: policyTunerSummary.successCreditThisRun,
            autoTuneInhibitoryCreditThisRun: policyTunerSummary.inhibitoryCreditThisRun,
            autoTuneNetCreditThisRun: policyTunerSummary.netCreditThisRun,
            autoTuneUnmatchedResultsThisRun: policyTunerSummary.unmatchedResultsThisRun,
            autoTuneFlapRateThisRun: policyTunerSummary.flapRateThisRun,
            autoTuneTransitionRateThisRun: policyTunerSummary.transitionRateThisRun,
            continuityEnabled: continuitySummary.enabled,
            continuityCanonicalSessionKey: continuitySummary.canonicalSessionKey,
            continuityInjectedLineCount: continuitySummary.injectedLineCount,
            continuityRunCount: continuitySummary.runCount,
            continuityReadCanaryEnabled:
              draft?.continuity?.readCanaryEnabled ?? DEFAULT_CONTINUITY_SQLITE_READ_CANARY_ENABLED,
            continuityReadMode: draft?.continuity?.readMode ?? "unknown",
            continuityReadFallbackReason: draft?.continuity?.readFallbackReason,
            continuityReadCanarySelected: draft?.continuity?.readCanarySelected ?? false,
            continuityReadForceFallback: draft?.continuity?.readForceFallback ?? false,
            continuityReadCanaryPercent: draft?.continuity?.readCanaryPercent ?? 0,
            continuityReadCanaryBucket: draft?.continuity?.readCanaryBucket ?? -1,
            continuityReadFallbackMinOverlap:
              draft?.continuity?.readFallbackMinOverlap ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP,
            continuityReadFallbackMaxRunCountDrift:
              draft?.continuity?.readFallbackMaxRunCountDrift ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT,
            continuityReadFallbackMaxMissingCritical:
              draft?.continuity?.readFallbackMaxMissingCritical ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL,
            continuitySqliteShadowCompared: draft?.continuity?.sqliteShadowCompared ?? false,
            continuitySqliteShadowOverlap: draft?.continuity?.sqliteShadowOverlap ?? 0,
            continuitySqliteShadowRunCountDrift: draft?.continuity?.sqliteShadowRunCountDrift ?? 0,
            continuitySqliteShadowMissingCriticalCount: draft?.continuity?.sqliteShadowMissingCriticalCount ?? 0,
            continuitySqliteShadowJsonLineCount: draft?.continuity?.sqliteShadowJsonLineCount ?? 0,
            continuitySqliteShadowSqliteLineCount: draft?.continuity?.sqliteShadowSqliteLineCount ?? 0,
            continuitySqliteShadowError: draft?.continuity?.sqliteShadowError,
            continuitySqliteShadowOverlapPass:
              draft?.continuity?.sqliteShadowCompared === true
                ? (draft?.continuity?.sqliteShadowOverlap ?? 0) >=
                    (draft?.continuity?.readFallbackMinOverlap ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MIN_OVERLAP)
                : null,
            continuitySqliteShadowRunCountDriftPass:
              draft?.continuity?.sqliteShadowCompared === true
                ? (draft?.continuity?.sqliteShadowRunCountDrift ?? 999999) <=
                    (draft?.continuity?.readFallbackMaxRunCountDrift ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_RUNCOUNT_DRIFT)
                : null,
            continuitySqliteShadowMissingCriticalPass:
              draft?.continuity?.sqliteShadowCompared === true
                ? (draft?.continuity?.sqliteShadowMissingCriticalCount ?? 999) <=
                    (draft?.continuity?.readFallbackMaxMissingCritical ?? DEFAULT_CONTINUITY_SQLITE_READ_FALLBACK_MAX_MISSING_CRITICAL)
                : null,
            continuityEpisodeRefsCount: continuitySummary.episodeRefsCount,
            continuityTransitionRefsCount: continuitySummary.transitionRefsCount,
            continuityEpisodeIdsCount: continuitySummary.episodeIdsCount,
            continuityTransitionIdsCount: continuitySummary.transitionIdsCount,
            errorLearningEnabled,
            errorSignatureEventsCount: signatureEvents.length,
            errorSignatureEventsSample: signatureEvents.slice(0, 25),
            errorSignatureTouchedCount: errorLearningSummary.touchedCount,
            errorSignatureSuggestCount: errorLearningSummary.suggestCount,
            errorSignaturePreflightCount: errorLearningSummary.preflightCount,
            errorSignatureEnforceCount: errorLearningSummary.enforceCount,
            errorSignatureCapturedBeforeToolCallCount: errorLearningSummary.capturedBeforeToolCallCount,
            errorSignatureCapturedAfterToolCallCount: errorLearningSummary.capturedAfterToolCallCount,
            errorSignatureCapturedToolResultPersistCount: errorLearningSummary.capturedToolResultPersistCount,
            errorSignatureCapturedUnknownCount: errorLearningSummary.capturedUnknownCount,
            errorSignatureCapturedBySource: {
              before_tool_call: errorLearningSummary.capturedBeforeToolCallCount,
              after_tool_call: errorLearningSummary.capturedAfterToolCallCount,
              tool_result_persist: errorLearningSummary.capturedToolResultPersistCount,
              unknown: errorLearningSummary.capturedUnknownCount,
            },
            errorToolResultMatchedIntentCount: toolResultCaptureStats.matchedIntents,
            errorToolResultUnmatchedResultsCount: toolResultCaptureStats.unmatchedResults,
            errorToolResultDedupeSkippedCount: toolResultCaptureStats.dedupeSkipped,
            errorToolResultPersistedResultsCount: toolResultCaptureStats.persistedResults,
            errorToolResultPersistedFailureCount: toolResultCaptureStats.persistedFailures,
            errorToolResultPersistedFailureEventCount: persistedFailureEventsCaptured,
            errorToolResultPersistedFailureCoverageGap: persistedFailureCoverageGap,
            errorToolResultQuarantineAppliedCount: toolResultCaptureStats.quarantineApplied,
            errorToolResultQuarantineSourceChars: toolResultCaptureStats.quarantineSourceChars,
            errorToolResultQuarantineWriteFailureCount: toolResultCaptureStats.quarantineWriteFailures,
            errorPolicyTransitionsCount: policyTransitions.length,
            errorPolicyTransitionsSample: policyTransitions.slice(0, 25),
            errorPolicyPromoteCount: errorLearningSummary.promoteCount,
            errorPolicyDemoteCount: errorLearningSummary.demoteCount,
            errorPolicyHoldCount: errorLearningSummary.holdCount,
            errorPolicyTransitionRate: errorLearningSummary.transitionRate,
            errorPolicyDemotionLagMsAvg: errorLearningSummary.demotionLagMsAvg,
            errorPolicyFlapCount: errorLearningSummary.flapCount,
            errorPolicyDirectionalTransitionCount: errorLearningSummary.directionalTransitionCount,
            errorPolicyFlapRate: errorLearningSummary.flapRate,
            pendingIndexDirtyCount: pendingIndexDirtyGlobal.size,
          },
        };
        try {
          await appendRunLog(workspaceDir, entry, runLogRotateBytes);
        } catch (err) {
          api.logger?.debug?.(`[brain-autorecall] run log write failed: ${String(err)}`);
        }
      }

      runLogDraftBySession.delete(sessionKey);
      pendingPathAccessBySession.delete(sessionKey);
      policyThresholdsBySession.delete(sessionKey);
      policyTuneContextBySession.delete(sessionKey);
      continuityCanonicalBySession.delete(sessionKey);
      executiveTurnPlanBySession.delete(sessionKey);
      meAnnaTurnBySession.delete(sessionKey);
      exactControllerReplyClampBySession.delete(sessionKey);
      finalVisibleContractDeliveryBySession.delete(sessionKey);
      blockedToolEventsBySession.delete(sessionKey);
    },
    { priority: 50 },
  );
}

// --- Auto-capture (scratch-first learning) ---

type AutoCaptureKind = "Preference" | "Decision" | "Fact";
type AutoCaptureClass = "preference_rule" | "decision_rule" | "answer_fact";

type AutoCaptureCandidate = {
  kind: AutoCaptureKind;
  captureClass: AutoCaptureClass;
  title: string;
  content: string;
  tags: string[];
  scope: string;
  ttlDays: number;
  promoteHint: boolean;
  confidence: number;
  questionTurnRef?: string;
  answerTurnRef?: string;
  confirmationTurnRef?: string;
  sourcePrompt?: string;
  sourceAnswer?: string;
};

function isMaintenancePromptForCapture(prompt: string) {
  const p = prompt.toLowerCase();
  if (p.includes("no_reply") && (p.includes("compaction") || p.includes("memoryflush") || p.includes("brain/scratch"))) {
    return true;
  }
  if (p.includes("consolidate durable memory") || p.includes("session nearing compaction")) {
    return true;
  }
  return false;
}

function looksSensitiveForCapture(text: string) {
  const t = text.toLowerCase();
  if (t.includes("token=") || t.includes("gateway.auth.token") || t.includes("auth.openai.com/oauth/authorize")) {
    return true;
  }
  if (t.includes("openai_api_key") || t.includes("anthropic_api_key") || t.includes("brave_api_key")) {
    return true;
  }
  if (/sk-[a-z0-9]{10,}/i.test(text)) {
    return true;
  }
  if (/-----begin [a-z0-9 _-]+-----/i.test(text)) {
    return true;
  }
  return false;
}

type AutoPromptContextSection =
  | "accessed-memory"
  | "history-recall"
  | "durable-semantic-recall"
  | "executive-context"
  | "self-turn-binding-law"
  | "controller-notice"
  | "session-continuity"
  | "gateway-startup-continuity"
  | "operational-policies"
  | null;

const AUTO_PROMPT_CONTEXT_HEADERS: Record<Exclude<AutoPromptContextSection, null>, string> = {
  "accessed-memory": "accessed memory (auto):",
  "history-recall": "history recall (auto):",
  "durable-semantic-recall": "durable semantic recall (auto):",
  "executive-context": "executive context (auto):",
  "self-turn-binding-law": "me-anna self-turn binding law (auto):",
  "controller-notice": "controller notice (auto):",
  "session-continuity": "session continuity (auto):",
  "gateway-startup-continuity": "gateway startup continuity (auto):",
  "operational-policies": "operational policies (auto):",
};

const AUTO_PROMPT_CONTEXT_HEADER_ENTRIES = Object.entries(AUTO_PROMPT_CONTEXT_HEADERS) as Array<
  [Exclude<AutoPromptContextSection, null>, string]
>;

type AutoPromptContextSectionMatch = {
  section: Exclude<AutoPromptContextSection, null>;
  index: number;
  header: string;
};

function detectAutoPromptContextSection(line: string): AutoPromptContextSection {
  const t = line.trim().toLowerCase();
  if (!t) {
    return null;
  }
  for (const [section, header] of AUTO_PROMPT_CONTEXT_HEADER_ENTRIES) {
    if (t === header || t.startsWith(header)) {
      return section;
    }
  }
  return null;
}

function findAutoPromptContextSection(line: string): AutoPromptContextSectionMatch | null {
  const lower = line.toLowerCase();
  let best: AutoPromptContextSectionMatch | null = null;
  for (const [section, header] of AUTO_PROMPT_CONTEXT_HEADER_ENTRIES) {
    const idx = lower.indexOf(header);
    if (idx < 0) {
      continue;
    }
    if (!best || idx < best.index) {
      best = { section, index: idx, header };
    }
  }
  return best;
}

function isAutoPromptContextLine(section: AutoPromptContextSection, line: string) {
  const t = line.trim();
  const tl = t.toLowerCase();
  if (!t) {
    return true;
  }

  if (section === "accessed-memory") {
    if (/^-?\s+.*\(score\s+[0-9.]+\):/i.test(t)) {
      return true;
    }
    if (/^-?\s+(?:brain\/|memory\/|docs\/|[a-z]:\\|_tmp\\)/i.test(tl)) {
      return true;
    }
    if (/^-?\s*source:/i.test(tl)) {
      return true;
    }
    return false;
  }

  if (section === "session-continuity") {
    return /^-?\s*(recent prompts|recent touched paths|frequent recall paths|recent error signatures|recent policy transitions|recent operational episodes):/i.test(
      t,
    );
  }

  if (section === "gateway-startup-continuity") {
    return /^-?\s*(gateway restart status|restart diagnostics|timestamp note|transcript source|latest \d+ transcript turns|nearest turn to boot):/i.test(
      t,
    );
  }

  if (section === "operational-policies") {
    return /^-?\s*\[enforce\]/i.test(t);
  }

  if (
    section === "history-recall" ||
    section === "durable-semantic-recall" ||
    section === "executive-context" ||
    section === "self-turn-binding-law" ||
    section === "controller-notice"
  ) {
    return !/^(conversation info \(untrusted metadata\):|sender \(untrusted metadata\):|```)/i.test(t);
  }

  return false;
}

function stripAutoInjectedContextFromPrompt(prompt: string) {
  const lines = prompt.split(/\r?\n/);
  const kept: string[] = [];
  let section: AutoPromptContextSection = null;

  for (const rawLine of lines) {
    const embedded = findAutoPromptContextSection(rawLine);
    if (embedded && embedded.index > 0) {
      const prefix = rawLine.slice(0, embedded.index).trimEnd();
      if (prefix) {
        kept.push(prefix);
      }
      section = embedded.section;
      const suffix = rawLine.slice(embedded.index + embedded.header.length).trim();
      if (suffix && !isAutoPromptContextLine(section, suffix) && !isContinuityAutoInjectedArtifact(suffix)) {
        section = null;
        kept.push(suffix);
      }
      continue;
    }

    const line = rawLine.trim();
    const nextSection = detectAutoPromptContextSection(line);
    if (nextSection) {
      section = nextSection;
      const header = AUTO_PROMPT_CONTEXT_HEADERS[nextSection];
      const suffix = line.slice(header.length).trim();
      if (suffix && !isAutoPromptContextLine(section, suffix) && !isContinuityAutoInjectedArtifact(suffix)) {
        section = null;
        kept.push(suffix);
      }
      continue;
    }

    if (section) {
      if (isAutoPromptContextLine(section, line) || isContinuityAutoInjectedArtifact(line)) {
        continue;
      }
      section = null;
    }

    kept.push(rawLine);
  }

  return kept.join("\n");
}

function sanitizePromptForCapture(prompt: string, maxChars: number) {
  let p = stripAutoInjectedContextFromPrompt(prompt).trim();
  if (!p) {
    p = prompt.trim();
  }
  if (!p) {
    return "";
  }
  // Remove fenced code blocks.
  p = p.replace(/```[\s\S]*?```/g, " ");
  p = p.replace(/\s+/g, " ").trim();
  if (p.length > maxChars) {
    p = p.slice(0, maxChars);
  }
  return p;
}

function isTrivialPrompt(prompt: string) {
  const p = prompt.trim();
  if (!p) {
    return true;
  }
  if (p.length < 12) {
    return true;
  }
  if (/^(ok|okay|go|yes|no|thanks|thank you|lol|cool)\b/i.test(p)) {
    return true;
  }
  return false;
}

function splitIntoSentences(text: string) {
  return text
    .split(/[\n\r]+/g)
    .join(" ")
    .split(/(?<=[.!?])\s+/g)
    .map((s) => s.trim())
    .filter(Boolean);
}

function inferScopeFromPrompt(prompt: string) {
  const p = prompt.toLowerCase();
  if (p.includes("tokenlight")) {
    return "tokenlight";
  }
  return "general";
}

function extractAutoCaptureCandidates(
  prompt: string,
  opts: { maxPromptChars: number; explicitRemember: boolean; ttlDays: number },
): AutoCaptureCandidate[] {
  const cleaned = sanitizePromptForCapture(prompt, opts.maxPromptChars);
  if (!cleaned || isTrivialPrompt(cleaned) || looksSensitiveForCapture(cleaned)) {
    return [];
  }
  if (isMemoryRetrievalProbePrompt(cleaned) && !isExplicitStoreDirectivePrompt(cleaned)) {
    return [];
  }
  // Skip pure questions (unless user explicitly asked to remember/store).
  if (!opts.explicitRemember && cleaned.endsWith("?") && /^(what|why|how|when|where|who)\b/i.test(cleaned)) {
    return [];
  }

  const durabilitySignal =
    /\b(always|never|don't|do not|must|should|prefer|instead|from now on|save this|store this|decision|remember this)\b/i.test(
      cleaned,
    );
  if (!durabilitySignal && !opts.explicitRemember) {
    return [];
  }

  const scope = inferScopeFromPrompt(cleaned);
  const sentences = splitIntoSentences(cleaned);
  let best: { cand: AutoCaptureCandidate; score: number } | null = null;

  for (const s of sentences) {
    const sl = s.toLowerCase();
    let score = 0;
    let kind: AutoCaptureKind = "Fact";
    let promoteHint = false;

    if (/\b(remember this|save this|store this|make this permanent|this is the decision)\b/.test(sl)) {
      score += 4;
      kind = "Decision";
      promoteHint = true;
    }
    if (/\b(don't|do not|never|always|must|avoid|stop|remove)\b/.test(sl)) {
      score += 3;
      kind = "Preference";
    }
    if (/\b(from now on|going forward)\b/.test(sl)) {
      score += 3;
      if (kind === "Fact") {
        kind = "Preference";
      }
    }
    if (/\b(we will|we'll|let's|lets|do this first|first|then|next|continue|plan)\b/.test(sl)) {
      score += 2;
      if (kind === "Fact") {
        kind = "Decision";
      }
    }

    const tagMatches: string[] = [];
    for (const t of [
      "openclaw",
      "clawdbot",
      "brain",
      "memory",
      "scratch",
      "promote",
      "nodes",
      "wsl",
      "codex",
      "oauth",
      "git",
      "tokenlight",
    ]) {
      if (sl.includes(t)) {
        tagMatches.push(t);
        score += 1;
      }
    }

    if (s.includes("://") || sl.includes("http")) {
      score -= 3;
    }
    if (s.length < 14) {
      score -= 1;
    }
    if (s.length > 220) {
      score -= 1;
    }

    if (score < 3 && !opts.explicitRemember) {
      continue;
    }

    const titleBase = s.replace(/\s+/g, " ").trim();
    const short = titleBase.length > 70 ? `${titleBase.slice(0, 67)}...` : titleBase;
    const title =
      kind === "Preference"
        ? `Preference: ${short}`
        : kind === "Decision"
          ? `Decision: ${short}`
          : `Fact: ${short}`;

    const cand: AutoCaptureCandidate = {
      kind,
      captureClass: kind === "Preference" ? "preference_rule" : kind === "Decision" ? "decision_rule" : "answer_fact",
      title,
      content: titleBase,
      tags: ["capture", kind.toLowerCase(), ...tagMatches],
      scope,
      ttlDays: opts.ttlDays,
      promoteHint: Boolean(opts.explicitRemember || promoteHint),
      confidence: kind === "Preference" || kind === "Decision" ? 0.7 : 0.6,
    };

    if (!best || score > best.score) {
      best = { cand, score };
    }
  }

  return best ? [best.cand] : [];
}

function buildConfirmedDurableSemanticCandidate(params: {
  answerPrompt: string;
  answerText: string;
  questionTurnRef: string;
  answerTurnRef: string;
  confirmationTurnRef: string;
  ttlDays: number;
}): AutoCaptureCandidate | null {
  const answerText = stripReplyScaffoldingFromText(params.answerText ?? "").trim();
  if (!answerText || isDurableSemanticUncertaintyAnswer(answerText)) {
    return null;
  }
  const promptText = sanitizePromptForCapture(params.answerPrompt ?? "", 220);
  const title = /name means/i.test(promptText)
    ? "Fact: confirmed meaning of ME-ANNA's name"
    : `Fact: confirmed durable semantic answer${promptText ? ` for ${promptText}` : ""}`;
  return {
    kind: "Fact",
    captureClass: "answer_fact",
    title,
    content: answerText,
    tags: ["capture", "fact", "durable_semantic", "confirmed_answer"],
    scope: "general",
    ttlDays: Math.max(1, Math.min(365, Math.trunc(params.ttlDays))),
    promoteHint: true,
    confidence: 0.92,
    questionTurnRef: params.questionTurnRef,
    answerTurnRef: params.answerTurnRef,
    confirmationTurnRef: params.confirmationTurnRef,
    sourcePrompt: promptText,
    sourceAnswer: answerText,
  };
}

function yamlQuote(value: string) {
  return JSON.stringify(value);
}

function sanitizeTag(value: string) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "-")
    .replace(/^-+/, "")
    .replace(/-+$/, "");
}

async function upsertAutoCaptureScratchNode(workspaceDir: string, cand: AutoCaptureCandidate): Promise<string | null> {
  const normalized = cand.content.toLowerCase().replace(/\s+/g, " ").trim();
  const key = `${cand.kind}|${cand.scope}|${normalized}`;
  const hash = createHash("sha1").update(key).digest("hex").slice(0, 12);
  const relPath = `brain/scratch/capture/${hash}.md`;
  const nodeRelPath = `brain/nodes/capture/${hash}.md`;

  if (await fileExists(workspaceDir, nodeRelPath)) {
    return null;
  }

  const abs = toAbsPath(workspaceDir, relPath);
  await fs.mkdir(path.dirname(abs), { recursive: true });

  let createdAt = nowIso();
  try {
    const existing = await fs.readFile(abs, "utf8");
    const m = /^created_at:\s*(.+)\s*$/im.exec(existing.slice(0, 2000));
    if (m && m[1]) {
      createdAt = m[1].trim();
    }
  } catch {
    // new
  }

  const now = nowIso();
  const tags = Array.from(new Set(cand.tags.map(sanitizeTag).filter(Boolean)));
  const promoteHint = cand.promoteHint ? "true" : "false";
  const ttlDays = Math.max(1, Math.min(365, Math.trunc(cand.ttlDays)));

  const body = [
    "---",
    `id: capture/${hash}`,
    `title: ${yamlQuote(cand.title)}`,
    `kind: ${cand.kind}`,
    `capture_class: ${cand.captureClass}`,
    "status: active",
    `scope: ${cand.scope}`,
    `tags: [${tags.join(", ")}]`,
    `created_at: ${createdAt}`,
    `updated_at: ${now}`,
    `ttl_days: ${ttlDays}`,
    `promote_hint: ${promoteHint}`,
    `confidence: ${cand.confidence}`,
    "sources: [auto]",
    `question_turn_ref: ${yamlQuote(cand.questionTurnRef ?? "")}`,
    `answer_turn_ref: ${yamlQuote(cand.answerTurnRef ?? "")}`,
    `confirmation_turn_ref: ${yamlQuote(cand.confirmationTurnRef ?? "")}`,
    "---",
    "",
    `# ${cand.title}`,
    "",
    cand.content,
    cand.sourcePrompt ? `Question prompt: ${cand.sourcePrompt}` : "",
    cand.sourceAnswer ? `Answer text: ${cand.sourceAnswer}` : "",
    "",
  ].join("\n");

  await fs.writeFile(abs, body, "utf8");
  return relPath;
}
