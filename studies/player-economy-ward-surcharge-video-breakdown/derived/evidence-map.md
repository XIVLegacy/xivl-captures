# Evidence map - market ward surcharge

Study id: `player-economy-ward-surcharge-video-breakdown`. Each claim below carries its own evidence class. V1 to V4 refer
to the source record
`sources/player-economy-ward-surcharge-video-breakdown/objects/ward_surcharge_observations.md`.

## Listing surcharge

`notes-and-transcripts`, tier 2:

- 2% is displayed for items of a type that the ward's entry message lists as
  reduced: a helm and a war garb item in Armorfitters Row (V1), and Fire
  Crystals in Crystaliers Row (V3).
- 5% is displayed for Cotton Bolls and Flax in Crystaliers Row (V2), which are
  not among its listed types.
- 5% is displayed for an Over-aspected Crystal in V4, uploaded on 2012-09-21 and
  titled for patch 1.23b. The ward is not identified in the reviewed frames.

Every displayed amount equals price times rate. At 270 gil and 2% the
product is 5.4 and the window shows 5, so the per-unit amount is not rounded up.
The whole-listing amount is taken from the total price: 972 is 2% of 48,600, not
180 times 5. The samples do not separate rounding down from rounding to nearest.

The [bazaar tax contract](https://github.com/XIVLegacy/xivl-client-scripts/blob/6be245b54d3c6f75e1977625e93721e914437853/docs/market-ward-item-category-and-bazaar-tax.md)
records that the client halves the supplied tax for a matching item and rounds
down. INFERRED: a supplied tax of 5 gives the displayed 2 and 5. The
contract's amounts are also rounded down.

The [market tax table](../../elemen-playguide/derived/market-tax.csv) lists the
reduced types for each ward.

## Item search purchase surcharge

This is a separate charge added to the buyer's total.

- Official [patch 1.20 notes](https://forum.square-enix.com/ffxiv/threads/32606),
  post 4, read 2026-12-24: purchases made directly from the item
  search screen carry a 5% surcharge that does not exceed 4,000 gil. The thread
  gives two release dates: 2011-12-19 in post 1 and 2011-12-20 in post 4.
- V1: the displayed totals 420, 32,340 and 68,628 equal the listed price plus
  5%. None of them reaches the cap.

## Payer and rate outside the wards

`web-tables`, tier 3, a single
[player post](https://forum.square-enix.com/ffxiv/threads/51072), post 2 by
Catapult, 2012-08-05, read 2026-12-24. The post describes the tax as a loss from
the seller's sale price. It gives 10% as the normal rate, 5% in any market ward
and, with stated doubt, 2% in the matching ward. The two ward rates agree with
the footage. The 10% rate and the payer have no second source here.

## Unverifiable

- A debit from the seller or the buyer at settlement.
- The rate outside the market wards.
- Whether the item search surcharge was unchanged in 1.23b.
