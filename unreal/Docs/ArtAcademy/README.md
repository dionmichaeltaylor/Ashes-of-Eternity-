# Art Academy V1 — practical curriculum and production gate

This is project-specific instruction, reference-driven practice and evidence tooling; it does not change Claude's model weights or guarantee artistry. It is designed to stop functional-but-cheap assets being accepted. First read the existing project Handoff, VisualProductionBible, AssetQualityGate, REVIEW and morning correction branch. Newer explicit owner decisions take priority. Review this branch separately; bring only the Academy additions into the active branch when Claude has reconciled its current work. Do not overwrite a local CLAUDE.md: merge its existing instructions. No project config or runtime code changes.

## Install / use
Claude Code launched from repository root discovers CLAUDE.md and .claude/skills/art-director/SKILL.md. Invoke /art-director explicitly for art work. Confirm the skill is available with the installed client's skill list; if not, read the file explicitly. The optional art-reviewer agent provides internal critique, not independent approval. In Claude web chat or a session without repository skill discovery, attach/read the same instructions manually. Documentation: https://code.claude.com/docs/en/skills and https://code.claude.com/docs/en/sub-agents. No automatically executed hooks or elevated permissions.

## Curriculum
| Module | Practice |
|---|---|
| 01 Anatomy and sculpt | Matched clay sculpture, anatomy landmarks, deformation |
| 02 Physical materials | Skin/bone/leather/cloth swatch and baked detail |
| 03 Environment and lighting | Fixed-camera greybox-to-beauty scene |
| 04 Animation and combat | Contact, weight, anticipation and fair telegraph |
| 05 VFX | Fire and Blood benchmark before other schools |
| 06 Cinematic | Five-second offline proof before full film |
| 07 Interface and audio | Legibility and coherent sound |
| 08 Encounter and quest experience | Village-wide objective flow and human playtest |
| feedback.md | Known project failures; read before producing |
| exercises.md | Production exercises and corrective loops |
| Review tooling | rubric.json, example.json, check.mjs, test.mjs |

## Private reference and review workflow
Keep approved art, rejected screenshots, exact original filenames, hashes, owner message exports, reference permissions, master audio and unpublished narrative outside this public Git repository. Use a local folder selected by the owner. For each approved target, store a reference ID, revision, provenance, scope of approval, actual review message/date and SHA256. For each candidate, store exact artifact/build revision and immutable comparison evidence. A new revision requires a new review; no copying old approval forward. Maintain feedback as append-only dated local records (feedback.example.json); if owner changes direction, mark previous record superseded, preserve history. No generated score replaces a human review.

Node 18+ (same family as Accelerator2); standard library, no installs. Run from repo root:
    node unreal/Tools/Development/ArtAcademy/test.mjs
    node unreal/Tools/Development/ArtAcademy/check.mjs D:/Private/AOE/review.json D:/Private/AOE/evidence --stage review
    node unreal/Tools/Development/ArtAcademy/check.mjs D:/Private/AOE/review.json D:/Private/AOE/evidence --stage promotion
The example is intentionally incomplete and must fail. Keep evidence root separate from repo and use simple relative paths inside it. Validator reads only listed files; validates existence, nonempty bytes and SHA256, requires category evidence and numerical review fields, tests and approvals. It never executes asset files, opens URLs, uploads, modifies assets or certifies actual art. It checks recorded claims, not authenticity of reviewer, content of images, truth of scores or performance. Owner approval evidence must be confirmed by a human; a self-generated text file is not approval. Run for each candidate revision and archive receipt privately. No automatic merge or promotion. If local UE unavailable, keep status staged and state what cannot be verified.

## Integration
Codex branch codex/overnight-systems contains Accelerator3, creature tools and standalone rehearsals. Read its HANDOFF.md and SKELETAL.md at reviewed commit d22f4bc6644166f04462e8fb5812996a77adfe74. It has not proven UE5.9 import, actual art or target performance. Use disposable scratch editor before staging. Existing Accelerator2 static import is not for skeletal FBX. Use the recovery branch chatgpt/morning-quality-recovery as a separate correction review, not an automatic merge. Preserve work of other agents. No destructive cleanup or cloud uploads without authorization.

## First assignments
1. Ashen Hollow: locate exact original concept and compare with current, R2 and new sculpt. Prove anatomy and crown in clay before textures.
2. Fire and Blood: one standard/charged spell each, current timing and actual camera, coherent material and controlled impact.
3. Prologue: separately rendered 5–8 second shot, motion and lighting, not a gameplay close-up or slideshow.
4. Greyhaven: annotate existing village layout, meaningful sector progression, save-safe encounter design and actual human play.
Do not batch produce until respective representative sample passes external creative review.
