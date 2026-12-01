#include "Core/DVFrontierSite.h"
#include "Core/DVGameMode.h"
#include "Characters/DVSoldierCharacter.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

ADVFrontierSite::ADVFrontierSite()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;		// the HUD marks every site, however far away
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ADVFrontierSite::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ADVFrontierSite, bSecured);
	DOREPLIFETIME(ADVFrontierSite, Garrison);
	DOREPLIFETIME(ADVFrontierSite, Remaining);
}

void ADVFrontierSite::BeginPlay()
{
	Super::BeginPlay();
	if (!HasAuthority())
	{
		return;
	}
	// The garrison: every frontier-tagged hostile within reach of the site.
	for (TActorIterator<ADVSoldierCharacter> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("DV_Frontier")) && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) < Radius)
		{
			Members.Add(*It);
		}
	}
	Garrison = Remaining = Members.Num();
	GetWorldTimerManager().SetTimer(CheckTimer, this, &ADVFrontierSite::Check, 1.f, true, 2.f);
}

void ADVFrontierSite::Check()
{
	int32 Alive = 0;
	for (const TWeakObjectPtr<ADVSoldierCharacter>& M : Members)
	{
		Alive += M.IsValid() && !M->IsDead() ? 1 : 0;
	}
	Remaining = Alive;
	if (Alive == 0 && !bSecured)
	{
		bSecured = true;
		GetWorldTimerManager().ClearTimer(CheckTimer);
		if (ADVGameMode* GM = GetWorld()->GetAuthGameMode<ADVGameMode>())
		{
			GM->OnFrontierSecured(this);
		}
	}
}
