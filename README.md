# Backyard Monsters Rehatched NXT

**0.5.3 UHD source preview · Windows x64 · Unreal Engine 5.8**

This is a full source project based on NXT 0.4.3. It includes the native BackyardMMO plugin, prepared Rehatched art and the original NXT music and sound. The PHP site and its navigation are absent. The yard and planet map use the existing full-screen game interface. The project filename, native module names and save locations retain their original identifiers.

## Update from 0.5.2

1. Close Unreal, the host and every client. Keep a working copy of 0.5.2. Back up both host save folders, `Saved/BackyardMMO` and `Saved/SaveGames`, and any custom `Config/DefaultGame.ini` settings.
2. Extract the update into a copy of the 0.5.2 project, beside `BackyardMonstersNXT.uproject`. Merge the folders and replace matching files. The update only changes the project version in DefaultGame.ini. Reapply custom settings without reverting the version.
3. Run **Setup-and-Open.cmd** to rebuild the plugin and refresh the map textures. Rebuild packaged clients and the host together. Use a test copy of your world first. This update includes no save files and requires no world reset.

## World Map in 0.5.3

Players and rivals can use the full surface map at **Town Hall level 2** with a **completed level 1 Map Room**. The room must have at least half its health and no active upgrade. You can build it before the Hall upgrade completes. Higher Map Room levels are optional. Scouting, travel charges, battles, territory capture, protection and relocation keep their existing rules.

Rivals save for a missing Map Room and build it with their own workers and resources. They consider nearby free travel first when starting out and keep growing their yards. The host reports the current access reason to the native interface. Existing territories remain associated with their owners during repairs.

The planet uses a 7840 × 5015 overview and a 4704 × 3009 close-up with newly painted meadow and woodland detail. Both follow the same map coordinates. See the [4K map](Docs/Rehatched/Rehatched-World-Map-Offline-Preview.jpg) and [matched 225% comparison](Docs/Rehatched/Rehatched-Map-Detail-0.5.3.png).

## What changed at 4K

* The pack has 938,862,439 pixels across the 2,299 runtime textures, up from 185,463,977 in 0.5.1. Every selected image is larger on both axes. The artwork uses the largest available Rehatched originals, newly painted pieces, restored animation layers and redrawn vector controls. Some smaller historical paintings and moving parts still rely on reconstruction and resampling. The pixel count measures the packed images, not the amount of original detail.
* All 58 unit sheets were rebuilt. The visible size of monsters and workers is independent of the texture size, and their contact points stay on the ground. At the same 10,500-unit overview, the sample Pokey pose projects to 101 pixels tall at 3840 × 2160, up from 33. The worker projects to 115 pixels, up from 43. See the [matched offline comparison](Docs/Rehatched/Rehatched-NXT-UHD-Units.png).
* Both yards have 6144 × 4096 clearings. The Town Hall uses a 976 × 1170 crop. All 592 building levels retain their original pivots and timing. The map, outposts, effects, menus, mission illustrations, buttons and native HUD have higher-density art. Quest rows fit their text within the existing controls.
* The renderer starts at 100% game and secondary resolution with High DPI enabled. The new board materials take four samples inside each screen pixel to reduce shimmer when zoomed out. The importer checks source dimensions against the manifest and clears stale per-texture size limits. The manifest stores physical and layout dimensions separately.

**Memory and setup time.** The complete image library would require about 3.50 GiB if decoded once as RGBA8, before any editor copies, staging data, frame buffers or other overhead. Actual residency depends on the scene. Expect a longer first import and allow extra disk and memory headroom. No graphics card performance target has been verified.

[Building detail](Docs/Rehatched/Rehatched-Building-Detail.png) · [Terrain detail](Docs/Rehatched/Rehatched-Terrain-4K-Detail.png) · [Map artwork](Docs/Rehatched/MapArtwork.md)

## Install the full project on Windows

1. Close the editor, clients and host. Keep an untouched backup of the old project and both host folders, `Saved/BackyardMMO` and `Saved/SaveGames`.
2. Extract the complete release to a fresh, short path such as `C:\BYMR`. Keep the existing relative folders. Leave old generated Content, imported Art, Binaries, Intermediate and import caches behind. Old Unreal packages can otherwise enter the new cook.
3. Install UE 5.8 with a compatible Visual Studio C++ toolchain and Windows SDK. If the script cannot locate a custom engine install, set `UE_58_ROOT` to the directory containing its Engine folder.
4. Run **Setup-and-Open.cmd**. It builds the editor target, imports the selected artwork and NXT audio, prepares the maps and materials, validates setup and opens `BackyardMonstersNXT.uproject`. Allow time for the first import. The game needs no PHP server or separate art conversion.
5. Close the editor before running **Run-Unreal-Tests.cmd**. Inspect the report in TestResults. For a standalone build, use **Package-Windows.cmd**. Distribute the entire Windows output folder and rebuild the host and all clients together.
6. Test on a disposable world first. To try an existing world, stop the host and copy both backed-up save folders into the new host's Saved directory. Keep the originals until login, world state, raids and a second save/reload have been verified. Merge any custom server settings deliberately.

There is no prebuilt executable in this archive. Native Windows compilation, import, cooking and live play still need verification. See the [validation record and in-engine checklist](Docs/Rehatched/VALIDATION.md).

## In the game

The build menu retains its 120 × 160 logical cards. The layout, actions, timers and server decisions remain in NXT. Open the surface Map Room once the Town Hall reaches level 2 and the Map Room is complete to explore the planet. Drag or use WASD to move, scroll to zoom and select a hex to view its actions. Home returns the view to your base. The panel can be hidden. Inferno retains its separate map.

## Artwork

| Native area | Selected textures |
| --- | ---: |
| Buildings, decorations, cards, thumbnails and layers | 880 |
| Monsters, champions, workers and portraits | 492 |
| HUD, native controls and frames | 298 |
| Title, event, shop and reward art | 352 |
| Surface planet, outposts, tribes and Inferno map | 202 |
| Effects | 49 |
| Yard terrain and camera margins | 26 |
| **Total** | **2,299** |

The project selects 101 original NXT WAV files alongside the textures. All 202 source audio files are preserved. Two local art tables map the original building levels and sprite actions to the new sheets. The Map Room upgrade requirements reflect the earlier unlock. The bundled art was prepared from BYMR 0.13.1, with new illustrations, UI artwork, variants and effects for missing slots. Technical masks, geometry and the native typefaces retain their roles.

Each upgrade chain has distinct artwork at each level. Related buildings can still share base paintings, with different fitted details. Some worker and champion headings use mirrored poses. Three restored source slots cover two historical effect symbols and an extra locked portrait. The original game determines whether a given effect or portrait is shown. No new gameplay trigger was added.

## Previews and development

[Main menu](Docs/Rehatched/Rehatched-Menu-Offline-Preview.jpg) · [Surface yard](Docs/Rehatched/Rehatched-Surface-Preview.jpg) · [Inferno yard](Docs/Rehatched/Rehatched-Inferno-Preview.jpg) · [World map](Docs/Rehatched/Rehatched-World-Map-Offline-Preview.jpg) · [Inferno map](Docs/Rehatched/Rehatched-Inferno-Map-0.5.2.jpg)

[Upgrades](Docs/Rehatched/Rehatched-Building-Upgrades.jpg) · [Building damage](Docs/Rehatched/Rehatched-Damage-Preview.jpg) · [Creature poses](Docs/Rehatched/Rehatched-Creature-Poses.jpg) · [Quest illustrations](Docs/Rehatched/Rehatched-Quests.jpg)

The previews are offline compositions made with the shipped artwork. Map previews replay native paint commands with test entries. Actual text metrics, animation, graphics and multiplayer play need Unreal verification.

[Rehatched checks](Docs/Rehatched/VALIDATION.md) · [Earlier NXT documentation](HISTORY.md) · [Map Room mechanics](Docs/MAP_ROOM.md)
