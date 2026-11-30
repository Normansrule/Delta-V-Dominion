#include "Characters/DVArmourKit.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace DVArmourParts	// named: unity builds merge anonymous namespaces
{
	const FName OpticTag(TEXT("DVOptic"));

	/** What a piece is made of, as M_DVGear's parameters. */
	struct FSkin
	{
		FLinearColor Color = FLinearColor(0.3f, 0.3f, 0.3f);
		float Fabric = 0.f;
		float Camo = 0.f;
		float Metal = 0.f;
		float Rough = 0.55f;
		float Wear = 0.4f;
		float Glow = 0.f;	// > 0: an optic or a light (Emissive = Color * Glow), dimmed when the wearer goes down
	};

	FSkin Cloth(const FLinearColor& C, bool bCamo = false) { FSkin S; S.Color = C; S.Fabric = 1.f; S.Camo = bCamo ? 1.f : 0.f; S.Rough = 0.6f; return S; }
	FSkin Polymer(const FLinearColor& C) { FSkin S; S.Color = C; S.Rough = 0.5f; S.Wear = 0.15f; return S; }
	FSkin Painted(const FLinearColor& C, float Wear = 0.6f, float Metal = 0.f) { FSkin S; S.Color = C; S.Wear = Wear; S.Metal = Metal; S.Rough = 0.5f; return S; }
	FSkin Steel(const FLinearColor& C, float Rough = 0.3f) { FSkin S; S.Color = C; S.Metal = 1.f; S.Rough = Rough; S.Wear = 0.2f; return S; }
	FSkin Light(const FLinearColor& C, float Glow) { FSkin S; S.Color = C; S.Glow = Glow; S.Rough = 0.3f; S.Wear = 0.f; return S; }
	FSkin Glass(const FLinearColor& Tint, float Glow) { FSkin S; S.Color = Tint; S.Glow = Glow; S.Rough = 0.06f; S.Wear = 0.f; S.Metal = 0.2f; return S; }

	struct FCtx
	{
		AActor* Owner;
		USkeletalMeshComponent* Body;
		const FDVArmourMeshes& M;
		TArray<UStaticMeshComponent*>& Parts;
		bool bHideHead;
		FVector Fwd, Right, Up;	// the wearer's frame
		TMap<FName, FTransform> RefWorld;	// every bone in the skeleton's rest pose, placed where the body stands
		bool bGear = false;	// the gear material is in use (else M_GreyBox: Color / Emissive only)
	};

	/** Rest-pose world transforms of every bone, so the kit fits the same whatever pose the body is in right now. */
	void BuildRefPose(FCtx& C)
	{
		const FReferenceSkeleton& Ref = C.Body->GetSkeletalMeshAsset()->GetRefSkeleton();
		const TArray<FTransform>& Local = Ref.GetRefBonePose();
		TArray<FTransform> Space;
		Space.SetNum(Local.Num());
		for (int32 i = 0; i < Local.Num(); ++i)
		{
			const int32 Parent = Ref.GetParentIndex(i);
			Space[i] = Parent == INDEX_NONE ? Local[i] : Local[i] * Space[Parent];
			C.RefWorld.Add(Ref.GetBoneName(i), Space[i] * C.Body->GetComponentTransform());
		}
	}

	FVector Bone(const FCtx& C, const TCHAR* Name)
	{
		const FTransform* T = C.RefWorld.Find(FName(Name));
		return T ? T->GetLocation() : C.Body->GetSocketLocation(FName(Name));
	}

	void ApplySkin(UMaterialInstanceDynamic* Mat, const FSkin& Skin, float UVScale)
	{
		Mat->SetVectorParameterValue(TEXT("Color"), Skin.Color);
		Mat->SetVectorParameterValue(TEXT("Emissive"), Skin.Color * Skin.Glow);
		Mat->SetScalarParameterValue(TEXT("Fabric"), Skin.Fabric);
		Mat->SetScalarParameterValue(TEXT("Camo"), Skin.Camo);
		Mat->SetScalarParameterValue(TEXT("Metal"), Skin.Metal);
		Mat->SetScalarParameterValue(TEXT("Roughness"), Skin.Rough);
		Mat->SetScalarParameterValue(TEXT("Wear"), Skin.Wear);
		Mat->SetScalarParameterValue(TEXT("UVScale"), UVScale);
	}

	/** One piece: a mesh sized SizeCm (bounding box), centred at World, rotated Rot (world), attached to BoneName. */
	UStaticMeshComponent* Piece(FCtx& C, UStaticMesh* Mesh, const TCHAR* BoneName, const FVector& World, const FQuat& Rot, const FVector& SizeCm,
		const FSkin& Skin, bool bHead = false)
	{
		if (!Mesh)
		{
			return nullptr;
		}
		UStaticMeshComponent* P = NewObject<UStaticMeshComponent>(C.Owner);
		P->SetStaticMesh(Mesh);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCanEverAffectNavigation(false);
		P->SetGenerateOverlapEvents(false);
		P->SetCastShadow(SizeCm.GetMax() > 3.f);
		const FVector Extent = Mesh->GetBounds().BoxExtent * 2.f;
		P->SetWorldScale3D(FVector(SizeCm.X / FMath::Max(Extent.X, 1.f), SizeCm.Y / FMath::Max(Extent.Y, 1.f), SizeCm.Z / FMath::Max(Extent.Z, 1.f)));
		// Meshes may not be centred on their pivot: shift so the bounds centre lands on World.
		const FVector Scale = P->GetComponentScale();
		const FVector PivotOffset = Rot.RotateVector(Mesh->GetBounds().Origin * Scale);
		// Where the piece sits on the rest pose, expressed relative to its bone there; attached with that offset it
		// follows the bone through every animation.
		const FTransform PieceWorld(Rot, World - PivotOffset, Scale);
		const FTransform* BoneWorld = C.RefWorld.Find(FName(BoneName));
		P->RegisterComponent();
		P->AttachToComponent(C.Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, FName(BoneName));
		if (BoneWorld)
		{
			P->SetRelativeTransform(PieceWorld.GetRelativeTransform(*BoneWorld));
		}
		if (UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(C.M.Base, P))
		{
			// The gear textures tile about every 20 cm of fabric (40 cm of paint), whatever the piece's size.
			// (Gear meshes carry box-projected UVs in their own 100-unit space, hence the 0.01.)
			ApplySkin(Mat, Skin, FMath::Max(SizeCm.GetMax() / 20.f, 0.25f) * 0.01f);

			P->SetMaterial(0, Mat);
		}
		if (Skin.Glow > 0.f)
		{
			P->ComponentTags.Add(OpticTag);
			P->ComponentTags.Add(FName(*FString::Printf(TEXT("DVGlow_%d"), FMath::RoundToInt(Skin.Glow))));
		}
		if (bHead)
		{
			P->ComponentTags.Add(TEXT("DVHead"));
			P->SetOwnerNoSee(C.bHideHead);
		}
		C.Parts.Add(P);
		return P;
	}

	UStaticMesh* Pick(UStaticMesh* Gear, UStaticMesh* Fallback) { return Gear ? Gear : Fallback; }

	/** Rotation whose X runs along the limb from A to B, with Z kept facing the wearer's front/up as far as it can. */
	FQuat Along(const FCtx& C, const FVector& A, const FVector& B)
	{
		return FRotationMatrix::MakeFromXZ((B - A).GetSafeNormal(), C.Fwd).ToQuat();
	}

	/** Rotation whose Z (a cylinder's axis) runs from A to B. */
	FQuat AxisAlong(const FCtx& C, const FVector& A, const FVector& B)
	{
		return FRotationMatrix::MakeFromZX((B - A).GetSafeNormal(), C.Fwd).ToQuat();
	}

	FQuat Facing(const FCtx& C, float YawDeg = 0.f)
	{
		return FQuat(C.Up, FMath::DegreesToRadians(YawDeg)) * FRotationMatrix::MakeFromXZ(C.Fwd, C.Up).ToQuat();
	}

	/** A part on a limb segment, between two joints, offset outward from the limb. */
	void LimbPart(FCtx& C, UStaticMesh* Mesh, const TCHAR* From, const TCHAR* To, float Along01, float Length, float Width, float Thick, const FVector& Offset, const FSkin& Skin)
	{
		const FVector A = Bone(C, From), B = Bone(C, To);
		Piece(C, Mesh, From, FMath::Lerp(A, B, Along01) + Offset, Along(C, A, B), FVector(Length, Thick, Width), Skin);
	}

	/** A rod (piston, antenna, cable) from A to B, Dia thick. */
	void Rod(FCtx& C, const TCHAR* BoneName, const FVector& A, const FVector& B, float Dia, const FSkin& Skin, bool bHead = false)
	{
		Piece(C, Pick(C.M.Cyl, C.M.Cylinder), BoneName, (A + B) * 0.5f, AxisAlong(C, A, B), FVector(Dia, Dia, FVector::Dist(A, B)), Skin, bHead);
	}

	FString Side(const TCHAR* Bone, const TCHAR* S) { return FString(Bone) + S; }

	// ------------------------------------------------------------------------------------------------------------
	// Accord marines: a modern infantry kit with a near-future edge (smoked AR visor, IFF strobe, suit lights)
	// ------------------------------------------------------------------------------------------------------------
	void Marine(FCtx& C, const FLinearColor& Paint, int32 Role)
	{
		const FDVArmourMeshes& M = C.M;
		UStaticMesh* Box = Pick(M.GearBox, M.Box);
		UStaticMesh* Pouch = Pick(M.Pouch, M.Box);
		UStaticMesh* Plate = Pick(M.Plate, M.Box);
		UStaticMesh* Ball = Pick(M.Ball, M.Sphere);
		const FVector Head = Bone(C, TEXT("head")), Neck = Bone(C, TEXT("neck_01"));
		const FVector Chest = Bone(C, TEXT("spine_05")), Belly = Bone(C, TEXT("spine_03")), Pelvis = Bone(C, TEXT("pelvis"));
		const FVector Top = Head + C.Up * 6.f;
		const FQuat Face = Facing(C), Back = Facing(C, 180.f);

		const FSkin Camo = Cloth(Paint, true);
		const FSkin Kit = Cloth(Paint * 0.85f, true);
		const FSkin Black = Cloth(FLinearColor(0.035f, 0.036f, 0.034f));
		const FSkin Coyote = Cloth(FLinearColor(0.2f, 0.15f, 0.09f));
		const FSkin Hard = Polymer(FLinearColor(0.04f, 0.042f, 0.04f));
		const FSkin Lens = Glass(FLinearColor(0.02f, 0.03f, 0.035f), 0.f);
		const FSkin Cyan = Light(FLinearColor(0.15f, 0.75f, 1.f), 6.f);

		// Head: a balaclava, a covered high-cut helmet with rails and a night-vision mount, ear defenders, a boom mic,
		// and a smoked AR visor with its readout glowing along the bottom edge.
		Piece(C, Ball, TEXT("head"), Head + C.Up * 3.f + C.Fwd * 1.f, Face, FVector(21.f, 18.f, 25.f), Black, true);
		Piece(C, Pick(M.Helmet, M.Sphere), TEXT("head"), Top + C.Up * 1.f - C.Fwd * 0.5f, Face, FVector(24.5f, 22.f, 16.5f), Camo, true);
		for (const float S : { -1.f, 1.f })
		{
			Piece(C, Box, TEXT("head"), Top + C.Right * 11.2f * S + C.Up * 0.f, Face, FVector(11.f, 1.4f, 2.2f), Hard, true);
			Piece(C, Pick(M.Cyl, M.Cylinder), TEXT("head"), Top + C.Right * 10.2f * S - C.Up * 5.5f, FQuat(C.Fwd, HALF_PI) * Face, FVector(6.5f, 6.5f, 3.5f), Hard, true);
		}
		Piece(C, Box, TEXT("head"), Top + C.Fwd * 11.f + C.Up * 4.5f, Face, FVector(2.5f, 5.f, 3.f), Hard, true);
		Piece(C, Pick(M.Visor, M.Box), TEXT("head"), Top + C.Fwd * 9.5f - C.Up * 4.5f, Face, FVector(5.f, 17.f, 6.f), Lens, true);
		Piece(C, Box, TEXT("head"), Top + C.Fwd * 11.f - C.Up * 7.f, Face, FVector(0.5f, 12.f, 0.4f), Cyan, true);
		Rod(C, TEXT("head"), Top + C.Right * 12.f - C.Up * 6.f, Head + C.Fwd * 9.f + C.Right * 4.f - C.Up * 4.f, 0.7f, Hard, true);

		// Plate carrier: curved front and back plates in a camo cover, cummerbund, shoulder straps.
		const FVector Core = FMath::Lerp(Chest, Belly, 0.35f);
		Piece(C, Plate, TEXT("spine_05"), Core + C.Fwd * 11.5f, Face, FVector(9.f, 33.f, 33.f), Camo);
		Piece(C, Plate, TEXT("spine_05"), Core - C.Fwd * 11.5f, Back, FVector(9.f, 32.f, 32.f), Camo);
		for (const float S : { -1.f, 1.f })
		{
			Piece(C, Box, TEXT("spine_04"), FMath::Lerp(Chest, Belly, 0.6f) + C.Right * 15.5f * S, Face, FVector(22.f, 4.f, 15.f), Kit);
			Piece(C, Box, TEXT("spine_05"), Chest + C.Up * 7.f + C.Right * 9.f * S, Face, FVector(26.f, 6.f, 3.f), Kit);
		}
		// Front: three rifle magazine pouches with the magazines showing, an admin pouch, a light.
		for (int32 i = -1; i <= 1; ++i)
		{
			const FVector P = Belly + C.Fwd * 17.5f + C.Right * 8.5f * i + C.Up * 1.f;
			Piece(C, Pouch, TEXT("spine_03"), P, Face, FVector(6.5f, 8.f, 12.f), Kit);
			Piece(C, Box, TEXT("spine_03"), P + C.Up * 7.f - C.Fwd * 0.5f, Face, FVector(3.f, 6.5f, 3.f), Hard);
		}
		Piece(C, Pouch, TEXT("spine_05"), Chest + C.Fwd * 16.5f - C.Up * 2.f, Face, FVector(4.5f, 18.f, 9.f), Kit);
		Piece(C, Box, TEXT("spine_05"), Chest + C.Fwd * 18.f + C.Right * 10.5f + C.Up * 4.f, Face, FVector(2.f, 3.f, 3.f), Cyan);
		// Side: radio and its stub antenna; on the back of the left strap, the IFF strobe.
		Piece(C, Pouch, TEXT("spine_04"), Belly + C.Right * -18.f - C.Fwd * 3.f + C.Up * 4.f, Face, FVector(7.f, 6.f, 15.f), Kit);
		Rod(C, TEXT("spine_04"), Belly + C.Right * -18.f - C.Fwd * 4.f + C.Up * 12.f, Belly + C.Right * -19.f - C.Fwd * 6.f + C.Up * 30.f, 0.8f, Hard);
		Piece(C, Box, TEXT("spine_05"), Chest - C.Fwd * 17.f - C.Right * 8.f + C.Up * 6.f, Face, FVector(3.f, 3.f, 2.f), Cyan);

		// Pack, by role.
		const FVector PackAt = Belly + C.Up * 9.f - C.Fwd * 24.f;
		switch (Role)
		{
		case 1:	// medic: a pack marked with the cross, a cross armband
			Piece(C, Pouch, TEXT("spine_04"), PackAt, Face, FVector(15.f, 27.f, 32.f), Kit);
			Piece(C, Box, TEXT("spine_04"), PackAt - C.Fwd * 7.8f + C.Up * 4.f, Face, FVector(0.6f, 12.f, 12.f), Cloth(FLinearColor(0.8f, 0.8f, 0.76f)));
			Piece(C, Box, TEXT("spine_04"), PackAt - C.Fwd * 8.2f + C.Up * 4.f, Face, FVector(0.6f, 9.f, 2.8f), Cloth(FLinearColor(0.6f, 0.03f, 0.02f)));
			Piece(C, Box, TEXT("spine_04"), PackAt - C.Fwd * 8.2f + C.Up * 4.f, Face, FVector(0.6f, 2.8f, 9.f), Cloth(FLinearColor(0.6f, 0.03f, 0.02f)));
			break;
		case 2:	// radio operator: a hard manpack, a tall whip and a blinking link light
			Piece(C, Box, TEXT("spine_04"), PackAt, Face, FVector(15.f, 26.f, 34.f), Painted(FLinearColor(0.09f, 0.1f, 0.07f), 0.5f));
			Rod(C, TEXT("spine_04"), PackAt + C.Up * 16.f + C.Right * 9.f, PackAt + C.Up * 85.f + C.Right * 11.f - C.Fwd * 4.f, 0.7f, Hard);
			Rod(C, TEXT("spine_04"), PackAt + C.Up * 16.f - C.Right * 9.f, PackAt + C.Up * 34.f - C.Right * 10.f, 1.5f, Hard);
			Piece(C, Box, TEXT("spine_04"), PackAt - C.Fwd * 7.6f + C.Up * 12.f + C.Right * 8.f, Face, FVector(0.8f, 2.f, 2.f), Light(FLinearColor(0.2f, 1.f, 0.3f), 8.f));
			break;
		case 3:	// gunner: a heavy pack and a can of linked ammunition
			Piece(C, Pouch, TEXT("spine_04"), PackAt - C.Fwd * 1.f, Face, FVector(18.f, 30.f, 37.f), Kit);
			Piece(C, Box, TEXT("spine_03"), Belly + C.Right * 19.f - C.Fwd * 2.f - C.Up * 6.f, Face, FVector(12.f, 7.f, 10.f), Painted(FLinearColor(0.12f, 0.13f, 0.07f), 0.8f, 0.6f));
			break;
		default:	// rifleman: an assault pack with a hydration tube
			Piece(C, Pouch, TEXT("spine_04"), PackAt, Face, FVector(14.f, 26.f, 31.f), Kit);
			Rod(C, TEXT("spine_05"), PackAt + C.Up * 14.f + C.Right * 10.f, Chest + C.Fwd * 12.f + C.Right * 11.f + C.Up * 2.f, 1.2f, Black);
			break;
		}

		// Belt, holster and dump pouch; arms and legs: gloves, elbow and knee pads, thigh pockets, boots.
		Piece(C, Box, TEXT("pelvis"), Pelvis + C.Up * 7.f, Face, FVector(28.f, 34.f, 6.f), Coyote);
		Piece(C, Pouch, TEXT("pelvis"), Pelvis - C.Fwd * 14.f + C.Up * 2.f, Face, FVector(8.f, 16.f, 10.f), Kit);
		for (const TCHAR* S : { TEXT("_l"), TEXT("_r") })
		{
			const bool bRight = FCString::Strcmp(S, TEXT("_r")) == 0;
			const float Out = bRight ? 1.f : -1.f;
			const FString U = Side(TEXT("upperarm"), S), L = Side(TEXT("lowerarm"), S), H = Side(TEXT("hand"), S);
			const FString T = Side(TEXT("thigh"), S), K = Side(TEXT("calf"), S), F = Side(TEXT("foot"), S);
			const FVector Elbow = Bone(C, *L), Knee = Bone(C, *K), Foot = Bone(C, *F);
			Piece(C, Ball, *H, Bone(C, *H) + C.Right * Out * 1.f, Face, FVector(10.f, 8.f, 10.f), Black);
			Piece(C, Ball, *L, Elbow - C.Fwd * 2.f, Face, FVector(8.f, 8.f, 8.f), Hard);
			LimbPart(C, Pouch, *U, *L, 0.35f, 7.f, 6.f, 1.2f, C.Right * Out * 6.f, Kit);	// sleeve pocket
			Piece(C, Plate, *K, Knee + C.Fwd * 7.f + C.Up * 1.f, Face, FVector(5.f, 11.f, 12.f), Hard);
			LimbPart(C, Pouch, *T, *K, 0.5f, 14.f, 11.f, 4.f, C.Right * Out * 8.f, Kit);	// cargo pocket
			Piece(C, Box, *F, Foot + C.Fwd * 5.f - C.Up * 3.f, Face, FVector(28.f, 12.f, 13.f), Cloth(FLinearColor(0.07f, 0.055f, 0.04f)));
			if (bRight)
			{
				LimbPart(C, Box, *T, *K, 0.3f, 18.f, 9.f, 5.f, C.Right * 11.f, Hard);	// the sidearm in its holster
			}
			if (!bRight && Role == 1)
			{
				LimbPart(C, Box, *U, *L, 0.4f, 7.f, 13.f, 13.5f, FVector::ZeroVector, Cloth(FLinearColor(0.8f, 0.8f, 0.76f)));
			}
		}
	}

	// ------------------------------------------------------------------------------------------------------------
	// CINDER war-frames: military robots, painted graphite armour over a hydraulic endoskeleton, hazard markings
	// ------------------------------------------------------------------------------------------------------------
	void WarFrame(FCtx& C, int32 Role)
	{
		// v0.42: sculpted rather than boxed. A V-shaped cuirass, a rounded helm with a jaw, domed pauldrons and knee
		// caps, tapered limb shells, every piece sized to the body underneath so the silhouette stays humanoid.
		const FDVArmourMeshes& M = C.M;
		UStaticMesh* Box = Pick(M.GearBox, M.Box);
		UStaticMesh* Ball = Pick(M.Ball, M.Sphere);
		UStaticMesh* Limb = Pick(M.Limb, Pick(M.Plate, M.Box));
		UStaticMesh* Dome = Pick(M.Dome, Pick(M.Plate, M.Box));
		UStaticMesh* Torso = Pick(M.Torso, Pick(M.Plate, M.Box));
		UStaticMesh* Helm = Pick(M.Helm, Pick(M.Wedge, M.Box));
		const FVector Head = Bone(C, TEXT("head")), Neck = Bone(C, TEXT("neck_01"));
		const FVector Chest = Bone(C, TEXT("spine_05")), Belly = Bone(C, TEXT("spine_03")), Pelvis = Bone(C, TEXT("pelvis"));
		const FVector Top = Head + C.Up * 6.f;
		const FQuat Face = Facing(C);

		const FSkin Armour = Painted(FLinearColor(0.032f, 0.036f, 0.04f), 0.7f);
		const FSkin Hazard = Painted(FLinearColor(0.85f, 0.28f, 0.03f), 0.85f);
		const FSkin Frame = Steel(FLinearColor(0.05f, 0.05f, 0.055f), 0.45f);
		const FSkin Chrome = Steel(FLinearColor(0.55f, 0.56f, 0.58f), 0.18f);
		const FSkin Red = Light(FLinearColor(1.f, 0.06f, 0.02f), 30.f);
		const FSkin Amber = Light(FLinearColor(1.f, 0.45f, 0.05f), 18.f);

		// Head: the helm, a dark faceplate the optics sit in, and the optics that tell the models apart.
		Piece(C, Helm, TEXT("head"), Top + C.Up * 0.5f - C.Fwd * 0.5f, Face, FVector(21.f, 18.f, 23.f), Armour, true);
		Piece(C, Pick(M.Visor, M.Box), TEXT("head"), Top + C.Fwd * 8.f - C.Up * 1.f, Face, FVector(4.f, 15.f, 9.f), Frame, true);
		Piece(C, Box, TEXT("head"), Top + C.Up * 11.5f - C.Fwd * 1.f, Face, FVector(14.f, 2.f, 2.f), Hazard, true);
		switch (Role)
		{
		case 1:	// hunter: one big round eye and two amber range-finders
			Piece(C, Ball, TEXT("head"), Top + C.Fwd * 10.5f, Face, FVector(4.f, 6.f, 6.f), Red, true);
			for (const float S : { -1.f, 1.f })
			{
				Piece(C, Ball, TEXT("head"), Top + C.Fwd * 10.f + C.Right * 5.5f * S - C.Up * 3.f, Face, FVector(2.f, 2.4f, 2.4f), Amber, true);
			}
			break;
		case 2:	// breacher: two stacked slits behind a cage
			Piece(C, Box, TEXT("head"), Top + C.Fwd * 10.2f + C.Up * 1.5f, Face, FVector(1.f, 12.f, 1.4f), Red, true);
			Piece(C, Box, TEXT("head"), Top + C.Fwd * 10.2f - C.Up * 2.f, Face, FVector(1.f, 9.f, 1.4f), Red, true);
			for (int32 i = -2; i <= 2; ++i)
			{
				Piece(C, Box, TEXT("head"), Top + C.Fwd * 11.4f + C.Right * 3.f * i, Face, FVector(0.8f, 0.6f, 9.f), Chrome, true);
			}
			break;
		case 3:	// sentinel: three lenses in a triangle and a sensor mast
			for (int32 i = 0; i < 3; ++i)
			{
				const float A = i * 2.f * PI / 3.f;
				Piece(C, Ball, TEXT("head"), Top + C.Fwd * 10.f + C.Right * FMath::Sin(A) * 3.5f + C.Up * FMath::Cos(A) * 3.5f, Face, FVector(2.5f, 3.f, 3.f), Red, true);
			}
			Rod(C, TEXT("head"), Top + C.Up * 9.f - C.Fwd * 6.f, Top + C.Up * 30.f - C.Fwd * 9.f, 0.9f, Frame, true);
			Piece(C, Ball, TEXT("head"), Top + C.Up * 31.f - C.Fwd * 9.f, Face, FVector(2.5f, 2.5f, 2.5f), Amber, true);
			break;
		default:	// trooper: a wide visor slit
			Piece(C, Pick(M.Visor, M.Box), TEXT("head"), Top + C.Fwd * 9.f + C.Up * 0.5f, Face, FVector(2.f, 14.f, 2.6f), Red, true);
			break;
		}
		for (const float S : { -1.f, 1.f })
		{
			Rod(C, TEXT("neck_01"), Head + C.Right * 5.f * S - C.Up * 5.f - C.Fwd * 2.f, Chest + C.Right * 7.f * S + C.Up * 5.f - C.Fwd * 3.f, 1.4f, Chrome);
		}

		// Torso: the cuirass round the chest, the glowing core behind a grille, hazard marks on the shoulders, ribs
		// between cuirass and hips, a compact power pack with two exhaust stacks.
		const FVector Core = FMath::Lerp(Chest, Belly, 0.4f);
		Piece(C, Torso, TEXT("spine_05"), Core + C.Up * 2.f, Face, FVector(27.f, 38.f, 38.f), Armour);
		Piece(C, Pick(M.Cyl, M.Cylinder), TEXT("spine_05"), Core + C.Fwd * 13.4f + C.Up * 2.f, FQuat(C.Right, HALF_PI) * Face, FVector(6.f, 6.f, 1.6f), Red);
		for (int32 i = -2; i <= 2; ++i)
		{
			Piece(C, Box, TEXT("spine_05"), Core + C.Fwd * 14.4f + C.Up * (2.f + 1.2f * i), Face, FVector(0.6f, 7.f, 0.45f), Frame);
		}
		for (const float S : { -1.f, 1.f })
		{
			Piece(C, Box, TEXT("spine_05"), Chest + C.Up * 10.f + C.Right * 11.f * S, Face, FVector(9.f, 6.f, 1.2f), Hazard);
		}
		for (int32 i = 0; i < 3; ++i)
		{
			Piece(C, Box, TEXT("spine_03"), Belly + C.Fwd * 7.f - C.Up * (6.f + i * 5.f), Face, FVector(10.f, 20.f - i * 2.f, 3.f), Frame);
		}
		Piece(C, Box, TEXT("spine_04"), Belly + C.Up * 14.f - C.Fwd * 20.f, Face, FVector(11.f, 22.f, 26.f), Frame);
		for (const float S : { -1.f, 1.f })
		{
			Rod(C, TEXT("spine_04"), Belly + C.Up * 20.f - C.Fwd * 26.f + C.Right * 6.f * S, Belly + C.Up * 38.f - C.Fwd * 27.f + C.Right * 6.f * S, 4.f, Frame);
			Piece(C, Pick(M.Cyl, M.Cylinder), TEXT("spine_04"), Belly + C.Up * 38.5f - C.Fwd * 27.f + C.Right * 6.f * S, FQuat::Identity, FVector(3.f, 3.f, 0.8f), Red);
		}
		Piece(C, Box, TEXT("pelvis"), Pelvis + C.Up * 3.f, Face, FVector(18.f, 28.f, 8.f), Frame);
		Piece(C, Dome, TEXT("pelvis"), Pelvis + C.Fwd * 9.f - C.Up * 2.f, FRotationMatrix::MakeFromXZ(C.Up, C.Fwd).ToQuat(), FVector(12.f, 16.f, 5.f), Armour);

		// Limbs: domed pauldrons, a hydraulic ram on each upper arm and thigh, tapered forearm and shin shells,
		// ball joints at elbows and knees with domed caps, and flat feet.
		for (const TCHAR* S : { TEXT("_l"), TEXT("_r") })
		{
			const float Out = FCString::Strcmp(S, TEXT("_r")) == 0 ? 1.f : -1.f;
			const FString U = Side(TEXT("upperarm"), S), L = Side(TEXT("lowerarm"), S), H = Side(TEXT("hand"), S);
			const FString T = Side(TEXT("thigh"), S), K = Side(TEXT("calf"), S), F = Side(TEXT("foot"), S);
			const FVector Sh = Bone(C, *U), El = Bone(C, *L), Wr = Bone(C, *H), Hip = Bone(C, *T), Kn = Bone(C, *K), An = Bone(C, *F);
			Piece(C, Dome, *U, Sh + C.Up * 4.f + C.Right * Out * 2.f, Face, FVector(15.f, 14.f, 9.f), Armour, true);
			Piece(C, Box, *U, Sh + C.Up * 8.5f + C.Right * Out * 2.f, Face, FVector(10.f, 1.6f, 0.8f), Hazard, true);
			LimbPart(C, Limb, *U, *L, 0.5f, 22.f, 9.f, 9.f, FVector::ZeroVector, Frame);
			Rod(C, *U, FMath::Lerp(Sh, El, 0.2f) + C.Fwd * 5.f, FMath::Lerp(Sh, El, 0.95f) + C.Fwd * 4.f, 1.6f, Chrome);
			Piece(C, Ball, *L, El, Face, FVector(7.5f, 7.5f, 7.5f), Frame);
			LimbPart(C, Limb, *L, *H, 0.45f, 22.f, 10.f, 9.f, FVector::ZeroVector, Armour);
			Piece(C, Ball, *H, Wr + (Wr - El).GetSafeNormal() * 4.f, Face, FVector(8.f, 7.f, 9.f), Frame);
			LimbPart(C, Limb, *T, *K, 0.45f, 28.f, 15.f, 15.f, C.Fwd * 1.5f, Armour);
			Rod(C, *T, FMath::Lerp(Hip, Kn, 0.15f) + C.Right * Out * 8.f, FMath::Lerp(Hip, Kn, 0.9f) + C.Right * Out * 7.f, 2.f, Chrome);
			Piece(C, Ball, *K, Kn, Face, FVector(9.f, 9.f, 9.f), Frame);
			Piece(C, Dome, *K, Kn + C.Fwd * 5.f, FRotationMatrix::MakeFromXZ(C.Up, C.Fwd).ToQuat(), FVector(10.f, 10.f, 6.f), Armour);
			LimbPart(C, Limb, *K, *F, 0.45f, 30.f, 12.f, 12.f, C.Fwd * 1.5f, Armour);
			Piece(C, Box, *F, An + C.Fwd * 6.f - C.Up * 4.f, Face, FVector(26.f, 11.f, 8.f), Frame);
			if (Role == 2 && Out < 0.f)
			{
				// The breacher's riot plate on its left forearm.
				LimbPart(C, Pick(M.Plate, M.Box), *L, *H, 0.5f, 48.f, 34.f, 4.f, C.Right * -7.f, Armour);
				LimbPart(C, Box, *L, *H, 0.5f, 36.f, 2.f, 5.f, C.Right * -9.f + C.Up * 12.f, Hazard);
			}
		}
	}
}

void DVArmour::Build(AActor* Owner, USkeletalMeshComponent* Body, EDVArmourStyle Style, const FLinearColor& Paint,
	const FDVArmourMeshes& Meshes, TArray<UStaticMeshComponent*>& Parts, bool bHideHead, int32 Variant)
{
	using namespace DVArmourParts;
	for (UStaticMeshComponent* P : Parts)
	{
		if (P)
		{
			P->DestroyComponent();
		}
	}
	Parts.Reset();
	if (!Owner || !Body || !Body->GetSkeletalMeshAsset() || !Meshes.Box || !Meshes.Base)
	{
		return;
	}
	FCtx C{ Owner, Body, Meshes, Parts, bHideHead, Owner->GetActorForwardVector().GetSafeNormal2D(), Owner->GetActorRightVector().GetSafeNormal2D(), FVector::UpVector, {} };
	BuildRefPose(C);
	const FQuat Face = Facing(C);
	const FVector Head = Bone(C, TEXT("head"));
	const FVector Chest = Bone(C, TEXT("spine_05")), Belly = Bone(C, TEXT("spine_03"));
	const FVector HeadTop = Head + C.Up * 6.f;
	const FSkin Dark = Steel(FLinearColor(0.03f, 0.033f, 0.036f), 0.5f);

	switch (Style)
	{
	case EDVArmourStyle::Marine:
		Marine(C, Paint, Variant & 3);
		break;
	case EDVArmourStyle::WarFrame:
		WarFrame(C, Variant & 3);
		break;
	case EDVArmourStyle::Clockwork:
	{
		const FSkin Brass = Steel(FLinearColor(0.55f, 0.36f, 0.12f), 0.32f);
		const FSkin Lamp = Light(FLinearColor(1.f, 0.55f, 0.12f), 12.f);
		// A bell-shaped brass helmet with a brim, twin amber lenses and a little smokestack.
		Piece(C, Pick(Meshes.Cyl, Meshes.Cylinder), TEXT("head"), HeadTop + C.Up * 2.f, FQuat::Identity, FVector(24.f, 24.f, 24.f), Brass, true);
		Piece(C, Pick(Meshes.Cyl, Meshes.Cylinder), TEXT("head"), HeadTop - C.Up * 9.f, FQuat::Identity, FVector(32.f, 32.f, 2.f), Brass, true);
		for (const float S : { -1.f, 1.f })
		{
			Piece(C, Pick(Meshes.Ball, Meshes.Sphere), TEXT("head"), HeadTop + C.Fwd * 12.f + C.Right * 5.f * S, Face, FVector(4.f, 6.f, 6.f), Lamp, true);
		}
		Piece(C, Pick(Meshes.Cyl, Meshes.Cylinder), TEXT("head"), HeadTop + C.Up * 18.f - C.Fwd * 5.f, FQuat::Identity, FVector(4.f, 4.f, 12.f), Dark, true);
		Piece(C, Pick(Meshes.Plate, Meshes.Box), TEXT("spine_05"), FMath::Lerp(Chest, Belly, 0.35f) + C.Fwd * 12.f, Face, FVector(8.f, 32.f, 34.f), Brass);
		Piece(C, Pick(Meshes.Cyl, Meshes.Cylinder), TEXT("spine_04"), Belly + C.Up * 6.f - C.Fwd * 22.f, FQuat::Identity, FVector(22.f, 22.f, 36.f), Steel(FLinearColor(0.38f, 0.25f, 0.09f), 0.4f));
		break;
	}
	case EDVArmourStyle::Civilian:
	{
		// Work clothes for the frontier: the shirt colour is Paint, the vest and headgear vary by Variant.
		const int32 V = Variant & 3;
		const FLinearColor Vests[4] = { FLinearColor(0.16f, 0.1f, 0.05f), FLinearColor(0.07f, 0.09f, 0.11f), FLinearColor(0.2f, 0.17f, 0.1f), FLinearColor(0.1f, 0.12f, 0.06f) };
		const FSkin Vest = Cloth(Vests[V]);
		const FSkin Leather = Cloth(FLinearColor(0.09f, 0.055f, 0.03f));
		const FSkin Hat = Cloth(Paint * 0.6f + FLinearColor(0.05f, 0.045f, 0.035f));
		switch (V)
		{
		case 0: Piece(C, Pick(Meshes.Helmet, Meshes.Sphere), TEXT("head"), HeadTop + C.Up * 2.f, Face, FVector(22.f, 20.f, 11.f), Hat, true);	// a soft cap
			Piece(C, Pick(Meshes.GearBox, Meshes.Box), TEXT("head"), HeadTop + C.Fwd * 11.f - C.Up * 1.f, Face, FVector(8.f, 15.f, 1.2f), Hat, true); break;	// its brim
		case 1: Piece(C, Pick(Meshes.Ball, Meshes.Sphere), TEXT("head"), HeadTop - C.Up * 1.f - C.Fwd * 2.f, Face, FVector(23.f, 21.f, 26.f), Hat, true); break;	// a hood
		case 2: Piece(C, Pick(Meshes.Cyl, Meshes.Cylinder), TEXT("head"), HeadTop + C.Up * 2.f, FQuat::Identity, FVector(21.f, 21.f, 9.f), Hat, true);	// a headwrap
			Piece(C, Pick(Meshes.Visor, Meshes.Box), TEXT("head"), HeadTop + C.Fwd * 9.f - C.Up * 1.f, Face, FVector(3.f, 15.f, 4.f), Glass(FLinearColor(0.05f, 0.07f, 0.08f), 0.f), true); break;	// dust goggles
		default: Piece(C, Pick(Meshes.Visor, Meshes.Box), TEXT("head"), HeadTop + C.Fwd * 9.f + C.Up * 3.f, Face, FVector(3.f, 15.f, 4.f), Glass(FLinearColor(0.05f, 0.07f, 0.08f), 0.f), true); break;	// goggles pushed up
		}
		Piece(C, Pick(Meshes.Plate, Meshes.Box), TEXT("spine_05"), FMath::Lerp(Chest, Belly, 0.4f) + C.Fwd * 10.f, Face, FVector(6.f, 31.f, 30.f), Vest);
		Piece(C, Pick(Meshes.Plate, Meshes.Box), TEXT("spine_05"), FMath::Lerp(Chest, Belly, 0.4f) - C.Fwd * 10.f, Facing(C, 180.f), FVector(6.f, 31.f, 30.f), Vest);
		const FVector Pelvis = Bone(C, TEXT("pelvis"));
		Piece(C, Pick(Meshes.Pouch, Meshes.Box), TEXT("pelvis"), Pelvis + C.Right * 18.f + C.Up * 2.f, Face, FVector(8.f, 6.f, 15.f), Leather);	// satchel
		Rod(C, TEXT("spine_05"), Pelvis + C.Right * 17.f + C.Up * 10.f, Chest - C.Right * 10.f + C.Up * 8.f + C.Fwd * 9.f, 2.5f, Leather);	// its strap
		Piece(C, Pick(Meshes.GearBox, Meshes.Box), TEXT("pelvis"), Pelvis + C.Up * 7.f, Face, FVector(26.f, 32.f, 4.f), Leather);	// belt
		for (const TCHAR* S : { TEXT("_l"), TEXT("_r") })
		{
			const FString F = Side(TEXT("foot"), S);
			Piece(C, Pick(Meshes.GearBox, Meshes.Box), *F, Bone(C, *F) + C.Fwd * 5.f - C.Up * 3.f, Face, FVector(27.f, 11.f, 12.f), Leather);
		}
		break;
	}
	case EDVArmourStyle::Helper:
	{
		const FSkin Sage = Painted(FLinearColor(0.3f, 0.55f, 0.42f), 0.15f, 0.f);
		Piece(C, Pick(Meshes.Ball, Meshes.Sphere), TEXT("head"), HeadTop, Face, FVector(30.f, 30.f, 28.f), Sage, true);
		for (const float S : { -1.f, 1.f })
		{
			Piece(C, Pick(Meshes.Ball, Meshes.Sphere), TEXT("head"), HeadTop + C.Fwd * 13.f + C.Right * 6.f * S + C.Up * 1.f, Face, FVector(3.f, 5.f, 5.f), Light(FLinearColor(1.f, 0.42f, 0.7f), 8.f), true);
		}
		Piece(C, Pick(Meshes.Pouch, Meshes.Box), TEXT("spine_03"), Belly + C.Fwd * 14.f - C.Up * 4.f, Face, FVector(3.f, 30.f, 36.f), Cloth(FLinearColor(0.85f, 0.8f, 0.68f)));
		break;
	}
	}
}

bool DVArmour::LoadGear(FDVArmourMeshes& Out)
{
	auto L = [](const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Characters/Gear/%s.%s"), Name, Name)); };
	Out.Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Characters/Gear/M_DVGear_v2.M_DVGear_v2"));
	Out.Box = Out.GearBox = L(TEXT("SM_Gear_Box"));
	Out.Sphere = Out.Ball = L(TEXT("SM_Gear_Ball"));
	Out.Cylinder = Out.Cyl = L(TEXT("SM_Gear_Cyl"));
	Out.Pouch = L(TEXT("SM_Gear_Pouch")); Out.Plate = L(TEXT("SM_Gear_Plate")); Out.Helmet = L(TEXT("SM_Gear_Helmet"));
	Out.Wedge = L(TEXT("SM_Gear_Wedge")); Out.Visor = L(TEXT("SM_Gear_Visor"));
	Out.Torso = L(TEXT("SM_Gear_Torso")); Out.Limb = L(TEXT("SM_Gear_Limb")); Out.Dome = L(TEXT("SM_Gear_Dome")); Out.Helm = L(TEXT("SM_Gear_Helm"));
	return Out.Base && Out.Box;
}

bool DVArmour::SkinBody(USkeletalMeshComponent* Body, EDVArmourStyle Style, const FLinearColor& Paint, UMaterialInterface* Base)
{
	using namespace DVArmourParts;
	if (!Body || !Base || !Base->GetName().Contains(TEXT("DVGear")))
	{
		return false;
	}
	FSkin Skin;
	switch (Style)
	{
	case EDVArmourStyle::Marine: Skin = Cloth(Paint * 0.9f, true); break;	// camouflage fatigues
	case EDVArmourStyle::WarFrame: Skin = Steel(FLinearColor(0.045f, 0.047f, 0.05f), 0.42f); Skin.Wear = 0.5f; break;	// the endoskeleton
	case EDVArmourStyle::Clockwork: Skin = Steel(FLinearColor(0.32f, 0.21f, 0.08f), 0.38f); break;
	case EDVArmourStyle::Helper: Skin = Painted(FLinearColor(0.78f, 0.74f, 0.64f), 0.1f, 0.f); break;
	case EDVArmourStyle::Civilian: Skin = Cloth(Paint); break;
	}
	for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
	{
		if (UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(Base, Body))
		{
			ApplySkin(Mat, Skin, 6.f);
			Body->SetMaterial(i, Mat);
		}
	}
	return true;
}

void DVArmour::SetOptics(TArray<UStaticMeshComponent*>& Parts, bool bOn)
{
	for (UStaticMeshComponent* P : Parts)
	{
		if (P && P->ComponentHasTag(DVArmourParts::OpticTag))
		{
			if (UMaterialInstanceDynamic* Mat = Cast<UMaterialInstanceDynamic>(P->GetMaterial(0)))
			{
				FLinearColor Color;
				Mat->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("Color")), Color);
				float Glow = 20.f;
				for (const FName& Tag : P->ComponentTags)
				{
					FString Num;
					if (Tag.ToString().Split(TEXT("DVGlow_"), nullptr, &Num))
					{
						Glow = FCString::Atof(*Num);
					}
				}
				Mat->SetVectorParameterValue(TEXT("Emissive"), bOn ? Color * Glow : FLinearColor::Black);
			}
		}
	}
}
