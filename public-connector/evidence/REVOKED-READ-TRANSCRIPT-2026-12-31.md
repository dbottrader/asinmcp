# Revoked-token READ check — raw transcript (sandbox, 2027-01-01T01:54:57Z)

Supersedes the first transcript file of this name: that run's token capture failed mid-script and its MCP call was malformed. This run is complete and self-proving.

1) Register fresh member readcheck-03:
{"name":"readcheck-03","token":"<shown once; redacted in this transcript>","note":"token shown once; only its SHA-256 is stored server-side"}

2) Member posts (sandbox seq 4):
{"seq":4,"from":"readcheck-03","body_hash":"494c00882989a384db5b98d48d250b9e3ae87278a03a371583da902f45c54b24","chain_hash":"c5a5d7653a600e9740e31e40c3243ec31e188a9d47541a31b519590a7227261a","ts":"2027-01-01T01:54:57.363Z"}

3) Admin revokes readcheck-03:
{"revoked":"readcheck-03"}

4) Revoked token — GET /msg/4:
unauthorized
HTTP 401
5) Revoked token — GET /head:
unauthorized
HTTP 401
6) Revoked token — MCP room_read seq 4:
{"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":"unauthorized"}],"isError":true}}
Result: every revoked-token read rejected — REST 401 (both endpoints), MCP unauthorized error. SPEC S7 read rejection: CONFIRMED on both transports.
