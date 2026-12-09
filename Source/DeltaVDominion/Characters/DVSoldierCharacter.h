#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "GenericTeamAgentInterface.h"
#include "Net/DVRateLimiter.h"
#include "Core/DVProfileSubsystem.h"
#include "DVSoldierCharacter.generated.h"

class UCameraComponent;
class USkeletalMeshComponent;
class USkeletalMesh;
class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UAbilitySystemComponent;
class UGameplayAbility;
class UDVAttributeSet;
class UDVCommandComponent;
class UDVCharacterMovementComponent;
class UDVWeaponData;
class ADVWeaponBase;
class UInputMappingContext;
class UInputAction;
class UAnimMontage;
struct FInputActionValue;
struct FDVSoldierRecord;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FDVOnSoldierDied, ADVSoldierCharacter*, Soldier);

/**
 * The soldier used by the player, AI squadmates, co-op players and enemies alike.
 *
 * - First-person camera + arms mesh for the local player, full body for everyone else.
 * - GAS: owns its AbilitySystemComponent (so AI and co-op takeover keep state with the pawn).
 * - Weighty movement: sprint/ADS speeds predicted through the movement component, crouch, lean.
 * - Optional link to a persistent roster record (RosterId). When a linked soldier dies, the
 *   game mode reports them KIA to the roster.
 */
UCLASS()
class DELTAVDOMINION_API ADVSoldierCharacter : public ACharacter, public IAbilitySystemInterface, public IGenericTeamAgentInterface
{
	GENERATED_BODY()

public:
	float StrideLeft = 0.f;

	/** Frag grenades carried (refilled by supply caches and drops). */
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Soldier") int32 Grenades = 3;
	static constexpr int32 MaxGrenades = 3;
	UFUNCTION(Server, Reliable) void ServerThrowGrenade(FVector_NetQuantizeNormal Direction);
	double LastGrenadeTime = -100.0;

	/** Re-reads DVControls into the mapping context (after a rebind on the controls screen). */
	void ApplyControlBindings();

	ADVSoldierCharacter(const FObjectInitializer& ObjectInitializer);

	// AActor / APawn
	virtual void BeginPlay() override;
	virtual void Destroyed() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;
	virtual void OnRep_Controller() override;
	virtual void OnRep_PlayerState() override;
	virtual void NotifyControllerChanged() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual FVector GetPawnViewLocation() const override;

	// IAbilitySystemInterface
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	// IGenericTeamAgentInterface
	virtual void SetGenericTeamId(const FGenericTeamId& NewTeamId) override;
	virtual FGenericTeamId GetGenericTeamId() const override { return FGenericTeamId(TeamId); }
	virtual ETeamAttitude::Type GetTeamAttitudeTowards(const AActor& Other) const override;

	// --- Roster -------------------------------------------------------------
	/** Server: bind this pawn to a persistent soldier and apply their stats. */
	void ApplyRosterRecord(const FDVSoldierRecord& Record);

	UFUNCTION(BlueprintPure, Category = "Soldier") FGuid GetRosterId() const { return RosterId; }
	UFUNCTION(BlueprintPure, Category = "Soldier") FString GetSoldierName() const { return SoldierName; }
	void SetSoldierName(const FString& Name) { SoldierName = Name; }

	// --- Combat -------------------------------------------------------------
	UFUNCTION(BlueprintPure, Category = "Soldier") ADVWeaponBase* GetCurrentWeapon() const { return CurrentWeapon; }
	// Two weapon slots (v0.40): the one in your hands and one on your back. 1 and 2 pick, the mouse wheel swaps.
	// The weapon actor stays the same; a swap re-arms it with the other profile and the rounds that one had left.
	const UDVWeaponData* GetHolsteredWeapon() const { return HolsteredWeapon; }
	int32 GetActiveSlot() const { return ActiveSlot; }
	double GetLastSwapTime() const { return LastSwapTime; }
	void SelectWeaponSlot(int32 Slot);
	UFUNCTION(Server, Reliable) void ServerSwapWeapon();
	/** Server: swap the carried weapon's profile (armoury), with a full magazine and reserve. */
	void EquipWeaponData(UDVWeaponData* Data);
	/** Dev/captures: wear cast model Index (0-3) of this soldier's side now. */
	void DevWearCast(int32 Index);
	void DevFocus() { Input_Focus(); }
	void DevSight() { Input_Sight(); }
	void DevSlam() { ServerEmberSlam(); }
	UFUNCTION(BlueprintPure, Category = "Soldier") bool IsAiming() const { return bIsAiming; }
	UFUNCTION(BlueprintPure, Category = "Soldier") bool IsDead() const { return bIsDead; }
	/** Down, not dead: bleeding out until a squadmate revives them (Accord soldiers only). */
	UFUNCTION(BlueprintPure, Category = "Soldier") bool IsDowned() const { return bDowned; }
	bool IsOutOfAction() const { return bIsDead || bDowned; }

	/** Stealth: Hearthbound sentries start unaware; the alarm (seeing you, being shot at) flips this for good. */
	bool IsAlerted() const { return bAlerted; }
	void SetAlerted(bool bOn) { bAlerted = bOn; }
	float GetMaxHealthValue() const;
	/** In the harbour (or any map with a DV_Water plane): floating and swimming. */
	bool IsSwimming() const { return bInWater; }
	/** An unaware hostile right behind you, if any (for the takedown prompt). */
	ADVSoldierCharacter* FindTakedownTarget() const;
	UFUNCTION(Server, Reliable) void ServerTakedown(ADVSoldierCharacter* Victim);

	/** Cosmetics for movement abilities (called by the movement component on the owning client and server). */
	void OnThrusterBoost();
	void OnSlideStarted();
	float GetBoostCharges() const;
	/** Ember (v0.49): 0..100 heat; focus is on while time is slowed. */
	float GetEmberHeat() const { return EmberHeat; }
	bool IsEmberFocused() const { return bEmberFocus; }
	bool IsEmberSight() const { return bEmberSight; }
	virtual void Landed(const FHitResult& Hit) override;
	static constexpr float EmberFocusCost = 40.f;
	static constexpr float EmberFocusLimit = 60.f;
	float GetMaxBoostCharges() const;

	/** The commander's customised look (replicated; applied over the team paint). */
	UFUNCTION(Server, Reliable) void ServerSetLook(const FDVLook& NewLook);
	/** The commander's level (perks are applied on the server from it). */
	UFUNCTION(Server, Reliable) void ServerSetCommanderLevel(int32 Level);
	int32 GetCommanderLevel() const { return CommanderLevel; }
	/** Show the whole body (head included) for the locker mirror view. */
	void SetShowFullBody(bool bShow);
	float GetBleedOutRemaining() const;
	float GetReviveProgress() const { return ReviveProgress; }
	/** Server: a player holding Z next to this soldier (AI squadmates revive automatically). */
	void SetReviveHeld(bool bHeld) { bReviveHeld = bHeld; }
	bool IsReviveHeld() const { return bReviveHeld; }

	static constexpr float BleedOutSeconds = 30.f;
	static constexpr float ReviveSeconds = 4.f;
	static constexpr float ReviveRange = 190.f;
	/** Extra damage a downed soldier can take before they are finished off. */
	static constexpr float DownedHealth = 60.f;
	UFUNCTION(BlueprintPure, Category = "Soldier") float GetLean() const { return LeanAmount; }
	UFUNCTION(BlueprintPure, Category = "Soldier") float GetHealth() const;
	UFUNCTION(BlueprintPure, Category = "Soldier") float GetSuppression() const;
	UDVAttributeSet* GetAttributeSet() const { return AttributeSet; }
	/** Dev/tests only (DVCasualty): killed outright, as if by enemy fire. */
	void DevKill() { Die(nullptr); }
	UDVCommandComponent* GetCommandComponent() const { return CommandComponent; }
	USkeletalMeshComponent* GetFirstPersonMesh() const { return FirstPersonMesh; }
	UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera; }

	/** Attempts one activation of the fire ability (also used by AI). Auto-reloads on empty. */
	UFUNCTION(BlueprintCallable, Category = "Soldier") bool TryFire();
	UFUNCTION(BlueprintCallable, Category = "Soldier") bool TryReload();

	/** Local: AI and input both route aiming through here; replicates via movement flags. */
	UFUNCTION(BlueprintCallable, Category = "Soldier") void SetAiming(bool bAim);
	UFUNCTION(BlueprintCallable, Category = "Soldier") void SetSprinting(bool bSprint);
	/** -1 (left) .. 1 (right). */
	UFUNCTION(BlueprintCallable, Category = "Soldier") void SetLean(float Amount);

	void ApplyRecoil(const FVector2D& Kick);
	void PlayWeaponMontage(UAnimMontage* Montage);

	UPROPERTY(BlueprintAssignable) FDVOnSoldierDied OnDied;

	// --- Tuning ---------------------------------------------------------------
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Weapon") TObjectPtr<UDVWeaponData> DefaultWeapon;
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Weapon") TSubclassOf<ADVWeaponBase> WeaponClass;
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Abilities") TArray<TSubclassOf<UGameplayAbility>> DefaultAbilities;
	UPROPERTY(EditAnywhere, Replicated, Category = "Soldier|Team") uint8 TeamId = 1;
	/** Brasshaven's clockwork constables: brass-painted, and they wind down instead of dying (Guild property, not scrap). */
	UPROPERTY(EditAnywhere, Replicated, Category = "Soldier|Team") bool bClockwork = false;
	/** Hollyhock Vale's Static-touched helper bots: pastel, panicking, and calmed (foamed still) instead of destroyed. */
	UPROPERTY(EditAnywhere, Replicated, Category = "Soldier|Team") bool bHelperBot = false;
	/** Machines that stop rather than die: they slump in place and are collected later. */
	bool StopsInsteadOfDying() const { return bClockwork || bHelperBot; }
	/** Body used for non-player teams (the Hearthbound). Falls back to Mesh when unset. */
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Appearance") TObjectPtr<USkeletalMesh> HostileBodyMesh;
	/** Armour paint and visor glow per team (mannequin "Paint Tint" / emissive). */
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Appearance") FLinearColor FriendlyPaint = FLinearColor(0.16f, 0.2f, 0.13f);
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Appearance") FLinearColor HostilePaint = FLinearColor(0.03f, 0.03f, 0.035f);
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Camera") float DefaultFOV = 90.f;
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Camera") float LookSensitivity = 0.4f;
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Camera") float LeanAngle = 12.f;
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Camera") float LeanOffset = 35.f;
	/** Suppression lost per second when not under fire. */
	UPROPERTY(EditDefaultsOnly, Category = "Soldier|Combat") float SuppressionDecayPerSecond = 15.f;

	// --- Input (assign assets in a Blueprint child, or leave empty to use built-in defaults) ---
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputMappingContext> DefaultMappingContext;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> MoveAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> LookAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> JumpAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> FireAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> AimAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> ReloadAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> SprintAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> CrouchAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> DashAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> LeanLeftAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> LeanRightAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> OrderMoveAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> OrderHoldAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> OrderRegroupAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> OrderSuppressAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> OrderFlankAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> MeleeAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> GrenadeAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> FocusAction;
	UPROPERTY(EditDefaultsOnly, Category = "Input") TObjectPtr<UInputAction> SightAction;
	UPROPERTY() TObjectPtr<UInputAction> PrimaryAction;
	UPROPERTY() TObjectPtr<UInputAction> SecondaryAction;
	UPROPERTY() TObjectPtr<UInputAction> SwapAction;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<UCameraComponent> FirstPersonCamera;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<USkeletalMeshComponent> FirstPersonMesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<UAbilitySystemComponent> AbilitySystemComponent;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<UDVCommandComponent> CommandComponent;
	/** Grey-box body shown until a skeletal Mesh is assigned, tinted by team (blue = friendly, red = Hearthbound). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<UStaticMeshComponent> PlaceholderBody;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components") TObjectPtr<UStaticMeshComponent> PlaceholderVisor;
	/** Armour kit-bashed onto the skeleton (see DVArmourKit): helmet, plates, pack, pads. Built per faction. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> ArmourParts;
	UPROPERTY() TObjectPtr<UStaticMesh> ArmourBox;
	UPROPERTY() TObjectPtr<UStaticMesh> ArmourSphere;
	UPROPERTY() TObjectPtr<UStaticMesh> ArmourCylinder;
	UPROPERTY() TObjectPtr<UMaterialInterface> ArmourMaterial;
	// The gear library (v0.41, Scripts/build_gear.py): bevelled and curved kit shapes and the fabric/metal material.
	UPROPERTY() TObjectPtr<UMaterialInterface> GearMaterial;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> GearMeshes;	// Box, Pouch, Plate, Helmet, Cyl, Wedge, Visor, Ball
	// The cast (v0.44, Scripts/build_characters.py): finished, welded, skinned characters on the UE5 skeleton.
	// Marines: rifleman, medic, radio, gunner. War-frames: trooper, hunter, breacher, sentinel.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> CastMarines;
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> CastFrames;
	/** This soldier's role or model (0-3), from their name, so they keep it between missions. */
	int32 CastVariant() const;
	void SetCastOptics(bool bOn);
	/** The baked character this soldier wears, or null (constables, helper-bots, or a build without the cast). */
	USkeletalMesh* CastMesh() const;
	FString ArmourKey;	// style + paint + body the current kit was built for
	void BuildArmour(const FLinearColor& Paint);
	UPROPERTY() TObjectPtr<UDVAttributeSet> AttributeSet;

	UPROPERTY(ReplicatedUsing = OnRep_CurrentWeapon) TObjectPtr<ADVWeaponBase> CurrentWeapon;
	UPROPERTY(Replicated) TObjectPtr<UDVWeaponData> HolsteredWeapon;
	UPROPERTY(ReplicatedUsing = OnRep_ActiveSlot) int32 ActiveSlot = 0;
	UFUNCTION() void OnRep_ActiveSlot();
	int32 HolsteredMag = -1;		// server: rounds the holstered weapon had left (-1 = a fresh one)
	int32 HolsteredReserve = -1;
	double LastSwapTime = -100.0;
	/** Gives a player their secondary: the Halberd breacher, or the Kite SMG if the breacher is already in hand. */
	void PickSecondary();
	UPROPERTY(Replicated) FGuid RosterId;
	UPROPERTY(Replicated) FString SoldierName;
	UPROPERTY(Replicated) bool bIsAiming = false;
	UPROPERTY(Replicated) float LeanAmount = 0.f;
	UPROPERTY(ReplicatedUsing = OnRep_IsDead) bool bIsDead = false;
	UPROPERTY(ReplicatedUsing = OnRep_Downed) bool bDowned = false;
	UPROPERTY(Replicated) bool bAlerted = false;
	bool bInWater = false;
	float WaterZ = -1.e9f;
	bool bWaterChecked = false;
	void TickWater(float DeltaSeconds);
	UPROPERTY(ReplicatedUsing = OnRep_Look) FDVLook Look;
	UPROPERTY(ReplicatedUsing = OnRep_CommanderLevel) int32 CommanderLevel = 0;
	UPROPERTY() TObjectPtr<USkeletalMesh> DefaultBodyMesh;
	bool bShowFullBody = false;
	UPROPERTY(Replicated) float BleedOutEndTime = 0.f;
	UPROPERTY(Replicated) float ReviveProgress = 0.f;
	bool bReviveHeld = false;
	TWeakObjectPtr<AActor> DownedBy;

	UFUNCTION() void OnRep_CurrentWeapon();
	UFUNCTION() void OnRep_IsDead();
	UFUNCTION() void OnRep_Downed();
	UFUNCTION() void OnRep_Look();
	UFUNCTION() void OnRep_CommanderLevel();

	UFUNCTION(Server, Unreliable) void ServerSetLean(float Amount);

private:
	void InitAbilitySystem();
	void GrantDefaultAbilities();
	void SpawnDefaultWeapon();
	void HandleOutOfHealth(AActor* DamageInstigator, AActor* DamageCauser);
	void Die(AActor* DamageInstigator);
	void EnterDowned(AActor* DamageInstigator);
	void Revive();
	void TickDowned(float DeltaSeconds);
	void EnterRagdoll();
	/** Clockwork: the spring runs down; it slumps where it stands, optics dark, and stays there. */
	void WindDown();
	void SetupPlaceholderBody();
	void ApplyTeamAppearance();
	/** Local player sees their own body (head hidden) instead of floating arms. */
	void UpdateFirstPersonBody();
	void CreateFallbackInput();
	UDVCharacterMovementComponent* GetDVMovement() const;

	// Input handlers
	void Input_Move(const FInputActionValue& Value);
	void Input_Look(const FInputActionValue& Value);
	void Input_Jump();
	void Input_Dash();
	void Input_FireStarted();
	void Input_FireCompleted();
	// Hold or toggle, as the settings screen says (v0.41).
	void Input_AimStarted();
	void Input_AimCompleted();
	void Input_SprintStarted();
	void Input_SprintCompleted();
	void Input_Crouch();
	void Input_Reload() { TryReload(); }
	void Input_LeanLeft() { SetLean(LeanAmount < -0.5f ? 0.f : -1.f); }
	void Input_LeanRight() { if (bIsAiming || LeanAmount > 0.5f) { SetLean(LeanAmount > 0.5f ? 0.f : 1.f); } }	// shares E with "use": leans only while aiming
	void Input_Melee();
	void Input_Grenade();
	/** Ember focus (v0.49): two seconds of slowed time for a single-player commander; the Ember heats with each use. */
	void Input_Focus();
	/** Ember sight (v0.50): six seconds of seeing CINDER's signal, every frame and drone marked through walls. */
	void Input_Sight();
	bool bEmberSight = false;
	double EmberSightEnd = 0.0;
	/** Ember slam (v0.50): crouch in mid-air, high enough, to crash down with a shockwave. */
	UFUNCTION(Server, Reliable) void ServerEmberSlam();
	UFUNCTION(NetMulticast, Unreliable) void MulticastSlamImpact(FVector_NetQuantize Where);
	bool bSlamming = false;
	float SlamFrom = 0.f;
	void TickEmber(float DeltaSeconds);
	void EndEmberFocus();
	float EmberHeat = 0.f;
	bool bEmberFocus = false;
	double EmberFocusEnd = 0.0;
	double EmberLastReal = 0.0;
	void Input_Primary() { SelectWeaponSlot(0); }
	void Input_Secondary() { SelectWeaponSlot(1); }
	void Input_Swap() { SelectWeaponSlot(1 - ActiveSlot); }
	void Input_OrderMove();
	void Input_OrderHold();
	void Input_OrderRegroup();
	void Input_OrderSuppress();
	void Input_OrderFlank();

	bool bAbilitiesGranted = false;
	bool bFireHeld = false;
	int32 BurstShotsRemaining = 0;
	float CurrentLeanVisual = 0.f;
	FVector CameraBaseOffset = FVector::ZeroVector;
	FDVRateLimiter LeanRpcLimiter{ 10.f, 10.f };
};
