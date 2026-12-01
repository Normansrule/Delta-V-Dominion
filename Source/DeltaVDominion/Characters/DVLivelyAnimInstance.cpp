#include "Characters/DVLivelyAnimInstance.h"
#include "Characters/DVSoldierCharacter.h"

#include "Animation/AnimNodeBase.h"
#include "BonePose.h"
#include "GameFramework/Pawn.h"

namespace
{
	// Mesh space of the UE5 mannequin skeleton: forward +Y, right -X, up +Z.
	const FVector MeshFwd(0.f, 1.f, 0.f);
	const FVector MeshRight(-1.f, 0.f, 0.f);
	const FVector MeshUp(0.f, 0.f, 1.f);

	/** Smooth value noise in -1..1, cheap and deterministic: the sum of three detuned sines. */
	float Wobble(float T, float Seed, float Rate)
	{
		return (FMath::Sin(T * Rate + Seed) * 0.5f + FMath::Sin(T * Rate * 2.31f + Seed * 1.7f) * 0.3f
			+ FMath::Sin(T * Rate * 0.57f + Seed * 3.1f) * 0.2f);
	}

	FQuat ComponentRotation(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
	{
		FQuat R = FQuat::Identity;
		while (Bone != INDEX_NONE)
		{
			R = Pose[Bone].GetRotation() * R;
			Bone = Pose.GetParentBoneIndex(Bone);
		}
		return R;
	}

	/** Turn a bone by Delta about axes given in mesh (component) space, keeping the authored pose underneath. */
	void Turn(FCompactPose& Pose, const FName& Name, const FQuat& Delta)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
		if (MeshIndex == INDEX_NONE)
		{
			return;
		}
		const FCompactPoseBoneIndex Bone = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		if (Bone == INDEX_NONE)
		{
			return;
		}
		const FCompactPoseBoneIndex Parent = Pose.GetParentBoneIndex(Bone);
		const FQuat ParentRot = Parent != INDEX_NONE ? ComponentRotation(Pose, Parent) : FQuat::Identity;
		FTransform& Local = Pose[Bone];
		Local.SetRotation((ParentRot.Inverse() * Delta * ParentRot * Local.GetRotation()).GetNormalized());
	}

	FQuat Around(const FVector& Axis, float Degrees)
	{
		return FQuat(Axis, FMath::DegreesToRadians(Degrees));
	}
}

FDVLivelyInputs UDVLivelyAnimInstance::Gather(float DeltaSeconds)
{
	FDVLivelyInputs Out;
	Clock += DeltaSeconds;
	Out.Time = Clock;
	const APawn* Pawn = TryGetPawnOwner();
	if (!Pawn || Liveliness <= 0.f)
	{
		return Out;
	}
	Out.Seed = float(GetTypeHash(Pawn->GetName()) % 1000u) * 0.37f;
	Out.Speed = Pawn->GetVelocity().Size2D();
	const float Yaw = Pawn->GetActorRotation().Yaw;
	if (bHaveYaw && DeltaSeconds > KINDA_SMALL_NUMBER)
	{
		const float Rate = FMath::Clamp(FRotator::NormalizeAxis(Yaw - LastYaw) / DeltaSeconds, -360.f, 360.f);
		SmoothTurn = FMath::FInterpTo(SmoothTurn, Rate, DeltaSeconds, 5.f);
	}
	LastYaw = Yaw;
	bHaveYaw = true;
	Out.TurnRate = SmoothTurn;

	const ADVSoldierCharacter* Soldier = Cast<ADVSoldierCharacter>(Pawn);
	Out.bArmed = Soldier != nullptr;
	Out.bDead = Soldier && Soldier->IsOutOfAction();
	// The local player sees through their own eyes: no sway or lowered rifle under their camera.
	if (Pawn->IsLocallyControlled() && Pawn->IsPlayerControlled())
	{
		Out.Seed = -1.f;
		return Out;
	}
	const bool bCalm = !Soldier || (!Soldier->IsAiming() && !Soldier->IsAlerted() && Out.Speed < 260.f);
	CalmFor = bCalm ? CalmFor + DeltaSeconds : 0.f;
	Relax = FMath::FInterpTo(Relax, CalmFor > 2.5f ? 1.f : 0.f, DeltaSeconds, bCalm ? 0.9f : 7.f);
	Out.Relax = Relax * Liveliness;
	return Out;
}

void FDVLivelyProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (UDVLivelyAnimInstance* Lively = Cast<UDVLivelyAnimInstance>(InAnimInstance))
	{
		In = Lively->Gather(DeltaSeconds);
	}
}

bool FDVLivelyProxy::Evaluate_WithRoot(FPoseContext& Output, FAnimNode_Base* InRootNode)
{
	EvaluateAnimationNode_WithRoot(Output, InRootNode);	// the authored graph first, as always
	if (InRootNode != GetRootNode() || In.bDead || In.Seed < 0.f || Output.Pose.GetNumBones() == 0)
	{
		return true;
	}
	FCompactPose& Pose = Output.Pose;
	const float T = In.Time, S = In.Seed;
	const float Moving = FMath::Clamp(In.Speed / 450.f, 0.f, 1.f);
	const float Still = 1.f - Moving;

	// Breathing: about 15 breaths a minute, deeper when at ease; the chest rises and the shoulders lift with it.
	const float Breath = FMath::Sin(T * 1.6f + S) * (0.6f + 0.6f * In.Relax);
	Turn(Pose, TEXT("spine_03"), Around(MeshRight, -0.7f * Breath));
	Turn(Pose, TEXT("spine_05"), Around(MeshRight, -0.5f * Breath));
	Turn(Pose, TEXT("clavicle_l"), Around(MeshFwd, 1.2f * Breath));
	Turn(Pose, TEXT("clavicle_r"), Around(MeshFwd, -1.2f * Breath));

	// Weight shifting: a slow sway through the trunk while standing.
	const float Sway = Wobble(T, S, 0.55f) * Still;
	Turn(Pose, TEXT("spine_01"), Around(MeshFwd, 1.6f * Sway) * Around(MeshUp, 1.2f * Wobble(T, S + 4.f, 0.4f) * Still));

	// Leaning: into turns, and forward with speed; the head stays level.
	const float Bank = FMath::Clamp(In.TurnRate / 120.f, -1.f, 1.f) * (3.f + 4.f * Moving);
	const float Lean = 4.5f * Moving;
	Turn(Pose, TEXT("spine_02"), Around(MeshFwd, Bank) * Around(MeshRight, Lean * 0.5f));
	Turn(Pose, TEXT("spine_04"), Around(MeshFwd, Bank * 0.6f) * Around(MeshRight, Lean * 0.5f));

	// At ease: the rifle drops to low ready and the gaze wanders; the moment they're alert it snaps back up.
	const float Low = In.bArmed ? In.Relax : 0.f;
	Turn(Pose, TEXT("spine_05"), Around(MeshRight, 9.f * Low));
	Turn(Pose, TEXT("upperarm_r"), Around(MeshRight, 10.f * Low));
	Turn(Pose, TEXT("upperarm_l"), Around(MeshRight, 8.f * Low));
	const float Look = 0.35f + 0.65f * In.Relax;
	Turn(Pose, TEXT("neck_01"), Around(MeshRight, -13.f * Low - Lean * 0.8f));
	Turn(Pose, TEXT("head"), Around(MeshUp, 14.f * Look * Wobble(T, S + 9.f, 0.28f)) * Around(MeshRight, 4.f * Look * Wobble(T, S + 2.f, 0.37f)));
	return true;
}
