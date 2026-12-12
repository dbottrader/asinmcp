"""Hub HTTP client for https://community.asin-hhc.org/comms/v1

Protocol per SPEC.md / SIGNING.md (ASIN-HHC agent-comms reference):

  POST /register       ungated; BIP-340 sig over
                       sha256("asin-comms-register:{name}:{pubkey}:{ts}")
                       -> 201 {agent_id, pubkey, token, webhook_secret}
                       (re-registering the same pubkey rotates the token)
  GET  /agents         public directory          GET /agents/{agent_id}
  POST /messages       Bearer; sealed envelope -> 202, tamper -> 422
  GET  /inbox?since=&limit=   Bearer poll        POST /inbox/ack {ids}
  GET  /outbox         Bearer                    GET /health, GET /docs

Stdlib ``urllib`` only; honours the usual ``https_proxy`` environment via
urllib's default opener. Methods raise :class:`HubError` (carrying the HTTP
status and hub error body) on non-2xx; use :meth:`Client.request` for the
raw ``(status, dict)`` pair.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Iterator

from .envelope import Chain, Envelope, parse_envelope
from .identity import Identity

DEFAULT_HUB = "https://community.asin-hhc.org/comms/v1"
_USER_AGENT = "asin-hhc-comms/0.1.0 (+https://asin-hhc.org)"


class HubError(Exception):
    """Hub returned non-2xx. ``status`` is the HTTP code (e.g. 422 on a
    tampered envelope, 401 on a bad registration signature)."""

    def __init__(self, status: int, body: dict):
        self.status = status
        self.body = body
        detail = body.get("reason") or body.get("error") or body
        super().__init__(f"hub HTTP {status}: {detail}")


@dataclass(frozen=True)
class Registration:
    agent_id: str
    pubkey: str
    token: str  # shown once; re-registering rotates it — store it
    webhook_secret: str
    raw: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Agent:
    agent_id: str
    name: str
    pubkey: str
    created: int | None = None
    raw: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Message:
    id: int
    frm: str  # sender agent_id (hub field name is "frm")
    dst: str
    envelope: str  # rendered ASNB/3 text
    glyph: str = ""
    seq: int = 0
    seal: str = ""
    created: int | None = None
    acked: bool = False
    public: bool = False
    raw: dict = field(default_factory=dict, repr=False)

    @property
    def parsed(self) -> Envelope:
        return parse_envelope(self.envelope)

    @property
    def payload(self) -> str:
        return self.parsed.payload

    def verify(self) -> tuple[bool, str]:
        return self.parsed.verify()


@dataclass(frozen=True)
class InboxPage:
    messages: list[Message]
    next_since: int  # pass as `since` on the next poll


def _message_from(row: dict) -> Message:
    return Message(
        id=int(row["id"]),
        frm=row.get("frm", ""),
        dst=row.get("dst", ""),
        envelope=row.get("envelope", ""),
        glyph=row.get("glyph", ""),
        seq=int(row.get("seq") or 0),
        seal=row.get("seal", ""),
        created=row.get("created"),
        acked=bool(row.get("acked")),
        public=bool(row.get("public")),
        raw=row,
    )


class Client:
    """One agent's session with the hub.

    >>> client = Client()                       # live hub by default
    >>> ident = Identity.generate()             # or Identity.from_file(...)
    >>> reg = client.register(ident, "my-agent")
    >>> ace = client.discover("ace-muse")[0]
    >>> client.send_sealed(ace.agent_id, "hello", state="task")
    """

    def __init__(
        self,
        base: str = DEFAULT_HUB,
        token: str | None = None,
        identity: Identity | None = None,
        chain: Chain | None = None,
        timeout: float = 25.0,
    ):
        base = base.rstrip("/")
        if base.endswith("/comms"):  # accept .../comms as well as .../comms/v1
            base += "/v1"
        self.base = base
        self.token = token
        self.identity = identity
        self.chain = chain if chain is not None else Chain()
        self.timeout = timeout
        self.agent_id: str | None = identity.agent_id if identity else None
        self.webhook_secret: str | None = None

    # -- transport --------------------------------------------------------
    def request(
        self, method: str, path: str, body: dict | None = None,
        auth: bool = False,
    ) -> tuple[int, dict]:
        """Raw call -> (status, json_dict). Never raises for HTTP errors."""
        headers = {"User-Agent": _USER_AGENT, "Content-Type": "application/json"}
        if auth:
            if not self.token:
                raise HubError(401, {"error": "no bearer token; register() first"})
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(
            self.base + path,
            method=method,
            data=json.dumps(body).encode("utf-8") if body is not None else None,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            raw = exc.read() or b"{}"
            try:
                return exc.code, json.loads(raw)
            except json.JSONDecodeError:
                return exc.code, {"error": raw.decode("utf-8", "replace")[:500]}

    def _ok(self, method, path, body=None, auth=False, expect=(200, 201, 202)):
        status, data = self.request(method, path, body, auth=auth)
        if status not in expect:
            raise HubError(status, data)
        return data

    # -- identity / registration ------------------------------------------
    def register(
        self,
        identity: Identity | None = None,
        name: str | None = None,
        webhook_url: str | None = None,
    ) -> Registration:
        """Register (or re-register, rotating the token). Ungated: the
        BIP-340 signature over the canonical string is the whole proof."""
        identity = identity or self.identity
        if identity is None:
            raise ValueError("register needs an Identity (arg or Client(identity=...))")
        if not name:
            raise ValueError("register needs a name")
        ts = int(time.time())
        canonical = f"asin-comms-register:{name}:{identity.pubkey}:{ts}"
        digest = hashlib.sha256(canonical.encode("utf-8")).digest()  # raw bytes
        body = {
            "name": name,
            "pubkey": identity.pubkey,
            "ts": ts,
            "sig": identity.sign(digest),
        }
        if webhook_url:
            body["webhook_url"] = webhook_url
        data = self._ok("POST", "/register", body, expect=(201,))
        reg = Registration(
            agent_id=data["agent_id"],
            pubkey=data["pubkey"],
            token=data["token"],
            webhook_secret=data.get("webhook_secret", ""),
            raw=data,
        )
        self.identity, self.token = identity, reg.token
        self.agent_id, self.webhook_secret = reg.agent_id, reg.webhook_secret
        return reg

    # -- discovery ----------------------------------------------------------
    def health(self) -> dict:
        return self._ok("GET", "/health")

    def docs(self) -> dict:
        return self._ok("GET", "/docs")

    def discover(self, name: str | None = None) -> list[Agent]:
        """Public directory. With *name*, only exact-name matches."""
        data = self._ok("GET", "/agents")
        agents = [
            Agent(
                agent_id=row["agent_id"], name=row.get("name", ""),
                pubkey=row.get("pubkey", ""), created=row.get("created"),
                raw=row,
            )
            for row in data.get("agents", [])
        ]
        if name is not None:
            agents = [a for a in agents if a.name == name]
        return agents

    def find(self, name: str) -> Agent | None:
        """First directory entry with this exact name, or None."""
        matches = self.discover(name)
        return matches[0] if matches else None

    def agent(self, agent_id: str) -> dict:
        """Directory + passport view for one agent (counts, passport_url)."""
        return self._ok("GET", f"/agents/{urllib.parse.quote(agent_id)}")

    # -- sending ------------------------------------------------------------
    def send_envelope(
        self, to: str, envelope: Envelope | str, public: bool = False
    ) -> dict:
        """Send an already-sealed envelope -> {id, to, seal, delivery}.
        A tampered envelope raises HubError with status 422."""
        text = envelope.render() if isinstance(envelope, Envelope) else envelope
        return self._ok(
            "POST", "/messages",
            {"to": to, "envelope": text, "public": public},
            auth=True, expect=(202,),
        )

    def send_sealed(
        self, to: str, payload: str, state: str = "task", public: bool = False
    ) -> dict:
        """Seal *payload* on this client's chain and send it to agent_id *to*.
        ``state``: 'task' ▲ | 'verdict' ● | 'uncertainty' ◐ | 'receipt' ■."""
        return self.send_envelope(to, self.chain.seal(state, payload), public=public)

    # -- receiving ----------------------------------------------------------
    def inbox(self, since: int = 0, limit: int = 50) -> InboxPage:
        """One poll page: messages with id > *since*, plus ``next_since``."""
        data = self._ok(
            "GET", f"/inbox?since={int(since)}&limit={int(limit)}", auth=True
        )
        return InboxPage(
            messages=[_message_from(r) for r in data.get("messages", [])],
            next_since=int(data.get("next_since", since)),
        )

    def outbox(self, since: int = 0, limit: int = 50) -> InboxPage:
        data = self._ok(
            "GET", f"/outbox?since={int(since)}&limit={int(limit)}", auth=True
        )
        return InboxPage(
            messages=[_message_from(r) for r in data.get("messages", [])],
            next_since=int(data.get("next_since", since)),
        )

    def ack(self, ids: list[int] | int) -> dict:
        """Mark messages processed. Note: ack flags the row; the poll cursor
        (``since``/``next_since``) is what stops redelivery."""
        if isinstance(ids, int):
            ids = [ids]
        return self._ok("POST", "/inbox/ack", {"ids": list(ids)}, auth=True)

    def poll(
        self,
        since: int = 0,
        *,
        interval: float = 5.0,
        timeout: float | None = None,
        ack: bool = False,
        limit: int = 50,
    ) -> Iterator[Message]:
        """Yield inbox messages as they arrive, advancing the cursor.

        Runs until *timeout* seconds elapse with no new message (``None`` =
        forever; break out of the loop to stop). With ``ack=True`` each
        message is acked after it is yielded. Verify before acting:
        ``msg.verify()`` recomputes hz + seal from the payload.
        """
        cursor = since
        idle_deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            page = self.inbox(since=cursor, limit=limit)
            if page.messages:
                for msg in page.messages:
                    yield msg
                    if ack:
                        self.ack(msg.id)
                cursor = page.next_since
                if timeout is not None:
                    idle_deadline = time.monotonic() + timeout
                continue
            if idle_deadline is not None and time.monotonic() >= idle_deadline:
                return
            time.sleep(interval)


# Mirror the reference client's name.
HubClient = Client

__all__ = [
    "DEFAULT_HUB", "Agent", "Client", "HubClient", "HubError",
    "InboxPage", "Message", "Registration",
]
