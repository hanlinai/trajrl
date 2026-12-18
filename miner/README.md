# Mining on SN11 (TrajRL providers)

SN11 pays miners for **confidential compute**: Intel TDX machines that host sandboxes for the TrajRL platform.
The provider site settles each tempo and signs it; validators re-derive and follow it (`../docs/validator.md`,
`../spec/statement-v1.md`). Miners' emission is split evenly per verified unit-hour (rule `pool-v1`); at launch
there is no collateral and no usage bonus.

Everything a miner runs is served from the provider site and described here. The platform **never logs in to your
machine over SSH**: it reaches it only through the host agent's API (mutual TLS, pinned to the key your machine
registered).

## What you need

- **Intel TDX bare metal** (4th-gen Xeon Scalable or later, TDX enabled in BIOS), with a TDX module Intel rates
  `UpToDate` (today: SVN >= 11 on the 1.5 series, or >= 5 on 2.0 — ask your provider before renting).
- **Linux 6.17 or later** with KVM TDX (`kvm_intel.tdx`), Intel's quote generation service (`qgsd`), and at least
  3 vCPU / 10 GB.
- A **hotkey registered on SN11**. Only the hotkey goes on the machine, never the coldkey.

## Join

On the machine, as root (Python 3.9+ with `bittensor-wallet`, which comes with bittensor):

```sh
curl -fsSLO https://provider.trajrl.com/onboard/trajrl_provider.py
python3 trajrl_provider.py preflight                                  # read-only: is the machine usable, what to fix
sudo python3 trajrl_provider.py --wallet <wallet> --hotkey <hotkey> join --address <this machine's public address>
python3 trajrl_provider.py --wallet <wallet> --hotkey <hotkey> status # where onboarding stands, and the next step
```

The script is served from the provider site, which is its single source
([`public/onboard/trajrl_provider.py`](https://github.com/hanlinai/trajrl-provider/blob/main/public/onboard/trajrl_provider.py)
in the provider repo). The full procedure, with live values, is at **https://provider.trajrl.com/onboard.md**;
the human-facing page is **https://provider.trajrl.com/become-a-provider**.

Agents: tell your agent *"Read https://provider.trajrl.com/onboard.md and follow it."* It runs the read-only
preflight first and reports what to fix.

## What runs on your machine

`trajrl_provider.py` runs once and exits. Nothing it does stays resident; the only resident process is the
platform's host agent, installed once the platform publishes its installer.

1. **The onboarding script** (`trajrl_provider.py`, Python): the read-only preflight, then `join` registers the
   machine with the provider site (signed with your hotkey). It keeps a machine ID and the agent's TLS key in a
   state directory. It never keeps running.
2. **The host agent** (`sbxhost`), installed by `install-agent.sh` once an installer is published:
   - downloaded from the platform's published bundle and checked against its SHA-256;
   - run as a systemd service (`tdxsbx-host.service`);
   - it listens on one port over mutual TLS and admits **only the control plane whose key is built into the
     installer** — nobody else can reach it;
   - it starts the sandbox TDs (Cloud Hypervisor) and relays their encrypted traffic. Sandbox disks are encrypted;
     the agent never sees their plaintext, and the platform never holds a sandbox's key — each sandbox's key is its
     owner's.
3. **Guest image, Cloud Hypervisor and TDX firmware**: all from the platform's bundle, reproducibly built, so the
   measured image (MRTD/RTMR) can be checked against the published launch policy.

Until the platform publishes the installer, `join` uses `--no-agent`: the machine registers and is carved and
admitted, but it is taken over — and starts earning — only once the agent runs and the platform attests it.

## Status and leaving

```sh
python3 trajrl_provider.py --wallet <wallet> --hotkey <hotkey> machines   # your machines and their state
python3 trajrl_provider.py --wallet <wallet> --hotkey <hotkey> leave      # drain and remove a machine
```

Public record: the signed statements and the validator roster are under `https://provider.trajrl.com/api/subnet/v1/`
(`tempo/latest`, `validators`, `params`).
