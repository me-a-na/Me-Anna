# Separate Live Gate Pressure From Residual Noise

The highest-value missing question is whether the current blocker is a live runtime/compute constraint or residual bookkeeping from earlier rate-limit and soak signals. That split determines whether the next safe probe should target throughput, provider visibility, or ledger cleanup. This reflection is derived from current controller state artifacts because direct `me_anna_ctl.py curiosity-cycle` execution was policy-blocked in this session.

## Questions
- Which exact artifact from the latest `gate_snapshot` run proves the non-forced JSON fallback is still a live structural breach rather than residue?
- Is the dominant constraint provider visibility, gateway/background-pool saturation, or another bounded compute bottleneck?
- What evidence would cleanly separate live gate triage from cognitive ledger cleanup so operator-facing messaging can remain blocked for the right reason?

## Insights
- Continuity state already classifies the blocker as `live_structural_gate_breach` with high confidence, but it also preserves stale soak and rate-limit residue as secondary signals; that residue can still distort planning if it is not explicitly isolated.
- Self-topology still points to a throughput-first evolution need while the frontier model provider is marked unavailable, so provider visibility and compute saturation should be treated as separate hypotheses until one evidence slice unifies them.
