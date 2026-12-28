# Greyhaven 0.3.5 playtest polish — combined review candidate

Separate review source based on exact published 0.3.4 commit `0e83dda2e4f8ffcb6d67570db15c90234f8a7c82`. No changes to main, Claude's Unreal branch, existing beta releases, or paid tools.

## Integrated source reviews
- Compact four real controller action slots and actual attack/charge/evade/school input: `5e873b09a7193d1fc70b4a3c81255588a9b9170c`.
- Owner-approved darker blackened-iron and violet/bone palette: `8eb0b0ff12a297b5e4c64ce580ce0991be814175`.
- Corrected human civilian idles and gaze, including final roll correction: `7ea78e7801b1146b54a57954ae03f0eadeb42309`, `1d9b74a4193b512947c0c7e7c21c72d70c24ecf5`, `909d897f047d86d6b22777f06b1e02e5194e3784`.
- Native character creation and controller menu navigation: `434362387b1855422e61bba200c41431cbb14985`. Both real rags appearances work for the existing staff beta; unimplemented classes remain locked review options, not fake gameplay.
- Incremental scan-derived materials with matte R6.1 correction: `a40db9bb446443de1a895bc43299100d9172ed01`, `b5f425549688a1fb60b0f54709ff3b8fe66ffe2a`. Not final premium art approval; future R7 architecture work is excluded.
- Combined input ownership regression and PS5 Create / PS4 Share display labels; the physical Back button mapping is unchanged. Touch and keyboard actions remain available, and menus remain non-pausing.

## Verification scope
Pinned Godot 4.7.2 full pre-R6.1 integration gate passed 28 suites plus strict civilian and baseline PBR runs (30 runs), six asset validator commands, script parser/scene startup, actual staged 72/72 Greyhaven combat completion, 425 live checks, 105 controller checks, 48 creator checks, 20 combined menu ownership checks, 90 civilian strict checks and 99 recovery checks. After R6.1, reimported revised maps, exact static 15-map SHA/import validation, parser, both PBR modes, existing world visual smoke, recovery and controller ownership tests passed. The Linux-only review child will capture native gameplay scenes from the same crypt tree and run the full integrated regression gate again.

Marketing version 0.3.5 and intended export build 1007 are prepared in source metadata only. Existing official GitHub iOS pipeline derives actual build number as 1000 + its workflow run number and must independently verify the real IPA plist, ARM64 executable and package. No macOS build or release has been run for this candidate at review time. Physical iPad M2 installation, controller hardware and sustained FPS remain user acceptance tests.
