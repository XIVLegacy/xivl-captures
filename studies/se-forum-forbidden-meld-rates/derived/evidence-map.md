# Evidence map - multi-meld displayed rates

Study id: `se-forum-forbidden-meld-rates`. Evidence class: `web-tables`, tier 3, CALIBRATION grade.
F1 to F4 refer to the source record
`sources/se-forum-forbidden-meld-rates/objects/forum_meld_rate_readings.md`.

## Reported patterns

Every F1 ringband reading below comes from data that its author headed
`Previous Inconclusive Data`. So does the second F1 Gauntlets set.

- The first materia is always at 100% (F1, F3). The client dialogue recorded in
  [materia notes](../../gamerescape-tables/derived/materia-notes.md) also states
  that the first meld never fails.
- Each further materia lowers the rate. F1 gives 41 for a grade I Strength in
  slot 2 of a level 46 ringband and 35 for the same grade in slot 3. F3 gives 26
  then 12 on one hat.
- A higher grade already attached lowers the rate. Adding grade I Strength to the
  ringband reads 41, 38 and 33.5 over grades I, II and III.
- A higher grade being added lowers the rate. Over grade I the ringband reads 41,
  39.5, 38 and 34.5 for grades I to IV.
- The materia type matters in F1. Dexterity and magic critical read 0.5 to 1.5
  points below Strength at the same grade. That also holds when magic critical is
  the attached materia, so it is not a bonus for matching types. The posts do not
  isolate type from value.
- Double grade IV on NQ items reads 15.5 to 18 (F2, F3).
- Item quality adds 2 points for +1 and 3 points for +2 (F2).

## Conflicts

- F3 shows the materia value changing the rate within one grade: 24 against 28
  when the order of an 11 and a 15 Mind materia is reversed. In F1, post 8 says
  that the value made no difference for grade I Strength on a ringband. Post 1 of
  F1 points the other way: on one shield, slot and grade, +12 defense reads 16
  and +10 defense reads 19. That agrees with F3.
- F1 suspects that higher quality lowers the rate. F2 measures an increase.
- F4 reports 9 successes in about 50 attempts at a displayed 27, while its own
  attempt list marks 10. The post does
  not establish that the displayed rate was wrong.

## Limits

The numbers are reported displays, not results of controlled trials. They do not
give a formula, rounding, a minimum, or the effect of item level. The patch
behind each reading is unknown, so a change between 2011 and 1.23b is not
excluded. No rate curve is promoted.
