#!/usr/bin/env python3
"""Generate the seed dataset for the voice call analytics project.

Deterministic: the same SEED always produces the same CSVs, so the files in
seed/ are committed and anyone who clones the repo loads identical numbers.

    python3 scripts/generate_seed.py

Two stories are baked in on purpose, so the analytical queries have something
real to find:

  1. BrightSmile Dental shipped agent v3 on 2026-10-15. Booking rate roughly
     halved until v4 replaced it on 2026-11-18.
  2. Solaris Solar's outbound dialler got worse through November: more calls
     abandoned before a human answered, so cost per booking rose even though
     the 2026-10-01 LLM price cut made every minute cheaper.
"""
from __future__ import annotations

import csv
import hashlib
import os
import random
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

SEED = 20261213
START = date(2026, 8, 1)
END = date(2026, 11, 30)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seed")

rng = random.Random(SEED)

INTENTS = [
    (1, "book_appointment", "booking"),
    (2, "reschedule_appointment", "booking"),
    (3, "cancel_appointment", "booking"),
    (4, "pricing_question", "sales"),
    (5, "service_available", "sales"),
    (6, "insurance_coverage", "billing"),
    (7, "billing_dispute", "billing"),
    (8, "emergency", "support"),
    (9, "speak_to_human", "support"),
    (10, "hours_and_location", "support"),
]

# --------------------------------------------------------------------------
# Client book of business. `booking` is the base probability that a completed
# call ends in a booked appointment, before version and campaign effects.
# --------------------------------------------------------------------------
CLIENTS = [
    {
        "id": 1, "slug": "brightsmile-dental", "name": "BrightSmile Dental Group",
        "industry": "dental", "country": "US", "tz": "America/New_York",
        "contract_start": "2026-05-01", "retainer": "2500.00",
        "per_weekday": 21, "booking": 0.34, "inbound_share": 0.80, "ticket": 240,
        "saturday": 0.5,
        "resources": [("Dr. Alice Moreau", "practitioner"), ("Dr. Peter Lang", "practitioner"),
                      ("Hygiene Room 1", "room"), ("Hygiene Room 2", "room")],
        "departments": ["Front desk overflow"],
        "agents": [
            {"id": 1, "name": "Front Desk", "direction": "inbound", "phone": "+14155550111",
             "versions": [("v1", "2026-05-02T09:00", "2026-07-04T09:00", 1.00),
                          ("v2", "2026-07-05T09:00", "2026-10-14T09:00", 1.08),
                          ("v3", "2026-10-15T09:00", "2026-11-17T09:00", 0.55),
                          ("v4", "2026-11-18T09:00", None, 1.02)]},
            {"id": 2, "name": "Recall Dialler", "direction": "outbound", "phone": "+14155550112",
             "versions": [("v1", "2026-05-10T09:00", None, 0.85)]},
        ],
        "campaigns": [
            {"id": 1, "name": "Inbound main line", "channel": "inbound", "objective": "book_appointment",
             "started_on": "2026-05-01", "ended_on": None, "cap": None},
            {"id": 2, "name": "Six-month recall", "channel": "outbound", "objective": "book_appointment",
             "started_on": "2026-06-01", "ended_on": None, "cap": 90},
        ],
    },
    {
        "id": 2, "slug": "northwind-hvac", "name": "Northwind Home Services",
        "industry": "home_services", "country": "US", "tz": "America/Chicago",
        "contract_start": "2026-06-01", "retainer": "1800.00",
        "per_weekday": 16, "booking": 0.28, "inbound_share": 0.65, "ticket": 420,
        "saturday": 0.7,
        "resources": [("Truck 1 - Dev", "technician"), ("Truck 2 - Marco", "technician"),
                      ("Truck 3 - Sam", "technician")],
        "departments": ["Dispatch"],
        "agents": [
            {"id": 3, "name": "Service Line", "direction": "inbound", "phone": "+13125550121",
             "versions": [("v1", "2026-06-02T09:00", "2026-08-31T09:00", 1.00),
                          ("v2", "2026-09-01T09:00", None, 1.05)]},
            {"id": 4, "name": "Tune-up Outreach", "direction": "outbound", "phone": "+13125550122",
             "versions": [("v1", "2026-06-15T09:00", None, 0.75)]},
        ],
        "campaigns": [
            {"id": 3, "name": "Inbound main line", "channel": "inbound", "objective": "book_appointment",
             "started_on": "2026-06-01", "ended_on": None, "cap": None},
            {"id": 4, "name": "Autumn tune-up", "channel": "outbound", "objective": "book_appointment",
             "started_on": "2026-09-15", "ended_on": "2026-11-15", "cap": 70},
        ],
    },
    {
        "id": 3, "slug": "luxe-aesthetics", "name": "Luxe Aesthetics Clinic",
        "industry": "med_spa", "country": "US", "tz": "America/Los_Angeles",
        "contract_start": "2026-04-15", "retainer": "3200.00",
        "per_weekday": 14, "booking": 0.31, "inbound_share": 0.55, "ticket": 380,
        "saturday": 0.4,
        "resources": [("Nadia - injector", "practitioner"), ("Room A", "room"), ("Room B", "room")],
        "departments": ["Patient coordinator"],
        "agents": [
            {"id": 5, "name": "Concierge", "direction": "inbound", "phone": "+13105550131",
             "versions": [("v1", "2026-04-20T09:00", "2026-08-14T09:00", 1.00),
                          ("v2", "2026-08-15T09:00", None, 1.12)]},
            {"id": 6, "name": "Reactivation", "direction": "outbound", "phone": "+13105550132",
             "versions": [("v1", "2026-07-01T09:00", None, 0.70)]},
        ],
        "campaigns": [
            {"id": 5, "name": "Inbound main line", "channel": "inbound", "objective": "book_appointment",
             "started_on": "2026-04-15", "ended_on": None, "cap": None},
            {"id": 6, "name": "Lapsed client reactivation", "channel": "outbound", "objective": "book_appointment",
             "started_on": "2026-07-01", "ended_on": None, "cap": 60},
        ],
    },
    {
        "id": 4, "slug": "harbor-legal", "name": "Harbor Legal Intake",
        "industry": "legal", "country": "US", "tz": "America/New_York",
        "contract_start": "2026-03-01", "retainer": "4000.00",
        "per_weekday": 18, "booking": 0.22, "inbound_share": 0.90, "ticket": 150,
        "saturday": 0.0,
        "resources": [("Intake desk 1", "practitioner"), ("Intake desk 2", "practitioner")],
        "departments": ["Intake paralegal", "Spanish line"],
        "agents": [
            {"id": 7, "name": "Intake Screener", "direction": "inbound", "phone": "+12125550141",
             "versions": [("v1", "2026-03-05T09:00", "2026-09-10T09:00", 1.00),
                          ("v2", "2026-09-11T09:00", None, 1.03)]},
        ],
        "campaigns": [
            {"id": 7, "name": "Inbound main line", "channel": "inbound", "objective": "support_triage",
             "started_on": "2026-03-01", "ended_on": None, "cap": None},
        ],
    },
    {
        "id": 5, "slug": "solaris-solar", "name": "Solaris Solar",
        "industry": "solar", "country": "US", "tz": "America/Phoenix",
        "contract_start": "2026-07-01", "retainer": "2200.00",
        "per_weekday": 26, "booking": 0.13, "inbound_share": 0.10, "ticket": 1200,
        "saturday": 0.0,
        "resources": [("Closer - Priya", "closer"), ("Closer - Tom", "closer")],
        "departments": ["Closer queue"],
        "agents": [
            {"id": 8, "name": "Lead Qualifier", "direction": "outbound", "phone": "+16025550151",
             "versions": [("v1", "2026-07-03T09:00", "2026-09-09T09:00", 1.00),
                          ("v2", "2026-09-10T09:00", "2026-11-04T09:00", 1.05),
                          ("v3", "2026-11-05T09:00", None, 0.80)]},
        ],
        "campaigns": [
            {"id": 8, "name": "Web lead follow-up", "channel": "outbound", "objective": "qualify_lead",
             "started_on": "2026-07-01", "ended_on": None, "cap": 220},
        ],
    },
    {
        "id": 6, "slug": "peakfit-gyms", "name": "PeakFit Gyms",
        "industry": "fitness", "country": "GB", "tz": "Europe/London",
        "contract_start": "2026-06-15", "retainer": "1500.00",
        "per_weekday": 12, "booking": 0.26, "inbound_share": 0.70, "ticket": 65,
        "saturday": 0.6,
        "resources": [("Studio 1", "room"), ("Studio 2", "room")],
        "departments": ["Member services"],
        "agents": [
            {"id": 9, "name": "Membership Line", "direction": "inbound", "phone": "+4420712550161",
             "versions": [("v1", "2026-06-18T09:00", "2026-10-05T09:00", 1.00),
                          ("v2", "2026-10-06T09:00", None, 1.06)]},
        ],
        "campaigns": [
            {"id": 9, "name": "Inbound main line", "channel": "inbound", "objective": "book_appointment",
             "started_on": "2026-06-15", "ended_on": None, "cap": None},
            {"id": 10, "name": "Trial follow-up", "channel": "outbound", "objective": "book_appointment",
             "started_on": "2026-08-01", "ended_on": None, "cap": 45},
        ],
    },
]

# What callers ring about. Chosen first, independently of the outcome, so the
# intent -> outcome funnel in query 08 is a real measurement and not a
# restatement of how the data was generated.
INTENT_MIX = {
    "book_appointment": 0.30,
    "reschedule_appointment": 0.08,
    "cancel_appointment": 0.05,
    "pricing_question": 0.15,
    "service_available": 0.10,
    "insurance_coverage": 0.06,
    "billing_dispute": 0.04,
    "emergency": 0.05,
    "speak_to_human": 0.12,
    "hours_and_location": 0.05,
}

# Given the intent, what happens. A caller who rings to book usually books; a
# caller asking a price question usually does not. Agent-version and campaign
# effects scale the "booked" weight and push the difference into "resolved".
OUTCOME_BY_INTENT = {
    "book_appointment":       {"booked": 0.72, "resolved": 0.16, "not_interested": 0.07, "callback_requested": 0.05},
    "reschedule_appointment": {"booked": 0.60, "resolved": 0.30, "transferred": 0.10},
    "cancel_appointment":     {"resolved": 0.85, "transferred": 0.15},
    "pricing_question":       {"booked": 0.20, "resolved": 0.45, "not_interested": 0.30, "callback_requested": 0.05},
    "service_available":      {"booked": 0.35, "resolved": 0.45, "transferred": 0.10, "not_interested": 0.10},
    "insurance_coverage":     {"resolved": 0.60, "transferred": 0.25, "not_interested": 0.15},
    "billing_dispute":        {"resolved": 0.35, "transferred": 0.55, "not_interested": 0.10},
    "emergency":              {"transferred": 0.85, "resolved": 0.15},
    "speak_to_human":         {"transferred": 0.75, "resolved": 0.20, "not_interested": 0.05},
    "hours_and_location":     {"resolved": 0.90, "booked": 0.10},
}

AGENT_OPENERS = [
    "Thanks for calling {client}, this is Ava. How can I help today?",
    "Hi, you've reached {client}, Ava speaking. What can I do for you?",
    "{client}, good morning. This is Ava, how can I help?",
]
CALLER_LINES = {
    "book_appointment": ["I'd like to book an appointment for next week.",
                         "Can I get in sometime Thursday afternoon?",
                         "I need to come in, what's your earliest opening?"],
    "reschedule_appointment": ["I need to move my appointment to Friday if that's possible.",
                               "Something came up, can we push my booking to next week?"],
    "cancel_appointment": ["I need to cancel my appointment on Tuesday.",
                           "Please cancel my booking, I'm not going to make it."],
    "pricing_question": ["How much does the first visit cost?",
                         "What's your price for a standard appointment?"],
    "service_available": ["Do you handle emergency callouts on weekends?",
                          "Is the full service available this month?"],
    "insurance_coverage": ["Do you take my insurance plan?",
                           "Is the treatment covered under my policy?"],
    "billing_dispute": ["I was charged twice and I want a refund on the second payment.",
                        "I'd like a refund for the last invoice, and I'm thinking of cancelling."],
    "emergency": ["This is urgent, I need someone today.", "It's an emergency, can you help right now?"],
    "speak_to_human": ["Can I speak to a real person please?",
                       "I'd rather talk to someone at the front desk."],
    "hours_and_location": ["What time do you close on Saturdays?",
                           "Where exactly are you located?"],
}
AGENT_LINES = {
    "book_appointment": ["I have Thursday at 2:15pm or Friday at 10:30am. Which suits you?",
                         "I can get you in on Monday morning, would that work?"],
    "reschedule_appointment": ["No problem, I can move you to Friday at 11am.",
                               "Let me shift that booking for you now."],
    "cancel_appointment": ["I can cancel that for you. Would you like to rebook later in the month?"],
    "pricing_question": ["The first visit is a fixed fee, and I can email the full price list."],
    "service_available": ["Yes, we cover that, and I can get a slot this week."],
    "insurance_coverage": ["We do take that plan. I'll need your member number to confirm."],
    "billing_dispute": ["I'm sorry about the double charge. I can raise the refund today."],
    "emergency": ["I'm flagging this as urgent and putting you through to the on-call team."],
    "speak_to_human": ["Of course, I'll put you through to the team now."],
    "hours_and_location": ["We're open nine to six weekdays, and I can text you the address."],
}
CALLER_CLOSERS = {
    "booked": ["Great, thanks, see you then.", "Perfect, that works for me."],
    "resolved": ["Thanks, that answers it.", "Good, thank you."],
    "transferred": ["Okay, I'll hold.", "Thanks, please put me through."],
    "not_interested": ["No thanks, not right now.", "I'll think about it, bye."],
    "callback_requested": ["Call me back this afternoon please.", "I'll call back later, thanks."],
    "no_answer": ["Hello? Hello?"],
}


def local_dt(day: date, hour: int, minute: int, tz: str) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ZoneInfo(tz))


def pick(weighted):
    total = sum(w for _, w in weighted)
    x = rng.random() * total
    for value, w in weighted:
        x -= w
        if x <= 0:
            return value
    return weighted[-1][0]


def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name:<26} {len(rows):>6} rows")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)

    clients, campaigns, agents, versions = [], [], [], []
    resources, rates = [], []
    rate_rows_by_client = {}
    for c in CLIENTS:
        clients.append([c["id"], c["slug"], c["name"], c["industry"], c["country"], c["tz"],
                        c["contract_start"], None, c["retainer"]])
        for cp in c["campaigns"]:
            campaigns.append([cp["id"], c["id"], cp["name"], cp["channel"], cp["objective"],
                              cp["started_on"], cp["ended_on"], cp["cap"]])
        for a in c["agents"]:
            agents.append([a["id"], c["id"], a["name"], a["direction"], "en-US", a["phone"]])
            for label, released, retired, effect in a["versions"]:
                vid = len(versions) + 1
                digest = hashlib.sha256(f"{a['id']}:{label}".encode()).hexdigest()
                model = {0: ("openai", "gpt-4o-mini"), 1: ("openai", "gpt-4.1-mini"),
                         2: ("anthropic", "claude-haiku-4"), 3: ("openai", "gpt-4o")}[vid % 4]
                versions.append([vid, a["id"], label, model[0], model[1], digest, released, retired])
                a.setdefault("version_effects", {})[vid] = effect
        rid = len(resources) + 1
        for name, kind in c["resources"]:
            resources.append([rid, c["id"], name, kind])
            rid += 1

        base = {"telephony": 0.0110, "stt": 0.0043,
                "llm": round(rng.uniform(0.0060, 0.0130), 5),
                "tts": round(rng.uniform(0.0150, 0.0290), 5),
                "platform": round(rng.uniform(0.0250, 0.0450), 5)}
        cut = {"telephony": 1.0, "stt": 0.85, "llm": 0.80, "tts": 1.0, "platform": 1.0}
        for component, rate in base.items():
            rates.append([len(rates) + 1, c["id"], component, f"{rate:.5f}", "2026-08-01", "2026-10-01"])
            rates.append([len(rates) + 1, c["id"], component, f"{rate * cut[component]:.5f}",
                          "2026-10-01", None])
        rate_rows_by_client[c["id"]] = {
            ("2026-08-01", "2026-10-01"): base,
            ("2026-10-01", None): {k: round(v * cut[k], 5) for k, v in base.items()},
        }

    # ------------------------------------------------------------------ calls
    calls, callers, transcripts, turns, outcomes = [], [], [], [], []
    bookings, transfers, call_costs = [], [], []
    caller_ids_by_client = {}
    caller_first_seen = {}
    caller_counter = 0
    occupied = {}          # resource_id -> [(start, end)]
    seen_instants = set()

    for c in CLIENTS:
        pool = []
        for i in range(max(60, int(c["per_weekday"] * 9))):
            caller_counter += 1
            h = hashlib.sha256(f"{c['slug']}:{caller_counter}".encode()).hexdigest()
            callers.append([caller_counter, c["id"], h, c["country"], None])
            pool.append(caller_counter)
        caller_ids_by_client[c["id"]] = pool

        agent_by_id = {a["id"]: a for a in c["agents"]}
        campaign_by_id = {cp["id"]: cp for cp in c["campaigns"]}
        version_rows = [(v[0], v[1], v[6], v[7]) for v in versions if v[1] in agent_by_id]
        day = START
        progress_total = (END - START).days or 1
        while day <= END:
            weekday = day.weekday()
            factor = 1.0
            if weekday == 6:
                factor = 0.0
            elif weekday == 5:
                factor = c["saturday"]
            if factor:
                progress = (day - START).days / progress_total
                expected = c["per_weekday"] * factor * (0.85 + 0.30 * progress)
                count = max(0, int(round(rng.gauss(expected, expected * 0.18))))
                for _ in range(count):
                    inbound = rng.random() < c["inbound_share"]
                    direction = "inbound" if inbound else "outbound"
                    def live(version_row, d):
                        _, _agent, rel, ret = version_row
                        if d < datetime.fromisoformat(rel).date():
                            return False
                        return not (ret and d >= datetime.fromisoformat(ret).date())

                    cand = [v for v in version_rows
                            if agent_by_id[v[1]]["direction"] == direction and live(v, day)]
                    if not cand:   # client has no agent in that direction (e.g. outbound-only)
                        direction = "outbound" if direction == "inbound" else "inbound"
                        cand = [v for v in version_rows
                                if agent_by_id[v[1]]["direction"] == direction and live(v, day)]
                    if not cand:
                        continue
                    version_id, agent_id, _released, _retired = rng.choice(cand)
                    hour = rng.choices(range(8, 19), weights=[2, 5, 8, 9, 8, 6, 7, 8, 6, 4, 2])[0]
                    minute = rng.randrange(0, 60)
                    started = local_dt(day, hour, minute, c["tz"])
                    if (c["id"], started) in seen_instants:
                        continue
                    seen_instants.add((c["id"], started))

                    if direction == "inbound":
                        status = pick([("completed", 0.90), ("abandoned", 0.05),
                                       ("failed", 0.03), ("voicemail", 0.02)])
                    else:
                        status = pick([("completed", 0.62), ("voicemail", 0.20),
                                       ("abandoned", 0.13), ("failed", 0.05)])
                    # Story 2: Solaris outbound quality slips in November.
                    if c["slug"] == "solaris-solar" and direction == "outbound" and day >= date(2026, 11, 1):
                        if status == "completed" and rng.random() < 0.18:
                            status = "abandoned"

                    if direction == "inbound":
                        inbound_cps = [cp for cp in c["campaigns"] if cp["channel"] == "inbound"]
                        campaign_id = inbound_cps[0]["id"] if inbound_cps else None
                        objective = inbound_cps[0]["objective"] if inbound_cps else "book_appointment"
                    else:
                        outbound = [cp for cp in c["campaigns"] if cp["channel"] == "outbound"
                                    and cp["started_on"] <= day.isoformat()
                                    and (cp["ended_on"] is None or day.isoformat() <= cp["ended_on"])]
                        if not outbound:
                            continue
                        campaign_id = outbound[0]["id"]
                        objective = outbound[0]["objective"]

                    caller_id = rng.choice(pool)
                    dur = int(max(25, min(900, rng.lognormvariate(4.9, 0.55))))
                    if status == "voicemail":
                        dur = int(max(12, min(70, rng.lognormvariate(3.4, 0.4))))
                    if status == "abandoned":
                        dur = int(max(5, min(45, rng.lognormvariate(3.0, 0.4))))
                    ended = started + timedelta(seconds=dur)
                    call_id = len(calls) + 1
                    calls.append([call_id, c["id"], version_id, campaign_id, caller_id, direction,
                                  started.isoformat(), ended.isoformat(), dur, status,
                                  pick([("caller", 0.62), ("agent", 0.30), ("system", 0.06), ("timeout", 0.02)]),
                                  "0.0000"])
                    if caller_id not in caller_first_seen or started < caller_first_seen[caller_id]:
                        caller_first_seen[caller_id] = started

                    # ------------------------------------------------ outcomes
                    outcome = None
                    intent_name = None
                    intent_id = None
                    if status == "completed":
                        intent_name = pick(list((c.get("intent_mix") or INTENT_MIX).items()))
                        intent_id = next(i for i, n, _ in INTENTS if n == intent_name)
                        dist = dict(OUTCOME_BY_INTENT[intent_name])

                        # Version effect is the story: a worse prompt books less.
                        effect = agent_by_id[agent_id]["version_effects"][version_id]
                        if direction == "outbound":
                            effect *= 0.75
                        if objective == "qualify_lead":
                            effect *= 0.90
                        if weekday >= 5:
                            effect *= 0.92
                        base_book = dist.get("booked", 0.0)
                        p_book = min(0.95, base_book * effect)
                        moved = p_book - base_book
                        if moved < 0:
                            dist["resolved"] = dist.get("resolved", 0.0) - moved
                        elif moved > 0:
                            take = min(moved, dist.get("resolved", 0.0))
                            dist["resolved"] = dist.get("resolved", 0.0) - take
                            p_book = base_book + take
                        if p_book > 0:
                            dist["booked"] = p_book
                        outcome = pick([(k, v) for k, v in dist.items() if v > 0])
                    elif status == "voicemail":
                        outcome = "no_answer"
                        intent_name = "speak_to_human"
                        intent_id = next(i for i, n, _ in INTENTS if n == intent_name)

                    if outcome:
                        resolved = outcome in ("booked", "resolved")
                        csat = None
                        if outcome in ("booked", "resolved") and rng.random() < 0.35:
                            csat = rng.choices([5, 4, 3, 2, 1], weights=[45, 32, 14, 6, 3])[0]
                        outcomes.append([call_id, intent_id, outcome, "true" if resolved else "false",
                                         csat, f"{outcome.replace('_', ' ')} call about {intent_name.replace('_', ' ')}"])

                    # ---------------------------------------------- transcripts
                    if status in ("completed", "voicemail"):
                        tid = len(transcripts) + 1
                        n_turns = 2 if status == "voicemail" else rng.choice([6, 7, 8, 8, 9, 10, 12])
                        t_rows, cursor_ms, words = [], 0, 0
                        for k in range(n_turns):
                            speaker = "agent" if k % 2 == 0 else "caller"
                            if k == 0:
                                body = rng.choice(AGENT_OPENERS).format(client=c["name"])
                            elif speaker == "agent" and intent_name and rng.random() < 0.5:
                                body = rng.choice(AGENT_LINES[intent_name])
                            elif speaker == "caller" and intent_name:
                                body = rng.choice(CALLER_LINES[intent_name])
                            elif speaker == "caller":
                                body = rng.choice(CALLER_LINES["hours_and_location"])
                            else:
                                body = "Let me check that for you."
                            if k == n_turns - 1 and outcome:
                                body = rng.choice(CALLER_CLOSERS[outcome])
                                speaker = "caller"
                            length = int(max(900, min(9000, rng.lognormvariate(7.0, 0.35))))
                            turn_intent = None
                            if speaker == "agent" and intent_name and rng.random() < 0.4:
                                turn_intent = next(i for i, n, _ in INTENTS if n == intent_name)
                            t_rows.append([len(turns) + len(t_rows) + 1, tid, k, speaker,
                                           cursor_ms, cursor_ms + length, body, turn_intent,
                                           round(rng.uniform(-0.4, 0.85), 3), "false"])
                            cursor_ms += length
                            words += len(body.split())
                        transcripts.append([tid, call_id, "en-US",
                                            rng.choice(["deepgram", "assemblyai", "whisper"]),
                                            words, round(rng.uniform(0.88, 0.99), 3),
                                            (started + timedelta(seconds=dur + 5)).isoformat()])
                        turns.extend(t_rows)

                    # ------------------------------------------------ bookings
                    if outcome == "booked":
                        for _attempt in range(60):
                            res = rng.choice([r[0] for r in resources if r[1] == c["id"]])
                            slot_day = day + timedelta(days=rng.randint(1, 16))
                            slot_hour = rng.choices(range(9, 17), weights=[3, 5, 6, 5, 6, 5, 3, 2])[0]
                            slot_start = local_dt(slot_day, slot_hour, rng.choice([0, 15, 30, 45]), c["tz"])
                            slot_end = slot_start + timedelta(minutes=rng.choice([30, 45, 60]))
                            busy = any(s < slot_end and slot_start < e for s, e in occupied.get(res, []))
                            if not busy:
                                occupied.setdefault(res, []).append((slot_start, slot_end))
                                bstatus = pick([("confirmed", 0.86), ("cancelled", 0.08), ("no_show", 0.06)])
                                if bstatus != "confirmed":
                                    occupied[res].pop()
                                value = round(c["ticket"] * rng.uniform(0.85, 1.2), 2)
                                bookings.append([len(bookings) + 1, call_id, res, slot_start.isoformat(),
                                                 slot_end.isoformat(), bstatus,
                                                 (started + timedelta(seconds=dur)).isoformat(), value])
                                break

                    # ----------------------------------------------- transfers
                    if outcome == "transferred" or (outcome in ("resolved", "booked") and rng.random() < 0.05):
                        requested = started + timedelta(seconds=int(dur * rng.uniform(0.4, 0.75)))
                        answered = None
                        if rng.random() < 0.72:
                            answered = requested + timedelta(seconds=rng.randint(20, 190))
                        transfers.append([len(transfers) + 1, call_id, rng.choice(c["departments"]),
                                          f"{c['slug']}-queue", requested.isoformat(),
                                          answered.isoformat() if answered else None,
                                          "false" if answered else "true"])

                    # -------------------------------------------------- costs
                    card = rate_rows_by_client[c["id"]][
                        ("2026-08-01", "2026-10-01") if day < date(2026, 10, 1) else ("2026-10-01", None)]
                    total = 0.0
                    for component, factor_comp in (("telephony", 1.0), ("stt", 1.0), ("llm", 1.0),
                                                   ("tts", 0.45), ("platform", 1.0)):
                        minutes = round(dur / 60.0 * factor_comp, 3)
                        rate = card[component]
                        amount = round(minutes * rate, 6)
                        total += amount
                        call_costs.append([len(call_costs) + 1, call_id, component, f"{minutes:.3f}",
                                           f"{rate:.5f}"])
                    calls[-1][11] = f"{round(total, 4):.4f}"
            day += timedelta(days=1)

    # ---- pass 2: same-day callbacks -----------------------------------------
    # A caller whose call was abandoned rings straight back. Without these the
    # sessionisation query has almost nothing to find, and "how often do
    # dropped calls come back as a second call" is a real client question.
    client_by_id = {c["id"]: c for c in CLIENTS}
    for row in list(calls):
        (call_id, client_id, version_id, campaign_id, caller_id, direction, _started_s,
         ended_s, _dur, status, _ended_by, _total) = row
        if status != "abandoned" or rng.random() > 0.55:
            continue
        client = client_by_id[client_id]
        started = datetime.fromisoformat(ended_s) + timedelta(seconds=rng.randint(40, 900))
        if started.date() > END or (client_id, started) in seen_instants:
            continue
        seen_instants.add((client_id, started))
        dur2 = int(max(45, min(600, rng.lognormvariate(4.9, 0.5))))
        ended2 = started + timedelta(seconds=dur2)
        new_id = len(calls) + 1
        calls.append([new_id, client_id, version_id, campaign_id, caller_id, direction,
                      started.isoformat(), ended2.isoformat(), dur2, "completed", "caller", "0.0000"])
        intent_name = pick([("hours_and_location", 0.5), ("speak_to_human", 0.3),
                            ("book_appointment", 0.2)])
        intent_id = next(i for i, n, _ in INTENTS if n == intent_name)
        outcome = pick([("resolved", 0.7), ("transferred", 0.2), ("callback_requested", 0.1)])
        outcomes.append([new_id, intent_id, outcome, "true" if outcome == "resolved" else "false",
                         None, f"{outcome.replace('_', ' ')} call about {intent_name.replace('_', ' ')}"])
        tid = len(transcripts) + 1
        t_rows, cursor_ms, words = [], 0, 0
        for k in range(4):
            speaker = "agent" if k % 2 == 0 else "caller"
            if k == 0:
                body = rng.choice(AGENT_OPENERS).format(client=client["name"])
            elif speaker == "caller":
                body = rng.choice(CALLER_LINES[intent_name])
            else:
                body = rng.choice(AGENT_LINES[intent_name])
            length = int(max(900, min(9000, rng.lognormvariate(7.0, 0.35))))
            t_rows.append([len(turns) + len(t_rows) + 1, tid, k, speaker, cursor_ms, cursor_ms + length,
                           body, intent_id if speaker == "agent" and k == 2 else None,
                           round(rng.uniform(-0.3, 0.8), 3), "false"])
            cursor_ms += length
            words += len(body.split())
        transcripts.append([tid, new_id, "en-US", rng.choice(["deepgram", "assemblyai", "whisper"]),
                            words, round(rng.uniform(0.88, 0.99), 3),
                            (ended2 + timedelta(seconds=5)).isoformat()])
        turns.extend(t_rows)
        if outcome == "transferred":
            requested = started + timedelta(seconds=int(dur2 * 0.6))
            answered = requested + timedelta(seconds=rng.randint(20, 150)) if rng.random() < 0.7 else None
            transfers.append([len(transfers) + 1, new_id, rng.choice(client["departments"]),
                              f"{client['slug']}-queue", requested.isoformat(),
                              answered.isoformat() if answered else None,
                              "false" if answered else "true"])
        card = rate_rows_by_client[client_id][
            ("2026-08-01", "2026-10-01") if started.date() < date(2026, 10, 1) else ("2026-10-01", None)]
        total = 0.0
        for component, factor_comp in (("telephony", 1.0), ("stt", 1.0), ("llm", 1.0),
                                       ("tts", 0.45), ("platform", 1.0)):
            minutes = round(dur2 / 60.0 * factor_comp, 3)
            rate = card[component]
            total += round(minutes * rate, 6)
            call_costs.append([len(call_costs) + 1, new_id, component, f"{minutes:.3f}", f"{rate:.5f}"])
        calls[-1][11] = f"{round(total, 4):.4f}"
        if caller_id not in caller_first_seen or started < caller_first_seen[caller_id]:
            caller_first_seen[caller_id] = started

    for row in callers:
        first = caller_first_seen.get(row[0])
        row[4] = first.isoformat() if first else local_dt(START, 9, 0, "UTC").isoformat()

    print("writing seed files")
    write_csv("clients.csv", ["client_id", "slug", "name", "industry", "country_code", "timezone",
                              "contract_start", "contract_end", "monthly_retainer_usd"], clients)
    write_csv("campaigns.csv", ["campaign_id", "client_id", "name", "channel", "objective",
                                "started_on", "ended_on", "daily_call_cap"], campaigns)
    write_csv("agents.csv", ["agent_id", "client_id", "name", "direction", "language", "phone_e164"], agents)
    write_csv("agent_versions.csv", ["agent_version_id", "agent_id", "version_label", "llm_provider",
                                     "llm_model", "prompt_sha256", "released_at", "retired_at"], versions)
    write_csv("callers.csv", ["caller_id", "client_id", "phone_hash", "country_code", "first_seen_at"], callers)
    write_csv("calls.csv", ["call_id", "client_id", "agent_version_id", "campaign_id", "caller_id",
                            "direction", "started_at", "ended_at", "duration_seconds", "status",
                            "ended_by", "total_cost_usd"], calls)
    write_csv("transcripts.csv", ["transcript_id", "call_id", "language", "stt_provider", "word_count",
                                  "avg_confidence", "created_at"], transcripts)
    write_csv("intents.csv", ["intent_id", "name", "category"], [list(i) for i in INTENTS])
    write_csv("turns.csv", ["turn_id", "transcript_id", "turn_index", "speaker", "started_ms", "ended_ms",
                            "body", "intent_id", "sentiment", "interrupted"], turns)
    write_csv("booking_resources.csv", ["resource_id", "client_id", "name", "kind"], resources)
    write_csv("bookings.csv", ["booking_id", "call_id", "resource_id", "slot_start", "slot_end",
                               "status", "booked_at", "value_usd"], bookings)
    write_csv("call_outcomes.csv", ["call_id", "primary_intent_id", "outcome", "resolved",
                                    "csat_score", "summary"], outcomes)
    write_csv("transfers.csv", ["transfer_id", "call_id", "department", "queue", "requested_at",
                                "answered_at", "abandoned"], transfers)
    write_csv("cost_rates.csv", ["rate_id", "client_id", "component", "usd_per_minute",
                                 "effective_from", "effective_to"], rates)
    write_csv("call_costs.csv", ["call_cost_id", "call_id", "component", "minutes", "usd_per_minute"],
              call_costs)
    print(f"done: {len(calls)} calls, {len(turns)} turns, {len(bookings)} bookings")


if __name__ == "__main__":
    main()
