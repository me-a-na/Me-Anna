# Finalization Notes - Sovereign Turn Understander
Date: 2026-04-16

This note records the last design corrections applied after the second critique pass.

## 1. Frame binding is now split on the right axis
Changed:
- replaced chosenFrameScope with:
  - chosenFrameOriginScope
  - chosenFrameKind
- preserved chosenFrameId and chosenItemOrdinal

Why:
- frame origin / precedence is not the same thing as frame structure
- the design now represents both axes explicitly instead of overloading one field

## 2. answerSeed now carries exact frame/item obedience
Changed:
- answerSeed now requires:
  - requiredFrameId
  - requiredFrameOriginScope
  - requiredFrameKind
  - requiredItemOrdinal
  - mustPreserveFrameBinding
- spec and exec plan now require validator-approved explicitShiftRule when answer shaping intentionally rebinds away from the chosen frame

Why:
- the exact point-3 / third-point failure family is an answer-obedience bug, not only a broad semantic-scope bug

## 3. Duplicate semantic contract types were collapsed
Changed:
- removed TurnUnderstandingShadowContract as a separate semantic object type
- kept one canonical TurnUnderstandingContract shape
- kept TurnUnderstandingRolloutMeta as the companion rollout object

Why:
- shadow vs authoritative is rollout posture, not different semantic truth
- this removes a likely duplicate-truth surface before implementation

## 4. assistantAnswerFrames[] remains the only recent-answer-frame system
Changed:
- context pack and exec plan keep assistantAnswerFrames[] as the canonical recent-answer-frame input
- frame origin/kind annotations are deterministic wrappers around that existing surface, not a new answer-frame system

Why:
- the tranche should reuse the real landed carrier instead of inventing a second frame universe

## 5. Readiness verdict
Result:
- rollout posture stays correct: shadow -> authoritative -> optional fail_closed
- reducer/validator evidence authority stays intact
- exact frame/item obedience is now explicit end to end
- one semantic contract shape plus rollout metadata is now explicit

Blunt verdict:
- direction: correct
- quality: implementation-ready
