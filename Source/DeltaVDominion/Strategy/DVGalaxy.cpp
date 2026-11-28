#include "Strategy/DVGalaxy.h"
#include "UI/DVUIStyle.h"
#include "UI/DVMenus.h"
#include "Core/DVFx.h"
#include "Misc/CommandLine.h"
#include "Core/DVMissions.h"
#include "Strategy/DVStarSystem.h"
#include "Core/DVProfileSubsystem.h"
#include "Engine/GameInstance.h"

#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"

ADVGalaxyGameMode::ADVGalaxyGameMode()
{
	DefaultPawnClass = ADVGalaxyPawn::StaticClass();
	PlayerControllerClass = ADVGalaxyPlayerController::StaticClass();
	HUDClass = ADVGalaxyHUD::StaticClass();
}

ADVGalaxyPawn::ADVGalaxyPawn()
{
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(55.f);
}

// ---------------------------------------------------------------------------

ADVGalaxyPlayerController::ADVGalaxyPlayerController()
{
	bShowMouseCursor = true;
	bEnableClickEvents = false;
}

void ADVGalaxyPlayerController::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<ADVStarSystem> It(GetWorld()); It; ++It)
	{
		Systems.Add(*It);
	}
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	SetInputMode(Mode);
	if (GetWorld()->URL.HasOption(TEXT("launch")))
	{
		// Straight out of the Lattice jump: open on Sol, close enough to be in its light, and pull back.
		DVGalaxyView(1);
		Focus = TargetFocus;
		Distance = 140.f;
		JumpArrival = GetWorld()->GetRealTimeSeconds();
	}
	else
	{
		DVGalaxyView(0);
		Focus = TargetFocus;
		Distance = TargetDistance * 1.6f;	// open with a slow push-in
		// The first visit of the session opens on the title screen over the turning galaxy.
		static bool bTitleShown = false;
		if (!bTitleShown && !FParse::Param(FCommandLine::Get(), TEXT("DVNoTitle")))
		{
			bTitleShown = true;
			DVTitle(1);
		}
	}
	MenuHome = PageNone;	// Back from Settings and Controls returns to the title (or the map), not a pause menu
}

void ADVGalaxyPlayerController::DVTitle(int32 bShow)
{
	bTitle = bShow != 0;
	TitleOpenedAt = GetWorld()->GetRealTimeSeconds();
	if (bTitle)
	{
		bAutoSpin = true;
		TargetDistance = 70000.f;
		Pitch = -24.f;	// a low, cinematic angle across the disc
	}
}

void ADVGalaxyPlayerController::ToggleControls()
{
	if (ListeningFor >= 0)
	{
		ListeningFor = -1;
		return;
	}
	if (bControlsOpen)
	{
		CloseMenu();	// back to the title or the map
	}
	else if (!bTitle)
	{
		DVTitle(1);
		TitleOpenedAt -= 2.0;	// no fade from black when you come back to it
	}
}

void ADVGalaxyPlayerController::CloseMenu()
{
	bControlsOpen = false;
	MenuPage = PageNone;
	ListeningFor = -1;
	bShowMouseCursor = true;	// the galaxy map always has a cursor
}

bool ADVGalaxyPlayerController::FindContinue(ADVStarSystem*& OutSystem, int32& OutOperation, FString& OutMapKey) const
{
	const UDVProfileSubsystem* Profile = GetGameInstance() ? GetGameInstance()->GetSubsystem<UDVProfileSubsystem>() : nullptr;
	FString Target;
	for (const FString& Key : DVMissions::CampaignMaps())
	{
		if (!DVMissions::IsUnlocked(Profile, Key, 0))
		{
			break;
		}
		if (!DVMissions::IsDone(Profile, Key, 0))
		{
			Target = Key;	// the frontier: the first story operation not yet won
			break;
		}
		if (Target.IsEmpty() && DVMissions::CountDone(Profile, Key) < DVMissions::MissionsPerMap)
		{
			Target = Key;	// every story so far won: the first world with missions left
		}
	}
	if (Target.IsEmpty())
	{
		return false;
	}
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
	{
		if (ADVStarSystem* System = Weak.Get())
		{
			for (int32 i = 0; i < System->Operations.Num(); ++i)
			{
				if (System->Operations[i].Map.EndsWith(TEXT("/") + Target))
				{
					OutSystem = System;
					OutOperation = i;
					OutMapKey = Target;
					return true;
				}
			}
		}
	}
	return false;
}

void ADVGalaxyPlayerController::HandleMenuAction(int32 Action)
{
	switch (Action)
	{
	case DVMenuAction::Continue:
	{
		ADVStarSystem* System = nullptr;
		int32 Op = 0;
		FString Key;
		if (FindContinue(System, Op, Key))
		{
			Select(System, true);
			LaunchOperation(Op);
		}
		return;
	}
	case DVMenuAction::Operations:
		bTitle = false;
		for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
		{
			if (Weak.IsValid() && Weak->bHomeSystem && !Selected.IsValid())
			{
				Select(Weak.Get(), false);	// open on Sol's panel so there's a PLAY button in reach at once
			}
		}
		return;
	case DVMenuAction::Kestrel:
		if (JumpOut <= 0.0)
		{
			JumpOut = GetWorld()->GetRealTimeSeconds();
			FTimerHandle Handle;
			GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				UGameplayStatics::OpenLevel(this, FName(TEXT("/Game/Maps/Kestrel")));
			}), 1.1f, false);
		}
		return;
	case DVMenuAction::Back:
		CloseMenu();
		return;
	default:
		Super::HandleMenuAction(Action);
		return;
	}
}

bool ADVGalaxyPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	// The title screen's buttons (menu pages are handled by the base controller).
	if (bTitle && !bControlsOpen && Params.Event == IE_Pressed && Params.Key == EKeys::LeftMouseButton)
	{
		float MX = 0.f, MY = 0.f;
		GetMousePosition(MX, MY);
		for (const TPair<FBox2D, int32>& Row : ControlRows)
		{
			if (Row.Key.IsInside(FVector2D(MX, MY)))
			{
				DVSound::UI(GetWorld(), TEXT("SW_UIConfirm"), 0.6f);
				HandleMenuAction(Row.Value);
				return true;
			}
		}
		return true;
	}
	if (bTitle && !bControlsOpen && Params.Event == IE_Pressed && Params.Key != EKeys::Escape && !Params.Key.IsMouseButton() && !Params.Key.IsAxis1D() && !Params.Key.IsAxis2D())
	{
		return true;	// number keys and WASD don't reach the map under the title
	}
	return Super::InputKey(Params);
}

void ADVGalaxyPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	InputComponent->BindKey(EKeys::MouseScrollUp, IE_Pressed, this, &ADVGalaxyPlayerController::OnScrollUp);
	InputComponent->BindKey(EKeys::MouseScrollDown, IE_Pressed, this, &ADVGalaxyPlayerController::OnScrollDown);
	InputComponent->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &ADVGalaxyPlayerController::OnLeftPressed);
	InputComponent->BindKey(EKeys::LeftMouseButton, IE_Released, this, &ADVGalaxyPlayerController::OnLeftReleased);
	InputComponent->BindKey(EKeys::H, IE_Pressed, this, &ADVGalaxyPlayerController::OnHome);
	InputComponent->BindKey(EKeys::G, IE_Pressed, this, &ADVGalaxyPlayerController::OnOverview);
	InputComponent->BindKey(EKeys::One, IE_Pressed, this, &ADVGalaxyPlayerController::Launch1);
	InputComponent->BindKey(EKeys::Two, IE_Pressed, this, &ADVGalaxyPlayerController::Launch2);
	InputComponent->BindKey(EKeys::Three, IE_Pressed, this, &ADVGalaxyPlayerController::Launch3);
	InputComponent->BindKey(EKeys::Four, IE_Pressed, this, &ADVGalaxyPlayerController::Launch4);
	InputComponent->BindKey(EKeys::Five, IE_Pressed, this, &ADVGalaxyPlayerController::Launch5);
	InputComponent->BindKey(EKeys::Six, IE_Pressed, this, &ADVGalaxyPlayerController::Launch6);
	InputComponent->BindKey(EKeys::Seven, IE_Pressed, this, &ADVGalaxyPlayerController::Launch7);
	InputComponent->BindKey(EKeys::Eight, IE_Pressed, this, &ADVGalaxyPlayerController::Launch8);
}

void ADVGalaxyPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	// Mouse: left-drag orbits, right-drag pans. Keyboard: WASD pans, Q/E zoom.
	float MouseX = 0.f, MouseY = 0.f;
	GetInputMouseDelta(MouseX, MouseY);
	if (bTitle || bControlsOpen)
	{
		MouseX = MouseY = 0.f;	// under the title and menus the camera just drifts
		bLeftDown = false;
	}
	if (bLeftDown)
	{
		DragAmount += FMath::Abs(MouseX) + FMath::Abs(MouseY);
		Yaw += MouseX * 2.2f;
		Pitch = FMath::Clamp(Pitch + MouseY * 2.2f, -88.f, -5.f);
		bAutoSpin = false;
	}
	const FRotator View(Pitch, Yaw, 0.f);
	const FVector Right = FRotationMatrix(View).GetUnitAxis(EAxis::Y);
	const FVector Forward = FRotator(0.f, Yaw, 0.f).Vector();
	const float PanSpeed = Distance * 0.9f;
	FVector Pan = FVector::ZeroVector;
	if (IsInputKeyDown(EKeys::RightMouseButton) && !bTitle && !bControlsOpen)
	{
		Pan += (-Right * MouseX - Forward * MouseY) * Distance * 0.004f;
		bAutoSpin = false;
	}
	if (!bTitle && !bControlsOpen)
	{
		Pan += Forward * ((IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (IsInputKeyDown(EKeys::S) ? 1.f : 0.f)) * PanSpeed * DeltaTime;
		Pan += Right * ((IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (IsInputKeyDown(EKeys::A) ? 1.f : 0.f)) * PanSpeed * DeltaTime;
	}
	if (!Pan.IsNearlyZero())
	{
		TargetFocus += Pan;
		bAutoSpin = false;
	}
	if (!bTitle && !bControlsOpen && IsInputKeyDown(EKeys::Q)) { Zoom(1.f + 1.5f * DeltaTime); }
	if (!bTitle && !bControlsOpen && IsInputKeyDown(EKeys::E)) { Zoom(1.f - 0.6f * DeltaTime); }
	if (bAutoSpin)
	{
		Yaw += DeltaTime * 2.5f;	// idle drift so the galaxy feels alive on the title screen
	}

	// Ease toward targets (log-space for distance so zooms feel uniform at every scale).
	const float Alpha = 1.f - FMath::Exp(-DeltaTime * 4.f);
	Focus = FMath::Lerp(Focus, TargetFocus, Alpha);
	Distance = FMath::Exp(FMath::Lerp(FMath::Loge(Distance), FMath::Loge(TargetDistance), Alpha));

	const FRotator Rot(Pitch, Yaw, 0.f);
	SetControlRotation(Rot);
	if (APawn* P = GetPawn())
	{
		P->SetActorLocation(Focus - Rot.Vector() * Distance);
	}
	Hovered = PickUnderCursor();

	// Markers keep a readable size at any zoom (same rule as the star material's world position offset).
	const FVector CameraPos = Focus - Rot.Vector() * Distance;
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
	{
		if (ADVStarSystem* System = Weak.Get())
		{
			const float Factor = FMath::Clamp(FVector::Dist(CameraPos, System->GetActorLocation()) / 40000.f, 0.02f, 1.f);
			System->SetActorScale3D(FVector(FMath::Max(0.1f, System->MarkerSize) * Factor));
		}
	}
}

void ADVGalaxyPlayerController::Zoom(float Factor)
{
	TargetDistance = FMath::Clamp(TargetDistance * Factor, 400.f, 220000.f);
}

void ADVGalaxyPlayerController::OnLeftPressed()
{
	bLeftDown = true;
	DragAmount = 0.f;
}

void ADVGalaxyPlayerController::OnLeftReleased()
{
	bLeftDown = false;
	// A Play button under the cursor launches its operation.
	float MX = 0.f, MY = 0.f;
	if (DragAmount < 0.02f && GetMousePosition(MX, MY))
	{
		if (const ADVGalaxyHUD* GHUD = Cast<ADVGalaxyHUD>(GetHUD()))
		{
			for (const TPair<FBox2D, int32>& Button : GHUD->PlayButtons)
			{
				if (Button.Key.IsInside(FVector2D(MX, MY)))
				{
					LaunchOperation(Button.Value);
					return;
				}
			}
		}
	}
	if (DragAmount < 0.02f)
	{
		if (ADVStarSystem* Picked = PickUnderCursor())
		{
			Select(Picked, true);
		}
	}
}

ADVStarSystem* ADVGalaxyPlayerController::PickUnderCursor() const
{
	float MX = 0.f, MY = 0.f;
	if (!GetMousePosition(MX, MY))
	{
		return nullptr;
	}
	ADVStarSystem* Best = nullptr;
	float BestDist = 28.f;	// pixels
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
	{
		ADVStarSystem* System = Weak.Get();
		FVector2D Screen;
		if (System && !System->Region.Equals(TEXT("label")) && ProjectWorldLocationToScreen(System->GetActorLocation(), Screen))
		{
			const float D = FVector2D::Distance(Screen, FVector2D(MX, MY));
			if (D < BestDist)
			{
				BestDist = D;
				Best = System;
			}
		}
	}
	return Best;
}

void ADVGalaxyPlayerController::Select(ADVStarSystem* System, bool bFly)
{
	Selected = System;
	if (System && bFly)
	{
		TargetFocus = System->GetActorLocation();
		TargetDistance = System->DistanceLy < 100.f ? 2600.f : 9000.f;
		bAutoSpin = false;
	}
}

void ADVGalaxyPlayerController::DVSelectSystem(const FString& Name)
{
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
	{
		if (Weak.IsValid() && Weak->SystemName.Contains(Name))
		{
			Select(Weak.Get(), true);
			return;
		}
	}
}

void ADVGalaxyPlayerController::DVGalaxyView(int32 Preset)
{
	ADVStarSystem* Sol = nullptr;
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : Systems)
	{
		if (Weak.IsValid() && Weak->bHomeSystem)
		{
			Sol = Weak.Get();
		}
	}
	switch (Preset)
	{
	case 1:		// Sol and Gaia, with the local bubble around them
		TargetFocus = Sol ? Sol->GetActorLocation() : FVector::ZeroVector;
		TargetDistance = 3200.f;
		Pitch = -24.f;
		Select(Sol, false);
		break;
	case 2:		// Galactic core
		TargetFocus = FVector::ZeroVector;
		TargetDistance = 26000.f;
		Pitch = -18.f;
		break;
	case 3:		// Along the Orion arm toward the core
		TargetFocus = Sol ? Sol->GetActorLocation() * 0.7f : FVector::ZeroVector;
		TargetDistance = 30000.f;
		Pitch = -12.f;
		break;
	default:	// Whole galaxy
		TargetFocus = FVector::ZeroVector;
		TargetDistance = 120000.f;
		Pitch = -42.f;
		break;
	}
	Focus = TargetFocus;	// snap focus; distance still eases
}

void ADVGalaxyPlayerController::DVUnlockAll()
{
	DVMissions::bUnlockAll = true;
}

void ADVGalaxyPlayerController::LaunchOperation(int32 Index)
{
	const ADVStarSystem* System = Selected.Get();
	if (!System || !System->Operations.IsValidIndex(Index) || System->Operations[Index].Map.IsEmpty())
	{
		return;
	}
	if (JumpOut > 0.0)
	{
		return;	// already jumping
	}
	// The Lattice jump: the screen washes white, then the operation opens with the Raven already on its way down.
	const FString Map = System->Operations[Index].Map;
	FString Key;
	Map.Split(TEXT("/"), nullptr, &Key, ESearchCase::IgnoreCase, ESearchDir::FromEnd);
	const UDVProfileSubsystem* Profile = GetGameInstance() ? GetGameInstance()->GetSubsystem<UDVProfileSubsystem>() : nullptr;
	const int32 Mission = DVMissions::NextFor(Profile, Key);
	if (Mission < 0)
	{
		LockedTime = GetWorld()->GetRealTimeSeconds();	// the campaign runs in order: the HUD says what comes first
		return;
	}
	JumpOut = GetWorld()->GetRealTimeSeconds();
	const FString Options = FString::Printf(TEXT("descent?mission=%d"), Mission);
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Map, Options]()
	{
		UGameplayStatics::OpenLevel(this, FName(*Map), true, Options);
	}), 1.1f, false);
}

// ---------------------------------------------------------------------------

void ADVGalaxyHUD::Text(const FString& Str, float X, float Y, const FLinearColor& Color, UFont* Font, float Scale, bool bCentre, bool bRight)
{
	Scale *= 1.3f;
	if (Str.Contains(TEXT("[")))
	{
		DVUI::RichText(this, DVUI::FStyle{ UIScale, Scale * UIScale }, Str, X, Y, Color, Font, bCentre, bRight);
		return;
	}
	float W = 0.f, H = 0.f;
	GetTextSize(Str, W, H, Font, Scale * UIScale);
	const float DrawX = bCentre ? X - W * 0.5f : bRight ? X - W : X;
	DrawText(Str, FLinearColor(0.f, 0.f, 0.f, 0.7f * Color.A), DrawX + S(1.5f), Y + S(1.5f), Font, Scale * UIScale);
	DrawText(Str, Color, DrawX, Y, Font, Scale * UIScale);
}

void ADVGalaxyHUD::DrawHUD()
{
	Super::DrawHUD();
	const ADVGalaxyPlayerController* PC = Cast<ADVGalaxyPlayerController>(PlayerOwner);
	if (!Canvas || !PC)
	{
		return;
	}
	UIScale = Canvas->ClipY / 1080.f;
	// Leaving for an operation: the screen washes white for the jump.
	if (PC->JumpOut > 0.0)
	{
		const float A = FMath::Clamp(float((GetWorld()->GetRealTimeSeconds() - PC->JumpOut) / 1.0), 0.f, 1.f);
		DrawRect(FLinearColor(0.92f, 0.97f, 1.f, A * A), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}
	// Arriving from the Lattice jump: the white-out the Raven started fades away as the camera pulls back from Sol.
	const double SinceJump = GetWorld()->GetRealTimeSeconds() - PC->JumpArrival;
	if (SinceJump >= 0.0 && SinceJump < 2.5)
	{
		const float A = 1.f - FMath::Clamp(float(SinceJump / 2.5), 0.f, 1.f);
		DrawRect(FLinearColor(0.92f, 0.97f, 1.f, A * A), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}
	// Menus and the title screen sit over the map, which keeps turning behind them.
	ADVGalaxyPlayerController* MPC = const_cast<ADVGalaxyPlayerController*>(PC);
	if (MPC->bControlsOpen)
	{
		DVMenus::Draw(this, Canvas, MPC);
		return;
	}
	if (MPC->bTitle && PC->JumpOut <= 0.0)
	{
		DVMenus::FTitle Info;
		const UDVProfileSubsystem* Profile = GetGameInstance() ? GetGameInstance()->GetSubsystem<UDVProfileSubsystem>() : nullptr;
		ADVStarSystem* System = nullptr;
		int32 Op = 0;
		FString Key;
		Info.bCanContinue = MPC->FindContinue(System, Op, Key);
		if (Info.bCanContinue && System)
		{
			const FDVOperation& O = System->Operations[Op];
			Info.ContinueLine = FString::Printf(TEXT("Operation %s  -  %s"), *O.Name, *O.Location);
			const int32 Next = DVMissions::NextFor(Profile, Key);
			if (Next >= 0)
			{
				Info.ContinueSub = FString::Printf(TEXT("NEXT: %s"), *DVMissions::Make(Key, Next).Title.ToUpper());
			}
		}
		Info.MissionsTotal = DVMissions::Total();
		for (const FString& MapKey : DVMissions::CampaignMaps())
		{
			Info.MissionsDone += DVMissions::CountDone(Profile, MapKey);
		}
		DVMenus::DrawTitle(this, Canvas, MPC, Info, MPC->TitleOpenedAt);
		return;
	}
	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;
	UFont* Small = DVUI::SmallFont();
	UFont* Medium = DVUI::MediumFont();
	UFont* Large = DVUI::LargeFont();

	// Labels: regions are large and faint; systems show their name when near enough or selected.
	for (const TWeakObjectPtr<ADVStarSystem>& Weak : PC->GetSystems())
	{
		const ADVStarSystem* System = Weak.Get();
		if (!System)
		{
			continue;
		}
		const FVector Screen = Project(System->GetActorLocation());
		if (Screen.Z <= 0.f || Screen.X < 0.f || Screen.Y < 0.f || Screen.X > W || Screen.Y > H)
		{
			continue;
		}
		if (System->Region.Equals(TEXT("label")))
		{
			Text(System->SystemName.ToUpper(), Screen.X, Screen.Y, FLinearColor(0.75f, 0.82f, 1.f, 0.35f), Medium, 1.1f, true);
			continue;
		}
		const bool bFocus = System == PC->GetSelected() || System == PC->GetHovered();
		const bool bLocal = System->DistanceLy < 100.f;
		if (bLocal && PC->GetCameraDistance() > 20000.f && !bFocus && !System->bHomeSystem)
		{
			continue;	// local stars crowd Sol from far away
		}
		const FLinearColor C = System->GetControlColor();
		DrawRect(FLinearColor(C.R, C.G, C.B, bFocus ? 1.f : 0.7f), Screen.X - S(3.f), Screen.Y - S(3.f), S(6.f), S(6.f));
		Text(System->SystemName, Screen.X + S(10.f), Screen.Y - S(10.f), FLinearColor(C.R, C.G, C.B, bFocus ? 1.f : 0.75f), Small, bFocus ? 1.2f : 0.95f);
		if (System->Operations.Num() > 0)
		{
			Text(TEXT("OPERATION AVAILABLE"), Screen.X + S(10.f), Screen.Y + S(12.f), FLinearColor(1.f, 0.6f, 0.2f, 0.9f), Small, 0.8f);
		}
	}

	// Title block.
	Text(TEXT("DELTA-V: DOMINION"), S(40.f), S(34.f), FLinearColor::White, Large, 1.5f);
	Text(TEXT("TAS KESTREL  -  STRATEGIC MAP OF THE MILKY WAY"), S(40.f), S(92.f), FLinearColor(0.6f, 0.75f, 0.95f, 1.f), Small, 1.1f);
	Text(TEXT("2189  |  Day 3 of the CINDER uprising  |  Home world: Gaia (Sol III)"), S(40.f), S(116.f), FLinearColor(0.7f, 0.7f, 0.75f, 1.f), Small, 1.f);

	// Selected system panel.
	PlayButtons.Reset();
	TMap<int32, FString> OpLine;
	if (const ADVStarSystem* System = PC->GetSelected())
	{
		const float PX = W - S(560.f);
		float Y = S(40.f);
		const int32 Lines = 5 + System->Operations.Num() * 2;
		DVUI::Panel(this, DVUI::FStyle{ UIScale, 1.3f * UIScale }, PX - S(20.f), Y - S(16.f), S(540.f), S(150.f) + Lines * S(26.f), System->GetControlColor());
		Text(System->SystemName.ToUpper(), PX, Y, FLinearColor::White, Large, 1.1f);
		Y += S(50.f);
		Text(FString::Printf(TEXT("%s  |  %s"), *System->GetControlName(), *System->Region), PX, Y, System->GetControlColor(), Small, 1.05f);
		Y += S(26.f);
		Text(System->DistanceLy <= 0.f ? FString(TEXT("Home system")) : FString::Printf(TEXT("%s light-years from Sol"), *FText::AsNumber(FMath::RoundToInt(System->DistanceLy)).ToString()),
			PX, Y, FLinearColor(0.7f, 0.75f, 0.8f, 1.f), Small, 1.f);
		Y += S(34.f);
		// Word-wrap the description by hand (canvas text doesn't wrap).
		TArray<FString> Words;
		System->Description.ParseIntoArray(Words, TEXT(" "));
		FString Line;
		for (const FString& Word : Words)
		{
			float TW = 0.f, TH = 0.f;
			GetTextSize(Line + TEXT(" ") + Word, TW, TH, Small, 1.3f * UIScale);
			if (TW > S(500.f))
			{
				Text(Line, PX, Y, FLinearColor(0.9f, 0.9f, 0.92f, 1.f), Small, 1.f);
				Y += S(24.f);
				Line = Word;
			}
			else
			{
				Line = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
			}
		}
		Text(Line, PX, Y, FLinearColor(0.9f, 0.9f, 0.92f, 1.f), Small, 1.f);
		Y += S(40.f);
		const UDVProfileSubsystem* Profile = GetGameInstance() ? GetGameInstance()->GetSubsystem<UDVProfileSubsystem>() : nullptr;
		for (int32 i = 0; i < System->Operations.Num(); ++i)
		{
			const FDVOperation& Op = System->Operations[i];
			const bool bPlayable = !Op.Map.IsEmpty();
			if (bPlayable)
			{
				// A Play button for every operation you can fly to, and how many of its challenges you've met.
				const FBox2D Box(FVector2D(PX + S(380.f), Y - S(2.f)), FVector2D(PX + S(505.f), Y + S(40.f)));
				float MX = -1.f, MY = -1.f;
				PC->GetMousePosition(MX, MY);
				FString Key;
				Op.Map.Split(TEXT("/"), nullptr, &Key, ESearchCase::IgnoreCase, ESearchDir::FromEnd);
				const int32 Next = DVMissions::NextFor(Profile, Key);
				const bool bCampaign = DVMissions::CampaignMaps().Contains(Key);
				DVUI::Button(this, DVUI::FStyle{ UIScale, 1.3f * 0.9f * UIScale }, Box, Next < 0 ? TEXT("LOCKED") : TEXT("PLAY"),
					Next < 0 ? FLinearColor(0.35f, 0.37f, 0.4f, 1.f) : FLinearColor(0.95f, 0.69f, 0.12f, 1.f), Medium, Next >= 0 && Box.IsInside(FVector2D(MX, MY)), FString::FromInt(i + 1));
				PlayButtons.Emplace(Box, i);
				if (bCampaign)
				{
					const int32 Done = DVMissions::CountDone(Profile, Key);
					Text(FString::Printf(TEXT("%d/%d"), Done, DVMissions::MissionsPerMap), PX + S(370.f), Y + S(10.f), FLinearColor(0.82f, 0.67f, 0.45f, 1.f), Small, 0.85f, false, true);
				}
				if (bCampaign && Next > 0)
				{
					// What PLAY will launch: the next mission in this world's run, and its twists.
					const FDVMission M = DVMissions::Make(Key, Next);
					OpLine.Add(i, FString::Printf(TEXT("Next: %s  -  %s"), *M.Title, M.Twists.IsEmpty() ? *DVMissions::KindName(M.Kind) : *M.Twists));
				}
				else if (Next < 0)
				{
					const int32 At = DVMissions::CampaignMaps().IndexOfByKey(Key);
					OpLine.Add(i, At > 0 ? FString::Printf(TEXT("Opens after the %s story operation"), *DVMissions::Make(DVMissions::CampaignMaps()[At - 1], 0).Title) : FString());
				}
			}
			Text(FString::Printf(TEXT("OPERATION %s"), *Op.Name.ToUpper()), PX, Y, bPlayable ? FLinearColor(1.f, 0.6f, 0.2f, 1.f) : FLinearColor(0.5f, 0.5f, 0.55f, 1.f), Medium, 1.f);
			Y += S(26.f);
			Text(OpLine.Contains(i) ? OpLine[i] : bPlayable ? Op.Location : Op.Location + TEXT("  (coming soon)"), PX, Y, FLinearColor(0.75f, 0.75f, 0.8f, 1.f), Small, 1.f);
			Y += S(30.f);
		}
	}

	if (GetWorld()->GetRealTimeSeconds() - PC->LockedTime < 3.0)
	{
		Text(TEXT("The campaign runs in order: finish the operation before this one to open it."), W * 0.5f, H - S(90.f), FLinearColor(1.f, 0.6f, 0.2f, 1.f), Medium, 1.f, true);
	}
	Text(TEXT("[LMB] orbit    [RMB] pan    [Q] [E] zoom    [1] play operation    [H] home    [G] whole galaxy    [Esc] menu"),
		W * 0.5f, H - S(46.f), FLinearColor(0.7f, 0.75f, 0.85f, 0.85f), Small, 1.f, true);
}

void ADVGalaxyPlayerController::DVLaunchOperation(int32 Index, float Delay)
{
	FTimerHandle Handle;
	GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Index]() { LaunchOperation(Index); }), FMath::Max(Delay, 0.001f), false);
}
