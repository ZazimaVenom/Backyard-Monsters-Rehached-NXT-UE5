"""Test mounted damage artwork and ground registration in both realms."""
import json
import unittest
from PIL import Image
from damage import ASSETS, TABLE, GAME, REALMS, KINDS, coverage, material


class DamageChecks(unittest.TestCase):
    def test_decal_coverage_and_ruins(self):
        data=json.loads(TABLE.read_text(encoding='utf8'))
        game=json.loads(GAME.read_text(encoding='utf8'))
        active=set()
        for key,realm in REALMS.items():
            for definition in game[key]:
                i=definition['id']
                for level,row in enumerate(data[key].get(str(i),[]),1):
                    base=row['composite']
                    ruin=row['destroyedComposite']
                    with self.subTest(realm=realm,id=i,level=level):
                        self.assertAlmostEqual(ruin['pivotX'],ruin['pixelWidth']*.5,places=3)
                        self.assertAlmostEqual(ruin['pixelHeight']*.5-ruin['pivotY'],row['groundY'],places=3)
                        with Image.open(ASSETS/ruin['texture']) as im:
                            self.assertAlmostEqual(im.width/im.height,
                                ruin['pixelWidth']/ruin['pixelHeight'],places=3)
                        is_prop=(definition['type'] in ('decoration','trap','mushroom','taunt') or i==27)
                        if is_prop:
                            self.assertTrue(ruin['texture'].startswith('rehatched/yard/art/rubble_'))
                            continue
                        chosen=material(i,definition['type'],realm,level)
                        family=f'{realm}_{chosen}.png'
                        if i!=18:
                            self.assertEqual(ruin['texture'],'rehatched/ruins/'+family)
                            active.add(ruin['texture'])
                        self.assertEqual(row['breach']['texture'],'rehatched/breaches/'+family)
                        layers=[]
                        for slot in ('breach','criticalBreach'):
                            if slot not in row:continue
                            detail=row[slot]
                            path=detail['texture']
                            active.add(path)
                            self.assertTrue(path.startswith('rehatched/breaches/'+realm+'_'))
                            w,h=base['pixelWidth'],base['pixelHeight']
                            size=detail['pixelWidth']
                            self.assertEqual(size,detail['pixelHeight'])
                            x=size*.5-detail['pivotX']+base['pivotX']
                            y=size*.5-detail['pivotY']+base['pivotY']
                            for face in [base,*row.get('championCageComposites',{}).values()]:
                                self.assertGreaterEqual(coverage(face['texture'],x/w,y/h,.4*size/w,.4*size/h),.68)
                            if layers:
                                px,py,r=layers[0]
                                self.assertGreater((x-px)**2+(y-py)**2,(.54*(size+r))**2)
                            layers.append((x,y,size))
        expected={f'rehatched/{folder}/{r}_{k}.png'
                  for folder in ('breaches','ruins') for r in REALMS.values() for k in KINDS}
        self.assertEqual(active,expected)
        self.assertEqual(len({(ASSETS/p).read_bytes() for p in active}),len(active))


if __name__=='__main__':unittest.main(verbosity=2)
