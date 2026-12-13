# Entity relationship diagram

GitHub renders this mermaid block. `docs/erd.png` is the same diagram if you
need an image.

```mermaid
erDiagram
    clients ||--o{ campaigns : "runs"
    clients ||--o{ agents : "owns"
    clients ||--o{ booking_resources : "has"
    clients ||--o{ cost_rates : "billed at"
    clients ||--o{ callers : "sees"
    clients ||--o{ calls : "receives"
    agents ||--o{ agent_versions : "released as"
    agent_versions ||--o{ calls : "handled"
    campaigns ||--o{ calls : "sources"
    callers ||--o{ calls : "places"
    calls ||--o{ transfers : "warm transfers"
    calls ||--|| transcripts : "transcribed as"
    calls ||--o| call_outcomes : "ends in"
    calls ||--o| bookings : "books"
    calls ||--o{ call_costs : "costs"
    transcripts ||--o{ turns : "contains"
    intents ||--o{ turns : "labelled"
    intents ||--o{ call_outcomes : "primary intent"
    booking_resources ||--o{ bookings : "reserved"

    clients {
        bigint client_id PK
        text slug UK
        text name
        text industry
        char country_code
        date contract_start
        numeric monthly_retainer_usd
    }
    agents {
        bigint agent_id PK
        bigint client_id FK
        text name
        text direction
        text phone_e164
    }
    agent_versions {
        bigint agent_version_id PK
        bigint agent_id FK
        text version_label
        text llm_model
        char prompt_sha256
        timestamptz released_at
    }
    campaigns {
        bigint campaign_id PK
        bigint client_id FK
        text name
        text channel
        text objective
        date started_on
    }
    callers {
        bigint caller_id PK
        bigint client_id FK
        char phone_hash
        char country_code
        timestamptz first_seen_at
    }
    calls {
        bigint call_id PK
        bigint client_id FK
        bigint agent_version_id FK
        bigint campaign_id FK
        bigint caller_id FK
        text direction
        timestamptz started_at
        int duration_seconds
        text status
        numeric total_cost_usd
    }
    transcripts {
        bigint transcript_id PK
        bigint call_id FK
        text stt_provider
        int word_count
        numeric avg_confidence
    }
    turns {
        bigint turn_id PK
        bigint transcript_id FK
        int turn_index
        text speaker
        int started_ms
        text body
        bigint intent_id FK
        numeric sentiment
    }
    intents {
        bigint intent_id PK
        text name UK
        text category
    }
    call_outcomes {
        bigint call_id PK
        bigint primary_intent_id FK
        text outcome
        boolean resolved
        smallint csat_score
    }
    booking_resources {
        bigint resource_id PK
        bigint client_id FK
        text name
        text kind
    }
    bookings {
        bigint booking_id PK
        bigint call_id FK
        bigint resource_id FK
        timestamptz slot_start
        timestamptz slot_end
        text status
        numeric value_usd
    }
    transfers {
        bigint transfer_id PK
        bigint call_id FK
        text department
        timestamptz requested_at
        timestamptz answered_at
    }
    cost_rates {
        bigint rate_id PK
        bigint client_id FK
        text component
        numeric usd_per_minute
        date effective_from
        date effective_to
    }
    call_costs {
        bigint call_cost_id PK
        bigint call_id FK
        text component
        numeric minutes
        numeric amount_usd
    }
```
