# Quest rehearsal

Use the existing v1 packet state graphs with the sidecar in quests.schema.json.
All test names are placeholders. Author narrative privately. From this directory:

    python quest.py example.json quests.json --events events.json --save /private/run.json
    python quest.py example.json quests.json --load /private/run.json
    python -m unittest -v test_quest

The synthetic profile emits BossDone as its completion identifier. The example
maps it to a boss objective. Supply a stable unique ID per occurrence. Each
event is an object with id, kind and subject. A subject is the director's
dialogue beat, choice, item, encounter, boss, location, failure, recovery or
signal identifier. Increment count by one per occurrence. Use different
choice subjects to branch, and different destination states to represent
failure, recovery, success or lasting consequences. Entering another state
resets all counters on the old state. A terminal has no outgoing edges.

Choose main, side, resident or fragment per graph. Supply the associated npc
for a resident or any dialogue/choice. NPC availability uses world flag
requires and blocks. Each collection binding uses a unique integer slot 1–7
when category is fragment. Use --complete for release-set validation. The
seven-slot test constructs blank synthetic graphs without assigning any
story content. Run on individual subsets without --complete.

All eligible graphs see each event. Scope subjects by quest if an event should
be private. Guards read the pre-event flag set. Contradictory simultaneous
changes fail before committing anything. Event IDs replay idempotently. The
CLI rejects unhandled events so missing transitions surface during authoring.
Track states and counts by binding ID and zero-based rule index. Receipts are
deduplicated per quest and reward ID. Never grant an inventory item from a
status dump. Rehearsal saves are local event logs with a digest of graphs and
bindings. A changed revision requires an explicit migration. Replay does not
issue live commands. Long-running production saves need compaction and
transactional receipt storage.

Keep AOEOpening, AOEStory::Awake and the existing Greyhaven sequence authoritative.
Initialize read-only predicates from the approved region milestones after the
opening. Never clear native milestones from reversible sidecar flags. Persist
reversible state separately with a reviewed upgrade from AOESaveGame v4.
Existing story-suppressed film/test modes must remain isolated. No runtime
dialogue, HUD, grant, save or world-state code has been installed.
