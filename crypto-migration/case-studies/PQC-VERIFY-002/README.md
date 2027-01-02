# PQC-VERIFY-002 — Hash-based signature verification

## Abstract

This fixture establishes only that the supplied SLH-DSA-SHA2-128s signature
verifies over the exact artifact bytes with the supplied public key. It makes
no claim about production claim-signing.

## Cryptographic result

OpenSSL 3.5.7 signed the file using pure SLH-DSA (FIPS 205) with an empty
context. SHA-256 identifies the file. The signature covers the full message,
including its final LF. The temporary signing key was discarded.

Artifact SHA-256: `655e3be33f1265f9c73d2339529b62afeecc9851d95ae30bed782bde3fe8c637`

| File | Encoding | Measured bytes |
| --- | --- | ---: |
| [artifact.txt](artifact.txt) | UTF-8, LF | 88 |
| [public-key.bin](public-key.bin) | Raw public key | 32 |
| [signature.bin](signature.bin) | Raw detached signature | 7856 |

## Independent verification

Run from this directory in a POSIX shell with Node.js 24 and npm.
Noble verifies both messages with the same key and signature. The second
check flips the low bit of the first byte in memory. Expect TRUE then FALSE.
A mismatch exits with an error.

```sh
set -e
wc -c artifact.txt public-key.bin signature.bin
work=$(mktemp -d)
npm install --prefix "$work" --ignore-scripts @noble/post-quantum@0.5.4
export CASE_DIR="$PWD"
(
cd "$work"
node --input-type=module <<'JS'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { strict as assert } from 'node:assert'
import { slh_dsa_sha2_128s as slh } from '@noble/post-quantum/slh-dsa.js'

const read = name => readFileSync(process.env.CASE_DIR + '/' + name)
const msg = read('artifact.txt')
const pk = read('public-key.bin')
const sig = read('signature.bin')
const digest = createHash('sha256').update(msg).digest('hex')
assert.equal(digest, '655e3be33f1265f9c73d2339529b62afeecc9851d95ae30bed782bde3fe8c637')
const changed = Uint8Array.from(msg)
changed[0] ^= 1
for (const [input, expected] of [[msg, true], [changed, false]]) {
  const valid = slh.verify(sig, input, pk)
  console.log(String(valid).toUpperCase())
  assert.equal(valid, expected)
}
JS
)
```

## Evidence index

The [fixture registry](../../fixtures.json) stores the same message, digest,
hex-encoded public key, signature envelope and expected results under
`PQC-VERIFY-002`. The original ML-DSA fixture remains at the top level.
