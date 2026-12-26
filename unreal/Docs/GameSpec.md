# ASHES OF ETERNITY
## Complete Game Design & Unreal Engine 5 Development Roadmap

**Project type:** Original open-world dark fantasy action RPG  
**Engine:** Unreal Engine 5  
**Primary platform:** Windows PC  
**Primary performance target:** 1920 × 1080 at 60 FPS  
**Development approach:** C++ foundation with Blueprint-driven gameplay systems  
**Project status:** Pre-production / architecture planning  
**Working title:** Ashes of Eternity

---

# 1. PROJECT VISION

Build an ambitious, immersive, **isometric** open-world dark fantasy action RPG in Unreal Engine 5.

The game should combine:

- The exploration freedom of Skyrim.
- The storytelling and moral complexity of The Witcher 3.
- The action combat of Dragon's Dogma.
- The spectacle and magic of modern AAA fantasy games.
- Environmental destruction and physics.
- Player-driven construction and reconstruction.
- Deep character development and progression.
- A completely original fantasy universe.

The central design philosophy:

**The player can destroy the world, rebuild the world, reshape the world and ultimately decide what kind of world humanity deserves.**

The player should feel powerful, but the world should remain dangerous, reactive and unpredictable.

This is not intended to be a simple RPG with a large map. It should be a world that remembers what the player has done.

# 2. CONFIRMED GAME DESIGN DECISIONS

These decisions have already been established and should not be unnecessarily revisited.

| Category | Decision |
|---|---|
| Camera | **Permanent isometric camera, no rotation, no other view.** Owner's decision, 24 December 2026. See `Camera.md`. It overrides any line below that says otherwise |
| Combat | Fast-paced action RPG |
| Magic | Unrestricted mastery of all schools |
| World | Fully open, seamless exploration |
| Story | Completely original |
| Morality | Branching decisions with meaningful consequences |
| Weapons | Swords, bows and staffs as primary weapon families |
| Progression | Independent weapon and magic skill trees |
| Destruction | Persistent environmental destruction |
| Reconstruction | Player-driven building and environmental restoration |
| Graphics | Scalable PC graphics settings |
| Target hardware | GTX 1660 6GB, 16GB RAM, Ryzen 7 |
| Performance goal | 1080p / 60 FPS |

Confirmed 22 December 2026:

| Category | Decision |
|---|---|
| Enemy look | Gruesome. Wildlife in corrupted areas is visibly mutated |
| Malachar's thralls | Scarred, mutated bodies, corrupted by his influence |
| Motion quality | Character, spell and enemy animation must be smooth and fluid. A release requirement, not polish |

The initial release should be single-player. Multiplayer is outside the initial scope.

# 3. STORY AND WORLD

## The world of Eryndor

A vast fantasy continent divided into five major regions, each with distinct cultures, environments, factions and conflicts.

### The five regions

**1. Valtheria — The Human Kingdoms**

A sprawling medieval region containing castles, cities, villages, forests, farmland and warring noble houses.

Main conflict: political instability, imperial expansion and civil war.

**2. The Hollowwood — The Cursed Forest**

An enormous ancient forest filled with corrupted wildlife, forgotten settlements, abandoned shrines and powerful nature spirits.

Main conflict: ancient corruption spreading through the natural world.

**3. Drakmor — The Ashen Wastes**

A volcanic wasteland containing dragon cults, ruined fortresses, lava fields and ancient underground structures.

Main conflict: powerful factions attempting to harness ancient destructive magic.

**4. Aetherdeep — The Underground Kingdom**

An enormous subterranean civilization containing ancient cities, crystalline caverns, abandoned laboratories and forgotten technology.

Main conflict: the discovery of dangerous knowledge that predates humanity.

**5. The Shattered Coast — The Eastern Territories**

An expansive coastal region with islands, port cities, pirate kingdoms, fishing settlements and maritime trade routes.

Main conflict: competing kingdoms fighting over trade, resources and territorial control.

These are initial world-design concepts. Their geography and exact boundaries will be developed during world production.

## Primary antagonist: Emperor Malachar Veyr

The main villain is an ancient human ruler who discovered the existence of seven celestial Architects.

He believes humanity's greatest weakness is free will.

His ambition is to absorb the remaining power of the Architects, ascend to godhood, become the God Emperor and unite humanity under an eternal empire.

His proposed world would eliminate war, poverty, disease and suffering through absolute control.

Humanity would become obedient, immortal and incapable of rebellion.

Malachar must be written as a compelling antagonist rather than an evil character without motivation.

His philosophy should occasionally make sense to the player.

## Narrative structure

- A central main storyline culminating in a confrontation with Malachar.
- Multiple major faction storylines.
- Optional companion storylines.
- Political conflicts and regional questlines.
- Hidden ancient civilizations.
- Legendary magical discoveries.
- Side quests that can have consequences many hours later.
- Multiple possible endings.

The player should not be forced into a traditional good-versus-evil identity.

The ending should reflect the player's actions, alliances, decisions and treatment of the world.

# 4. MORALITY AND CONSEQUENCES

Avoid a simple morality meter.

Instead, implement several interconnected systems:

- Reputation.
- Faction relationships.
- Companion loyalty.
- Political influence.
- Regional stability.
- Player actions and historical records.
- Settlement prosperity.
- Forbidden magic usage.

Example:

A village is attacked by imperial troops.

The player can defend it, negotiate an occupation or destroy both sides using forbidden magic.

Each action should affect the world.

Consequences might include:

- Villagers moving to other settlements.
- New factions gaining control.
- Companion relationships changing.
- Merchants refusing service.
- New quests becoming available.
- Political alliances forming or collapsing.
- Entire regions becoming hostile or peaceful.

Not every decision needs an immediate consequence. Some should take hours of gameplay to become apparent.

# 5. MAGIC SYSTEM

Magic is one of the game's defining features.

There should be no permanent restrictions preventing the player from mastering multiple schools.

Players should discover, unlock, upgrade and combine magical abilities.

## Six primary schools

### Blood Magic

- Blood manipulation.
- Blood draining.
- Crimson weapon creation.
- Blood tendrils.
- Life sacrifice.
- Enemy weakening.
- Magical guardians.
- Blood-based executions.

### Dark Magic

- Shadow manipulation.
- Void projectiles.
- Teleportation.
- Shadow creatures.
- Corruption.
- Gravitational abilities.
- Reality distortion.
- Summoning.

### Storm Magic

- Lightning strikes.
- Chain lightning.
- Localized thunderstorms.
- Electrified water.
- Wind manipulation.
- Tornadoes.
- Lightning-charged weapons.

### Pyromancy

- Fireballs.
- Firestorms.
- Explosive projectiles.
- Environmental ignition.
- Fire walls.
- Lava manipulation.
- Burning ground effects.

### Earth Magic

- Stone projectiles.
- Earth walls.
- Ground fissures.
- Stone armour.
- Golems.
- Terrain deformation.
- Structural destruction.
- Defensive fortifications.

### Celestial Magic

- Healing.
- Protective barriers.
- Radiant weapons.
- Purification.
- Time manipulation.
- Reality distortion.
- Ancient divine abilities.

Nature and restoration magic can initially be implemented as an additional specialization or subsystem, especially for environmental restoration and settlement development.

## Advanced spell modification

Players should modify individual spells rather than simply unlocking stronger versions.

Possible modifications:

- Increased radius.
- Increased duration.
- Greater damage.
- Additional projectiles.
- Homing.
- Delayed detonation.
- Environmental ignition.
- Spell chaining.
- Elemental infusion.
- Reduced casting time.

## Spell combinations

Allow compatible schools to interact.

Examples:

- Eventide + Storm: lightning interacting with a gravitational field.
- Eventide + Fire: a superheated gravitational vortex.
- Eventide + Blood: blood tendrils dragging enemies towards a singularity.
- Eventide + Earth: stone pulled from the ground and hurled outward.
- Water + Lightning: electrified water.
- Fire + Earth: molten terrain.

Combination spells should be discovered through experimentation, skill progression and world exploration.

# 6. SIGNATURE SPELL: EVENTIDE — THE HOLLOW SUN

This is the flagship dark magic ultimate ability.

The player extends their hand and creates a miniature black hole surrounded by crimson and purple magical energy.

On release, it forms a localized gravitational singularity.

### Primary behaviour

- Pulls nearby enemies towards the centre.
- Pulls loose environmental debris.
- Attracts nearby physical objects.
- Damages enemies caught in the field.
- Restricts enemy movement.
- Consumes eligible weakened enemies.
- Collapses in a powerful implosion.

### Execution restrictions

Low-health enemies can be consumed, but enemies above the execution threshold are pulled and damaged rather than instantly killed.

Initial balancing thresholds can be approximately:

- 75% health: gravitational pull.
- 40% health: pull, stagger and damage.
- 20% health: potentially lose resistance.
- Below 20%: eligible for consumption.

Bosses receive dedicated resistance and unique reactions.

### Eventide progression

Tier I: Gravitational Seed.

Tier II: Expanding Void.

Tier III: Matter Consumption.

Tier IV: Event Horizon.

Mastery: The Hollow Sun.

Mastery increases the spell's impact, range and environmental interactions.

The ability must be visually spectacular without requiring unrestricted physics simulation.

# 7. ADDITIONAL SIGNATURE ABILITIES

Develop a catalogue of unique magical abilities.

**Blood Reaver:** Create a floating crimson blade that attacks multiple enemies.

**Grasp of the Abyss:** Summon a giant shadow hand that grabs and crushes nearby enemies.

**Heaven's Ruin:** Summon a meteor that creates a crater and damages surrounding structures.

**Wrath of the Tempest:** Create a localized thunderstorm with independently targeting lightning strikes.

**Worldbreaker:** Tear open the ground and create enormous stone formations.

Each ability should have:

- Its own visual identity.
- Unique animations.
- Unique audio.
- Upgrade paths.
- Damage and status effects.
- Environmental reactions.
- Potential combination interactions.

# 8. WEAPONS AND COMBAT

## Primary weapon families

### Swords

- One-handed swords.
- Greatswords.
- Dual wielding.
- Parrying.
- Counterattacks.
- Executions.
- Weapon enchantments.

### Bows

- Longbows.
- Shortbows.
- Precision aiming.
- Elemental arrows.
- Explosive arrows.
- Poison arrows.
- Stealth attacks.

### Staffs

- Spell amplification.
- Faster casting.
- Spell chaining.
- Magical critical strikes.
- Summoning bonuses.
- Elemental specialization.

Additional weapons can include daggers, polearms and warhammers.

## Combat architecture

Combat should be fast-paced, responsive and visually impressive.

Implement:

- Light and heavy attacks.
- Weapon-specific combos.
- Dodging.
- Blocking and parrying.
- Lock-on targeting.
- Stagger.
- Knockback.
- Finishers.
- Status effects.
- Enemy-specific reactions.
- Boss mechanics.
- Magical ultimates.

Include optional blood effects, dismemberment and appropriate finishing animations.

Combat presentation should include dynamic music that changes with battle intensity.

## Enemy AI

Enemies should have distinct combat personalities.

Examples:

- Imperial knights: defensive, disciplined sword combat.
- Archers: ranged attacks and positioning.
- Mages: elemental spells and protective barriers.
- Corrupted creatures: aggressive close-range attacks.
- Assassins: stealth and ambushes.
- Bosses: dedicated phases and environmental mechanics.

Use a shared AI architecture with specialized behaviours and data-driven enemy definitions.

## Corruption: how enemies look

Two sources of corruption, and the player should be able to tell them apart at a glance.

**Blighted wildlife** is mutated by the land. It gets worse as a region's corruption rises and heals when the region is cleansed, so an animal's body shows the state of the world.

| Region corruption | Wildlife |
|---|---|
| 0% | Healthy animal |
| 25% | Patchy hide, clouded eyes, weeping sores, dark veins |
| 50% | Swollen joints, exposed muscle, first bone spurs, uneven gait |
| 75% | Twisted spine, split jaw, extra teeth, growths pushing through skin |
| 100% | Barely recognisable: fused or extra limbs, open ribcage, body half overgrown |

**Malachar's thralls** are people he controls. Their corruption looks imposed, not wild: ritual scars in repeating patterns, armour and iron grown into flesh, skin stretched over reshaped bone. The mutation follows rank. Foot soldiers are scarred; his lieutenants are remade. It does not change with the region.

Rules:

- The silhouette must read as wrong from 30 metres, before any surface detail is visible.
- Something of the original animal or person always survives. That is what makes it disturbing.
- No two alike: growths, scars and scale vary by individual.
- One healthy mesh per species. Corruption adds material, morph and growth layers on top.
- The gore setting reduces blood and open wounds, never the silhouette.

### Mutation variations

Direction from the user's sketch, 22 December 2026: blood running from the eyes and temple, a tendril breaking out of the skull, tentacles bursting from the shoulder. The sketch shows the mutation style only. Its face is not a character reference.

Each enemy is built from three choices, so a small set of parts gives many different enemies.

**1. Main mutation: one per enemy, sets the silhouette**

| Variant | Look |
|---|---|
| Burst shoulder | Tentacles erupt from one shoulder and drag or lash behind it |
| Whip arm | The forearm splits into several tentacles. Long reach |
| Bone blade | The arm fuses into a jagged blade of bone |
| Crusher | One arm swollen to twice its size, nearly touching the ground |
| Split skull | Tendrils push out of the temple and eye socket |
| Open chest | Ribs spread apart, tendrils moving inside |
| Broken gait | A leg bends the wrong way or is replaced by tentacles |
| Extra limb | A stunted or full-size third arm |

**2. Minor mutations: up to three**

Small tendrils, bone spurs, tumours, extra teeth, a clouded or missing eye, iron grown into flesh.

**3. Blood and skin**

- Blood runs from the eyes, nose, mouth or wherever a growth breaks the skin, and follows the body downwards.
- Fresh blood is wet and bright. Older blood is dark and dry.
- Dark veins spread from each mutation.

**Limb mutations affect play**

- The limb changes the attack: whip arms reach, crushers break guards, blades bleed.
- A mutated limb can be cut off or destroyed, which removes its attack.
- Mutations are lopsided by default. Matching pairs look designed, not diseased.
- Wildlife uses the same system with its own parts, such as a wolf with a split foreleg.

**Tentacle motion**

- Tentacles ripple and trail with smooth secondary motion, and never hang stiff.
- Full simulation only near the camera, simple animation further away.

**Build order:** three main variants first (burst shoulder, whip arm, crusher) on one human body, then the rest.

### Corrupted wildlife

Direction, 22 December 2026: deeply disturbing mutations. The animal is a shell and something else is wearing it. From a distance it should pass for normal, then open.

**Signature creature: the Split Stag** (working name)

A male deer whose chest splits open into a demonic maw of teeth and tendrils. From the user's sketch: everything erupts from the chest, with long tendrils reaching forward and others curling back over the shoulders and under the belly.

| Part | Design |
|---|---|
| Closed | A stag standing too still. A dark, wet seam runs from throat to belly |
| Opening | The seam tears from the top down. Ribs fold outwards and become the jaws |
| Maw | Rows of uneven teeth along the ribs and deeper inside, around a throat that should not be there |
| Front tendrils | Four to six long ones that grab and drag prey in |
| Rear tendrils | Shorter, wrapped over the shoulders and belly, holding the body together |
| Head | The deer's own head stays intact and limp, eyes open, swinging as the body moves |
| Antlers | Grown too far, uneven, with strips of flesh hanging from them |

Region corruption drives it:

| Corruption | Stag |
|---|---|
| 0% | Healthy deer. Runs from the player |
| 25% | Seam visible, coat patchy, does not run |
| 50% | Seam twitches and leaks. Follows the player at a distance |
| 75% | Opens when attacked or approached |
| 100% | Hunts with its chest already open |

Encounter:

1. It grazes or stands facing away, like any other deer.
2. When the player comes close, the head stays still while the chest opens.
3. Attacks: tendril lash, tendril grab into a bite, and an antler charge.
4. Tendrils can be cut to break a grab. The open maw is the weak point.
5. When it dies, the tendrils keep moving for a few seconds.

Audio: a normal deer call that breaks and drops in pitch as the chest opens.

**The same idea for other animals: each opens in a different place**

| Animal | Mutation |
|---|---|
| Wolf | The head splits lengthwise into a four-part jaw. The pack moves as one |
| Bear | A second, half-formed creature is pushing out through its back |
| Boar | Tusks grown through its own skull, belly dragging open |
| Crow | Several birds fused into one body, with too many wings |

**Rules**

- Never more than one Split Stag in an ordinary encounter. Rarity keeps it frightening.
- Healthy and corrupted deer share a silhouette until the chest opens, so the player learns to distrust every deer.
- Cleansing a region heals animals that have not opened. Past that point there is nothing left to save.

**Build order:** the Split Stag is the first corrupted animal, in The Forsaken Valley.

### Abominations: fused animals

Direction, 22 December 2026: corrupted animals can sometimes mutate together into super abominations.

**How they form**

- Only in heavily corrupted land (75% and above), and only sometimes.
- Corrupted animals that die or gather near each other can be dragged together by their tendrils and fuse.
- The player can witness it. Destroying or burning the bodies, or killing the animals before they join, prevents it.
- Leaving corrupted corpses behind has a cost: the player may return to find something worse.

**How they look**

- Every animal in it stays recognisable: a deer's head here, a wolf's jaw there, all still moving.
- The parts disagree. Heads look in different directions and legs pull against each other, until it notices the player and everything moves as one.
- Lopsided and heavy, held together by tendrils, stretched hide and exposed bone.

**Examples**

| Abomination | Made from | Behaviour |
|---|---|---|
| The Herd | Several Split Stags | A wall of antlers and open chests. Charges, then grabs with every maw at once |
| The Pack King | Wolves and a bear | Bear body, wolf heads along its back that bite independently and howl for help |
| The Rookery | Boar and crows | A torn-open boar with a nest of birds inside, released in waves |

**How they fight**

- A mini-boss encounter. Each animal in it adds its own attack.
- Cutting away a part removes that attack, and may release it as a smaller enemy.
- Wounded, it tries to absorb nearby corrupted animals to heal and grow.

**Limits**

- One abomination active in an area at a time.
- Built from prepared combinations, not fused freely at runtime. Each is one creature with one skeleton, which keeps motion smooth and the frame rate stable.
- The fusing itself is an authored sequence, hidden where needed by tendrils and blood, so nothing pops.
- Its existence, death and location are saved with the region.

**Build order:** after the Split Stag works. The Herd comes first, because it reuses the stag's parts.

### The Herd, version 2: user's notes on the sketch

Direction, 22 December 2026: add jiggling heads, make the mouths more jarring, and show a morphing cinematic when first witnessed.

**Jiggling heads**

- Heads hang loose on exposed spine and sinew. They wobble and swing after every step, turn and hit.
- Each head has its own weight and delay, so they never move in time with each other.
- Some hang from the belly and flanks, not only from necks.
- The wobble is smooth physics-style secondary motion, never jitter. Simplified at a distance.
- When it notices the player, every head stops dead and looks at them. The sudden stillness is the scare.

**Mouths**

- Ragged tears, not neat circles. No two the same shape, and one splits the body from back to belly.
- Uneven teeth: crowded, crooked, some far too long.
- Eyes set in the gums, following the player separately.
- A second, smaller throat inside the first, opening and closing out of rhythm.
- Strands of flesh stretch and snap as it opens.

**First-sighting cinematic**

| Shot | What happens |
|---|---|
| 1 | Fog and silence. Three stags stand far too still |
| 2 | One tears open. The others do not run |
| 3 | Tendrils hook them and drag them in. Hooves carve lines in the dirt |
| 4 | Close-up: bones snap, legs fold the wrong way, hides knit into one |
| 5 | It stands. Heads flop up one by one, wobbling on broken necks |
| 6 | Every head stops. All of them look at the player |

- Plays once per playthrough, the first time a fusion is witnessed. Skippable, and it respects the gore setting.
- About 20 to 25 seconds, rendered in the game engine, so it matches the world and hands straight back to the player for the fight.
- Later fusions happen live in the world in about 5 seconds, and can be interrupted.
- Other first sightings, such as the Split Stag opening, can use a shorter version of the same idea.

### Abominations: species mixing and skills

Direction, 22 December 2026: other kinds of animals can blend together, and every fusion has its own skill set.

**Rule:** each animal brings one skill. The largest animal sets the body and movement, and the combination adds one skill that none of them had alone.

| Animal | Skill it brings |
|---|---|
| Stag | Antler charge, and a chest that opens to grab |
| Wolf | Four-jaw bite that causes bleeding, howl that calls others |
| Bear | Heavy swipe that breaks guards, high health |
| Boar | Tusk charge that cannot be blocked |
| Crow | Wing buffet, blinding flock, short leaps |

| Fusion | Made from | Combined skill |
|---|---|---|
| The Herd | Stags | Sudden Stillness: every head locks on, then all mouths strike at once |
| The Pack King | Wolves and bear | Rally: each wolf head can call help until it is cut off |
| The Rookery | Boar and crows | Burst: charges, then releases the flock on impact |
| The Amalgam | Bear, wolf, stag, crow, boar | Borrowed Voice: screams in every animal's voice at once and uses a random skill from each |

Cutting off an animal's part removes its skill.

### Veins

Direction from the user's marked-up sketch: tentacles form veins that connect into the torso.

- Thick raised veins run from the root of every tentacle, across the belly and chest, up the neck and into the face, branching as they go.
- They lie on top of clothing and hide, and wrap around belts and armour.
- They pulse outwards from the wound, faster as the creature prepares to attack. This doubles as a warning to the player.
- Cutting a tentacle makes its veins go dark.

### Thralls are individuals

Direction, 22 December 2026: thralls must not share one face or body.

- Every thrall was someone. Build each from separate choices: sex, age, build, height, face, skin tone, hair, beard and former life (soldier, farmer, smith, priest, noble).
- Former life decides clothing and any leftover gear, and can hint at a story: a wedding ring, a unit badge, a scarf.
- Any person can carry any mutation. Two thralls with the same mutation must still look like different people.
- No children are used as enemies.
- Named villagers the player has met can return as thralls and be recognised.
- First four built: soldier (burst shoulder), village woman (tentacle arm), blacksmith (crusher arm), old priest (stretch legs).

**Stretch legs variant:** legs replaced by long tentacles. Coiled, it stands at human height. It can rise to twice its height, look over walls, stomp, and shoot one leg out to grab.

### Realism target

Direction, 22 December 2026: creatures must look more realistic in the game than in the concept models.

- The first 3D models are concept models. They set shape, proportion, skeleton and motion, and stand in during development.
- Final art replaces them on the same skeletons: high-detail sculpts, scanned or hand-painted 4K skin, real hair and fur, subsurface skin shading, wet blood and cloth simulation.
- Final faces should be built on realistic human heads, so the horror comes from damage to a believable person.
- Each final model needs several detail levels to hold 60 FPS on the GTX 1660.

## Motion quality standard

Applies to the player, every enemy and every spell.

**Animation**

- No hard cuts. Every transition blends, using inertialization by default.
- Attacks have anticipation, strike and recovery. Combos and dodges cancel only inside authored windows, so fast never looks like snapping.
- Feet stay planted: foot IK on slopes and stairs, no sliding.
- Attacks and finishers line up with their target through motion warping, never by teleporting.
- Mutated creatures may limp, twitch and lurch, but through authored, full-rate motion. Grotesque movement is not low-frame-rate movement.
- Enemies near the camera always animate at full rate. Distant ones may update less often, with interpolation on.

**Spells**

- Every spell has a build-up, release and fade. Nothing appears or disappears in one frame.
- Damage and forces fire from animation events, so the effect always matches the hand.
- Effects are preloaded and pooled, and shaders are compiled ahead of time. A first cast must not hitch.

**Code**

- Movement, blends and forces give the same result at 30, 60 and 144 FPS.
- State changes ease towards a target. They never jump, except on spawn, load or teleport.

**Pass or fail:** in the standard combat and Eventide tests, no frame takes longer than 33 ms, and slow-motion capture shows no pops, foot sliding or single-frame transitions.

# 9. WEAPON AND CHARACTER PROGRESSION

Four progression categories.

**Character attributes:**
- Strength.
- Agility.
- Intelligence.
- Vitality.
- Endurance.
- Willpower.

**Weapon mastery:**
Independent trees for each weapon family.

**Magic mastery:**
Independent progression for all schools.

**General abilities:**
Movement, defence, stealth, crafting, survival and exploration.

Character progression should reward actual gameplay.

Using weapons and spells should contribute to mastery, alongside conventional experience and skill-point systems.

Exploration should uncover unique abilities and forgotten techniques.

# 10. DESTRUCTION AND RECONSTRUCTION

This is a fundamental game pillar.

The player must be able to destroy environmental structures and subsequently rebuild or restore them.

## Destruction

- Destroy buildings.
- Collapse walls.
- Break bridges.
- Destroy fortifications.
- Ignite vegetation.
- Create localized terrain damage.
- Destroy environmental objects.
- Damage infrastructure.
- Leave persistent damage in the world.

## Reconstruction

- Rebuild structures.
- Construct bridges.
- Build roads.
- Establish villages.
- Restore farms.
- Build defensive fortifications.
- Create magical infrastructure.
- Replant forests.
- Restore corrupted natural environments.
- Reshape selected terrain.

## Player settlements

Players should eventually be able to claim abandoned territory and establish settlements.

Potential systems:

- Recruiting settlers.
- Assigning workers.
- Farming.
- Mining.
- Crafting.
- Trade routes.
- Defences.
- Governors.
- Taxes.
- Laws.
- Faction relationships.
- Settlement prosperity.
- Military recruitment.

Settlements should develop over time.

The player should be able to create a prosperous free kingdom or an authoritarian empire.

## Important technical design

Implement destruction, construction and restoration as interconnected systems.

Persistent objects should have unique identifiers and saved world-state information.

Save meaningful structural changes rather than every individual physics fragment.

When a region loads, restore the saved world state.

Use simplified simulation for distant settlements and full simulation for nearby active areas.

True arbitrary terrain modification across an entire continent is a major technical challenge. Start with bounded, modular terrain deformation and evaluate a voxel/chunk-based solution before committing to unrestricted terrain sculpting.

# 11. OPEN-WORLD SYSTEMS

The game should eventually offer:

- Seamless regional exploration.
- Dynamic weather.
- Day and night cycles.
- Wildlife.
- NPC schedules.
- Settlements.
- Dungeons.
- Caves.
- Ancient ruins.
- Random encounters.
- Faction patrols.
- Regional events.
- Environmental hazards.
- Dynamic world-state changes.

The world should not simply pause when the player leaves a region.

However, distant world simulation should be abstracted and updated efficiently rather than running every NPC and physics object continuously.

# 12. UNREAL ENGINE 5 TECHNICAL ARCHITECTURE

Use a C++ Unreal project with Blueprints for data-driven content and rapid gameplay development.

## Core engine technologies

**Enhanced Input:** Keyboard, mouse and controller support.

**Gameplay Ability System:** Magic, combat abilities, costs, cooldowns, upgrades, attributes and effects.

**Chaos Physics:** Environmental destruction and physical interactions.

**Niagara:** Magical visuals, particles and environmental effects.

**World Partition:** Large-world streaming.

**MetaSounds:** Dynamic sound effects and audio design.

**SaveGame framework:** Player progression, inventory and persistent world data.

**StateTree / Behavior Trees:** Enemy AI and NPC behaviour.

**Animation Blueprints:** Character movement and combat animation.

**Data Assets / Data Tables:** Configurable spell, weapon, enemy and item definitions.

## Core gameplay modules

Organize the project into independent systems:

- Core Game Framework.
- Player Controller.
- Character System.
- Camera System.
- Combat System.
- Weapon System.
- Magic System.
- Inventory System.
- Progression System.
- Damage and Status System.
- AI System.
- Quest System.
- Dialogue System.
- Faction System.
- Morality System.
- World Simulation.
- Destruction System.
- Construction System.
- Settlement System.
- Save and Load System.
- Audio and Presentation.

Avoid creating one massive character Blueprint or one giant manager responsible for all gameplay.

## Persistent world architecture

Create a central world-state service.

Each important environmental object should have a unique ID.

Record:

- Original state.
- Current structural state.
- Damage state.
- Destruction state.
- Reconstructed state.
- Ownership.
- Associated settlement.
- Relevant quest consequences.

When a region is unloaded and loaded again, restore its saved state.

Use region-based save data and incremental updates where appropriate.

# 13. GRAPHICS AND PERFORMANCE TARGET

## Confirmed current development PC

- GPU: NVIDIA GTX 1660 6GB.
- RAM: 16GB.
- CPU: AMD Ryzen 7, exact model not yet confirmed.
- Storage: Exact drive type and available capacity to be confirmed.

## Performance ambition

**Primary goal: 1080p at 60 FPS on the GTX 1660.**

This is an optimization target, not a guaranteed benchmark.

The game must be tested early against representative workloads.

Target a 16.67ms frame budget.

Use scalable graphics:

- Low, Medium, High and Ultra presets.
- Ray tracing disabled on the baseline machine.
- No mandatory Lumen.
- Selective dynamic lighting.
- Traditional lighting where appropriate.
- Scalable shadow quality.
- Scalable volumetric effects.
- Scalable Niagara particle counts.
- Instanced environmental objects.
- Level of Detail.
- HLODs.
- Occlusion culling.
- World Partition.
- Controlled destruction simulation.
- Reduced distant NPC simulation.
- Resolution scaling where beneficial.

The GTX 1660 does not support DLSS, so investigate Unreal Temporal Super Resolution and conventional temporal upscaling.

Do not make Nanite, Lumen or ray tracing mandatory.

Keep the artistic ambition high while controlling render costs.

### Performance rules

1. Profile every major system.
2. Benchmark early, not at the end.
3. Test Eventide with multiple enemies and environmental debris.
4. Test large destruction encounters.
5. Test dense settlements.
6. Test representative open-world traversal.
7. Track GPU, CPU and memory usage.
8. Optimize the worst-performing systems first.

A 32GB RAM upgrade is recommended for development, although initial work can begin with 16GB.

# 14. DEVELOPMENT ROADMAP

Development must proceed in controlled milestones.

Do not begin building all five regions simultaneously.

Build a playable vertical slice first.

## PHASE 0 — DEVELOPMENT ENVIRONMENT

Establish the Unreal development environment.

Tasks:

- Install Unreal Engine 5.
- Install the appropriate Visual Studio C++ workload or another supported IDE.
- Configure the Windows development environment.
- Create the C++ project.
- Enable relevant engine plugins.
- Configure Enhanced Input.
- Set up Gameplay Ability System.
- Establish source control.
- Establish folder structure.
- Configure graphics scalability.
- Create a baseline performance test map.

Acceptance criteria:

The project compiles, launches and runs a basic playable scene.

## PHASE 1 — PLAYER FOUNDATION

Build the playable character.

Tasks:

- Isometric movement and cursor aim.
- Isometric camera.
- Camera collision.
- Walking, sprinting and jumping.
- Camera controls.
- Basic interaction.
- Character animation framework.
- Input mapping.
- Player save data.

Acceptance criteria:

The player can explore the test environment and interact with objects.

## PHASE 2 — COMBAT FOUNDATION

Implement:

- Sword combat.
- Bow aiming and shooting.
- Staff handling.
- Dodging.
- Blocking.
- Parrying.
- Lock-on targeting.
- Damage calculations.
- Enemy health.
- Enemy reactions.
- Basic enemy AI.
- Basic finishing animations.

Acceptance criteria:

A complete playable encounter with multiple enemy types.

## PHASE 3 — MAGIC FRAMEWORK

Build a reusable spell architecture using Gameplay Ability System.

Tasks:

- Spell casting.
- Resource costs.
- Cooldowns.
- Spell progression.
- Niagara integration.
- Damage and status effects.
- Environmental interaction interfaces.
- Combination-spell framework.
- Spell modification.

Begin with Eventide as the primary flagship ability.

Then create basic spells from all six schools.

Acceptance criteria:

Multiple spells can be cast, upgraded and used against enemies and environmental objects without needing to redesign the magic framework.

## PHASE 4 — DESTRUCTION

Implement:

- Chaos destruction.
- Destructible modular structures.
- Object physics.
- Structural damage.
- Environmental interaction.
- Debris limits.
- Destruction state recording.
- Region persistence.

Acceptance criteria:

A small village can be destroyed and its meaningful changes remain after saving, leaving the area and reloading.

## PHASE 5 — RECONSTRUCTION

Implement:

- Modular building pieces.
- Placement and snapping.
- Resource requirements.
- Material gathering.
- Construction progress.
- Building repair.
- Structure replacement.
- Settlement ownership.
- Basic NPC workers.

Acceptance criteria:

A destroyed building can be reconstructed and its rebuilt state persists.

## PHASE 6 — RPG SYSTEMS

Implement:

- Inventory.
- Equipment.
- Loot.
- Crafting.
- Character attributes.
- Skill trees.
- Weapon mastery.
- Magic mastery.
- Dialogue framework.
- Quest framework.
- Faction reputation.
- Morality tracking.
- Companion relationships.

Acceptance criteria:

A player can complete a quest, gain equipment, improve abilities and make decisions that alter world state.

## PHASE 7 — OPEN-WORLD FOUNDATION

Implement:

- World Partition.
- Landscape.
- Regional environments.
- Streaming.
- Dynamic weather.
- Day/night system.
- Wildlife.
- NPC populations.
- Basic settlement simulation.
- Environmental audio.

Acceptance criteria:

A connected playable region with persistent player and environmental state.

## PHASE 8 — NARRATIVE AND FACTIONS

Implement:

- Malachar's main storyline.
- Faction questlines.
- Companions.
- Dialogue choices.
- Morality consequences.
- Regional conflict systems.
- Dynamic quest conditions.
- Multiple endings.

Acceptance criteria:

The vertical slice contains a meaningful branching narrative sequence with persistent consequences.

## PHASE 9 — WORLD EXPANSION

Expand beyond the initial vertical slice.

Create:

- Valtheria.
- The Hollowwood.
- Drakmor.
- Aetherdeep.
- The Shattered Coast.

Build regional quests, settlements, dungeons, bosses, enemies, exploration events and faction storylines.

Do not expand content faster than the underlying systems can support.

## PHASE 10 — POLISH AND OPTIMIZATION

Implement:

- High-quality animations.
- Cinematics.
- Voice acting.
- Epic orchestral soundtrack.
- Dynamic battle music.
- Advanced magical VFX.
- Environmental sound.
- Gore and combat presentation.
- UI and accessibility.
- Save reliability.
- Performance optimization.
- Bug fixing.
- Final balancing.

Acceptance criteria:

A stable, complete game with the required graphics presets and validated performance targets.

# 15. FIRST PLAYABLE VERTICAL SLICE

The first playable game environment will be called:

**THE FORSAKEN VALLEY**

This is a small, controlled section of the world.

It should contain:

- One playable character.
- The isometric camera.
- One sword.
- One bow.
- One staff.
- Basic attributes and inventory.
- Three enemy types.
- Basic combat.
- Initial abilities from all six magic schools.
- Eventide's first playable implementation.
- One abandoned village.
- Destructible buildings.
- Basic debris physics.
- Resource gathering.
- Basic building reconstruction.
- One settlement NPC.
- One morality-based quest.
- A functional save/load system.
- Basic battle music and environmental audio.

The vertical slice should demonstrate the entire gameplay vision in miniature.

It should be fun before it becomes enormous.

# 16. PROJECT DIRECTORY STRUCTURE

Project name: AshesOfEternity

Suggested Content structure:

Content/
- Core/
- Characters/
- Combat/
- Weapons/
- Magic/
  - Blood/
  - Dark/
  - Storm/
  - Fire/
  - Earth/
  - Celestial/
- World/
- Destruction/
- Construction/
- Settlements/
- Items/
- Inventory/
- Progression/
- AI/
- Enemies/
- Quests/
- Dialogue/
- Factions/
- Audio/
- UI/
- Cinematics/

Source/AshesOfEternity/

- Core/
- Characters/
- Combat/
- Weapons/
- Magic/
- World/
- Destruction/
- Construction/
- Settlements/
- Narrative/
- SaveSystem/

Plugins/

Use source control from the beginning.

For a solo project, Git with Git LFS is a reasonable starting point. Perforce is another option as the project and binary asset library grow.

# 17. DEVELOPMENT RULES

These rules are important.

1. Build one working system at a time.
2. Do not rush into full-world development.
3. Every major system must be modular.
4. Use C++ for core architecture where beneficial.
5. Use Blueprints and Data Assets for configurable content.
6. Document all major systems.
7. Use source control before substantial development.
8. Test save/load whenever persistent functionality is introduced.
9. Profile against the GTX 1660 early.
10. Never introduce expensive visual effects without scalability options.
11. Avoid unnecessary third-party plugins.
12. Do not sacrifice gameplay functionality for graphical spectacle.
13. Preserve the ability to expand the game without rewriting its foundations.

# 18. IMMEDIATE NEXT STEPS

Before producing large quantities of code, establish the development environment.

Confirm:

- Exact Unreal Engine 5 version.
- Exact Ryzen 7 CPU model.
- Whether Visual Studio 2022 is installed.
- Whether Unreal Engine is already installed.
- Available SSD storage.
- Whether Git is installed.

Then proceed in this order:

1. Create the Unreal C++ project.
2. Configure project settings.
3. Establish source control.
4. Create the core folder structure.
5. Configure the initial test level.
6. Implement the character controller.
7. Implement the isometric camera.
8. Establish a performance benchmark.
9. Begin combat development.

All generated C++ should be organized into actual project files with clear names, dependencies and build instructions.

When generating code, provide complete files rather than isolated snippets wherever practical. Include the exact Unreal Editor steps required to configure and test them.

# 19. HANDOFF INSTRUCTIONS

Continue development of Ashes of Eternity using this document as the authoritative initial project specification.

Do not restart concept development or repeatedly ask the user to make decisions that have already been established.

Prioritize technical feasibility, modular architecture, performance and demonstrable progress.

Do not attempt to build the entire game at once.

The immediate objective is to establish a functioning Unreal Engine C++ project and produce the first playable version of The Forsaken Valley.

The target is 1080p/60 FPS on the GTX 1660 6GB, but this must be validated through actual profiling. Never claim a performance target has been achieved without testing.

Maintain a development log recording:
- Completed systems.
- Current implementation.
- Files created or modified.
- Known bugs.
- Build results.
- Performance results.
- Next milestone.

**FINAL DESIGN PHILOSOPHY**

Create a dark fantasy world of immense scale and possibility.

A world where a player can master every school of magic, wield legendary weapons, destroy entire fortresses, rebuild entire settlements, establish kingdoms, influence civilizations and ultimately decide whether humanity deserves freedom or salvation through absolute control.

The player should never feel that the world is merely a backdrop.

**The world is the player's canvas.**


## Region look (proposed)

Deep red is reserved for corruption and blood. Living regions stay muted.

### The Forsaken Valley

- Colours: Fog `#a7aaa2`, Tired grass `#6c6e43`, Straw `#8a8250`, Wet earth `#38372b`, Old timber `#54463a`, Rust `#8c4a2f`
- Ground: Mud, leaf litter and flattened paths. Darker near water.
- Grass: Uneven, knee-high, half dead. Bare circles where something fed.
- Trees and shapes: Bent pines, stumps, roots across the road.
- Air: Drifting mist, slow gnats, a few falling needles.

### Valtheria

- Colours: Pale sky `#7d93a3`, Wheat `#c2ab62`, Pasture `#6d7350`, Castle stone `#8d877a`, Oak `#4b3a29`, Wine banner `#6e2a3a`
- Ground: Cart tracks, cobbles, ploughed soil and trampled fields.
- Grass: Long wheat and meadow grass moving in waves.
- Trees and shapes: Oaks, hedgerows, orchards. Burnt ones near the front line.
- Air: Pollen in sunlight, chimney smoke, ash from distant fires.

### The Hollowwood

- Colours: Canopy fog `#83998a`, Moss `#5f7340`, Deep fern `#2c3b33`, Black bark `#241f1b`, Spore glow `#cfe08a`, Bone fungus `#cdbf9c`
- Ground: Moss over everything, black pools, exposed roots.
- Grass: Fern and soft moss. Grass only where light breaks through.
- Trees and shapes: Huge twisted trunks, dead branches, faces in the bark.
- Air: Glowing spores that drift towards the player.

### Drakmor

- Colours: Smoke `#5b4440`, Ash `#807670`, Charcoal `#1f1b1b`, Lava `#ff6a1f`, Sulphur `#b89c42`, Burnt sky `#a0644a`
- Ground: Ash drifts, cracked basalt, glowing seams.
- Grass: Almost none. Brittle grey tufts that crumble.
- Trees and shapes: Charred trunks and jagged rock spires.
- Air: Falling ash, rising embers, heat shimmer near lava.

### Aetherdeep

- Colours: Cavern black `#0a1519`, Deep teal `#1f4650`, Crystal `#74d9d0`, Aged brass `#a37a3f`, Wet slate `#3b4a50`, Relic violet `#66558c`
- Ground: Wet slate, mineral crust, brass grating.
- Grass: Pale cave moss and thin glowing threads.
- Trees and shapes: Crystal clusters and stone columns as the forest.
- Air: Hanging dust lit by crystals, dripping water.

### The Shattered Coast

- Colours: Sea `#5d7379`, Overcast `#cfd3c9`, Chalk cliff `#c5c0ae`, Kelp `#39473a`, Tarred wood `#332d29`, Lantern `#dfa04a`
- Ground: Shingle, wet sand, seaweed lines and limestone.
- Grass: Wiry dune grass, all leaning one way.
- Trees and shapes: Few trees, wind-bent. Sea stacks and masts instead.
- Air: Sea spray, gulls, blown sand, rolling fog.

Magic colours: Blood dark red; Dark and Eventide black and violet with a thin crimson rim; Storm white-blue; Pyromancy orange to yellow; Earth brown dust, no glow; Celestial warm white-gold.


## Realism rule (confirmed)

The game must look as realistic as possible, never cartoony. Visual target: the Forsaken Valley renders (clean and corrupted). Reject stylised assets: use scanned ground, rock, bark and plants, real fur, wet flesh with depth, natural fog and soft light.


## World layout

Eryndor is 8 x 8 km. Positions are kilometres from the north-west corner. Names marked here are proposals.

| Place | Region | What it is | East | South | Height (m) |
|---|---|---|---|---|---|
| Highmere | Valtheria | Capital city | 4.54 | 4.13 | 27 |
| Aldenfell | Valtheria | Walled town | 5.05 | 3.35 | 21 |
| Corwick | Valtheria | Farming village | 4.82 | 5.32 | 19 |
| Greywatch Keep | Valtheria | Mountain fortress | 3.94 | 3.30 | 41 |
| Forsaken Village | Forsaken Valley | Abandoned village | 3.21 | 5.29 | 19 |
| Hollow Shrine | The Hollowwood | Old god shrine | 1.52 | 5.52 | 53 |
| Mosswake | The Hollowwood | Lost settlement | 2.00 | 6.63 | 38 |
| The Weeping Tree | The Hollowwood | Corruption heart | 0.97 | 6.55 | 30 |
| Mount Veyrath | Drakmor | Volcano | 1.55 | 1.12 | 233 |
| Cinderhold | Drakmor | Dragon cult fortress | 2.65 | 1.05 | 82 |
| Ashgrave | Drakmor | Ruined garrison | 0.87 | 2.10 | 53 |
| Aetherdeep Gate | Aetherdeep | Way down to the caverns | 4.42 | 2.69 | 37 |
| Saltmourne | The Shattered Coast | Port city | 5.81 | 2.56 | 5 |
| Gullrest | The Shattered Coast | Fishing village | 6.31 | 6.92 | 5 |
| Blackwake | The Shattered Coast | Pirate stronghold | 7.33 | 4.19 | 5 |
| Lantern Point | The Shattered Coast | Lighthouse | 6.76 | 5.37 | 5 |

Roads:

- Highmere to Aldenfell: 0.9 km
- Highmere to Corwick: 1.2 km
- Highmere to Greywatch Keep: 1.0 km
- Highmere to Forsaken Village: 2.3 km
- Forsaken Village to Mosswake: 2.1 km
- Forsaken Village to Hollow Shrine: 1.9 km
- Hollow Shrine to The Weeping Tree: 1.4 km
- Highmere to Saltmourne: 3.0 km
- Corwick to Gullrest: 3.2 km
- Greywatch Keep to Aetherdeep Gate: 0.8 km
- Aetherdeep Gate to Cinderhold: 8.0 km
- Cinderhold to Ashgrave: 2.3 km
- Corwick to Saltmourne: 4.0 km

### Aetherdeep chambers

- **Aetherdeep Gate:** way in from the surface
- **The Glass Forest:** giant crystals
- **Kar Veyl:** buried city
- **The Drowned Vault:** black lake
- **The Foundry:** old machines
- **The Architect Hall:** seven statues
- **The Long Dark:** bottomless chasm

## Gore and limb damage

- Every limb has its own damage. Steady damage cuts it off. One hit above 1.4 times its limit makes it burst.
- A bursting limb swells for 0.12 seconds first, so nothing pops out of existence.
- Losing the head or an upper leg kills. Losing an arm or shin does not: the enemy loses that attack and fights on.
- Stumps pump blood in weakening beats for 5 seconds.
- Limits, whatever the size of the fight: 320 drops, 220 splashes, 48 blood decals, 48 chunks.
- Players can choose full, reduced or no gore. The setting never changes damage.

## Classes and perks

A class is a starting point, never a limit. Any character can learn every skill and every perk.

| Class | Main skill | Second skill | Permanent bonus | Story |
|---|---|---|---|---|
| Sellsword | Swords | Survival | +5% weapon damage, +8 armour | You fought for whoever paid. Tough, simple and hard to kill. |
| Reaver | Blood | Swords | +4% lifesteal, +10% burst chance | You learned blood magic to stay alive. Now you like it. |
| Shadewalker | Dark | Bows | +5% crit chance, +4% sprint speed | You were never seen, until you wanted to be. |
| Stormcaller | Storm | Staffs | +8% cast speed | Lightning found you as a child and never left. |
| Ashbound | Pyromancy | Staffs | +12% burst chance, +10% radius | A survivor of Drakmor. Everything you touch burns. |
| Warden | Earth | Swords | +15 armour, +10% stagger | You held a wall that nobody else would. |
| Lightbearer | Celestial | Staffs | +15 max health, +15 max mana | You heal the corrupted. Sometimes that means killing them. |
| Ranger | Bows | Survival | +12% limb damage, +15 max stamina | You hunted animals before the corruption. Now you hunt what they became. |
| Sorcerer | Sorcery | Staffs | +8% spell damage, +20 max mana | Every teacher you had is dead. You were stronger than all of them. |
| Hollow | None | None | +15% XP gain | You remember nothing. No starting skills, but you learn faster than anyone. |

### Swords

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Keen Edge | 0 | 3 | +8% weapon damage | Swords deal more damage. |
| Iron Guard | 0 | 2 | +8 armour | Blocking absorbs more of each blow. |
| Turn the Blade | 10 | 1 | New ability | A well-timed block opens the enemy to a counterattack. |
| Cleave | 10 | 2 | +15% limb damage | Heavy swings cut deeper into limbs. |
| Twin Fangs | 25 | 1 | New ability | Fight with a sword in each hand. |
| Mountain Breaker | 25 | 2 | +20% stagger | Greatswords stagger larger enemies. |
| Take the Arm | 40 | 1 | +25% limb damage | Counterattacks strike the weapon arm. A severed arm drops its weapon. |
| Red Whirl | 40 | 1 | New ability | Spin through a crowd, hitting everyone in reach. |
| Final Mercy | 60 | 1 | +5% crit chance | Finish staggered enemies with a single strike. |
| Swordsaint | 80 | 1 | +15% weapon damage, +25% limb damage | Every third hit in a combo strikes as a heavy blow. |

### Bows

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Strong Draw | 0 | 3 | +8% weapon damage | Arrows hit harder. |
| Steady Breath | 0 | 2 | +4% crit chance | Holding your breath steadies your aim. |
| Quick Hands | 10 | 2 | New ability | Nock and draw faster. |
| Pinning Shot | 10 | 1 | New ability | A shot to the leg roots the target for a moment. |
| Rotted Tips | 25 | 1 | New ability | Coat arrows in poison made from corrupted wildlife. |
| Imbued Arrows | 25 | 1 | New ability | Carry fire, frost or lightning on an arrow. |
| Joint Breaker | 40 | 2 | +20% limb damage | Arrows tear knees, elbows and tendrils. |
| Unseen Killer | 40 | 1 | New ability | Shots from hiding do far more damage. |
| Powder Heads | 60 | 1 | +20% burst chance | Explosive arrows blow limbs apart. |
| The Long Silence | 80 | 1 | +10% crit chance | A kill from hiding keeps you hidden. |

### Staffs

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Focus | 0 | 3 | +6% spell damage | Staffs amplify every spell. |
| Flow | 0 | 2 | +15 max mana | Carry more mana. |
| Swift Cast | 10 | 2 | +8% cast speed | Cast faster while holding a staff. |
| Thrift | 10 | 2 | -6% spell cost | Spells cost less mana. |
| Spell Chain | 25 | 1 | New ability | A second different spell within two seconds is stronger. |
| Warding Stance | 25 | 1 | +10 armour | Standing still with a staff raises a ward. |
| Arcane Fracture | 40 | 2 | +5% crit chance | Spells can strike critically. |
| Binding Word | 40 | 1 | +25% duration | Summoned allies last longer. |
| Twinned Casting | 60 | 1 | New ability | Some spells fire twice. |
| Archon | 80 | 1 | +15% spell damage, +10% cast speed | Charged spells no longer slow your movement. |

### Blood

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Open Vein | 0 | 3 | +7% spell damage | Blood spells deal more damage. |
| Leech | 0 | 2 | +3% lifesteal | Heal for part of the damage you deal. |
| Blood Price | 10 | 1 | New ability | Pay for spells with health when your mana is empty. |
| Grasping Tendrils | 10 | 2 | +15% duration | Tendrils hold enemies for longer. |
| Rupture | 25 | 2 | +15% burst chance | Blood boils inside a wounded limb and it bursts. |
| Blood Reaver | 25 | 1 | New ability | Unlocks the floating crimson blade. |
| Red Bloom | 40 | 1 | +20% radius | Burst limbs wound everyone standing close. |
| Clot Guardian | 40 | 1 | New ability | Raise a guardian from spilled blood. |
| Marionette | 60 | 1 | New ability | Control a dying enemy through its veins. |
| Crimson Sovereign | 80 | 1 | +5% lifesteal, +25% burst chance | Blood on the ground flows back to you as health. |

### Dark

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Deep Shade | 0 | 3 | +7% spell damage | Dark spells deal more damage. |
| Shadowstep | 0 | 1 | New ability | Unlocks a short teleport through shadow. |
| Void Lance | 10 | 2 | +10% stagger | Void bolts pierce through enemies. |
| Eventide I: Gravitational Seed | 25 | 1 | New ability | Unlocks Eventide, a small pull of gravity. |
| Grasp of the Abyss | 25 | 1 | New ability | Unlocks the giant shadow hand. |
| Eventide II: Expanding Void | 40 | 1 | +25% radius | Eventide reaches further and pulls harder. |
| Eventide III: Matter Consumption | 40 | 1 | New ability | Eventide tears up stone, wood and loose limbs. |
| Pale Company | 40 | 1 | +20% duration | Summon shades of those you have killed. |
| Eventide IV: Event Horizon | 60 | 1 | +25% radius | Weakened enemies are consumed. |
| The Hollow Sun | 80 | 1 | +20% spell damage, +25% radius | Eventide ends in a full collapse. |

### Storm

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Static Charge | 0 | 3 | +7% spell damage | Storm spells deal more damage. |
| Tailwind | 0 | 2 | +4% sprint speed | Run faster. |
| Chain Lightning | 10 | 2 | +15% radius | Lightning jumps to more enemies. |
| Drowned Current | 10 | 1 | New ability | Lightning spreads through water and blood. |
| Stormbrand | 25 | 1 | +8% weapon damage | Charge a weapon with lightning. |
| Thunderleap | 25 | 1 | New ability | Jump on a burst of wind and land with thunder. |
| Seizure | 40 | 2 | +15% stagger | Shocked enemies lose control of their limbs. |
| Hungry Wind | 40 | 1 | New ability | Unlocks a tornado that carries loose debris. |
| Wrath of the Tempest | 60 | 1 | +25% duration | Unlocks a storm that picks its own targets. |
| Eye of the Storm | 80 | 1 | +15% spell damage, +10% cast speed | Storms you call never strike you and refill your mana. |

### Pyromancy

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Ember Heart | 0 | 3 | +7% spell damage | Fire spells deal more damage. |
| Kindling | 0 | 2 | +15% duration | Things burn for longer. |
| Bigger Blast | 10 | 2 | +15% radius | Fireballs explode over a wider area. |
| Wall of Fire | 10 | 1 | New ability | Unlocks a wall of flame. |
| Cauterise | 25 | 1 | +15 max health | Burn your own wounds shut to stop bleeding. |
| Bone Shrapnel | 25 | 2 | +15% burst chance | Explosions burst limbs and throw bone splinters. |
| Wildfire | 40 | 1 | New ability | Fire leaps between enemies and dry grass. |
| Molten Ground | 40 | 1 | New ability | Fire turns broken stone to lava. |
| Heaven's Ruin | 60 | 1 | +20% radius | Unlocks the meteor. |
| Ashbringer | 80 | 1 | +20% spell damage | Enemies killed by fire explode. |

### Earth

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Heavy Stone | 0 | 3 | +7% spell damage | Earth spells deal more damage. |
| Stoneskin | 0 | 3 | +7 armour | Take less damage. |
| Raise Wall | 10 | 1 | New ability | Unlocks earth walls. |
| Crushing Weight | 10 | 2 | +12% stagger | Stone staggers and crushes limbs. |
| Mason | 25 | 2 | New ability | Rebuild broken walls and bridges for less. |
| Fissure | 25 | 1 | +15% radius | Unlocks a crack that splits the ground. |
| Golem | 40 | 1 | New ability | Unlocks a golem made of nearby rubble. |
| Mend the Land | 40 | 1 | New ability | Heal burnt and corrupted ground. |
| Worldbreaker | 60 | 1 | +25% radius | Unlocks Worldbreaker. |
| The Unmoved | 80 | 1 | +20 armour, +40 max health | You cannot be knocked down. |

### Celestial

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Kind Light | 0 | 3 | +6% spell damage | Celestial spells heal and hurt more. |
| Vessel | 0 | 2 | +12 max health | More health. |
| Radiant Barrier | 10 | 2 | +5 armour | Unlocks a barrier of light, stronger at rank two. |
| Purify | 10 | 1 | New ability | Burn corruption out of the living. |
| Radiant Weapon | 25 | 1 | +8% weapon damage | Weapons burn the corrupted. |
| Slowed Hour | 25 | 1 | +15% duration | Unlocks a field that slows time. |
| Knit Flesh | 40 | 1 | +20 max health | Allies can regrow a lost limb. |
| Judgement | 40 | 2 | +5% crit chance | The more corrupted the enemy, the harder you hit. |
| Undo | 60 | 1 | New ability | Once per rest, return to where you were five seconds ago. |
| Eighth Architect | 80 | 1 | +15% spell damage, +30 max mana | Death leaves you standing for five more seconds. |

### Survival

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Hard Living | 0 | 3 | +10 max health | More health. |
| Second Wind | 0 | 3 | +10 max stamina | More stamina. |
| Light Foot | 10 | 2 | +4% sprint speed | Run faster and make less noise. |
| Quick Study | 10 | 2 | +5% XP gain | Learn more from everything. |
| Butcher | 25 | 2 | +10% limb damage | Harvest more from bodies, and know where to cut. |
| Forager | 25 | 1 | New ability | See useful plants and ore from further away. |
| Field Craft | 40 | 2 | New ability | Craft and repair away from a workbench. |
| Bite Down | 40 | 1 | +10 armour | Take less damage when badly hurt. |
| Born to Lead | 60 | 1 | New ability | Settlers work faster and companions fight harder. |
| Unkillable | 80 | 1 | +40 max health, +40 max stamina | Once per fight, survive a killing blow. |

### Sorcery

The destruction tree. Its perks strengthen all six schools.

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Raw Power | 0 | 3 | +5% SpellDamage | Every school of magic hits harder. |
| Deep Well | 0 | 3 | +15 MaxMana | Carry far more mana. |
| Overcharge | 10 | 1 | New ability | Hold any attack spell to charge it, for double the damage and triple the mana. |
| Wide Ruin | 10 | 2 | +12% Radius | Every spell covers more ground. |
| Limb from Limb | 25 | 2 | +15% BurstChance | Your spells tear bodies apart more easily. |
| Backlash | 25 | 1 | +20% Stagger | When your mana runs out, a shockwave throws back everyone near you. |
| Chain Reaction | 40 | 1 | New ability | An enemy that bursts repeats half the spell on everyone beside it. |
| Overcast | 40 | 1 | New ability | Cast with no mana left. It costs health, and it corrupts the land around you. |
| The Forbidden Word | 60 | 1 | New ability | Unlocks the cataclysm of every school you raise to level 80. |
| Decimator | 80 | 1 | +20% SpellDamage | Every tenth enemy a cataclysm touches dies at once. Bosses resist. |

### Combined paths: need both skills

| Perk | Skill level | Ranks | Effect per rank | What it does |
|---|---|---|---|---|
| Harvest of Limbs | Swords and Blood 40 | 1 | +20% burst chance | Severed limbs feed your blood magic. |
| Burning Eventide | Dark and Pyromancy 40 | 1 | +10% spell damage | Eventide becomes a furnace. |
| Charged Eventide | Dark and Storm 40 | 1 | +10% spell damage | Lightning arcs through everything Eventide holds. |
| Bleeding Eventide | Dark and Blood 40 | 1 | +5% lifesteal | Tendrils drag enemies into Eventide. |
| Crushing Eventide | Dark and Earth 40 | 1 | +20% radius | Eventide rips stone from the ground and throws it outwards. |
| Molten Earth | Pyromancy and Earth 40 | 1 | +20% duration | Fire and earth together leave lasting lava. |
| Storm Archer | Bows and Storm 40 | 1 | +5% crit chance | Arrows call lightning where they land. |
| Oathkeeper | Swords and Celestial 40 | 1 | +12 armour | Parrying releases a burst of light. |
| Twilight | Dark and Celestial 60 | 1 | +12% spell damage, -10% spell cost | Light and dark spells strengthen each other in turn. |


## Spell list

**Mana is called Aether since 26 December 2026.** Numbers are first proposals, to be tuned once spells can be cast. Reach is a radius in metres. 0 means one target or the caster.

### Blood

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Blood Lance | 0 | Skill level | 12 | 0 | 0 | Throw a spear of hardened blood. | Pierces and bleeds. Can take a hand or forearm. | - |
| Grasping Tendrils | 10 | Skill level | 25 | 10 | 5 | Tendrils burst from the ground and hold everyone in reach. | Twists held limbs until they fail. | - |
| Rupture | 25 | Rupture | 30 | 6 | 0 | Boil the blood inside one wounded limb. | That limb always bursts. | Leaves a pool you can cast from. |
| Blood Reaver | 25 | Blood Reaver | 45 | 30 | 0 | A crimson blade floats beside you and fights for 15 seconds. | Cuts limbs cleanly. | - |
| Clot Guardian | 40 | Clot Guardian | 55 | 45 | 0 | Raise a guardian from the blood already spilled. | Grows larger the more limbs it collects. | Drinks nearby pools dry. |
| Marionette | 60 | Marionette | 60 | 60 | 0 | Take over a dying enemy through its veins. | It fights until it falls apart. | - |
| The Red Tide | 80 | The Forbidden Word | 160 | 240 | 30 | Every enemy in reach is lifted and drained at once. The blood falls back as a wave. | Limbs burst one after another, from the hands inwards. | The ground stays red, and nothing grows there until it is cleansed. |

### Dark

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Void Lance | 0 | Skill level | 12 | 0 | 0 | A bolt of nothing that erases what it touches. | Leaves a clean hole. | - |
| Shadowstep | 0 | Shadowstep | 15 | 4 | 0 | Vanish and step out of a shadow up to 12 metres away. | - | - |
| Grasp of the Abyss | 25 | Grasp of the Abyss | 45 | 20 | 4 | A giant shadow hand grabs a group and closes. | Crushes torsos and snaps limbs. | Breaks fences, carts and weak walls. |
| Eventide | 25 | Eventide I: Gravitational Seed | 70 | 45 | 8 | A small black hole. It grows through four ranks, from 8 metres to 14. | Pulls loose and wounded limbs off first. Weak enemies are consumed. | Lifts loose stone and timber. From rank three it tears out clods of earth and leaves a shallow pit. |
| Pale Company | 40 | Pale Company | 55 | 50 | 0 | Call back shades of the last three things you killed. | They keep the wounds you gave them. | - |
| Night Without End | 60 | Skill level | 65 | 60 | 20 | All light goes out. Enemies panic and strike each other. | Frightened enemies hit wildly. | Torches and lamps stay dead. |
| The Hollow Sun | 80 | The Hollow Sun and The Forbidden Word | 180 | 300 | 35 | Eventide, let loose. A black sun opens over the field, swallows everything it can lift, then collapses. | Limbs stretch, tear off and are swallowed before the body follows. | Tears slabs of turf, roots and stone out of the ground. Takes trees, roofs and walls, and leaves a crater for good. |

### Storm

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Spark | 0 | Skill level | 10 | 0 | 0 | A fast, cheap bolt of lightning. | Makes muscles lock. | - |
| Chain Lightning | 10 | Chain Lightning | 28 | 5 | 8 | Lightning that jumps from body to body. | Burns through joints. | Runs through water and pools of blood. |
| Thunderleap | 25 | Thunderleap | 30 | 10 | 5 | Leap on a burst of wind and land with thunder. | Throws enemies off their feet. | Flattens grass and light fences. |
| Stormbrand | 25 | Stormbrand | 30 | 40 | 0 | Charge your weapon with lightning for 20 seconds. | Severed limbs keep twitching. | - |
| Hungry Wind | 40 | Hungry Wind | 55 | 40 | 7 | A tornado that carries debris and keeps throwing it. | Debris cuts and breaks limbs. | Strips roofs and small trees. |
| Wrath of the Tempest | 60 | Wrath of the Tempest | 90 | 75 | 18 | A thunderstorm that picks its own targets. | Direct strikes burst a limb. | Sets trees and thatch alight. |
| Skyfall | 80 | The Forbidden Word | 170 | 270 | 32 | The whole storm comes down in one strike, then a hundred smaller ones. | Whoever stands at the centre is gone. Those around them come apart. | Turns the soil to glass and floods the low ground. |

### Pyromancy

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Fireball | 0 | Skill level | 14 | 0 | 3 | Burning, exploding and simple. | Chars skin and lights clothing. | Lights grass, thatch and timber. |
| Wall of Fire | 10 | Wall of Fire | 30 | 15 | 8 | A wall of flame that blocks a path. | Anyone crossing it burns. | Spreads in dry places. |
| Bone Shrapnel | 25 | Bone Shrapnel | 35 | 8 | 5 | Blow up a body, living or dead. | Always bursts it. The splinters cut others. | - |
| Molten Ground | 40 | Molten Ground | 55 | 35 | 6 | Melt broken stone into lava for 20 seconds. | Takes feet and shins first. | Cools into new black rock. |
| Immolate | 40 | Skill level | 45 | 20 | 0 | Set one enemy burning from the inside. | They burst when they die. | - |
| Heaven's Ruin | 60 | Heaven's Ruin | 100 | 80 | 14 | Call down a meteor. | Bursts everything at the centre. | Leaves a crater and breaks nearby buildings. |
| Pyre of Kings | 80 | The Forbidden Word | 170 | 270 | 35 | The air itself catches fire and closes in on everyone inside. | Flesh burns away, and the bones walk for a moment. | Everything wooden is lost. Ash falls for a day. |

### Earth

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Stone Shard | 0 | Skill level | 12 | 0 | 0 | Throw a jagged piece of the ground. | Breaks bones and knocks off weak limbs. | - |
| Raise Wall | 10 | Raise Wall | 20 | 6 | 0 | Lift a wall of rock for cover. | Can throw an enemy standing on it. | Stays until something breaks it. |
| Fissure | 25 | Fissure | 45 | 18 | 12 | Split the ground in a line. | Closes on whoever fell in. | The crack stays for hours. |
| Golem | 40 | Golem | 65 | 60 | 0 | Build a golem from nearby rubble. | Pulls enemies apart by hand. | Uses up loose stone and broken walls. |
| Mend the Land | 40 | Mend the Land | 60 | 30 | 10 | Heal burnt, broken and corrupted ground. | - | Brings back grass and closes craters. |
| Worldbreaker | 60 | Worldbreaker | 95 | 80 | 16 | Tear the ground open and drive up huge spikes of stone. | Impales. Whatever is caught stays there. | Changes the shape of the ground. |
| The Buried City | 80 | The Forbidden Word | 175 | 300 | 38 | The land folds over and swallows everything standing on it. | Crushes everything, then goes quiet. | Buildings sink. What is left becomes a ruin you can explore or rebuild on. |

### Celestial

| Spell | Skill level | Unlocked by | Mana | Cooldown (s) | Reach | What it does | To bodies | To the land |
|---|---|---|---|---|---|---|---|---|
| Ray | 0 | Skill level | 12 | 0 | 0 | A thin beam of light that burns the corrupted. | Seals the wounds it makes. | - |
| Mend | 0 | Skill level | 25 | 8 | 0 | Heal yourself or an ally. | Closes stumps and stops bleeding. | - |
| Radiant Barrier | 10 | Radiant Barrier | 35 | 18 | 4 | A dome of light that stops arrows and spells. | - | - |
| Purify | 10 | Purify | 30 | 15 | 5 | Burn corruption out of the living. | Mutated limbs wither and fall off. | Cleanses a small patch of land. |
| Slowed Hour | 25 | Slowed Hour | 50 | 40 | 8 | Time nearly stops for everyone but you. | Blood hangs in the air. | Falling stones hang still. |
| Undo | 60 | Undo | 90 | 0 | 0 | Return to where you were five seconds ago. Once per rest. | Brings back a lost limb. | - |
| Last Light | 80 | The Forbidden Word | 170 | 300 | 34 | A column of white light judges everyone it touches. | The corrupted turn to ash from the wounds outwards. The innocent are blinded, not killed. | Cleanses the land, and bleaches it white. |

### Cataclysms

One per school. Each needs level 80 in its school, plus The Forbidden Word from the Sorcery tree. The Hollow Sun also needs its own Dark perk.

- **Casting:** about three seconds, during which you can be interrupted. Any hit that staggers you wastes the spell and half its mana.
- **It does not choose sides.** Companions, villagers and buildings in reach are hit too, except where a spell says otherwise.
- **The world remembers.** The damage is saved. Witnesses talk, factions react, and some doors close for good.
- **Rebuilding:** earth and celestial magic can heal most scars, slowly.
- **Bosses** take heavy damage but are never killed outright.
- **Performance:** the pull and the damage are area checks. Only the capped chunks and nearby debris use physics.

### Combinations

- **Burning Eventide (Dark and Pyromancy):** The hole becomes a furnace.
- **Charged Eventide (Dark and Storm):** Lightning arcs through everything it holds.
- **Bleeding Eventide (Dark and Blood):** Tendrils drag enemies in from further away.
- **Crushing Eventide (Dark and Earth):** Stone is torn up, then thrown outwards.
- **Drowned Current (Blood and Storm):** Lightning runs through every pool of blood.
- **Molten Earth (Pyromancy and Earth):** Broken ground turns to lasting lava.
- **Firestorm (Pyromancy and Storm):** The tornado catches fire.
- **Twilight (Celestial and Dark):** Light and dark take turns, each making the other stronger.

### The Hollow Sun and the land

Direction, 22 December 2026: the Hollow Sun takes pieces of the earth with it. The visual target is `Docs/Images/Hollow_Sun.jpg`.

| Time | What happens |
|---|---|
| 0 to 1 s | Grass and branches bend towards the hole. Leaves, dust and loose stones start to lift |
| 1 to 4 s | Cracks run outwards from the centre. Fences, carts and small trees pull free |
| 4 to 8 s | The ground breaks into slabs that rise with grass and roots attached. Soil streams upwards. Roofs and weak walls go |
| Collapse | Everything not swallowed is thrown out and falls. Slabs land as rubble |

| Distance | Damage to the land |
|---|---|
| 0 to 8 m | Crater, about 3 m deep, with a broken rim |
| 8 to 20 m | Cracks, torn turf, bare soil. Trees uprooted |
| 20 to 35 m | Roofs and fences lost. Remaining trees lean towards the crater |
| 35 to 60 m | Leaves stripped. Wind and dust only |

**Afterwards**

- The crater is saved with the region. Rain fills it, so it can become a pond.
- Nothing grows there until Mend the Land or Purify is used.
- Casting it raises the region's corruption, which mutates the wildlife nearby.
- In a town, buildings are damaged through the normal destruction system, so they can be rebuilt.
- Not allowed on ground that would block a quest or trap the player. There, the crater is replaced by cracks and scorched soil.

**How it stays affordable (proposal, untested)**

- The crater is a ready-made mesh blended over the land, in three sizes. The terrain itself is not sculpted during play.
- At most 24 slabs and 60 loose objects move at once, on guided paths and not full physics.
- Soil and dust are GPU particles. Grass bends in its material, from the position of the spell.
- One Hollow Sun can exist at a time.
