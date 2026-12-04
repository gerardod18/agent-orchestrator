# Defect patterns: the invariants behind recurring review findings

Distilled from 115 findings in automated review of 30 audited PRs (Nov 2026), then re-checked against 207 more first-round findings on 19 PRs (Dec 2026: Voxy, box-agent, soak harness, fleet UI). These are classes of defect, not a list of past comments. Label mix, first set: Functional Correctness 68%, Data Integrity 16%, Security 6%, Stability 6%. Second set: Functional Correctness 52%, Data Integrity 18%, Stability 18%, Security 8%; Stability and Security findings concentrated in device, daemon and script code (sessions, USB/ZIP import, access point, soak install and restore) and in tests that use the clock. 79% of the first set were "quick wins" and 82% were in backend write and approval paths. Hunt reachable functional bugs first; skip style. Read the unchanged code your change depends on: automated reviewers report findings outside the diff too.

## Method

For every changed operation, trace input validation → caller or tool availability → read or preview → authorization → write or transaction → returned error or data → user-visible representation, following the immediate callers and callees needed to establish each invariant. A check being present is not proof it covers all relevant data. State the claim the code or its comment makes, read its callers, callees and validators, then try to break the claim with the cases below. Report the invariant that fails, not just the line.

## 1. What is approved is what executes
**Invariant:** anything a person sees and relies on before confirming (names, totals, order, reasons, times, what changed) is complete, unambiguous and identical to what the writer will do.
**Cues:** a preview, summary, card or fingerprint built from truncated, sliced, sampled or joined data; a name used as an identity; "N more" in place of the omitted items.
**Break it with:** very long, duplicate or separator-containing values; more items than shown; added, removed, changed and renamed cases; output fed back into the writer's own input validation.
**Omission is not disclosure:** a note such as "N more" does not make an incomplete approval acceptable while the confirm action stays enabled; confirmation must be blocked or the full content shown.
**Title shape:** "Keep <critical part> when <display> is shortened." · "Block <confirmation> when the review omits changes." · "Compare <values> element by element."

## 2. A guard covers every way the state can change
**Invariant:** the state recorded at review time includes everything displayed and every path that can change it, and the writer re-checks that inside the transaction.
**Cues:** a digest, hash, revision or `expected*` argument; a preview followed by a write; a recheck in a thin layer before a shared writer; a branch for "already done".
**Displayed but unguarded:** if the person sees a field when approving and the writer does not re-check it, the approved text can differ from what executes. Report it even if it looks cosmetic, with an honest low severity.
**Break it with:** a change that doesn't bump the revision (status, archive, rename, metadata, inherited or indirect membership); equal counts with different members; a change between recheck and commit; the already-done and retry paths.
**Check-then-act windows:** a target resolved once and re-resolved after the check (an env var, a deployment reference, a path reopened by name); a sign-in or enrollment overlapping a revocation; a stalled or older process finishing after a newer one and overwriting its outcome; an earlier build or scheduled job still writing after a clear or migration; a resumed run trusting a file or record it has not re-verified; a cache or marker advanced before the durable write succeeded. Pin the resolved value (descriptor, id, digest) and carry it through; order a rollout so the old writer is stopped before the data is cleared.
**Title shape:** "Include <displayed/resolved state> in the <digest>." · "Re-check <state> inside the writer." · "Handle the <guard> on the <already-done> path."

## 3. Boundaries and budgets hold globally
**Invariant:** limits are applied where they bound the real work and are reported honestly.
**Cues:** `limit`, `take`, a cursor, a scan then a filter, a loop over owners or parents, a union of capped lists, tokenized search.
**Break it with:** N-1 / N / N+1; the limit applied before merge or dedupe; a budget not shared across a loop; reads not counted; empty-after-normalization input; truncation without a continuation.
**Bound before allocating:** a size limit checked after the whole body, file, ZIP entry or central directory is already in memory (`readFileSync`, chunked bodies with no running count, a declared size trusted before reading); free disk or memory not checked before a large write; a page treated as the whole set. Count while reading, reject a declared size above the limit before allocating, and re-check at the unit that is actually read.
**Comparisons and analyses:** both sides of a comparison use the same population and the same time window (clip a gap to the run, keep the play before it as context); coverage is checked per process, per day and per source, not once for the whole file; an evidence requirement spans the whole window, not its start and end.
**Title shape:** "Apply the limit after <merge>." · "Share one budget across <loop>." · "Report <unread/omitted> impact."

## 4. Each failure phase gets its own honest outcome
**Invariant:** callers distinguish validation, authorization, stale state, transient failure, committed-but-response-lost and post-commit side-effect failure; unrelated errors propagate.
**Cues:** `try/catch`, a fallback, an error-to-status mapping, a write followed by a read or audit, a thrown plain error where callers map coded ones.
**Break it with:** denial mid-run; malformed input; every item failing; failure after the write; retry after a lost response.
**Failed read is not an empty answer:** a failed query, probe or status read must not become zero, none, stopped, "up to date", "enrolled" or an empty list; unknown is its own state with its own display and its own retry. A thrown error in one background step (cleanup, eviction, a send, a boot snapshot) must not stop the loop it runs in.
**Title shape:** "Map <denial> to <coded outcome>." · "Restrict the fallback to <expected error>." · "Preserve the committed result if <follow-up> fails."

## 5. Disclosure follows authorization on every channel
**Invariant:** names, counts, ids, errors, history and helper results are returned only to someone allowed to see that exact thing, checked at the backend before anything is compared or returned.
**Type is not scope:** having the read permission for a kind of thing does not mean the target is within the caller's reach. For each helper, record both the permission and the scope or target-reach check.
**Cues:** a helper that returns a label or count; an error message with a name; an `expected*` comparison; historical or retired records; a permission checked by type but not by scope.
**Break it with:** no read permission; revoked or narrower scope; renamed or deleted target; a check ordered after the comparison.
**Title shape:** "Check <scope> before returning <name>." · "Move <comparison> after the access checks."

## 6. A contract change reaches every consumer
**Invariant:** when a shape, key, option or tool changes, all consumers, validators, serializers, caches, persisted records and sibling implementations change with it.
**Cues:** a new or renamed field; a changed query or cache key; a tool or prompt offered to a model; a persisted value read back later; an async or UI lifecycle.
**Break it with:** an older persisted record; a second caller; a cache key missing a scope id; unmount, cancellation, workspace switch, retry; two tools with overlapping scope.
**UI and async lifecycle:** an edit made while a save is pending; a response for a filter or tab the person already left; paged lists when the filter's matches change; loading and error state per tab, not shared; a hold, lock or pending flag keyed by action but not by target; a side effect inside render; a loader that does not await the data the first render needs; a time-of-day control or label that crosses midnight; a status label ("published", "not published") chosen from one field when the record has several.
**Title shape:** "Add <field> to every <validator>." · "Include <scope> in the <key>." · "Normalize persisted <records> that omit <field>."

## 7. Claims match code, and tests prove them
**Invariant:** comments and docs describe what the code does; each guard has a test that fails without it, for the same wrong reason.
**Cues:** a comment stating behavior; a generic "throws" assertion; fixtures missing the distinguishing data; a race injected before the recheck; assertions on ambient counts.
**Docs state their own certainty:** a number in a doc or comment says whether it is an estimate, an eligibility cutoff, a ceiling or a guarantee; a table lists every transition, including failure and retry; an operator procedure names the order in which writers are stopped. A guard description matches the exact values the guard accepts.
**Tests are hermetic and specific:** no dependence on the wall clock or the minute of the day (fix the clock away from 00:00-00:59 and DST edges), runner privileges, ambient rows or counts; assert the worker's chosen model, the request that completed, the absence of leftover files after a failure, and that the tool really ran before asserting what was not stored; make the injected failure happen after the step under test starts.
**Title shape:** "Update the stale statement about <x>." · "Make <check> independent of <ambient data>."

## 8. Teardown, rollback and revocation finish or stay retryable
**Invariant:** when access is revoked, a run is stopped or a step is rolled back, every derived credential, session, stream, key, file and unit is removed too, and if any part fails the recovery record stays so the next start finishes it. Nothing is reported complete while an effect remains applied.
**Cues:** `revoke`, `sign out`, `rollback`, `teardown`, `cleanup`, `stop`, `restore`, `reinstall`, a status or outcome field (`committed`, `complete`), a recovery or resume file, a network, radio, qdisc, cron or systemd change.
**Break it with:** one teardown command failing; the second failure in a row; a failure after the first side effect; a crash between steps; a reinstall or restart that archives the recovery record while the effect is still in place; a malformed recovery file; revocation during a concurrent sign-in; a manual rollback followed by an automatic commit; deleting something the run did not create.
**Title shape:** "Keep <recovery record> when <teardown> fails." · "Invalidate <sessions/keys/streams> when <access> is revoked." · "Restore only what <the run> created."

## 9. Guards fail closed on unset, empty and aliased input
**Invariant:** a safety check that decides whether a destructive or shared-environment action may run denies on missing, empty, malformed or aliased input and accepts only an explicit allow-list.
**Cues:** a deployment, environment or host guard; a snapshot or soak boundary; an `if (!x)` that skips the check; a prefix or substring match; a name that can resolve to a shared target (`preview/...`, a default, a legacy path); a destructive script (delete, restore, wipe) with no validation step first.
**Break it with:** unset and empty env vars; a reference that resolves to staging or production; a symlink, FIFO or relocated directory; a snapshot that fails validation after destructive steps began; a script that `cd`s before resolving a relative output path; a skill or doc that describes the target differently from what the guard accepts.
**Title shape:** "Deny when <input> is empty." · "Resolve <target> once, then check that value." · "Validate <snapshot> before any destructive step."

## Review the tests too
A test that passes on any thrown error does not prove authorization order: assert the expected code and the absence of sensitive data and side effects. A snapshot or lint pass does not prove approval freshness. For each applicable invariant, name the counterexample and the test or repro that covers it, or state the missing proof. Verify uncertain dependency semantics (search, tokenization, cursors, transactions) against installed source or official docs instead of assuming.

## Correction rounds
Check that a fix did not replace one bug with another: a catch-all conversion, changed search semantics, a new import cycle, extra reads, an early information leak, an altered permission set, a weakened assertion. Do not demand unrelated refactors or treat taste as a defect.

## Improving recall
After a PR, compare the automated reviewer's first-round findings with the review-loop ledger. Before publishing code that touches a daemon, script, device, session or access control, run the break-it cases of patterns 2, 3, 4, 8 and 9 on the diff and keep the counterexample list in the ledger. For each miss, first restate it as an existing invariant above and sharpen that invariant's cues or break-it cases. Add a new pattern only if it fits none. Never add a rule per comment, a file name or a PR number.

Replay checks (Nov 2026, two PRs, blind reviewers): a single reviewer without the enumerations caught 1 of 7 first-round findings. With the enumerations, a minimum budget and three parallel axes, the combined reviewers caught 4 of 7. The 3 misses were judgment errors, not coverage: a displayed-but-unguarded field dismissed as cosmetic, an omission treated as disclosed, and a type-level permission accepted as scope. Reviewers must report such items instead of dismissing them (see Reporting).

## Reporting
Report every gap you find, including ones that look cosmetic, unlikely or already disclosed, each with an honest severity (Minor, or Nit for cosmetic). Do not drop a finding because you judged it low impact: triage is the loop's job, not the reviewer's. A gap noticed in an enumeration but left out of the findings is a reporting error.
