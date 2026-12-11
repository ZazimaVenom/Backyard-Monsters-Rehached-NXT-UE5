#!/usr/bin/env python3
"""Compile and run native Board unit methods with the portable component adapters.

Uses the installed catalogue and Rehatched sheets. The Unreal renderer, UHT,
UBT and multiplayer are outside the scope of this isolated material/UV check.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OfflineValidation'))
from check_champion_presentation import PRELUDE, CLASS, TESTS, BOARD, HEADER, ART, CATALOG, RUNTIME, ADAPTERS
from check_lab_presentation import member

CHECKS=r'''
#define REQUIRE(expr) do { if(!(expr)) { std::cerr<<"Failed "<<__LINE__<<" " #expr "\n"; return 1; } } while(false)
int main(int argc,char** argv)
{
    REQUIRE(argc==4);
    ABYMBoard b;
    Load(b,ReadFile(argv[1]),ReadFile(argv[2]));
    const auto units=ReadFile(argv[3]);
    REQUIRE(units && units->Values.Num()==58);
    b.BindRehatchedUnits(units);
    REQUIRE(b.Errors.IsEmpty());
    TextureObjects.Add(TEXT("monsters/flyingshadow.png"),{310,200});
    TextureObjects.Add(TEXT("monsters/zafreeti-shadow.png"),{384,256});
    for(const auto& pair:units->Values)AddTexture(pair.Value->AsObject());
    int cells=0;
    for(const auto& pair:units->Values)
    {
        const FString id(*pair.Key);
        const auto unit=pair.Value->AsObject();
        const int cols=int(Number(unit,TEXT("columns")));
        const int rows=int(Number(unit,TEXT("rows")));
        const double fw=Number(unit,TEXT("atlasFrameWidth")),fh=Number(unit,TEXT("atlasFrameHeight"));
        const double w=Number(unit,TEXT("textureWidth")),h=Number(unit,TEXT("textureHeight"));
        const auto closeUV=[](double a,double expected){return std::abs(a-expected)<1.e-7;};
        REQUIRE(fw*cols==w && fh*rows==h);
        const FString key=TEXT("m_")+id;
        const FVector2D position(12.,15.), east(1.,-1.);
        if(id.StartsWith(TEXT("G")))
        {
            const FString kind=id.Left(2);
            const int tier=FCString::Atoi((*id)+3);
            b.PutChampionSprite(key,kind,tier,position,east,TEXT("idle"),false,true);
        }
        else if(b.MonsterCatalog.Contains(id))
            b.PutMonsterSprite(key,id,position,east,TEXT("idle"),false,true);
        else
        {
            // Worker jobs and special artwork are also exercised below through
            // their own native entry point. Test every sheet cell independently.
            b.PutSprite(key,String(unit,TEXT("texture")),FVector::ZeroVector,
                        FVector2D(Number(unit,TEXT("frameWidth"))*5.,Number(unit,TEXT("frameHeight"))*5.),FLinearColor::White);
            b.SetAtlas(key,unit);
        }
        REQUIRE(b.Sprites.Contains(key));
        auto& v=b.Sprites.FindChecked(key);
        if(id.StartsWith(TEXT("G")) || b.MonsterCatalog.Contains(id))
        {
            // A larger quad never shifts the logical contact, even on a flyer.
            const auto base=b.GridToLocal(position,0.f);
            REQUIRE(std::abs(v.BasePosition.X-base.X)<.001);
            REQUIRE(std::abs(v.BasePosition.Y+v.LastPlaneSize.Y*.365-base.Y)<.001);
            if(Number(unit,TEXT("shadowWidth"))>0.)
            {
                REQUIRE(b.Sprites.Contains(TEXT("s_")+key));
                const auto& shadow=b.Sprites.FindChecked(TEXT("s_")+key);
                REQUIRE(shadow.LastPlaneSize.X==5.*Number(unit,TEXT("shadowWidth")));
                REQUIRE(shadow.LastPlaneSize.Y==5.*Number(unit,TEXT("shadowHeight")));
                REQUIRE(std::abs(shadow.BasePosition.X-v.BasePosition.X-v.ShadowOffset.X)<.001);
                REQUIRE(std::abs(shadow.BasePosition.Y-v.BasePosition.Y-v.ShadowOffset.Y)<.001);
            }
        }
        if(id==TEXT("C14"))
        {
            REQUIRE(b.Sprites.Contains(TEXT("s_")+key));
            REQUIRE(v.DisplayedState==TEXT("idle") && v.AnimationFrames.Num()==2);
        }
        if(id==TEXT("C200"))
        {
            v.RequestedState=TEXT("empty");b.UpdateSpriteFrame(v,false);
            REQUIRE(v.LastAtlasFrame/cols==9);
            v.RequestedState=TEXT("loaded");b.UpdateSpriteFrame(v,false);
            REQUIRE(v.LastAtlasFrame/cols==0);
        }
        REQUIRE(v.Atlas==unit && v.bAtlasReady && v.Columns==cols && v.Rows==rows && v.Frames==cols*rows);
        REQUIRE(v.Material->BoundTexture && v.Material->BoundTexture->GetSizeX()==w && v.Material->BoundTexture->GetSizeY()==h);
        REQUIRE(std::abs(v.LastPlaneSize.X-5.*Number(unit,TEXT("frameWidth")))<.001);
        REQUIRE(std::abs(v.LastPlaneSize.Y-5.*Number(unit,TEXT("frameHeight")))<.001);
        const auto scale=v.Material->Params.FindRef(TEXT("UVScale"));
        REQUIRE(closeUV(scale.R,(fw-1.)/w) && closeUV(scale.G,(fh-1.)/h));
        v.bMonster=true;v.bAmbient=true;
        for(int y=0;y<rows;++y)
        {
            // Pin the pose row only. The production method still resolves the
            // isometric heading, facing column and actual material UV writes.
            v.DisplayedState=v.RequestedState=TEXT("probe");
            v.AnimationFrames.Reset();v.AnimationFrames.Add(y);
            for(int x=0;x<cols;++x)
            {
                const double theta=6.283185307179586*x/cols;
                v.LogicalFacing=FVector2D(std::sin(theta)+.5*std::cos(theta),std::sin(theta)-.5*std::cos(theta));
                b.UpdateSpriteFrame(v,false);
                const auto uv=v.Material->Params.FindRef(TEXT("UVOffset"));
                REQUIRE(v.Facing==x && v.LastAtlasFrame==y*cols+x);
                REQUIRE(closeUV(uv.R,(x*fw+.5)/w) && closeUV(uv.G,(y*fh+.5)/h));
                REQUIRE(closeUV(uv.R+scale.R,((x+1)*fw-.5)/w) && closeUV(uv.G+scale.G,((y+1)*fh-.5)/h));
                ++cells;
            }
        }
        if(id.StartsWith(TEXT("G")) || b.MonsterCatalog.Contains(id))
        {
            b.AnimationClock=8.f;v.DeathStartedAt=8.f;
            b.UpdateSpriteFrame(v,false);
            REQUIRE(v.DisplayedState==TEXT("death") && v.AnimationFrames.Num()==4 && !v.bLoop);
            REQUIRE(v.LastAtlasFrame/cols==v.AnimationFrames[0]);
            b.AnimationClock=8.31f;b.UpdateSpriteFrame(v,false);
            REQUIRE(v.LastAtlasFrame/cols==v.AnimationFrames[3]);
        }
    }
    REQUIRE(cells==2082 && b.Errors.IsEmpty());
    b.bHasBattle=false;b.WorkerServerTime=10.;b.WorkerToolsExpiresAt=20.;
    b.Workers.Add(TEXT("probe"),FBYMWorkerVisual());
    auto& worker=b.Workers.FindChecked(TEXT("probe"));
    worker.State=TEXT("working");b.PresentWorkers();
    const auto& surface=b.Sprites.FindChecked(TEXT("w_probe"));
    REQUIRE(surface.LastPlaneSize.X==360. && surface.LastPlaneSize.Y==360.);
    REQUIRE(std::abs(surface.BasePosition.Y+360.*.365-b.GridToLocal(worker.Position,0.f).Y)<.001);
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).DisplayedState==TEXT("boostedWork"));
    b.BunkerClock=11.;b.PresentWorkers();
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).DisplayedState==TEXT("work"));
    worker.State=TEXT("walking");b.PresentWorkers();
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).DisplayedState==TEXT("walk"));
    b.bInfernoYard=true;b.WorkerToolsExpiresAt=100.;b.PresentWorkers();
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).Atlas==Object(units,TEXT("inferno_worker")));
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).DisplayedState==TEXT("walk"));
    worker.State=TEXT("repairing");b.PresentWorkers();
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).DisplayedState==TEXT("work"));
    REQUIRE(b.Sprites.FindChecked(TEXT("w_probe")).AnimationFrames.Num()==4);
    b.bHasBattle=true;b.PresentWorkers();
    REQUIRE(!b.Sprites.FindChecked(TEXT("w_probe")).Mesh->IsVisible());
    REQUIRE(b.Errors.IsEmpty());
    std::cout<<"PASS 58 Rehatched sheets, "<<cells<<" native Board UV samples, death timing, worker boosts, realm switch and battle visibility.\n";
    return 0;
}
'''

def run(cxx):
    source=BOARD.read_text()
    declarations='\n'.join(member(HEADER.read_text(),'struct '+name)+';' for name in (
        'FBYMSpriteVisual','FBYMChampionResidentVisual','FBYMChampionJourneyVisual',
        'FBYMChampionJuiceVisual','FBYMResidentVisual','FBYMJuicerActivityVisual',
        'FBYMRailgunBeamVisual','FBYMCombatEffect','FBYMWorkerVisual'))
    methods='\n'.join(member(source,sig) for sig in (
        '    int32 SpriteSortPriority(','    double Number(','    FString String(',
        '    TSharedPtr<FJsonObject> Object(','    bool Boolean(', 'FVector ABYMBoard::GridToLocal(',
        'void ABYMBoard::PutSprite(','void ABYMBoard::SetAtlas(','bool ABYMBoard::TryConfigureAtlas(',
        'void ABYMBoard::SetAnimation(','void ABYMBoard::UpdateSpriteFrame(',
        'void ABYMBoard::PutMonsterSprite(','void ABYMBoard::PutChampionSprite(',
        'void ABYMBoard::PresentWorkers(','void ABYMBoard::ReleaseSprite('))
    start=source.index('const auto BindUnit=')
    end=source.index('\n        }',start)
    bind='void ABYMBoard::BindRehatchedUnits(const FObject& UnitArt){\n'+source[start:end]+'\n}\n'
    actors=CLASS.replace('struct ABYMBoard:AActor {','''struct ABYMBoard:AActor {
        FObject WorkerSprite,InfernoWorkerSprite;
        TMap<FString,FBYMWorkerVisual>Workers;
        double WorkerToolsExpiresAt=0,WorkerServerTime=0,WorkerSnapshotClock=0;
        void PresentWorkers();void BindRehatchedUnits(const FObject&);''')
    with tempfile.TemporaryDirectory(prefix='bym-rehatched-units-') as folder:
        d=Path(folder)
        (d/'check.cpp').write_text(PRELUDE+declarations+actors+methods+bind+TESTS.split('FObject Champion(')[0]+CHECKS)
        subprocess.run([cxx,'-std=c++17','-O1','-Wshadow','-Werror','-DWITH_EDITOR=1',
                        '-I'+str(ADAPTERS),'-I'+str(RUNTIME/'Public'),str(d/'check.cpp'),
                        str(RUNTIME/'Private/BYMSpriteAtlas.cpp'),str(RUNTIME/'Private/BYMBuildingAnimation.cpp'),
                        str(RUNTIME/'Private/BYMWorkerMovement.cpp'),'-o',str(d/'check')],check=True)
        subprocess.run([str(d/'check'),str(ART),str(CATALOG),str(CATALOG.with_name('rehatched-unit-art.json'))],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default='g++')
    run(parser.parse_args().cxx)
