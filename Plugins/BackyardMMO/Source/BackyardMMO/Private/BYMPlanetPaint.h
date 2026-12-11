#pragma once

#include "BYMPlanetProjection.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/RenderingCommon.h"
#include "Rendering/SlateRenderer.h"
#include "Rendering/SlateResourceHandle.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateBrush.h"

namespace BYMPlanet
{
    // Transformed triangles keep the disc, its lighting and the horizon
    // texture in Slate's own clipping/DPI space. No render target or scene capture.
    struct FMesh
    {
        const FGeometry& Geometry;
        FSlateWindowElementList& Elements;
        FLinearColor Tint;
        TArray<FSlateVertex> Vertices;
        TArray<SlateIndex> Indices;
        // The HUD keeps brush addresses stable. Re-resolve once per distinct
        // texture per paint, allowing the editor to reimport between frames.
        TMap<const FSlateBrush*, FSlateResourceHandle> Handles;

        FMesh(const FGeometry& InGeometry, FSlateWindowElementList& InElements, const FLinearColor& InTint)
            : Geometry(InGeometry), Elements(InElements), Tint(InTint) {}

        void Vertex(const FVector2D& P, const FLinearColor& Color, double U = .5, double V = .5)
        {
            Vertices.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(
                Geometry.GetAccumulatedRenderTransform(), FVector2f(P), FVector2f(float(U),float(V)),
                (Color * Tint).ToFColor(true), FColor::White));
        }

        void Quad(int32 A, int32 B, int32 C, int32 D)
        {
            Indices.Add(SlateIndex(A)); Indices.Add(SlateIndex(B)); Indices.Add(SlateIndex(C));
            Indices.Add(SlateIndex(A)); Indices.Add(SlateIndex(C)); Indices.Add(SlateIndex(D));
        }

        void Flush(int32 Layer, const FSlateBrush* Brush = nullptr)
        {
            if (Indices.IsEmpty()) return;
            FSlateRenderer* SlateRenderer = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetRenderer() : nullptr;
            if (SlateRenderer)
            {
                if (!Brush) Brush = FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
                if (!Handles.Contains(Brush))
                    Handles.Add(Brush, SlateRenderer->GetResourceHandle(*Brush, FVector2f(1.f,1.f), 1.f));
                FSlateDrawElement::MakeCustomVerts(Elements, Layer, Handles.FindChecked(Brush),
                    Vertices, Indices, nullptr, 0, 0, ESlateDrawEffect::None);
            }
            Vertices.Reset();
            Indices.Reset();
        }

        void Band(const FVector2D& P, const FVector2D& Radius, double Inner, double Outer,
            FLinearColor Start, FLinearColor End, int32 Steps = 128, double Angle = 0.)
        {
            const double C = std::cos(Angle), S = std::sin(Angle);
            for (int32 I=0; I<=Steps; ++I)
            {
                const double A=4.*HalfPi*I/Steps, X=std::cos(A)*Radius.X, Y=std::sin(A)*Radius.Y;
                const FVector2D Direction(X*C-Y*S, Y*C+X*S);
                const int32 N=Vertices.Num();
                Vertex(P+Direction*Inner,Start);
                Vertex(P+Direction*Outer,End);
                if (I) Quad(N-2,N-1,N+1,N);
            }
        }

        void Glow(const FVector2D& P, double W, double H, FLinearColor Color, int32 Steps = 36, double Angle = 0.)
        {
            FLinearColor Clear = Color;
            Clear.A = 0.f;
            Band(P,FVector2D(W,H),0.,1.,Color,Clear,Steps,Angle);
        }

        // One affine registration for both the complete horizon and the detail
        // crop. Keep these image coordinates separate from gameplay projection.
        static FVector2D SurfacePoint(const FView& View, double U, double V)
        {
            return View.Pivot+FVector2D(View.Radius.X*(U-.498)/.491, View.Radius.Y*(V-.497)/.449);
        }

        // The close texture is the centre 3/7 of the same 7x painting. The
        // outer 1/32 of each edge fades onto the full image on wide displays.
        // A sparse grid is sufficient because the UV transform is affine.
        void CloseSurface(const FView& View, const FSlateBrush* Detail, float Blend, int32 Layer)
        {
            if (!Detail || Blend<=0.f) return;
            constexpr double Stops[]={0.,1./96.,2./96.,3./96.,93./96.,94./96.,95./96.,1.};
            constexpr int32 Side=UE_ARRAY_COUNT(Stops);
            for(int32 J=0; J<Side; ++J)
            {
                for(int32 I=0; I<Side; ++I)
                {
                    const double U=Stops[I], V=Stops[J];
                    const double Edge=FMath::Min(FMath::Min(U,1.-U),FMath::Min(V,1.-V));
                    const float Alpha=Blend*float(Smooth(Edge*32.));
                    const int32 N=Vertices.Num();
                    Vertex(SurfacePoint(View,(2.+3.*U)/7.,(2.+3.*V)/7.),FLinearColor(1.f,1.f,1.f,Alpha),U,V);
                    if(I&&J) Quad(N-Side-1,N-Side,N,N-1);
                }
            }
            Flush(Layer,Detail);
        }

        // Register the painted horizon to the same ellipse used by Project and
        // Unproject. The 7840x5015 plate has no cell art or labels. Edge alpha
        // lets the animated star field extend through narrow and ultrawide views.
        void Surface(const FView& View, const FSlateBrush* Landscape, int32 Layer)
        {
            if (!Landscape)
            {
                Band(View.Pivot,View.Radius,0.,1.,FLinearColor(.48f,.8f,.03f),FLinearColor(.17f,.52f,.02f),192);
                Flush(Layer);
                return;
            }
            constexpr int32 Columns=96, Rows=48;
            constexpr double OriginX=.498, OriginY=.497, RadiusX=.491, RadiusY=.449;
            for (int32 J=0; J<=Rows; ++J)
            {
                for (int32 I=0; I<=Columns; ++I)
                {
                    const double U=double(I)/Columns, V=double(J)/Rows;
                    const double X=(U-OriginX)/RadiusX, Y=(V-OriginY)/RadiusY;
                    const double R=std::sqrt(X*X+Y*Y);
                    const double Edge=FMath::Min(FMath::Min(U,1.-U),FMath::Min(V,1.-V));
                    const double Feather=FMath::Clamp(.006+.36*(R-1.018),.006,.09);
                    const float Alpha=float(Smooth(Edge/Feather));
                    const int32 N=Vertices.Num();
                    Vertex(SurfacePoint(View,U,V),
                        FLinearColor(1.f,1.f,1.f,Alpha),U,V);
                    if (I && J) Quad(N-Columns-2,N-Columns-1,N,N-1);
                }
            }
            Flush(Layer,Landscape);
        }

        void Sky(const FView& View, const FVector2D& Size, const FVector2D& Center, double Time, int32 Layer)
        {
            const FLinearColor Night(.002f,.0015f,.032f), Dusk(.009f,.003f,.074f);
            Vertex(FVector2D(0,0),Night); Vertex(FVector2D(Size.X,0),Night);
            Vertex(Size,Dusk); Vertex(FVector2D(0,Size.Y),Dusk);
            Quad(0,1,2,3);
            Glow(FVector2D(.73*Size.X,.31*Size.Y),.55*Size.X,.25*Size.Y,FLinearColor(.055f,.012f,.26f,.42f),64,-.22);
            Glow(FVector2D(.15*Size.X,.22*Size.Y),.40*Size.X,.27*Size.Y,FLinearColor(.025f,.019f,.18f,.5f));
            for (int32 I=1; I<=185; ++I)
            {
                const double Parallax = .001 + (I%3)*.0015;
                const double X=I*.754877666-Center.X*Parallax/Size.X+Time*.0004;
                const double Y=I*.569840291-Center.Y*Parallax/Size.Y;
                const FVector2D P((X-std::floor(X))*Size.X,(Y-std::floor(Y))*Size.Y);
                const float Pulse=float(.57+.32*std::sin(Time*(.8+.13*(I%7))+I*23.));
                const double R=.75+(I%5)*.24;
                Glow(P,R,R,FLinearColor(.7f,.87f,1.f,Pulse),6);
                if (I%17==0)
                {
                    Glow(P,5.,.8,FLinearColor(.45f,.74f,1.f,Pulse*.6f),4);
                    Glow(P,.8,4.,FLinearColor(.75f,.89f,1.f,Pulse*.8f),4);
                }
            }
            const double Streak=std::fmod(Time+5.,13.);
            if(Streak<1.25)
            {
                const double T=Streak/1.25;
                const FVector2D P(Size.X*(.92-.25*T),Size.Y*(.025+.12*T));
                const float Fade=float(std::sin(T*2.*HalfPi));
                Glow(P,Size.X*.044,1.4,FLinearColor(.55f,.79f,1.f,.52f*Fade),8,-.25);
                Glow(P,4.,3.,FLinearColor(.84f,.93f,1.f,Fade),10);
            }
            Band(View.Pivot,View.Radius,.995,1.115,FLinearColor(.12f,.43f,1.f,.32f),FLinearColor(.05f,.18f,.65f,0.),192);
            Band(View.Pivot,View.Radius,.995,1.029,FLinearColor(.34f,.79f,1.f,.9f),FLinearColor(.1f,.48f,1.f,0.),192);
            Flush(Layer);
        }

        void Atmosphere(const FView& View, double Time, int32 Layer)
        {
            // Keep the ray origin on the single upper-left sunrise.
            const FVector2D Sun=View.Pivot-FVector2D(View.Radius.X*.555,View.Radius.Y*.814);
            const double R=View.Radius.Y*(.96+.04*std::sin(Time*1.2));
            Glow(Sun,.265*R,.252*R,FLinearColor(1.f,.59f,.038f,.24f),48);
            Glow(Sun,.31*R,.011*R,FLinearColor(1.f,.87f,.45f,.58f),32,-.19);
            // Only draw very high twinkles over space, never over live sites.
            for (int32 I=0; I<24; ++I)
            {
                const double A=I*2.4, D=1.046+.029*(I%7);
                const FVector2D P=View.Pivot+FVector2D(View.Radius.X*D*std::cos(A),View.Radius.Y*D*std::sin(A));
                const float Strength=float(std::pow(.5+.5*std::sin(Time*1.41+I*2.41),5.));
                Glow(P,6.,.95,FLinearColor(.47f,.97f,1.f,Strength*.83f),6);
                Glow(P,.9,5.,FLinearColor(.96f,.91f,1.f,Strength*.92f),6);
            }
            Flush(Layer);
        }
    };
}
