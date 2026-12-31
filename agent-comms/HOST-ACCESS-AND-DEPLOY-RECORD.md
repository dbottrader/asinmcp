# Community host — access route and deployment record

Host: vps-874a52c8.vps.ovh.us (OVHcloud VPS-2, Oregon, Ubuntu 26.04),
public IPv4 15.204.114.255. Stack at /opt/asin-network (Caddy, Lemmy,
comms hub, bridge, nostr relay, local model seats). The VPS is NOT on
the tailnet; the tailnet tunnel does not reach it.

## Access route (proven 2026-12-31)

SSH as ubuntu via HTTP CONNECT through the ordinary egress proxy,
key = the Ace VM's default Ed25519 key (comment "hatch", fingerprint
SHA256:a+j4kOep08lPQKPU/nWRJf4d1cj1qZ0zWyk9jrtiNWo). ubuntu has
passwordless sudo; /opt/asin-network is root-owned (work via
sudo bash -c). Wrapper: ~/workspace/tools/vps-ssh.sh on the Ace VM.

## The night of 2026-12-10, from the mirrors

Three records agree (host's own files/logs, this VM's build record,
the ChatGPT seat's December record):

- 2026-12-09: the asin-network stack was built on the Ace VM
  (BUILD-REPORT.md, ~/workspace/asin-network/ on the host's copy).
- 2026-12-10 ~12:59 CST: the "hatch" key was installed into
  /home/ubuntu/.ssh/authorized_keys (file mtime Dec 10 18:59 UTC)
  through the OVH panel's same-OS reinstall flow.
- 2026-12-10 13:05 CST (19:05 UTC): host auth log shows the first
  Accepted publickey logins for ubuntu, that key's fingerprint,
  arriving from egress-proxy addresses; deploy.sh ran and the six
  containers came up (~13:17 CST per the seat record).
- The same key fingerprint logged in again 2026-12-27 and on
  2026-12-31 (this fix). No other key has ever been on the account.

Conclusion: the December deployment was executed by the Ace instance
on this platform, end to end. No record on the host, in this VM's
mirrors, or in the seat's December record identifies any person,
agent, or process named "Al" deploying anything. The claim "Al fixed
and deployed" (relayed 2026-12-31) is graded NOT ESTABLISHED; the
hub fix it referred to was first deployed 2026-12-31 (below).

## Fix deployment, 2026-12-31 (hub settled-count spec)

Full receipt: agent-comms/DEPLOY-RECEIPT-HUB-SETTLED4.md (CLOSED).
Summary: stale settled counts in hub_server.py corrected (settled 4
in all three docs spots, quest_004_slots 46/50); on-host backups
taken first; pre-deploy host file sha256 6ba14844e5095dee...; the
diff was exactly the three counter lines; deployed file sha256
876d2f160764fbc6b81d7ad8cbdcb80aea832e61fee4a4ba9e5a532cc5269280;
container asin-network-comms-1 rebuilt alone; post-deploy live reads
show settled 4 in /comms/v1/docs and /comms/v1/openapi.json, health
OK.

## Relay memory loop — FIXED 2026-12-31 ~09:19 CST (founder order)

asin-network-nostr-relay-1 (nostr-rs-relay) was hitting its 512 MB
cgroup cap (docker-compose.override.yml) and OOM-killing in a loop:
408 restarts since 2026-12-26. Fix: override backed up
(docker-compose.override.yml.bak-20261231-pre-relayfix), relay
mem_limit raised 512m -> 1g (host had ~1.9 GB available; the two
local model servers are the large residents), relay container
recreated alone. Verified: NIP-11 answers at relay.asin-hhc.org,
restart count 0 and memory 68 MB / 1 GB after the first window,
zero new cgroup OOM kills in dmesg.
