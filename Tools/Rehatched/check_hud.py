"""Validate all Rehatched Slate skin slots and the old and new draw bounds.

Offline tests of PNG geometry, alpha and widget registration. Run the editor
automation suite for Slate layout, live fonts, input and GPU appearance.
"""
from pathlib import Path
from PIL import Image
import hashlib, json, re
import unittest

ROOT = Path(__file__).resolve().parents[2] / 'Plugins/BackyardMMO'
A = ROOT / 'SourceAssets'
P = ROOT / 'Source/BackyardMMO/Private'
BASE = Path(__file__).resolve().parent
LOGICAL = json.loads((BASE/'logical-size.json').read_text(encoding='utf-8'))
HUD = json.loads((BASE/'image-sets.json').read_text(encoding='utf-8'))['hud']
SHAPES = (
    1,59,97,130,132,134,225,236,241,364,367,486,517,553,575,582,584,680,682,685,688,691,
    1253,1346,1433,1577,1590,1596,1620,1710,1718,1721,1733,1736,1738,1739,1740,1911,1912,
    1914,1916,1919,1921,1926,1928,1930,1931,1932,1935,1936,1937,1938,1939,1940,1945,1946,
    1998,1999,2006,2008,2010,2026,2029,2030,2031,2032,2035,2036,2037,2038,2068,2069,2073,
    2074,2103,2143,2411,2412,2521,2524,2525,2567,2568,2569,2570,2574,2575,2576,2578,2583,
    2595,2596,2598,2600,2601,2602,2603,2604,2605,2606,2607,2608,2609,2610,2611,2612,2613,
    2615,2616,2617,2618,2619,2620,2621,2622,2623,2624,2625,2627,2851,3032)
SKINS = {'stone1':(54,36),'stone2':(59,36),'stone3':(79,36),'stone4':(80,37),
         'lava1':(81,37),'lava2':(61,37),'lava3':(61,37),'lava4':(61,37),
         'btn_zoom_in':(27,27),'btn_zoom_out':(27,27),'stonemenu2':(232,54),'wood1':(276,54)}
BARS = {**{f'derived/ui/original/resource_{k}.png':(146,44) for k in ('twigs','pebbles','putty','goo')},
        **{f'derived/inferno/ui/resource_{k}.png':(148,56) for k in ('bones','coal','sulfur','magma')}}
PIECES = sorted((A/'source_client/images').glob('*_frame1_*.png'))

class HUDChecks(unittest.TestCase):
    def test_complete_high_density_pack(self):
        self.assertEqual(len(set(HUD)),298)
        self.assertEqual(sum(p.startswith('rehatched/planner/') for p in HUD),113)
        for relative in HUD:
            with self.subTest(texture=relative), Image.open(A/relative) as im:
                w,h=LOGICAL[relative]
                if relative.startswith(('rehatched/controls/','rehatched/planner/')):
                    # Dedicated controls already used 2× textures in the baseline.
                    scale=2
                else:
                    scale=4 if max(w,h)<300 else 3 if max(w,h)<500 else 2
                self.assertEqual(im.size,(w*scale,h*scale))
                self.assertEqual(im.format,'PNG')
                im.verify()

    def test_logical_brush_size_and_quest_lines(self):
        hud=(P/'BYMHUD.cpp').read_text(encoding='utf-8')
        for key in ('Width','Height'):
            self.assertIn(f'Number(Asset,TEXT("logical{key}"),BYMUI::Number(Asset,TEXT("{key.lower()}")))',hud)
        row=hud[hud.index('TSharedRef<SWidget> MissionRow('):hud.index('void ToggleMissionDock(')]
        self.assertIn('EStretch::ScaleToFit',row)
        self.assertIn('EStretchDirection::DownOnly',row)
        self.assertNotIn('ClipToBounds',row)
        self.assertIn('AddLine(TEXT("MissionName_"),1.f',row)
        self.assertIn('AddLine(TEXT("MissionDescription_"),16.f',row)
        self.assertIn('WidthOverride(294).HeightOverride(15)',row)

    def test_alpha_and_geometry(self):
        expected = {A/f'source_client/shapes/{n}.png':None for n in SHAPES}
        expected.update({A/f'ui/{n}.png':wh for n,wh in SKINS.items()})
        expected.update({A/name:wh for name,wh in BARS.items()})
        expected.update({file:None for file in PIECES})
        expected.update({A/'alliances/redx.png':(27,27)})
        expected.update({A/f'derived/ui/placement_{n}.png':(256,128) if 'diamond' in n else (128,128)
                         for n in ('outline','diamond','diamond_fill','diamond_outline')})
        self.assertEqual(len(expected),158)
        for path,wh in expected.items():
            with self.subTest(asset=path.name), Image.open(path) as im:
                self.assertEqual(im.format,'PNG')
                if wh: self.assertEqual(tuple(LOGICAL[path.relative_to(A).as_posix()]),wh)
                alpha = im.convert('RGBA').getchannel('A')
                if path.name=='59.png':
                    self.assertEqual(im.size,(84,84))
                    self.assertIsNone(alpha.getbbox())
                else:
                    self.assertIsNotNone(alpha.getbbox())
                    self.assertGreater(sum(alpha.histogram()[1:]), im.width*im.height*.005)
                # Prevent a mirrored rail from rendering off its allocated page.
                if 'filler' in path.name:
                    self.assertGreater(sum(alpha.histogram()[190:]),im.width*im.height*.93)

    def test_distinguishable_states(self):
        def unique(files):
            hashes=[]
            for f in files:
                with Image.open(A/f) as im:
                    hashes.append(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
            self.assertEqual(len(hashes),len(set(hashes)))
        unique(BARS)
        unique([f'source_client/shapes/{n}.png' for n in (130,132,2069,2073,2074,2411,2412)])
        unique([f'ui/{name}.png' for name in SKINS if name.startswith(('stone','lava'))])

    def test_native_bindings_and_logo(self):
        hud=(P/'BYMHUD.cpp').read_text(encoding='utf-8')
        for slot in ('ui/title.png','ui/splash.png','ui/wood1.png','alliances/redx.png'):
            self.assertIn(slot,hud)
        for file in PIECES:
            if not file.name.startswith(('2674_', '2682_')):self.assertIn(file.name,hud)
        with Image.open(A/'ui/title.png') as logo:
            self.assertAlmostEqual(logo.width/logo.height,360/111,delta=.01)
            self.assertIsNotNone(logo.convert('RGBA').getchannel('A').getbbox())
        self.assertIn('Backyard Monsters Rehatched NXT',hud)
        self.assertIn('EStretch::ScaleToFill',hud)
        self.assertIn('SAssignNew(MapCanvas,SBYMWorldMap)',hud)
        self.assertIn('SAssignNew(PlannerCanvas,SBYMYardPlanner)',hud)

    def test_editable_controls(self):
        hud=(P/'BYMHUD.cpp').read_text(encoding='utf-8')
        expected={}
        for theme in ('yard','orbit'):
            expected.update({f'{theme}_{state}':(128,56) for state in ('normal','hover','focus','readonly')})
        for tick in ('empty','checked','mixed'):
            expected.update({f'{tick}_{state}':(32,32) for state in ('normal','hover','press')})
        expected.update({f'scroll_{state}':(28,28) for state in ('track','thumb','hover','drag')})
        expected.update({f'button_{state}':(158,72) for state in ('hover','press')})
        expected.update({f'spin_{state}':(32,32) for state in ('idle','hover','active')})
        expected['spin_arrows']=(24,32)
        self.assertEqual(len(expected),27)
        hashes=set()
        for name,size in expected.items():
            path=f'rehatched/controls/{name}.png'
            with self.subTest(slot=name), Image.open(A/path) as im:
                self.assertIn('TEXT("'+path+'")',hud)
                self.assertEqual(im.size,tuple(2*n for n in size))
                rgba=im.convert('RGBA')
                self.assertIsNotNone(rgba.getbbox())
                hashes.add(hashlib.sha256(rgba.tobytes()).digest())
                if name.startswith(('yard_','orbit_')):
                    # Both normal and focused fields draw white text. Check
                    # contrast over the sampled nine-slice text interior.
                    for x,y in ((16,14),(64,28),(110,42)):
                        r,g,b,a=rgba.getpixel((2*x,2*y))
                        self.assertEqual(a,255)
                        self.assertLess(max(r,g,b),116)
        self.assertEqual(len(hashes),len(expected))
        self.assertNotRegex(hud,r'S(?:New\(|AssignNew\(\w+,)SScrollBox\)(?!\.ScrollBarStyle\(&ScrollStyle\))')
        self.assertEqual(hud.count('SEditableTextBox).Style(&YardInputStyle)'),5)
        self.assertEqual(hud.count('SEditableTextBox).Style(&OrbitInputStyle)'),2)
        self.assertEqual(hud.count('SNew(SCheckBox).Style(&ToggleStyle)'),2)
        self.assertIn('SNew(SSpinBox<int32>).Style(&QuantityStyle).MinValue(1).MaxValue(100)',hud)
        self.assertIn('PasswordBox,SEditableTextBox).Style(&YardInputStyle).IsPassword(true)',hud)

    def test_placement_coverage(self):
        with Image.open(A/'derived/ui/placement_diamond.png') as im:
            self.assertEqual(im.getpixel((512,256))[3],0)
            for x,y in ((128,1),(1,64),(254,64),(128,126)):
                self.assertEqual(im.getpixel((4*x+2,4*y+2))[3],255)
        with Image.open(A/'derived/ui/placement_diamond_fill.png') as im:
            self.assertEqual(im.getpixel((512,256)),(255,255,255,55))

    def test_frame_corners_leave_room_for_fillers(self):
        for width,height in [(520,540),(530,560),(530,610),(560,340),(780,650),(960,740)]:
            full=(width+24,height+28)
            self.assertEqual(54+(width-153)+123,full[0])
            self.assertEqual(93+(width-181)+112,full[0])
            self.assertEqual(182+(height-218)+64,full[1])
            self.assertEqual(58+(height-188)+158,full[1])
            self.assertGreater(min(width-181,height-218),0)

if __name__=='__main__':
    unittest.main(verbosity=2)
