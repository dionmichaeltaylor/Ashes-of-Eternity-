# Lived-in world production pass
Owner direction: the world must feel inhabited, purposeful and alive, not an empty showcase. All examples are proposed ambient presentation; preserve established story, schedules, quest states, combat, NPC identities and world geography. No new named lore, gameplay economy, persistence rules or mandatory day/night system without owner approval.

## Integrate existing systems first
Unreal phase-1 contains AOEAmbience, AOEFixture, AOEWeatherSubsystem, AOEWorldStateSubsystem, AOEPersistentObjectComponent, AOEScatter, AOELevelMood, AOEHomecoming, AOESiege and AOEStory. Inspect interfaces and existing implementation, then extend only gaps. Do not introduce parallel world state or schedule systems. Existing state determines which people/props/activity are present; safe/hostile/aftermath states must not contradict narrative.

## Greyhaven benchmark
Use existing approved layout and residents. Compose small purposeful activity pockets: smithy work (hammer rhythm, embers, tools and cooling vessels), market (goods sorted by use, baskets, crates, stalls), homes (stacked firewood, drying cloth, repairs, worn thresholds), gathering/social spaces (small conversations, seated or standing poses). These are art/activity examples, not confirmed new locations. Populate only locations that exist and fit state. Add asymmetry, signs of repair, mud/wear along walked routes, chimney smoke where fires are lit, window light where appropriate, localized sound beds. Avoid blanket clutter and identical repeated loops. Do not place activities in combat routes or block navigation.

## NPC ambient behavior
Prefer existing animation assets and behavior hooks. Use bounded cosmetic activity slots with occupation/pose tags, approach/leave paths, occupancy and cooldowns. Stagger loop phases and animation variations. Interrupt ambient actions for existing interactions/combat/story events, release slots on destruction or unload. No new quest logic, relationship simulation, economy or gameplay schedules without approval. Distant inhabitants can use cheaper animation/update rates; nearby ones maintain quality.

## Wilderness and ruins
Natural clusters rather than random uniform scatter: undergrowth near trees, exposed roots, animal signs, eroded paths, accumulated debris, wind-responsive vegetation, moisture in depressions. Use existing wildlife if approved. Ruins show cause and age via collapsed masonry, soot, old repairs, encroaching plants and abandoned objects. Avoid inventing plot events through props. Dungeons need echoes, localized drips, flickering practical lights, environmental motion and recognizable landmarks; preserve combat readability.

## Ambient audio and motion
Layer location bed, localized sources and occasional one-shots; vary timing deterministically where useful. Crossfade by location/state; no overlapping excessive loops. Animate cloth, hanging signs, foliage, smoke, sparks and water only where existing environment supports them; keep motion subdued and meaningful. No new Water magic. Weather effects must use existing weather subsystem if active. Respect audio/visual accessibility and performance.

## Performance
Use existing AOEScatter/instancing, culling, LODs, animation budgeting, pooled ambient VFX and bounded concurrent sounds. Avoid per-frame logic for each background prop; stagger updates and use distance-based activation. Preserve 1080p/60 FPS target on GTX 1660 Ti 6GB/16GB RAM; measure actual baseline and populated scene, not estimates. Profile GPU/game/render thread, draw calls, animation, audio voices and VFX counts. Reduce background activity before compromising combat cues.

## Acceptance
Capture 60–90 seconds of matched traversal at actual camera including idle observation, transitions and existing story states. Verify visual variety, believable placement, no floating props/clipping, no synchronized crowds, navigation and interaction intact, ambient state correctness, no duplicate spawns on reload, and measured performance. Record approved assets and unresolved issues. Stage one Greyhaven slice first, then scale to other approved areas.
