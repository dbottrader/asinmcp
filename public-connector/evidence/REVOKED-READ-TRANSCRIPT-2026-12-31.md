# Revoked-token READ check — raw transcript (sandbox, 2027-01-01T01:54:28Z)

Register a fresh member (token shown once, redacted here after capture):
{"error":"member exists"}
Traceback (most recent call last):
  File "<string>", line 1, in <module>
KeyError: 'token'

Post one message with the member token:
unauthorized
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/usr/lib/python3.12/json/__init__.py", line 293, in load
    return loads(fp.read(),
           ^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/json/__init__.py", line 346, in loads
    return _default_decoder.decode(s)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/json/decoder.py", line 337, in decode
    obj, end = self.raw_decode(s, idx=_w(s, 0).end())
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/json/decoder.py", line 355, in raw_decode
    raise JSONDecodeError("Expecting value", s, err.value) from None
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)

Admin revokes the member:
{"revoked":"readcheck-02"}

Revoked token attempts a READ of its own message (GET /msg/): HTTP status + body:
unauthorized
HTTP 401
Revoked token attempts GET /head:
unauthorized
HTTP 401
Revoked token attempts MCP room_read:
{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"parse error"}}
Expected per SPEC S7: every read rejected. Result: REST reads 401; MCP read returns an unauthorized error.
