"""Validate installed unit art with Pillow. No Unreal install or BYMR masters needed."""
import json
import math
import unittest
from pathlib import Path

from PIL import Image, ImageOps

PLUGIN = Path(__file__).resolve().parents[2] / 'Plugins' / 'BackyardMMO'
DATA = PLUGIN / 'Content' / 'Data'
ART = PLUGIN / 'SourceAssets'


def read(name):
    return json.loads((DATA/name).read_text(encoding='utf8'))


class UnitArtChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = read('rehatched-unit-art.json')
        cls.catalog = read('catalog.json')
        cls.champs = read('champions-art.json')['champions']

    def test_client_bindings(self):
        # Mirror the Board's local sheet join, including indexed champion levels.
        expected = {m['id']:m for m in self.catalog['monsters']}
        for group in self.champs:
            for index, entry in enumerate(group['levels'], 1):
                self.assertEqual(entry['level'], index)
                expected[group['id']+'_'+str(index)]=entry
        for key in ('worker','inferno_worker','C12Gold'):
            expected[key] = self.catalog['sprites'][key]
        self.assertEqual(set(expected), set(self.sheets))
        for key, entry in expected.items():
            with self.subTest(unit=key):
                sheet=self.sheets[key]
                logical=entry.get('sprite',entry)
                self.assertEqual(entry['texture'],sheet['texture'])
                for axis in ('Width','Height'):
                    self.assertEqual(logical['frame'+axis],sheet['sourceFrame'+axis])
                    self.assertGreaterEqual(sheet['frame'+axis],logical['frame'+axis])
                    self.assertGreaterEqual(sheet['atlasFrame'+axis],224)
                self.assertEqual(sheet['pivotX'],sheet['frameWidth']*.5)
                self.assertAlmostEqual(sheet['pivotY'],sheet['frameHeight']*.865)
                for field in ('menuTexture','mediumTexture','portraitTexture','stockTexture',
                              'nextEvolutionTexture','evolutionTexture'):
                    if entry.get(field):
                        self.assertTrue((ART/entry[field]).is_file(),entry[field])

    def test_every_physical_cell(self):
        for key, sheet in self.sheets.items():
            with self.subTest(unit=key),Image.open(ART/sheet['texture']) as im:
                fw,fh = sheet['atlasFrameWidth'],sheet['atlasFrameHeight']
                nx,ny = sheet['columns'],sheet['rows']
                self.assertEqual(im.size,(sheet['textureWidth'],sheet['textureHeight']))
                self.assertEqual(im.size,(fw*nx,fh*ny))
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(sheet['directions'],nx)
                self.assertEqual(sheet['frames'],nx*ny)
                for y in range(ny):
                    for x in range(nx):
                        a=im.crop((x*fw,y*fh,(x+1)*fw,(y+1)*fh)).getchannel('A')
                        lo,hi=a.getextrema()
                        self.assertEqual(lo,0,(key,x,y))
                        self.assertGreater(hi,50,(key,x,y))

    def test_overview_silhouettes(self):
        # Measure opaque body pixels, excluding the soft shadow and padding.
        # Check every heading, the walking cycle and both helmets. DIP/UI scale
        # is deliberately absent from this orthographic world projection.
        for name,low,high in [('C1',50,61),('worker',55,68)]:
            sheet=self.sheets[name]
            fw,fh=sheet['atlasFrameWidth'],sheet['atlasFrameHeight']
            poses=('idle','walk','boosted','boostedWalk') if name=='worker' else ('idle','walk')
            with Image.open(ART/sheet['texture']) as im:
                for pose in poses:
                    for j in sheet['animations'][pose]['rows']:
                        for i in range(sheet['columns']):
                            cell=im.crop((i*fw,j*fh,(i+1)*fw,(j+1)*fh))
                            body=cell.getchannel('A').point(lambda v:255 if v>=128 else 0)
                            l,t,r,b=body.getbbox()
                            self.assertGreaterEqual(min(l,t,fw-r,fh-b),2)
                            self.assertLess(abs(b/fh-.91),.025)
                            span=max((r-l)*sheet['frameWidth']/fw,(b-t)*sheet['frameHeight']/fh)
                            actual=span*5*2048/10500
                            self.assertGreaterEqual(actual,low,(name,pose,i,j,actual))
                            self.assertLessEqual(actual,high,(name,pose,i,j,actual))
                            self.assertGreaterEqual(span*5*3840/10500,93)
                            self.assertLessEqual(span*5*3840/10500,128)
                            self.assertGreaterEqual(fw,sheet['frameWidth']*5*3840/6200)
                            self.assertGreaterEqual(fh,sheet['frameHeight']*5*3840/6200)

    def test_size_budget_and_inventory(self):
        paths=json.loads((Path(__file__).parent/'image-sets.json').read_text(encoding='utf8'))['units']
        self.assertEqual(len(set(paths)),492)
        self.assertFalse({s['texture'] for s in self.sheets.values()}-set(paths))
        pixels=0
        for path in paths:
            with Image.open(ART/path) as im:
                self.assertLessEqual(max(im.size),8192,path)
                self.assertGreaterEqual(min(im.size),224,path)
                pixels+=im.width*im.height
        self.assertLessEqual(pixels*4,1024**3)

    def test_special_characters_and_cargo(self):
        for key,name,rows in [('C200','looter',10),('inferno_worker','inferno-worker',9)]:
            sheet=self.sheets[key]
            self.assertEqual(sheet['master'],name)
            self.assertEqual(sheet['rows'],rows)
            self.assertTrue((Path(__file__).parent/'ArtMasters'/(name+'.png')).is_file())
            w,h=sheet['atlasFrameWidth'],sheet['atlasFrameHeight']
            with Image.open(ART/sheet['texture']) as im:
                poses=[]
                for j in range(rows):
                    right=im.crop((0,j*h,w,(j+1)*h))
                    left=im.crop((w,j*h,2*w,(j+1)*h))
                    self.assertEqual(ImageOps.mirror(right).tobytes(),left.tobytes())
                    poses.append(right.tobytes())
                self.assertEqual(len(set(poses)),rows)
        courier=self.sheets['C200']
        poses=courier['animations']
        self.assertEqual(poses['empty']['rows'],[9])
        self.assertEqual(poses['loaded']['rows'],[0])
        self.assertEqual(poses['death']['rows'],[5,6,7,8])

    def test_airborne_and_cloak_registration(self):
        for key in ('C14','C15','C16','IC5'):
            self.assertEqual(self.sheets[key]['animations']['idle']['rows'],[0,1])
            self.assertGreater(self.sheets[key]['shadowWidth'],.6*self.sheets[key]['frameWidth'])
        for key in ('C15','C16'):
            sheet=self.sheets[key]
            original=self.catalog['sprites'][key]
            self.assertAlmostEqual(sheet['frameHeight']*.5-sheet['pivotY']+sheet['flightBiasY'],
                                   original['frameHeight']*.5-original['pivotY'])
        for level in range(3,7):
            sheet=self.sheets['G3_'+str(level)]
            self.assertAlmostEqual(sheet['frameHeight']*.5-sheet['pivotY']+sheet['flightPivotY'],
                                   sheet['sourceFrameHeight']*.5)
        sheet=self.sheets['C9']
        h=sheet['atlasFrameHeight']
        with Image.open(ART/sheet['texture']) as im:
            idle=im.crop((0,0,im.width,h))
            cloak=im.crop((0,7*h,im.width,8*h))
            self.assertEqual(idle.convert('RGB').tobytes(),cloak.convert('RGB').tobytes())
            self.assertEqual(idle.getchannel('A').point(lambda a:round(a*.34)).tobytes(),
                             cloak.getchannel('A').tobytes())

    def test_pose_timing_and_screen_heading(self):
        for key,sheet in self.sheets.items():
            with self.subTest(unit=key):
                count=sheet['directions']
                # Use the same quantization the native board uses, including the
                # octant offset around east and the left/right champion split.
                for i in range(count):
                    angle=(360*i/count+sheet['sourceFacingOffsetDegrees'])%360
                    self.assertEqual(math.floor(angle/360*count),i)
                poses=sheet['animations']
                required={'idle','walk','work'} if 'worker' in key else {'idle','walk','attack','death'}
                if key=='worker':
                    required.update(('boosted','boostedWalk','boostedWork'))
                if key=='C9':
                    required.add('invisible')
                self.assertTrue(required<=set(poses))
                for state,animation in poses.items():
                    self.assertTrue(animation['rows'],state)
                    for row in animation['rows']:
                        self.assertIn(row,range(sheet['rows']))
                    self.assertGreaterEqual(animation['fps'],0)
                    self.assertLessEqual(animation['fps'],72)
                    if len(animation['rows'])>1:
                        self.assertGreater(animation['fps'],0)
                if 'death' in poses:
                    death=poses['death']
                    self.assertFalse(death['loop'])
                    if 'worker' not in key:
                        self.assertEqual(len(death['rows']),4)
                        self.assertLess((len(death['rows'])-1)/death['fps'],.35)

if __name__=='__main__':
    unittest.main(verbosity=2)
