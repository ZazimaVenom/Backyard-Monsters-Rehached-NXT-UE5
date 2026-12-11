#include "SBYMWorldMap.cpp"
#include "BYMPlanetPaint.h"
#include <cstdlib>
#include <filesystem>
#include <map>

// Resolve real source paths without importing, decoding or running an editor.
static std::map<FString,FSlateBrush> Brushes;
static int Missing=0;
static bool MissingDetail=false;
static const FSlateBrush* Resolve(const FString& Relative)
{
    if(MissingDetail&&Relative=="ui/map.v1.jpg")return nullptr;
    const auto Path=std::filesystem::path(std::getenv("ASSETS"))/std::string(Relative);
    if(!std::filesystem::is_regular_file(Path)){++Missing;return nullptr;}
    auto& Brush=Brushes[Relative];
    Brush.Path=Relative;
    return &Brush;
}

int main()
{
 constexpr int Width=1280,Height=720;
 std::cout.setf(std::ios::unitbuf);FString js;TSharedPtr<FJsonObject> data;
 check(FFileHelper::LoadFileToString(js,"worldfixture.json"));
 check(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(js),data));
 FGeometry geo{FVector2D(Width,Height),{}};
 int views=0,clicks=0;FString selected;
 SBYMWorldMap::FArguments args;
 args._MapData=data;args._MapData.GetValue=[&](){return data;};args._SelectedCell=FString("cell-250-250");args._BrushResolver=Resolve;args._LabelFont.Size=10;
 args._OnViewChanged.BindLambda([&](int x,int y,float z){++views;check(x>=0&&x<1500&&y>=0&&y<500&&std::isfinite(z));});
 args._OnCellSelected.BindLambda([&](const FString&id){++clicks;selected=id;});
 SBYMWorldMap map;map.Construct(args);
 auto tick=[&](int n){for(int i=0;i<n;++i)map.Tick(geo,i/60.,1.f/60.f);};
 auto paint=[&](std::string name){ FSlateWindowElementList list;
  auto layer=map.OnPaint({},geo,{},list,7,{},true);
  check(layer>=list.MaxLayer);check(list.Calls>10);
  check(list.Meshes>=3 && list.Tris>1000 && list.Lines>0 && list.Boxes>0 && list.Texts>0);
  std::cout<<name<<" meshes="<<list.Meshes<<" triangles="<<list.Tris<<" boxes="<<list.Boxes<<" labels="<<list.Texts<<"\n";};
 // At max zoom a standard 4K viewport fits inside the opaque registered
 // crop. Ultrawide keeps the complete panorama outside the feathered border.
 for(auto size:{FVector2D(3840,2160),FVector2D(3440,1440),FVector2D(1080,1920)}){
   const FGeometry viewport{size,{}};
   for(float amount:{.65f,1.f,1.35f,1.5f,1.85f,2.25f}){
     map.SetZoom(amount);tick(30);
     const auto current=map.GetZoom();
     const BYMPlanet::FView view(size,current);
     FSlateWindowElementList frame;
     map.OnPaint({},viewport,{},frame,7,{},true);
     check(frame.Globe==8);
     if(current<=1.35f){check(frame.Close<0);continue;}
     check(frame.Close==frame.Globe+1&&frame.CloseVertices.Num()==64);
     const float blend=float(BYMPlanet::Smooth((double(current)-1.35)/.60));
     for(const auto& vertex:frame.CloseVertices){
       const double u=vertex.UV.X,v=vertex.UV.Y;
       const double x=(3136.+u*4704.)/10976.,y=(2006.+v*3009.)/7021.;
       check(std::abs(vertex.Position.X-(view.Pivot.X+view.Radius.X*(x-.498)/.491))<.003);
       check(std::abs(vertex.Position.Y-(view.Pivot.Y+view.Radius.Y*(y-.497)/.449))<.003);
       double edge=std::min({u,v,1.-u,1.-v});
       check(std::abs(vertex.Color.A-255.*blend*BYMPlanet::Smooth(edge*32.))<1.1);
     }
     if(size.X==3840&&current>2.2f){
       const auto& a=frame.CloseVertices[27];const auto& b=frame.CloseVertices[36];
       check(a.Color.A==255&&b.Color.A==255);
       check(a.Position.X<=0&&a.Position.Y<=0&&b.Position.X>=size.X&&b.Position.Y>=size.Y);
       check((b.Position.X-a.Position.X)/(b.UV.X-a.UV.X)<4704.);
       check((b.Position.Y-a.Position.Y)/(b.UV.Y-a.UV.Y)<3009.);
     }
   }
 }
 MissingDetail=true;
 FSlateWindowElementList fallback;
 map.OnPaint({},geo,{},fallback,7,{},true);
 check(fallback.Globe==8&&fallback.Close<0&&fallback.Boxes>0);
 MissingDetail=false;
 std::cout<<"18 zoom and viewport combinations, registered 4K coverage, edge alpha and detail fallback passed.\n";
 auto click=[&](FVector2D p){FPointerEvent e{p};map.OnMouseButtonDown(geo,e);map.OnMouseButtonUp(geo,e);};
 map.CenterOn(250,250);
 for(float zoom:{1.f,.65f,2.25f}){
  map.SetZoom(zoom);tick(80);
  std::cout<<"actual zoom="<<map.GetZoom()<<"\n";
  paint(zoom==1.f?"standard":zoom<1.f?"overview":"detail");
  BYMPlanet::FView proj(geo.Size,map.GetZoom());
  const FVector2D center=proj.Pivot;
  click(center);check(selected=="cell-250-250");
  check(map.GetCenterX()==250&&map.GetCenterY()==250);
  int b=clicks;
  for(int y=-13;y<=13;y++)for(int x=-13;x<=13;x++){
   FVector2D d(104*x+52*(y&1),50*y);if(proj.Distance(d)>.90)continue; auto q=proj.Project(d);
   if(q.X<5||q.X>Width-5||q.Y<5||q.Y>Height-5)continue;
   click(q);check(selected==FString::Printf("cell-%d-%d",250+x,250+y));
  }
  std::cout<<"verified center selections="<<clicks-b<<"\n";
 }
 
 map.SetZoom(1.f);tick(30);map.CenterOn(250,250);
 BYMPlanet::FView mid(geo.Size,map.GetZoom());
 auto bookmark=mid.Project(FVector2D(208,100));
 click(bookmark);check(selected=="cell-252-252");
 map.OnMouseWheel(geo,{bookmark,EKeys::LeftMouseButton,1.f});tick(30);
 check(map.GetZoom()>1.f);click(bookmark);check(selected=="cell-252-252");
 map.CenterOn(250,250);map.SetZoom(.65f);tick(30);
 int borderClicks=clicks;click({2,2});check(clicks==borderClicks);
 for(int i=0;i<14;++i)map.StepZoom(1);tick(30);check(map.GetZoom()==BYMPlanet::MaxZoom);
 for(int i=0;i<14;++i)map.StepZoom(-1);tick(30);check(map.GetZoom()==BYMPlanet::MinZoom);
 map.OnKeyDown(geo,{EKeys::Equals});tick(30);check(map.GetZoom()>BYMPlanet::MinZoom);
 map.OnKeyDown(geo,{EKeys::Hyphen});tick(30);check(map.GetZoom()==BYMPlanet::MinZoom);
 map.CenterOn(250,250);map.SetZoom(1.f);tick(30);
 auto p=geo.Size*.5;
 auto count=clicks;map.OnMouseButtonDown(geo,{p});map.OnMouseMove(geo,{p+FVector2D(121,10)});map.OnMouseButtonUp(geo,{p+FVector2D(121,10)});
 check(count==clicks);check(map.GetCenterX()<250);
 map.CenterOn(1499,499);check(map.GetCenterX()==1499&&map.GetCenterY()==499);
 map.CenterOn(0,0);check(map.GetCenterX()==0&&map.GetCenterY()==0);
 map.CenterOn(250,250);map.OnKeyDown(geo,{EKeys::D});tick(60);map.OnKeyUp(geo,{EKeys::D});check(map.GetCenterX()>250);

 map.OnKeyDown(geo,{EKeys::D});map.OnFocusLost({});auto beforeX=map.GetCenterX();tick(60);check(beforeX==map.GetCenterX());
 map.CenterOn(250,250);
 for(auto size : {FVector2D(0,0),FVector2D(1,1),FVector2D(320,480),FVector2D(3440,1440),FVector2D(2560,720)}) {
  FSlateWindowElementList l; FGeometry alt{size,{}};
  int z=map.OnPaint({},alt,{},l,2,{},true);check(z>=l.MaxLayer);
  if(size.X>20) {int prev=clicks;auto q=BYMPlanet::FView(size,map.GetZoom()).Pivot;map.OnMouseButtonDown(alt,{q});map.OnMouseButtonUp(alt,{q});check(clicks==prev+1);check(selected=="cell-250-250");}
 }

 // Reject spurious selections when other buttons overlap or capture is lost.
 auto center0=BYMPlanet::FView(geo.Size,map.GetZoom()).Pivot;
 count=clicks;
 for(FKey b:{EKeys::MiddleMouseButton,EKeys::RightMouseButton}){
  map.OnMouseButtonDown(geo,{center0,b});map.OnMouseButtonUp(geo,{center0,EKeys::LeftMouseButton});map.OnMouseButtonUp(geo,{center0,b});
 }
 map.OnMouseButtonDown(geo,{center0});map.OnMouseCaptureLost({});map.OnMouseButtonUp(geo,{center0});
 map.OnMouseButtonDown(geo,{center0});map.OnMouseButtonUp(geo,{center0+FVector2D(14,16)});
 check(count==clicks);
 // No stale markers should survive swaps between snapshots after a fast pan.
 auto old=data;data=MakeShared<FJsonObject>();data->SetBoolField("available",true);
 map.OnMouseMove(geo,{center0});tick(2);click(center0);check(clicks==count);
 data=old;click(center0);check(clicks==count+1&&selected=="cell-250-250");
 // Cover the animated strips, damage bar and late response replacement.
 auto fixture=MakeShared<FJsonObject>();fixture->SetBoolField("available",true);
 auto strong=MakeShared<FJsonObject>();strong->SetStringField("id","test-stronghold");
 strong->SetNumberField("kind",103);strong->SetNumberField("x",250);strong->SetNumberField("y",250);
 strong->SetStringField("name",FString::ChrN(100,'W'));strong->SetNumberField("damagePercent",48);strong->SetBoolField("owned",true);
 strong->SetNumberField("range",20);strong->SetBoolField("fullyFortified",true);
 fixture->SetArrayField("cells",{MakeShared<FJsonValueObject>(strong)});data=fixture;
 map.SetZoom(2.f);tick(20);map.OnMouseMove(geo,{BYMPlanet::FView(geo.Size,map.GetZoom()).Pivot});
 for(auto key:{"enemy","mixed","player"}){
  strong->SetStringField("buffEffect",key);
  for(int frame=0;frame<42;frame++){
   map.Tick(geo,1.+frame/40.,.025f);FSlateWindowElementList l;
   auto layer=map.OnPaint({},geo,{},l,11,{},true);check(layer>=l.MaxLayer);check(l.Texts==1&&l.Boxes>=6);
  }
 }
 // Exercise each skin change against a fresh snapshot at the same coordinate.
 auto marker=[&](int kind,int level,int tribe,double damage,bool destroyed,const char* expected){
  auto entry=MakeShared<FJsonObject>();entry->SetStringField("id","site");
  entry->SetNumberField("x",250);entry->SetNumberField("y",250);
  entry->SetNumberField("kind",kind);entry->SetNumberField("level",level);
  entry->SetNumberField("tribeIndex",tribe);entry->SetNumberField("damagePercent",damage);
  entry->SetBoolField("isDestroyed",destroyed);
  data=MakeShared<FJsonObject>();data->SetBoolField("available",true);
  data->SetArrayField("cells",{MakeShared<FJsonValueObject>(entry)});
  Brushes.erase(expected);FSlateWindowElementList list;map.OnPaint({},geo,{},list,7,{},true);
  check(Brushes.count(expected)==1);
 };
 marker(1,45,0,0.,false,"worldmap/icons/wild_monster_base_v2.png");
 marker(1,45,1,0.,false,"worldmap/icons/wild_kozu.png");
 marker(1,45,2,0.,false,"worldmap/icons/wild_abunakki.png");
 marker(1,45,3,0.,false,"worldmap/icons/wild_dreadnaught.png");
 marker(1,45,3,27.,false,"worldmap/icons/wild_core_damaged.png");
 marker(1,45,3,0.,true,"worldmap/icons/wild_core_destroyed.png");
 marker(102,20,0,0.,false,"worldmap/icons/resource_cell_t2.png");
 marker(102,30,0,0.,false,"worldmap/icons/resource_cell_t3.png");
 marker(102,40,0,0.,false,"worldmap/icons/resource_cell_t4.png");
 marker(102,50,0,0.,false,"worldmap/icons/resource_cell_t5.png");
 marker(103,40,0,0.,false,"worldmap/icons/guard_tower_t2.png");
 marker(103,50,0,0.,false,"worldmap/icons/guard_tower_t3.png");
 marker(104,15,0,0.,false,"worldmap/icons/fortification_v2_t2.png");
 marker(104,25,0,0.,false,"worldmap/icons/fortification_v2_t3.png");
 marker(104,35,0,0.,false,"worldmap/icons/fortification_v2_t4.png");
 marker(104,45,0,0.,false,"worldmap/icons/fortification_v2_t5.png");
 std::cout<<"Verified 16 live tier, identity and condition changes in place.\n";
 data=old;map.OnMouseLeave({});std::cout<<"All three 40-frame stronghold strips, damaged site, long name, wide range, capture loss, late/empty replacement covered.\n";
 for(bool locked:{false,true}){
  auto beforeClicks=clicks;SBYMWorldMap pending;
  args._MapData=locked?MakeShared<FJsonObject>():TSharedPtr<FJsonObject>();
  pending.Construct(args);pending.Tick(geo,0.,.016f);FSlateWindowElementList l;
  int z=pending.OnPaint({},geo,{},l,2,{},true);check(z>=l.MaxLayer);
  pending.OnMouseButtonDown(geo,{p});pending.OnMouseButtonUp(geo,{p});check(clicks==beforeClicks);
  pending.OnKeyDown(geo,{EKeys::D});pending.Tick(geo,.1,.1f);check(pending.GetCenterX()==250);
 }
 check(Missing==0);check(views>0);std::cout<<"OK total selections="<<clicks<<" view events="<<views<<" sprite lookups="<<Brushes.size()<<"\n";
}
