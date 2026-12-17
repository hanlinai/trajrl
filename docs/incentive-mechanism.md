# TrajRL Incentive Mechanism

Date: 2026-12-09. Status: draft for team review. It replaces the 2026-11-09 version; what changed and why is in
[History](#12-history). Each rule is marked **Live** (deployed), **Decided** (approved, being built) or **Planned**.
Amounts in examples are illustrative unless stated as deployed.

Normative sources: the allocation statement and its derivation are `spec/statement-v1.md` and
`trajrl_validator/mechanism.py` here, bit-identical with `src/lib/mechanism/derive.ts` in trajrl-provider and pinned
by `spec/vectors`. The GPU rule is specified in trajrl-provider
`docs/superpowers/specs/2026-12-09-gpu-incentive-design.md`. Where this document and those differ, they win.

## In one paragraph

Self-improving AI is limited less by models than by the loop around them: a place to run untrusted agents, compute to
train and evaluate on, a judge the optimizer cannot reach, and a record anyone can check. SN11 is a Bittensor subnet
that supplies the compute for that loop: confidential CPU sandboxes today, whole GPU machines next. Miners supply
machines; users rent them. Under the decided rule `pool-v2`, **SN11 pays GPU emission only for hours a user actually
rents**, so supply follows demand instead of emission paying for idle cards. Every tempo the provider site computes
one allocation statement from verified records and signs it; every validator re-derives it exactly, checks it against
published rails, and only then submits weights.

## For miners and validators

**Today (Live, `pool-v1`):**
- All miner emission goes to CPU sandbox units, split evenly per verified unit-hour.
- GPU machines can be taken over but earn nothing yet (section 2).
- Penalties for faults while a user depends on you; debt follows the coldkey. Collateral is 0.
- Validators re-derive every number of the signed statement before submitting weights.

**From a published switch tempo (Decided, `pool-v2`):**
- Each tempo the miners' emission is split **80% GPU, 20% CPU**. CPU income per unit-hour falls to about a fifth.
- **CPU sandboxes** share their 20% evenly per verified unit-hour, as today.
- **GPU machines** are rented only through users' prepaid requests: onboarded machines bid, the lowest bid wins.
- With each bid the miner picks its rent share, 50% to 95% in 5% steps. A rented hour pays that share of the winning
  bid in rent, plus emission of up to twice the platform's share (up to 1.5× the bid at 50%). An idle GPU machine
  earns nothing.
- **Unused GPU emission is recycled**, not spread over whatever exists.

## 1. Why: self-improving AI needs a loop it can trust

Here, recursive self-improvement means an agent uses the results of its work to improve the code, tools, models and
workflows it will use next. Every such system runs the same cycle:

```text
Execute a task → find a problem → propose a change
       ↑                                  ↓
Keep a verified improvement ← evaluate ← run an experiment
```

| Layer | What the cycle needs | SN11 | Status |
|---|---|---|---|
| **Run** | Isolated places to execute tasks and candidate changes, and the compute they need | Confidential sandboxes; whole GPU machines | Sandboxes live; GPU machines decided |
| **Judge** | Evaluation the agent cannot read or rewrite | Sealed judges whose hidden tests run where the optimizer cannot reach them | Prototype |
| **Prove** | Evidence that connects a claimed improvement to the versions, runs and results behind it | Signed records anyone can recompute | Statements live; the rest prototype |

Leave out Judge or Prove and the cycle optimizes the measurement instead of the goal. We learned this running SN11's
earlier seasons as a scored competition: an empty submission scored 13.5% of the maximum, the gap between the top
entries was smaller than the variation between validators, and near-copies appeared within hours. The hard part was
always faithful feedback, which is why SN11 now supplies infrastructure whose every claim can be checked.

A real loop needs a dozen sandboxes in parallel for repeated runs, and GPU machines to fine-tune, serve or evaluate a
model. Its demand comes in bursts and its mix changes between runs. That shapes the two classes differently: sandboxes
must be ready in seconds, so ready capacity earns; GPU machines are expensive to keep idle, so only rented hours earn.

## 2. What SN11 supplies

### The catalog

SN11 pays only for catalog classes and specifications, each with a written verification method.

| Class | What the user gets | How SN11 verifies it | Status |
|---|---|---|---|
| **Confidential sandbox** (`tdx.sbx-1`, `-2`, `-4`) | An isolated workspace in an Intel TDX VM: 1, 2 or 4 vCPU at 2 GB a vCPU, runtime image, filesystem, shell, optional agent | Fresh nonce-bound TDX quote, accepted firmware, pinned guest image, sandbox roster, liveness and isolation probes | **Live** |
| **GPU machine** (`tdx.gpu.<model>x<gpus>`) | A whole machine: all its GPUs passed through into one TDX VM, rented by one user | As the sandbox, plus NVIDIA attestation of each GPU in confidential-computing (CC) mode (Live); for cards without CC, a GPU probe inside the attested VM (Decided) | Takeover **Live** for CC GPUs, earning 0; non-CC and earning **Decided** |
| **Sealed judge** | A TDX machine that runs hidden tests and returns a signed score | TDX attestation; seed committed before the run and revealed after | Prototype |

**Every machine runs on an attested TDX host.** The host CPU, memory and disk are confidential in every class. GPU
confidentiality depends on the card:

- **CC mode** (Hopper, Blackwell with CC enabled): GPU memory and host–GPU traffic are protected too. Shown to users as
  *fully confidential*.
- **No CC** (A100, RTX PRO 6000, or H100–B300 with CC off): the host can observe GPU memory and PCIe traffic.
  Shown to users as *CPU confidential, GPU not*.

Both are admitted (Decided), as one specification and one price per model and GPU count. Machines without TDX (a
bare-metal tier with SN11's own OS) are a later phase.

**GPU machines today (Live).** A machine whose GPUs all pass NVIDIA attestation in CC mode can be taken over. It
becomes one unit of a *live* `tdx.gpu.<model>x<gpus>` specification with coefficient 0, so under `pool-v1` it earns
nothing and its penalties are 0. It starts earning at the `pool-v2` switch.

**GPU probe for cards without CC (Decided).** There is no NVIDIA evidence to check, so the admission probe runs inside
the attested VM, where the miner cannot change it. It reads each GPU's UUID, model, compute capability and SM count
through the driver, and runs a matrix multiplication on all declared GPUs at once, comparing throughput, compute
capability and SM count with the model's expected values. The machine's GPU UUIDs (UEIDs for CC cards) are unique
across live machines: a GPU held by another machine refuses the new one, as a duplicate host identity does.

(Proposal) Under `pool-v2`, a new GPU model enters the catalog as *planned* when the first machine is taken over; its
machines wait in admission until the operator publishes its reference price, and then it is live.

### The market

**CPU slots (Decided, not deployed).** A provider declares CPU slots of its own shape and price; users pick from a
list and pay that price (trajrl-api #337, #343). Until it is deployed, sandboxes use the platform's sizes and prices.
CPU earning does not depend on price either way.

**GPU machines: requests and bidding (Decided).** GPU machines are rented **only** through requests; there is
no list to rent from directly. Demand comes first, and miners compete to serve it:

1. **Request.** A user states what they need: GPU model and count per machine, number of machines, duration, optional
   hard requirements (memory, disk, bandwidth, region), and a maximum price per machine-hour. The user prepays the
   maximum price × machines × duration.
2. **Bidding window.** The request is published to all miners. Any machine that is already onboarded, verified, idle
   and matches the request may bid a price per machine-hour, at most the user's maximum. A machine holds at most one
   live bid; winning one withdraws its others. Miners may onboard new machines during the window to bid.
   (Proposal: a 12-hour window.)
3. **Award.** When the window closes, the lowest prices win; equal prices are ordered by reliability. A request for
   several machines takes the lowest bids in order.
4. **Acceptance by the platform.** Each winning machine gets a fresh verification (TDX attestation and the GPU probe)
   against the request's published requirements. If it passes, it is handed to the user and the rental starts. If it
   fails, it loses the award to the next bid, without a penalty, since no user was yet affected; a machine that
   repeatedly fails at award is charged an attributable incident (proposal).
5. **Billing.** The user pays the winning price; the difference from the prepaid maximum returns to their balance.
   Machines the bids could not cover are refunded, or the user extends the window (proposal).

**Reliability (proposal).** Per coldkey over the last 30 days: the share of rented time the machines were available,
and the number of attributable incidents. Published, so each miner can see its own.

**Rent share.** **The miner picks its share of the rent with each bid, 50% to 95% in 5% steps** (Decided). How it is paid out (currency, schedule) is a separate
design (trajrl-provider #50); whether CPU slots get a rent share is open there.

**Self-dealing.** A miner may post a request and win it with its own machine. It is not detected and not forbidden;
it can pay while the GPU slice has room (section 3), and that is accepted.

**The operator's own demand (Decided, 2026-12-10).** The GPU market is demand-driven from launch, and its first
demand is the operator's own: SN11's team needs GPU machines and rents them like any user, through prepaid requests
at the same rules. The operator is a user here, not a miner: it pays the full winning price, the miner gets its rent
share and the emission on top, and the platform's share of the rent stays with the operator. (Proposal) Requests from
operator accounts are marked as such in the public record, with their totals per tempo, so anyone can see how much
of the GPU slice the operator's own rentals drew.

**Why bidding.** Idle GPUs earn nothing, so a miner keeps a machine onboarded only to win requests: supply is pulled by
prepaid demand, and the price is set by competition among verified machines. The user learns the start time when the
window closes and can plan around it; acceptance is objective because the requirements are published before anyone
bids.

### Verify, hand over, keep checking

Nothing reaches a user until it passes its class's verification. The platform keeps probing it while it is in use. A
resource that fails verification earns nothing for that interval; one that fails while a user depends on it is
penalized (section 6). Each delivery carries its verification record, so the user can check the proof.

## 3. How emission is paid: rule `pool-v2`

Rule `pool-v1` (Live since 2026-11-30) splits all miner emission evenly per verified unit-hour. Rule `pool-v2`
(Decided) adds GPU machines in their own slice.

### The two slices

```text
value     = alpha_budget_rao × alpha_price_uusd / 1e9          the tempo's miner emission in micro-USD
gpu_value = value × 80%                                         rail gpu_share_ppm = 800000
cpu_value = value − gpu_value
```

### CPU slice: even split (as `pool-v1`)

```text
cpu_price = cpu_value / Σ verified CPU unit-hours
a hotkey's CPU share = cpu_value × its verified unit-hours / Σ verified CPU unit-hours
```

A unit is the reference sandbox (1 vCPU, 2 GB); `tdx.sbx-2` counts 2, `tdx.sbx-4` counts 4. A unit online for half
the tempo gets half a share. The whole CPU slice is paid whenever any CPU supply exists (Live for the whole emission; for the
20% slice, a proposal). Occupancy does not change a CPU unit's share.

### GPU slice: rented hours only, one pool weighted by price

Each GPU specification has a **reference price** `ref`: the market price of the whole machine per hour, set by the
operator and signed. It is the number of GPUs × **Ornn's price + 20%**, updated by hand once a month: Ornn's Compute Price Index (OCPI) is the
volume-weighted mean of realized on-demand rental prices per GPU-hour (data.ornn.com; Source: Ornn Data LLC). **Only
the GPU models Ornn prices are supported**: B300, B200, H200, H100 SXM, RTX PRO 6000 and A100 SXM4. On 2026-12-08 that
gave, per 8-GPU machine: B300 $102.43/h, B200 $83.42, H200 $58.94, H100 $28.61, RTX PRO 6000 $14.69, A100 $8.93.
Ornn states in its methodology that its affiliates sell GPU compute. Validators do not fetch Ornn: the monthly
catalog change and each statement name the OCPI date the reference prices come from, so anyone can compare.

With each bid the miner chooses its **rent share** `s`: 50%, 55%, …, 95%. For each verified hour a machine is rented
at price `p` (its winning bid):

```text
rent share     s × p                            (from the user's rent; the platform keeps (1 − s) × p)
emission claim 2 × (1 − s) × min(p, ref)        (the machine's claim on the GPU slice; a ceiling)
miner total    s × p + claim × f                (f = 1 while the slice covers all claims, else the pro-rata factor)
```

| Share `s` | Rent | Claim (p ≤ ref) | Total at f = 1 | Platform keeps |
|---:|---:|---:|---:|---:|
| 50% | 0.50p | 1.00p | 1.50p | 0.50p |
| 75% | 0.75p | 0.50p | 1.25p | 0.25p |
| 95% | 0.95p | 0.10p | 1.05p | 0.05p |

(The cap of the price at `ref` inside the claim is a proposal.)

An idle hour claims nothing. All claims share one pool, the GPU slice:

- if the claims fit, each is paid in full and the rest of the GPU slice is **recycled**;
- if they exceed it, the slice is split **in proportion to the claims**.

The recycled remainder never flows to the CPU slice. Early on, with few rentals, most of the GPU slice is recycled.

**Properties.**
- **Demand steers supply.** Emission flows to the machines users rent, in proportion to their reference price. A model
  nobody rents earns nothing, so miners add the machines users want. Nobody has to tune per-model quotas.
- **You choose between rent and emission.** A low share earns more while the slice has room (`f > 0.5`); a high
  share earns more when it is crowded (`f < 0.5`). The platform's take moves with that choice.
- **Your price cannot lift emission above the reference.** The claim stops growing at `p = ref`, where it is at most
  `ref` (share 50%): emission per machine-hour is bounded by the hardware (proposal).
- **Self-rental can pay, and is allowed.** Renting your own machine at `p ≤ ref` with share `s` nets
  `(1 − s) × p × (2f − 1)`: a gain while `f > 0.5`, nothing at `f = 0.5`, a loss below. Self-rentals are expected to
  fill the slice until `f` is about 0.5. The machine is still a real, verified machine held for the term, and the
  platform's share of its rent is real revenue.
- **Cheap rentals earn little, by choice.** A miner who prices low gets a low total; there is no floor.

### Worked example

Tempo 26813 (2026-12-09): 148.01 α at $1.41, about $174 an hour of miner emission over about 2,400 CPU units.

| | Today (`pool-v1`) | Under `pool-v2` |
|---|---|---|
| GPU slice | — | $139/h |
| CPU slice | $174/h | $35/h |
| CPU price per unit-hour | $0.072 | $0.0145 |

Reference prices `h100x8` $28.608/h, `b300x8` $102.432/h (Ornn 2026-12-08 + 20%):

| Machine this hour | Share | Rent share | Emission claim | Miner total |
|---|---:|---:|---:|---:|
| H100x8, idle | — | — | $0 | $0 |
| B300x8, rented at $36/h | 50% | $18 | 2 × 0.5 × 36 = $36 | $54 |
| B300x8, rented at $50/h | 80% | $40 | 2 × 0.2 × 50 = $20 | $60 |

Claims $56 ≤ $139: paid in full, $83 recycled. If claims reached $278/h, each would be paid half (`f = 0.5`),
and the first B300 would get $18 + $18 = $36, its price. At share 50% and `p = ref` a machine claims its whole `ref`:
the slice covers about 1.4 B300x8 or 4.9 H100x8 in full.

Separately: a B300x8 self-rented at $90/h with share 50% pays $90 and gets back $45 of rent share and $90 × f of
emission: +$45 at `f = 1`, nothing at `f = 0.5`.

### Why each rule

| Rule | Why |
|---|---|
| GPU gets 80% | GPU machines are what self-improvement loops lack and what SN11 is built to supply. One 8×H100 is about $16/h, 9% of today's emission: GPU cannot be an afterthought in the CPU pool. |
| Idle GPU earns nothing | Idle GPUs are expensive. Paying for them buys capacity nobody uses and rewards hardware users do not want. |
| One pool, weighted by reference price | Rentals already say which models users need. Weighting by price keeps an H100 hour and a B300 hour comparable without per-model budgets to tune. |
| Miner-chosen share, emission matching the platform's share twice | Miners decide between cash and emission; emission is tied to the platform's real revenue (at most twice it), and the platform's take adjusts to how crowded the slice is. |
| The price counted up to `ref` (proposal) | A miner cannot multiply emission by its own price; drawing the slice takes verified machines, not only money. |
| Unused GPU emission is recycled | Spreading emission over whatever exists pays more than the market value of the service. |
| CPU stays an even split | Sandboxes must be ready before users arrive; ready, verified capacity is the service. |
| Debts follow the coldkey | Reliability must be accountable; a new hotkey does not reset it. |
| Native tempo, recomputable statement | Anyone can recompute the result. |

## 4. How SN11's GPU mechanism differs

| | Lium (SN51) | Targon (SN4) | **SN11** |
|---|---|---|---|
| Idle GPU | Paid ~65–80% of market rate, diluted by per-model caps | Paid in full, per-model USD budget | **Paid nothing** |
| Rented GPU | Rent (90–95%) plus a small rented pool | Same as idle | Rent share the miner picks (50–95%) plus emission up to twice the platform's share |
| Who decides which models get paid | Operators tune per-model caps and rates by hand | Operators set target cards and prices per model | **Users, by prepaid requests** |
| How a user gets a GPU | Picks a listed machine | Through Targon's own products | **Posts a request; verified miners bid; lowest bid wins** |
| Isolation | Docker; TDX optional, GPU attestation logged only | TargonOS, TDX/SEV and GPU CC required | TDX required; GPU CC optional and disclosed |
| Weights | One validator; others copy | Validators forward evidence to a closed service | Every validator re-derives a signed statement |

Comparison as of 2026-12-07 source code and public documents.

## 5. The statement, the rails and validators

Every native tempo the provider site computes one **allocation statement** (`spec/statement-v1.md`) and signs it with
the master hotkey (Live). It holds the emission and alpha price, each hotkey's verified supply, penalties, carried
balances, the catalog prices, the rails, the resulting weights, and `inputs_digest`, the hash of the frozen
settlement inputs. Under `pool-v2` it also holds GPU reference prices and each GPU line's rented time at each
rental's price. Validators verify the signature, strip every derived field, **re-derive it from the line items**, and
check the rails.

**Rails (Live, `pool-v1`):**

| Rail | Rule |
|---|---|
| Integrity | Signature, digest, netuid and tempo; every derived number equals the re-derivation; weights sum to 65535. |
| Rule | `rule_version` is one the validator implements (today `pool-v1`). |
| Monotone | The tempo is not older than the last one applied (anti-replay). |
| Constitution | The rails equal the validator's pinned rails (today v2: the inert bonus fields). |
| Catalog only | Supply counts only for live catalog specifications; no duplicate specifications. |
| Verified only | A hotkey with no verified supply receives nothing. |
| Payout cap | Each coldkey's allocation is at most its net; the total is at most the tempo's emission value. |
| No self-payment | Team keys receive nothing. |
| Recycle | The recycle hotkey is the pinned owner hotkey. |
| Continuity | Each coldkey's opening balance equals its previous closing balance; a carried balance cannot be dropped. |

**Added by `pool-v2` (Decided):** the pinned rails gain `gpu_share_ppm` and (proposal) `emission_match_ppm` (2×) and the rent share
bounds (50–95%, 5% steps); each rental's share must be within them; a GPU line's
rented time cannot exceed its verified time; validators accept both `pool-v1` and `pool-v2` until the switch tempo.

If a statement fails any rail or is missing, the validator does not submit its weights: it resubmits the last vector
that landed on chain, or, with none, gives all weight to the owner (recycle) hotkey (`trajrl_validator/rails.py`,
`docs/validator.md`). The statement's `allocation` slot, reserved for an agent's allocation that must pass the same
rails, is empty. Weight held by hotkeys no longer registered on the validator's metagraph moves to the owner uid.

**What validators cannot check.** Service records (which intervals were verified), incidents, rentals and the alpha
price are platform-signed evidence. Only their digest is published in the statement; the inputs themselves are not
served today. Validators recompute everything derivable from the statement, not the truth of its inputs.

## 6. Rules for miners

### Admission and units

- **CPU (Live).** A TDX machine is carved into reference units after a preflight; every unit of a live specification is
  admitted, with no capacity budget (`pool-v1`). One host identity per live machine.
- **GPU.** A GPU machine is one unit of `tdx.gpu.<model>x<gpus>`, rented whole (Live for CC GPUs). Its GPU ids must be
  unique across live machines (Live). Non-CC GPUs and the priced-model gate are Decided / proposal (section 2).
- Units start on probation, which ends 7 days after admission if the unit had no attributable incident.
- **Agent updates (Decided; from a tempo boundary after a grace period).** A machine's time counts as verified only
  while both hold:
  1. its host agent updater asked the provider site for updates within the last 3 hours;
  2. the host agent version the platform reads from the machine is not below the provider site's published
     `min_agent_release`, in release order.

  Otherwise its intervals are `verified=false` (no emission) and the platform places no new sandbox on it; running
  sandboxes are not touched. The provider dashboard and the provider's public page give the reason and the command
  to run. `min_agent_release` is raised only to a release whose rollout has reached every machine, followed by at
  least 72 hours of grace.
- Each resource has a persistent id and binding. Splitting a host must not increase contribution or create overlapping
  resources.

| State | Contribution and obligations |
|---|---|
| Requested or provisioning | Nothing until admission and verification pass. |
| Ready | CPU: earns its share of the CPU slice. GPU: earns nothing until rented. |
| Serving | CPU: as ready. GPU: earns its rented-hour claim. |
| Faulted | Nothing for unavailable intervals; confirmed user-impacting miner faults add penalties. |
| Suspended | No new assignments; existing service may continue. |
| Draining (approved exit) | Keeps earning as ready capacity while it drains, even if the floor was lowered for release. |
| Retired | Nothing; withdrawal of any collateral is a separate status. |

### Penalties (Live; the GPU value Decided)

If you are responsible for an interruption while a user depends on your resource:

- you earn nothing for the interruption;
- a deduction applies: the unit's hourly value × the downtime × the multiplier, and it can exceed the tempo's gross;
- **hourly value, CPU (Live):** the tempo's pool price per unit-hour × the unit's coefficient, with the penalized
  downtime counted back into the pool's total so a thin pool cannot make one outage cost many tempos;
- **hourly value, GPU (Decided):** the specification's reference price;
- the multiplier starts at 2× and doubles per attributable incident within 24 hours, up to 8×. Incidents of one
  machine whose spans overlap are one event; overlapping downtime on one resource is deducted once, at the highest
  multiplier. Disputed and non-attributable incidents are excluded.

Penalties offset contribution per coldkey, and any uncovered balance carries forward:

```text
net     = max(0, gross − current penalties − opening balance)
closing = max(0, opening balance + current penalties − gross)
```

All hotkeys under one coldkey share one account. Adding hotkeys, removing machines or going offline does not erase
the balance; an official coldkey swap carries it over. Ownership is resolved at service time, so a reused UID does not
inherit another miner's debt. Deductions never debit collateral principal directly.

**Fault evidence and corrections.** An incident starts at evidence-supported unavailability and ends at valid
restoration of the user's environment and data, or at the user's release. An empty replacement is not a restoration.
Platform-caused delays and shared provider or validator failures are not miner faults. Idle downtime stops
contribution without a user incident. Each deduction is identified by incident, resource, coldkey and source tempo,
persisted so retries do not apply it twice; uncertain attribution stays disputed; late evidence belongs to its source
tempo. Finalized records are corrected by versioned adjustments, not by rewriting history. Re-admission after a fault
needs repair, verification and an observation period.

### Collateral (Live: 0)

**At launch the collateral per unit is 0.** Units activate once verified; penalties are carried as debt against the
coldkey's future contribution. When a non-zero amount is published (in advance, with time to lock it):

```text
required collateral = Σ admitted units × collateral per unit × coefficient
release             = min(max(0, L − F), k × E)
```

for locked alpha `L`, the miner-set floor `F`, the release ratio `k` read from the actual collateral entry, and
emission `E` that triggers release. Collateral is checked per hotkey; a sibling hotkey's funds do not count. Normal
operation requires `L ≥ R` and `F ≥ R` for the current requirement `R`, including approved exit obligations. The
owning coldkey signs collateral additions and floor reductions. If coverage falls short without an approved exit, new
assignments stop and affected contribution stops until it recovers; existing users are protected. Before accepting
funds, each entry's release ratio, locked amounts and a conservative exit runway are disclosed. Amounts for GPU
machines are open.

### Tempo

A tempo is the subnet's native accounting cycle (tempo + 1 = 361 blocks, about 72 minutes; Live). Service is recorded in timestamped
seconds, split at confirmed tempo boundaries; windows include their start and exclude the next boundary. A unit
admitted mid-tempo earns only its verified time. Contribution and penalties are finalized after the tempo ends;
weights are submitted after finalization and take effect with the chain's activation delay.

### Weights

A coldkey's net contribution is allocated to its hotkeys in proportion to their gross, including unregistered hotkeys
in the denominator; their share stays unallocated and is recycled. Under `pool-v2` a deregistered hotkey keeps its machines: they stay
onboarded, finish their rentals and may keep bidding, but earn no emission until the same hotkey registers again.
Machines are tied to hotkeys, never to UIDs. Weights are the exact shares floored to integers
summing to 65535, the remainder distributed by largest fractional part, ties by UID. Zero emission sends every weight
to the recycle hotkey.

### Retiring machines

1. Request retirement. The platform stops assigning new users to the machine.
2. Finish existing service. Once cleared, shutting down incurs no penalty.
3. If collateral is locked, lower your floor with your coldkey; eligible collateral unlocks as emission arrives.

Shutdown clearance is not withdrawal: with no emission, unreleased collateral stays locked. Debt stays with the
coldkey.

### Records

The ledger keeps, per tempo and in order: rule and catalog versions; each resource's id, binding, state and verified
intervals; collateral observations; incidents with responsibility, multiplier and disputes; each coldkey's opening
balance, gross, deductions, net and closing balance; the statement, its input digest, signature and submission.
Intervals of one resource cannot overlap; rented time cannot exceed verified time; a resource or GPU cannot be
counted twice. Validators that disagree on boundaries or the input digest stop and replay.

## 7. Eleven

**Eleven**, an agent, is SN11's steward under a constitution people wrote. Today it builds and reviews SN11's code and
mechanism and runs experiments in SN11's own sandboxes. It does not compute the emission: deterministic code does,
and every validator re-derives it.

| Eleven does | Eleven proposes, people decide | Only people |
|---|---|---|
| Review and test changes, report what users asked for that the catalog cannot supply | New classes and specifications, reference prices, collateral amounts, penalty parameters, code changes | Hold keys, set the rails, amend the constitution, deploy, pause Eleven |

**Planned.** Eleven may set GPU reference prices from market sources and SN11's own rentals, within published rails,
once that has run in shadow mode. People hold every key, including the subnet owner key. Every model call Eleven makes
is recorded in a signed trace.

## 8. Confidential computing and trust boundaries

Intel TDX protects a VM's memory and disk from its host. For a sandbox, verification checks a fresh nonce-bound TDX
quote, accepted firmware, the pinned guest image and the running roster; disk keys are released by the owner's own
tool only to accepted measurements. The measured guest has no operator login path.

Limits that users and miners should know:

- **GPU without CC is not confidential.** The host can observe GPU memory and host–GPU traffic. Users see which kind
  of machine they rent.
- **Confidentiality is not uptime.** A miner can stop the VM or cut its network; penalties, not TDX, address that.
- TDX depends on accepted firmware and does not cover every physical attack.
- Traffic relayed by the platform (dashboard, API) is visible to the platform; unrelayed VM memory and disk are not.
- Inference leaves the VM over TLS; model providers see prompts and responses.
- Agents can reach the internet; confidential computing does not stop an agent sending data out.
- The platform controls admission and some evidence collection. A platform signature says who issued a record, not
  that it is true; independent checks are needed for that.

## 9. Risks we are designing against

| Risk | Defence |
|---|---|
| Fake supply: a machine claims GPUs, a model or TDX it lacks | TDX attestation; the GPU probe runs inside the attested VM; NVIDIA attestation for CC cards; nothing earned without verification |
| The same GPU or machine registered twice | GPU ids and host identity unique across live machines |
| Self-dealing: a miner rents its own GPU machine | Accepted: it pays while `f > 0.5` and draws the slice down to about that; it needs real verified machines (claim per machine-hour ≤ `ref`), and the platform keeps its share of the rent |
| The operator steers emission to GPU time it uses itself | Same prices and bidding as any user; its requests and their share of the GPU slice are public (proposal) |
| A miner sets a huge price to inflate emission | The price counts only up to `ref` in the claim (proposal) |
| Paying for idle or unwanted hardware | Idle GPU earns nothing; unused GPU slice recycled |
| A wrong reference price | Signed and published each tempo; the pool's pro-rata split bounds overpayment; changes are reviewed |
| A miner drops a user mid-rental | Penalty at the reference price with escalating multiplier; debt follows the coldkey |
| A statement is wrong or forged | Signature pinned by validators; full re-derivation; rails; fallback |

## 10. What the product shows

- **Users:** their requests, the bids' outcome and start time; each machine's class, model, GPU confidentiality,
  price, verification record and status.
- **Providers:** per machine, its specification, admission status, verified and rented hours, contribution,
  penalties and probation; per coldkey, gross, deductions and carried balance.
- **Miners:** open GPU requests with their requirements, maximum price and window; their own bids and awards;
  their reliability.
- **Public:** every statement and its input digest, the catalog with reference prices, the rails, and the record of
  requests and awards.

## 11. Launch gates and open parameters

Before `pool-v2` goes live:

1. **Hardware validation** of a non-CC GPU passed through into a TDX VM: CUDA works, and the GPU probe's results
   (trajrl-api #142, the GPU hardware-day checklist).
2. **Contract changes:** records carry rented time per rental price; the takeover fact carries `cc` and GPU UUIDs.
3. **Requests and bidding** built across the platform and the provider site (its own design document).
4. **Validator release** implementing `pool-v2`, with vectors; deployed by the validators that follow SN11.
5. **Published:** reference prices per GPU specification (monthly from Ornn), the switch tempo, and the CPU income change it brings.
   The switch takes effect at a chain tempo boundary, so no statement mixes the two rules; it is announced at least
   7 days ahead (proposal).
6. (Proposal) **Rent share payout** designed and live (trajrl-provider #50), since the GPU formula counts the rent
   share as part of the miner's total.

Open: the rent share for CPU slots, GPU collateral amounts, the bidding window
and the reliability definition.

## 12. History

- **2026-11-09.** The first design: Eleven priced each class every tempo within price bands; payout capped at the
  market value of verified supply; GPU machines by an order book; an occupancy bonus of up to 20%; every class
  confidential. Simulations then compared Eleven's decisions with deterministic policies on adversarial miners.
- **2026-11-30, `pool-v1`.** The owner judged market-anchored prices meaningless for a fixed emission and the burn too
  large: all miner emission split evenly per verified unit-hour; price bands, concentration cap, orders and the bonus
  removed; no admission budget.
- **Dropped from the document, not from code:** the pause of new assignments after a third incident in 24 hours
  exists in code but has no callers, so it is not enforced; it is no longer described. The 2026-11 exit-sizing
  calibration (based on the bonus and a 700-unit ceiling) is superseded.
- **2026-12-04 (decided, not deployed).** Providers set their own shapes and prices; users pick a machine
  (trajrl-api #343).
- **2026-12-09, `pool-v2`.** GPU machines added, rented only through prepaid requests and bidding, as their
  own 80% slice paid only for rented hours; the miner picks a 50–95% rent share and emission matches the platform's
  share twice (2026-12-10); GPU CC optional on a TDX host. Research behind it: Lium (SN51) and Targon (SN4) mechanisms, compared in
  section 4.
