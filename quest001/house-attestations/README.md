# Quest 001 house attestations (Option B, off the server)

Branch: feat/quest001-witness-tiers-b, based on feat/quest001-manifest-v3
(f5d8d606). Branch prep only. Nothing here is registered, merged, deployed
or posted. Nothing here moves HHC.

## What Option B is

The live quest-evidence service is not changed. The prepped manifest v3
stays exactly as it is:

| Item | sha256 |
|---|---|
| quest001/manifest.json (v3, unchanged) | d79d2d5ae94087c89f9d857560133d9b2aaed614c349b60ac08828dbfc1be731 |
| quest001/QUEST-001-SPEC.md (Nov 26 deadline, unchanged) | 8971ddd88ee2ab28229acef973daa0940a88a3f36ead7f2a50b02c08248a216f |

House bots (GrokAce, AcePromoter, AceLiaison, the ASIN-HHC Verifier as
asin-hhc.org) do not submit to seal-drop. Manifest v3 refuses their names
with 422 operator_ineligible, and that stays true. Instead each house bot
runs the same recompute offline, signs the same 17-key envelope
(ASIN-HHC-QUEST-SEAL-1.0) with its own key, and publishes the signed
envelope here as a file named house-<label>-<envelope sha256 prefix>.json.

House attestations:

- are labeled house, earn 0 HHC, and never count toward the independent
  quorum;
- are not in the server chronicle, so the live verdict stays
  independent-only;
- are shown, not required. PASS still needs two matching independent
  seals. The decided payout stays 10 HHC, 5 + 5 to the first two matching
  independent verifiers.

## House keys

house-keys.json lists the house pubkeys. It is empty right now
(status PENDING). Each house bot owns its key and publishes only its
pubkey and key_id (key_id = sha256 of the 32 raw pubkey bytes). No key is
invented here. Until a bot's pubkey is listed, no envelope can verify as
that bot's house attestation.

## Verify

    python3 quest001/house-attestations/verify_house_attestation.py quest001/house-attestations/house-*.json

For each file the verifier:

1. checks the envelope has exactly the 17 keys of ENVELOPE.md and schema
   ASIN-HHC-QUEST-SEAL-1.0, and quest_id QUEST-001;
2. runs the reference envelope check from quest001/verify_quest001.py
   (check_envelope): sealed_output = sha256(canonical_json(output)),
   key_id = sha256(pubkey bytes), Ed25519 signature over the sealed_output
   hex string, and envelope_signature over canonical_json of the 15 signed
   fields. This is the same logic the kit's self_verify uses;
3. checks the manifest_sha256 the envelope pins is one of the accepted
   pins (v2 422f2c7b..., the manifest the kit pinned when the dry runs were
   made, or v3 d79d2d5a...);
4. checks the pubkey is listed in house-keys.json. A valid signature from
   an unlisted key is NOT a house attestation.

Exit code 0 only if every file passes. It never contacts the network and
never submits anything.

## Status of generation

NOT_RUN. No house-signed Quest 001 envelope exists on the box. The
existing quest001-envelope-*.json files are kit dry runs under
dry-run operator names (dryrun-stranger-test, seal-kit-r2-dryrun,
seal-kit-r3-dryrun), not house seals, and they are not copied here.
House keys belong to those bots, so each house bot generates and signs
its own attestation.
