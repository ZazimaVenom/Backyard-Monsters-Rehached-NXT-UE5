// Offline native texture packer. The original painting fixes the geography.
// Pre-filtered material residuals restore fine leaves, grass tufts and fissures.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using Byte=std::uint8_t;
struct RGB {
    float r=0,g=0,b=0;
    RGB operator+(RGB rhs) const{return {r+rhs.r,g+rhs.g,b+rhs.b};}
    RGB operator-(RGB rhs) const{return {r-rhs.r,g-rhs.g,b-rhs.b};}
    RGB operator*(float v) const{return {r*v,g*v,b*v};}
    float luma() const{return .23f*r+.64f*g+.13f*b;}
};
RGB mix(RGB a,RGB b,float k){ return a+(b-a)*k; }
float smooth(float t){t=std::clamp(t,0.f,1.f);return t*t*(3.f-2.f*t);}
Byte channel(float v){return Byte(std::clamp(v+.5f,0.f,255.f));}
struct Raw {
    int w,h;
    std::vector<Byte> pixels;
    Raw(const std::string& name,int x,int y):w(x),h(y),pixels(w*h*3){
        std::ifstream s(name,std::ios::binary);
        if(!s.read(reinterpret_cast<char*>(pixels.data()),pixels.size())||s.peek()!=EOF)throw std::runtime_error("Bad raw source "+name);
    }
    RGB at(int x,int y)const{
        const Byte* p=&pixels[3*(x+w*y)];return {float(p[0]),float(p[1]),float(p[2])};
    }
};
struct Material {
    int w,h;
    std::vector<RGB> values;
    Material(const std::string& name,int x,int y,float gain):w(x),h(y),values(w*h){
        const Raw fine(name+".rgb",w,h),soft(name+"_soft.rgb",w,h);
        for(int j=0;j<h;++j)for(int i=0;i<w;++i){
            const RGB local=fine.at(i,j)-soft.at(i,j);
            const float y0=local.luma();
            // Small colour accents without replacing the palette of the base.
            values[i+j*w]=mix(RGB{y0,y0,y0},local,.4f)*gain;
        }
    }
    RGB at(float x,float y)const{
        const int a=int(x),b=int(y);
        const auto *p=values.data()+a+w*b;
        const float u=x-a,v=y-b;
        return mix(mix(*p,p[1],u),mix(p[w],p[w+1],u),v);
    }
};
// Fixed lattice of overlapping areas of hand-painted detail. Different offsets,
// orientations and scale per area prevent a recognisable repeating texture.
unsigned hash(unsigned v){
    v^=v>>16;v*=0x7feb352dU;v^=v>>15;v*=0x846ca68bU;v^=v>>16;return v;
}
struct Stamp {
    float x0,y0,sx,sy,shear,weight;
    Stamp(unsigned id,const Material& mat){
        auto rnd=[&id](){id=hash(id+7);return (id&65535)/65536.f;};
        x0=mat.w*.5f+(rnd()-.5f)*300.f;
        y0=mat.h*.5f+(rnd()-.5f)*144.f;
        sx=(rnd()<.5f?-1:1)*(.90f+.29f*rnd());
        sy=(.91f+.29f*rnd());
        shear=(rnd()-.5f)*.19f;
        weight=.78f+.37f*rnd();
    }
    RGB sample(float x,float y,const Material& m)const{
        const float i=std::clamp(x0+x*sx+y*shear,0.f,float(m.w-2));
        const float j=std::clamp(y0+y*sy-x*shear*.38f,0.f,float(m.h-2));
        return m.at(i,j)*weight;
    }
};
struct Quilt {
    const Material& mat;
    int cols,rows,dx,dy;
    std::vector<Stamp> fragments;
    Quilt(const Material& m,int w,int h,unsigned seed):mat(m),cols(w/512),rows(h/512),dx(512),dy(512){
        for(int i=0;i<cols*rows;++i)fragments.emplace_back(hash(i+seed),m);
    }
    RGB at(int i,int j)const{
        int gx=i/dx,gy=j/dy;
        float x=float(i-gx*dx),y=float(j-gy*dy);
        float kx=smooth((x-184.f)/144.f),ky=smooth((y-184.f)/144.f);
        auto row=[&](int r,float yy){
            const auto* s=fragments.data()+(r%rows)*cols;
            RGB a,b;
            if(kx<1)a=s[gx].sample(x,yy,mat);
            if(kx>0)b=s[(gx+1)%cols].sample(x-dx,yy,mat);
            return mix(a,b,kx);
        };
        RGB a,b;
        if(ky<1)a=row(gy,y);
        if(ky>0)b=row(gy+1,y-dy);
        return mix(a,b,ky);
    }
};
}
#ifndef BYM_TERRAIN_MAP
int main(int argc,char** argv){
    if(argc!=4)return 1;
    const bool dark=std::string(argv[1])=="inferno",margin=std::string(argv[2])=="margin";
    const std::string root=std::string(argv[3])+"/";
    int w=margin?4096:6144,h=margin?2048:4096;
    const int guard=margin?448:0;
    const Raw base(root+"base.rgb",w+guard,h+guard/2);
    const Material ground(root+"ground",1536,1024,dark?.84f:.68f);
    const Material canopy(root+"border",1774,887,dark?.29f:.23f);
    const Quilt fine(ground,w,h,dark?347:391),rim(canopy,w,h,dark?1517:1929);
    std::ofstream out(root+"packed.rgba",std::ios::binary);
    std::vector<Byte> pixels(w*4);
    for(int j=0;j<h;++j){
        const float yn=std::abs(2.f*j/(h-1.f)-1.f);
        const float gy=margin?smooth(j/(guard*.5f)):1.f;
        for(int i=0;i<w;++i){
            const float xn=std::abs(2.f*i/(w-1.f)-1.f);
            RGB colour=base.at(i,j);
            float opacity=1.f;
            if(margin){
                // Wrap through the real overlapping painted bleed. Both ramps
                // have zero derivative at their ends, preserving UV continuity.
                const float gx=smooth(i/float(guard));
                if(gx<1)colour=mix(base.at(i+w,j),colour,gx);
                if(gy<1) {
                    RGB extra=base.at(i,j+h);
                    if(gx<1)extra=mix(base.at(i+w,j+h),extra,gx);
                    colour=mix(extra,colour,gy);
                }
                colour=colour+rim.at(i,j)*1.35f;
            }else{
                const float x2=xn*xn,y2=yn*yn;
                const float radius=std::sqrt(std::sqrt(x2*x2+y2*y2));
                opacity=smooth((.996f-radius)/.092f);
                // Preserve lava, water and cliff geometry. New meadow or rock
                // detail only affects terrain in that material's colour range.
                const float lit=colour.luma();
                float field=dark?smooth((colour.b-colour.r+26.f)*.06f)*smooth((lit-26.f)/23.f)
                                :smooth((colour.g-colour.b-37.f)/73.f)*smooth((colour.r-61.f)/50.f);
                field*=1.f-smooth((radius-.70f)/.18f);
                const RGB fill=fine.at(i,j);
                const RGB edge=rim.at(i,j);
                colour=colour+mix(edge*(.33f+.67f*smooth((radius-.49f)/.34f)),fill,field);
            }
            auto p=pixels.data()+i*4;
            p[0]=channel(colour.r);p[1]=channel(colour.g);p[2]=channel(colour.b);p[3]=channel(255.f*opacity);
        }
        out.write(reinterpret_cast<char*>(pixels.data()),pixels.size());
    }
    if(!out)throw std::runtime_error("Could not write terrain image");
}
#endif
