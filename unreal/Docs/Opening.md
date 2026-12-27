# The beginning of the game

Owner's words, 26 December 2026: he wakes in a field with no memory of how he got there. Greyhaven is under attack. He clears the attackers and then their leader, which begins the freeing of the village. Greyhaven becomes the central hub, and starts run down. The merchant sells basic gear for now. Whatever class is chosen, starter weapons lie there to be picked up.

**Built and filmed from start to finish on the owner's PC, 26 December 2026:** waking, choosing a class, taking the weapon, all four groups, the leader, the village set free, and the first trade, in 80 seconds. **Not balanced:** the film refills his health and nobody has played it.

| Moment | What happens | Where |
|---|---|---|
| Title | Over the dark field. Any button begins | `AOELevelMood`, `AOEHUD` |
| Waking | Black, then he lies there, stirs and gets up. One line: he does not remember how he came here | `World/AOEOpening` |
| Class | The character screen opens by itself. Archmage, Warrior or Archer | `Progression/AOEProgressionTable.inl` |
| Weapon | Sword, bow and staff lie in the grass. Only his own can be taken | `Weapons/AOEPickup` |
| Attack | Nine Ashen Hollows in four groups along the road. Four fires. A cleared group stays cleared after loading | `World/AOESiege` |
| Leader | Comes down the road when the last of them is dead. Calls two more at half his health | `UAOEEnemyDefinition::CreateLeader` |
| Taken | Windows dark, forge and chimneys cold, tavern door nailed shut behind a barricade, awnings torn, tables tipped over, stakes at two edges of the square | `World/AOEHomecoming`, mesh `SM_L_Taken` |
| Freed | A short dark. The fires are out, the boards are off, the tables stand and the first holes in the roofs are covered with new wood. Then the lights come on outwards from the tavern, one house after another, for 16 seconds, and smoke rises from each chimney with them. It is still a run-down village: nothing is there that was not there before. Milestone `Freed` in region `Greyhaven` | `World/AOEStory`, `AOEWorldStateSubsystem`, `World/AOEHomecoming`, mesh `SM_L_Back` |
| Trade | Four pieces of plain clothing with armour, paid for in coins | `Trade/AOEShop`, `AOEWardrobeComponent` |

Where everything stands is data: `SourceArt/World/Lane/story.json`, written by `Tools/Art/story_spots.py`. It can follow the layout of Packet 017 without a change to the code.

## Decided here, and easy to change

- **Coins.** Hollows carry 2 to 5, the leader 45 to 60. Prices 14, 18, 20 and 32. "Coin" is a neutral word, not a name from the story.
- **Three classes.** A new game offers the three from the design branch. The ten older ones stay in the code for saves that have them. Perk trees are unchanged.
- **Sword and bow use stamina** for their charged blows, the staff uses aether.
- **On death** he wakes in the field again. What he has killed stays dead.

## Open

- **The leader's body.** He wears a Hollow's body, larger. That is a stand-in and not a finished design. His own needs the owner's yes, like every creature.
- **The bow does not bend.** Only the string moves.
- **The starter staff** is the finished one with the crystal. A plainer one would suit the beginning.
- **He cannot die in the film** of the opening. `story.csv` marks each time he would have.

## Testing

`-AOEStoryFilm` plays it all and writes `Saved/Film/story.mjpeg` and `story.csv`. `-AOEClass=Archer` or `Archmage` for the others; without it, Warrior. `-AOENoStory` gives the freed village at once. The older films start on the road as before.
