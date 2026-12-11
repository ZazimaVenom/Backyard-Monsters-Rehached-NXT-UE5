#!/usr/bin/env python3
"""Run the production building-art join and placement methods against portable mesh
and material adapters. Checks the actual project catalog and manifest, not UE rendering.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'OfflineValidation'))
from check_railgun_presentation import (PRELUDE, CLASS, TESTS, CATALOG, BOARD,
                                          RUNTIME, ADAPTERS, HEADER, member)

CHECKS = r'''
int main(int argc,char** argv)
{
    int type=0,level=0,hp=0,count=0,states=0,cards=0,extra=0;
#define REQUIRE(expr) do { if(!(expr)) { std::cerr<<"Failed "<<__LINE__<<" " #expr " type "<<type<<" level "<<level<<" hp "<<hp<<"\n"; return 1; } } while(false)
    REQUIRE(argc==4);
    const auto catalog=ReadFile(argv[1]);
    const auto manifest=ReadFile(argv[2]);
    const auto source=ReadFile(argv[1]);
    REQUIRE(catalog && manifest);
    REQUIRE(BYMRehatchedBuildings::Attach(FString(argv[3]),catalog,true));
    REQUIRE(BYMRehatchedBuildings::Attach(FString(argv[3]),catalog,false));
    const TArray<TSharedPtr<FJsonValue>>* assets=nullptr;
    REQUIRE(manifest->TryGetArrayField(TEXT("assets"),assets));
    for(const auto& row:*assets)
    {
        const auto asset=row->AsObject();
        const FString path=String(asset,TEXT("source"));
        if((path.StartsWith(TEXT("rehatched/")) || path.StartsWith(TEXT("buildingbuttons/"))) && Boolean(asset,TEXT("runtime")))
            TextureObjects.Add(path,{int(Number(asset,TEXT("width"))),int(Number(asset,TEXT("height")))});
    }
    REQUIRE(TextureObjects.Num()>400);
    for(const TCHAR* realm:{TEXT("buildings"),TEXT("infernoBuildings")})
    {
        ABYMBoard board;
        board.bInfernoYard=FString(realm)==TEXT("infernoBuildings");
        board.LastYard=MakeShared<FJsonObject>();
        const TArray<TSharedPtr<FJsonValue>>* defs=nullptr;
        REQUIRE(catalog->TryGetArrayField(realm,defs));
        const TArray<TSharedPtr<FJsonValue>>* originals=nullptr;
        REQUIRE(source->TryGetArrayField(realm,originals));
        int index=0;
        for(const auto& d:*defs)
        {
            const auto def=d->AsObject();
            const auto baseline=(*originals)[index++]->AsObject();
            type=int(Number(def,TEXT("id")));
            if(type>=122 && type<=126)continue;
            board.BuildingCatalog.Add(type,def);
            const TArray<TSharedPtr<FJsonValue>>* levels=nullptr;
            REQUIRE(def->TryGetArrayField(TEXT("levels"),levels));
            for(level=1;level<=levels->Num();++level)
            {
                ++count;
                const auto native=(*levels)[level-1]->AsObject();
                const auto skin=Object(native,TEXT("rehatched"));
                REQUIRE(skin);
                const auto composite=String(Object(skin,TEXT("composite")),TEXT("texture"));
                REQUIRE(composite==String(native,TEXT("compositeTexture")));
                if(level==1)
                {
                    const FString menu=String(baseline,TEXT("menuTexture"));
                    const FString local=String(skin,TEXT("menuTexture"));
                    const FString selected=String(def,TEXT("menuTexture"));
                    REQUIRE(menu.IsEmpty()!=local.IsEmpty());
                    REQUIRE(selected==(menu.IsEmpty()?local:menu));
                    REQUIRE(selected.StartsWith(TEXT("buildingbuttons/")) && TextureObjects.Contains(selected));
                    if(menu.IsEmpty())++extra;
                    ++cards;
                    const FString thumb=String(baseline,TEXT("thumbnailTexture"));
                    REQUIRE(String(def,TEXT("thumbnailTexture"))==(thumb.IsEmpty()?composite:thumb));
                }
                auto building=MakeShared<FJsonObject>();
                building->SetNumberField(TEXT("type"),type);
                building->SetNumberField(TEXT("level"),level);
                building->SetNumberField(TEXT("maxHp"),100);
                building->SetBoolField(TEXT("working"),true);
                for(int state:{101,100,50,49,25,24,1,0,24,25,49,50,100,24,124})
                {
                    ++states;
                    const bool preview=state>100;
                    hp=state==101?100:(preview?state-100:state);
                    building->SetNumberField(TEXT("hp"),hp);
                    const FString id=preview?TEXT("placement_preview"):TEXT("b_probe");
                    board.PutBuildingSprite(id,building,FLinearColor::White,preview);
                    REQUIRE(board.Sprites.Contains(id) && board.Errors.IsEmpty());
                    const auto& main=board.Sprites.FindChecked(id);
                    if(preview)REQUIRE(main.TexturePath==composite);
                    if(!hp)REQUIRE(main.TexturePath==String(Object(skin,TEXT("destroyedComposite")),TEXT("texture")));
                    for(int slot=0;slot<2;++slot)
                    {
                        const auto info=Object(skin,slot?TEXT("criticalBreach"):TEXT("breach"));
                        const FString key=(slot?TEXT("breach2_"):TEXT("breach1_"))+id;
                        const bool active=hp>0 && hp<(slot?25:50) && info.IsValid();
                        REQUIRE(board.Sprites.Contains(key)==active);
                        if(!active)continue;
                        const auto& entry=board.Sprites.FindChecked(key);
                        REQUIRE(entry.TexturePath==String(info,TEXT("texture")));
                        REQUIRE(entry.LastSortPriority>main.LastSortPriority && !entry.Atlas);
                        const auto anchor=board.GridToLocal(FVector2D(0.,0.),0.);
                        const double units=board.CellUnits/20.;
                        REQUIRE(std::abs(entry.BasePosition.X-anchor.X-(Number(info,TEXT("pixelWidth"))*.5-Number(info,TEXT("pivotX")))*units)<.001);
                        REQUIRE(std::abs(entry.BasePosition.Y-anchor.Y-(Number(info,TEXT("pixelHeight"))*.5-Number(info,TEXT("pivotY")))*units)<.001);
                    }
                    for(const auto& item:board.Sprites)
                    {
                        const auto& sprite=item.Value;
                        REQUIRE(sprite.TexturePath.StartsWith(TEXT("rehatched/")));
                        REQUIRE(sprite.Material && sprite.Material->BoundTexture);
                        REQUIRE(sprite.Mesh && sprite.Mesh->Visible && sprite.Mesh->Size.X>0 && sprite.Mesh->Size.Y>0);
                        REQUIRE(!sprite.Atlas || sprite.bAtlasReady);
                    }
                    if(preview)
                    {
                        board.ReleaseSprite(id);
                        REQUIRE(!board.Sprites.Contains(TEXT("breach1_placement_preview")));
                        REQUIRE(!board.Sprites.Contains(TEXT("breach2_placement_preview")));
                    }
                }
                board.ReleaseSprite(TEXT("b_probe"));
                REQUIRE(board.Sprites.IsEmpty());
            }
        }
    }
    REQUIRE(count==592 && cards==254 && extra==10);
    std::cout<<"PASS: "<<cards<<" dedicated build cards, including "<<extra<<" local overrides.\n";
    std::cout<<"PASS: "<<count<<" native building levels, "<<states<<" placement and health states, including all subsidiary layers and cleanup.\n";
}
'''

def run(cxx):
    board = BOARD.read_text()
    prelude = PRELUDE.replace('static const FVector ZeroVector;',
                             'bool ContainsNaN()const{return !std::isfinite(X+Y+Z);}static const FVector ZeroVector;')
    classes = CLASS.replace('{} // Separately checked Inferno layers.',
                            ';\n void PutChaosSprite(const FString&,const FObject&,const FVector&,int32,const FLinearColor&,TSet<FString>&,bool=false);')
    classes = classes.replace('{} // Separately checked actual Lab methods.', ';')
    declarations='\n'.join(member(HEADER.read_text(),'struct '+name)+';'
                           for name in ('FBYMSpriteVisual','FBYMRailgunBeamVisual'))
    signatures=['    int32 SpriteSortPriority(','void ABYMBoard::PutSprite(','    double Number(',
                '    FString String(','    TSharedPtr<FJsonObject> Object(','    bool Boolean(',
                'FVector ABYMBoard::GridToLocal(','void ABYMBoard::PutBuildingSprite(',
                'void ABYMBoard::PutLabBuildingLayers(','void ABYMBoard::PutRailgunBuildingLayer(',
                'void ABYMBoard::PutRailgunSprite(','void ABYMBoard::ReleaseSprite(',
                'void ABYMBoard::SetAtlas(','bool ABYMBoard::TryConfigureAtlas(',
                'void ABYMBoard::SetAnimation(','void ABYMBoard::UpdateSpriteFrame(']
    helpers = '\n'.join(member(board,sig) for sig in signatures)
    for suffix, method in [('Chaos','PutChaosSprite'),('Inferno','PutInfernoTowerLayers')]:
        helpers += '\n'+member((BOARD.parent/f'BYMBoard{suffix}Presentation.inl').read_text(),
                               f'void ABYMBoard::{method}(')
    source = (prelude+'\n#include "BYMRehatchedBuildings.h"\n'+declarations+classes+helpers+
              TESTS.split('void AddTexture(')[0]+CHECKS)
    with tempfile.TemporaryDirectory(prefix='bym-buildings-') as temp:
        cpp=Path(temp)/'main.cpp'
        cpp.write_text(source)
        exe=Path(temp)/'test'
        subprocess.run([cxx,'-std=c++17','-O0','-Werror','-Wshadow','-DWITH_EDITOR=1',
                        '-I'+str(ADAPTERS),'-I'+str(RUNTIME/'Public'),'-I'+str(RUNTIME/'Private'),str(cpp),
                        str(BOARD.parent/'BYMSpriteAtlas.cpp'),str(BOARD.parent/'BYMBuildingAnimation.cpp'),
                        '-o',str(exe)],check=True)
        subprocess.run([str(exe),str(CATALOG),str(CATALOG.with_name('asset-manifest.json')),
                        str(CATALOG.parent.parent)],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default='g++')
    run(parser.parse_args().cxx)
