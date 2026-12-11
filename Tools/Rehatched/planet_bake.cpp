// Bake a single continuous panorama, then derive both zoom levels from it.
// Only the final two crops ship as Unreal textures. Neither exceeds 8192.
#define BYM_TERRAIN_MAP
#include "terrain_bake.cpp"

int main(int argc, char** argv)
{
    if (argc != 2) return 1;
    const std::string root=std::string(argv[1])+"/";
    constexpr int w=1568*7,h=1003*7;
    const Raw src(root+"planet.rgb",w,h);
    const Material meadow(root+"lawn",1536,1024,.89f);
    const Material border(root+"leaves",1774,887,.26f);
    const Quilt grass(meadow,(w+511)/512*512,(h+511)/512*512,59771);
    const Quilt fringe(border,(w+511)/512*512,(h+511)/512*512,9827);
    std::ofstream out(root+"surface.rgb",std::ios::binary);
    std::vector<Byte> row(w*3);
    for(int y=0;y<h;++y)
    {
        const float v=((y+.5f)/h-.497f)/.449f;
        for(int x=0;x<w;++x)
        {
            const float u=((x+.5f)/w-.498f)/.491f;
            const float radius=std::sqrt(u*u+v*v);
            RGB c=src.at(x,y);
            // Keep the old colour fields and the river course. Rebuild the very
            // visible middle of the globe at its native highest zoom density.
            const float field=(1.f-smooth((radius-.73f)/.21f))
                *smooth((c.g-c.b-48.f)/83.f)*smooth((c.r-63.f)/63.f);
            const float leaves=(1.f-smooth((radius-.95f)/.053f))
                *smooth((c.g-c.b-5.f)/55.f)*(1.f-field);
            if (field>0) c=c+grass.at(x,y)*field;
            if (leaves>0) c=c+fringe.at(x,y)*leaves;
            // Restore contrast at the horizon without amplifying the star field
            // or posterizing the grass. Limit each channel's edge correction.
            if(radius>.70f && radius<1.035f && x>=4 && y>=4 && x<w-4 && y<h-4)
            {
                const RGB local=(src.at(x-4,y)+src.at(x+4,y)+src.at(x,y-4)+src.at(x,y+4))*.25f;
                const float d=(src.at(x,y)-local).luma();
                const float e=std::clamp(d*1.35f,-17.f,17.f)*smooth((radius-.70f)/.16f);
                c=c+RGB{e,e,e};
            }
            row[x*3]=channel(c.r);row[x*3+1]=channel(c.g);row[x*3+2]=channel(c.b);
        }
        out.write(reinterpret_cast<char*>(row.data()),row.size());
    }
    return out?0:2;
}
