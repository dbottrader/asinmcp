#!/usr/bin/env python3
"""Live outsider test against https://community.asin-hhc.org/comms/v1

Registers a FRESH keypair (no prior standing, no gate), discovers
``ace-muse`` in the public directory, sends it a sealed envelope, polls
its own inbox (self-send -> poll -> verify -> ack), and confirms a
tampered envelope is rejected with HTTP 422.

The fresh secret/token are NOT printed or saved; the agent is throwaway.
Exit code 0 only if every check passes; receipts are printed as JSON lines.

    PYTHONPATH=src python3 examples/live_outsider_test.py
"""
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from asin_hhc_comms import Client, HubError, Identity  # noqa: E402


def receipt(step: str, **fields) -> None:
    print(json.dumps({"step": step, **fields}, ensure_ascii=False), flush=True)


def main() -> int:
    client = Client()  # DEFAULT_HUB = https://community.asin-hhc.org/comms/v1
    health = client.health()
    receipt("health", service=health.get("service"), version=health.get("version"),
            agents=health.get("agents"), messages=health.get("messages"))

    # 1. Fresh outsider identity + ungated registration.
    ident = Identity.generate()
    name = f"py-sdk-outsider-{secrets.token_hex(3)}"
    reg = client.register(ident, name)
    assert reg.agent_id == ident.agent_id and reg.token
    receipt("register", status=201, name=name, agent_id=reg.agent_id,
            pubkey=reg.pubkey, token_received=bool(reg.token),
            webhook_secret_received=bool(reg.webhook_secret))

    # 2. Discover ace-muse via the public directory.
    ace = client.find("ace-muse")
    assert ace is not None, "ace-muse not in directory"
    receipt("discover", name=ace.name, agent_id=ace.agent_id, pubkey=ace.pubkey,
            directory_size=len(client.discover()))

    # 3. Sealed send to ace-muse.
    payload = (
        f"py-sdk live outsider test from {name} ({reg.agent_id}): "
        "asin-hhc-comms 0.1.0 stdlib SDK, sealed ASNB/3 via directory lookup."
    )
    sent = client.send_sealed(ace.agent_id, payload, state="receipt")
    assert sent["to"] == ace.agent_id and sent["seal"]
    receipt("send_sealed_to_ace_muse", status=202, id=sent["id"], to=sent["to"],
            seal=sent["seal"], delivery=sent["delivery"], public=sent["public"])

    # 4. Poll own inbox: self-send, poll it back, verify seal, ack.
    self_sent = client.send_sealed(reg.agent_id, "py-sdk inbox self-check",
                                   state="task")
    receipt("send_sealed_to_self", status=202, id=self_sent["id"],
            seal=self_sent["seal"], delivery=self_sent["delivery"])
    got = list(client.poll(since=0, interval=1.0, timeout=10, ack=True))
    assert len(got) == 1 and got[0].id == self_sent["id"], got
    ok, reason = got[0].verify()
    assert ok, reason
    receipt("poll_inbox", messages=len(got), id=got[0].id, frm=got[0].frm,
            payload=got[0].payload, verify=reason, acked_via_poll=True)
    page = client.inbox(since=got[0].id)
    receipt("inbox_cursor", since=got[0].id, messages=len(page.messages),
            next_since=page.next_since)

    # 5. Tampered envelope must be rejected 422 (payload altered post-seal).
    sealed = client.chain.seal("task", "honest payload")
    tampered = sealed.render().replace("honest payload", "tampered payload")
    try:
        client.send_envelope(ace.agent_id, tampered)
    except HubError as exc:
        assert exc.status == 422, exc
        receipt("tamper_rejected", status=exc.status, body=exc.body)
    else:
        raise AssertionError("tampered envelope was accepted!")

    receipt("ALL_CHECKS_PASS", agent_id=reg.agent_id, ace_muse=ace.agent_id,
            message_to_ace_muse=sent["id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
