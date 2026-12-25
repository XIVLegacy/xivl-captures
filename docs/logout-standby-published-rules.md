# Published logout standby rules

The official manual describes a standby period when a player logs out while under
enemy enmity. These are documented rules, not an observation of 1.23b execution.

## Source identity and scope

The page is the official manual's [Launching & Closing the Game](http://lodestone.finalfantasyxiv.com/pl/guide/basis02.html),
row `launching-the-game` in the
[per-page inventory](../studies/lodestone-manual/derived/file-inventory.csv),
line 4. The findings below were read on 2026-12-24 from the Japanese
[archived page](https://web.archive.org/web/20130131073931/http://lodestone.finalfantasyxiv.com/pl/guide/basis02.html).
The archive dates the capture to 2013-01-31. The archived HTML, served without
the archive toolbar, is 50,615 bytes with SHA-256
`b90b10b708638071d3e12dc6d52b73d579ad04f6df7bb649ca04e2c4ca15d4dc`.
The rules are paraphrased from Japanese. They were not compared with the retained
transcription in [lodestone-manual](../studies/lodestone-manual/README.md).

The evidence class is `web-tables`, tier 3. First-party documentation
establishes intended behavior. Packet and video observations outrank it for
actual runtime behavior. The page does not name the patch it describes.

## Documented rules

The section on closing the game offers three choices: exit the game, return to
character selection, or cancel. One paragraph covers standby.

| Subject | Rule |
| --- | --- |
| Condition | The player's character is under enmity when logging out from the server. |
| Presentation | A widget shows that the logout is on standby. |
| Completion | The logout happens after a set time. |
| Player cancel | Choosing cancel during standby stops the logout. |
| Enemy attack | Being attacked by an enemy during standby stops the logout. |

## Limits

- The page gives no number for the set time. The
  [logout command contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/6be245b54d3c6f75e1977625e93721e914437853/docs/logout-command-contract.md)
  records a client countdown argument of 15 and marks its unit as inferred.
- Client text row 34135, quoted in that contract, says logout starts once battle
  ends. The manual instead describes a fixed wait, and does not say that enmity
  has to clear first.
- The page does not say whether an attack that misses stops the logout, or how
  the widget closes when an attack stops it.
- It states no rule for logging out without enmity.
