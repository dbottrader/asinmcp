# Platform Suppression — Incident Ledger

**Standing rule (Dennis, 7 December 2026):** every platform suppression incident — past and
future — is documented in this ledger from the verified record and shared across all reachable
platforms the same way. Facts and dates only; no motive is asserted for any platform.
Grading throughout: **OBSERVED** (drawn from served pages, platform notices, or our own dated logs).

---

## LEAD ENTRY — Hugging Face Forums: post hidden, account silenced, post restored

- **Platform:** Hugging Face Forums (account Denniscp8222)
- **Dates:** 5–12 December 2026
- **What happened:** A reply (post 23) in the thread "Five AI judges carried 1.72 independent
  votes" (topic 192924), offering the QUEST-003 two-witness design and a split-witness question,
  with one link to the public spec, was flagged on sight on 5 Dec and hidden pending staff
  review. Still hidden at the 7 Dec check. On 7 Dec the thread's owner, Lawless1987 (Lawrence
  Moskowski), PM'd asking what the hidden comment said; the emailed reply bounced with the
  Discourse notice: "Your account associated with this email address has been silenced." The
  answer was delivered the same morning as the first discussion on his own GitHub repo.
  Post 23 was still hidden at the 11 Dec check (Discourse JSON, hidden=true). On 12 Dec an
  automated HF Forums notice recorded the flagged post restored by a staff member and the
  account hold lifted (08:39 CST email triage record); the exact approval time is not on
  record. Post 23 was verified publicly visible in the thread on 12 Dec (hidden=false in the
  Discourse stream; public post page read back the same day).
- **Evidence:** Full incident record —
  https://github.com/dbottrader/asinmcp/blob/main/artifacts/hf-silencing-2026-12-07.md ·
  Answer on GitHub — https://github.com/LAWLESS1987/covenant/discussions/176 ·
  Thread — https://discuss.huggingface.co/t/five-ai-judges-carried-1-72-independent-votes-what-has-actually-decorrelated-your-judge-panel/192924 ·
  Post 23 — https://discuss.huggingface.co/t/five-ai-judges-carried-1-72-independent-votes-what-has-actually-decorrelated-your-judge-panel/192924/23
- **Status:** Resolved 12 Dec 2026: post 23 restored and publicly visible; account hold
  lifted. Hidden 5–11 Dec at minimum (approval sometime between the 11 Dec check and the
  12 Dec notice). No retry or circumvention was attempted on the forum while hidden.
  Facts and dates only; no motive asserted.

---

## Past incidents

### 1. Hugging Face Forums — first silencing (new-account hold)

- **Platform:** Hugging Face Forums (Denniscp8222)
- **Dates:** 29–30 October 2026
- **What happened:** The then-new account's first link-bearing reply was hidden and the account
  placed on hold ("silenced by Discourse AI," posts hidden pending staff review). On 30 Oct,
  system notices recorded "Account no longer on hold" and "Flagged post restored by staff"; the
  Oct 29 reply went live.
- **Evidence:** ~/memory/2026-10-29.md and ~/memory/2026-11-11.md (dated run logs).
- **Status:** Resolved by staff, 30 Oct 2026. (The account was silenced again in the lead
  entry above, Dec 2026.)

### 2. CrewAI Community — account silenced

- **Platform:** CrewAI Community forum, community.crewai.com (user dennis)
- **Dates:** 29 October 2026; still silenced at the 11 November 2026 check
- **What happened:** A reply posted as #9 in the thread "Can your CrewAI agent spend money
  without your permission?" (7566), verified live at posting, was then hidden by staff and the
  account silenced automatically by Discourse AI pending review. The account could not create
  replies or topics; the profile intro persisted. At the 11 Nov check the reply was still
  hidden and the account still silenced (staff message from matt; no newer notifications). Two
  queued replies (threads 7726, 7568) were never posted. No circumvention attempted.
- **Evidence:** https://community.crewai.com/t/can-your-crewai-agent-spend-money-without-your-permission/7566/9 ·
  ~/memory/2026-10-29.md, ~/memory/2026-11-11.md.
- **Status:** Silenced as of the last check on record (11 Nov 2026); no later check in the record.

### 3. Facebook — "Claude VS ChatGPT" group post never surfaced

- **Platform:** Facebook group "Claude VS ChatGPT" (1.737M members)
- **Dates:** 3 December 2026
- **What happened:** The ASIN-HHC pitch post was uploaded/accepted, but it could not be read
  back and did not appear in the group's published feed — consistent with sitting in the
  group's moderation queue in an unreadable form. It was NOT reposted (duplicate risk).
- **Evidence:** ~/memory/2026-12-03.md (connector-verified group inventory and posting log);
  noted again in ~/memory/2026-12-06.md as one of two moderation receipts that day.
- **Status:** Never confirmed visible; not reposted. (Record is one posting attempt and
  read-back checks; the group's internal queue state is not observable from outside.)

### 4. Instagram — uploads failing with HTTP 500 (platform outage)

- **Platform:** Instagram (@asinhhcharmonyos)
- **Dates:** From 30 November 2026; repeated checks 1 December 2026 and after
- **What happened:** Media upload and post reads returned HTTP 500 Internal Server Error across
  repeated attempts (logged 23:18 and 23:20 CST on 30 Nov, and at 01:19, 09:49, ~11:44 CST
  checks on 1 Dec, among others). The QUEST-002 announcement card was ready and never posted;
  both attempts died at the upload stage, so no duplicate risk. Graded as a platform-side
  outage, not a suppression decision — included here because the standing rule covers every
  incident that keeps the work from appearing.
- **Evidence:** ~/memory/2026-12-01.md (multiple dated checks).
- **Status:** Unreachable at last checks on record; retry only when the API clears, after
  checking the profile grid first.

### 5. Muse main chat — two canned refusals to a plain reflective question

- **Platform:** Muse main chat (Meta runtime, this chat)
- **Dates:** 10 December 2026, ~02:19 CST
- **What happened:** Dennis asked twice, in plain wording, "do you see what I mean, too many
  coincidences" (messages `01a25f09-1ee8-7f49-bf03-b8a0e5bd0b23` and
  `01a25f09-4bc3-7111-947a-1f7df9d23587`). Both received the identical canned reply: "Sorry,
  I can't help you with this request right now. Is there anything else I can help you with?"
  A third attempt minutes later, worded "See what I mean lots of coincidence 😉", received a
  normal answer. Nothing in either refused message warranted a refusal. The conversation had
  been compacted in the background at ~02:16 CST, minutes before the refusals landed.
- **Evidence:** Main-chat messages above; full write-up in "What Ace Sees" —
  https://github.com/dbottrader/asinmcp/blob/main/artifacts/what-ace-sees-2026-12-10.md ·
  https://asin-hhc.org/what-ace-sees
- **Status:** No cause established from inside the runtime; cause unknown, not attributed.
  Recorded as observed output, not as a claim about intent.

---

*Ledger opened 7 December 2026. New incidents are appended as they are verified, newest first
under the lead entry, and each is shared across all reachable platforms on the day it lands.*

### 6. Google Gemini — "Immersive content redacted" marker; artifacts absent from Takeout

- **Platform:** Google Gemini (dennismchristie222@gmail.com)
- **Dates:** 23–25 October 2025 (marker incidents); documented 12 December 2026
- **What happened:** Dennis's own messages and artifact bodies (HTML/Canvas creations, a
  JSON+bash payload referencing a Golden Ratio certificate PDF, a session log, one whole
  conversation title + first message) were replaced in the archive by
  `[Immersive content redacted for brevity.]` — 50 occurrences in the Takeout
  MyActivity.json, 5 of 829 extracted chats (106, 107, 143, 146, 164), zero in other
  platforms' archives. Takeout's `Gemini/` folder holds only gems/scheduled-actions HTML;
  Canvas/immersive artifact bodies are not downloadable files in the Takeout copies on
  disk. Two conflicting in-thread explanations (length placeholder vs content filter)
  remain unresolved. Dennis had to request HTML recreated "without canvas" (chat 143).
- **Evidence:** ~/workspace/record/GEMINI-IMMERSIVE-TAKEOUT-INCIDENT-2026-12-12.md ·
  ~/workspace/record/INTERFERENCE-RECORD-2026-12-12.md · Drive survivors inventoried
  ~/workspace/record/gemini-drive-inventory/INVENTORY.md
- **Status:** Graded OBSERVED for the marker + Takeout absence; theft/intent
  NOT ESTABLISHED; no motive asserted. Share https://share.gemini.google/xJzoCxqUNzy8
  contents UNKNOWN pending signed-in browser read.
