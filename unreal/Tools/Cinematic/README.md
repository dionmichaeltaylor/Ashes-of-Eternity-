# The film before the game

`AAOEPrologue` plays it. What it shows and says is the owner's and stays out of this repository. On the PC it lies in the project:

| What | Where | Without it |
| --- | --- | --- |
| Shots, one line each | `Content/Cinematic/Shots.txt` | no film, the game begins in the field |
| Words, one line each | `Content/Cinematic/Narration.txt` | no film |
| Recordings, named like the lines | `SourceArt/Cinematic/<name>.wav`, imported by the stage `cinematic` to `/Game/Cinematic` | the line is only written |
| Painted distance, farthest first | `SourceArt/Cinematic/T_Cine_Plate0..3.png` | that shot stays dark |
| Pieces for the dark stage | `SourceArt/Cinematic/SM_Cine<place>.fbx` | that shot stays dark |
| Music | `SourceArt/Audio/prologue.wav` | silence |

To change a voice: put the new recording under the old name and run the stage `cinematic`. To change a shot or a caption: edit the text file. Neither needs a build.

Space twice (or A twice) skips it. It is shown for a new game only, never on Continue, after a death or while a saved game is loaded. `-AOENoPrologue` leaves it out for tests.
