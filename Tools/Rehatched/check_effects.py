"""Check native FX grids, all their live cells, idle extractions and damage poses."""
import json
import unittest
from pathlib import Path
from PIL import Image

PLUGIN=Path(__file__).resolve().parents[2]/'Plugins'/'BackyardMMO'
ROOT=PLUGIN/'SourceAssets'


def data(book):
    return json.loads((PLUGIN/'Content'/'Data'/(book+'.json')).read_text(encoding='utf-8'))


def referenced_effects():
    catalog=data('catalog')
    inferno=data('inferno-monster-art')
    chaos=data('chaos-art')
    rail=data('railgun-art')['combatPresentation']
    artwork=[*catalog['effects'].values(),*chaos['effects'].values(),
             *chaos['vacuumLoot']['resources'].values(),*data('catapult-art')['effects'].values(),
             *inferno['spurtzBurn']['variants'],inferno['digParticles'],inferno['balthazarShadow'],
             rail['railgunOrb'],rail['railgunTrail'],data('traps-art')['scorch'],
             data('champions-art')['effects']['fomorProjectile']]
    return artwork


class EffectsChecks(unittest.TestCase):
    def test_physical_rasters(self):
        paths=set(json.loads(Path(__file__).with_name('image-sets.json').read_text(encoding='utf-8'))['effects'])
        logical=json.loads(Path(__file__).with_name('logical-size.json').read_text(encoding='utf-8'))
        entries={v['source']:v for v in data('asset-manifest')['assets'] if v.get('artSet')=='effects'}
        self.assertEqual(len(paths),49)
        self.assertEqual(paths,set(entries))
        for source,entry in entries.items():
            with self.subTest(source=source),Image.open(ROOT/source) as im:
                self.assertEqual(im.mode,'RGBA')
                self.assertLessEqual(max(im.size),8192)
                self.assertIsNotNone(im.getchannel('A').getbbox())
                for axis,length,original in zip(('Width','Height'),im.size,logical[source]):
                    self.assertGreater(length,original)
                    if 'logical'+axis in entry:
                        self.assertEqual(original,entry['logical'+axis])
                        self.assertEqual(length,entry[axis.lower()])
                if source=='derived/effects/source_line.png':
                    self.assertEqual(im.getextrema(),((255,255),)*4)

    def test_referenced_cells(self):
        for sprite in referenced_effects():
            source=sprite['texture']
            with self.subTest(source=source),Image.open(ROOT/source) as im:
                self.assertEqual(im.mode,'RGBA')
                nx,ny=sprite.get('columns',1),sprite.get('rows',1)
                w,h=[int(sprite.get('frame'+k,sprite.get('pixel'+k,0))) for k in ('Width','Height')]
                self.assertGreater(im.width,w*nx)
                self.assertGreater(im.height,h*ny)
                self.assertEqual((im.width%nx,im.height%ny),(0,0))
                w,h=im.width//nx,im.height//ny
                a=im.getchannel('A')
                for y in range(ny):
                    for x in range(nx):
                        box=(x*w,y*h,(x+1)*w,(y+1)*h)
                        self.assertIsNotNone(a.crop(box).getbbox(),(source,x,y))

    def test_chaos_poses(self):
        # These sequence lengths are also used by BYMBoardChaosPresentation.inl.
        expected={'jars':23,'decoyWave':45,'decoyFuse':21,'decoyExplosion':33,'vacuumEnd':15,'vacuumPipe':15}
        for key,spec in data('chaos-art')['effects'].items():
            with self.subTest(key=key), Image.open(ROOT/spec['texture']) as im:
                self.assertEqual(spec['frames'],expected[key])
                w,h=im.width//spec['columns'],im.height//spec['rows']
                frames=[im.crop((x*w,0,(x+1)*w,h)).tobytes() for x in range(expected[key])]
                self.assertGreater(len(set(frames)),len(frames)//2)
                if key=='jars':
                    self.assertEqual(len(set(frames[:3])),3)
                    self.assertLess(im.getpixel((w//2,h//2))[3],120,'Glass obscures the trapped building')

    def test_idle_and_burn_strips(self):
        sprites=data('catalog')['sprites']
        for key in ('shadow','bigshadow','rocket','vacuum_pipe','vacuum_end','flame','venom'):
            sprite=sprites[key]
            with self.subTest(key=key),Image.open(ROOT/sprite['texture']) as sheet,Image.open(ROOT/sprite['idleTexture']) as idle:
                self.assertEqual(idle.size,(sheet.width//sprite['columns'],sheet.height//sprite['rows']))
                self.assertEqual(idle.tobytes(),sheet.crop((0,0,*idle.size)).tobytes())
        with Image.open(ROOT/'source_client/images/1816_bmd_burns_bmd_burns.png') as sheet:
            w,h=sheet.width//4,sheet.height
            self.assertEqual((w*4,h),sheet.size)
            for index,element in enumerate(data('inferno-monster-art')['spurtzBurn']['variants']):
                with Image.open(ROOT/element['texture']) as idle:
                    self.assertEqual(idle.tobytes(),sheet.crop((w*index,0,w*(index+1),h)).tobytes())
            self.assertIsNone(sheet.getchannel('A').crop((w*3,0,w*4,h)).getbbox())


if __name__=='__main__':
    unittest.main()
