"""Validate all installed structure artwork, level bindings and animation cells.
Run directly with Python and Pillow, without the original RAR or UE5.
"""
import hashlib
import json
import math
import unittest
from pathlib import Path
from PIL import Image

PLUGIN = Path(__file__).resolve().parents[2] / 'Plugins' / 'BackyardMMO'
DATA = PLUGIN / 'Content' / 'Data'
ART = PLUGIN / 'SourceAssets'
REALMS = ('buildings', 'infernoBuildings')


def json_data(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def descriptors(data):
    if isinstance(data, list):
        for item in data:
            yield from descriptors(item)
    elif isinstance(data, dict):
        if 'texture' in data:
            yield data
        for item in data.values():
            yield from descriptors(item)


class BuildingVisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = json_data('catalog.json')
        cls.art = json_data('rehatched-buildings.json')

    def test_registration_matches_051(self):
        # This digest comes from the 0.5.1 level table. Physical texture and
        # atlas dimensions can change. Register damage and debris separately
        # against the new silhouette (see check_damage.py).
        excluded = {'textureWidth', 'textureHeight', 'frameWidth', 'frameHeight',
                    'breach', 'criticalBreach', 'destroyedComposite'}
        def logical(value):
            if isinstance(value, dict):
                return {k:logical(v) for k,v in value.items() if k not in excluded}
            if isinstance(value, list):
                return list(map(logical, value))
            if isinstance(value, float) and value.is_integer():
                return int(value)
            return value
        raw = json.dumps(logical(self.art), sort_keys=True, separators=(',', ':'))
        self.assertEqual(hashlib.sha256(raw.encode()).hexdigest(),
                         '06471469db200606e9ca7ccd4c41b4baff21b66d2ffe7ccbb4f18e18e482c285')

    def test_texture_density(self):
        group = Path(__file__).with_name('image-sets.json')
        paths = json.loads(group.read_text(encoding='utf8'))['buildings']
        self.assertEqual(len(set(paths)), 880)
        # Native crops for the first buildings visible after the tutorial.
        masters = {'townhall':(976,1170), 'twig':(869,1217), 'housing':(1120,1237),
                   'hatchery':(900,1204), 'outpost':(1143,1170), 'storage':(721,1182),
                   'flinger':(993,1184), 'inferno_townhall':(840,768),
                   'inferno_housing':(838,650), 'inferno_hatchery':(793,760),
                   'inferno_twig':(834,694), 'mushrooms':(1202,1309)}
        decoded = 0
        for rel in paths:
            path = ART / rel
            with Image.open(path) as im:
                decoded += 4 * im.width * im.height
                self.assertLessEqual(max(im.size), 8192, rel)
                if '/yard/art/' in rel:
                    if path.stem in masters:
                        self.assertEqual(im.size, masters.pop(path.stem), rel)
                    else:
                        self.assertGreaterEqual(max(im.size), 350, rel)
                if '/yard/flags/' in rel or '/yard/motion/' in rel:
                    self.assertEqual(im.mode, 'RGBA', rel)
                if '/yard/upgrades/' in rel:
                    self.assertGreaterEqual(max(im.size), 440, rel)
                if '/breaches/' in rel or '/ruins/' in rel:
                    self.assertGreaterEqual(max(im.size), 390, rel)
        self.assertFalse(masters)
        self.assertLess(decoded, 1400 * 1024 * 1024)

    def test_twig_patches(self):
        # Five registered clips cover ten levels, twice the source density
        # in each direction. The last six cells must remain transparent.
        rows = self.art['buildings']['1']
        sizes = [(152,218),(150,200),(152,168),(148,172),(148,154)]
        for i, (w,h) in enumerate(sizes):
            animation = rows[2*i]['animation']
            rel = animation['texture']
            self.assertEqual(rel, rows[2*i+1]['animation']['texture'])
            self.assertEqual((animation['frameWidth'], animation['frameHeight']), (w,h))
            self.assertEqual(animation['frames'], 34)
            with Image.open(ART / rel) as atlas:
                self.assertEqual(atlas.size, (w*8,h*5))
                for f in range(40):
                    x,y = f%8*w, f//8*h
                    frame = atlas.crop((x,y,x+w,y+h))
                    self.assertEqual(frame.getchannel('A').getbbox() is not None, f<34, (rel,f))

    def test_native_levels(self):
        # Empty legacy reservations and five surface placeholders have no visual level.
        for realm, count in zip(REALMS, (322, 270)):
            entries = {str(b['id']): b for b in self.game[realm]
                       if b['levels'] and b['id'] not in range(122, 127)}
            self.assertEqual(set(entries), set(self.art[realm]))
            self.assertEqual(sum(len(x) for x in self.art[realm].values()), count)
            for key, entry in entries.items():
                line = self.art[realm][key]
                self.assertEqual(len(line), len(entry['levels']))
                for i, row in enumerate(line):
                    self.assertEqual(entry['levels'][i]['level'], i+1)
                    w = row['composite']['pixelWidth']
                    self.assertAlmostEqual(row['composite']['pivotX'], w/2, places=3)
                    self.assertGreater(row['groundY'], 0)
                    self.assertTrue(row['destroyedComposite']['texture'].startswith(
                        ('rehatched/ruins/','rehatched/yard/art/rubble_')))
                    if 'animation' in entry['levels'][i]:
                        self.assertEqual(entry['levels'][i]['animation']['mode'], row['animation']['mode'])

    def test_dedicated_menu_art(self):
        additions=set()
        for realm in REALMS:
            for definition in self.game[realm]:
                rows=self.art[realm].get(str(definition['id']))
                if not rows: continue
                original=definition.get('menuTexture')
                local=rows[0].get('menuTexture')
                self.assertNotEqual(bool(original),bool(local))
                self.assertFalse(any('menuTexture' in row for row in rows[1:]))
                selected=original or local
                self.assertTrue(selected.startswith('buildingbuttons/'))
                with Image.open(ART/selected) as im:
                    self.assertEqual(im.size,(366,488),selected)
                if local: additions.add(local)
        self.assertEqual(len(additions),10)
        self.assertEqual(additions,{p.relative_to(ART).as_posix()
                                     for p in (ART/'buildingbuttons').glob('rehatched_*.jpg')})

    def test_images_and_clocks(self):
        checked = set()
        for item in descriptors(self.art):
            path = item['texture']
            self.assertTrue(path.startswith(('rehatched/yard/','rehatched/ruins/','rehatched/breaches/')))
            for key in ('pixelWidth', 'pixelHeight', 'pivotX', 'pivotY'):
                self.assertTrue(math.isfinite(item[key]))
            for key in ('pixelWidth', 'pixelHeight'):
                self.assertTrue(0 < item[key] < 400, (key, path))
            if 'frames' in item:
                self.assertTrue(0 < item['frames'] <= item['columns']*item['rows'])
                self.assertEqual(item['textureWidth'], item['frameWidth'] * item['columns'])
                self.assertEqual(item['textureHeight'], item['frameHeight'] * item['rows'])
                if item['mode'] == 'activity':
                    self.assertGreater(len(set(item['sourceFrameCycle'])), 1)
                for field in ('sourceFrameCycle', 'attackFrames', 'startFrames', 'idleFrames'):
                    for cell in item.get(field, []):
                        self.assertTrue(0 <= cell < item['frames'], (path, field, cell))
            if path in checked:
                continue
            checked.add(path)
            with Image.open(ART / path) as image:
                self.assertTrue(max(image.size) <= 4096)
                rgba = image.convert('RGBA')
                self.assertIsNotNone(rgba.getbbox(), path)
                if 'frames' in item:
                    self.assertEqual(image.size, (item['textureWidth'], item['textureHeight']))
                    # Some lights and doors are fully open/transparent at one end.
                    w,h = item['frameWidth'], item['frameHeight']
                    unique = set()
                    for j in range(item['frames']):
                        x,y = j%item['columns']*w, j//item['columns']*h
                        unique.add(hash(rgba.crop((x,y,x+w,y+h)).tobytes()))
                    self.assertGreater(len(unique), 1, path)
        checked.add('rehatched/yard/signals/contact.png')
        self.assertEqual(checked, {p.relative_to(ART).as_posix() for folder in ('yard','ruins','breaches')
                                   for p in (ART/'rehatched'/folder).rglob('*.png')})

    def test_states(self):
        surface = self.art['buildings']
        self.assertEqual(len(set(r['composite']['texture'] for r in surface['14'])), 10)
        self.assertEqual(len(set(r['composite']['texture'] for r in surface['127'])), 5)
        self.assertEqual(len(set(r['composite']['texture'] for r in surface['17'])), 5)
        for realm in REALMS:
            for i in ('1','2','3','4','13'):
                for level in self.art[realm][i]:
                    self.assertIn('yard/motion/', level['animation']['texture'])
            gates = self.art[realm]['114'][0]['championCageComposites']
            self.assertNotEqual(gates['open']['texture'], gates['closed']['texture'])
        for level in surface['140']:
            lamps = level['mapRoomRelationshipAnimations']
            self.assertEqual(set(lamps), {'self','ally','enemy','neutral'})
            self.assertEqual(len({lamp['texture'] for lamp in lamps.values()}), 4)
            self.assertEqual({lamp['frames'] for lamp in lamps.values()}, {32})
        for level in surface['22']:
            self.assertEqual(level['animation']['frames'], 15)
            self.assertIn('/door_', level['animation']['texture'])
        for i in ('129','130','132'):
            native = self.game['infernoBuildings'][int(i)-1]['levels']
            for level, entry in zip(native, self.art['infernoBuildings'][i]):
                # Type 132 has only a normal animated layer in the native game.
                original = level['infernoTowerLayers']
                visual = entry['infernoTowerLayers']
                self.assertEqual(set(visual), set(original))
                for state in visual:
                    self.assertEqual([x['frames'] for x in visual[state]['layers']],
                                     [x['frames'] for x in original[state]['layers']])
        for entry in surface['118']:
            self.assertEqual(set(entry['railgunLayers']), {'normal','damaged'})
        for p in (ART/'buildingbuttons').glob('*.jpg'):
            with Image.open(p) as image:
                self.assertEqual(image.size, (366,488))
                for xy in ((180,40),(180,446)):
                    self.assertGreater(min(image.convert("RGB").getpixel(xy)),135)
        for p in (ART/'buildingthumbs').glob('*.png'):
            with Image.open(p) as image:
                self.assertEqual(image.size, (320,320))


if __name__ == '__main__':
    unittest.main(verbosity=2)
