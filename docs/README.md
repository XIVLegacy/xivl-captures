# Documentation

Public documentation for `xivl-captures` starts with the catalog. Open the
relevant source or study bundle for its manifest, provenance, and findings.

## Documentation pages

- [Style guide](style-guide.md) - authored code, structured-data, and
  documentation conventions.
- [Catalog and Evidence](catalog-guide.md) - public discovery,
  evidence tiers, layer ownership, and the public/restricted boundary.
- [Packet Decode and Wire Order](pcap-decoding.md) - the pcap framing,
  lane, nested-event, and exact-order consumer contract.
- [Airship purchase, boarding and waiting evidence](airship-boarding-evidence.md)
- [Mob drops, crystal gating, and party loot evidence](mob-drops-party-loot-evidence.md)
- [World population and drop value evidence](world-population-value-evidence.md)
- [Combat sight detection evidence](combat-sight-detection-evidence.md)
- [Combat and quest-duty observations](combat-duty-observations.md)
- [Skirmish and Behest content evidence](skirmish-behest-content-evidence.md)
- [Raid entry announcements](raid-entry-announcements.md)
- [Primal quest announcements](primal-quest-announcements.md)
- [Repair rule announcements](repair-announcements.md)
- [Published Guildleve rules and reform intent](guildleve-published-rules.md)
- [Published Hamlet Defense rules](hamlet-published-rules.md)
- [Published Sanction rules](sanction-published-rules.md)
- [Published Caravan Escort Duty rules](caravan-published-rules.md)
- [Published logout standby rules](logout-standby-published-rules.md)
- [Published achievement unlock and reward rules](achievement-published-rules.md)
- [Battle Regimen announced rules and client limits](battle-regimen-source-evidence.md)
- [Gridania opening accounts and named-call evidence](gridania-opening-retained-evidence.md)
- [NPC nameplate startup work](npc-nameplate-startup-work.md)
- [Land-gathering observed sequence](land-gathering-observed-sequence.md)
- [EndEvent selector observations](end-event-selector-observations.md)
- [Fisher exit state and recipient evidence](fisher-exit-state-observations.md)
- [Selected class action behavior evidence](class-action-behavior-evidence.md)
- [Guildleve search point actor](guildleve-search-point-actor.md)
- [Actor potential observations](actor-potential-observations.md)

## AI-agent policy

- [AI-agent policy](ai_agents/README.md) - contribution and documentation
  rules for this repository.
- [Evidence and claims](ai_agents/evidence-and-claims.md) - evidence classes,
  provenance, and claim boundaries.
- [Comments and prose](ai_agents/comments-and-prose.md) - rules for code and manifest comments.
- [Retail input validation](ai_agents/retail-input-validation.md) - the
  restricted PCAP corpus check and its claim limits.

## Discovery entry points

- [Catalog registry](../catalog/index.yaml)
- [Compatibility aliases](../catalog/aliases.yaml)
- [Content-kind view](../catalog/by-content-kind.md)
- [Zone view](../catalog/by-zone.md)
- [System view](../catalog/by-system.md)
- [Progression view](../catalog/by-progression.md)
- [City-state view](../catalog/by-city-state.md)
- [Pcap scenario views](../catalog/scenarios/)
- [Evidence-class registry](../schemas/evidence-classes.yaml)

## Study bundles

- [Battle Result Packet Backfit](../studies/battle-result-backfit/)
- [Battle-Result Actor Join](../studies/battle-result-actor-join/)
- [Director Wire Identity Verification](../studies/director-wire-identity/)
- [Guildleve Journal Command Wire Census](../studies/guildleve-journal-command-wire/)
- [Regional Guildleve Publisher Contract](../studies/regional-guildleve-publisher-contract/)
- [Request Warden and NMRush Caller Bindings](../studies/request-nmrush-caller-bindings/)
- [Actor Property Stream Hash Catalog](../studies/property-stream-hash-catalog/)
- [Equipment Property Correlation](../studies/equipment-property-correlation/)
- [bluegartr FFXIV 1.x Community Stat Testing - Web Tables](../studies/bluegartr-stat-tests/)
- [eLeMeN FF14 1.x Battle Class Actions - Web Tables](../studies/elemen-battle-actions/)
- [eLeMeN FF14 1.x Regional Battlecraft Leve Objectives - Web Tables](../studies/elemen-battlecraft-leve-objectives/)
- [eLeMeN FF14 1.x Bestiary and NM - Web Tables](../studies/elemen-bestiary/)
- [eLeMeN FF14 1.x Food and Medicine Effect Magnitudes - Web Tables](../studies/elemen-consumable-effects/)
- [eLeMeN FF14 1.x Crafter and Gatherer Actions - Web Tables](../studies/elemen-craft-gather-actions/)
- [eLeMeN FF14 1.x History - Removed-System Milestones - Web Tables](../studies/elemen-history-removed/)
- [eLeMeN FF14 1.x Instanced-Content Entry Rules - Web Tables](../studies/elemen-instanced-content-entry-rules/)
- [eLeMeN FF14 1.x Level / EXP Growth - Web Tables](../studies/elemen-level-exp/)
- [eLeMeN FF14 1.x Play Guide - Weather Legend, Aethernet, Market Tax - Web Tables](../studies/elemen-playguide/)
- [eLeMeN FF14 1.x Quest EXP Rewards and Walkthroughs - Web Tables](../studies/elemen-quest-rewards-walkthroughs/)
- [eLeMeN FF14 1.x Shop Item-to-NPC Sales Edges - Web Tables](../studies/elemen-shop-inventory/)
- [eLeMeN FF14 1.x Site Archive - HTML Mirror of Digested Sections](../studies/elemen-site-archive/)
- [eLeMeN FF14 1.x Zone Guide - Weather, Aetheryte, Adjacency - Web Tables](../studies/elemen-zone-guide/)
- [Gamer Escape FFXIV 1.x Item and Mob Tables - Web Tables](../studies/gamerescape-tables/)
- [kanican FFXIV 1.x Combat Theorycrafting - Web Tables](../studies/kanican-tables/)
- [FFXIV 1.x Lodestone - A Beginner's Guide to Eorzea](../studies/lodestone-beginners/)
- [FFXIV 1.x Lodestone Dev Posts and Patch Notes](../studies/lodestone-dev-patch/)
- [Official FFXIV 1.x battle patch notes](../studies/official-1x-battle-patches/)
- [FFXIV 1.x Lodestone Lore - GC Newsletters, The Last Word, Events](../studies/lodestone-lore/)
- [FFXIV 1.0 Lodestone Official Game Manual](../studies/lodestone-manual/)
- [Lobby Handshake Decryptability and Recipe Test](../studies/lobby-handshake-triage/)
- [Login 0x018A Main-Lane Neighborhood](../studies/login-018a-neighborhood/)
- [Login 0x0002 Same-Source Appearance Order](../studies/login-0002-appearance-order/)
- [Command Registration 0x0132 Wire Census](../studies/command-registration/)
- [Movement Speed Band Observations](../studies/movement-speed-band-observations/)
- [Client Position Report 0x00CA Observations](../studies/c2s-00ca-position-report/)
- [Client EventStart 0x012D Joins](../studies/c2s-012d-event-start/)
- [Client Equip and Soul Change 0x012D Tails](../studies/c2s-012d-equip-command-tails/)
- [Client Battle Engage and Disengage Order](../studies/c2s-battle-engage-order/)
- [Monster Position Records Around Monster Attacks](../studies/monster-attack-motion/)
- [Client Group Request 0x0133 Id](../studies/c2s-0133-group-request-id/)
- [Item Record Quality and Modifier Block](../studies/item-record-quality/)
- [Self Position Block at Map Changes](../studies/seam-self-position-block/)
- [Status Wire Projection Census](../studies/status-wire-projection-census/)
- [World Party-Chat 0x00C9 Contract](../studies/world-party-chat-00c9-contract/)
- [Retail NPC and Self-Repair Contract](../studies/retail-repair-contract/)
- [The Bowl of Embers (Ifrit) - Video Breakdown](../studies/primal-battle-ifrit-bowl-of-embers/)
- [Lord Errant - Sampled Video Observations](../studies/main-scenario-lord-errant-video-breakdown/)
- [Favored Destinations, Teleport Anima Cost and Full Quest Journal](../studies/teleport-favored-destinations/)
- [Toll of the Warden - Sampled Video Observations](../studies/main-scenario-toll-warden-video-breakdown/)
- [Impish Impositions - Sampled 2011 Video Observations](../studies/seasonal-impish-impositions-video-breakdown/)
- [Wanted Faction Leves - Sampled Objective Widget Observations](../studies/battlecraft-leve-wanted-video-breakdown/)
- [Caravan Escort Completion - Sampled Video Observations](../studies/grand-company-caravan-escort-video-breakdown/)
- [Market Ward Surcharge - Sampled Video Observations](../studies/player-economy-ward-surcharge-video-breakdown/)
- [SE Forum Multi-Meld Displayed Rates - Web Table](../studies/se-forum-forbidden-meld-rates/)

## Promoted study note

- [Elemen client cross-check](../studies/elemen-bestiary/derived/client-crosscheck.md)
  - citable method and findings for joining eLeMeN fields to the 1.23b
    client data used by the `elemen-bestiary` study.
