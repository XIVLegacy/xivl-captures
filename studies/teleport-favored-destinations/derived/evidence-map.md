# Evidence map

Study id: `teleport-favored-destinations`.

Evidence classes follow the [evidence-class registry](../../../schemas/evidence-classes.yaml).
Client data and client scripts are cited from their own repositories. They show
what the 1.23b client does. They do not show what a server sent or charged.

Video frame ids V1 to V5 refer to the source record
`sources/teleport-favored-destinations/objects/teleport_menu_video_observations.md`.

Client sheet rows below come from the `2012.09.19.0001` extraction whose file
hashes are pinned in `xivl-client-data:manifests/tables.json`.

## Destination ids

`aetheryte` column 0 joined to `xtx_placeName` gives these English names.

| Group | Ids and places |
| --- | --- |
| A | 1280035 Camp Bluefog, 1280094 Camp Glory, 1280095 Camp Ever Lakes, 1280121 Camp Brittlebark, 1280122 Camp Revenant's Toll |
| B | 1280032 Camp Black Brush, 1280034 Camp Horizon, 1280064 Camp Emerald Moss, 1280065 Camp Crimson Bark, 1280092 Camp Dragonhead |

## Favored destinations

### Registration and fee

A camp gatewarden registers the camp for gil.

- Client data: `populaceCampMaster` rows 46, 48, 49 and 50 hold the menu entry,
  the explanation, the fee line and the confirmation. Row 48 says attunement
  reduces "the amount of anima required to travel to that location".
- Client script: the
  [camp contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/2fe0df547ab815f34756cd6ff4cd9841fde827ba/docs/camp-favored-destination-client-contract.md)
  selects the amount for row 49 from the camp. The amounts are displayed
  values, not an observed debit.
- `web-tables`: the [eLeMeN aetheryte table](../../elemen-zone-guide/derived/aetheryte.csv),
  column `gil_cost`, agrees with the client amount for all 22 camps. The source
  heading for that column marks it as favorite registration. It is not a
  teleport price, although the zone-guide pages describe it with that word.

| Fee in gil | Camps |
| ---: | --- |
| 500 | Bearded Rock, Bentbranch, Black Brush |
| 1000 | Skull Valley, Emerald Moss, Drybone |
| 2000 | Bloodshore, Tranquil, Horizon |
| 3000 | Glory |
| 4000 | Bald Knoll, Iron Lake, Nine Ivies, Dragonhead, Crooked Fork, Riversmeet, Broken Water |
| 5000 | Crimson Bark, Bluefog, Ever Lakes, Brittlebark, Revenant's Toll |

### Discount, slots and limits

The official
[version update details of 11/25/2010](http://lodestone.fragmenterworks.com/pl/topics/detail_id=159e4a58b58fd0214620ec8d64ddd138d5ab599e),
read from a third-party Lodestone mirror, introduced the feature:

> By paying a small fee of gil to an aetheryte camp's gatewarden, players can
> now register the location as one of their Favored Destinations. Up to three
> locations can be registered in this way.
> Teleportation to a favored aetheryte requires only half the anima of normal
> teleportation.
> City-state aetheryte plazas cannot be registered as Favored Destinations.

The same update halved the anima cost to a city-state plaza. The late
[official manual](http://lodestone.fragmenterworks.com/pl/guide/aetheryte01.html)
still states a fee and up to three camps.

- Video, V1: three favored entries. Nine Ivies and Iron Lake cost 3 against 6
  for other camps outside the player's region. Dragonhead costs 2 against 4
  for other camps inside it.
- Client script: the camp method takes three current destinations, fills the
  first empty one, and otherwise asks which to replace with `populaceCampMaster`
  rows 53 to 60. `xtx__text_ui` row 10307 is `Favored Destinations`.
- No level, rank, Grand Company or attunement requirement appears in the notes,
  the manual or the camp method. A server-side requirement is not excluded.
- No later change to the fee, discount or slot count was found. Not every
  later patch note was searched.

## Teleport cost to groups A and B

### Client behavior

The
[list widget contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/2fe0df547ab815f34756cd6ff4cd9841fde827ba/docs/aetheryte-list-widget-contract.md#destination-slot-restoration)
records that `TeleportCommand.eventAetheryte` sets the displayed cost of group A
to zero always, and of group B when `worldMaster:_getSpecialEventWork(9)`
equals 20. It also records that a slot supplied with cost zero is left out of
the list before that override.

Inference from that control flow: a listed row that reads `Anima: 0` was
supplied with a nonzero cost and zeroed by the client. A group B row at 0 on
this list path therefore means the work word was 20. No capture holds that
value. The word is the first server-supplied `uint16` of opcode `0x0196`, as in
`xivl-decomp:docs/event/seasonal-control-plane.md`.

### Official notes

[Patch 1.23b notes](https://forum.square-enix.com/ffxiv/threads/54142), posted
09-12-2012:

> [dev1486] Teleporting to the aetheryte camps listed below no longer costs
> anima.

The camps listed are group A. The preceding entry, `[dev1485]`, says Atomos
"now appears" at group B and states no cost change there. The
[1.23a notes](https://forum.square-enix.com/ffxiv/threads/51545), entry
`[dev1476]`, had added Atomos at group A.

### Video

| Camp group | V2, 2012-09-21 | V1, 2012-10-23 | V3, 2012-11-02 and V4, 2012-11-12 |
| --- | --- | --- | --- |
| A | Glory, Ever Lakes and Bluefog listed at 0. Glory and Bluefog teleports log no cost line | All five listed at 0 | Bluefog listed at 0 in both, Brittlebark and Revenant's Toll in V4 |
| Black Brush, Horizon | 6 | 6 | 0 in both |
| Emerald Moss | 6, and a logged charge of 6 | 6 | V3 logs the teleport with no cost line |
| Crimson Bark | 6, and a logged charge of 6 | 6 | Not seen |
| Dragonhead | 3, against 6 for Riversmeet | 2 as a favored camp | Not seen |

So group B was not free in V2 or V1. Black Brush and Horizon were free in V3
and V4, and V3 is consistent with a free Emerald Moss. Neither Crimson Bark nor
Dragonhead is observed at zero. The change date and its official announcement
are not established.

A community row in [Gamer Escape mob table](../../gamerescape-tables/derived/mobs.csv),
revision dated 2012-09-14, separates inactive Atomos from active ones that
spawn nightly. It does not state a teleport cost.

No source here ties a free teleport to Hamlet Defense or a primal. The client
does not name the event behind value 20.

## Aetherial gate cost

- Client data: `aetheryteChild` row 23 and `aetheryteParent` row 5 carry a fixed
  `(anima cost: 1)` label. `aetheryteChild` row 31 and `aetheryteParent` row 145
  take the amount as an operand.
- `packet-capture`: member `party_battle_leve.pcapng`, SHA-256
  `6327e5e1f5cbd51a9baaa9bcbacf53ca51c50a98fe4b66ae3e6bdecd9198089f`, s2c
  `0x0130`, calls `eventAetheryteChildSelect` with `true`, `1280062`, `95`, `1`.
  These are the parent Camp Bentbranch, the anima held and the required amount.
  The capture shows the supplied amount, not a debit.
- Video, V2: a child gate menu offers Camp Crimson Bark at cost 1.
- Video, V4: a child gate menu offers Camp Brittlebark, a group A camp, at
  cost 1. The label is fixed text, so this does not show whether a gate to a
  free parent was charged.

## Base costs from packets

`packet-capture`, s2c `0x0130` `delegateCommand` for `eventAetheryte`. Costs are
listed in slot order. Region 3 is Gridania then camps 1280062 to 1280066.
Region 1 is Limsa Lominsa then camps 1280002 to 1280006.

| Member | Region and costs | Chosen id, cost, anima before |
| --- | --- | --- |
| `teleport_to_camp_tranquil.pcapng` | 3: 2, 4, 4, 2, 4, 4 | 1280066, 4, 100 |
| `teleport_to_gridania.pcapng` | 3: 2, 4, 4, 2, 4, 4 | 1280061, 2, 96 |
| `teleport_to_camp_nine_ivies.pcapng` | 1: 3, 6, 0, 0, 6, 6 then 3: 3, 6, 6, 3, 6, 6 | 1280063, 6, 94 |

Member hashes are in [the corpus manifest](../../../sources/pcap-1.23b/manifest.yaml).
The chosen id, cost and anima are the operands of worldMaster message 34101.

- The held anima falls from 100 to 96 and then to 94 across the three members.
  Those steps equal the displayed costs of the preceding teleports.
  Regeneration between recordings is not measured.
- Camp costs are 6 from another region. City costs are 3. The lower sets, 4 and
  2, fit a player inside the region. That reading is an inference.
- 1280064 Camp Emerald Moss is priced at half in all three. The cause is not
  established. A favored registration would produce it.
- Every retained `0x0196` packet in the corpus carries 0 in the first
  `uint16` word, and these lists price 1280064 and 1280065 above zero.

## Full quest journal

- Client data: worldMaster 25234 is
  `You cannot accept any more quests at this time.` Its
  `_worldMasterLogCategory` value is 68, the value also held by rows 25233,
  34101 and 34115. Video V2 and V3 show row 34101 lines in different log
  windows, so the category does not by itself name a tab.
- Client scripts: no decoded script refers to 25234.
- Client script: `QuestBaseClass.processReleaseQuest` opens a picker. The
  [quest release contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/2fe0df547ab815f34756cd6ff4cd9841fde827ba/docs/quest-npc-presentation-helpers.md#quest-release-result)
  records that `askSelectReleaseQuestWidget` opens `Ask/JournalListWidget` in
  mode 5, lists the scenario quest rows, and returns the selected quest. The
  method itself sends no abandon request.
- Client script: the offer window shows held and maximum counts and does not
  disable `Undertake` when they are equal, as in the
  [quest detail contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/2fe0df547ab815f34756cd6ff4cd9841fde827ba/docs/quest-detail-widget-contract.md).
- Video, V2: the journal shows `Quests 7 / 16`.

The picker and the message both exist in the client. No capture or video here
shows either one in use. Which the retail server sent on a full journal, and in
what order, is not established.

## Conflicts

- The 1.23b notes name only group A as free. V3 and V4 show group B camps free
  in November 2012. The notes predate those frames, so this records a later
  state and does not contradict them.
- The zone-guide pages call `gil_cost` a teleport cost. Client row 49 and the
  source heading identify a registration fee.

## Open items

- A gatewarden registration capture or video.
- The date and trigger of the group B change, and frames for Crimson Bark and
  Dragonhead in that state.
- The charge for a gate return to a free parent.
- A recording of an accept attempt with 16 quests held.
