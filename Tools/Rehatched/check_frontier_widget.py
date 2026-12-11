#!/usr/bin/env python3
"""Exercise native Inferno map paint and input with the project's offline Slate substitute."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OfflineValidation'))
from check_planet_widget import make_headers, PLUGIN, RUNTIME

TEST = r"""
#include "SBYMInfernoMap.cpp"
#include <filesystem>
#include <map>
int main(){
    std::map<FString,FSlateBrush> brushes;
    SBYMInfernoMap::FArguments args;
    auto data=MakeShared<FJsonObject>();
    TArray<TSharedPtr<FJsonValue>> items;
    const char* kinds[]={"home","wild","rival","rival","rival"};
    const char* colors[]={"green","red","yellow","green","orange"};
    for (int i=0;i<5;++i) {
        auto item=MakeShared<FJsonObject>();
        item->SetStringField("id",FString::FromInt(i));
        item->SetStringField("kind",kinds[i]);
        item->SetStringField("pinColor",colors[i]);
        item->SetStringField("name",i==1?"Moloch":"Rival");
        item->SetNumberField("x",540+i*100);
        item->SetNumberField("y",200);
        items.Add(MakeShared<FJsonValueObject>(item));
    }
    data->SetArrayField("entries",items);
    args._MapData=data;
    args._SelectedTarget=FString("1");
    args._BrushResolver=[&](const FString& path)->const FSlateBrush* {
        const auto file=std::filesystem::path(std::getenv("ASSETS"))/std::string(path);
        check(std::filesystem::is_regular_file(file));
        return &brushes[path];
    };
    int selections=0;
    FString id;
    FVector2D center;
    args._OnTargetSelected.BindLambda([&](const FString& name){++selections;id=name;});
    args._OnCenterChanged.BindLambda([&](const FVector2D& target){center=target;});
    SBYMInfernoMap map;
    map.Construct(args);
    FGeometry geo{{700,385},{}};
    FSlateWindowElementList list;
    int z=map.OnPaint({},geo,{},list,7,{},true);
    check(z>=list.MaxLayer && list.Texts==5 && list.Boxes>35);
    check(brushes.count("derived/inferno/map/portrait_placeholder.png")==1);
    check(brushes.count("monsters/tribe_moloch_50.jpg")==1);
    for(int i=2;i<5;++i)
        check(brushes.count(FString::Printf("derived/inferno/map/rival_%d.png",int(GetTypeHash(FString::FromInt(i))%5)))==1);
    items[1]->AsObject()->SetBoolField("defeated",true);
    FSlateWindowElementList ruins;
    map.OnPaint({},geo,{},ruins,7,{},true);
    check(brushes.count("derived/inferno/map/defeated.png")==1);
    for(int i=0;i<5;++i){
        FPointerEvent event{{150.+100.*i,219.}};
        map.OnMouseButtonDown(geo,event);map.OnMouseButtonUp(geo,event);
        check(selections==i+1 && id==FString::FromInt(i));
    }
    map.OnMouseButtonDown(geo,{{563,11}});
    map.OnMouseMove(geo,{{693,108}});
    map.OnMouseButtonUp(geo,{{693,108}});
    check(selections==5 && center.Equals({1250.,1007.5},.001));
    map.OnKeyDown(geo,{EKeys::Left});
    check(center.Equals({1205.,1007.5},.001));
    map.OnMouseWheel(geo,{{0.,0.},EKeys::LeftMouseButton,1.f});
    check(center.Equals({1205.,957.5},.001));
    map.CenterOn({740.,200.});
    map.OnMouseButtonDown(geo,{{150.,219.}});
    map.OnMouseMove(geo,{{297.,225.}});
    map.OnMouseButtonUp(geo,{{297.,225.}});
    check(selections==5 && center.X<740.);
    map.OnMouseButtonDown(geo,{{150.,219.}});
    map.OnMouseCaptureLost({});
    map.OnMouseButtonUp(geo,{{150.,219.}});
    check(selections==5);
    std::cout<<"PASS: 5 marker clicks, "<<brushes.size()<<" texture paths, miniature, key, wheel, drag and capture loss. Offline Slate substitute only.\n";
}
"""
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cxx',default=os.environ.get('CXX','g++'))
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='rehatched-frontier-') as temp:
        d=Path(temp)
        s=make_headers(d)
        f=s/'FakeSlate.h'
        # The surface stub does not otherwise need the 3 static color constants.
        t=f.read_text().replace('static const FLinearColor White,Black,Transparent;', 'static const FLinearColor White,Black,Transparent,Red,Green,Yellow;')
        t+='\ninline const FLinearColor FLinearColor::Green{0,1,0},FLinearColor::Red{1,0,0},FLinearColor::Yellow{1,1,0};\n'
        f.write_text(t)
        cpp=d/'frontier.cpp'
        cpp.write_text(TEST)
        exe=d/'test'
        subprocess.run([args.cxx,'-std=c++20','-O1','-Wall','-Wextra','-Werror','-Wshadow','-Wno-unused-parameter',
            '-Wno-misleading-indentation','-Wno-missing-field-initializers','-I'+str(s),'-I'+str(RUNTIME/'Private'),str(cpp),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],env=dict(os.environ,ASSETS=str(PLUGIN/'SourceAssets')),check=True)
