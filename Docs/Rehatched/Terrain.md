# Terrain textures for 0.5.2

The two clearings retain the landforms, colour and orientation of the supplied Rehatched paintings. The packer composites new painted grass, clover, stone flakes and fissures over the enlarged source. It varies scale, offset, orientation and shear across overlapping regions. A material mask keeps meadow detail away from the water and cliff faces. The outer canopy and basalt tiles wrap through an overlap in each axis. Neither yard dimensions nor simulation coordinates change.

| Runtime texture family | Files | Dimensions in texels |
| --- | ---: | ---: |
| Surface and Inferno clearings | 2 | 6,144 × 4,096 |
| Forest and volcanic margins | 2 | 4,096 × 2,048 |
| Seven grass and four lava samples at two sets of legacy paths | 22 | 800 × 400 |

The 26 files total 89.25 MiB on disk. One decoded RGBA8 clearing and its matching margin occupy 128 MiB before any mipmaps, platform compression or engine copies. This is a byte calculation, not measured video memory usage.

## Checks

Run `python Tools/Rehatched/check_terrain.py` from the project directory with Pillow and a C++17 compiler installed. The test reads the shipped PNGs and compiles the board's ground methods with standalone maths adapters. All 387,096 board placements passed, including realm changes, UV phase and clearing bounds. All 22 secondary files decoded at the expected dimensions. The placement checks do not launch Unreal.

| Margin | Wrap step on X | Interior reference on X | Wrap step on Y | Interior reference on Y |
| --- | ---: | ---: | ---: | ---: |
| Forest | 3.027 | 2.714 | 2.848 | 2.874 |
| Basalt | 1.014 | 1.027 | 1.254 | 1.151 |

The steps measure mean absolute channel differences between adjacent pixels in 8-bit RGB. Each wrap step must fall below 1.5 times the mean across the full corresponding axis. Each clearing also has an opaque playable area and at least eight fully transparent texels around the outside edge.

For the centre rectangle from (2480, 1650) to (3680, 2450), excluding the upper coordinate limits, mean absolute horizontal differences in 8-bit greyscale were 1.402 for the surface and 0.755 for Inferno. The same regions in the former 1,536 × 1,024 clearings, bilinearly enlarged to the new size, measured 0.477 and 0.193. This check catches missing fine detail. Display resolution, filtering and camera zoom will affect the in-game appearance.

## Rebuild and comparison

Run `python Tools/Rehatched/terrain.py /path/to/BYMR_Assets` with ImageMagick 7 and a C++17 compiler available as `g++` or via `CXX`. The packer uses the two source paintings under the supplied art folder, together with four material paintings in `Tools/Rehatched/TerrainMasters`. The material packer is a developer tool. The installed game reads the finished textures directly.

To compare an earlier release, supply its two `rehatched_clearing.png` files in surface and Inferno order. Run `node Tools/Rehatched/preview_terrain.mjs old-surface.png old-inferno.png`. The output shows matching 844 × 404 regions at the new texture's native pixel size. The left column shows the earlier paintings at four times their original dimensions with bilinear filtering.
