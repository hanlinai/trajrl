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
machines and set their own prices; users pick a machine and pay. **SN11 pays GPU emission only for hours a user
actually rents**, so supply follows demand instead of emission paying for idle cards. Every tempo the provider site
computes one allocation statement from verified records and signs it; every validator re-derives it exactly, checks
it against published rails, and only then submits weights.

## For miners and validators, in six lines

- **Two slices.** Each tempo the miners' emission is split **80% GPU, 20% CPU**.
- **CPU sandboxes** share their 20% evenly per verified unit-hour, idle or not.
- **GPU machines** earn only while rented: rent share plus emission make up `min(your price, reference price)` per
  hour. An idle GPU machine earns nothing.
- **Unused GPU emission is recycled**, not spread over whatever exists.
- **Penalties** for faults while a user depends on you; debt follows the coldkey. Collateral is 0 at launch.
- **Everything is recomputable.** The statement, its inputs and the rails are public; validators re-derive every
  number before submitting weights.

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
| **GPU machine** (`tdx.gpu.<model>x<gpus>`) | A whole machine: all its GPUs passed through into one TDX VM, rented by one user | As the sandbox, plus a GPU probe inside the attested VM (below); NVIDIA attestation of each GPU when the GPUs are in confidential-computing (CC) mode | **Decided** |
| **Sealed judge** | A TDX machine that runs hidden tests and returns a signed score | TDX attestation; seed committed before the run and revealed after | Prototype |

**Every machine runs on an attested TDX host.** The host CPU, memory and disk are confidential in every class. GPU
confidentiality depends on the card:

- **CC mode** (Hopper, Blackwell with CC enabled): GPU memory and host–GPU traffic are protected too. Shown to users as
  *fully confidential*.
- **No CC** (for example 4090, 5090, A100, RTX PRO 6000 without CC): the host can observe GPU memory and PCIe traffic.
  Shown to users as *CPU confidential, GPU not*.

Both are admitted, as one specification and one price per model and GPU count. Machines without TDX (a bare-metal
tier with SN11's own OS) are a later phase.

**GPU probe for cards without CC (Decided).** There is no NVIDIA evidence to check, so the admission probe runs inside
the attested VM, where the miner cannot change it. It reads each GPU's UUID, model, compute capability and SM count
through the driver, and runs a matrix multiplication on all declared GPUs at once, comparing throughput, compute
capability and SM count with the model's expected values. The machine's GPU UUIDs (UEIDs for CC cards) are unique
across live machines: a GPU held by another machine refuses the new one, as a duplicate host identity does.

A new GPU model enters the catalog as *planned* when the first machine is taken over. Its machines wait in admission
until the operator publishes its reference price; then it is live.

### The market: providers set prices, users pick (Decided)

- A provider declares what it rents out and at what price: CPU slots of its own shape, or a GPU machine whole
  (trajrl-api #337, trajrl-provider #49).
- Users pick from one list of machines and pay the provider's price, from a prepaid balance.
- **A share of the rent goes to the miner: 50% at launch for GPU machines.** How it is paid out (currency, schedule)
  is a separate design (trajrl-provider #50); whether CPU slots get a rent share is open there.
- A miner may rent its own machine. It is not detected and not forbidden; the GPU formula makes it at best break-even
  (section 3).

Until #337 is deployed, sandboxes use the platform's sizes and prices and CPU earning is unchanged.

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
the tempo gets half a share. The whole CPU slice is paid whenever any CPU supply exists. Occupancy does not change a
CPU unit's share.

### GPU slice: rented hours only, one pool weighted by price

Each GPU specification has a **reference price** `ref`: the market price of the whole machine per hour, set by the
operator and signed. For each verified hour a machine is rented at price `p`, with rent share `s` (50%):

```text
the miner's total for the hour = min(p, ref)
  paid as  rent share  s × p                         (from the user's rent)
      and  emission    max(0, min(p, ref) − s × p)   (the machine's claim on the GPU slice)
```

An idle hour claims nothing. All claims share one pool, the GPU slice:

- if the claims fit, each is paid in full and the rest of the GPU slice is **recycled**;
- if they exceed it, the slice is split **in proportion to the claims**.

The recycled remainder never flows to the CPU slice. Early on, with few rentals, most of the GPU slice is recycled.

**Properties.**
- **Demand steers supply.** Emission flows to the machines users rent, in proportion to their reference price. A model
  nobody rents earns nothing, so miners add the machines users want. Nobody has to tune per-model quotas.
- **Your price can lower your emission, never raise it.** Above `ref` the emission stops growing; above `ref / s` it is
  zero, and anything you earn above that comes from real users' rent.
- **Self-rental cannot make money.** Renting your own machine at `p` costs `p` and returns at most `min(p, ref) ≤ p`
  (less when the pool is split pro rata). An idle machine and a self-rented one are both at zero gain.
- **Cheap rentals earn little, by choice.** A miner who prices low gets a low total; there is no floor.
- **Rent stretches emission.** Users pay part of every rented hour, so the same slice covers more rented machines than
  if emission paid all of it.

### Worked example

Tempo 26813 (2026-12-09): 148.01 α at $1.41, about $174 an hour of miner emission over about 2,400 CPU units.

| | Today (`pool-v1`) | Under `pool-v2` |
|---|---|---|
| GPU slice | — | $139/h |
| CPU slice | $174/h | $35/h |
| CPU price per unit-hour | $0.072 | $0.0145 |

Reference prices `h100x8` $16/h, `b300x8` $48/h; rent share 50%:

| Machine this hour | Rent share | Emission claim | Miner total |
|---|---:|---:|---:|
| H100x8, idle | — | $0 | $0 |
| B300x8, rented at $40/h | $20 | min(40, 48) − 20 = $20 | $40 |
| B300x8, rented at $60/h | $30 | min(60, 48) − 30 = $18 | $48 |
| B300x8, self-rented at $48/h | $24 | $24 | $48 back for $48 paid: 0 |

Claims $38 ≤ $139: paid in full, $101 recycled. If rented machines claimed $278/h, each claim would be paid half.

### Why each rule

| Rule | Why |
|---|---|
| GPU gets 80% | GPU machines are what self-improvement loops lack and what SN11 is built to supply. One 8×H100 is about $16/h, 9% of today's emission: GPU cannot be an afterthought in the CPU pool. |
| Idle GPU earns nothing | Idle GPUs are expensive. Paying for them buys capacity nobody uses and rewards hardware users do not want. |
| One pool, weighted by reference price | Rentals already say which models users need. Weighting by price keeps an H100 hour and a B300 hour comparable without per-model budgets to tune. |
| `min(p, ref)` with the rent share inside it | A miner cannot multiply emission by its own price, and rent does not stack on emission, so self-rental cannot buy emission at a discount. |
| Unused GPU emission is recycled | Spreading emission over whatever exists pays more than the market value of the service. |
| CPU stays an even split | Sandboxes must be ready before users arrive; ready, verified capacity is the service. |
| Debts follow the coldkey | Reliability must be accountable; a new hotkey does not reset it. |
| Native tempo, recomputable statement | Anyone can recompute the result. |

## 4. How SN11's GPU mechanism differs

| | Lium (SN51) | Targon (SN4) | **SN11** |
|---|---|---|---|
| Idle GPU | Paid ~65–80% of market rate, diluted by per-model caps | Paid in full, per-model USD budget | **Paid nothing** |
| Rented GPU | Rent (90–95%) plus a small rented pool | Same as idle | Rent share plus emission top-up, together `min(p, ref)` |
| Who decides which models get paid | Operators tune per-model caps and rates by hand | Operators set target cards and prices per model | **Users, by renting** |
| Isolation | Docker; TDX optional, GPU attestation logged only | TargonOS, TDX/SEV and GPU CC required | TDX required; GPU CC optional and disclosed |
| Weights | One validator; others copy | Validators forward evidence to a closed service | Every validator re-derives a signed statement |

Comparison as of 2026-12-07 source code and public documents.

## 5. The statement, the rails and validators (Live; `pool-v2` Decided)

Every native tempo the provider site computes one **allocation statement** (`spec/statement-v1.md`) and signs it with
the master hotkey. It holds the emission and alpha price, each hotkey's verified supply (and, for GPU, rented time at
each rental's price), penalties, carried balances, the reference prices, the rails, and the resulting weights.
Validators verify the signature, strip every derived field, **re-derive it from the line items**, and check the rails:

| Rail | Rule |
|---|---|
| Integrity | Every derived number equals the re-derivation; weights sum to 65535. |
| Constitution | The rails (`gpu_share_ppm`, `rent_share_ppm`, and the inert bonus fields) equal the pinned values. |
| Catalog only | Supply counts only for live catalog specifications. |
| Rented within verified | A GPU line's rented time cannot exceed its verified time. |
| Payout cap | Total paid is at most the tempo's emission value; the rest goes to the recycle hotkey. |
| No self-payment | Team keys receive nothing. |
| Verified only | A hotkey with no verified supply receives nothing. |
| Continuity | Each coldkey's opening balance equals its previous closing balance. |

If a statement fails any rail, is missing, or carries a rule version the validator does not implement, the validator
does not submit its weights: it resubmits the last vector that landed on chain, or, with none, gives all weight to the
owner (recycle) hotkey (`trajrl_validator/rails.py`, `docs/validator.md`). The statement's `allocation` slot, reserved
for an agent's allocation that must pass the same rails, is empty. Inputs a validator cannot
recompute (alpha price, reference prices, verified intervals and rentals) are signed and published with the statement;
their digest is part of it.

Rule versions: validators accept exactly the rules they implement. During the switch they accept both `pool-v1` and
`pool-v2`; the switch tempo is published in advance.

## 6. Rules for miners

### Admission and units

- **CPU (Live).** A TDX machine is carved into reference units after a preflight; every unit of a live specification is
  admitted, with no capacity budget (`pool-v1`). One host identity per live machine.
- **GPU (Decided).** A GPU machine is one unit of `tdx.gpu.<model>x<gpus>`, rented whole. Its model must be live (that
  is, priced). Its GPU ids must be unique across live machines.
- Units start on probation, which ends 7 days after admission if the unit had no attributable incident.
- Splitting a host must not increase contribution or create overlapping resources.

| State | Contribution and obligations |
|---|---|
| Requested or provisioning | Nothing until admission and verification pass. |
| Ready | CPU: earns its share of the CPU slice. GPU: earns nothing until rented. |
| Serving | CPU: as ready. GPU: earns its rented-hour claim. |
| Faulted | Nothing for unavailable intervals; confirmed user-impacting miner faults add penalties. |
| Suspended | No new assignments; existing service may continue. |
| Draining | Existing obligations finish; then retirement. |
| Retired | Nothing; withdrawal of any collateral is a separate status. |

### Penalties

If you are responsible for an interruption while a user depends on your resource:

- you earn nothing for the interruption;
- a deduction applies: the unit's hourly value × the downtime × the multiplier. The hourly value is the CPU slice's
  price per unit-hour for CPU units, and the specification's reference price for GPU machines;
- the multiplier starts at 2× and doubles per attributable incident within 24 hours, up to 8×. Incidents of one
  machine whose spans overlap are one event.

Penalties offset contribution per coldkey, and any uncovered balance carries forward:

```text
net     = max(0, gross − current penalties − opening balance)
closing = max(0, opening balance + current penalties − gross)
```

All hotkeys under one coldkey share one account. Adding hotkeys, removing machines or going offline does not erase
the balance; an official coldkey swap carries it over. Deductions never debit collateral principal directly.

**Fault evidence.** An incident starts at evidence-supported unavailability and ends at valid restoration of the
user's environment and data, or at the user's release. An empty replacement is not a restoration. Platform-caused
delays and shared provider or validator failures are not miner faults. Idle downtime stops contribution without a user
incident. Each deduction is identified by incident, resource, coldkey and source tempo, persisted so retries do not
apply it twice; late evidence belongs to its source tempo.

### Collateral

**At launch the collateral per unit is 0.** Units activate once verified; penalties are carried as debt against the
coldkey's future contribution. When a non-zero amount is published (in advance, with time to lock it):

```text
required collateral = Σ admitted units × collateral per unit (× coefficient)
release             = min(max(0, L − F), k × E)
```

for locked alpha `L`, the miner-set floor `F`, the entry's release ratio `k` and emission `E` that triggers release.
Collateral is checked per hotkey; a sibling hotkey's funds do not count. Normal operation requires `L ≥ R` and
`F ≥ R` for the current requirement `R`. If coverage falls short without an approved exit, new assignments stop and
affected contribution stops until it recovers; existing users are protected. GPU machines will carry higher amounts.

### Tempo

A tempo is the subnet's native accounting cycle (360 blocks, about 72 minutes). Service is recorded in timestamped
seconds, split at confirmed tempo boundaries; windows include their start and exclude the next boundary. A unit
admitted mid-tempo earns only its verified time. Contribution and penalties are finalized after the tempo ends;
weights are submitted after finalization and take effect with the chain's activation delay.

### Weights

A coldkey's net contribution is allocated to its hotkeys in proportion to their gross, including unregistered hotkeys
in the denominator; their share stays unallocated and is recycled. Weights are the exact shares floored to integers
summing to 65535, the remainder distributed by largest fractional part, ties by UID. Zero emission sends every weight
to the recycle hotkey.

### Retiring machines

1. Request retirement. The platform stops assigning new users to the machine.
2. Finish existing service. Once cleared, shutting down incurs no penalty.
3. If collateral is locked, lower your floor with your coldkey; eligible collateral unlocks as emission arrives.

Shutdown clearance is not withdrawal: with no emission, unreleased collateral stays locked. Debt stays with the
coldkey.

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
| Self-dealing: a miner rents its own GPU machine | `min(p, ref)` total with the rent share inside it: never a gain |
| A miner sets a huge price to inflate emission | Emission is capped at `ref − s × p` and falls to 0 above `ref / s` |
| Paying for idle or unwanted hardware | Idle GPU earns nothing; unused GPU slice recycled |
| A wrong reference price | Signed and published each tempo; the pool's pro-rata split bounds overpayment; changes are reviewed |
| A miner drops a user mid-rental | Penalty at the reference price with escalating multiplier; debt follows the coldkey |
| A statement is wrong or forged | Signature pinned by validators; full re-derivation; rails; fallback |

## 10. What the product shows

- **Users:** each machine's class, model, GPU confidentiality, price, verification record and status.
- **Providers:** per machine, its specification, admission status, verified and rented hours, contribution,
  penalties and probation; per coldkey, gross, deductions and carried balance.
- **Public:** every statement, its inputs and digest, the catalog with reference prices, and the rails.

## 11. Launch gates and open parameters

Before `pool-v2` goes live:

1. **Hardware validation** of a non-CC GPU passed through into a TDX VM: CUDA works, and the GPU probe's results
   (trajrl-api #142).
2. **Contract changes:** records carry rented time per rental price; the takeover fact carries `cc` and GPU UUIDs.
3. **Validator release** implementing `pool-v2`, with vectors; deployed by the validators that follow SN11.
4. **Published:** reference prices per GPU specification, the switch tempo, and the CPU income change it brings.
5. **Rent share payout** designed and live (trajrl-provider #50).

Open: reference prices, the switch tempo, the rent share for CPU slots, GPU collateral amounts.

## 12. History

- **2026-11-09.** The first design: Eleven priced each class every tempo within price bands; payout capped at the
  market value of verified supply; GPU machines by an order book; an occupancy bonus of up to 20%; every class
  confidential. Simulations then compared Eleven's decisions with deterministic policies on adversarial miners.
- **2026-11-30, `pool-v1`.** The owner judged market-anchored prices meaningless for a fixed emission and the burn too
  large: all miner emission split evenly per verified unit-hour; price bands, concentration cap, orders and the bonus
  removed; no admission budget.
- **2026-12-04.** Providers set their own shapes and prices; users pick a machine (trajrl-api #343).
- **2026-12-09, `pool-v2`.** GPU machines added, as their own 80% slice paid only for rented hours, with a 50% rent
  share; GPU CC optional on a TDX host. Research behind it: Lium (SN51) and Targon (SN4) mechanisms, compared in
  section 4.
