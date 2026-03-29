param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$SessionKey = "me-anna-regression-fast"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$controller = Join-Path $Workspace "brain\tools\me_anna_ctl.py"
$notifyHelper = Join-Path $Workspace "brain\tools\me_anna_notify.py"
$dbPath = Join-Path $Workspace "brain\_state\brain.db"

function Invoke-ControlPlaneJson {
  param(
    [string[]]$CommandArgs,
    [hashtable]$Payload = @{},
    [string[]]$AcceptStatus = @("PASS", "WARN", "SKIP")
  )

  $json = $Payload | ConvertTo-Json -Compress -Depth 12
  $resultText = $json | python $controller --workspace $Workspace @CommandArgs
  if ($LASTEXITCODE -ne 0) {
    throw "Controller command failed: $($CommandArgs -join ' ')"
  }

  $result = $resultText | ConvertFrom-Json
  if ($AcceptStatus -notcontains ([string]$result.status)) {
    throw "Unexpected status '$($result.status)' for command: $($CommandArgs -join ' ')"
  }

  [pscustomobject]@{
    command = ($CommandArgs -join " ")
    result = $result
  }
}

function Invoke-InlinePython {
  param([string]$Code)
  $Code | python -
  if ($LASTEXITCODE -ne 0) {
    throw "Inline python failed."
  }
}

function Clear-SessionArtifacts {
  param([string]$TargetSessionKey)

  Invoke-InlinePython @"
import sqlite3

db_path = r"$dbPath"
session_key = r"$TargetSessionKey"
conn = sqlite3.connect(db_path, timeout=30)
conn.execute("PRAGMA busy_timeout = 30000")

tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
excluded_session_tables = {"backvoice_runs", "backvoice_evals"}

turn_ids = []
if "turn_plans" in tables:
    turn_ids = [str(row[0]) for row in conn.execute("SELECT turn_id FROM turn_plans WHERE session_key = ?", (session_key,)).fetchall()]

for table in tables:
    if table in excluded_session_tables:
        continue
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if "session_key" in cols:
        conn.execute(f"DELETE FROM {table} WHERE session_key = ?", (session_key,))

if turn_ids:
    placeholders = ",".join(["?"] * len(turn_ids))
    for table in tables:
        if table in excluded_session_tables:
            continue
        cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if "turn_id" in cols and "session_key" not in cols:
            conn.execute(f"DELETE FROM {table} WHERE turn_id IN ({placeholders})", tuple(turn_ids))

conn.commit()
"@
}

$artifacts = @()

Clear-SessionArtifacts -TargetSessionKey $SessionKey

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("status")
$initialStatus = $artifacts[-1].result
if (-not $initialStatus.backvoice) {
  throw "Initial status did not return backvoice state."
}
if (-not $initialStatus.bodyBudget) {
  throw "Initial status did not return bodyBudget."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("backvoice-runtime-set") -Payload @{
  mode = "codex_only"
  activeProvider = "codex"
  shadowProvider = "openclaw"
  fallbackEnabled = $false
  openclawBackvoiceSuspended = $true
  shadowExecutionEnabled = $false
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("status")
$codexOnlyStatus = $artifacts[-1].result
if ([string]$codexOnlyStatus.backvoice.activeProvider -ne "codex") {
  throw "Codex-only cutover did not keep codex active."
}
if ([string]$codexOnlyStatus.backvoice.mode -ne "codex_only") {
  throw "Backvoice runtime mode was not codex_only."
}
if (-not [bool]$codexOnlyStatus.backvoice.openclawBackvoiceSuspended) {
  throw "OpenClaw backvoice was not marked suspended."
}
if ([bool]$codexOnlyStatus.backvoice.fallbackEnabled) {
  throw "Fallback remained enabled under codex-only routing."
}
if ([bool]$codexOnlyStatus.backvoice.shadowExecutionEnabled) {
  throw "Shadow execution remained enabled under codex-only routing."
}
if (@($codexOnlyStatus.backvoice.promotionBlockers).Count -gt 0) {
  throw "Codex-only status still reported promotion blockers."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("consult-backvoice") -Payload @{
  prompt = "plan how to harden runtime mutation gates"
  provider = "openclaw"
} -AcceptStatus @("SKIP")
$openclawConsult = $artifacts[-1].result
if ([string]$openclawConsult.status -ne "SKIP") {
  throw "Explicit OpenClaw consult should skip under codex-only routing."
}
if ([string]$openclawConsult.provider -and [string]$openclawConsult.provider -eq "openclaw") {
  throw "Explicit OpenClaw consult still executed under codex-only routing."
}
if ([string]::IsNullOrWhiteSpace([string]$openclawConsult.continuitySessionKey)) {
  throw "Consult-backvoice did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$openclawConsult.continuitySessionScope)) {
  throw "Consult-backvoice did not expose continuity session scope."
}
if ($null -eq $openclawConsult.continuityConsumptionState) {
  throw "Consult-backvoice did not expose continuity consumption state."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("consult-backvoice") -Payload @{
  prompt = "read the current continuity state only"
  provider = "auto"
} -AcceptStatus @("SKIP")
$noConsultBackvoice = $artifacts[-1].result
if ([string]$noConsultBackvoice.status -ne "SKIP") {
  throw "Non-required consult-backvoice should skip cleanly."
}
if ([string]::IsNullOrWhiteSpace([string]$noConsultBackvoice.continuitySessionKey)) {
  throw "No-consult backvoice path did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$noConsultBackvoice.continuitySessionScope)) {
  throw "No-consult backvoice path did not expose continuity session scope."
}
if ($null -eq $noConsultBackvoice.continuityConsumptionState) {
  throw "No-consult backvoice path did not expose continuity consumption state."
}
if (@($noConsultBackvoice.continuityExactTail).Count -lt 1) {
  throw "No-consult backvoice path did not expose bounded continuity exact tail."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-start") -Payload @{
  sessionKey = $SessionKey
  agentId = "main"
  prompt = "maintenance inspect runtime posture and current commitments"
}
$safeReadTurn = $artifacts[-1].result
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-state") -Payload @{
  turnId = $safeReadTurn.turnId
}
$safeReadTurnState = $artifacts[-1].result.turnState
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-end") -Payload @{
  turnId = $safeReadTurn.turnId
  sessionKey = $SessionKey
  success = $true
  prompt = "maintenance inspect runtime posture and current commitments"
  assistantText = "Fast regression completed a read-only inspection."
  toolNames = @("read")
  dispatches = $safeReadTurnState.dispatches
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-start") -Payload @{
  sessionKey = $SessionKey
  agentId = "main"
  prompt = "recover the gateway after interruption and inspect guardian restart posture"
}
$guardianTurn = $artifacts[-1].result
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-state") -Payload @{
  turnId = $guardianTurn.turnId
}
$guardianTurnState = $artifacts[-1].result.turnState
if (-not ($guardianTurnState.dispatches | Where-Object { $_.kind -eq "guardian" })) {
  throw "Guardian dispatch was not recorded for recovery/gateway turn."
}
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-end") -Payload @{
  turnId = $guardianTurn.turnId
  sessionKey = $SessionKey
  success = $true
  prompt = "recover the gateway after interruption and inspect guardian restart posture"
  assistantText = "Fast regression completed a guardian recovery inspection."
  toolNames = @("read")
  dispatches = $guardianTurnState.dispatches
}

Invoke-InlinePython @"
import json
import sqlite3
from datetime import datetime, timezone

db_path = r"$dbPath"
conn = sqlite3.connect(db_path, timeout=30)
conn.execute("PRAGMA busy_timeout = 30000")
now = datetime.now(timezone.utc)
hour_start = now.replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
budget = {
    "limits": {
        "maxExecutionsPerHour": 6,
        "maxBackgroundExecutionsPerHour": 3,
        "maxAdvisoryReadonlyPerHour": 2,
        "maxUrgentGuardianPerHour": 1,
        "maxPlanWritesPerDay": 40,
        "maxWatcherAddsPerDay": 1,
        "maxExperimentMinutesPerDay": 45,
        "maxExperimentsPerDay": 3,
        "maxAdoptionAttemptsPerDay": 1,
    },
    "executionHourStart": hour_start,
    "executionsThisHour": 3,
    "executionPools": {
        "background": {"used": 3, "limit": 3, "lastConsumedAt": now.isoformat().replace("+00:00", "Z")},
        "advisoryReadonly": {"used": 0, "limit": 2, "lastConsumedAt": ""},
        "urgentGuardian": {"used": 0, "limit": 1, "lastConsumedAt": ""},
    },
    "reusedFreshEvidence": [],
}
conn.execute(
    """
    INSERT INTO body_state(state_key, state_value_json, updated_at)
    VALUES ('body/budgets', ?, ?)
    ON CONFLICT(state_key) DO UPDATE SET state_value_json = excluded.state_value_json, updated_at = excluded.updated_at;
    """,
    (json.dumps(budget), now.isoformat().replace("+00:00", "Z")),
)
conn.commit()
"@

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("probe-body") -Payload @{ prompt = "check runtime scheduler health and status" }
$advisoryProbe = $artifacts[-1].result
if (-not (@($advisoryProbe.dispatch.detailLines) | Where-Object { $_ -eq "pool=advisoryReadonly" })) {
  throw "Background-saturated body probe did not route through the advisory pool."
}

Invoke-InlinePython @"
import json
import sqlite3
from datetime import datetime, timezone

db_path = r"$dbPath"
conn = sqlite3.connect(db_path, timeout=30)
conn.execute("PRAGMA busy_timeout = 30000")
now = datetime.now(timezone.utc)
hour_start = now.replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
budget = {
    "limits": {
        "maxExecutionsPerHour": 6,
        "maxBackgroundExecutionsPerHour": 3,
        "maxAdvisoryReadonlyPerHour": 2,
        "maxUrgentGuardianPerHour": 1,
        "maxPlanWritesPerDay": 40,
        "maxWatcherAddsPerDay": 1,
        "maxExperimentMinutesPerDay": 45,
        "maxExperimentsPerDay": 3,
        "maxAdoptionAttemptsPerDay": 1,
    },
    "executionHourStart": hour_start,
    "executionsThisHour": 5,
    "executionPools": {
        "background": {"used": 3, "limit": 3, "lastConsumedAt": now.isoformat().replace("+00:00", "Z")},
        "advisoryReadonly": {"used": 2, "limit": 2, "lastConsumedAt": now.isoformat().replace("+00:00", "Z")},
        "urgentGuardian": {"used": 0, "limit": 1, "lastConsumedAt": ""},
    },
    "reusedFreshEvidence": [],
}
conn.execute(
    """
    INSERT INTO body_state(state_key, state_value_json, updated_at)
    VALUES ('body/budgets', ?, ?)
    ON CONFLICT(state_key) DO UPDATE SET state_value_json = excluded.state_value_json, updated_at = excluded.updated_at;
    """,
    (json.dumps(budget), now.isoformat().replace("+00:00", "Z")),
)
conn.commit()
"@

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("probe-body") -Payload @{ prompt = "recover the guardian after interruption and inspect runtime status" }
$urgentProbe = $artifacts[-1].result
if (-not (@($urgentProbe.dispatch.detailLines) | Where-Object { $_ -eq "pool=urgentGuardian" })) {
  throw "Recovery/guardian body probe did not route through the urgent pool."
}

Invoke-InlinePython @"
import json
import sqlite3
import uuid
from datetime import datetime, timezone

db_path = r"$dbPath"
conn = sqlite3.connect(db_path, timeout=30)
conn.execute("PRAGMA busy_timeout = 30000")
now = datetime.now(timezone.utc)
stamp = now.isoformat().replace("+00:00", "Z")
hour_start = now.replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
budget = {
    "limits": {
        "maxExecutionsPerHour": 6,
        "maxBackgroundExecutionsPerHour": 3,
        "maxAdvisoryReadonlyPerHour": 2,
        "maxUrgentGuardianPerHour": 1,
        "maxPlanWritesPerDay": 40,
        "maxWatcherAddsPerDay": 1,
        "maxExperimentMinutesPerDay": 45,
        "maxExperimentsPerDay": 3,
        "maxAdoptionAttemptsPerDay": 1,
    },
    "executionHourStart": hour_start,
    "executionsThisHour": 3,
    "executionPools": {
        "background": {"used": 3, "limit": 3, "lastConsumedAt": stamp},
        "advisoryReadonly": {"used": 0, "limit": 2, "lastConsumedAt": ""},
        "urgentGuardian": {"used": 0, "limit": 1, "lastConsumedAt": ""},
    },
    "reusedFreshEvidence": [],
}
conn.execute(
    """
    INSERT INTO body_state(state_key, state_value_json, updated_at)
    VALUES ('body/budgets', ?, ?)
    ON CONFLICT(state_key) DO UPDATE SET state_value_json = excluded.state_value_json, updated_at = excluded.updated_at;
    """,
    (json.dumps(budget), stamp),
)
conn.execute(
    """
    INSERT INTO plan_runs(run_id, plan_id, started_at, finished_at, status, verifier_status, summary, result_json, evidence_refs_json, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """,
    (
        str(uuid.uuid4()),
        "heartbeat_check",
        stamp,
        stamp,
        "PASS",
        "pass",
        "fresh heartbeat evidence for fast regression reuse",
        "{}",
        "[]",
        stamp,
    ),
)
conn.commit()
"@

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("probe-body") -Payload @{ prompt = "check runtime scheduler health and status" }
$reusedProbe = $artifacts[-1].result
if ([string]$reusedProbe.dispatch.source -notlike "body_freshness_reuse:*") {
  throw "Fresh body evidence was not reused inside the configured freshness window."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("status")
$bodyReuseStatus = $artifacts[-1].result
if (-not (@($bodyReuseStatus.bodyBudget.reusedFreshEvidence) | Where-Object { $_ -like "heartbeat_check@*" })) {
  throw "Status did not expose reused fresh body evidence."
}

Invoke-InlinePython @"
import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

db_path = r"$dbPath"
session_key = "$SessionKey"
conn = sqlite3.connect(db_path, timeout=30)
conn.execute("PRAGMA busy_timeout = 30000")
now = datetime.now(timezone.utc)
stamp = now.isoformat().replace("+00:00", "Z")

for table in [
    "operator_messages",
    "idle_main_reviews",
    "idle_backvoice_reviews",
    "idle_deliberation_queue",
    "idle_reflections",
]:
    conn.execute(f"DELETE FROM {table} WHERE session_key = ?", (session_key,))

reflection_id = str(uuid.uuid4())
queue_id = str(uuid.uuid4())
backvoice_review_id = str(uuid.uuid4())
main_review_id = str(uuid.uuid4())
message_id = str(uuid.uuid4())
conn.execute(
    """
    INSERT INTO idle_reflections(reflection_id, session_key, mode, provider, status, title, summary, question, significance, surfaced, packet_id, scratch_path, memory_candidate_ids_json, detail_json, evidence_json, created_at)
    VALUES (?, ?, 'dream', 'controller', 'pass', 'Fast regression reviewed thought', 'A reviewed internal thought should be deliverable only after main promotion.', '', 0.9, 1, 'packet-fast', 'brain/scratch/me-anna/dreams/fast-regression.md', '[]', '{}', '[]', ?);
    """,
    (reflection_id, session_key, stamp),
)
conn.execute(
    """
    INSERT INTO idle_deliberation_queue(queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id, significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id, operator_message_id, failover_after, bypassed_main, detail_json, evidence_json, created_at, updated_at)
    VALUES (?, ?, ?, 'dream', 'Fast regression reviewed thought', 'A reviewed internal thought should be deliverable only after main promotion.', 'brain/scratch/me-anna/dreams/fast-regression.md', 'packet-fast', 0.9, 1, 'message_queued', 'important', ?, ?, ?, '', 0, '{}', '[]', ?, ?);
    """,
    (queue_id, reflection_id, session_key, backvoice_review_id, main_review_id, message_id, stamp, stamp),
)
conn.execute(
    """
    INSERT INTO idle_backvoice_reviews(review_id, queue_id, reflection_id, session_key, provider, winner, shadow, promotion_state, status, decision, disposition, summary, next_action, risks_json, contradictions_json, evidence_json, raw_json, created_at)
    VALUES (?, ?, ?, ?, 'codex', 'codex', 0, 'promoted_codex_active', 'pass', 'accept', 'escalate', 'Backvoice accepted the reviewed thought.', 'Deliver if main agrees.', '[]', '[]', '[]', '{}', ?);
    """,
    (backvoice_review_id, queue_id, reflection_id, session_key, stamp),
)
conn.execute(
    """
    INSERT INTO idle_main_reviews(review_id, queue_id, reflection_id, session_key, status, decision, operator_summary, why_now, bounded_next_action, memory_impact, commitment_handling, coherence_impact, raw_text, evidence_json, created_at)
    VALUES (?, ?, ?, ?, 'pass', 'promote_important', 'I have a bounded runtime note.', 'This is the settled main-reviewed voice.', 'Inspect the current runtime posture.', 'candidate_memory', 'suggest_only', 'Improves coherent operator visibility.', 'decision: promote_important', '[]', ?);
    """,
    (main_review_id, queue_id, reflection_id, session_key, stamp),
)
conn.execute(
    """
    INSERT INTO operator_messages(message_id, queue_id, reflection_id, session_key, source_mode, severity, delivery_class, title, message, why_now, bounded_next_action, packet_id, scratch_path, main_review_id, backvoice_review_id, bypassed_main, channel, dedupe_key, status, evidence_json, deliver_after, created_at, sent_at)
    VALUES (?, ?, ?, ?, 'dream', 'important', 'important', 'Fast regression reviewed thought', 'I have a bounded runtime note.', 'This is the settled main-reviewed voice.', 'Inspect the current runtime posture.', 'packet-fast', 'brain/scratch/me-anna/dreams/fast-regression.md', ?, ?, 0, 'telegram', 'fast-regression-reviewed', 'pending', '[]', '', ?, '');
    """,
    (message_id, queue_id, reflection_id, session_key, main_review_id, backvoice_review_id, stamp),
)

urgent_reflection_id = str(uuid.uuid4())
urgent_queue_id = str(uuid.uuid4())
urgent_backvoice_review_id = str(uuid.uuid4())
conn.execute(
    """
    INSERT INTO idle_reflections(reflection_id, session_key, mode, provider, status, title, summary, question, significance, surfaced, packet_id, scratch_path, memory_candidate_ids_json, detail_json, evidence_json, created_at)
    VALUES (?, ?, 'curiosity', 'controller', 'warn', 'Fast regression urgent risk', 'An urgent runtime risk requires failover coverage.', '', 1.0, 0, '', '', '[]', '{}', '[]', ?);
    """,
    (urgent_reflection_id, session_key, stamp),
)
conn.execute(
    """
    INSERT INTO idle_deliberation_queue(queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id, significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id, operator_message_id, failover_after, bypassed_main, detail_json, evidence_json, created_at, updated_at)
    VALUES (?, ?, ?, 'curiosity', 'Fast regression urgent risk', 'An urgent runtime risk requires failover coverage.', '', '', 1.0, 0, 'pending_main', 'urgent_system_risk', ?, '', '', ?, 0, '{}', '[]', ?, ?);
    """,
    (urgent_queue_id, urgent_reflection_id, session_key, urgent_backvoice_review_id, (now - timedelta(minutes=20)).isoformat().replace("+00:00", "Z"), stamp, stamp),
)
conn.execute(
    """
    INSERT INTO idle_backvoice_reviews(review_id, queue_id, reflection_id, session_key, provider, winner, shadow, promotion_state, status, decision, disposition, summary, next_action, risks_json, contradictions_json, evidence_json, raw_json, created_at)
    VALUES (?, ?, ?, ?, 'codex', 'codex', 0, 'promoted_codex_active', 'warn', 'bypass', 'urgent_system_risk', 'Backvoice marked this as urgent system risk.', 'Inspect the runtime risk immediately.', '[]', '[]', '[]', '{}', ?);
    """,
    (urgent_backvoice_review_id, urgent_queue_id, urgent_reflection_id, session_key, stamp),
)
conn.commit()
print(json.dumps({
    "reviewedMessageId": message_id,
    "urgentQueueId": urgent_queue_id,
}))
"@
$seededPipeline = $LASTEXITCODE
if ($seededPipeline -ne 0) {
  throw "Failed to seed deterministic idle-deliberation coverage."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("deliver-operator-messages") -Payload @{
  dryRun = $true
  maxItems = 5
}
$deliveryResult = $artifacts[-1].result
if (@($deliveryResult.deliveries).Count -lt 1) {
  throw "Deliver operator messages did not process the main-reviewed pending message."
}
if (@($deliveryResult.bypassed).Count -lt 1) {
  throw "Deliver operator messages did not exercise urgent bypass handling."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("memory", "score") -Payload @{
  sessionKey = $SessionKey
  turnId = $safeReadTurn.turnId
  memoryClass = "procedural"
  title = "Use me_anna_ctl.py as the control plane entrypoint"
  content = "Codex and other non-human clients should drive the runtime through me_anna_ctl.py."
  operatorSalience = 0.9
  recurrence = 0.6
  taskRelevance = 0.8
  relationalImportance = 0.5
  verifiedUsefulness = 0.8
  confidence = 0.85
  sourceRefs = @("brain/tools/me_anna_ctl.py")
}
$promotedMemory = $artifacts[-1].result
if (-not [string]::IsNullOrWhiteSpace([string]$promotedMemory.materialized.targetPath)) {
  $artifacts += Invoke-ControlPlaneJson -CommandArgs @("memory", "score") -Payload @{
    sessionKey = $SessionKey
    turnId = $safeReadTurn.turnId
    memoryClass = "procedural"
    title = "Use me_anna_ctl.py as the control plane entrypoint"
    content = "Conflicting durable memory content for fast regression quarantine coverage."
    operatorSalience = 0.95
    recurrence = 0.95
    taskRelevance = 0.9
    relationalImportance = 0.5
    verifiedUsefulness = 0.9
    confidence = 0.9
    sourceRefs = @("brain/tools/me_anna_ctl.py")
  }
}
$quarantinedMemory = $artifacts[-1].result
if ([string]$quarantinedMemory.materialized.status -ne "quarantined") {
  throw "Conflicting memory candidate was not quarantined."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("contradiction-scan") -Payload @{ sessionKey = $SessionKey }
$contradictionScan = $artifacts[-1].result
$targetContradictions = @($contradictionScan.contradictions | Where-Object { $_.kind -eq "memory_conflict" -and $_.detail -like "title collision without explicit supersedes: Use me_anna_ctl.py*" })
if ($targetContradictions.Count -gt 0) {
  $artifacts += Invoke-ControlPlaneJson -CommandArgs @("contradiction-resolve") -Payload @{
    contradictionId = [string]$targetContradictions[0].contradictionId
    outcome = "supersede"
    note = "Fast regression superseded duplicate me_anna_ctl procedural memory conflicts."
  }
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("contradiction-scan") -Payload @{ sessionKey = $SessionKey }
$postResolveContradictions = $artifacts[-1].result
if (@($postResolveContradictions.contradictions | Where-Object { $_.kind -eq "memory_conflict" -and $_.detail -like "title collision without explicit supersedes: Use me_anna_ctl.py*" }).Count -gt 0) {
  throw "Duplicate me_anna_ctl procedural-memory contradiction remained open after supersede resolution."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("self-model-refresh") -Payload @{
  sessionKey = $SessionKey
  sourceType = "fast_regression"
  sourceRef = "self-model-refresh"
  note = "Fast regression refreshed the self-model after contradiction cleanup."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("recover") -Payload @{ sessionKey = $SessionKey }
$recoverResult = $artifacts[-1].result
if (-not $recoverResult.selfModel) {
  throw "Recover did not return self-model state."
}
if (-not $recoverResult.coherence) {
  throw "Recover did not return coherence scores."
}
if (-not $recoverResult.idleDeliberation) {
  throw "Recover did not return idle deliberation state."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.idleDeliberation.lockState)) {
  throw "Recover did not expose idle deliberation lockState."
}
if ($null -eq $recoverResult.idleDeliberation.staleLock) {
  throw "Recover did not expose idle deliberation staleLock."
}
if ($null -eq $recoverResult.idleDeliberation.lockRecoveryAvailable) {
  throw "Recover did not expose idle deliberation lockRecoveryAvailable."
}
if (-not $recoverResult.sensorium) {
  throw "Recover did not return sensorium state."
}
if (-not $recoverResult.sensorPressure) {
  throw "Recover did not return sensor pressure."
}
if (-not $recoverResult.awarenessSummary) {
  throw "Recover did not return awareness summary."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.awarenessSummary.focusNarrative)) {
  throw "Recover did not return awareness focus narrative."
}
if (-not $recoverResult.evolutionProposals) {
  throw "Recover did not return evolution proposals."
}
if (-not $recoverResult.digestSummary) {
  throw "Recover did not return digest summary."
}
if ($null -eq $recoverResult.digestSummary.reviewWarranted) {
  throw "Recover did not return digest review-warranted state."
}
if (-not $recoverResult.evolutionDigest) {
  throw "Recover did not return evolution digest."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.evolutionDigest.approvalBoundary)) {
  throw "Recover did not return evolution approval boundary."
}
if (-not $recoverResult.maintenanceState) {
  throw "Recover did not return maintenance state."
}
if (-not $recoverResult.continuityState) {
  throw "Recover did not return continuity state."
}
if ($null -eq $recoverResult.latestContinuityPacket) {
  throw "Recover did not return latest continuity packet."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.latestContinuityPacket.continuitySessionKey)) {
  throw "Recover latest continuity packet did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.latestContinuityPacket.continuitySessionScope)) {
  throw "Recover latest continuity packet did not expose continuity session scope."
}
if ($null -eq $recoverResult.continuityFreshness) {
  throw "Recover did not return continuity freshness."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.continuitySessionKey)) {
  throw "Recover did not return continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.continuitySessionScope)) {
  throw "Recover did not return continuity session scope."
}
if ($null -eq $recoverResult.continuityRequiredFirst) {
  throw "Recover did not return continuity required-first state."
}
if ($null -eq $recoverResult.continuityFallbackUsed) {
  throw "Recover did not return continuity fallback state."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("status")
$finalStatus = $artifacts[-1].result
if ([string]$finalStatus.backvoice.activeProvider -ne "codex") {
  throw "Final status lost codex as active backvoice provider."
}
if ([string]$finalStatus.backvoice.mode -ne "codex_only") {
  throw "Final status lost codex-only routing."
}
if (-not $finalStatus.bodyBudget.background -or -not $finalStatus.bodyBudget.advisoryReadonly -or -not $finalStatus.bodyBudget.urgentGuardian) {
  throw "Final status did not expose split body budget pools."
}
if (-not ($finalStatus.bodyBudget.PSObject.Properties.Name -contains "exhaustedPools")) {
  throw "Final status did not expose exhausted body pools."
}
if (-not ($finalStatus.bodyBudget.PSObject.Properties.Name -contains "reusedFreshEvidence")) {
  throw "Final status did not expose reused fresh evidence."
}
if (-not $finalStatus.idleDeliberation) {
  throw "Final status did not report idle deliberation state."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.idleDeliberation.lockState)) {
  throw "Final status did not expose idle deliberation lockState."
}
if ([string]$finalStatus.idleDeliberation.lockState -notin @("idle","active","stale")) {
  throw "Final status exposed an invalid idle deliberation lockState."
}
if ($null -eq $finalStatus.idleDeliberation.staleLock) {
  throw "Final status did not expose idle deliberation staleLock."
}
if ($null -eq $finalStatus.idleDeliberation.lockRecoveryAvailable) {
  throw "Final status did not expose idle deliberation lockRecoveryAvailable."
}
if ($finalStatus.idleDeliberation.staleLock -and [string]::IsNullOrWhiteSpace([string]$finalStatus.idleDeliberation.recoveryRecommended)) {
  throw "Final status exposed a stale idle deliberation lock without a recovery recommendation."
}
if (@($finalStatus.recentMainReviews).Count -lt 1) {
  throw "Final status did not report recent main reviews."
}
if (($finalStatus.operatorMessages.pendingCount + $finalStatus.operatorMessages.sentCount + $finalStatus.operatorMessages.bypassedCount) -lt 1) {
  throw "Final status did not report operator message activity."
}
if (-not $finalStatus.sensorium -or [string]$finalStatus.sensorium.mode -ne "grounded_core") {
  throw "Final status did not expose grounded sensorium mode."
}
if (@($finalStatus.sensorPressure.topActive).Count -lt 1) {
  throw "Final status did not expose active sensor pressure."
}
if (@($finalStatus.sensorRouting.selected).Count -lt 1) {
  throw "Final status did not expose selected sensor routing."
}
if (@($finalStatus.awarenessSummary.topActiveSensorPressures).Count -lt 1) {
  throw "Final status did not expose bounded awareness summary pressures."
}
if (-not $finalStatus.digestReadiness) {
  throw "Final status did not expose digest readiness."
}
if (-not $finalStatus.digestSummary) {
  throw "Final status did not expose digest summary."
}
if (-not $finalStatus.evolutionDigest) {
  throw "Final status did not expose evolution digest."
}
if (-not $finalStatus.evolutionFindings) {
  throw "Final status did not expose evolution findings."
}
if (-not $finalStatus.evolutionProposals -or @($finalStatus.evolutionProposals).Count -lt 1) {
  throw "Final status did not expose bounded evolution proposals."
}
if ($null -eq $finalStatus.sensorClassCandidates) {
  throw "Final status did not expose sensor class candidates."
}
if (-not $finalStatus.maintenanceFindings) {
  throw "Final status did not expose maintenance findings."
}
if (-not $finalStatus.maintenanceActions) {
  throw "Final status did not expose maintenance actions."
}
if (-not $finalStatus.maintenanceState) {
  throw "Final status did not expose maintenance state."
}
if (-not $finalStatus.uncertaintyProfile) {
  throw "Final status did not expose uncertainty profile."
}
if (-not $finalStatus.evalScorecard) {
  throw "Final status did not expose evaluation scorecard."
}
if (-not $finalStatus.continuityState) {
  throw "Final status did not expose continuity state."
}
if ($null -eq $finalStatus.latestContinuityPacket) {
  throw "Final status did not expose the latest continuity packet."
}
if ($null -eq $finalStatus.continuityFreshness) {
  throw "Final status did not expose continuity freshness."
}
if ($null -eq $finalStatus.continuityRequiredFirst) {
  throw "Final status did not expose continuity required-first state."
}
if ($null -eq $finalStatus.continuityFallbackUsed) {
  throw "Final status did not expose continuity fallback state."
}
if (@($finalStatus.continuityExactTail).Count -gt 5) {
  throw "Final status exposed an oversized continuity exact tail."
}
if (-not $finalStatus.awarenessSummary.focusDrivers -or @($finalStatus.awarenessSummary.focusDrivers).Count -lt 1) {
  throw "Final status did not expose awareness focus drivers."
}
if ($null -eq $finalStatus.awarenessSummary.compressionQuality -or [double]$finalStatus.awarenessSummary.compressionQuality -le 0) {
  throw "Final status did not expose a positive awareness compression quality."
}
if ($null -eq $finalStatus.awarenessSummary.deprioritizedReasons) {
  throw "Final status did not expose deprioritized awareness reasons."
}
if ($null -eq $finalStatus.awarenessSummary.selectedCount -or [int]$finalStatus.awarenessSummary.selectedCount -lt 1) {
  throw "Final status did not expose a positive selected awareness count."
}
if ($null -eq $finalStatus.awarenessSummary.deprioritizedCount -or [int]$finalStatus.awarenessSummary.deprioritizedCount -lt 0) {
  throw "Final status did not expose awareness deprioritized count."
}
if (-not $finalStatus.sensorPressure.behaviorModifiers) {
  throw "Final status did not expose awareness behavior modifiers."
}
if ($null -eq $finalStatus.sensorPressure.behaviorModifiers.repairBias) {
  throw "Final status did not expose repair bias."
}
if ([string]$finalStatus.sensorPressure.behaviorModifiers.commitmentFocusBias -eq "") {
  throw "Final status did not expose commitment focus bias."
}
if ($null -eq $finalStatus.awarenessSummary.blindSpots) {
  throw "Final status did not expose awareness blind spots."
}
if ([string]$finalStatus.awarenessSummary.evidenceStatus -eq "") {
  throw "Final status did not expose awareness summary evidence status."
}
if ([string]$finalStatus.awarenessSummary.uncertaintyClass -eq "") {
  throw "Final status did not expose awareness summary uncertainty class."
}
if ([string]$finalStatus.awarenessSummary.provenanceSummary -eq "") {
  throw "Final status did not expose awareness summary provenance."
}
if ([string]$finalStatus.awarenessSummary.focusNarrative -eq "") {
  throw "Final status did not expose awareness focus narrative."
}
if ([string]$finalStatus.awarenessSummary.currentFocusRationale -eq "") {
  throw "Final status did not expose awareness current-focus rationale."
}
if ([string]$finalStatus.digestSummary.evidenceStatus -eq "") {
  throw "Final status did not expose digest summary evidence status."
}
if ($null -eq $finalStatus.digestSummary.reviewWarranted) {
  throw "Final status did not expose digest review-warranted state."
}
if ([string]$finalStatus.digestSummary.topProposalClass -eq "") {
  throw "Final status did not expose digest top proposal class."
}
if ([string]$finalStatus.digestSummary.topProposalWhyFirst -eq "") {
  throw "Final status did not expose digest top proposal ordering reason."
}
if ([string]$finalStatus.digestSummary.topProposalNarrative -eq "") {
  throw "Final status did not expose digest top proposal narrative."
}
if ([string]$finalStatus.digestSummary.topProposalTradeoff -eq "") {
  throw "Final status did not expose digest top proposal tradeoff."
}
if (@($finalStatus.digestSummary.topProposalEvidenceHighlights).Count -lt 1) {
  throw "Final status did not expose digest top proposal evidence highlights."
}
if ([string]$finalStatus.digestSummary.topProposalStopAt -eq "") {
  throw "Final status did not expose digest top proposal stop-at boundary."
}
if ([string]$finalStatus.digestSummary.topProposalBottleneckSignature -eq "") {
  throw "Final status did not expose digest top proposal bottleneck signature."
}
if ([string]$finalStatus.digestSummary.topProposalUnblockCondition -eq "") {
  throw "Final status did not expose digest top proposal unblock condition."
}
if ([string]$finalStatus.digestSummary.topProposalApprovalBoundary -eq "") {
  throw "Final status did not expose digest top proposal approval boundary."
}
if ($null -eq $finalStatus.digestSummary.topProposalResearchPacket) {
  throw "Final status did not expose digest top proposal research packet."
}
if (@($finalStatus.digestSummary.topProposalResearchPacket.researchQuestions).Count -lt 2) {
  throw "Final status digest research packet did not expose enough bounded research questions."
}
if (@($finalStatus.digestSummary.topProposalResearchPacket.comparisonAxes).Count -lt 2) {
  throw "Final status digest research packet did not expose comparison axes."
}
if ([string]$finalStatus.digestSummary.topProposalResearchPacket.decisionRule -eq "") {
  throw "Final status digest research packet did not expose a decision rule."
}
if ($null -eq $finalStatus.digestSummary.deprioritizedProposals) {
  throw "Final status did not expose digest deprioritized proposal list."
}
if ([string]$finalStatus.evolutionDigest.evidenceStatus -eq "") {
  throw "Final status did not expose evolution digest evidence status."
}
if ($null -eq $finalStatus.evolutionDigest.topProposalQuality) {
  throw "Final status did not expose evolution digest proposal quality."
}
if ([string]$finalStatus.evolutionDigest.topProposalReason -eq "") {
  throw "Final status did not expose evolution digest proposal reason."
}
if ([string]$finalStatus.evolutionDigest.topProposalWhyFirst -eq "") {
  throw "Final status did not expose evolution digest top proposal ordering explanation."
}
if ([string]$finalStatus.evolutionDigest.orderingNarrative -eq "") {
  throw "Final status did not expose evolution digest ordering narrative."
}
if ([string]$finalStatus.evolutionDigest.approvalBoundary -eq "") {
  throw "Final status did not expose evolution digest approval boundary."
}
if ([string]$finalStatus.evolutionDigest.topProposalNarrative -eq "") {
  throw "Final status did not expose evolution digest proposal narrative."
}
if ([string]$finalStatus.evolutionDigest.topProposalTradeoff -eq "") {
  throw "Final status did not expose evolution digest proposal tradeoff."
}
if (@($finalStatus.evolutionDigest.topProposalEvidenceHighlights).Count -lt 1) {
  throw "Final status did not expose evolution digest evidence highlights."
}
if ([string]$finalStatus.evolutionDigest.topProposalStopAt -eq "") {
  throw "Final status did not expose evolution digest stop-at boundary."
}
if ([string]$finalStatus.evolutionDigest.topProposalBottleneckSignature -eq "") {
  throw "Final status did not expose evolution digest bottleneck signature."
}
if ([string]$finalStatus.evolutionDigest.topProposalUnblockCondition -eq "") {
  throw "Final status did not expose evolution digest unblock condition."
}
if ($null -eq $finalStatus.evolutionDigest.topProposalResearchPacket) {
  throw "Final status did not expose evolution digest research packet."
}
if (@($finalStatus.evolutionDigest.topProposalResearchPacket.researchQuestions).Count -lt 2) {
  throw "Final status evolution digest research packet did not expose enough bounded research questions."
}
if (@($finalStatus.evolutionDigest.topProposalResearchPacket.comparisonAxes).Count -lt 2) {
  throw "Final status evolution digest research packet did not expose comparison axes."
}
if ([string]$finalStatus.evolutionDigest.topProposalResearchPacket.stopAt -eq "") {
  throw "Final status evolution digest research packet did not expose a stop-at boundary."
}
if ($null -eq $finalStatus.evolutionDigest.deprioritizedProposalClasses) {
  throw "Final status did not expose evolution digest deprioritized proposal classes."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.continuitySessionKey)) {
  throw "Final status did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.continuitySessionScope)) {
  throw "Final status did not expose continuity session scope."
}
if ($null -eq $finalStatus.continuityConsumptionState) {
  throw "Final status did not expose continuity consumption state."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.latestContinuityPacket.continuitySessionKey)) {
  throw "Final status latest continuity packet did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.latestContinuityPacket.continuitySessionScope)) {
  throw "Final status latest continuity packet did not expose continuity session scope."
}
if ($null -eq $finalStatus.continuityConsumptionState.requiredFirst) {
  throw "Final status continuity consumption state did not expose requiredFirst."
}
if ($null -eq $finalStatus.continuityConsumptionState.handoffAcknowledged) {
  throw "Final status continuity consumption state did not expose handoffAcknowledged."
}
if ($null -eq $finalStatus.continuityConsumptionState.handoffAcknowledgedAt) {
  throw "Final status continuity consumption state did not expose handoffAcknowledgedAt."
}
if ($null -eq $finalStatus.continuityConsumptionState.handoffFromPacketId) {
  throw "Final status continuity consumption state did not expose handoffFromPacketId."
}
if ($null -eq $finalStatus.continuityConsumptionState.handoffFromLane) {
  throw "Final status continuity consumption state did not expose handoffFromLane."
}
if ($null -eq $finalStatus.continuityConsumptionState.handoffFromSourceRef) {
  throw "Final status continuity consumption state did not expose handoffFromSourceRef."
}
if ($finalStatus.continuityConsumptionState.handoffAcknowledged) {
  if ([string]::IsNullOrWhiteSpace([string]$finalStatus.continuityConsumptionState.handoffAcknowledgedAt)) {
    throw "Final status continuity handoff acknowledgement did not expose handoffAcknowledgedAt."
  }
  if ([string]::IsNullOrWhiteSpace([string]$finalStatus.continuityConsumptionState.handoffFromPacketId)) {
    throw "Final status continuity handoff acknowledgement did not expose handoffFromPacketId."
  }
  if ([string]::IsNullOrWhiteSpace([string]$finalStatus.continuityConsumptionState.handoffFromLane)) {
    throw "Final status continuity handoff acknowledgement did not expose handoffFromLane."
  }
}
if ([string]$finalStatus.sensorPressure.behaviorModifiers.focusSelectionPolicy -eq "") {
  throw "Final status did not expose awareness focus-selection policy."
}
if ([string]$finalStatus.sensorPressure.behaviorModifiers.whyNow -eq "") {
  throw "Final status did not expose awareness why-now behavior narrative."
}
if ($null -eq $finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure) {
  throw "Final status did not expose continuity-memory pressure."
}
if (-not $finalStatus.sensorPressure.behaviorModifiers.deferNonUrgentDelivery) {
  throw "Final status did not keep nonurgent delivery deferred under the current repair-first floor."
}
if ([string]$finalStatus.sensorPressure.behaviorModifiers.commitmentFocusBias -notin @("wrapper_cleanup_and_memory_compress","cleanup_and_compress")) {
  throw "Final status did not keep commitment focus biased toward cleanup/compression under the current live pressure."
}
if ($null -eq $finalStatus.sensorPressure.behaviorModifiers.raiseWrapperCleanupPriority) {
  throw "Final status did not expose wrapper cleanup elevation state."
}
if ([bool]$finalStatus.sensorPressure.behaviorModifiers.raiseWrapperCleanupPriority -and [double]$finalStatus.sensorPressure.behaviorModifiers.wrapperCleanupPriority -lt 0.56) {
  throw "Final status marked wrapper cleanup as elevated without a matching wrapper cleanup priority."
}
if (([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.75 -or [int]$finalStatus.bodySignals.blockedWrapperRecurrence -ge 2) -and @($finalStatus.awarenessSummary.focusDrivers | Where-Object { [string]$_.label -in @("blocked_wrapper_recurrence","continuity_memory_lag","memory_pressure","memory_state_shadow_density") }).Count -lt 1) {
  throw "Awareness focus drivers did not surface a maintenance-critical pressure under high continuity or wrapper-recurring load."
}
if (@($finalStatus.awarenessSummary.blindSpots | Where-Object { [string]$_.sensorClass -eq "memory_state" -and (([int]$_.persistenceCount -ge 1) -or ([double]$_.blindSpotScore -ge 0.6)) }).Count -gt 0 -and (([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.55) -or @($finalStatus.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "continuity_memory_lag_high" }).Count -gt 0) -and @($finalStatus.awarenessSummary.focusDrivers | Where-Object { [string]$_.label -in @("continuity_memory_lag","memory_pressure") }).Count -lt 1) {
  throw "Persistent memory-state blind spot did not break into the surfaced awareness focus under continuity pressure."
}
if (@($finalStatus.awarenessSummary.blindSpots | Where-Object { ([int]$_.persistenceCount -ge 2) -or ([double]$_.blindSpotScore -ge 0.7) }).Count -gt 0 -and @($finalStatus.awarenessSummary.focusDrivers | Where-Object { @($finalStatus.awarenessSummary.blindSpots | ForEach-Object { [string]$_.sensorClass }) -contains [string]$_.sensorClass }).Count -lt 1) {
  throw "Persistent blind-spot pressure did not surface any matching sensor class in the bounded focus drivers."
}
if ($null -eq $finalStatus.maintenanceState.autoTriggered) {
  throw "Final status did not expose maintenance auto-trigger state."
}
if ($null -eq $finalStatus.maintenanceState.maintenanceDue) {
  throw "Final status did not expose maintenance due state."
}
if ($null -eq $finalStatus.maintenanceState.triggerReasons) {
  throw "Final status did not expose maintenance trigger reasons."
}
if (@($finalStatus.awarenessSummary.focusDrivers | Where-Object { [string]$_.label -eq "long_lived_blocker_window" }).Count -gt 0 -and @($finalStatus.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "long_lived_blocker_window_high" }).Count -lt 1) {
  throw "Final status did not surface prolonged blocker age in maintenance trigger reasons under the same repair-first floor."
}
if ($null -eq $finalStatus.maintenanceState.selectedAutoSafeClasses) {
  throw "Final status did not expose selected auto-safe maintenance classes."
}
if ($null -eq $finalStatus.maintenanceState.deferredAutoSafeClasses) {
  throw "Final status did not expose deferred auto-safe maintenance classes."
}
if ([string]$finalStatus.maintenanceState.bottleneckSignature -eq "") {
  throw "Final status did not expose maintenance bottleneck signature."
}
if ([string]$finalStatus.maintenanceState.selectedWhyNow -eq "") {
  throw "Final status did not expose maintenance selected-why-now narrative."
}
if ([string]$finalStatus.maintenanceState.unblockCondition -eq "") {
  throw "Final status did not expose maintenance unblock condition."
}
if ($null -eq $finalStatus.maintenanceState.deferredAutoSafeDetails) {
  throw "Final status did not expose maintenance deferred-detail list."
}
if (@($finalStatus.maintenanceState.deferredAutoSafeClasses).Count -gt 0 -and @($finalStatus.maintenanceState.deferredAutoSafeDetails).Count -lt 1) {
  throw "Final status did not expose maintenance deferred detail for deferred auto-safe classes."
}
if ([string]$finalStatus.maintenanceState.lastEvaluatedAt -eq "") {
  throw "Final status did not expose maintenance last-evaluated time."
}
if ([string]$finalStatus.maintenanceState.evaluationSource -eq "") {
  throw "Final status did not expose maintenance evaluation source."
}
if ([string]$finalStatus.maintenanceState.evaluationSource -eq "read") {
  if (@($finalStatus.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "blind_spot_set_changed" }).Count -gt 0) {
    throw "Final status still exposed blind_spot_set_changed during a read-only maintenance evaluation."
  }
  if (@($finalStatus.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "sensor_candidate_set_changed" }).Count -gt 0) {
    throw "Final status still exposed sensor_candidate_set_changed during a read-only maintenance evaluation."
  }
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.activeRoot.rootText)) {
  throw "Final status did not expose a bounded technical root."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.wrapperFocus.rootText)) {
  throw "Final status did not expose wrapper focus root text."
}
if ([string]$finalStatus.activeRoot.rootText -ne [string]$finalStatus.wrapperFocus.rootText) {
  throw "Final status activeRoot and wrapperFocus root texts diverged."
}
if ([string]$finalStatus.activeRoot.rootKind -eq "") {
  throw "Final status did not expose activeRoot.rootKind."
}
if ($null -eq $recoverResult.recoveryContextV2 -or -not $recoverResult.recoveryContextV2.awarenessSummary) {
  throw "Recover did not expose awareness summary inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.digestSummary) {
  throw "Recover did not expose digest summary inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.maintenanceState) {
  throw "Recover did not expose maintenance state inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.bottleneckSignature -eq "") {
  throw "Recover did not expose maintenance bottleneck signature inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.selectedWhyNow -eq "") {
  throw "Recover did not expose maintenance selected-why-now narrative inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.unblockCondition -eq "") {
  throw "Recover did not expose maintenance unblock condition inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.lastEvaluatedAt -eq "") {
  throw "Recover did not expose maintenance last-evaluated time inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.evaluationSource -eq "") {
  throw "Recover did not expose maintenance evaluation source inside recoveryContextV2."
}
if ([string]$recoverResult.recoveryContextV2.maintenanceState.evaluationSource -eq "read") {
  if (@($recoverResult.recoveryContextV2.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "blind_spot_set_changed" }).Count -gt 0) {
    throw "Recover still exposed blind_spot_set_changed during a read-only maintenance evaluation."
  }
  if (@($recoverResult.recoveryContextV2.maintenanceState.triggerReasons | Where-Object { [string]$_ -eq "sensor_candidate_set_changed" }).Count -gt 0) {
    throw "Recover still exposed sensor_candidate_set_changed during a read-only maintenance evaluation."
  }
}
if ($null -eq $recoverResult.recoveryContextV2.uncertaintyProfile) {
  throw "Recover did not expose uncertainty profile inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.capabilityGapFindings) {
  throw "Recover did not expose capability gap findings inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.continuityState) {
  throw "Recover did not expose continuity state inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.latestContinuityPacket) {
  throw "Recover did not expose latest continuity packet inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.continuityFreshness) {
  throw "Recover did not expose continuity freshness inside recoveryContextV2."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.recoveryContextV2.continuitySessionKey)) {
  throw "Recover did not expose continuity session key inside recoveryContextV2."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.recoveryContextV2.continuitySessionScope)) {
  throw "Recover did not expose continuity session scope inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.continuityRequiredFirst) {
  throw "Recover did not expose continuity required-first state inside recoveryContextV2."
}
if ($null -eq $recoverResult.recoveryContextV2.continuityFallbackUsed) {
  throw "Recover did not expose continuity fallback state inside recoveryContextV2."
}
if ([string]::IsNullOrWhiteSpace([string]$finalStatus.latestContinuityPacket.packetId)) {
  throw "Final status did not expose a latest continuity packet id."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverResult.latestContinuityPacket.packetId)) {
  throw "Recover did not expose a latest continuity packet id."
}
if ([string]$finalStatus.latestContinuityPacket.packetId -ne [string]$recoverResult.latestContinuityPacket.packetId) {
  throw "Status and recover disagreed on the latest continuity packet id."
}
if ([string]$finalStatus.continuitySessionScope -ne [string]$recoverResult.continuitySessionScope) {
  throw "Status and recover disagreed on continuity session scope."
}
if ([string]$finalStatus.latestContinuityPacket.packetId -ne [string]$recoverResult.recoveryContextV2.latestContinuityPacket.packetId) {
  throw "RecoveryContextV2 did not preserve the same latest continuity packet id."
}
if ([string]$finalStatus.continuitySessionScope -ne [string]$recoverResult.recoveryContextV2.continuitySessionScope) {
  throw "RecoveryContextV2 did not preserve the same continuity session scope."
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("status")
$secondStatus = $artifacts[-1].result
if ([string]$secondStatus.latestContinuityPacket.packetId -ne [string]$finalStatus.latestContinuityPacket.packetId) {
  throw "Pure read-only status changed the latest continuity packet id."
}
if ([string]$secondStatus.continuitySessionScope -ne [string]$finalStatus.continuitySessionScope) {
  throw "Pure read-only status changed the continuity session scope."
}
if ([string]$secondStatus.continuityFreshness.evaluatedAt -eq "") {
  throw "Second status did not expose continuity freshness evaluation time."
}
if (-not $finalStatus.evolutionProposals -or @($finalStatus.evolutionProposals | Where-Object { -not $_.boundedNextAction -or $null -eq $_.approvalRequired }).Count -gt 0) {
  throw "Evolution proposals are missing bounded next actions or approval flags."
}
if (@($finalStatus.evolutionProposals | Where-Object { [string]$_.whyNow -eq "" -or [string]$_.proposalNarrative -eq "" -or [string]$_.approvalBoundary -eq "" -or [string]$_.tradeoffNarrative -eq "" }).Count -gt 0) {
  throw "Evolution proposals are missing bounded explanation, tradeoff, or approval-boundary fields."
}
if (@($finalStatus.evolutionProposals | Where-Object { @($_.evidenceHighlights).Count -lt 1 -or [string]$_.approvalStopAt -eq "" }).Count -gt 0) {
  throw "Evolution proposals are missing evidence highlights or stop-at wording."
}
if (@($finalStatus.evolutionProposals | Where-Object { [string]$_.bottleneckSignature -eq "" -or [string]$_.unblockCondition -eq "" }).Count -gt 0) {
  throw "Evolution proposals are missing bottleneck-signature or unblock-condition wording."
}
if (@($finalStatus.evolutionProposals | Where-Object { [string]$_.selectionState -eq "" -or [string]$_.orderingNarrative -eq "" -or [string]$_.nextReviewTrigger -eq "" }).Count -gt 0) {
  throw "Evolution proposals are missing ordering-state fields."
}
if (@($finalStatus.evolutionProposals | Where-Object { [string]$_.selectionState -ne "primary" -and [string]$_.whyOthersWait -eq "" }).Count -gt 0) {
  throw "Deferred evolution proposals are missing why-others-wait explanations."
}
if (([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.75) -and @($finalStatus.maintenanceActions | Where-Object { [string]$_.class -eq "continuity_memory_refresh" }).Count -lt 1) {
  throw "Maintenance actions did not surface continuity-memory refresh under high continuity lag."
}
if (([int]$finalStatus.bodySignals.blockedWrapperRecurrence -ge 2) -and @($finalStatus.maintenanceActions | Where-Object { [string]$_.class -eq "wrapper_residue_collapse" }).Count -lt 1) {
  throw "Maintenance actions did not surface wrapper residue collapse under repeated blocked wrapper recurrence."
}
if (@($finalStatus.maintenanceActions | Where-Object { [string]$_.applyMode -eq "auto_safe" -and [string]$_.selectionState -eq "" }).Count -gt 0) {
  throw "Auto-safe maintenance actions are missing selectionState."
}
if (@($finalStatus.maintenanceActions | Where-Object { [string]$_.applyMode -eq "auto_safe" -and [string]$_.priorityReason -eq "" }).Count -gt 0) {
  throw "Auto-safe maintenance actions are missing priority reasons."
}
if ($finalStatus.maintenanceState.maintenanceDue -and @($finalStatus.maintenanceState.selectedAutoSafeClasses).Count -lt 1) {
  throw "Maintenance due state did not select any auto-safe maintenance classes."
}
if (([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.75) -and -not (@($finalStatus.maintenanceState.selectedAutoSafeClasses) -contains "continuity_memory_refresh")) {
  throw "High continuity-memory pressure did not prioritize continuity_memory_refresh."
}
if (([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.75) -and -not (@($finalStatus.maintenanceState.selectedAutoSafeClasses) -contains "awareness_recompression")) {
  throw "High continuity-memory pressure did not keep awareness_recompression selected."
}
if ([string]$finalStatus.maintenanceState.lastRunAt -ne "" -and @($finalStatus.maintenanceState.selectedAutoSafeClasses).Count -gt 0) {
  $selectedApplied = @(
    $finalStatus.maintenanceActions |
      Where-Object {
        [string]$_.applyMode -eq "auto_safe" -and
        (@($finalStatus.maintenanceState.selectedAutoSafeClasses) -contains [string]$_.class)
      }
  )
  if (@($selectedApplied).Count -lt 1) {
    throw "Selected auto-safe maintenance classes did not map to surfaced maintenance actions."
  }
  if (@($selectedApplied | Where-Object { -not $_.applied }).Count -gt 0) {
    throw "Selected auto-safe maintenance actions did not preserve applied=true from the most recent real turn."
  }
  if (@($selectedApplied | Where-Object { [string]$_.appliedState -notin @('applied_this_turn','applied_last_real_turn') }).Count -gt 0) {
    throw "Selected auto-safe maintenance actions did not expose an applied state tied to the most recent real turn."
  }
  if (@($selectedApplied | Where-Object { [string]$_.lastAppliedAt -ne [string]$finalStatus.maintenanceState.lastRunAt }).Count -gt 0) {
    throw "Selected auto-safe maintenance actions did not expose lastAppliedAt matching maintenanceState.lastRunAt."
  }
}
if (([string]$finalStatus.messageReadiness.state -eq "blocked") -and ([double]$finalStatus.sensorPressure.behaviorModifiers.continuityMemoryPressure -ge 0.75) -and ([double]$finalStatus.sensorPressure.behaviorModifiers.wrapperCleanupPriority -ge 0.9)) {
  $readinessRefresh = @($finalStatus.maintenanceActions | Where-Object { [string]$_.class -eq "message_readiness_refresh" }) | Select-Object -First 1
  if ($null -eq $readinessRefresh) {
    throw "Stable blocked readiness did not keep a message_readiness_refresh maintenance action visible."
  }
  if ([string]$readinessRefresh.selectionState -ne "deferred") {
    throw "Stable blocked readiness did not defer message_readiness_refresh behind stronger repair-first housekeeping."
  }
  if ([string]$readinessRefresh.priorityReason -notlike "*stable*") {
    throw "Deferred message_readiness_refresh did not explain that blocked readiness is already stable."
  }
}

$maintenanceLastRunAt = [string]$finalStatus.maintenanceState.lastRunAt
$maintenanceReadProbe = Invoke-ControlPlaneJson -CommandArgs @("status")
if ([string]$maintenanceReadProbe.result.maintenanceState.evaluationSource -ne "read") {
  throw "Status read path did not mark maintenance evaluation as read-sourced."
}
if ([string]$maintenanceReadProbe.result.maintenanceState.lastRunAt -ne $maintenanceLastRunAt) {
  throw "Status read path advanced maintenance lastRunAt without a real turn."
}
if ([string]$maintenanceReadProbe.result.maintenanceState.lastRunSource -eq "") {
  throw "Status read path did not preserve maintenance lastRunSource from the most recent real turn."
}
$readSelectedApplied = @(
  $maintenanceReadProbe.result.maintenanceActions |
    Where-Object {
      [string]$_.applyMode -eq "auto_safe" -and
      (@($maintenanceReadProbe.result.maintenanceState.selectedAutoSafeClasses) -contains [string]$_.class)
    }
)
if (@($maintenanceReadProbe.result.maintenanceState.selectedAutoSafeClasses).Count -gt 0 -and @($readSelectedApplied).Count -lt 1) {
  throw "Status read path did not surface the selected auto-safe maintenance actions."
}
if (@($readSelectedApplied | Where-Object { -not $_.applied }).Count -gt 0) {
  throw "Status read path did not preserve applied=true for selected auto-safe maintenance actions from the most recent real turn."
}
if (@($readSelectedApplied | Where-Object { [string]$_.appliedState -ne "applied_last_real_turn" }).Count -gt 0) {
  throw "Status read path did not mark selected auto-safe actions as applied_last_real_turn."
}
if (@($readSelectedApplied | Where-Object { [string]$_.lastAppliedAt -ne [string]$maintenanceReadProbe.result.maintenanceState.lastRunAt }).Count -gt 0) {
  throw "Status read path did not preserve lastAppliedAt on selected auto-safe maintenance actions."
}

$recoverReadProbe1 = Invoke-ControlPlaneJson -CommandArgs @("recover") -Payload @{ sessionKey = $SessionKey }
$recoverReadProbe2 = Invoke-ControlPlaneJson -CommandArgs @("recover") -Payload @{ sessionKey = $SessionKey }
if ([string]::IsNullOrWhiteSpace([string]$recoverReadProbe1.result.continuitySessionKey) -or [string]::IsNullOrWhiteSpace([string]$recoverReadProbe2.result.continuitySessionKey)) {
  throw "Recover read probe did not expose continuity session key."
}
if ([string]::IsNullOrWhiteSpace([string]$recoverReadProbe1.result.continuitySessionScope) -or [string]::IsNullOrWhiteSpace([string]$recoverReadProbe2.result.continuitySessionScope)) {
  throw "Recover read probe did not expose continuity session scope."
}
if ([string]$recoverReadProbe1.result.continuitySessionKey -ne [string]$recoverReadProbe2.result.continuitySessionKey) {
  throw "Recover read probe changed continuity session key across pure reads."
}
if ([string]$recoverReadProbe1.result.continuitySessionScope -ne [string]$recoverReadProbe2.result.continuitySessionScope) {
  throw "Recover read probe changed continuity session scope across pure reads."
}
if ([string](($recoverReadProbe1.result.latestContinuityPacket).packetId) -ne [string](($recoverReadProbe2.result.latestContinuityPacket).packetId)) {
  throw "Recover read probe changed visible continuity packet across pure reads."
}
if ([string](($recoverReadProbe1.result.latestContinuityPacket).createdAt) -ne [string](($recoverReadProbe2.result.latestContinuityPacket).createdAt)) {
  throw "Recover read probe changed visible continuity packet timestamp across pure reads."
}

$messageDryRun = python $notifyHelper --workspace $Workspace --message-id ([string](@($deliveryResult.deliveries)[0].messageId)) --dry-run
if ($LASTEXITCODE -ne 0) {
  throw "Notify helper dry-run failed for deterministic operator message delivery."
}
$messageDryRunResult = $messageDryRun | ConvertFrom-Json
if ([string]$messageDryRunResult.status -ne "PASS") {
  throw "Notify helper dry-run did not return PASS."
}

Clear-SessionArtifacts -TargetSessionKey $SessionKey

$postCleanupStatus = Invoke-ControlPlaneJson -CommandArgs @("status")
if (@($postCleanupStatus.result.pendingMainReviews | Where-Object { [string]$_.sessionKey -eq $SessionKey }).Count -gt 0) {
  throw "Fast regression left pending main reviews behind."
}
if (@($postCleanupStatus.result.operatorMessages.recent | Where-Object { [string]$_.sessionKey -eq $SessionKey -and [string]$_.status -eq "pending" }).Count -gt 0) {
  throw "Fast regression left pending operator messages behind."
}

$summary = [ordered]@{
  sessionKey = $SessionKey
  commands = @(
    $artifacts | ForEach-Object {
      $result = $_.result
      $turnState = if ($result.PSObject.Properties.Name -contains "turnState") { $result.turnState } else { $null }
      [ordered]@{
        command = $_.command
        status = $result.status
        reason = $result.reason
        authorityClass = if ($result.PSObject.Properties.Name -contains "authorityClass") { $result.authorityClass } elseif ($turnState -and $turnState.PSObject.Properties.Name -contains "authorityClass") { $turnState.authorityClass } else { "" }
        verificationState = if ($result.PSObject.Properties.Name -contains "verificationState") { $result.verificationState } elseif ($turnState -and $turnState.PSObject.Properties.Name -contains "verificationState") { $turnState.verificationState } else { "" }
        nextAction = if ($result.PSObject.Properties.Name -contains "nextAction") { $result.nextAction } elseif ($turnState -and $turnState.PSObject.Properties.Name -contains "nextAction") { $turnState.nextAction } else { "" }
      }
    }
  )
}

$summary | ConvertTo-Json -Depth 8
