# Rehatched NXT 0.5.3 UHD validation

## Offline results

| Check | Result | Evidence |
| --- | --- | --- |
| Portable C++ simulation | 444 unique test bodies and 335,741 assertions passed with Unreal API substitutes | [Test names and method](PortableSimulation.txt) |
| Preservation against the uploaded 0.4.3 ZIP | 202 audio files, 135 gameplay and networking files, 24 rule/world files and 106 runtime test source files matched byte for byte. Three simulation files, two tests and two data files have reviewed Map Room changes | [Comparison](BaselineComparison.json) |
| Project integrity | 85,086 checks passed across the 7,661-file source inventory | [Source checks and warnings](SourceChecks.json) |
| Selected assets | 2,299 decoded textures and 101 decoded WAV files with distinct package paths, lengths and SHA-256 hashes verified | [Release checks](ReleaseChecks.txt) |
| Texture density | All 2,299 hashes changed from 0.5.1. Every width and height increased. 187,904 bounds checks for the four sampling offsets passed | [Release checks](ReleaseChecks.txt) |
| Effect sheets | 38 native descriptors and 580 frame bounds, plus loading, padding and invalid layout cases | [Release checks](ReleaseChecks.txt) |
| Building presentation | 322 surface and 270 Inferno level bindings, 8,880 placements and health states | [Release checks](ReleaseChecks.txt) |
| Unit presentation | 58 sheets and 2,082 native Board UV samples | [Release checks](ReleaseChecks.txt) |
| Terrain | 387,096 placement cases with portable maths, four wrap seams and both clearings | [Release checks](ReleaseChecks.txt) |
| Tier artwork | 338 distinct upgrade transitions over 63 multi-level chains, all 254 menu selections checked | [Release checks](ReleaseChecks.txt) |
| Mission art | 196 unique brushes for 98 missions, including the original Valgos gift | [Release checks](ReleaseChecks.txt) |
| Inferno navigation | 816 portable assertions, including target identity, controller and viewport bounds | [Inferno report](InfernoMap.json) |
| Planet HUD | 531 assertions and 120 viewport/DPI combinations | [HUD result](PlanetHUD.json) |
| Planet drawing and selection | 780 centre selections, 16 live state changes, 85 view events, 18 zoom and viewport cases, zoom, damage, fortifications and capture loss with address and undefined-behaviour sanitizers | [Widget result](PlanetWidget.json) |
| Planner and Inferno | 113 planner thumbnail switches, zoom, moving, cancellation and range, plus Inferno markers, mini-map, drag and wheel input | [Release checks](ReleaseChecks.txt) |

The portable run excludes Unreal's native account-save and password tests and editor automation. Its compiler, mesh, paint and input substitutes exercise production methods without an Unreal installation. The recorded simulation in Tools/OfflineValidation/last-run-manifest.json accompanies this release. Older per-feature benchmark reports and previous release notes describe earlier builds. Use the records in this folder for 0.5.3.

## Town Hall 2 and close zoom

The new simulation cases exercise a Hall 1 lock, construction, access at Hall 2 with the first room, repair thresholds, upgrades, travel charges, territory and bot progression. In one offline starter run a rival completed its first room, reached Hall 2, deployed 25 monsters on the map and resumed construction. Actual timing depends on resources, workers and opponents.

The widget checks cover the 4K crop, missing detail, alpha across the blend, portrait and ultrawide views. The sanitizer pass used AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled. The [HUD refresh test](HUDRefresh.json) also passed 3,619 assertions. The [4K comparison](Rehatched-Map-Detail-0.5.3.png) uses the same offline map scene and camera for both backgrounds.

## Interpreting the art inventory

The editor reads the runtime flag on every entry in Plugins/BackyardMMO/Content/Data/asset-manifest.json. A fresh install selects 1,341 existing texture addresses and 958 additional ones. The line mask is solid white at higher resolution. One native transparent spacer is deliberate. The unused 5,261 source files include conversion references, original media and alternate sound encodings. They are excluded from the new art import. The selected paths are grouped in Tools/Rehatched/image-sets.json. The original game rules, source evidence and simulation atlas descriptors are kept separate from the installed display sheets.

The source validator reports eight legacy surface IDs without usable surface art. IDs 112, 128 and 130 have no playable surface levels in this catalog, and 122–126 are reserved placeholders. The independent Inferno records use their own mappings. Every populated, non-placeholder level is checked against the new building table.

## Reproduce the checks

From the project root, use a Linux development environment with Python 3.10 or later, Pillow and a recent g++ with C++20 support. The packaged game does not need these tools.

```sh
python Tools/Rehatched/verify_release.py
python Tools/Rehatched/verify_release.py --baseline "/path/to/original-0.4.3-Full-Source.zip" --simulation
```

The longer invocation includes the original archive comparison and portable C++ simulation. The art preparation utilities under Tools/Rehatched accept the extracted BYMR_Assets masters. They are for developers rebuilding the supplied art. Some require NumPy, Node.js or ImageMagick 7. Always work in a copy. After intentionally changing the prepared assets, update the selection if needed, run index_art.py and repeat the release checks.

For structure art, run buildings.py, tiers.mjs, ruins.mjs, damage.py and extra_cards.mjs in order. Rebuild the planner icons after the building tiers. Run quests.mjs after the building and map packers to capture the correct level artwork and tribe portraits. Run compatibility.mjs after units.py. Pack the menu with pack_menu.mjs followed by branding.mjs, and run rewards.mjs before quests.mjs. All game-ready output is included. There is no need to regenerate anything for installation.

**Legacy extraction tests.** The original Flash conversion suite checks obsolete sample pixels, fallback flags, asset dimensions and exact source byte identity. Its previous results apply to those earlier versions. It is separate from the current release checks. Use the untouched 0.4.3 tree to reproduce the extraction tests.

## Reading the 4K results

[Unit scale](Rehatched-NXT-UHD-Units.png) compares visible silhouettes from the supplied atlases, excluding shadows and alpha padding. The same poses are projected at 3840 × 2160 with camera widths of 10,500 and 6,200. [Building crops](Rehatched-Building-Detail.png) and [terrain samples](Rehatched-Terrain-4K-Detail.png) compare matched regions. The previews are offline illustrations. The terrain packer adds painted fine detail to the original clearings. Several poses, terrain edges, scene paintings and animation patches depend on reconstructed details. Newer and larger images alone cannot guarantee clarity at every scale.

The new materials use four rotated sample points, weighted by alpha, with local UV clipping before atlas scale and offset. The offline tests check the tap positions and frame math. These checks cannot compile a GPU shader or measure frame time. [Terrain](Terrain.md) and [map](MapArtwork.md) include separate registration checks.

## Remaining Windows checks

1. Run Setup-and-Open.cmd from a clean extraction. Confirm all selected textures and waves import, both maps open, materials compile, the correct title appears and there are no missing-package warnings.
2. Close the editor and run Run-Unreal-Tests.cmd. Check the generated JSON report for failures, incomplete cases and missing registrations. Run Package-Windows.cmd and launch the cooked build as well.
3. In the actual game, inspect the menu, resource bars, tooltips, card labels, hover, disabled states and pop-ups at 1280 × 720, 1920 × 1080, 2560 × 1440, 3840 × 2160 and ultrawide resolutions. Check focus, click targets, keyboard input and window transitions.
4. On a 4K monitor, compare Play in New Window and the packaged client at native 3840 × 2160, with Windows scaling at 100% and 150%. Confirm that the actual game viewport is 3840 × 2160 and both screen percentages are 100. Check the two UHD material graphs and inspect the 976 × 1170 Town Hall and a 2304 × 2016 Pokey sheet in the texture editor. Inspect surface and Inferno at min/max zoom, crowded edges, construction, upgrades, collection, damage, repairs, unit facings, deaths, planner movement and battle effects. Check the original menu, yard and battle music, effects, volume, mute and transitions on a real audio device.
5. Check the lock with a Hall 1 yard and an unbuilt room. Finish the first room and reach Hall 2, then check access with the host and a client. Verify damage, repair, upgrade and save/reload behaviour. Verify the full-screen map, search, Home, zoom, panel hide/show, each outpost relationship, coordinates, selection and return to the yard. Verify the separate Inferno map.
6. With a disposable copy of a save, test host and remote client login, reconnect, bot construction, invasion withdrawal, an outpost capture and save/reload. Profile memory, frame time and network traffic with the target population before deployment. No live network, packaged performance, GPU or audio-device results are claimed.
