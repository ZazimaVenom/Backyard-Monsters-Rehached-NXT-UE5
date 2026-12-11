// Offline UHD map packing shares the yard's overlapping material stamps.
// Registration stays in normalized coordinates, independently of output size.
#define BYM_TERRAIN_MAP
#include "terrain_bake.cpp"

int main(int argc,char** argv) {
    if(argc!=5)return 1;
    const bool dark=std::string(argv[1])=="inferno";
    const std::string root=std::string(argv[2])+"/";
    const int w=std::stoi(argv[3]), h=std::stoi(argv[4]);
    if(w<512||h<512||w>8192||h>8192)return 2;
    const Raw src(root+"base.rgb",w,h);
    const Material ground(root+"ground",1536,1024,dark?.92f:.77f);
    const Material edges(root+"border",1774,887,dark?.25f:.19f);
    // Round up the allocation only. The finished image keeps its exact aspect.
    const int qw=(w+511)/512*512,qh=(h+511)/512*512;
    const Quilt detail(ground,qw,qh,dark?2411:3127), rim(edges,qw,qh,dark?743:921);
    std::ofstream out(root+"packed.rgb",std::ios::binary);
    std::vector<Byte> row(3*w);
    for(int y=0;y<h;++y) {
        const float v=(float(y)/(h-1)-.497f)/.449f;
        for(int x=0;x<w;++x) {
            RGB c=src.at(x,y);
            const float u=(float(x)/(w-1)-.498f)/.491f;
            const float r=std::sqrt(u*u+v*v);
            // Protect the lava glow, full solar disc, river, clouds and sky.
            const float stone=smooth((c.b-c.r+32.f)/25.f)*smooth((c.luma()-26.f)/25.f);
            const float grass=smooth((c.g-c.b-65.f)/68.f)*smooth((c.r-76.f)/49.f);
            const float land=dark?stone:grass*(1.f-smooth((r-.69f)/.18f));
            const float edge=dark?smooth((c.b-c.r+88.f)/76.f):
                (1.f-smooth((r-.93f)/.06f))*smooth((c.g-c.b+8.f)/74.f);
            if(land>0.f)c=c+detail.at(x,y)*land;
            if(edge>0.f&&land<1.f)c=c+rim.at(x,y)*((1.f-land)*edge);
            row[3*x]=channel(c.r);row[3*x+1]=channel(c.g);row[3*x+2]=channel(c.b);
        }
        out.write(reinterpret_cast<char*>(row.data()),row.size());
    }
    return out?0:3;
}
