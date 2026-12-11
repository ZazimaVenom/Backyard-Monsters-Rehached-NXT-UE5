#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

// Join the art on the client after reading the native gameplay catalogue.
// No account, server, RPC, construction or collision data is read or modified.
namespace BYMRehatchedBuildings
{
    inline bool Attach(const FString& ContentRoot, const TSharedPtr<FJsonObject>& Catalog, bool bBoard)
    {
        FString Text;
        TSharedPtr<FJsonObject> Art;
        if (!Catalog || !FFileHelper::LoadFileToString(Text, *FPaths::Combine(ContentRoot, TEXT("Data/rehatched-buildings.json")))
            || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Art) || !Art) return false;
        for (const TCHAR* Realm : { TEXT("buildings"), TEXT("infernoBuildings") })
        {
            const TSharedPtr<FJsonObject>* Table = nullptr;
            const TArray<TSharedPtr<FJsonValue>>* Entries = nullptr;
            if (!Art->TryGetObjectField(Realm, Table) || !Table || !Table->IsValid()
                || !Catalog->TryGetArrayField(Realm, Entries) || !Entries) return false;
            for (const auto& Entry : *Entries)
            {
                if (!Entry || Entry->Type != EJson::Object) return false;
                const auto Definition = Entry->AsObject();
                double Id = 0.;
                const TArray<TSharedPtr<FJsonValue>> *Levels = nullptr, *Skins = nullptr;
                if (!Definition || !Definition->TryGetNumberField(TEXT("id"), Id)
                    || !Definition->TryGetArrayField(TEXT("levels"), Levels) || !Levels) return false;
                // The source reserves five unused IDs on the surface.
                if (Levels->IsEmpty() || (Id >= 122. && Id <= 126.)) continue;
                if (!(*Table)->TryGetArrayField(FString::FromInt(static_cast<int32>(Id)), Skins)
                    || !Skins || Skins->Num() != Levels->Num()) return false;
                for (int32 Index = 0; Index < Levels->Num(); ++Index)
                {
                    const auto& LevelValue = (*Levels)[Index];
                    const auto& SkinValue = (*Skins)[Index];
                    if (!LevelValue || !SkinValue || LevelValue->Type != EJson::Object || SkinValue->Type != EJson::Object) return false;
                    const auto Level = LevelValue->AsObject();
                    const auto Skin = SkinValue->AsObject();
                    const TSharedPtr<FJsonObject>* Composite = nullptr;
                    FString Texture;
                    if (!Level || !Skin || !Skin->TryGetObjectField(TEXT("composite"), Composite)
                        || !Composite || !Composite->IsValid() || !(*Composite)->TryGetStringField(TEXT("texture"), Texture)
                        || Texture.IsEmpty()) return false;
                    if (bBoard) Level->SetObjectField(TEXT("rehatched"), Skin);
                    else
                    {
                        Level->SetStringField(TEXT("compositeTexture"), Texture);
                        if (Index == 0)
                        {
                            // The local table supplies a dedicated 3:4 faceplate when
                            // a legacy record has no card. Keep square thumbnails
                            // independent from menu art for the compact UI.
                            FString Card;
                            if (!Definition->TryGetStringField(TEXT("menuTexture"), Card) || Card.IsEmpty())
                            {
                                if (!Skin->TryGetStringField(TEXT("menuTexture"), Card) || Card.IsEmpty())
                                    Card = Texture;
                                Definition->SetStringField(TEXT("menuTexture"), Card);
                            }
                            FString Thumbnail;
                            if (!Definition->TryGetStringField(TEXT("thumbnailTexture"), Thumbnail) || Thumbnail.IsEmpty())
                                Definition->SetStringField(TEXT("thumbnailTexture"), Texture);
                        }
                    }
                }
            }
        }
        return true;
    }
}
