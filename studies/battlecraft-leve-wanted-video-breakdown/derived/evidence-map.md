# Evidence map - Wanted faction leves

Study id: `battlecraft-leve-wanted-video-breakdown`. Evidence class: `notes-and-transcripts`, tier 2.
V1 to V5 refer to the source record
`sources/battlecraft-leve-wanted-video-breakdown/objects/wanted_leve_widget_observations.md`.

## Leve identity

The videos show titles, not numbers. The numbers below come from the
[client name catalog](https://github.com/XIVLegacy/xivl-client-data/blob/1e4ba6b73a64f059b59f035112426b15c1691b83/derived/guildleve_names.csv).

| Leve | English title | Video |
| ---: | --- | --- |
| 1114 | Wanted: Ursulien the Unseen | V5 |
| 1117 | Wanted: Porus | V3, V4, joined on the Japanese title |
| 1118 | Wanted: The Maskmaker | V1 |
| 1119 | Wanted: Vengeance | V2 |

## Observed rows

| Leve | Enemy rows | Last row |
| ---: | --- | --- |
| 1117 | Porus 0/1 | The recruit Agid, HP bar without a number |
| 1118 | Maskmaker V'dhoramo 0/1, then 1/1 | W'mhelgo Hena, HP bar without a number |
| 1119 | Magitek Vanguard 0/1 and Magitek Vanguard H-I 0/1 | W'mhelgo Hena, HP bar without a number |
| 1114 | None | Stolen Tome 0/1, then 1/1 with a check mark |

- The ally bar falls during 1117 and 1118. It is also seen higher in a later
  frame of 1117 (V3) and 1119 (V2), so it moves in both directions.
- 1118 reaches 1/1 while the ally bar is near half.
- War hounds take damage in 1118 but have no row in a sampled frame.
- In 1119 the instruction line is on screen before the rows appear.

## Tome credit in 1114

The row still reads 0/1 after a lesser gargoyle is defeated. Between 599 and
601 seconds it changes to 1/1. A notice at 601 says the tome was found on the
slain thief. The log at 602 places that message just before the line reporting
Baraquel defeated. Completion is on screen by 610.

INFERRED: the tome is credited by the last enemy's defeat. No examine prompt is
seen, but frames were sampled and not reviewed continuously.

The leve timer is the only timer seen. It reads 09:41 at 30 seconds and 00:10 at
the credit.

## Fit with the client scripts

The [row contract by Director class](https://github.com/XIVLegacy/xivl-client-scripts/blob/6be245b54d3c6f75e1977625e93721e914437853/docs/guildleve-objective-rows-by-director.md)
gives these matches. A match shows a possible class. It does not show which
class a server selected.

- 1117, 1118 and 1119 match `PrivateGLBattleSweepEscort` and
  `PrivateGLBattleSweepEpicEscort`. Both draw enemy counters on rows 1 to 3 and
  a bar from `npcHP` over 100 on row 4. The footage cannot separate them.
- 1114 matches row 4 of `PrivateGLBattleSweepEpicInTime`, an item row with
  `aimNumNow` over `aimNum`. The classes that draw item rows only would also fit
  a single item row.

## Contradicted

No sampled frame contradicts another record in this repository.

## Unverifiable

- Failure on ally defeat, or on time running out.
- Whether the ally's row changes state on completion.
- Whether the footage in V2 predates patch 1.23b.
