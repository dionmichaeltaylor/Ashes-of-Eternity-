# Ashes of Eternity | Story bible and lore audit

**24 December 2026 · Spoilers · Working reference for owner review.** Source snapshot U at 7ac59b1a. The opening and interface briefs are proposals. They cannot establish history by repetition.

## How to read the evidence

- **Confirmed** means explicit in the owner's creative brief (O). **Established** means a project text states it, with scope given below. **Legacy** describes a previous playable continuity or older plan. **Proposed** requires approval. **Open** marks missing evidence. A character's testimony can be established dialogue and still be wrong about the world.
- **U** [Review](REVIEW.md), [Camera](Camera.md), [Handoff](Handoff.md), [Dev log](DevLog.md), [Creature direction](CreatureDirection.md), [Ashen Hollow](AshenHollow.md), [Blood and hits](BloodAndHits.md). Review supersedes Handoff on build state. Camera supersedes all alternate perspectives.
- **W** [GameSpec](GameSpec.md) §§3–5, Corruption, The Herd v2, Region look, World layout and Classes and perks. The map and late perk names are planning material.
- **G** [area brief](../../docs/GREYHAVEN_AND_FORSAKEN_CHAPEL_BUILD_SPEC.md), [0.4 status](../../docs/BUILD_STATUS.md), [story script](../../crypt/scripts/story.gd) village, talk_elira, chapel and shrine sequences, [area titles](../../crypt/scripts/main.gd). Also present in the paused areas lineage. These establish what was written for Godot. Only U establishes Unreal delivery.
- **V** [level order](../../LEVELS.md), [browser valley](../../game/valley.js), [browser skills](../../game/data.js), [README](../../README.md). Older Forsaken Valley exploration and crypt plans.
- **C** [three classes §4.3](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/blob/db2258b2/unreal/Docs/THREE_CLASS_PROGRESSION_AND_ULTIMATES.md), [equipment](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/blob/db2258b2/unreal/Docs/EQUIPMENT_APPEARANCE_AND_VISUAL_PROGRESSION.md), [review](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/blob/c0091ea6/unreal/Docs/CLASS_AND_ABILITY_DESIGN_REVIEW.md), [presentation](https://github.com/dionmichaeltaylor/Ashes-of-Eternity-/blob/c0091ea6/unreal/Docs/CLASS_ABILITY_AND_ULTIMATE_PRESENTATION_BRIEFS.md). Design branches, no claim of implementation.
- **Audit scope.** Checked the trees of all 24 visible branch heads, including main, crypt, areas, rpg, the chapel, class and FX branches and picture branches. Reviewed Unreal history subjects and project PR descriptions, then traced narrative documents and relevant scripts. Cross-checked the 23 December Game Breakdown §§3–4 and the earlier full-game archive. They carry the imperial premise and leave valley story work open. World/gore archive inventory concerns art. No separate authoritative creation outline located. This is a source audit, not a claim to have reconstructed deleted or private history.

## The limits of creation lore

**Confirmed O.** Seven Architects are central to creation. The protagonist is the Original Living Vessel, associated with the Void Knight. **Established W.** Malachar discovers evidence of seven celestial Architects and seeks their remaining power. **Established C design.** Seven Ebon Reliquary fragments gate seven Archmage trees through story progress. A fragment, a person and a power tree are three different records. The count alone cannot identify the seventh creator.

| O + C association | Fragment | Demonstrable design domain | Ultimate | Open biographical question |
|---|---|---|---|---|
| Aethros | Heart of Creation | Restoration, growth, living constructs | Genesis Reborn | What did Aethros bring into existence? |
| Orathis | Crown of Dominion | Force, protection, control | Absolute Dominion | What limits did Orathis accept on control? |
| Morvath | Veil of Death | Souls, spectral form, drain | Requiem of Souls | What is Morvath's relation to death and to the Vessel? |
| Nyxara | Eye of Eternity | Perception, hidden knowledge | Omniscient Revelation | What could Nyxara know and withhold? |
| Tharion | Hand of Matter | Matter, terrain, constructs | Worldforged | Which surviving works, if any, are Tharion's? |
| Elyndra | Hourglass of Eternity | Time and displacement | The Frozen Moment | How far does temporal power extend? |
| Original Vessel | Soul of Creation | Combined mastery | Sovereignty | Creator, recipient, successor or another relationship? |

**Hard continuity exclusions (C).** Morvath is not inside Malachar. The protagonist is not Morvath reincarnated. No text here establishes the builders of the Reliquary, the reason for its division, the fate of each Architect, alliances, betrayals, family ties or character voices. Do not equate Orathis with imperial ideology or assign the chapel relic to Tharion on the strength of a hand motif. Keep performances, portraits, hymns and marketing copy about these relationships on hold.

### History in evidence order

1. **Open before creation.** No verified first substance, prior void, origin of consciousness or order of emergence. “Void” in a class system cannot date existence.
2. **Confirmed creation connection (O).** The seven shape the creation mythology. How Eryndor acquired matter, life, time or mortality, and whether a single fracture occurred, remain open.
3. **Established setting (W).** Aetherdeep contains knowledge older than humanity. This does not date every city or identify its people. Seven statues in the proposed Architect Hall and seven chapel hollows in G are separate observations.
4. **Established imperial ambition (W §3).** Emperor Malachar Veyr, an ancient human ruler, sees free will as the cause of human misery. He intends to absorb remaining power and become God Emperor. He offers an end to war, hunger born of poverty, illness and rebellion through immortal obedience. That is his promise. Neither ascension nor its benefits are a completed event. His discovery predates his ambition as described. Its date relative to the chapel is unknown.
5. **Legacy present (G).** Last week of harvest, Valtheria. A traveller arrives alone by the west road. The village still functions. A closed southern road has raised prices, water tastes of iron, livestock are hurt and a man has failed to return. These clues give no reliable date for the world's first corruption.
6. **Legacy sequence (G).** Search, rescue, Ashfall, flight, chapel, shrine. The script stops providing campaign answers there. The open crypt survival mode supplies no canonical ending. No source here fixes the interval between any awakening and arrival.

## People and places

| G character or witness | What the player can learn | Writing boundary |
|---|---|---|
| Elira | Waits near her cottage north of the well for her brother Tam. Offers something of their mother's associated with keeping the river off. | Staying behind is her way of making sure someone is home. Avoid reducing her to a quest marker. The object does not settle Water/Blood. |
| Tam | Went to mend the far fence beyond the wheat, south and east. Reports a sheep-like thing opening. Needs protection and returns with the player. | A witness, unable to name the species. No confirmed fate beyond the escape call. |
| Harl, Oswin, Bram | Strange smell in the soil, injured sheep, a good harvest and an anxious horse. | Farmers observing their work. Their accounts need no occult vocabulary. |
| Wend | Sells necessities, knows the cost of a blocked road and warns about the priest seeing a staff. | The remark assumes visible equipment. Gate it on an equipped staff. |
| Father Aldous | Knows the village bell is used for weddings and fires and speaks of an older chapel eastward. Questions who rings during the attack. | His ignorance of the builder is evidence of lost knowledge, not supernatural construction. |
| Voice in smoke | Orders the fleeing spared in favour of taking the one who burns. | Speaker, target and allegiance unverified. Revisit the line for non-fire paths. |

**G encounter record.** Help Tam, defend him, bring him back. The bell interrupts ordinary life. Hold the green through three waves as villagers flee. Greyhaven can be revisited burnt. The east road leads past woodland and a stag to the Forsaken Chapel, court, nave, side chamber, shrine and stair. The Choir of One breaks its voice, creating a vulnerability. The chapel title says its bell has been silent for three centuries. Keep that distinct from the village alarm. The crypt title addresses a sleeper without identifying either speaker or listener.

**Clues that must survive adaptation (legacy, pending approval).** A second hand adds a brother to a board of missing animals. An erased grave credits a woman with planting an unforgiving wood. A warm ringed finger bone carries a warning about the first storm. Behind the altar, six seats have been worn smooth and a seventh was broken with a hammer from within. None names its owner. The script permits the stair after the Choir even before altar interaction. Decide separately whether the clue must be mandatory.

### Eryndor atlas (W, boundaries and place list provisional)

| Region | Human or supernatural pressure | Places and production cues |
|---|---|---|
| Valtheria | Rival noble houses, civil war, imperial expansion | Highmere, Aldenfell, Corwick, Greywatch Keep. Greyhaven per G. Wheat, worked oak, roofs and smoke. |
| Hollowwood | Land blight, lost settlements, nature spirits | Mosswake, Hollow Shrine, Weeping Tree. Reflect trunks in black water. Spirits have no established Architect lineage. |
| Drakmor | Dragon cults and parties seeking destructive magic | Mount Veyrath, Cinderhold, Ashgrave. Ash settles in the joints of old fortifications. |
| Aetherdeep | Subterranean civilization, laboratories and prehuman knowledge | Gate, Glass Forest, Kar Veyl, Drowned Vault, Foundry, Architect Hall, Long Dark. Crystals and machinery do not establish who built them. |
| Shattered Coast | Trade, pirate kingdoms, fishing communities, contested routes | Saltmourne, Gullrest, Blackwake, Lantern Point. Rope wear, salt and repaired timber. |

W proposes an 8 km square. **V route**, not a sixth confirmed kingdom: Forsaken Village and Chapel Crypt → Shallow Graves and Burnt Farm → Blackwater Mine → Hollow Shrine → Thrall Camp → Weeping Tree → Malachar's Vault. V uses a valley-scale route where W places some sites in Hollowwood. Preserve both scales until geography is signed off. Shrine choice, prisoners, village recovery and vault ending are planning hooks. No verified roster of named houses, companion arcs, divine pantheon or prehuman dynasties. Imperial troops, thralls, villagers and cults do not establish formal faction membership for any named NPC.

## Corruption and magic

**W distinguishes causes visible in bodies.** Regional blight progresses from coat loss and clouded eyes through swollen joints, spurs, broken symmetry and fused anatomy. Cleansing should be visible in wildlife. Thralls bear imposed regular scars, iron and armour integrated into reshaped tissue by rank, independent of local blight. No evidence proves the Emperor caused all blight or the Ashfall. U requires plausible weight, asymmetry and human or animal anatomy beneath damage. The Ashen Hollow is a roughly 2.1 m hunched corrupted person with rooted bone crown, cowl and dim violet eyes, still at sculpt stage. Its allegiance is unknown. Rejected Husk bodies are no visual precedent.

**Other encounters.** V links the Crusher with the farm, Split Stag with the mine and the Herd with the tree. W's first-sighting plan joins three stags and ends with every loose head suddenly still. Retain simultaneous stillness. Retire the obsolete close-up. This encounter belongs later, outside the opening.

**Approved structure O, design C.** Level 100, eight active slots separate from basic attack, evade and consumables. Archmage uses Mana for Fire/Ruin, unresolved Water or proposed Blood/Sacrifice, Earth/Creation, Lightning/Storms and Celestial/Eternity. Void Core has its own path and Eternal Vessel ultimate. The seven powers are separately story-gated. Warrior spends Fury on Guardian (sword and shield, Iron Dominion), Destroyer (great weapons, Executioner's Judgment), Berserker (dual wield, Bloodstorm) or Ravager (axe, Headsman's Reckoning). Archer/Rogue spends Focus on Marksman (Heaven's Judgement), Assassin (Thousand Cuts) and shared Survival. Equipment cannot convey Archmage systems to other classes. Wounds are independent of school choice. Test armour is temporary. Start in modular rags. The title Void Knight has no verified investiture scene.

**Long arc W §§3–4.** Confront Malachar. Let the player encounter the appeal and cost of enforced safety. Reputation, political influence, companion loyalty, settlement condition, forbidden magic and delayed consequences inform different endings. Destruction and rebuilding make history legible. These are ambitions. No authored final choice or fixed winner located.

## Decisions and release boundaries

| Conflict or missing source | Question for owner | Safe treatment pending answer |
|---|---|---|
| O and C seven associations vs W “Eighth Architect” perk | Is the Vessel one of the original seven, and is the perk obsolete or meaningful? Who made the Vessel and when did the Void Knight name arise? | No eighth figure, no seventh portrait, no origin narration. |
| Private outline referenced by U | Supply creation order, each personality and bond, losses, Reliquary history, cause of blight, Ashfall and present whereabouts. What does the protagonist remember? | No cosmological flashback or attributed supernatural voice. |
| V ruined village/first staff vs G living Greyhaven | Same place at different dates or distinct settlements? Which starts Unreal, and when is a first weapon earned? | Proposed pre-Ashfall lane. No grant or weapon assumption. |
| G Water vs C Blood and U unresolved school | Which replaces the other? Does Elira's reward change? | Reserve the slot internally, omit disputed names from player-facing builds. |
| O protagonist vs C class-exclusive abilities | Does every class share the identity? What replaces fragment rewards on the other paths? | Class-neutral arrival and no Core reveal. |
| W six schools and open paths, U Camera next four slots vs O | Owner brief establishes three classes and eight active slots. Is four a temporary development milestone? | Design for eight. No claim that eight are live. |
| G chapel clue vs broader campaign | Is the altar required, who broke the seat, who speaks in smoke, what happens after the shrine? | Keep the clue local. Avoid a named answer in captions or achievements. |

**Proposed editorial rule.** Use the missing-person board for early public copy, the bell for sound continuity and delayed physical damage for later quests. Reserve true names, fragment order and the shrine solution for owner-cleared material. Update each open row with source, decision and affected scenes before promoting it to canon.
