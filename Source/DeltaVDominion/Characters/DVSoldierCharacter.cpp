#include "Characters/DVSoldierCharacter.h"
#include "Core/DVControls.h"
#include "Characters/DVArmourKit.h"
#include "Combat/DVGrenade.h"
#include "Characters/DVCharacterMovementComponent.h"
#include "Characters/DVCommandComponent.h"
#include "Characters/DVSquadAIController.h"
#include "Combat/DVAttributeSet.h"
#include "Combat/DVWeaponBase.h"
#include "Core/DVSettings.h"
#include "Combat/DVWeaponData.h"
#include "Core/DVPlayerController.h"
#include "Core/DVFx.h"
#include "Kismet/GameplayStatics.h"
#include "Combat/DVLoadouts.h"
#include "AIController.h"
#include "EngineUtils.h"
#include "Combat/DVGA_FireWeapon.h"
#include "Combat/DVGA_Reload.h"
#include "Core/DVGameMode.h"
#include "Core/DVRosterTypes.h"
#include "Core/DVRosterSubsystem.h"
#include "DeltaVDominion.h"
#include "DVGameplayTags.h"

#include "AbilitySystemComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Animation/AnimInstance.h"
#include "GameFramework/PlayerController.h"
#include "Engine/LocalPlayer.h"
#include "Net/UnrealNetwork.h"

ADVSoldierCharacter::ADVSoldierCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UDVCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 92.f);
	bUseControllerRotationYaw = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	// Eye height of the mannequin body, slightly forward so the hidden head never clips the view.
	FirstPersonCamera->SetRelativeLocation(FVector(14.f, 0.f, 70.f));
	FirstPersonCamera->bUsePawnControlRotation = true;
	FirstPersonCamera->SetFieldOfView(DefaultFOV);

	FirstPersonMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("FirstPersonMesh"));
	FirstPersonMesh->SetupAttachment(FirstPersonCamera);
	FirstPersonMesh->SetOnlyOwnerSee(true);
	FirstPersonMesh->bCastDynamicShadow = false;
	FirstPersonMesh->CastShadow = false;
	FirstPersonMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FirstPersonMesh->SetRelativeLocation(FVector(-30.f, 0.f, -150.f));

	GetMesh()->SetOwnerNoSee(true);
	GetMesh()->SetCollisionResponseToChannel(DV_TRACE_WEAPON, ECR_Block);

	// Default soldier body: the UE5 mannequin with rifle locomotion and aim offset. Blueprints can swap in real art.
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MannyMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> QuinnMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> RifleAnim(TEXT("/Game/Variant_Shooter/Anims/ABP_TP_Rifle"));
	if (MannyMesh.Succeeded())
	{
		GetMesh()->SetSkeletalMeshAsset(MannyMesh.Object);
		GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -92.f), FRotator(0.f, -90.f, 0.f));
	}
	if (RifleAnim.Succeeded())
	{
		GetMesh()->SetAnimInstanceClass(RifleAnim.Class);
	}
	HostileBodyMesh = QuinnMesh.Object;
	DefaultBodyMesh = MannyMesh.Object;
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	// Grey-box stand-in so the game is playable before character art exists. Hidden in BeginPlay once a Mesh is set.
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	// Created by Scripts/build_bootcamp_map.py; exposes Color / Emissive parameters.
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GreyBoxMat(TEXT("/Game/Dev/M_GreyBox.M_GreyBox"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> KitBox(TEXT("/Game/LevelPrototyping/Meshes/SM_ChamferCube.SM_ChamferCube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> KitCylinder(TEXT("/Game/LevelPrototyping/Meshes/SM_Cylinder.SM_Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> KitSphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	ArmourBox = KitBox.Object;
	ArmourCylinder = KitCylinder.Object;
	ArmourSphere = KitSphere.Object;
	ArmourMaterial = GreyBoxMat.Object;
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GearMat(TEXT("/Game/Characters/Gear/M_DVGear_v2.M_DVGear_v2"));
	GearMaterial = GearMat.Object;
	{
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> M0(TEXT("/Game/Characters/Cast/SKM_DV_Marine_Rifleman.SKM_DV_Marine_Rifleman"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> M1(TEXT("/Game/Characters/Cast/SKM_DV_Marine_Medic.SKM_DV_Marine_Medic"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> M2(TEXT("/Game/Characters/Cast/SKM_DV_Marine_Radio.SKM_DV_Marine_Radio"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> M3(TEXT("/Game/Characters/Cast/SKM_DV_Marine_Gunner.SKM_DV_Marine_Gunner"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> F0(TEXT("/Game/Characters/Cast/SKM_DV_Frame_Trooper.SKM_DV_Frame_Trooper"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> F1(TEXT("/Game/Characters/Cast/SKM_DV_Frame_Hunter.SKM_DV_Frame_Hunter"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> F2(TEXT("/Game/Characters/Cast/SKM_DV_Frame_Breacher.SKM_DV_Frame_Breacher"));
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> F3(TEXT("/Game/Characters/Cast/SKM_DV_Frame_Sentinel.SKM_DV_Frame_Sentinel"));
		if (M0.Object && M1.Object && M2.Object && M3.Object) { CastMarines = { M0.Object, M1.Object, M2.Object, M3.Object }; }
		if (F0.Object && F1.Object && F2.Object && F3.Object) { CastFrames = { F0.Object, F1.Object, F2.Object, F3.Object }; }
	}
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G0(TEXT("/Game/Characters/Gear/SM_Gear_Box.SM_Gear_Box"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G1(TEXT("/Game/Characters/Gear/SM_Gear_Pouch.SM_Gear_Pouch"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G2(TEXT("/Game/Characters/Gear/SM_Gear_Plate.SM_Gear_Plate"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G3(TEXT("/Game/Characters/Gear/SM_Gear_Helmet.SM_Gear_Helmet"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G4(TEXT("/Game/Characters/Gear/SM_Gear_Cyl.SM_Gear_Cyl"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G5(TEXT("/Game/Characters/Gear/SM_Gear_Wedge.SM_Gear_Wedge"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G6(TEXT("/Game/Characters/Gear/SM_Gear_Visor.SM_Gear_Visor"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G7(TEXT("/Game/Characters/Gear/SM_Gear_Ball.SM_Gear_Ball"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G8(TEXT("/Game/Characters/Gear/SM_Gear_Torso.SM_Gear_Torso"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G9(TEXT("/Game/Characters/Gear/SM_Gear_Limb.SM_Gear_Limb"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G10(TEXT("/Game/Characters/Gear/SM_Gear_Dome.SM_Gear_Dome"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> G11(TEXT("/Game/Characters/Gear/SM_Gear_Helm.SM_Gear_Helm"));
		GearMeshes = { G0.Object, G1.Object, G2.Object, G3.Object, G4.Object, G5.Object, G6.Object, G7.Object, G8.Object, G9.Object, G10.Object, G11.Object };
	}

	PlaceholderBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderBody"));
	PlaceholderBody->SetupAttachment(GetCapsuleComponent());
	PlaceholderBody->SetStaticMesh(CylinderMesh.Object);
	PlaceholderBody->SetMaterial(0, GreyBoxMat.Object);
	PlaceholderBody->SetRelativeScale3D(FVector(0.62f, 0.62f, 1.8f));
	PlaceholderBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PlaceholderBody->SetOwnerNoSee(true);

	PlaceholderVisor = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderVisor"));
	PlaceholderVisor->SetupAttachment(GetCapsuleComponent());
	PlaceholderVisor->SetStaticMesh(CubeMesh.Object);
	PlaceholderVisor->SetMaterial(0, GreyBoxMat.Object);
	PlaceholderVisor->SetRelativeLocation(FVector(26.f, 0.f, 62.f));
	PlaceholderVisor->SetRelativeScale3D(FVector(0.15f, 0.4f, 0.12f));
	PlaceholderVisor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PlaceholderVisor->SetOwnerNoSee(true);

	AbilitySystemComponent = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	AbilitySystemComponent->SetIsReplicated(true);
	AbilitySystemComponent->SetReplicationMode(EGameplayEffectReplicationMode::Mixed);

	AttributeSet = CreateDefaultSubobject<UDVAttributeSet>(TEXT("AttributeSet"));
	CommandComponent = CreateDefaultSubobject<UDVCommandComponent>(TEXT("Command"));

	DefaultAbilities = { UDVGA_FireWeapon::StaticClass(), UDVGA_Reload::StaticClass() };
	WeaponClass = ADVWeaponBase::StaticClass();

	AIControllerClass = ADVSquadAIController::StaticClass();
	// Placed enemies get an AI brain automatically; the game mode spawns brains for squadmates.
	AutoPossessAI = EAutoPossessAI::PlacedInWorld;
}

void ADVSoldierCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ADVSoldierCharacter, CurrentWeapon);
	DOREPLIFETIME(ADVSoldierCharacter, HolsteredWeapon);
	DOREPLIFETIME(ADVSoldierCharacter, ActiveSlot);
	DOREPLIFETIME(ADVSoldierCharacter, Grenades);
	DOREPLIFETIME(ADVSoldierCharacter, RosterId);
	DOREPLIFETIME(ADVSoldierCharacter, SoldierName);
	DOREPLIFETIME(ADVSoldierCharacter, TeamId);
	DOREPLIFETIME(ADVSoldierCharacter, bClockwork);
	DOREPLIFETIME(ADVSoldierCharacter, bHelperBot);
	DOREPLIFETIME(ADVSoldierCharacter, bIsDead);
	DOREPLIFETIME(ADVSoldierCharacter, bDowned);
	DOREPLIFETIME(ADVSoldierCharacter, Look);
	DOREPLIFETIME(ADVSoldierCharacter, bAlerted);
	DOREPLIFETIME(ADVSoldierCharacter, CommanderLevel);
	DOREPLIFETIME(ADVSoldierCharacter, BleedOutEndTime);
	DOREPLIFETIME(ADVSoldierCharacter, ReviveProgress);
	DOREPLIFETIME_CONDITION(ADVSoldierCharacter, bIsAiming, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ADVSoldierCharacter, LeanAmount, COND_SkipOwner);
}

void ADVSoldierCharacter::BeginPlay()
{
	Super::BeginPlay();

	CameraBaseOffset = FirstPersonCamera->GetRelativeLocation();

	// With a physics asset, bullets resolve against per-bone bodies (headshots); otherwise the capsule takes hits.
	const bool bHasPhysicsBodies = GetMesh()->GetSkeletalMeshAsset() && GetMesh()->GetPhysicsAsset();
	GetCapsuleComponent()->SetCollisionResponseToChannel(DV_TRACE_WEAPON, bHasPhysicsBodies ? ECR_Ignore : ECR_Block);
	FirstPersonCamera->SetFieldOfView(DefaultFOV);
	SetupPlaceholderBody();
	InitAbilitySystem();

	if (HasAuthority())
	{
		GrantDefaultAbilities();
		SpawnDefaultWeapon();
		AttributeSet->OnOutOfHealth.AddUObject(this, &ADVSoldierCharacter::HandleOutOfHealth);
	}
}

int32 ADVSoldierCharacter::CastVariant() const
{
	return int32(GetTypeHash(SoldierName.IsEmpty() ? GetName() : SoldierName) % 4u);
}

void ADVSoldierCharacter::DevWearCast(int32 Index)
{
	const TArray<TObjectPtr<USkeletalMesh>>& Set = TeamId == 1 ? CastMarines : CastFrames;
	if (Set.IsValidIndex(Index) && Set[Index])
	{
		GetMesh()->SetSkeletalMeshAsset(Set[Index]);
		SetCastOptics(!bIsDead);
	}
}

USkeletalMesh* ADVSoldierCharacter::CastMesh() const
{
	if (TeamId == 1)
	{
		return CastMarines.Num() == 4 ? CastMarines[CastVariant()].Get() : nullptr;
	}
	if (bHelperBot || bClockwork)
	{
		return nullptr;
	}
	return CastFrames.Num() == 4 ? CastFrames[CastVariant()].Get() : nullptr;
}

void ADVSoldierCharacter::ApplyTeamAppearance()
{
	// v0.44: marines and war-frames wear their finished character; the paint goes on the uniform and kit slots, and
	// no kit is bolted on. Constables and helper-bots keep the kit-bashed look.
	if (USkeletalMesh* CastBody = CastMesh())
	{
		if (GetMesh()->GetSkeletalMeshAsset() != CastBody)
		{
			GetMesh()->SetSkeletalMeshAsset(CastBody);
		}
		for (UStaticMeshComponent* P : ArmourParts)
		{
			if (P)
			{
				P->DestroyComponent();
			}
		}
		ArmourParts.Reset();
		ArmourKey.Reset();
		if (TeamId == 1)
		{
			const FLinearColor Paint = Look.bSet ? UDVProfileSubsystem::PaintColor(Look.Paint) : FriendlyPaint;
			for (int32 Slot = 0; Slot < 2; ++Slot)
			{
				if (UMaterialInstanceDynamic* Mat = GetMesh()->CreateAndSetMaterialInstanceDynamic(Slot))
				{
					Mat->SetVectorParameterValue(TEXT("Color"), Paint * (Slot == 0 ? 0.9f : 0.85f));
				}
			}
		}
		SetCastOptics(!bIsDead);
		UpdateFirstPersonBody();
		if (TeamId != 1 && HasAuthority() && SoldierName.IsEmpty())
		{
			SoldierName = FString::Printf(TEXT("Warden-%03d"), FMath::RandRange(100, 999));
		}
		return;
	}
	if (TeamId != 1 && HostileBodyMesh && GetMesh()->GetSkeletalMeshAsset() != HostileBodyMesh)
	{
		GetMesh()->SetSkeletalMeshAsset(HostileBodyMesh);
	}
	const bool bFriendly = TeamId == 1;
	if (bFriendly && Look.bSet)
	{
		USkeletalMesh* Wanted = Look.Body == 1 ? HostileBodyMesh.Get() : DefaultBodyMesh.Get();
		if (Wanted && GetMesh()->GetSkeletalMeshAsset() != Wanted)
		{
			GetMesh()->SetSkeletalMeshAsset(Wanted);
		}
	}
	// v0.41: the body itself wears the gear material (camouflage fatigues, a robot's endoskeleton) when it's built.
	const EDVArmourStyle BodyStyle = TeamId == 1 ? EDVArmourStyle::Marine : bHelperBot ? EDVArmourStyle::Helper : bClockwork ? EDVArmourStyle::Clockwork : EDVArmourStyle::WarFrame;
	const bool bSkinned = DVArmour::SkinBody(GetMesh(), BodyStyle, bFriendly && Look.bSet ? UDVProfileSubsystem::PaintColor(Look.Paint) : FriendlyPaint, GearMaterial);
	for (int32 i = 0; i < (bSkinned ? 0 : GetMesh()->GetNumMaterials()); ++i)
	{
		if (UMaterialInstanceDynamic* Mat = GetMesh()->CreateAndSetMaterialInstanceDynamic(i))
		{
			if (bFriendly && Look.bSet)
			{
				Mat->SetVectorParameterValue(TEXT("Paint Tint"), UDVProfileSubsystem::PaintColor(Look.Paint) * 0.35f);	// the undersuit; the paint goes on the plates
				Mat->SetVectorParameterValue(TEXT("LogoTint"), UDVProfileSubsystem::OpticsColor(Look.Optics));
				Mat->SetScalarParameterValue(TEXT("MetalPaintMetallic"), 0.35f);
				Mat->SetScalarParameterValue(TEXT("MetalPaintRoughness"), 0.45f);
				Mat->SetScalarParameterValue(TEXT("EmissivePower"), 14.f);
				continue;
			}
			if (!bFriendly && bHelperBot)
			{
				// Nana Bramble's helpers: sage-green enamel, rosy optics. Foamed still, the optics go dark and soft.
				Mat->SetVectorParameterValue(TEXT("Paint Tint"), FLinearColor(0.3f, 0.55f, 0.42f));
				Mat->SetVectorParameterValue(TEXT("LogoTint"), FLinearColor(1.f, 0.42f, 0.7f));
				Mat->SetScalarParameterValue(TEXT("MetalPaintMetallic"), 0.15f);
				Mat->SetScalarParameterValue(TEXT("MetalPaintRoughness"), 0.55f);
				Mat->SetScalarParameterValue(TEXT("EmissivePower"), bIsDead ? 0.f : 12.f);
				continue;
			}
			if (!bFriendly && bClockwork)
			{
				// Guild constables: polished brass plate, warm amber optics behind glass.
				Mat->SetVectorParameterValue(TEXT("Paint Tint"), FLinearColor(0.5f, 0.32f, 0.1f));
				Mat->SetVectorParameterValue(TEXT("LogoTint"), FLinearColor(1.f, 0.55f, 0.12f));
				Mat->SetScalarParameterValue(TEXT("MetalPaintMetallic"), 1.f);
				Mat->SetScalarParameterValue(TEXT("MetalPaintRoughness"), 0.3f);
				Mat->SetScalarParameterValue(TEXT("EmissivePower"), bIsDead ? 0.f : 16.f);
				continue;
			}
			// Accord marines: matte olive armour, cyan unit markings.
			// Hearthbound war-frames: black chrome chassis, hot red optics and seams.
			Mat->SetVectorParameterValue(TEXT("Paint Tint"), bFriendly ? FriendlyPaint * 0.35f : HostilePaint);
			Mat->SetVectorParameterValue(TEXT("LogoTint"), bFriendly ? FLinearColor(0.2f, 0.7f, 1.f) : FLinearColor(1.f, 0.08f, 0.02f));
			Mat->SetScalarParameterValue(TEXT("MetalPaintMetallic"), bFriendly ? 0.2f : 1.f);
			Mat->SetScalarParameterValue(TEXT("MetalPaintRoughness"), bFriendly ? 0.6f : 0.22f);
			Mat->SetScalarParameterValue(TEXT("EmissivePower"), bFriendly ? 4.f : 40.f);
		}
	}
	BuildArmour(bFriendly && Look.bSet ? UDVProfileSubsystem::PaintColor(Look.Paint) : FriendlyPaint);
	if (!bFriendly && HasAuthority() && SoldierName.IsEmpty())
	{
		static const TCHAR* HelperNames[] = { TEXT("Pip"), TEXT("Dumpling"), TEXT("Clover"), TEXT("Biscuit"), TEXT("Moss"), TEXT("Thimble"), TEXT("Nutmeg"), TEXT("Pebble") };
		SoldierName = bHelperBot ? FString::Printf(TEXT("Helper-bot %s"), HelperNames[FMath::RandRange(0, UE_ARRAY_COUNT(HelperNames) - 1)])
			: bClockwork ? FString::Printf(TEXT("Constable No. %d"), FMath::RandRange(100, 999))
			: FString::Printf(TEXT("Warden-%03d"), FMath::RandRange(100, 999));
	}
}

void ADVSoldierCharacter::BuildArmour(const FLinearColor& Paint)
{
	if (GetNetMode() == NM_DedicatedServer || !GetMesh()->GetSkeletalMeshAsset())
	{
		return;
	}
	const EDVArmourStyle Style = TeamId == 1 ? EDVArmourStyle::Marine : bHelperBot ? EDVArmourStyle::Helper : bClockwork ? EDVArmourStyle::Clockwork : EDVArmourStyle::WarFrame;
	const FString Key = FString::Printf(TEXT("%d|%s|%s|%s"), int32(Style), *Paint.ToString(), *GetNameSafe(GetMesh()->GetSkeletalMeshAsset()), *SoldierName);
	if (Key != ArmourKey)
	{
		ArmourKey = Key;
		TArray<UStaticMeshComponent*> Parts(ArmourParts);
		FDVArmourMeshes Meshes{ ArmourBox, ArmourSphere, ArmourCylinder, GearMaterial ? GearMaterial.Get() : ArmourMaterial.Get() };
		if (GearMaterial && GearMeshes.Num() == 12)
		{
			Meshes.GearBox = GearMeshes[0]; Meshes.Pouch = GearMeshes[1]; Meshes.Plate = GearMeshes[2]; Meshes.Helmet = GearMeshes[3];
			Meshes.Cyl = GearMeshes[4]; Meshes.Wedge = GearMeshes[5]; Meshes.Visor = GearMeshes[6]; Meshes.Ball = GearMeshes[7];
			Meshes.Torso = GearMeshes[8]; Meshes.Limb = GearMeshes[9]; Meshes.Dome = GearMeshes[10]; Meshes.Helm = GearMeshes[11];
		}
		// Roles (rifleman, medic, radio, gunner; trooper, hunter, breacher, sentinel) by name, so each soldier keeps theirs.
		const int32 Variant = int32(GetTypeHash(SoldierName.IsEmpty() ? GetName() : SoldierName) % 4u);
		DVArmour::Build(this, GetMesh(), Style, Paint, Meshes, Parts, false, Variant);
		ArmourParts = Parts;
		UpdateFirstPersonBody();
	}
	TArray<UStaticMeshComponent*> Parts(ArmourParts);
	DVArmour::SetOptics(Parts, !bIsDead);
}

void ADVSoldierCharacter::SetCastOptics(bool bOn)
{
	// The glow slots (the marines' visor readout and lights, the frames' optics and core) go dark when the wearer falls.
	for (int32 Slot = 0; Slot < GetMesh()->GetNumMaterials(); ++Slot)
	{
		const FName SlotName = GetMesh()->GetMaterialSlotNames().IsValidIndex(Slot) ? GetMesh()->GetMaterialSlotNames()[Slot] : NAME_None;
		if (!SlotName.ToString().Contains(TEXT("Glow")))
		{
			continue;
		}
		UMaterialInstanceDynamic* Mat = Cast<UMaterialInstanceDynamic>(GetMesh()->GetMaterial(Slot));
		if (!Mat)
		{
			Mat = GetMesh()->CreateAndSetMaterialInstanceDynamic(Slot);
		}
		if (Mat)
		{
			FLinearColor Color = FLinearColor::Black;
			Mat->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("Color")), Color);
			const float Strength = SlotName.ToString().Contains(TEXT("Cyan")) ? 6.f : SlotName.ToString().Contains(TEXT("Amber")) ? 18.f : 30.f;
			Mat->SetVectorParameterValue(TEXT("Emissive"), bOn ? Color * Strength : FLinearColor::Black);
		}
	}
}

void ADVSoldierCharacter::UpdateFirstPersonBody()
{
	const bool bFirstPerson = IsLocallyControlled() && IsPlayerControlled() && !bIsDead;
	if (!GetMesh()->GetSkeletalMeshAsset())
	{
		return;
	}
	GetMesh()->SetOwnerNoSee(false);
	FirstPersonMesh->SetVisibility(false);
	// The helmet and pauldrons would fill your own first-person view: you don't see them, everyone else does.
	for (UStaticMeshComponent* Part : ArmourParts)
	{
		if (Part && Part->ComponentHasTag(TEXT("DVHead")))
		{
			Part->SetOwnerNoSee(bFirstPerson && !bShowFullBody);
		}
	}
	if (bFirstPerson && !bShowFullBody)
	{
		GetMesh()->HideBoneByName(TEXT("neck_01"), EPhysBodyOp::PBO_None);
	}
	else
	{
		GetMesh()->UnHideBoneByName(TEXT("neck_01"));
	}
}

void ADVSoldierCharacter::SetupPlaceholderBody()
{
	if (GetMesh()->GetSkeletalMeshAsset())
	{
		ApplyTeamAppearance();
		UpdateFirstPersonBody();
		PlaceholderBody->DestroyComponent();
		PlaceholderVisor->DestroyComponent();
		PlaceholderBody = nullptr;
		PlaceholderVisor = nullptr;
		return;
	}

	const FLinearColor TeamColor = TeamId == 1 ? FLinearColor(0.15f, 0.35f, 0.9f) : FLinearColor(0.85f, 0.12f, 0.08f);
	if (UMaterialInstanceDynamic* BodyMat = PlaceholderBody->CreateAndSetMaterialInstanceDynamic(0))
	{
		BodyMat->SetVectorParameterValue(TEXT("Color"), TeamColor);
	}
	if (UMaterialInstanceDynamic* VisorMat = PlaceholderVisor->CreateAndSetMaterialInstanceDynamic(0))
	{
		VisorMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.9f, 0.75f, 0.1f));
		VisorMat->SetVectorParameterValue(TEXT("Emissive"), TeamColor * 4.f);
	}
}

void ADVSoldierCharacter::Destroyed()
{
	if (HasAuthority() && CurrentWeapon)
	{
		CurrentWeapon->Destroy();
	}
	Super::Destroyed();
}

// ---------------------------------------------------------------------------
// Possession / GAS
// ---------------------------------------------------------------------------

void ADVSoldierCharacter::InitAbilitySystem()
{
	AbilitySystemComponent->InitAbilityActorInfo(this, this);
}

void ADVSoldierCharacter::GrantDefaultAbilities()
{
	if (bAbilitiesGranted || !HasAuthority())
	{
		return;
	}
	for (const TSubclassOf<UGameplayAbility>& Ability : DefaultAbilities)
	{
		if (Ability)
		{
			AbilitySystemComponent->GiveAbility(FGameplayAbilitySpec(Ability, 1, INDEX_NONE, this));
		}
	}
	bAbilitiesGranted = true;
}

void ADVSoldierCharacter::SpawnDefaultWeapon()
{
	if (!WeaponClass || CurrentWeapon)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.Instigator = this;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	CurrentWeapon = GetWorld()->SpawnActor<ADVWeaponBase>(WeaponClass, GetActorTransform(), Params);
	if (CurrentWeapon)
	{
		// With no asset assigned the weapon uses UDVWeaponData's defaults (an M9 Bastion profile).
		CurrentWeapon->InitializeWeapon(DefaultWeapon);
	}
}

void ADVSoldierCharacter::EquipWeaponData(UDVWeaponData* Data)
{
	if (!HasAuthority())
	{
		return;
	}
	if (!CurrentWeapon)
	{
		SpawnDefaultWeapon();
	}
	if (CurrentWeapon)
	{
		CurrentWeapon->InitializeWeapon(Data);
	}
	if (IsPlayerControlled())
	{
		ActiveSlot = 0;
		PickSecondary();	// a new primary from the armoury: the secondary that complements it
	}
}

void ADVSoldierCharacter::PickSecondary()
{
	const UDVWeaponData* Primary = CurrentWeapon ? CurrentWeapon->GetData() : nullptr;
	UDVWeaponData* Breacher = DVLoadouts::Get(2);
	HolsteredWeapon = (Primary && Breacher && Primary->GetFName() == Breacher->GetFName()) ? DVLoadouts::Get(1) : Breacher;
	HolsteredMag = HolsteredReserve = -1;
}

void ADVSoldierCharacter::SelectWeaponSlot(int32 Slot)
{
	if (Slot == ActiveSlot || !HolsteredWeapon || bIsDead || bDowned || GetWorld()->GetTimeSeconds() - LastSwapTime < 0.35)
	{
		return;
	}
	LastSwapTime = GetWorld()->GetTimeSeconds();	// the HUD flashes the name, and firing waits out the swap
	DVSound::At(GetWorld(), TEXT("SW_ReloadIn"), GetActorLocation(), 0.5f);
	ServerSwapWeapon();
}

void ADVSoldierCharacter::ServerSwapWeapon_Implementation()
{
	if (!CurrentWeapon || !HolsteredWeapon || bIsDead || bDowned)
	{
		return;
	}
	AbilitySystemComponent->CancelAllAbilities();	// a reload in progress doesn't finish into the other weapon
	UDVWeaponData* Out = const_cast<UDVWeaponData*>(CurrentWeapon->GetData());
	const int32 OutMag = CurrentWeapon->GetAmmoInMag(), OutReserve = CurrentWeapon->GetReserveAmmo();
	CurrentWeapon->InitializeWeapon(HolsteredWeapon);
	if (HolsteredMag >= 0)
	{
		CurrentWeapon->SetAmmo(HolsteredMag, HolsteredReserve);
	}
	HolsteredWeapon = Out;
	HolsteredMag = OutMag;
	HolsteredReserve = OutReserve;
	ActiveSlot = 1 - ActiveSlot;
	LastSwapTime = GetWorld()->GetTimeSeconds();
}

void ADVSoldierCharacter::OnRep_ActiveSlot()
{
	LastSwapTime = GetWorld()->GetTimeSeconds();
}

void ADVSoldierCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);

	AbilitySystemComponent->RefreshAbilityActorInfo();
	GrantDefaultAbilities();

	if (ADVSquadAIController* AI = Cast<ADVSquadAIController>(NewController))
	{
		AI->SetGenericTeamId(FGenericTeamId(TeamId));
	}
	if (NewController && NewController->IsPlayerController() && !HolsteredWeapon)
	{
		PickSecondary();
	}
	if (CurrentWeapon)
	{
		CurrentWeapon->AttachToSoldier(this);
	}
}

void ADVSoldierCharacter::UnPossessed()
{
	Super::UnPossessed();
	SetAiming(false);
	SetSprinting(false);
	bFireHeld = false;
	BurstShotsRemaining = 0;
}

void ADVSoldierCharacter::OnRep_Controller()
{
	Super::OnRep_Controller();
	AbilitySystemComponent->RefreshAbilityActorInfo();
	if (CurrentWeapon)
	{
		CurrentWeapon->AttachToSoldier(this);
	}
}

void ADVSoldierCharacter::OnRep_PlayerState()
{
	Super::OnRep_PlayerState();
	AbilitySystemComponent->RefreshAbilityActorInfo();
}

void ADVSoldierCharacter::NotifyControllerChanged()
{
	Super::NotifyControllerChanged();
	UpdateFirstPersonBody();

	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (!DefaultMappingContext)
			{
				CreateFallbackInput();
			}
			Subsystem->AddMappingContext(DefaultMappingContext, 0);
		}
	}
}

UAbilitySystemComponent* ADVSoldierCharacter::GetAbilitySystemComponent() const
{
	return AbilitySystemComponent;
}

void ADVSoldierCharacter::OnRep_CurrentWeapon()
{
	if (CurrentWeapon)
	{
		CurrentWeapon->AttachToSoldier(this);
	}
}

FVector ADVSoldierCharacter::GetPawnViewLocation() const
{
	return FirstPersonCamera ? FirstPersonCamera->GetComponentLocation() : Super::GetPawnViewLocation();
}

UDVCharacterMovementComponent* ADVSoldierCharacter::GetDVMovement() const
{
	return Cast<UDVCharacterMovementComponent>(GetCharacterMovement());
}

// ---------------------------------------------------------------------------
// Teams
// ---------------------------------------------------------------------------

void ADVSoldierCharacter::SetGenericTeamId(const FGenericTeamId& NewTeamId)
{
	TeamId = NewTeamId.GetId();
	if (ADVSquadAIController* AI = Cast<ADVSquadAIController>(Controller))
	{
		AI->SetGenericTeamId(NewTeamId);
	}
}

ETeamAttitude::Type ADVSoldierCharacter::GetTeamAttitudeTowards(const AActor& Other) const
{
	if (const ADVSoldierCharacter* OtherSoldier = Cast<ADVSoldierCharacter>(&Other))
	{
		if (OtherSoldier->IsDead())
		{
			return ETeamAttitude::Neutral;
		}
	}

	const IGenericTeamAgentInterface* OtherAgent = Cast<const IGenericTeamAgentInterface>(&Other);
	if (!OtherAgent)
	{
		return ETeamAttitude::Neutral;
	}
	const FGenericTeamId OtherTeam = OtherAgent->GetGenericTeamId();
	if (OtherTeam == FGenericTeamId::NoTeam || TeamId == FGenericTeamId::NoTeam.GetId())
	{
		return ETeamAttitude::Neutral;
	}
	return OtherTeam.GetId() == TeamId ? ETeamAttitude::Friendly : ETeamAttitude::Hostile;
}

// ---------------------------------------------------------------------------
// Roster
// ---------------------------------------------------------------------------

void ADVSoldierCharacter::ApplyRosterRecord(const FDVSoldierRecord& Record)
{
	check(HasAuthority());
	RosterId = Record.Id;
	SoldierName = FString::Printf(TEXT("%s %s"), *UDVRosterSubsystem::RankToString(Record.Rank), *Record.GetDisplayName());
	AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetAccuracyAttribute(), Record.Accuracy);
	AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetMoraleAttribute(), Record.Morale);
}

// ---------------------------------------------------------------------------
// Combat
// ---------------------------------------------------------------------------

float ADVSoldierCharacter::GetHealth() const
{
	return AttributeSet ? AttributeSet->GetHealth() : 0.f;
}

float ADVSoldierCharacter::GetSuppression() const
{
	return AttributeSet ? AttributeSet->GetSuppression() : 0.f;
}

bool ADVSoldierCharacter::TryFire()
{
	if (bIsDead || bDowned || !CurrentWeapon)
	{
		return false;
	}
	if (GetWorld()->GetTimeSeconds() - LastSwapTime < 0.4)
	{
		return false;	// still bringing the other weapon up
	}
	if (CurrentWeapon->NeedsReload())
	{
		TryReload();
		return false;
	}
	if (UDVCharacterMovementComponent* Move = GetDVMovement(); Move && Move->bWantsToSprint)
	{
		SetSprinting(false);
	}
	return AbilitySystemComponent->TryActivateAbilitiesByTag(FGameplayTagContainer(DVTags::Ability_Weapon_Fire));
}

bool ADVSoldierCharacter::TryReload()
{
	if (bIsDead || bDowned)
	{
		return false;
	}
	return AbilitySystemComponent->TryActivateAbilitiesByTag(FGameplayTagContainer(DVTags::Ability_Weapon_Reload));
}

void ADVSoldierCharacter::SetAiming(bool bAim)
{
	bIsAiming = bAim && !bIsDead;
	if (UDVCharacterMovementComponent* Move = GetDVMovement())
	{
		Move->bWantsToAim = bIsAiming;
		if (bIsAiming)
		{
			Move->bWantsToSprint = false;
		}
	}
}

void ADVSoldierCharacter::SetSprinting(bool bSprint)
{
	if (UDVCharacterMovementComponent* Move = GetDVMovement())
	{
		Move->bWantsToSprint = bSprint && !bIsAiming;
	}
}

void ADVSoldierCharacter::SetLean(float Amount)
{
	LeanAmount = FMath::Clamp(Amount, -1.f, 1.f);
	if (!HasAuthority())
	{
		ServerSetLean(LeanAmount);
	}
}

void ADVSoldierCharacter::ServerSetLean_Implementation(float Amount)
{
	if (!LeanRpcLimiter.Consume(GetWorld()->GetTimeSeconds()))
	{
		return;
	}
	LeanAmount = FMath::Clamp(Amount, -1.f, 1.f);
}

void ADVSoldierCharacter::ApplyRecoil(const FVector2D& Kick)
{
	if (ADVPlayerController* Shaker = Cast<ADVPlayerController>(Controller))
	{
		Shaker->AddTrauma(FMath::Clamp(Kick.Size() * 0.05f, 0.f, 0.25f));	// the breacher thumps, the SMG barely buzzes
	}
	if (Controller)
	{
		FRotator Rot = Controller->GetControlRotation();
		Rot.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Rot.Pitch + Kick.X), -89.f, 89.f);
		Rot.Yaw += Kick.Y;
		Controller->SetControlRotation(Rot);
	}
}

void ADVSoldierCharacter::PlayWeaponMontage(UAnimMontage* Montage)
{
	if (!Montage)
	{
		return;
	}
	// The first-person view is the real body (see UpdateFirstPersonBody), so montages always play on it.
	USkeletalMeshComponent* TargetMesh = GetMesh()->GetSkeletalMeshAsset() ? GetMesh() : FirstPersonMesh.Get();
	if (UAnimInstance* Anim = TargetMesh ? TargetMesh->GetAnimInstance() : nullptr)
	{
		Anim->Montage_Play(Montage);
	}
}

void ADVSoldierCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	TickEmber(DeltaSeconds);

	// Camera shake from the controller's trauma (v0.42): smooth noise, scaled by trauma squared, draining over a second.
	if (ADVPlayerController* Shaker = IsLocallyControlled() ? Cast<ADVPlayerController>(Controller) : nullptr)
	{
		Shaker->Trauma = FMath::Max(0.f, Shaker->Trauma - DeltaSeconds * 1.3f);
		const float T = Shaker->Trauma * Shaker->Trauma;
		const float Time = GetWorld()->GetTimeSeconds() * 22.f;
		FirstPersonCamera->SetRelativeRotation(FRotator(FMath::PerlinNoise1D(Time) * 3.5f * T, FMath::PerlinNoise1D(Time + 37.f) * 3.f * T, FMath::PerlinNoise1D(Time + 71.f) * 4.f * T));
	}

	// Footsteps: a step every stride on the ground, four takes so it never repeats, quieter when crouched, louder at a
	// sprint. Played on every machine from replicated movement, so you hear the squad and the frames moving around you.
	if (GetNetMode() != NM_DedicatedServer && !bIsDead && GetCharacterMovement() && GetCharacterMovement()->IsMovingOnGround())
	{
		const float Speed = GetVelocity().Size2D();
		if (Speed > 120.f)
		{
			StrideLeft -= Speed * DeltaSeconds;
			if (StrideLeft <= 0.f)
			{
				StrideLeft = Speed > 500.f ? 190.f : 150.f;
				static const TCHAR* Steps[4] = { TEXT("SW_Footstep1"), TEXT("SW_Footstep2"), TEXT("SW_Footstep3"), TEXT("SW_Footstep4") };
				const float Volume = (bIsCrouched ? 0.18f : 0.45f) * FMath::Clamp(Speed / 450.f, 0.5f, 1.4f) * (IsLocallyControlled() ? 0.6f : 1.f);
				DVSound::At(GetWorld(), Steps[FMath::RandRange(0, 3)], GetActorLocation() - FVector(0.f, 0.f, 90.f), Volume, 0, 0.1f);
			}
		}
	}

	if (HasAuthority())
	{
		// Mirror predicted movement flags into replicated state for other clients' animation.
		if (const UDVCharacterMovementComponent* Move = GetDVMovement(); Move && !IsLocallyControlled())
		{
			bIsAiming = Move->bWantsToAim;
		}

		if (bDowned)
		{
			TickDowned(DeltaSeconds);
		}

		const float Suppression = AttributeSet->GetSuppression();
		if (Suppression > 0.f && !bIsDead)
		{
			AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetSuppressionAttribute(),
				FMath::Max(0.f, Suppression - SuppressionDecayPerSecond * DeltaSeconds));
		}
	}

	if (IsLocallyControlled() && IsPlayerControlled() && !bIsDead)
	{
		// Automatic and burst fire are driven from tick while the trigger is held.
		const UDVWeaponData* Data = CurrentWeapon ? CurrentWeapon->GetData() : nullptr;
		if (Data && ((bFireHeld && Data->FireMode == EDVFireMode::Auto) || BurstShotsRemaining > 0))
		{
			if (TryFire() && BurstShotsRemaining > 0)
			{
				--BurstShotsRemaining;
			}
		}

		// ADS field of view.
		const float BaseFOV = DVSettings::Get().FOV;	// the settings screen's field of view; aiming zooms in by the weapon's ratio
		const float TargetFOV = (bIsAiming && Data) ? Data->AdsFOV * BaseFOV / DefaultFOV : BaseFOV;
		FirstPersonCamera->SetFieldOfView(FMath::FInterpTo(FirstPersonCamera->FieldOfView, TargetFOV, DeltaSeconds, 14.f));
	}

	TickWater(DeltaSeconds);

	// Lean: side-step the camera (and arms) for peeking out of cover.
	CurrentLeanVisual = FMath::FInterpTo(CurrentLeanVisual, LeanAmount, DeltaSeconds, 10.f);
	FirstPersonCamera->SetRelativeLocation(CameraBaseOffset + FVector(0.f, CurrentLeanVisual * LeanOffset, -FMath::Abs(CurrentLeanVisual) * 4.f - (bDowned ? 45.f : 0.f)));
}

// ---------------------------------------------------------------------------
// Death
// ---------------------------------------------------------------------------

float ADVSoldierCharacter::GetBleedOutRemaining() const
{
	return bDowned ? FMath::Max(0.f, BleedOutEndTime - GetWorld()->GetTimeSeconds()) : 0.f;
}

void ADVSoldierCharacter::HandleOutOfHealth(AActor* DamageInstigator, AActor* DamageCauser)
{
	if (bIsDead || !HasAuthority())
	{
		return;
	}
	// Accord soldiers go down first; a downed soldier hit again (or a frame) dies.
	if (TeamId == 1 && !bDowned)
	{
		EnterDowned(DamageInstigator);
		return;
	}
	Die(DamageInstigator);
}

void ADVSoldierCharacter::EnterDowned(AActor* DamageInstigator)
{
	bDowned = true;
	DownedBy = DamageInstigator;
	BleedOutEndTime = GetWorld()->GetTimeSeconds() + BleedOutSeconds;
	ReviveProgress = 0.f;
	bReviveHeld = false;
	AbilitySystemComponent->CancelAllAbilities();
	AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetHealthAttribute(), DownedHealth);
	AttributeSet->ResetOutOfHealth();
	SetAiming(false);
	SetSprinting(false);
	if (AAIController* AI = Cast<AAIController>(GetController()))
	{
		AI->StopMovement();
	}
	if (ADVGameMode* GM = GetWorld()->GetAuthGameMode<ADVGameMode>())
	{
		GM->NotifySoldierDowned(this);
	}
	OnRep_Downed();
}

void ADVSoldierCharacter::TickDowned(float DeltaSeconds)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= BleedOutEndTime)
	{
		Die(DownedBy.Get());
		return;
	}
	// Anyone on our side kneeling next to us patches us up: AI squadmates automatically, players by holding Z.
	bool bBeingRevived = false;
	float ReviveRate = 1.f;
	for (TActorIterator<ADVSoldierCharacter> It(GetWorld()); It; ++It)
	{
		const ADVSoldierCharacter* Medic = *It;
		if (Medic == this || Medic->IsOutOfAction() || Medic->TeamId != TeamId || Medic->IsHidden()
			|| FVector::Dist(Medic->GetActorLocation(), GetActorLocation()) > ReviveRange)
		{
			continue;
		}
		if (!Medic->IsPlayerControlled() || Medic->IsReviveHeld())
		{
			bBeingRevived = true;
			ReviveRate = FMath::Max(ReviveRate, Medic->GetCommanderLevel() >= DVPerks::FieldMedic ? 1.8f : 1.f);
		}
	}
	ReviveProgress = bBeingRevived ? ReviveProgress + ReviveRate * DeltaSeconds / ReviveSeconds : FMath::Max(0.f, ReviveProgress - DeltaSeconds / ReviveSeconds);
	if (ReviveProgress >= 1.f)
	{
		Revive();
	}
}

void ADVSoldierCharacter::Revive()
{
	bDowned = false;
	ReviveProgress = 0.f;
	AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetHealthAttribute(), 35.f);
	AttributeSet->ResetOutOfHealth();
	if (ADVGameMode* GM = GetWorld()->GetAuthGameMode<ADVGameMode>())
	{
		GM->NotifySoldierRevived(this);
	}
	OnRep_Downed();
}

void ADVSoldierCharacter::OnRep_Downed()
{
	if (bIsDead)
	{
		return;
	}
	// Grey-box downed pose: knelt low, can't move or shoot, camera near the ground.
	if (bDowned)
	{
		Crouch();
		GetCharacterMovement()->DisableMovement();
		FirstPersonCamera->SetRelativeLocation(CameraBaseOffset - FVector(0.f, 0.f, 45.f));
		GetMesh()->SetRelativeRotation(FRotator(0.f, -90.f, -55.f));
	}
	else
	{
		UnCrouch();
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		FirstPersonCamera->SetRelativeLocation(CameraBaseOffset);
		GetMesh()->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	}
}

float ADVSoldierCharacter::GetMaxHealthValue() const
{
	return AttributeSet ? AttributeSet->GetMaxHealth() : 100.f;
}

void ADVSoldierCharacter::TickWater(float DeltaSeconds)
{
	if (!bWaterChecked)
	{
		bWaterChecked = true;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("DV_Water")))
			{
				WaterZ = It->GetActorLocation().Z;
				// The surface is a sight-blocker only (hoverbikes skim it); bodies and vehicles pass through.
				TArray<UPrimitiveComponent*> Prims;
				It->GetComponents(Prims);
				for (UPrimitiveComponent* Prim : Prims)
				{
					Prim->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
					Prim->SetCollisionResponseToAllChannels(ECR_Ignore);
					Prim->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				}
				break;
			}
		}

	}
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (WaterZ < -1.e8f || bIsDead || !Move || IsHidden())
	{
		return;
	}
	// Chest height under the surface means you are in the water: float up to it and swim slowly.
	const float Chest = GetActorLocation().Z + 20.f;
	// Hysteresis: you are in once your chest goes under, and out only once you are well clear of the surface.
	const bool bNowInWater = bInWater ? Chest < WaterZ + 70.f : Chest < WaterZ;
	if (bNowInWater != bInWater)
	{
		bInWater = bNowInWater;
		Move->GravityScale = bInWater ? 0.f : 1.f;
		Move->AirControl = bInWater ? 1.f : 0.25f;
		Move->MaxWalkSpeed = bInWater ? 260.f : 420.f;
		if (bInWater)
		{
			Move->SetMovementMode(MOVE_Falling);
			DVSound::At(GetWorld(), TEXT("SW_Slide"), GetActorLocation(), 0.8f, 0, 0.3f);	// the splash
		}
	}
	if (bInWater)
	{
		// Buoyancy toward floating with the head out, heavy drag, and swim speed capped.
		const float Depth = WaterZ - Chest;
		Move->Velocity.Z = FMath::FInterpTo(Move->Velocity.Z, FMath::Clamp(Depth * 3.f, -150.f, 220.f), DeltaSeconds, 4.f);
		const FVector Planar(Move->Velocity.X, Move->Velocity.Y, 0.f);
		if (Planar.Size() > 280.f)
		{
			Move->Velocity = FVector(Planar.GetSafeNormal().X * 280.f, Planar.GetSafeNormal().Y * 280.f, Move->Velocity.Z);
		}
		Move->AddInputVector(FVector::ZeroVector);
	}
}

ADVSoldierCharacter* ADVSoldierCharacter::FindTakedownTarget() const
{
	if (bIsDead || bDowned || bInWater)
	{
		return nullptr;
	}
	for (TActorIterator<ADVSoldierCharacter> It(GetWorld()); It; ++It)
	{
		ADVSoldierCharacter* Other = *It;
		if (Other == this || Other->TeamId == TeamId || Other->IsOutOfAction() || Other->IsAlerted())
		{
			continue;
		}
		const FVector To = Other->GetActorLocation() - GetActorLocation();
		// Close, and behind them: they are facing away from you.
		if (To.Size2D() < 190.f && FVector::DotProduct(Other->GetActorForwardVector(), To.GetSafeNormal2D()) > 0.3f)
		{
			return Other;
		}
	}
	return nullptr;
}

void ADVSoldierCharacter::ServerTakedown_Implementation(ADVSoldierCharacter* Victim)
{
	if (!Victim || Victim->IsOutOfAction() || Victim->IsAlerted() || FVector::Dist2D(Victim->GetActorLocation(), GetActorLocation()) > 260.f)
	{
		return;	// server re-checks reach and awareness
	}
	DVSound::At(GetWorld(), TEXT("SW_Takedown"), Victim->GetActorLocation(), 1.f, 0, 0.1f);
	DVFx::Flash(GetWorld(), Victim->GetActorLocation() + FVector(0.f, 0.f, 60.f), FLinearColor(0.3f, 0.6f, 1.f), 1200.f, 300.f, 0.08f);
	// A shock-blade to the reactor: the frame drops without a sound anyone else hears.
	DVCombat::ApplyDamage(this, Victim, 99999.f, false);
}

void ADVSoldierCharacter::Input_Focus()
{
	// Single player only: slowing the whole world would slow everyone else's game in co-op.
	if (!IsLocallyControlled() || GetNetMode() != NM_Standalone || bEmberFocus || IsOutOfAction() || EmberHeat > EmberFocusLimit)
	{
		if (IsLocallyControlled() && EmberHeat > EmberFocusLimit)
		{
			DVSound::UI(GetWorld(), TEXT("SW_UIClick"), 0.5f);
		}
		return;
	}
	bEmberFocus = true;
	EmberHeat += EmberFocusCost;
	EmberFocusEnd = FPlatformTime::Seconds() + 2.5;
	UGameplayStatics::SetGlobalTimeDilation(GetWorld(), 0.3f);
	CustomTimeDilation = 0.75f / 0.3f;	// the commander moves at three quarters speed through a world at a third
	DVSound::UI(GetWorld(), TEXT("SW_Pulse"), 0.8f);
}

void ADVSoldierCharacter::Input_Sight()
{
	if (!IsLocallyControlled() || IsOutOfAction())
	{
		return;
	}
	if (bEmberSight)
	{
		bEmberSight = false;	// press again to close it early
		return;
	}
	if (EmberHeat > EmberFocusLimit)
	{
		DVSound::UI(GetWorld(), TEXT("SW_UIClick"), 0.5f);
		return;
	}
	bEmberSight = true;
	EmberSightEnd = FPlatformTime::Seconds() + 6.0;
	EmberHeat += 10.f;
	DVSound::UI(GetWorld(), TEXT("SW_Pulse"), 0.6f);
}

void ADVSoldierCharacter::ServerEmberSlam_Implementation()
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (bSlamming || IsOutOfAction() || !Move || !Move->IsFalling())
	{
		return;
	}
	bSlamming = true;
	SlamFrom = GetActorLocation().Z;
	LaunchCharacter(FVector(GetVelocity().X * 0.3f, GetVelocity().Y * 0.3f, -3200.f), true, true);
}

void ADVSoldierCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	if (!bSlamming)
	{
		return;
	}
	bSlamming = false;
	if (!HasAuthority())
	{
		return;
	}
	// The higher the drop, the harder the hit: 60 to 110 damage in a 5 m ring, falling off to the edge.
	const float Drop = FMath::Max(0.f, SlamFrom - GetActorLocation().Z);
	const float Damage = FMath::Clamp(60.f + Drop / 20.f, 60.f, 110.f);
	DVCombat::RadialDamage(this, GetActorLocation(), 500.f, Damage, false);
	MulticastSlamImpact(GetActorLocation() - FVector(0.f, 0.f, 80.f));
}

void ADVSoldierCharacter::MulticastSlamImpact_Implementation(FVector_NetQuantize Where)
{
	DVFx::Explosion(GetWorld(), Where, 0.6f);
	DVFx::Flash(GetWorld(), Where, FLinearColor(1.f, 0.45f, 0.1f), 6000.f, 1200.f, 0.12f);
	if (ADVPlayerController* PC = IsLocallyControlled() ? Cast<ADVPlayerController>(Controller) : nullptr)
	{
		PC->AddTrauma(0.55f);
	}
}

void ADVSoldierCharacter::EndEmberFocus()
{
	if (!bEmberFocus)
	{
		return;
	}
	bEmberFocus = false;
	UGameplayStatics::SetGlobalTimeDilation(GetWorld(), 1.f);
	CustomTimeDilation = 1.f;
}

void ADVSoldierCharacter::TickEmber(float DeltaSeconds)
{
	if (!IsLocallyControlled())
	{
		return;
	}
	// Real time, so slowed time doesn't slow the Ember cooling or stretch the focus.
	const double Now = FPlatformTime::Seconds();
	const float Real = EmberLastReal > 0.0 ? float(FMath::Min(Now - EmberLastReal, 0.25)) : 0.f;
	EmberLastReal = Now;
	if (bEmberFocus && (Now >= EmberFocusEnd || IsOutOfAction()))
	{
		EndEmberFocus();
	}
	if (bEmberSight && (Now >= EmberSightEnd || IsOutOfAction()))
	{
		bEmberSight = false;
	}
	if (!bEmberFocus && !bEmberSight)
	{
		EmberHeat = FMath::Max(0.f, EmberHeat - 9.f * Real);
	}
}

void ADVSoldierCharacter::OnThrusterBoost()
{
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, 80.f);
	DVSound::At(GetWorld(), TEXT("SW_Thruster"), Feet, 0.8f, 0);
	DVFx::Flash(GetWorld(), Feet, FLinearColor(0.35f, 0.7f, 1.f), 4000.f, 600.f, 0.15f);
	if (IsLocallyControlled())
	{
		FirstPersonCamera->SetFieldOfView(FirstPersonCamera->FieldOfView + 8.f);	// eases back in Tick
	}
}

void ADVSoldierCharacter::OnSlideStarted()
{
	DVSound::At(GetWorld(), TEXT("SW_Slide"), GetActorLocation() - FVector(0.f, 0.f, 80.f), 0.7f, 0);
	if (IsLocallyControlled())
	{
		FirstPersonCamera->SetFieldOfView(FirstPersonCamera->FieldOfView + 5.f);
	}
}

float ADVSoldierCharacter::GetBoostCharges() const
{
	const UDVCharacterMovementComponent* Move = GetDVMovement();
	return Move ? Move->GetBoostCharges() : 0.f;
}

float ADVSoldierCharacter::GetMaxBoostCharges() const
{
	const UDVCharacterMovementComponent* Move = GetDVMovement();
	return Move ? Move->MaxBoostCharges : 0.f;
}

void ADVSoldierCharacter::ServerSetLook_Implementation(const FDVLook& NewLook)
{
	Look = NewLook;
	Look.bSet = true;
	SoldierName = FString::Printf(TEXT("Cdr. \"%s\""), *UDVProfileSubsystem::CallsignName(Look.Callsign));
	OnRep_Look();
}

void ADVSoldierCharacter::ServerSetCommanderLevel_Implementation(int32 Level)
{
	CommanderLevel = FMath::Clamp(Level, 1, DVPerks::MaxLevel);
	if (CommanderLevel >= DVPerks::Hardened)
	{
		AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetMaxHealthAttribute(), 125.f);
		AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetHealthAttribute(), 125.f);
	}
	if (CommanderLevel >= DVPerks::PlateCarrier)
	{
		AbilitySystemComponent->SetNumericAttributeBase(UDVAttributeSet::GetArmorAttribute(), 40.f);
	}
	OnRep_CommanderLevel();
}

void ADVSoldierCharacter::OnRep_CommanderLevel()
{
	if (UDVCharacterMovementComponent* Move = GetDVMovement())
	{
		Move->MaxBoostCharges = CommanderLevel >= DVPerks::ExtraThruster ? 3.f : 2.f;
	}
}

void ADVSoldierCharacter::OnRep_Look()
{
	ApplyTeamAppearance();
	UpdateFirstPersonBody();
}

void ADVSoldierCharacter::SetShowFullBody(bool bShow)
{
	bShowFullBody = bShow;
	UpdateFirstPersonBody();
}

void ADVSoldierCharacter::Die(AActor* DamageInstigator)
{
	if (bIsDead)
	{
		return;
	}
	bIsDead = true;
	bDowned = false;
	AbilitySystemComponent->CancelAllAbilities();
	AbilitySystemComponent->AddLooseGameplayTag(DVTags::State_Dead);
	SetAiming(false);
	SetSprinting(false);

	OnDied.Broadcast(this);

	AController* KillerController = nullptr;
	if (const APawn* KillerPawn = Cast<APawn>(DamageInstigator))
	{
		KillerController = KillerPawn->GetController();
	}
	else
	{
		KillerController = Cast<AController>(DamageInstigator);
	}

	if (ADVGameMode* GM = GetWorld()->GetAuthGameMode<ADVGameMode>())
	{
		GM->NotifySoldierKilled(this, Cast<ADVSoldierCharacter>(DamageInstigator), KillerController);
	}
	GetMesh()->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));

	// AI stops thinking; players keep their controller until the game mode respawns them.
	if (AController* MyController = GetController(); MyController && !MyController->IsPlayerController())
	{
		MyController->UnPossess();
		MyController->Destroy();
	}

	OnRep_IsDead();
	if (!StopsInsteadOfDying())
	{
		SetLifeSpan(90.f);	// wound-down constables stay where they stopped, for the Guild to collect
	}
}

void ADVSoldierCharacter::OnRep_IsDead()
{
	if (!bIsDead)
	{
		return;
	}
	if (!HasAuthority())
	{
		AbilitySystemComponent->AddLooseGameplayTag(DVTags::State_Dead);
	}
	if (StopsInsteadOfDying())
	{
		WindDown();
		return;
	}
	EnterRagdoll();
}

void ADVSoldierCharacter::WindDown()
{
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	FirstPersonMesh->SetVisibility(false, true);
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetOwnerNoSee(false);
	Body->UnHideBoneByName(TEXT("neck_01"));
	Body->bPauseAnims = true;
	// Slump forward onto its knees, more or less: sink and pitch over, then the optics go dark.
	SetActorLocationAndRotation(GetActorLocation() - FVector(0.f, 0.f, 45.f), FRotator(-24.f, GetActorRotation().Yaw, 0.f));
	ApplyTeamAppearance();
	DVFx::Flash(GetWorld(), GetActorLocation() + FVector(0.f, 0.f, 60.f), bHelperBot ? FLinearColor(1.f, 0.7f, 0.85f) : FLinearColor(1.f, 0.85f, 0.6f), 900.f, 500.f, 0.4f);
	DVSound::At(GetWorld(), TEXT("SW_Thruster"), GetActorLocation(), 0.45f, 0, 0.2f);
	if (PlaceholderBody)
	{
		PlaceholderBody->SetOwnerNoSee(false);
		PlaceholderBody->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -40.f), FRotator(-30.f, 0.f, 0.f));
		PlaceholderVisor->SetVisibility(false);
	}
}

void ADVSoldierCharacter::EnterRagdoll()
{
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();

	USkeletalMeshComponent* Body = GetMesh();
	Body->SetOwnerNoSee(false);
	Body->UnHideBoneByName(TEXT("neck_01"));
	Body->SetCollisionProfileName(TEXT("Ragdoll"));
	Body->SetAllBodiesSimulatePhysics(true);
	Body->WakeAllRigidBodies();
	FirstPersonMesh->SetVisibility(false, true);

	// No skeleton to ragdoll: topple the grey-box body instead.
	if (PlaceholderBody)
	{
		PlaceholderBody->SetOwnerNoSee(false);
		PlaceholderBody->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -60.f), FRotator(90.f, 0.f, 0.f));
		PlaceholderVisor->SetVisibility(false);
	}
}

// ---------------------------------------------------------------------------
// Input
// ---------------------------------------------------------------------------

void ADVSoldierCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (!DefaultMappingContext)
	{
		CreateFallbackInput();
	}

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		UE_LOG(LogDV, Error, TEXT("Enhanced Input component missing; check DefaultInput.ini"));
		return;
	}

	Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ADVSoldierCharacter::Input_Move);
	Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &ADVSoldierCharacter::Input_Look);
	Input->BindAction(JumpAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Jump);
	Input->BindAction(DashAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Dash);
	Input->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
	Input->BindAction(FireAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_FireStarted);
	Input->BindAction(FireAction, ETriggerEvent::Completed, this, &ADVSoldierCharacter::Input_FireCompleted);
	Input->BindAction(AimAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_AimStarted);
	Input->BindAction(AimAction, ETriggerEvent::Completed, this, &ADVSoldierCharacter::Input_AimCompleted);
	Input->BindAction(ReloadAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Reload);
	Input->BindAction(SprintAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_SprintStarted);
	Input->BindAction(SprintAction, ETriggerEvent::Completed, this, &ADVSoldierCharacter::Input_SprintCompleted);
	Input->BindAction(CrouchAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Crouch);
	Input->BindAction(LeanLeftAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_LeanLeft);
	Input->BindAction(LeanRightAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_LeanRight);
	Input->BindAction(OrderMoveAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_OrderMove);
	Input->BindAction(OrderHoldAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_OrderHold);
	Input->BindAction(OrderRegroupAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_OrderRegroup);
	Input->BindAction(OrderSuppressAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_OrderSuppress);
	Input->BindAction(OrderFlankAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_OrderFlank);
	Input->BindAction(MeleeAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Melee);
	Input->BindAction(GrenadeAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Grenade);
	if (FocusAction)
	{
		Input->BindAction(FocusAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Focus);
	}
	if (SightAction)
	{
		Input->BindAction(SightAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Sight);
	}
	if (PrimaryAction)
	{
		Input->BindAction(PrimaryAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Primary);
		Input->BindAction(SecondaryAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Secondary);
		Input->BindAction(SwapAction, ETriggerEvent::Started, this, &ADVSoldierCharacter::Input_Swap);
	}
}

void ADVSoldierCharacter::Input_Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddMovementInput(GetActorForwardVector(), Axis.Y);
	AddMovementInput(GetActorRightVector(), Axis.X);
}

void ADVSoldierCharacter::Input_Look(const FInputActionValue& Value)
{
	if (!Controller)
	{
		return;
	}
	FVector2D Axis = Value.Get<FVector2D>() * LookSensitivity * DVSettings::Get().Sensitivity * (bIsAiming ? 0.6f : 1.f);
	if (DVSettings::Get().bInvertY)
	{
		Axis.Y = -Axis.Y;
	}
	FRotator Rot = Controller->GetControlRotation();
	Rot.Yaw += Axis.X;
	Rot.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Rot.Pitch + Axis.Y), -89.f, 89.f);
	Controller->SetControlRotation(Rot);
}

void ADVSoldierCharacter::Input_FireStarted()
{
	bFireHeld = true;
	const UDVWeaponData* Data = CurrentWeapon ? CurrentWeapon->GetData() : nullptr;
	if (!Data)
	{
		return;
	}
	switch (Data->FireMode)
	{
	case EDVFireMode::Semi:
		TryFire();
		break;
	case EDVFireMode::Burst:
		if (BurstShotsRemaining == 0)
		{
			BurstShotsRemaining = Data->BurstCount;
		}
		break;
	case EDVFireMode::Auto:
		TryFire();	// first round immediately; Tick continues while held
		break;
	}
}

void ADVSoldierCharacter::Input_FireCompleted()
{
	bFireHeld = false;
}

void ADVSoldierCharacter::Input_Jump()
{
	if (bDowned)
	{
		return;
	}
	UDVCharacterMovementComponent* Move = GetDVMovement();
	if (bInWater && Move)
	{
		// Kick up and out: enough, with a thruster burst, to get back onto a quay.
		LaunchCharacter(FVector(0.f, 0.f, 650.f), false, true);
		return;
	}
	if (Move && Move->IsFalling())
	{
		Move->bWantsToBoost = true;	// thruster boost jump
		return;
	}
	Jump();
}

void ADVSoldierCharacter::Input_Dash()
{
	if (UDVCharacterMovementComponent* Move = GetDVMovement(); Move && !bDowned)
	{
		Move->bWantsToBoost = true;	// on the ground this is a thruster dash
	}
}

void ADVSoldierCharacter::Input_AimStarted()
{
	SetAiming(DVSettings::Get().bToggleAim ? !bIsAiming : true);
}

void ADVSoldierCharacter::Input_AimCompleted()
{
	if (!DVSettings::Get().bToggleAim)
	{
		SetAiming(false);
	}
}

void ADVSoldierCharacter::Input_SprintStarted()
{
	const UDVCharacterMovementComponent* Move = GetDVMovement();
	SetSprinting(DVSettings::Get().bToggleSprint && Move ? !Move->bWantsToSprint : true);
}

void ADVSoldierCharacter::Input_SprintCompleted()
{
	if (!DVSettings::Get().bToggleSprint)
	{
		SetSprinting(false);
	}
}

void ADVSoldierCharacter::Input_Crouch()
{
	if (bDowned)
	{
		return;
	}
	if (UDVCharacterMovementComponent* Air = GetDVMovement(); Air && Air->IsFalling() && !bSlamming && EmberHeat <= EmberFocusLimit)
	{
		// High enough off the ground? Then crouch is an Ember slam, not a crouch.
		FHitResult Below;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(DVSlamCheck), false, this);
		const bool bGround = GetWorld()->LineTraceSingleByChannel(Below, GetActorLocation(), GetActorLocation() - FVector(0.f, 0.f, 380.f), ECC_Visibility, Params);
		if (!bGround)
		{
			EmberHeat += 25.f;
			ServerEmberSlam();
			return;
		}
	}
	if (UDVCharacterMovementComponent* Move = GetDVMovement(); Move && Move->IsSprinting() && Move->Velocity.Size2D() >= Move->SlideMinSpeed)
	{
		Move->bWantsToSlide = true;
		return;
	}
	if (bIsCrouched)
	{
		UnCrouch();
	}
	else
	{
		SetSprinting(false);
		Crouch();
	}
}

void ADVSoldierCharacter::Input_OrderMove()
{
	CommandComponent->IssueOrderFromView(EDVSquadOrder::MoveTo);
}
void ADVSoldierCharacter::Input_OrderHold() { CommandComponent->IssueOrderFromView(EDVSquadOrder::Hold); }
void ADVSoldierCharacter::Input_OrderRegroup() { CommandComponent->IssueOrderFromView(EDVSquadOrder::Regroup); }
void ADVSoldierCharacter::Input_OrderSuppress() { CommandComponent->IssueOrderFromView(EDVSquadOrder::Suppress); }
void ADVSoldierCharacter::Input_OrderFlank() { CommandComponent->IssueOrderFromView(EDVSquadOrder::Flank); }

void ADVSoldierCharacter::CreateFallbackInput()
{
	// Lets the project run before input assets exist. Replace with IMC/IA assets in a Blueprint child.
	auto MakeAction = [this](const TCHAR* Name, EInputActionValueType Type) -> UInputAction*
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = Type;
		return Action;
	};

	UInputMappingContext* Ctx = NewObject<UInputMappingContext>(this, TEXT("IMC_DVFallback"));

	MoveAction = MakeAction(TEXT("IA_Move"), EInputActionValueType::Axis2D);
	LookAction = MakeAction(TEXT("IA_Look"), EInputActionValueType::Axis2D);
	JumpAction = MakeAction(TEXT("IA_Jump"), EInputActionValueType::Boolean);
	FireAction = MakeAction(TEXT("IA_Fire"), EInputActionValueType::Boolean);
	AimAction = MakeAction(TEXT("IA_Aim"), EInputActionValueType::Boolean);
	ReloadAction = MakeAction(TEXT("IA_Reload"), EInputActionValueType::Boolean);
	SprintAction = MakeAction(TEXT("IA_Sprint"), EInputActionValueType::Boolean);
	CrouchAction = MakeAction(TEXT("IA_Crouch"), EInputActionValueType::Boolean);
	DashAction = MakeAction(TEXT("IA_Dash"), EInputActionValueType::Boolean);
	LeanLeftAction = MakeAction(TEXT("IA_LeanLeft"), EInputActionValueType::Boolean);
	LeanRightAction = MakeAction(TEXT("IA_LeanRight"), EInputActionValueType::Boolean);
	OrderMoveAction = MakeAction(TEXT("IA_OrderMove"), EInputActionValueType::Boolean);
	OrderHoldAction = MakeAction(TEXT("IA_OrderHold"), EInputActionValueType::Boolean);
	OrderRegroupAction = MakeAction(TEXT("IA_OrderRegroup"), EInputActionValueType::Boolean);
	OrderSuppressAction = MakeAction(TEXT("IA_OrderSuppress"), EInputActionValueType::Boolean);
	OrderFlankAction = MakeAction(TEXT("IA_OrderFlank"), EInputActionValueType::Boolean);
	MeleeAction = MakeAction(TEXT("IA_Melee"), EInputActionValueType::Boolean);
	GrenadeAction = MakeAction(TEXT("IA_Grenade"), EInputActionValueType::Boolean);
	FocusAction = MakeAction(TEXT("IA_Focus"), EInputActionValueType::Boolean);
	SightAction = MakeAction(TEXT("IA_Sight"), EInputActionValueType::Boolean);
	PrimaryAction = MakeAction(TEXT("IA_Primary"), EInputActionValueType::Boolean);
	SecondaryAction = MakeAction(TEXT("IA_Secondary"), EInputActionValueType::Boolean);
	SwapAction = MakeAction(TEXT("IA_Swap"), EInputActionValueType::Boolean);

	DefaultMappingContext = Ctx;
	ApplyControlBindings();
}

void ADVSoldierCharacter::ApplyControlBindings()
{
	UInputMappingContext* Ctx = DefaultMappingContext;
	if (!Ctx || !MoveAction)
	{
		return;
	}
	Ctx->UnmapAll();
	// Movement: the four direction keys feed one Axis2D (X = right, Y = forward).
	{
		FEnhancedActionKeyMapping& Fwd = Ctx->MapKey(MoveAction, DVControls::Key(EDVInput::MoveForward));
		Fwd.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Ctx));
		FEnhancedActionKeyMapping& Back = Ctx->MapKey(MoveAction, DVControls::Key(EDVInput::MoveBack));
		Back.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Ctx));
		Back.Modifiers.Add(NewObject<UInputModifierNegate>(Ctx));
		FEnhancedActionKeyMapping& Left = Ctx->MapKey(MoveAction, DVControls::Key(EDVInput::MoveLeft));
		Left.Modifiers.Add(NewObject<UInputModifierNegate>(Ctx));
		Ctx->MapKey(MoveAction, DVControls::Key(EDVInput::MoveRight));
	}
	Ctx->MapKey(LookAction, EKeys::Mouse2D);
	Ctx->MapKey(JumpAction, DVControls::Key(EDVInput::Jump));
	Ctx->MapKey(FireAction, DVControls::Key(EDVInput::Fire));
	Ctx->MapKey(AimAction, DVControls::Key(EDVInput::Aim));
	Ctx->MapKey(ReloadAction, DVControls::Key(EDVInput::Reload));
	Ctx->MapKey(SprintAction, DVControls::Key(EDVInput::Sprint));
	Ctx->MapKey(CrouchAction, DVControls::Key(EDVInput::Crouch));
	if (DVControls::Key(EDVInput::Crouch) == EKeys::LeftControl)
	{
		Ctx->MapKey(CrouchAction, EKeys::C);	// the usual second crouch key
	}
	Ctx->MapKey(DashAction, DVControls::Key(EDVInput::Dash));
	Ctx->MapKey(LeanLeftAction, DVControls::Key(EDVInput::LeanLeft));
	Ctx->MapKey(LeanRightAction, DVControls::Key(EDVInput::LeanRight));
	Ctx->MapKey(MeleeAction, DVControls::Key(EDVInput::Melee));
	if (GrenadeAction)
	{
		Ctx->MapKey(GrenadeAction, DVControls::Key(EDVInput::Grenade));
	}
	if (FocusAction)
	{
		Ctx->MapKey(FocusAction, DVControls::Key(EDVInput::Focus));
	}
	if (SightAction)
	{
		Ctx->MapKey(SightAction, DVControls::Key(EDVInput::Sight));
	}
	if (PrimaryAction)
	{
		Ctx->MapKey(PrimaryAction, DVControls::Key(EDVInput::WeaponPrimary));
		Ctx->MapKey(SecondaryAction, DVControls::Key(EDVInput::WeaponSecondary));
		Ctx->MapKey(SwapAction, EKeys::MouseScrollUp);
		Ctx->MapKey(SwapAction, EKeys::MouseScrollDown);
	}
	Ctx->MapKey(OrderMoveAction, DVControls::Key(EDVInput::OrderMove));
	Ctx->MapKey(OrderHoldAction, DVControls::Key(EDVInput::OrderHold));
	Ctx->MapKey(OrderRegroupAction, DVControls::Key(EDVInput::OrderRegroup));
	Ctx->MapKey(OrderSuppressAction, DVControls::Key(EDVInput::OrderSuppress));
	Ctx->MapKey(OrderFlankAction, DVControls::Key(EDVInput::OrderFlank));
	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Subsystem->RequestRebuildControlMappings();
		}
	}
}

void ADVSoldierCharacter::Input_Melee()
{
	// An unaware frame right in front of you: a silent takedown.
	if (ADVSoldierCharacter* Victim = FindTakedownTarget())
	{
		if (ADVPlayerController* PC = Cast<ADVPlayerController>(GetController()))
		{
			PC->LastTakedownRequest = GetWorld()->GetTimeSeconds();
		}
		ServerTakedown(Victim);
	}
}

void ADVSoldierCharacter::Input_Grenade()
{
	if (bIsDead || Grenades <= 0 || GetWorld()->GetTimeSeconds() - LastGrenadeTime < 0.9)
	{
		return;
	}
	LastGrenadeTime = GetWorld()->GetTimeSeconds();
	ServerThrowGrenade(GetControlRotation().Vector());
}

void ADVSoldierCharacter::ServerThrowGrenade_Implementation(FVector_NetQuantizeNormal Direction)
{
	if (bIsDead || Grenades <= 0)
	{
		return;
	}
	--Grenades;
	// Over-arm throw: out of the right shoulder, along the view with a little loft so it carries over cover.
	const FVector Dir = FVector(Direction).GetSafeNormal();
	const FVector Start = GetActorLocation() + FVector(0.f, 0.f, 60.f) + Dir * 50.f + GetActorRightVector() * 15.f;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.Instigator = this;
	if (ADVGrenade* Frag = GetWorld()->SpawnActor<ADVGrenade>(ADVGrenade::StaticClass(), Start, Dir.Rotation(), Params))
	{
		Frag->Launch(this, Dir * 1500.f + FVector(0.f, 0.f, 380.f) + GetVelocity() * 0.5f);
	}
	DVSound::At(GetWorld(), TEXT("SW_GrenadePin"), GetActorLocation(), 0.7f);
}
