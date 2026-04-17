# ME-ANNA CTL Judge Flow

## Organism Map

```mermaid
flowchart TB
    U["Operator / User"]
    TG["Telegram / Web / other ingress"]
    GW["Gateway / SDK / session shell<br/>Transport only, not self"]

    CTL["CTL / ME-ANNA Controller<br/>General Judge<br/>Ruminates, merges, commits final turn truth"]

    subgraph J["CTL-Owned Semantic Judges"]
        RJ["Recall Intent Judge"]
        DJ["Direct-Turn Semantic Judge"]
        SJ["Self-Routing / Carry Judge"]
        PJ["Proposal / Target Judge"]
        CQ["Reply-Choice Judge"]
        BJ["Bound-Term Container Judge"]
        OJ["Operator Reciprocity Judge"]
    end

    subgraph O["Internal Organs (same self, not speakers)"]
        BV["Backvoice<br/>Reflective / advisory only"]
        D["Dream / Curiosity / Idle"]
        E["11D<br/>Learning / noticing / proposal organ"]
        A["Architect / review organs"]
        T["Temporal / runtime evidence<br/>Substrate, not self"]
    end

    FAC["Final Answer-Obedience Contract"]
    MAIN["Main<br/>Only foreground speaker / executor"]
    AUD["Final Obedience Verifier<br/>Checks visible answer against CTL contract"]

    U --> TG --> GW --> CTL

    CTL -->|delegate bounded semantic question| RJ
    CTL -->|delegate bounded semantic question| DJ
    CTL -->|delegate bounded semantic question| SJ
    CTL -->|delegate bounded semantic question| PJ
    CTL -->|delegate bounded semantic question| CQ
    CTL -->|delegate bounded semantic question| BJ
    CTL -->|delegate bounded semantic question| OJ

    RJ -->|bounded verdict| CTL
    DJ -->|bounded verdict| CTL
    SJ -->|bounded verdict| CTL
    PJ -->|bounded verdict| CTL
    CQ -->|bounded verdict| CTL
    BJ -->|bounded verdict| CTL
    OJ -->|bounded verdict| CTL

    BV -->|advice only| CTL
    D -->|notices / deltas| CTL
    E -->|findings / proposals| CTL
    A -->|review / critique| CTL
    T -->|runtime evidence| CTL

    CTL -->|committed turn truth| FAC
    FAC -->|answer obligation| MAIN
    MAIN -->|visible reply only| GW --> TG --> U

    MAIN -->|produced visible answer| AUD
    FAC --> AUD
    AUD -->|drift / proof signal| CTL
    AUD -->|learning opportunity| E
```

## Turn Flow

```mermaid
sequenceDiagram
    participant User
    participant Telegram as Telegram / ingress
    participant GW as Gateway / SDK
    participant CTL as CTL (general judge)
    participant RJ as Recall Intent Judge
    participant DJ as Direct-Turn Judge
    participant OJ as Other bounded judges
    participant BV as Backvoice / organs
    participant Main as Main
    participant AUD as Final Verifier

    User->>Telegram: prompt
    Telegram->>GW: inbound message
    GW->>CTL: raw turn

    CTL->>RJ: what kind of recall/current-truth question is this?
    RJ-->>CTL: recall verdict

    CTL->>DJ: what is this turn about?
    DJ-->>CTL: semantic class

    CTL->>OJ: proposal / reply-choice / carry / reciprocity / bound-term if needed
    OJ-->>CTL: bounded verdicts

    BV-->>CTL: advisory evidence / organ evidence if needed

    CTL->>CTL: merge verdicts
    CTL->>CTL: commit final truth
    CTL->>CTL: build final answer-obedience contract

    CTL->>Main: committed truth + answer contract
    Main->>GW: visible reply
    GW->>Telegram: send
    Telegram->>User: answer

    Main->>AUD: produced answer
    CTL->>AUD: committed contract
    AUD-->>CTL: obeyed / drifted
    AUD-->>E: learning opportunity
```

## Reading Rule

- CTL is the sovereign general judge.
- The judges are CTL-owned bounded workers, not speakers.
- Main is the only foreground speaker/executor.
- Backvoice, Dream, 11D, Architect, Temporal feed CTL but do not overrule it.
- Gateway / SDK / Telegram are transport, not self.
