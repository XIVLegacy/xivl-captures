# Published achievement unlock and reward rules

The official manual describes locked achievement categories, the NPC talk that
unlocks each one, and reward collection from the same NPC. These are documented
rules, not an observation of 1.23b execution.

## Source identity and scope

The page is the official manual's [Achievements & Titles](http://lodestone.finalfantasyxiv.com/pl/guide/achieve01.html),
row `achievements-and-titles` in the
[per-page inventory](../studies/lodestone-manual/derived/file-inventory.csv),
line 29. The findings below were read on 2026-12-24 from the Japanese
[archived page](https://web.archive.org/web/20130131072914/http://lodestone.finalfantasyxiv.com/pl/guide/achieve01.html).
The archive dates the capture to 2013-01-31. The archived HTML, served without
the archive toolbar, is 61,898 bytes with SHA-256
`84500e873ad048f64333a4190635ab8adfba78fb8faa3e82a14d4f71f9dee882`.
The rules are paraphrased from Japanese. They were not compared with the retained
transcription in [lodestone-manual](../studies/lodestone-manual/README.md).

The evidence class is `web-tables`, tier 3. First-party documentation
establishes intended behavior. Packet and video observations outrank it for
actual runtime behavior. The page does not name the patch it describes.

## Category unlock

- Every category starts locked. Its achievements are not listed while it is
  locked.
- Talking to the category's NPC unlocks it and shows a notice. The list then
  shows the achievements in that category.
- An achievement cannot be completed while its category is locked. Progress
  toward its conditions is still recorded during that time.
- The Grand Company category needs official enlistment in a Grand Company. The
  player has to talk to the NPC of the company they belong to.

The [achievement NPC table](../studies/lodestone-manual/derived/tables/achievement-npcs.csv)
owns the category, NPC and location list.

## Completion and rewards

- Meeting a listed condition shows a notice on screen. Every completed
  achievement gives achievement points. They are a measure of progress and are
  not exchanged for items.
- Some achievements also give an item or a title. The player collects the reward
  by talking again to the NPC who unlocked the category, after completing the
  achievement.
- Three Item category achievements, for the Templar, Buccaneer and Harlequin
  sets, are completed by talking to the NPC while wearing the required items.

## Limits

- The page does not say when an achievement whose conditions were met before the
  unlock is completed: at the unlock, or at the next progress event.
- It does not say whether one talk pays one reward or all pending rewards, or
  what happens when the inventory is full.
- It states no time limit for collecting a reward.
- The [achievement talk contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/6be245b54d3c6f75e1977625e93721e914437853/docs/populace-achievement-talk-contract.md)
  owns the client's unlock and reward methods. The manual does not show which
  arguments a server supplied.
