"""Offline checks for the Rehatched map layouts. Requires only Pillow and the project."""
import hashlib
import json
from pathlib import Path
import unittest

from PIL import Image

PLUGIN = Path(__file__).resolve().parents[2]/'Plugins/BackyardMMO'
ASSETS = PLUGIN/'SourceAssets'
DATA = PLUGIN/'Content/Data'


class MapChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.art = json.loads((DATA/'maproom-art.json').read_text(encoding='utf-8'))

    def test_uhd_coverage_and_budget(self):
        here=Path(__file__).resolve().parent
        original=json.loads((here/'logical-size.json').read_text(encoding='utf-8'))
        paths=json.loads((here/'image-sets.json').read_text(encoding='utf-8'))['map']
        self.assertEqual(len(set(paths)),202)
        size=0
        for name in paths:
            with self.subTest(name=name), Image.open(ASSETS/name) as im:
                w,h=original[name]
                im.load()
                self.assertGreaterEqual(im.width,2*w)
                self.assertGreaterEqual(im.height,2*h)
                self.assertEqual(im.width*h,im.height*w)
                self.assertLessEqual(max(im.size),8192)
                self.assertIsNotNone(im.getbbox())
                size+=im.width*im.height*4
        # Upper bound if all map textures are simultaneously resident in BGRA8.
        self.assertLess(size,500*1024**2)

    def test_landscape_registration_and_fine_detail(self):
        from PIL import ImageChops, ImageFilter, ImageStat
        masters=Path(__file__).resolve().parent/'ArtMasters'
        for slot,master in [('worldmap/background.jpg','planet.png'),('ui/inferno_maproom1.jpg','frontier.png')]:
            with self.subTest(name=slot), Image.open(ASSETS/slot) as im, Image.open(masters/master) as src:
                # Check the entire horizon, so accidental pan, crop or stretching
                # relative to the registered painting is caught before import.
                small=im.resize(src.size,Image.Resampling.LANCZOS)
                original=src.convert('RGB')
                delta=ImageChops.difference(small,original)
                if master=='planet.png':
                    # New grass and landmark silhouettes are deliberately distinct.
                    # Check the shared geography at low frequency and test the sun,
                    # river, waterfall and two opposing limbs at original resolution.
                    coarse=ImageChops.difference(small.filter(ImageFilter.GaussianBlur(6)),
                                                 original.filter(ImageFilter.GaussianBlur(6)))
                    self.assertLess(max(ImageStat.Stat(coarse).mean),4.)
                    for bounds in ((191,0,346,138),(825,860,1079,957),(1163,709,1412,923),
                                   (0,371,122,524),(1182,0,1565,63)):
                        self.assertLess(max(ImageStat.Stat(delta.crop(bounds)).mean),3.5)
                else:
                    self.assertLess(max(ImageStat.Stat(delta).mean),6.)
                # Check the open ground for new detail beyond an interpolated copy.
                x,y=im.width//2,im.height//2
                patch=(x-256,y-256,x+256,y+256)
                plain=src.convert('L').resize(im.size,Image.Resampling.LANCZOS).crop(patch)
                residual=ImageChops.subtract(im.crop(patch).convert('L'),plain,1,128)
                high=ImageChops.difference(residual,residual.filter(ImageFilter.GaussianBlur(3)))
                self.assertGreater(ImageStat.Stat(high).rms[0],1.2)

    def test_zoom_crop_registration(self):
        from PIL import ImageChops, ImageFilter, ImageStat
        bg=self.art['background']
        self.assertEqual(bg['detailPath'],'ui/map.v1.jpg')
        with Image.open(ASSETS/bg['detailPath']) as close, Image.open(ASSETS/bg['path']) as full:
            self.assertEqual(close.size,(4704,3009))
            self.assertEqual(close.mode,'RGB')
            bounds=(full.width*2/7,full.height*2/7,full.width*5/7,full.height*5/7)
            size=(2352,1504)
            crop=full.resize(size,Image.Resampling.LANCZOS,box=bounds)
            delta=ImageChops.difference(crop,close.resize(size,Image.Resampling.LANCZOS))
            self.assertLess(max(ImageStat.Stat(delta).mean),1.6)
            # Check multiple patches, including the feathering region. An
            # interpolated 0.5.2 surface would have almost no signal here.
            for x,y in ((0,0),(2032,1200),(3900,2100),(100,2100),(3800,80)):
                patch=close.crop((x,y,x+640,y+480)).convert('L')
                fine=ImageChops.difference(patch,patch.filter(ImageFilter.GaussianBlur(1.15)))
                self.assertGreater(ImageStat.Stat(fine).rms[0],2.3)
            from PIL.JpegImagePlugin import get_sampling
            self.assertEqual(get_sampling(close),0)
            self.assertEqual(get_sampling(full),0)

    def test_site_and_terrain_slots(self):
        art = self.art
        self.assertEqual(len(art['tiles']), 28)
        self.assertEqual(art['geometry']['hexWidth'], 104)
        self.assertEqual(art['geometry']['hexHeight'], 68)
        self.assertEqual(art['geometry']['rowStride'],50)
        slots = art['tiles']+list(art['icons'].values())+list(art['overlays'].values())
        slots += list(art['fortificationLights'].values())
        for item in slots:
            with self.subTest(asset=item['path']), Image.open(ASSETS/item['path']) as im:
                # Asset pixels can be denser than logical map units, uniformly.
                self.assertEqual(im.width*item['imageHeight'],im.height*item['imageWidth'])
                self.assertGreaterEqual(im.width,item['imageWidth'])
                self.assertIn('A',im.getbands())
                alpha = im.getchannel('A')
                self.assertIsNotNone(alpha.getbbox())
                self.assertEqual(alpha.getextrema()[0],0)
        with Image.open(ASSETS/art['background']['path']) as scene:
            self.assertEqual(scene.size,(7840,5015))
            self.assertEqual(scene.mode,'RGB')

    def test_site_tiers_and_tribes(self):
        def distinct(base, count):
            seen=set()
            for n in range(1,count+1):
                slot = base if n==1 else base[:-4]+f'_t{n}.png'
                with Image.open(ASSETS/slot) as im:
                    if n==1: size = im.size
                    self.assertEqual(im.size,size,slot)
                    self.assertIsNotNone(im.getchannel('A').getbbox(),slot)
                    seen.add(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
            self.assertEqual(len(seen), count, base)
        for k,entry in self.art['icons'].items():
            if k=='resourceCell' or k.startswith('fortification'):distinct(entry['path'],5)
            if k=='stronghold':distinct(entry['path'],3)
        for k,n in (('resource',5),('stronghold',3)):
            distinct(f'worldmap/hud/bookmark_thumbnail_{k}.png',n)
        family=['wild_monster_base_v2','wild_kozu','wild_abunakki','wild_dreadnaught',
                'wild_core_damaged','wild_core_destroyed']
        seen=set()
        for name in family:
            with Image.open(ASSETS/f'worldmap/icons/{name}.png') as im:
                self.assertEqual(im.size,(464,488))
                seen.add(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
        self.assertEqual(len(seen),len(family))

    def test_cavern_roles_and_region(self):
        family=['portrait_placeholder','defeated']+[f'rival_{i}' for i in range(5)]
        seen=set()
        for name in family:
            with Image.open(ASSETS/f'derived/inferno/map/{name}.png') as im:
                self.assertEqual(im.size,(400,400))
                seen.add(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
        self.assertEqual(len(seen),len(family))
        # Ensure we never ship a miniature from a different landscape.
        from PIL import ImageChops, ImageStat
        with Image.open(ASSETS/'ui/inferno_maproom1.jpg') as region, Image.open(ASSETS/'source_client/shapes/2773.png') as mini:
            self.assertEqual(mini.size,(536,404))
            delta=ImageChops.difference(region.convert('RGB').resize(mini.size),mini.convert('RGB'))
            self.assertLess(max(ImageStat.Stat(delta).mean),4.)

    def test_buff_and_damage_strip_uv_layout(self):
        self.assertEqual(set(self.art['strongholdEffects']),{'neutral','player','mixed','enemy'})
        sheets=list(self.art['strongholdEffects'].values())+[self.art['damageBar']]
        for sheet in sheets:
            path=sheet['path']
            with self.subTest(asset=path), Image.open(ASSETS/path) as im:
                vertical=sheet==self.art['damageBar']
                frames=17 if vertical else 40
                self.assertEqual(sheet['frames'],frames)
                cols,rows=(1,frames) if vertical else (frames,1)
                self.assertEqual((im.width%cols,im.height%rows),(0,0))
                w,h=im.width//cols,im.height//rows
                self.assertEqual(w*sheet['frameHeight'],h*sheet['frameWidth'])
                hashes=set()
                for n in range(frames):
                    x=n%cols*w
                    y=n//cols*h
                    cell=im.crop((x,y,x+w,y+h))
                    self.assertIsNotNone(cell.getbbox())
                    hashes.add(hashlib.sha256(cell.tobytes()).digest())
                self.assertEqual(len(hashes),frames)

    def test_cavern_registration(self):
        with Image.open(ASSETS/'ui/inferno_maproom1.jpg') as cave:
            self.assertEqual(cave.size,(4800,3600))
        with Image.open(ASSETS/'source_client/images/2777_pushpins_pushpins.png') as sheet:
            self.assertEqual(sheet.size,(420,400))
            for y,color in enumerate(['green','yellow','orange','red']):
                for x in range(5):
                    with Image.open(ASSETS/f'derived/inferno/map/pin_{color}_{x}.png') as pin:
                        self.assertEqual(pin.size,(84,100))
                        ref=sheet.crop((x*84,y*100,x*84+84,y*100+100))
                        self.assertEqual(pin.convert('RGBA').tobytes(),ref.convert('RGBA').tobytes())


if __name__=='__main__':
    unittest.main(verbosity=2)
