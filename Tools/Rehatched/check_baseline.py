"""Compare the installed remaster with a user-supplied v0.4.3 Full Source ZIP.

For the original import pipeline, run python -m unittest discover -s Tools on
the *original* 0.4.3 tree. It specifically checks SWF byte identity and legacy
30-column atlas packing. The remaster uses the separate release checks.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse,json,hashlib,re
root=Path(__file__).resolve().parents[2]
plugin=root/'Plugins/BackyardMMO'
def sha(s):return hashlib.sha256(s).hexdigest()
def verify(path):
    manifest=json.loads((plugin/'Content/Data/asset-manifest.json').read_text(encoding='utf8'))
    art={r['source']:r for r in manifest['assets'] if r['runtime'] and r['source'].endswith(('.png','.jpg','.jpeg'))}
    access_changes=json.loads(Path(__file__).with_name('map-access-changes.json').read_text(encoding='utf8'))
    verified=set()
    counts={'map_access_production_changes':0,'map_access_test_changes':0,'map_access_data_changes':0,'audio':0,'waves':0,'gameplay_and_network_source':0,'game_rules_and_world':0,'unchanged_gameplay_tests':0,'replaced_images':0,'new_images':0}
    with ZipFile(path) as z:
        projects=[p for p in z.namelist() if p.endswith('BackyardMonstersNXT.uproject')]
        assert len(projects)==1
        prefix=projects[0][:-len('BackyardMonstersNXT.uproject')]
        base=prefix+'Plugins/BackyardMMO/'
        old={p[len(base):]:p for p in z.namelist() if p.startswith(base)}
        assert '0.4.3' in json.loads(z.read(old['BackyardMMO.uplugin']))['VersionName']
        for p,v in old.items():
            f=plugin/p
            if p.startswith('SourceAssets/sounds/') or p.lower().endswith(('.wav','.mp3','.ogg','.flac')):
                tag='audio'
                if p.endswith('.wav'):counts['waves']+=1
            elif p.startswith('Source/BackyardMMO/Private/Tests/'):tag='unchanged_gameplay_tests'
            elif p.startswith('Source/BackyardMMO/') and re.search(r'/(?:BYMSimulation|BYMNetwork|BYMBot|BYMServer|BYMPassword|BYMCombat|BYMEconomy|BYMAccount|BYMExperience|BYMMapRoomRules|BYMWorkerMovement|BYMYardResidents|BYMBuildingLifecycle|BYMBunkerRules|BYMInfernoMonsterRules|BYMHostAdmin|BYMCameraPawn)',p):tag='gameplay_and_network_source'
            elif p.startswith('Content/Data/') and (p.endswith('-rules.json') or Path(p).name in ('catalog.json','experience.json','maproom-world.json','english.json')):tag='game_rules_and_world'
            else:continue
            original=z.read(v)
            if p in access_changes:
                assert [sha(original),sha(f.read_bytes())]==access_changes[p],p
                verified.add(p)
                tag='map_access_test_changes' if '/Tests/' in p else 'map_access_production_changes'
            elif p in ('Content/Data/catalog.json','Content/Data/maproom-rules.json'):
                expected=json.loads(original)
                if p.endswith('catalog.json'):
                    room=expected['buildings'][10]
                    assert room['id']==11 and len(room['levels'])==3
                    for upgrade in room['levels'][1:]:
                        assert upgrade['requirements']==[[14,1,6]]
                        upgrade['requirements']=[[14,1,2]]
                else:
                    access=expected['access']
                    assert access['minimumTownHallLevel']==6 and access['sourceUIRequiresMR2First']
                    access.update(minimumTownHallLevel=2,minimumMapRoomLevel=1,sourceUIRequiresMR2First=False)
                assert json.loads(f.read_bytes())==expected,p
                tag='map_access_data_changes'
            else:assert f.read_bytes()==original,p
            counts[tag]+=1
        assert verified==set(access_changes)
        assert counts['map_access_data_changes']==2
        for src,entry in art.items():
            p='SourceAssets/'+src
            assert sha((plugin/p).read_bytes())==entry['sha256'],p
            if p in old:
                assert sha(z.read(old[p]))!=entry['sha256'],src
                counts['replaced_images']+=1
            else:counts['new_images']+=1
        # Identity, simulation defaults and save routes stay unchanged.
        ini='Config/DefaultGame.ini'; section='[/Script/BackyardMMO.BYMSettings]'
        assert z.read(prefix+ini).decode().split(section)[1]==(root/ini).read_bytes().decode().split(section)[1]
        # The only engine differences allowed are the native-resolution display overrides.
        before=z.read(prefix+'Config/DefaultEngine.ini').decode().replace('\r\n','\n').strip()
        after=(root/'Config/DefaultEngine.ini').read_text().split('; Render the board')[0].strip()
        assert before.replace('r.AntiAliasingMethod=1','r.AntiAliasingMethod=0')==after
        assert 'bAllowHighDPIInGameMode=True' in (root/ini).read_text()
        assert counts['audio']==202 and counts['waves']==101
        assert len([r for r in manifest['assets']if r['source'].endswith('.wav') and r['runtime']])==101
        assert {p.relative_to(plugin).as_posix()for p in (plugin/'SourceAssets/sounds').rglob('*')if p.is_file()}=={p for p in old if p.startswith('SourceAssets/sounds/')}
        print(json.dumps(counts,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip',type=Path)
    verify(parser.parse_args().zip)
