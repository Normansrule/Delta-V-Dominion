#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "DVGameState.generated.h"

UENUM(BlueprintType)
enum class EDVMissionPhase : uint8
{
	InProgress,
	Success,
	Failure
};

/** Operation stages: clear the garrison, plant charges on the target, hold until they blow, extract. */
UENUM(BlueprintType)
enum class EDVMissionStage : uint8
{
	Clear,
	Sabotage,
	Capture,	// hold a point for a few seconds (Breakwater: the dock control key)
	Defend,
	Extract
};

/** One row of the after-action report. */
USTRUCT(BlueprintType)
struct FDVAfterActionLine
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString Name;
	UPROPERTY(BlueprintReadOnly) FString Rank;
	UPROPERTY(BlueprintReadOnly) int32 Kills = 0;
	UPROPERTY(BlueprintReadOnly) bool bKIA = false;
	UPROPERTY(BlueprintReadOnly) bool bWounded = false;
	UPROPERTY(BlueprintReadOnly) bool bPromoted = false;
};

/** Local-only radio subtitle (filled by a multicast). */
struct FDVRadioLine
{
	FString Speaker;
	FString Text;
	double Time = 0.0;
};

/** One challenge on this operation, as shown on the HUD and the after-action report. */
USTRUCT(BlueprintType)
struct FDVChallengeLine
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString Id;
	UPROPERTY(BlueprintReadOnly) FString Name;
	UPROPERTY(BlueprintReadOnly) int32 Requisition = 0;
	UPROPERTY(BlueprintReadOnly) int32 XP = 0;
	UPROPERTY(BlueprintReadOnly) bool bMet = false;
};

/** Local-only kill feed entry (filled by a multicast, never replicated as state). */
struct FDVKillFeedEntry
{
	FString Killer;
	FString Victim;
	bool bFriendlyLoss = false;
	double Time = 0.0;
};

/**
 * Mission state everyone sees: objective, enemy count, phase and the after-action report.
 * Written only by ADVGameMode on the server; replicated to co-op clients for their HUDs.
 */
UCLASS()
class DELTAVDOMINION_API ADVGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	ADVGameState();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") EDVMissionPhase Phase = EDVMissionPhase::InProgress;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FString MissionName;
	/** Flying home: 0 on the ground, 1 a Raven is carrying the squad up to the Kestrel, 2 landed aboard,
	 *  3 leaving the Kestrel for the Lattice (see ADVDeparture), 4 dropping in to an operation (see ADVDescent). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") uint8 Ascent = 0;
	/** Server time the departing Raven's Lattice jump began (the white-out), or 0. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float JumpTime = 0.f;
	/** Points of interest on this operation (see ADVPointOfInterest). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 IntelFound = 0;
	/** Hunt missions: the warden to kill (marked on the HUD). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") TObjectPtr<class ADVSoldierCharacter> HuntTarget;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 IntelTotal = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 SurvivorsFound = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 SurvivorsTotal = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") TArray<FDVChallengeLine> ChallengeLines;

	/** Server -> everyone: requisition for every player's own profile (earned in play only). */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastRequisition(int32 Amount, const FString& Reason);
	/** Server -> everyone: a challenge met; each player's profile pays it (in full the first time). */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastChallenge(const FString& Id, const FString& Name, int32 Requisition, int32 XP);

	/** Server time the descent began: the arrival white-out fades from here. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float ArrivalTime = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FString ObjectiveText;
	/** Title card lines, e.g. "Tharsis Ridge, Mars" / "Day 3 of the Uprising". */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FString MissionLocation;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FString MissionSubtitle;
	/** Server time when the Kestrel's orbital strike is charged again. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float OrbitalReadyTime = 0.f;
	/** Server times when the supply drop and the Raven strafing run can be called again. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float SupplyReadyTime = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float StrafeReadyTime = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bMultiStage = false;
	/** Ironstride: the objective is the walker's power couplings (see ADVWalker). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bWalkerOp = false;
	/** Restrained rules of engagement (Brasshaven): civilians on the streets, no orbital fire or strafing runs. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bRestrained = false;
	/** Brasshaven: the objective is the Steamheart's pressure manifold (see ADVPressureManifold). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bManifoldOp = false;
	/** Non-lethal rules (Hollyhock Vale): rifles fire foam, nothing falls from the sky, and hurting a villager twice ends it. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bNonLethal = false;
	/** Hollyhock Vale: windpumps to fix, then puffbots to herd (see DVHollyhock.h). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bValeOp = false;
	/** Neon Verge: relay masts to hack, then the courier to catch (see DVNeonVerge.h). ValeDone/ValeTotal count the relays. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") bool bHackOp = false;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 ValeDone = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 ValeTotal = 0;

	/** Lanterns and fireworks over Location (Hollyhock's festival). */
	UFUNCTION(NetMulticast, Unreliable)
	void MulticastFirework(FVector_NetQuantize Location, FLinearColor Color);
	/** Civilians Delta fired on or caught in a blast this operation. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 CiviliansHurt = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") EDVMissionStage Stage = EDVMissionStage::Clear;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FVector_NetQuantize ObjectiveLocation;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") FVector_NetQuantize ExtractLocation;
	/** 0..1 for the current stage (charges planted, hold timer, Raven inbound). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float StageProgress = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float StageEndTime = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 EnemiesTotal = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") int32 EnemiesRemaining = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") TArray<FDVAfterActionLine> AfterAction;
	/** Server time the mission started / ended, for the mission clock. */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float MissionStartTime = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Mission") float MissionEndTime = 0.f;

	UFUNCTION(NetMulticast, Reliable)
	void MulticastKillFeed(const FString& Killer, const FString& Victim, bool bFriendlyLoss);

	UFUNCTION(NetMulticast, Reliable)
	void MulticastRadio(const FString& Speaker, const FString& Text);

	/** Server -> everyone: play a DVSound by name (Location zero = 2D). */
	/** Server -> everyone: Delta's standing with a faction changes (each player's profile records it). */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastReputation(uint8 Faction, int32 Delta, const FString& Reason);

	/** Something a Rook's Rest contract counts happened (DVContracts kind); every player's own contract hears it. */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastContractEvent(uint8 Kind);

	/** Every machine streams the Kestrel's hangar deck into the carrier hanging over this battlefield. */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastStreamHangar(FVector_NetQuantize Location, float Yaw);
	bool IsHangarReady() const;

	UFUNCTION() void OnHangarShown();
	UPROPERTY() TObjectPtr<class ULevelStreamingDynamic> HangarLevel;

	UFUNCTION(NetMulticast, Unreliable)
	void MulticastSound(FName Sound, FVector_NetQuantize Location, float Volume, uint8 Range);

	virtual void BeginPlay() override;

	/** Cosmetics for an incoming orbital strike: target beam now, impact after Delay. */
	UFUNCTION(NetMulticast, Reliable)
	void MulticastOrbitalStrike(FVector_NetQuantize Location, float Delay);

	const TArray<FDVKillFeedEntry>& GetKillFeed() const { return KillFeed; }
	const TArray<FDVRadioLine>& GetRadio() const { return Radio; }
	bool GetPendingStrike(FVector& OutLocation, double& OutImpactTime) const;

private:
	void PlayOrbitalImpact(FVector Location);

	// Hard references so the packaged game cooks these.
	UPROPERTY() TObjectPtr<class UStaticMesh> BeamMesh;
	UPROPERTY() TObjectPtr<class UStaticMesh> SphereMesh;
	UPROPERTY() TObjectPtr<class UMaterialInterface> BeamMaterial;
	UPROPERTY() TObjectPtr<class UNiagaraSystem> ExplosionFX;

	TArray<FDVKillFeedEntry> KillFeed;
	TArray<FDVRadioLine> Radio;
	FVector PendingStrikeLocation = FVector::ZeroVector;
	double PendingStrikeImpactTime = -1.0;
};
