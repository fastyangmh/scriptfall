# v1 candidate readiness

This branch implements the planned integration of the existing offline ARPG.
It is not a released v1.0. The candidate is 1.0.0rc2, API 1.0, save schema 16. Formal 1.0 still requires
the human acceptance below. See [the roadmap](../ROADMAP.md).

## Implemented scope

- Seven earned journey chapters connect normal tiers 1–10, Abyss Trials 1–15,
  level 40 and an ending. The paused journal, town guidance and Python snapshot
  expose consistent progress. Repeat play remains available after completion.
- Encounter briefing explains the four existing dungeon themes, enemy roles,
  selected visible targets, bosses and optional objectives. Unrelated hazards
  no longer make the boss HUD falsely announce a blast.
- Learn to Play explains a complete manual expedition and the transition to
  trusted local Python. Bound keys are resolved dynamically. The next journey
  objective is prominent in town; immediate feedback retains priority.
- Information layout caches only the latest exact text and font geometry;
  changing feedback, cooldowns, targets and bindings refresh it immediately.
- Progression receipts now distinguish the full journey from merely reaching
  level 40 and fail on incomplete runs or failed persistence roundtrips.
- Runtime limit diagnostics retain wall and process CPU time. The 100ms and
  line budgets, command rollback and manual/Python authority are unchanged.
- macOS PR builds exercise frozen Cocoa controls, Programming Save/Discard,
  clipboard, Continue, dense rooms, notices and a rebuilt libsndfile replacement.
  Performance probes compare 0.4 and candidate sources on the same host, with
  an additional immutable-snapshot ABBA render comparison.
- Source collection verifies locked checksums and preserves export-ignored
  upstream build recipes. The candidate-bound kit contains 29 archives and
  deliberately retains a pending content review until reconstruction is checked.

No extra class, tier grind or third art family was added. Existing four layouts,
role combinations, bosses, events, nine classes and build systems already provide
the content basis; integration and evidence were the higher-priority gaps.

## Evidence and its limits

Generated receipts belong under ignored `build/validation/`; workflow artifacts
are bound to their actual source and candidate identities. The current PR and
tracking issue link the final runs rather than treating an older green build as
proof for a later revision.

- Three seeds × nine classes × two policies produced 54 fresh full-journey
  campaigns. 53 completed directly; one assassin/general run hit the 100ms wall
  deadline at Trial 9. The original failure is retained. An instrumented replay
  completed with successful journey save/reload; its matching callback used
  about 0.427ms wall and CPU time. This does not establish the original stall's
  cause. It remains an unresolved release observation, not a silently passed retry.
- A 50-cycle initialized lifecycle soak passed over 102 simulated minutes, plus
  eight density/service cycles, 100 script reloads and 20 runtime transitions.
  Initialized boss/Set fixtures are separate from earned campaign evidence.
- All 51 runtime examples passed. Automated screenshots cover nine classes,
  character/build panels, all 130 skills and scaled HUDs. They establish rendering
  coverage, not first-hour comprehension or physical-input accessibility.
- Native Cocoa checks, frozen-host smoke, clipboard/Continue, notice inspection
  and the replacement-library rebuild passed on Apple Silicon CI. Two source-kit
  attempts exposed missing build recipes (sdist and GitHub export-ignore); the
  collector now fetches pinned Git material, preserves those files and verifies
  recipe blob hashes. Their earlier failed runs are retained.
- Repeated live native performance probes varied: one paired run stayed within
  10%, another exceeded it for several short-sample percentiles. Do not select
  only the favorable run. Immutable surfaces and process CPU measurements help
  distinguish text-layout cost from live-world/frame-pacing variation; they are
  not a claim of physical-display frame rate.

## Remaining release gates

1. Human first-hour play for all nine classes, physical keyboard/rebinding,
   CJK/IME, audio, display scaling and multi-monitor placement on the candidate.
   Injected Cocoa events cannot establish these properties.
2. Review the retained deadline incident and final performance distributions.
   Do not increase budgets or treat a successful replay as a root-cause fix.
3. Verify the final RC archive workflow. Native source-content review and full
   reconstruction are documented in [the source review](NATIVE_SOURCE_REVIEW.md).
   Only the explicitly reviewed inputs and rebuilt wheel may pass the gate;
   unreviewed collections continue to be rejected.
4. After those gates pass, freeze the exact source, rerun required checks, update
   version/release notes, validate final archive checksums, then tag and publish.

The journey integration was merged in PR #1 at `502ad2b`. No v1.0 tag or release
publication is implied by that merge.

## Follow-up verification

An isolated scheduler-suspension experiment used the unchanged 100ms wall budget.
Suspending the process for 200ms triggered the expected limit with only about
0.37ms process CPU work. The historical incident did not record scheduling/CPU
traces, so its exact cause cannot be recovered. Successful campaign replays and
this experiment are retained separately; neither rewrites the original failure.

A fixed-work ABBA comparison used 6,000 simulation ticks per scenario/version/run,
with the same policy, seed and initialized gear. Both dungeon scenarios finished
with exactly equal game and RNG state. Across pooled callback/simulation CPU
mean, p50, p95 and p99, the largest increase was 8.40%; callback means increased
6.25% (Ashen) and 3.33% (Infernal). Together with the fixed-render comparison this
supports the intended regression budget for matched work. Live Cocoa short-window
percentiles remain host/pacing observations, not matched-work regression tests.

`tools.reconstruct_dependencies` verifies the retained source/recipe hashes,
serves upstream download requests from the kit, builds into an isolated prefix,
checks native links and original wheel library-family coverage, then repairs a
new pygame wheel. The reconstruction workflow installs it, runs all public
examples, rebuilds the application and exercises the frozen candidate. Its
receipts are reconstruction evidence; source-content approval remains separate.

Both candidate workflows create an inner ZIP with macOS `ditto`, extract it,
verify its signature and rerun frozen-host smoke. Use that inner install ZIP;
actions artifacts containing raw executable files do not preserve execute bits.

## RC2 corrective work

Instrumentation setup now completes before the 100ms callback clock starts;
untraced late returns are rejected before command commit even without SIGALRM.
Targeted tests cover setup stalls, late returns, sleep interruption, line limits
and rollback. Diagnostics separate callback wall/thread CPU and non-CPU time
from the whole host update; the latter includes observation and command commit.

The serial ABBA matched-work gate and native CPU/presentation separation are
maintained in `tools.compare_runtime_work` and the native density receipts. The
original historical incident remains unknown, but the reproduced accounting bug
and misleading timing aggregation have concrete regression checks. Physical
frame pacing and human acceptance are separate from these automated CPU gates.
