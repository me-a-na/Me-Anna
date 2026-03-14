# Dual-Lane Merge and Cutover Runbook

This is the current merge/cutover safety contract for upgraded ME-ANNA (fastlane) and ADAMU (control).

## Operating Model

- Fastlane (`me-anna`) is the acceleration and convergence lane.
- Control (`jarvis`) remains conservative rollback anchor.
- Lanes are code-compatible but runtime-isolated.
- Clone-while-running is valid only with strict lane isolation.

## Absolute Isolation Rules

Never merge these across lanes:

- `brain/_state/**`
- `brain/_backups/**`
- `*.db`
- `*.jsonl`
- `*.log`
- `*_latest.json`
- `tmp*`
- `tmp-bin/**`
- `vendor/**`
- machine-local config outside repo roots

## Allowed Merge Surface

Default allowed slices:

- `.openclaw/extensions/brain-autorecall/index.ts`
- `.openclaw/extensions/brain-autorecall/openclaw.plugin.json`
- `brain/nodes/openclaw/brain-autorecall.md`
- `brain/tools/*.py`
- `brain/tools/*.ps1`
- runbook markdown updates

Everything else requires explicit review.

## Backup Order (Mandatory)

Before any control-lane modification:

1. Snapshot current control runtime evidence.
2. Create full control workspace backup.
3. Only then apply merge/cutover action.

## Abnormal Stop Definition (Strict)

Treat as abnormal and block declaration if any are true in the target lane window:

- runtime probe status `state != completed`
- any runtime probe non-zero exit count > 0
- any runtime probe timeout count > 0
- any fallback reason other than explicit forced drill during sovereignty validation
- any continuity gate breach (`overlap`, `drift`, `missing-critical`, coverage gap)

## Validation Pack (Strict)

For target lane declaration, all must PASS:

- integrity/WAL check
- continuity validation status
- policy/contract eval suite
- promotion-readiness aggregate
- sovereignty forced-fallback and clean recovery check

Any FAIL blocks declaration.

## Merge Path A - Code-Only Merge

1. Freeze manual traffic on control lane.
2. Verify latest backups exist.
3. Merge only allowed code/doc surfaces.
4. Run strict validation pack on control lane.
5. Continue staged rollout only if all PASS.

## Merge Path B - No-Merge Cutover

Use when fastlane is fully green and selected as production baseline:

1. Freeze control lane as rollback anchor.
2. Take fresh backups of both lane roots.
3. Shift active service/workspace to fastlane root.
4. Start gateway and run smoke checks.
5. Run short post-cutover confirmation check.

## Declaration Artifact Requirements

Declaration must include:

- git commit hash of declared baseline
- DB schema/version snapshot
- config knobs snapshot
- gate outputs and timestamps
- rollback target reference

## Rollback

- On validation failure, stop and revert to last known green backup.
- Never attempt partial runtime state merges.
- Re-run strict validation after rollback stabilization.
