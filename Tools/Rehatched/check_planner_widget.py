#!/usr/bin/env python3
"""Compile the native planner with the project's offline Slate adapter.

Tests the current-tier sprite, exact aspect, fallback glyph, pointer routing,
drag cancellation, range overlay and zoom. The adapter does not model the GPU.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OfflineValidation'))
from check_planet_widget import make_headers, PLUGIN, RUNTIME

BODY=r'''
#include "SBYMYardPlanner.cpp"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonReader.h"
#include <filesystem>
#include <map>
int main() {
    FString input; TSharedPtr<FJsonObject> data;
    check(FFileHelper::LoadFileToString(input,"planner.json"));
    check(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(input), data));
    auto yard=BYMPlannerDrawing::Object(data,"yard");
    auto planner=BYMPlannerDrawing::Object(data,"planner");
    auto b=BYMPlannerDrawing::Array(yard,"buildings")[0]->AsObject();
    auto expected=BYMPlannerDrawing::String(b,"texture");
    const double w=BYMPlannerDrawing::Number(b,"px"),h=BYMPlannerDrawing::Number(b,"py");
    SBYMYardPlanner::FArguments args;
    args._YardData=yard;args._PlannerData=planner;args._CanInteract=true;
    std::map<FString,FSlateBrush> brushes;
    bool available=true;
    args._BrushResolver=[&](const FString& path)->const FSlateBrush*{
        check(std::filesystem::is_regular_file(std::filesystem::path(std::getenv("ASSETS"))/std::string(path)));
        if(path==expected&&!available)return nullptr;
        auto& brush=brushes[path];brush.Path=path;brush.ImageSize=FVector2D(w,h);return &brush;
    };
    int calls=0;
    args._OnMove.BindLambda([&](const FString& id,int x,int y,int ox,int oy){
        check(id=="first"&&x==40&&y==28&&ox==35&&oy==28);++calls;
    });
    SBYMYardPlanner view; view.Construct(args);
    FGeometry geo{{565.,425.},{}};
    auto draw=[&](){
        view.Tick(geo,0.,.016f);
        FSlateWindowElementList list;
        int layer=view.OnPaint({},geo,{},list,0,{},true);
        check(layer>=list.MaxLayer&&list.Boxes>10);
        if(available){
            check(list.Resource==expected);
            check(std::abs(list.Fitted.X/list.Fitted.Y-w/h)<.00001);
            check(std::abs(std::max(list.Fitted.X,list.Fitted.Y)-100.*view.GetZoom())<.0001);
        }else check(list.Resource.IsEmpty());
    };
    auto click=[&](double x,double y){
        FPointerEvent e{{x,y}};
        view.OnMouseButtonDown(geo,e);view.OnMouseButtonUp(geo,e);
    };
    draw();
    check(brushes.count(expected)==1);
    available=false;draw();check(brushes.count("source_client/shapes/2595.png")==1);
    // Simulate a cold atlas and a generic original planner icon already in
    // the snapshot. Every replacement must win over that shared fallback.
    int checked=0;
    const auto ui=BYMPlannerDrawing::Object(planner,"presentation");
    for(const auto& value:BYMPlannerDrawing::Array(ui,"glyphs"))
    {
        const auto glyph=value->AsObject();
        const auto target=BYMPlannerDrawing::String(glyph,"rehatchedTexture");
        if(target.IsEmpty())continue;
        b->SetNumberField("type",BYMPlannerDrawing::Number(glyph,"type"));
        check(!brushes.count(target));
        draw();check(brushes.count(target)==1);++checked;
    }
    check(checked==113);
    b->SetNumberField("type",1);
    available=true;view.ToggleRanges();draw();
    check(brushes.count("source_client/shapes/2851.png")==1);
    click(282.5,212.5);check(view.HasSelection());
    click(313.5,212.5);check(!view.HasSelection()&&calls==1);
    view.ZoomIn();draw();view.ZoomIn();draw();
    click(282.5,212.5);check(view.HasSelection());view.OnKeyDown(geo,{EKeys::Escape});
    check(!view.HasSelection()&&calls==1);
    view.OnMouseButtonDown(geo,{{282.5,212.5}});
    view.OnMouseMove(geo,{{242.,211.}});
    view.OnMouseButtonUp(geo,{{242.,211.}});
    check(!view.HasSelection()&&calls==1);
    std::cout<<"PASS: Native planner at all 3 zoom steps, tier aspect, 113 dedicated fallback thumbnails, range, drag, move and cancel. Offline Slate substitute only.\n";
}
'''

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cxx',default=os.environ.get('CXX','g++'))
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='rehatched-planner-') as tmp:
        d=Path(tmp)
        headers=make_headers(d)
        core=headers/'CoreMinimal.h'
        core.write_text(core.read_text().replace('static const FVector2D ZeroVector;',
            'static const FVector2D ZeroVector; bool operator!=(FVector2D b) const{return X!=b.X||Y!=b.Y;}'))
        f=headers/'FakeSlate.h'
        t=f.read_text().replace('struct FSlateBrush {','struct FSlateBrush {FVector2D ImageSize;')
        t=t.replace('struct FGeometry {','struct FGeometry {bool IsUnderLocation(FVector2D p)const{return p.X>=0&&p.Y>=0&&p.X<Size.X&&p.Y<Size.Y;}')
        t=t.replace('SetUserFocus(T t,EFocusCause,bool)','SetUserFocus(T t,EFocusCause,bool=false)')
        t=t.replace('struct SLeafWidget {','struct SLeafWidget {SLeafWidget* AsShared(){return this;}')
        t=t.replace('const TArray<FVector2f>&p','const TArray<FVector2D>&p')
        t=t.replace('int Calls=0;', 'FString Resource; FVector2D Fitted; int Calls=0;')
        t=t.replace('++l.Boxes;', 'if(b->Path.StartsWith("rehatched/yard/")){l.Resource=b->Path;l.Fitted=g.Size;} ++l.Boxes;')
        t+='\n#define DECLARE_DELEGATE_FiveParams(name,A,B,C,D,E) using name=TDelegate<A,B,C,D,E>\n'
        f.write_text(t)
        files=PLUGIN/'Content/Data'
        ui=json.loads((files/'planner-art.json').read_text())['ui']
        # Every active fallback is independently addressable, including the
        # originally blank Horsey frame. Reserve nonplayable IDs 122 to 126.
        active=[g for g in ui['glyphs'] if not 122<=g['type']<=126]
        fallbacks=[g.get('rehatchedTexture',g.get('texture')) for g in active]
        assert len(fallbacks)==len(set(fallbacks))==139 and None not in fallbacks
        for glyph in active:
            if 'rehatchedTexture' not in glyph:continue
            assert (PLUGIN/'SourceAssets'/glyph['rehatchedSource']).is_file()
            with Image.open(PLUGIN/'SourceAssets'/glyph['rehatchedTexture']) as icon:
                assert icon.size==(208,208) and icon.mode=='RGBA' and icon.getbbox()
        art=json.loads((files/'rehatched-buildings.json').read_text())['buildings']['1'][1]['composite']['texture']
        design=json.loads(Path(__file__).with_name('logical-size.json').read_text(encoding='utf-8'))
        w,h=design[art]  # Slate resolves the original extent before texture compilation.
        with Image.open(PLUGIN/'SourceAssets'/art) as im:
            assert abs(im.width/im.height-w/h)<.01, (art,im.size,(w,h))
        first=dict(id='first',type=1,level=2,size=5,x=35,y=28,canMove=True,texture=art,px=w,py=h,plannerClass='tower',
                   plannerIconTexture='source_client/shapes/2595.png',plannerRange=90)
        payload=dict(yard=dict(id='yard',width=75,height=60,buildings=[first]),planner=dict(available=True,presentation=ui))
        (d/'planner.json').write_text(json.dumps(payload))
        cpp=d/'planner.cpp'; cpp.write_text(BODY)
        exe=d/'test'
        subprocess.run([args.cxx,'-std=c++20','-O1','-Wall','-Wextra','-Werror','-Wshadow','-Wno-unused-parameter',
            '-Wno-misleading-indentation','-Wno-missing-field-initializers','-I'+str(headers),'-I'+str(RUNTIME/'Private'),
            str(cpp),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],cwd=d,env=dict(os.environ,ASSETS=str(PLUGIN/'SourceAssets')),check=True)
