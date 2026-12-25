# Evidence map - caravan escort completion

Study id: `grand-company-caravan-escort-video-breakdown`. Evidence class: `notes-and-transcripts`, tier 2.
The source record is
`sources/grand-company-caravan-escort-video-breakdown/objects/caravan_escort_completion_observations.md`.

## Observed order

1. The `Duty Complete` banner appears while the caravan widget is still shown.
   The completion message and 2,130 experience points are in the log. The
   on-screen counter rises from 30663 to 32793, which is the same 2,130.
2. The caravan widget is gone in the next sampled frame, three seconds later.
   Players, NPC and chocobos stay at the destination.
3. The player talks to the caravan NPC, who offers the reward.
4. A `Yes` or `No` prompt offers a return to Camp Skull Valley.
5. The prompt closes after the cursor moves to `Yes`, and the NPC announces
   departure.
6. The log reports 150 Storm Seals. A loading screen follows.

The seal line is absent at 637 seconds and present at 637.5. The prompt is gone
by 636, so the message follows the answer and the departure line. INFERRED: the
server grants the seals after the answer. The frames show only when the message
appears. The `No` branch is unseen.

The recorder was moved about 15 seconds after the banner, after the talk and the
prompt. No timed removal is seen in that interval. This does not exclude a
later one.

## Agreement with published rules

- The [official manual](../../../docs/caravan-published-rules.md#completion-rewards-and-return)
  gives arrival, reward from the caravan NPC, then return travel. The arrival,
  reward talk and return follow it, but the seal message appears only after the
  return prompt is answered.
- The [patch 1.20 notes](https://forum.square-enix.com/ffxiv/threads/32606),
  posted 2011-12-12 and read 2026-12-24, make the return an option. Their reward
  table gives 150 seals for 9 cargo packs on the high level escort, which starts
  at Camp Skull Valley for the Maelstrom.
- The [reward method contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/6be245b54d3c6f75e1977625e93721e914437853/docs/caravan-reward-client-contract.md#six-argument-reward-consumer)
  selects the all-cargo line when its first argument is 9.

INFERRED: this run delivered 9 packs on the high level escort. The frames show
the all-cargo line and the seal amount, not a pack count.

The 1.20 notes list no experience reward. The 2,130 points are one observation
for one class and level. They give no formula and do not show that later patches
kept the reward.

## Unverifiable

- Failure handling and its return trip.
- What follows the `No` answer.
- Seal amounts or experience in 1.23b.
