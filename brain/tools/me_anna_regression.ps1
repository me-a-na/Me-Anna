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
  $resultText = $json | python $controller @CommandArgs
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
conn = sqlite3.connect(db_path)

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

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-start") -Payload @{
  sessionKey = $SessionKey
  agentId = "main"
  prompt = "maintenance inspect runtime posture and current commitments"
}
$safeReadTurn = $artifacts[-1].result
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-end") -Payload @{
  turnId = $safeReadTurn.turnId
  sessionKey = $SessionKey
  success = $true
  prompt = "maintenance inspect runtime posture and current commitments"
  assistantText = "Fast regression completed a read-only inspection."
  toolNames = @("read")
  dispatches = $safeReadTurn.dispatches
}

$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-start") -Payload @{
  sessionKey = $SessionKey
  agentId = "main"
  prompt = "recover the gateway after interruption and inspect guardian restart posture"
}
$guardianTurn = $artifacts[-1].result
if (-not ($guardianTurn.dispatches | Where-Object { $_.kind -eq "guardian" })) {
  throw "Guardian dispatch was not recorded for recovery/gateway turn."
}
$artifacts += Invoke-ControlPlaneJson -CommandArgs @("turn-end") -Payload @{
  turnId = $guardianTurn.turnId
  sessionKey = $SessionKey
  success = $true
  prompt = "recover the gateway after interruption and inspect guardian restart posture"
  assistantText = "Fast regression completed a guardian recovery inspection."
  toolNames = @("read")
  dispatches = $guardianTurn.dispatches
}

Invoke-InlinePython @"
import json
import sqlite3
from datetime import datetime, timezone

db_path = r"$dbPath"
conn = sqlite3.connect(db_path)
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
conn = sqlite3.connect(db_path)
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
conn = sqlite3.connect(db_path)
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
conn = sqlite3.connect(db_path)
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
if (-not $finalStatus.bodyBudget.exhaustedPools) {
  throw "Final status did not expose exhausted body pools."
}
if (-not $finalStatus.bodyBudget.reusedFreshEvidence) {
  throw "Final status did not expose reused fresh evidence."
}
if (-not $finalStatus.idleDeliberation) {
  throw "Final status did not report idle deliberation state."
}
if (@($finalStatus.recentMainReviews).Count -lt 1) {
  throw "Final status did not report recent main reviews."
}
if (($finalStatus.operatorMessages.pendingCount + $finalStatus.operatorMessages.sentCount + $finalStatus.operatorMessages.bypassedCount) -lt 1) {
  throw "Final status did not report operator message activity."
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
      [ordered]@{
        command = $_.command
        status = $_.result.status
        reason = $_.result.reason
        authorityClass = $_.result.authorityClass
        verificationState = $_.result.verificationState
        nextAction = $_.result.nextAction
      }
    }
  )
}

$summary | ConvertTo-Json -Depth 8
