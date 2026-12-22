# Actor potential observations

Retail 1.23b records of `charaWork.battleSave.potencial` equal a level base
times a multiplier. The player multiplier is 1. Each observed monster script
class has one multiplier from 0.27 to 1.1.

## Inputs

| Input | Use |
|---|---|
| [`property-records.csv`](../studies/property-stream-hash-catalog/derived/property-records.csv) | decoded s2c `0x0137` property records |
| [`spawn_observations.csv`](../derived/spawn_observations.csv) | script class of each actor in a capture |
| [packet source manifest](../sources/pcap-1.23b/manifest.yaml) | capture identity, evidence class packet capture |

The potential is property hash `0xc0f66df7`, read as a four-byte float. The
level is `charaWork.parameterSave.state_mainSkillLevel`, property hash
`0x96063588`, of the same `capture` and `source_actor_id`. Only
`0x029B2941` in `local_leve_complete.pcapng` has two level values among these
records, 3 and 4, and each potential record takes the level record nearest in
`record_index`. The script class is the
`baseClass` of the spawn row with the same capture and actor ID.

## Level base

The base is the table of `CharaBaseClass.calcPotencial`, linear between rows.
The method is described in
[actor potential, level-gap factor and party aggregate](https://github.com/XIVLegacy/xivl-client-scripts/blob/main/docs/actor-potential-and-level-gap.md#calcpotencial).

## Result

There are 286 potential records in 18 captures. All of them lie within
0.000002 of base times the multiplier listed here. None is negative.

### Player actors

19 records come from actors of script class `Player`, all with multiplier 1.
Of these, 17 are from `0x029B2941`. The records at levels 27 and 50 are from
`0x029B27D3`.

| Level | Recorded potential | Example `record_index` |
|---:|---:|---:|
| 1 | 1 | 8141 |
| 3 | 1.5 | 3692 |
| 4 | 1.75 | 3734 |
| 5 | 2 | 3642 |
| 26 | 6.6 | 325 |
| 27 | 6.8 | 7788 |
| 31 | 7.6 | 588 |
| 50 | 11.4 | 9097 |

### Other actors

The other 267 records come from 216 pairs of capture and actor.

| Script class | Multiplier | Capture and actor pairs | Levels | Example `record_index` |
|---|---:|---:|---|---:|
| `BatNormalStandard` | 0.85 | 6 | 10-28 | 2259 |
| `BombNormalStandard` | 1 | 2 | 76-78 | 9144 |
| `CactusLesserStandard` | 0.95 | 3 | 25-26 | 9118 |
| `CactusNormalStandard` | 1 | 1 | 78 | 9183 |
| `ChigoeLesserStandard` | 0.8 | 15 | 4-14 | 1117 |
| `CrabLesserStandard` | 1 | 1 | 32 | 7916 |
| `FireflyNormalStandard` | 0.8 | 3 | 14-17 | 1300 |
| `FlowerPoisonousStandard` | 0.9 | 1 | 31 | 5640 |
| `FlowerStandard` | 0.85 | 5 | 25-29 | 5623 |
| `FunguarLesserStandard` | 0.9 | 41 | 1-16 | 909 |
| `GlirulusStandard` | 0.85 | 3 | 39-41 | 6137 |
| `GoblinBommerGlaStandard` | 1 | 1 | 67 | 8445 |
| `HareStandard` | 0.8 | 49 | 1-14 | 510 |
| `LadybugStandard` | 0.85 | 4 | 26-29 | 5666 |
| `LizardmanPugilistStandard` | 1.05 | 1 | 88 | 9235 |
| `MoleMoleStandard` | 0.9 | 2 | 3-5 | 1287 |
| `MonkeyLesserStandard` | 0.9 | 50 | 10-31 | 147 |
| `NuteaterStandard` | 0.85 | 3 | 25-32 | 3587 |
| `OgreLesserStandard` | 1.1 | 4 | 80-84 | 9196 |
| `OrebeetleLesserStandard` | 0.85 | 1 | 18 | 9284 |
| `PetitghostLesserStandard` | 0.9 | 3 | 1-22 | 1326 |
| `PiranhaSandyStandard` | 0.27 | 4 | 30 | 5815 |
| `SerowFemaleStandard` | 0.9 | 2 | 25-26 | 3600 |
| `SlugLesserStandard` | 0.85 | 2 | 24-26 | 97 |
| `SpiderChildStandard` | 0.95 | 1 | 36 | 8432 |
| `WolfStandard` | 1 | 4 | 30-32 | 5593 |
| `YakFemaleStandard` | 0.29 | 2 | 30 | 7332 |
| `YakMaleStandard` | 0.27 | 2 | 30 | 6860 |

Inference: the server computed the stored potential from the same level base
as the client script, with one multiplier per kind of monster. That matches
the role of monster-base field 87 in `calcPotencial`.

## Evidence boundary

- The multiplier is derived from two recorded values. No capture carries it as
  a field of its own.
- The table is keyed by script class. It does not show that the retail server
  stored the multiplier per script class rather than per actor class or per
  actor.
- The `Levels` column gives the lowest and highest observed level, not every
  level between them. Other classes have no potential record in this input.
  The range 0.27 to 1.1 is not a limit of the value.
- No record shows a potential of -1 to -4, so the records give no
  notorious-monster rank.
