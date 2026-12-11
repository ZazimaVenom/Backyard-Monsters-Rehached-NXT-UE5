"""Check the shipped PNGs and compile the production ground builder on math adapters.

Standalone developer test. Needs Pillow and a C++17 compiler (CXX or g++).
It exercises registration, coverage, UV phase, realm swaps and the alpha collar.
It does not run Unreal or a graphics driver.
"""
from pathlib import Path
import os
import subprocess
import tempfile
import json
from PIL import Image, ImageChops, ImageStat

PLUGIN = Path(__file__).resolve().parents[2] / "Plugins" / "BackyardMMO"
ASSETS = PLUGIN / "SourceAssets"


def check_pixels():
    for folder, tile in (("derived/terrain", "grass_blended_tile.png"),
                         ("derived/inferno/terrain", "lava_blended_tile.png")):
        with Image.open(ASSETS / folder / tile) as margin:
            assert margin.size == (4096, 2048) and margin.getchannel("A").getextrema() == (255, 255)
            for dx, dy in ((1, 0), (0, 1)):
                diff = ImageChops.difference(margin.convert("RGB"), ImageChops.offset(margin.convert("RGB"), dx, dy))
                edge = diff.crop((0, 0, dx or margin.width, dy or margin.height))
                average = sum(ImageStat.Stat(diff).mean) / 3
                seam = sum(ImageStat.Stat(edge).mean) / 3
                print(folder, "wrap-X" if dx else "wrap-Y", round(seam,3), "mean internal step",round(average,3))
                assert average > .3 and seam < 1.5 * average, (folder, dx, dy, seam, average)
        with Image.open(ASSETS / folder / "rehatched_clearing.png") as clearing:
            assert clearing.size == (6144, 4096)
            alpha = clearing.getchannel("A")
            left, top, right, bottom = alpha.getbbox()
            assert min(left, top, clearing.width-right, clearing.height-bottom) >= 8
            # The widest possible diagonal projection sits within this inset
            # rectangle, including the most elongated valid rectangular yards.
            assert alpha.crop((508, 764, 5636, 3332)).getextrema() == (255, 255)
            # Pixel-detail floor in the same central play area in both realms.
            # The old bilinear projections measured 0.477 and 0.193 here.
            region=clearing.crop((2480,1650,3680,2450)).convert("L")
            after=ImageChops.difference(region,ImageChops.offset(region,1,0))
            crisp=ImageStat.Stat(after.crop((1,0,1200,800))).mean[0]
            print(folder, "mean centre one-texel contrast",round(crisp,3))
            assert crisp > (.52 if "inferno" in folder else .90), (folder, crisp)
    samples=json.loads(Path(__file__).with_name("image-sets.json").read_text())["terrain"]
    assert len(samples)==26 and len(set(samples))==26
    for sample in samples:
        if sample.startswith("derived/"):continue
        with Image.open(ASSETS/sample) as picture:
            assert picture.size==(800,400) and picture.convert("RGB").getbbox(), sample
    print("Both 6144 x 4096 clearings, two 4096 x 2048 margins, four wrap seams and 22 UHD terrain samples passed.")


def method(text, name):
    start = text.index(name)
    return text[start:text.index("\n}", start)+2]


ADAPTER = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <map>
#include <string>
#define TEXT(X) X
using FString=std::string;
struct FVector2D{ double X,Y; FVector2D(double x=0,double y=0):X(x),Y(y){} };
struct FVector{ double X,Y,Z; FVector(double x=0,double y=0,double z=0):X(x),Y(y),Z(z){} };
struct FLinearColor{ double R,G; FLinearColor(double r=0,double g=0,int=0,int=0):R(r),G(g){} static const FLinearColor White; };
const FLinearColor FLinearColor::White{};
struct FMath{template<class T>static T Max(T a,T b){return std::max(a,b);} template<class T>static T Clamp(T a,T l,T h){return std::clamp(a,l,h);}};
struct Parameters{ std::map<FString,FLinearColor> Values;
 bool IsValid()const{return true;} Parameters* operator->(){return this;}
 void SetVectorParameterValue(const FString& name,FLinearColor value){Values[name]=value;}};
struct FBYMSpriteVisual{ Parameters Material; FVector P; FVector2D Size; FString Image; };
struct ABYMBoard{
 struct{FVector2D Min,Max;} YardBounds;
 struct{std::map<FString,FBYMSpriteVisual> Map; FBYMSpriteVisual* Find(const FString& k){return &Map.at(k);}} Sprites;
 bool bGroundCreated=false,SpriteMaterial=true,bInfernoYard=false;
 float CellUnits=100; int ProjectionBaseCells=40, Puts=0;
 void PutSprite(const FString& key,const FString& file,FVector p,FVector2D size,const FLinearColor&){
   auto& v=Sprites.Map[key]; v.P=p; v.Size=size; v.Image=file; ++Puts;}
 static float CalculateTerrainMargin(float);
 float GetTerrainMargin()const{return CalculateTerrainMargin(CellUnits);}
 FVector GridToLocal(const FVector2D&,float)const;
 void MakeGround();
};
'''
CHECKS = r'''
int main(){
 unsigned cases=0;
 for(float cell:{20.f,100.f,1000.f})for(int w=3;w<=256;++w)for(int h=3;h<=256;++h){
  ABYMBoard b; b.CellUnits=cell;
  b.YardBounds={{-31,-7},{w-31.,h-7.}};
  for(bool inferno:{false,true}){
   b.bGroundCreated=false;b.bInfernoYard=inferno;b.MakeGround();b.MakeGround();
   assert(b.Puts==(inferno?4:2)&&b.Sprites.Map.size()==2);
   const auto& ground=b.Sprites.Map.at("ground_field");
   const auto& scene=b.Sprites.Map.at("ground_clearing");
   assert(ground.Image==(inferno?"derived/inferno/terrain/lava_blended_tile.png":"derived/terrain/grass_blended_tile.png"));
   assert(scene.Image==(inferno?"derived/inferno/terrain/rehatched_clearing.png":"derived/terrain/rehatched_clearing.png"));
   assert(ground.P.X==scene.P.X&&ground.P.Y==scene.P.Y&&ground.P.Z<scene.P.Z&&scene.P.Z<0);
   assert(std::abs(1.5*scene.Size.Y-scene.Size.X)<1e-6);
   const auto& scale=ground.Material.Values.at("UVScale");
   const auto& offset=ground.Material.Values.at("UVOffset");
   assert(std::abs((ground.P.X-ground.Size.X*.5)/ground.Size.X*scale.R-offset.R)<1e-5);
   assert(std::abs((ground.P.Y-ground.Size.Y*.5)/ground.Size.Y*scale.G-offset.G)<1e-5);
   for(double x:{-31.,w-31.}) for(double y:{-7.,h-7.}){
    auto p=b.GridToLocal({x,y},0);
    assert(std::abs(p.X-scene.P.X)/scene.Size.X<=.416667);
    assert(std::abs(p.Y-scene.P.Y)/scene.Size.Y<=.312501);
   }
   ++cases;
  }
 }
 std::cout<<cases<<" board placements passed using the production C++ on math adapters.\n";
}
'''


def check_registration():
    text = (PLUGIN / "Source/BackyardMMO/Private/BYMBoard.cpp").read_text(encoding="utf-8")
    methods = [method(text, name) for name in ("float ABYMBoard::CalculateTerrainMargin(",
                                                "FVector ABYMBoard::GridToLocal(",
                                                "void ABYMBoard::MakeGround(")]
    with tempfile.TemporaryDirectory(prefix="bymr-check-terrain-") as folder:
        cpp = Path(folder) / "check.cpp"
        exe = cpp.with_suffix(".exe" if os.name == "nt" else ".bin")
        cpp.write_text("\n".join([ADAPTER, *methods, CHECKS]), encoding="utf-8")
        subprocess.run([os.environ.get("CXX", "g++"), "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        "-O2", str(cpp), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    check_pixels()
    check_registration()
