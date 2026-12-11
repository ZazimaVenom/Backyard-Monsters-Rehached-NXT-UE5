#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

// Map markers describe the site's visible strength. No changes are made to
// captured buildings, player experience, template contents or site identity.
namespace BYMRehatchedMapArt
{
    inline FString SitePath(const FString& Base, int32 Kind, const TSharedPtr<FJsonObject>& Cell)
    {
        if (!Cell || Base.IsEmpty()) return Base;
        double Level = 0., Damage = 0., Tribe = 0.;
        bool Destroyed = false;
        if (Kind == 1)
        {
            Cell->TryGetBoolField(TEXT("isDestroyed"), Destroyed);
            if (!Cell->TryGetNumberField(TEXT("damagePercent"), Damage))
                Cell->TryGetNumberField(TEXT("destructionPercent"), Damage);
            if (Destroyed || Damage >= 100.) return TEXT("worldmap/icons/wild_core_destroyed.png");
            if (Damage > 0.) return TEXT("worldmap/icons/wild_core_damaged.png");
            Cell->TryGetNumberField(TEXT("tribeIndex"), Tribe);
            if (Tribe == 1.) return TEXT("worldmap/icons/wild_kozu.png");
            if (Tribe == 2.) return TEXT("worldmap/icons/wild_abunakki.png");
            if (Tribe == 3.) return TEXT("worldmap/icons/wild_dreadnaught.png");
            return Base;
        }
        if (Kind < 102 || Kind > 104 || !Cell->TryGetNumberField(TEXT("level"), Level)) return Base;
        // Strongholds span 30/40/50. Each pair of adjacent defender levels
        // shares a template tier. Outpost appearance follows its production band.
        int32 Tier = 1;
        if (Kind == 103) Tier = Level >= 50. ? 3 : Level >= 40. ? 2 : 1;
        else if (Kind == 104) Tier = Level >= 45. ? 5 : Level >= 35. ? 4 : Level >= 25. ? 3 : Level >= 15. ? 2 : 1;
        else Tier = Level >= 50. ? 5 : Level >= 40. ? 4 : Level >= 30. ? 3 : Level >= 20. ? 2 : 1;
        if (Tier == 1 || !Base.EndsWith(TEXT(".png"))) return Base;
        return FString::Printf(TEXT("%s_t%d.png"), *Base.Left(Base.Len() - 4), Tier);
    }
}
