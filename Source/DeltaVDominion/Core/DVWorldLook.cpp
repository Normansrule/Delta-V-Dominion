#include "Core/DVWorldLook.h"
#include "Core/DVWeather.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

namespace DVWorldLookData
{
	UMaterialParameterCollection* Collection()
	{
		static TWeakObjectPtr<UMaterialParameterCollection> MPC;
		if (!MPC.IsValid())
		{
			MPC = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Environment/Surfaces/MPC_DVWorld.MPC_DVWorld"));
		}
		return MPC.Get();
	}
}

ADVWorldLook::ADVWorldLook()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	bReplicates = false;
}

void ADVWorldLook::BeginPlay()
{
	Super::BeginPlay();
	if (UMaterialParameterCollection* MPC = DVWorldLookData::Collection())
	{
		UKismetMaterialLibrary::SetVectorParameterValue(this, MPC, TEXT("DustColor"), DustColor);
		UKismetMaterialLibrary::SetScalarParameterValue(this, MPC, TEXT("Dust"), Dust);
	}
	Push(Wet, Snow);
}

void ADVWorldLook::EndPlay(const EEndPlayReason::Type Reason)
{
	Clear(this);
	Super::EndPlay(Reason);
}

void ADVWorldLook::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	float WetNow = Wet, SnowNow = Snow;
	if (const ADVWeather* Weather = ADVWeather::Find(GetWorld()))
	{
		const float S = Weather->GetStrength();
		const FString& Front = Weather->FrontName;
		if (Front.Contains(TEXT("Rain")) || Front.Contains(TEXT("Monsoon")) || Front.Contains(TEXT("squall")))
		{
			WetNow = FMath::Max(WetNow, FMath::Min(1.f, Wet + 0.75f * S));
		}
		else if (Front.Contains(TEXT("Blizzard")) || Front.Contains(TEXT("Ice")))
		{
			SnowNow = FMath::Min(1.f, Snow + 0.3f * S);
		}
	}
	// Ground dries and snow settles slowly, so the coat lags the front a little.
	const float Step = DeltaSeconds * 0.08f;
	const float W = ShownWet < 0.f ? WetNow : FMath::FInterpConstantTo(ShownWet, WetNow, 1.f, Step);
	const float Sn = ShownSnow < 0.f ? SnowNow : FMath::FInterpConstantTo(ShownSnow, SnowNow, 1.f, Step);
	if (!FMath::IsNearlyEqual(W, ShownWet, 0.002f) || !FMath::IsNearlyEqual(Sn, ShownSnow, 0.002f))
	{
		Push(W, Sn);
	}
}

void ADVWorldLook::Push(float WetNow, float SnowNow) const
{
	if (UMaterialParameterCollection* MPC = DVWorldLookData::Collection())
	{
		UKismetMaterialLibrary::SetScalarParameterValue(const_cast<ADVWorldLook*>(this), MPC, TEXT("Wet"), WetNow);
		UKismetMaterialLibrary::SetScalarParameterValue(const_cast<ADVWorldLook*>(this), MPC, TEXT("Snow"), SnowNow);
	}
	const_cast<ADVWorldLook*>(this)->ShownWet = WetNow;
	const_cast<ADVWorldLook*>(this)->ShownSnow = SnowNow;
}

void ADVWorldLook::Clear(UObject* WorldContext)
{
	if (UMaterialParameterCollection* MPC = DVWorldLookData::Collection())
	{
		for (const TCHAR* Name : { TEXT("Dust"), TEXT("Snow"), TEXT("Wet") })
		{
			UKismetMaterialLibrary::SetScalarParameterValue(WorldContext, MPC, Name, 0.f);
		}
	}
}
