# Map art at 4K

The map uses the original NXT camera, targeting, odd-row hex geometry, host data and animation clocks. The 202 replacement textures occupy the same paths and logical slots as 0.5.2. The full set would take 485.4 MiB as uncompressed four-channel pixels before any mipmaps or engine overhead. Actual residency depends on the engine and the current scene.

| Artwork | Installed pixels | Registration |
| --- | --- | --- |
| Surface planet | 7840 × 5015 | Full projection, horizon and field |
| Surface close-up | 4704 × 3009 | Central 3/7 of both axes, aligned with the full globe |
| Inferno frontier | 4800 × 3600 | Same 1600 × 1200 play space |
| Inferno miniature | 536 × 404 | Same 134 × 101 display area |
| Pushpins | 84 × 100 each | 21 × 25 display area, five variants per colour |
| Stronghold buffs | 8000 × 220 per sheet | 40 frames of 200 × 220, played in 100 × 110 map units |
| Health levels | 164 × 272 | 17 rows of 164 × 16 |
| Brukkarg pass | 1400 × 3684 | New tall painting based on the Rehatched panorama |

The surface packer makes a 10976 × 7021 working image. New meadow brushwork follows the original lighting and grass colours. Fresh woodland, horned rock and mushroom silhouettes sit along the rim. The sky, river and some horizon details still derive from the earlier painting. The working image stays outside the game. Both imported textures fit under 8192 pixels per axis.

The widget draws the full planet first. Above 135% zoom, it blends in the central crop from the existing `ui/map.v1.jpg` slot, reaching full strength in the centre at 195%. A feathered edge keeps the transition smooth on wide screens. If the detail texture is unavailable, the overview remains visible. The crop covers the 3840 × 2160 view at 225% with enough source pixels to avoid enlargement. The map uses the original projection for territory, input and site positions. The separate Inferno map is unchanged.

## Inspect the result

[World map preview](Rehatched-World-Map-Offline-Preview.jpg), [matched terrain crops at 225%](Rehatched-Map-Detail-0.5.3.png) and [Inferno preview](Rehatched-Inferno-Map-0.5.2.jpg) use offline test scenes with the native widget draw commands. The surrounding surface HUD is composed separately. These are reference images for layout and artwork. Check final sampling and text in Unreal.

1. After reimport, verify the surface and Inferno textures in the editor against the pixel sizes above.
2. Open the map at 3840 × 2160, try all three zoom stops, pan, toggle the side panel and select a base near the edge of the planet. Check the pointer, name, range and selection outline against the site.
3. Check a damaged base, a fully fortified site and a buff animation for neighbouring-frame bleed.
4. Open the Inferno map, select a rival and drag its miniature to the corners. The miniature and main terrain should agree. The selection should follow the same site throughout.

## Rebuild artwork

The prepared images are included. For an optional rebuild, use Node.js, Python with Pillow, Inkscape, ImageMagick 7 and a C++17 compiler. Run these commands from the project root with the original BYMR assets directory. The map packer uses the terrain packer's shared C++ material sampler and the source paintings under `Tools/Rehatched`.

```sh
python Tools/Rehatched/map.py /path/to/BYMR_Assets --inventory /tmp/map.lst
python Tools/Rehatched/check_map.py
python Tools/Rehatched/check_frontier_widget.py
python Tools/OfflineValidation/check_planet_widget.py --sanitize
python Tools/OfflineValidation/check_planet_hud.py
python Tools/OfflineValidation/check_inferno_map_ui.py
python Tools/Rehatched/index_art.py
```

To rebuild only the planet textures, run `node Tools/Rehatched/pack_planet.mjs` and then update the index. Reimport prepared game art after the index is rebuilt. Keep the authored logical image sizes intact.
