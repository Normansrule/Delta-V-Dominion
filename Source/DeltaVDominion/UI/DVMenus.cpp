#include "UI/DVMenus.h"
#include "UI/DVUIStyle.h"
#include "Core/DVControls.h"
#include "Core/DVGameState.h"
#include "Core/DVPlayerController.h"
#include "Core/DVSettings.h"

#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"

namespace DVMenusImpl	// named: unity builds merge anonymous namespaces
{
	const FLinearColor Ink(0.94f, 0.95f, 0.97f, 1.f);
	const FLinearColor Dim(0.72f, 0.76f, 0.81f, 1.f);
	const FLinearColor Faint(0.5f, 0.53f, 0.57f, 1.f);
	const FLinearColor Amber(0.95f, 0.69f, 0.12f, 1.f);
	const FLinearColor AmberLinear(0.888f, 0.434f, 0.012f, 1.f);
	const FLinearColor Cyan(0.45f, 0.82f, 1.f, 1.f);
	const FLinearColor Gold(1.f, 0.8f, 0.36f, 1.f);

	struct FCtx
	{
		AHUD* Hud = nullptr;
		ADVPlayerController* PC = nullptr;
		float U = 1.f;	// 1080p design pixel
		float W = 0.f, H = 0.f;
		FVector2D Mouse = FVector2D(-1.f, -1.f);
		float S(float V) const { return V * U; }
		DVUI::FStyle Style(float TextK = 1.15f) const { return DVUI::FStyle{ U, 1.3f * TextK * U }; }
	};

	FCtx Make(AHUD* Hud, UCanvas* Canvas, ADVPlayerController* PC)
	{
		FCtx C;
		C.Hud = Hud;
		C.PC = PC;
		C.W = Canvas->ClipX;
		C.H = Canvas->ClipY;
		C.U = C.H / 1080.f;
		float MX = -1.f, MY = -1.f;
		if (PC && PC->GetMousePosition(MX, MY))
		{
			C.Mouse = FVector2D(MX, MY);
		}
		return C;
	}

	/** Text at a design size (k is the multiplier the HUD's type scale uses), optionally centred or right-aligned. */
	float Text(const FCtx& C, const FString& Str, float X, float Y, const FLinearColor& Color, UFont* Font, float K, bool bCentre = false, bool bRight = false, bool bShadow = true)
	{
		return DVUI::RichText(C.Hud, C.Style(K), Str, X, Y, Color, Font, bCentre, bRight, bShadow);
	}

	float Width(const FCtx& C, const FString& Str, UFont* Font, float K)
	{
		return DVUI::RichWidth(C.Hud, C.Style(K), Str, Font);
	}

	/** Letter-spaced capitals, the way console menus set their small headings. */
	FString Spaced(const FString& Str)
	{
		FString Out;
		for (int32 i = 0; i < Str.Len(); ++i)
		{
			Out.AppendChar(FChar::ToUpper(Str[i]));
			if (i + 1 < Str.Len())
			{
				Out.AppendChar(TEXT(' '));
			}
		}
		return Out;
	}

	/** A soft horizontal gradient: Steps rects from Alpha0 at X0 to Alpha1 at X1. */
	void Gradient(const FCtx& C, float X0, float X1, float Y, float H, float Alpha0, float Alpha1, const FLinearColor& Tint = FLinearColor::Black, int32 Steps = 24)
	{
		// Whole-pixel edges with no overlap, so the bands never stack into visible seams.
		Steps = FMath::Max(Steps * 2, 16);
		const float Step = (X1 - X0) / Steps;
		for (int32 i = 0; i < Steps; ++i)
		{
			const float T = (i + 0.5f) / Steps;
			const float L = FMath::RoundToFloat(X0 + i * Step), R = FMath::RoundToFloat(X0 + (i + 1) * Step);
			if (R > L)
			{
				C.Hud->DrawRect(Tint.CopyWithNewOpacity(FMath::Lerp(Alpha0, Alpha1, T)), L, Y, R - L, H);
			}
		}
	}

	void Backdrop(const FCtx& C, float Strength = 1.f)
	{
		C.Hud->DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f * Strength), 0.f, 0.f, C.W, C.H);
		Gradient(C, 0.f, C.W * 0.62f, 0.f, C.H, 0.62f * Strength, 0.f);
		// Hairlines top and bottom frame the page like a console's letterbox.
		C.Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.08f), C.S(80.f), C.S(150.f), C.W - C.S(160.f), FMath::Max(1.f, C.S(1.f)));
		C.Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.08f), C.S(80.f), C.H - C.S(130.f), C.W - C.S(160.f), FMath::Max(1.f, C.S(1.f)));
	}

	void Header(const FCtx& C, const FString& Kicker, const FString& Title)
	{
		Text(C, Spaced(Kicker), C.S(80.f), C.S(58.f), Amber, DVUI::SmallFont(), 0.95f);
		Text(C, Title.ToUpper(), C.S(78.f), C.S(78.f), Ink, DVUI::HeavyFont(), 2.4f / DVUI::HeavyScale);
	}

	/**
	 * A main-menu item: large condensed caps on nothing at rest; on hover a glass strip slides in behind it, an amber
	 * spine lights on the left and the label nudges right. Sub is a dim second line (what CONTINUE will launch).
	 */
	bool Item(const FCtx& C, int32 Action, float X, float Y, float W, const FString& Label, const FString& Sub = FString(), const FString& Key = FString(), bool bEnabled = true)
	{
		const float H = Sub.IsEmpty() ? C.S(56.f) : C.S(76.f);
		const FBox2D Box(FVector2D(X, Y), FVector2D(X + W, Y + H));
		const bool bHover = bEnabled && Box.IsInside(C.Mouse);
		if (bHover)
		{
			Gradient(C, X, X + W, Y, H, 0.85f, 0.05f, FLinearColor(0.02f, 0.025f, 0.03f, 1.f), 16);
			C.Hud->DrawRect(AmberLinear, X, Y, C.S(6.f), H);
			C.Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.1f), X, Y, W * 0.7f, FMath::Max(1.f, C.S(1.f)));
		}
		const float TX = X + C.S(bHover ? 30.f : 20.f);
		const FLinearColor LabelColor = !bEnabled ? Faint : bHover ? Amber : Ink;
		Text(C, Label.ToUpper(), TX, Y + C.S(8.f), LabelColor, DVUI::MediumFont(), 1.55f);
		if (!Sub.IsEmpty())
		{
			Text(C, Sub, TX, Y + C.S(48.f), bHover ? Ink : Dim, DVUI::SmallFont(), 0.95f);
		}
		if (!Key.IsEmpty())
		{
			Text(C, FString::Printf(TEXT("[%s]"), *Key), X + W - C.S(16.f), Y + C.S(16.f), Dim, DVUI::SmallFont(), 1.f, false, true);
		}
		if (bEnabled)
		{
			C.PC->ControlRows.Emplace(Box, Action);
		}
		return bHover;
	}

	/** A small footer button (BACK, RESET): DVUI::Button with its keycap. */
	void Small(const FCtx& C, int32 Action, float X, float Y, float W, const FString& Label, const FLinearColor& Accent, const FString& Key = FString())
	{
		const FBox2D Box(FVector2D(X, Y), FVector2D(X + W, Y + C.S(48.f)));
		DVUI::Button(C.Hud, C.Style(1.1f), Box, Label, Accent, DVUI::SmallFont(), Box.IsInside(C.Mouse), Key);
		C.PC->ControlRows.Emplace(Box, Action);
	}

	void DrawPause(const FCtx& C)
	{
		Backdrop(C);
		const ADVGameState* GS = C.PC->GetWorld()->GetGameState<ADVGameState>();
		Header(C, TEXT("Paused"), GS && !GS->MissionName.IsEmpty() ? GS->MissionName : FString(TEXT("Delta-V: Dominion")));
		float Y = C.S(210.f);
		const float X = C.S(64.f), W = C.S(520.f);
		Item(C, DVMenuAction::Resume, X, Y, W, TEXT("Resume"), FString(), TEXT("Esc")); Y += C.S(66.f);
		Item(C, DVMenuAction::Settings, X, Y, W, TEXT("Settings"), TEXT("Graphics, view, mouse and sound")); Y += C.S(86.f);
		Item(C, DVMenuAction::Controls, X, Y, W, TEXT("Controls"), TEXT("Every key, rebindable")); Y += C.S(86.f);
		const bool bMission = GS != nullptr && !GS->MissionName.IsEmpty();
		Item(C, DVMenuAction::Restart, X, Y, W, TEXT("Restart operation"), TEXT("From the drop, with the same squad"), FString(), bMission); Y += C.S(86.f);
		Item(C, DVMenuAction::Galaxy, X, Y, W, TEXT("Galaxy map"), TEXT("Leave the operation and pick another")); Y += C.S(86.f);
		Item(C, DVMenuAction::Quit, X, Y, W, TEXT("Quit to desktop"));

		// The job, on the right: what you were doing when you paused.
		if (GS && !GS->ObjectiveText.IsEmpty())
		{
			const float PX = C.W - C.S(640.f), PY = C.S(210.f), PW = C.S(560.f);
			DVUI::Panel(C.Hud, C.Style(), PX, PY, PW, C.S(150.f), AmberLinear);
			Text(C, Spaced(TEXT("Current objective")), PX + C.S(24.f), PY + C.S(22.f), Amber, DVUI::SmallFont(), 0.9f);
			Text(C, GS->ObjectiveText, PX + C.S(24.f), PY + C.S(54.f), Ink, DVUI::MediumFont(), 1.2f);
			const float Elapsed = C.PC->GetWorld()->GetTimeSeconds() - GS->MissionStartTime;
			Text(C, FString::Printf(TEXT("Time in the field  %02d:%02d     Hostiles down  %d / %d"), FMath::FloorToInt(Elapsed / 60.f), FMath::FloorToInt(FMath::Fmod(Elapsed, 60.f)),
				GS->EnemiesTotal - GS->EnemiesRemaining, GS->EnemiesTotal), PX + C.S(24.f), PY + C.S(104.f), Dim, DVUI::SmallFont(), 1.f);
		}
		Text(C, TEXT("Your squad holds where they stand while you're away."), C.S(80.f), C.H - C.S(110.f), Faint, DVUI::SmallFont(), 1.f);
	}

	void DrawSettings(const FCtx& C)
	{
		Backdrop(C);
		Header(C, C.PC->MenuHome == ADVPlayerController::PagePause ? TEXT("Paused") : TEXT("Delta-V: Dominion"), TEXT("Settings"));
		const float X = C.S(80.f), W = C.S(900.f), RowH = C.S(50.f);
		float Y = C.S(190.f);
		FString Group;
		C.PC->HoverRow = -1;
		for (int32 Row = 0; Row < DVSettings::NumRows(); ++Row)
		{
			if (DVSettings::RowGroup(Row) != Group)
			{
				Group = DVSettings::RowGroup(Row);
				Y += C.S(14.f);
				Text(C, Spaced(Group), X, Y, Amber, DVUI::SmallFont(), 0.9f);
				Y += C.S(34.f);
			}
			const FBox2D RowBox(FVector2D(X - C.S(16.f), Y), FVector2D(X + W, Y + RowH - C.S(6.f)));
			const bool bHover = RowBox.IsInside(C.Mouse);
			if (bHover)
			{
				C.PC->HoverRow = Row;
				Gradient(C, RowBox.Min.X, RowBox.Max.X, RowBox.Min.Y, RowBox.GetSize().Y, 0.7f, 0.15f, FLinearColor(0.02f, 0.025f, 0.03f, 1.f), 16);
				C.Hud->DrawRect(AmberLinear, RowBox.Min.X, RowBox.Min.Y, C.S(4.f), RowBox.GetSize().Y);
			}
			Text(C, DVSettings::RowName(Row), X + C.S(8.f), Y + C.S(10.f), bHover ? Ink : Dim, DVUI::SmallFont(), 1.15f);
			// The value between two arrows; each half of the selector steps one way.
			const float SX = X + W - C.S(360.f), SW = C.S(340.f), SY = Y + C.S(4.f), SH = RowH - C.S(14.f);
			const FBox2D Left(FVector2D(SX, SY), FVector2D(SX + SW * 0.5f, SY + SH));
			const FBox2D Right(FVector2D(SX + SW * 0.5f, SY), FVector2D(SX + SW, SY + SH));
			C.Hud->DrawRect(FLinearColor(0.004f, 0.006f, 0.009f, 0.7f), SX, SY, SW, SH);
			C.Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.14f), SX, SY + SH - FMath::Max(1.f, C.S(1.f)), SW, FMath::Max(1.f, C.S(1.f)));
			const bool bL = Left.IsInside(C.Mouse), bR = Right.IsInside(C.Mouse);
			const float AY = SY + SH * 0.5f, AT = FMath::Max(1.f, C.S(2.f));
			const FLinearColor LC = bL ? Amber : Dim, RC = bR ? Amber : Dim;
			C.Hud->DrawLine(SX + C.S(24.f), AY - C.S(7.f), SX + C.S(16.f), AY, LC, AT);
			C.Hud->DrawLine(SX + C.S(16.f), AY, SX + C.S(24.f), AY + C.S(7.f), LC, AT);
			C.Hud->DrawLine(SX + SW - C.S(24.f), AY - C.S(7.f), SX + SW - C.S(16.f), AY, RC, AT);
			C.Hud->DrawLine(SX + SW - C.S(16.f), AY, SX + SW - C.S(24.f), AY + C.S(7.f), RC, AT);
			Text(C, DVSettings::RowValue(Row).ToUpper(), SX + SW * 0.5f, SY + C.S(5.f), bHover ? Amber : Ink, DVUI::MediumFont(), 1.1f, true);
			C.PC->ControlRows.Emplace(Left, 1000 + Row * 2);
			C.PC->ControlRows.Emplace(Right, 1000 + Row * 2 + 1);
			Y += RowH;
		}
		// What the hovered row does, in a panel to the right.
		const float PX = C.S(1060.f), PW = C.W - PX - C.S(80.f);
		if (C.PC->HoverRow >= 0 && PW > C.S(300.f))
		{
			DVUI::Panel(C.Hud, C.Style(), PX, C.S(236.f), PW, C.S(150.f), AmberLinear);
			Text(C, DVSettings::RowName(C.PC->HoverRow).ToUpper(), PX + C.S(24.f), C.S(256.f), Amber, DVUI::MediumFont(), 1.2f);
			// Wrap the help line by words to the panel width.
			TArray<FString> Words;
			DVSettings::RowHelp(C.PC->HoverRow).ParseIntoArray(Words, TEXT(" "));
			FString Line;
			float LY = C.S(298.f);
			for (const FString& Word : Words)
			{
				const FString Try = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
				if (Width(C, Try, DVUI::SmallFont(), 1.f) > PW - C.S(48.f) && !Line.IsEmpty())
				{
					Text(C, Line, PX + C.S(24.f), LY, Dim, DVUI::SmallFont(), 1.f);
					LY += C.S(26.f);
					Line = Word;
				}
				else
				{
					Line = Try;
				}
			}
			Text(C, Line, PX + C.S(24.f), LY, Dim, DVUI::SmallFont(), 1.f);
		}
		Small(C, DVMenuAction::ResetSettings, C.S(80.f), C.H - C.S(110.f), C.S(300.f), TEXT("RESET TO DEFAULTS"), FLinearColor(0.6f, 0.62f, 0.66f, 1.f));
		Small(C, DVMenuAction::Back, C.S(400.f), C.H - C.S(110.f), C.S(240.f), TEXT("BACK"), Amber, TEXT("Esc"));
		Text(C, TEXT("Changes apply at once and are saved."), C.S(670.f), C.H - C.S(98.f), Faint, DVUI::SmallFont(), 1.f);
	}

	void DrawControls(const FCtx& C)
	{
		Backdrop(C);
		Header(C, C.PC->MenuHome == ADVPlayerController::PagePause ? TEXT("Paused") : TEXT("Delta-V: Dominion"), TEXT("Controls"));
		Text(C, TEXT("Click a control, then press the key you want. Esc cancels. Saved automatically."), C.S(80.f), C.S(160.f), Dim, DVUI::SmallFont(), 1.1f);
		// Three columns of groups, each a glass panel of rows: name on the left, the bound key as a button on the right.
		const TCHAR* Columns[3][2] = { { TEXT("Movement"), TEXT("Combat") }, { TEXT("Squad"), TEXT("Fire support") }, { TEXT("Vehicles"), TEXT("General") } };
		const float ColW = C.S(520.f), RowH = C.S(32.f);
		const DVUI::FStyle Style = C.Style(1.1f);
		for (int32 Col = 0; Col < 3; ++Col)
		{
			const float X = C.S(80.f) + Col * (ColW + C.S(40.f));
			float Y = C.S(206.f);
			for (const TCHAR* Group : Columns[Col])
			{
				TArray<int32> Rows;
				for (int32 i = 0; i < int32(EDVInput::Num); ++i)
				{
					if (DVControls::Group(EDVInput(i)) == Group)
					{
						Rows.Add(i);
					}
				}
				DVUI::Panel(C.Hud, Style, X, Y, ColW, C.S(50.f) + Rows.Num() * RowH, AmberLinear);
				Text(C, Spaced(Group), X + C.S(20.f), Y + C.S(12.f), Amber, DVUI::SmallFont(), 0.9f);
				Y += C.S(44.f);
				for (const int32 i : Rows)
				{
					const FBox2D Box(FVector2D(X + ColW - C.S(170.f), Y + C.S(2.f)), FVector2D(X + ColW - C.S(16.f), Y + RowH - C.S(4.f)));
					const bool bListening = C.PC->ListeningFor == i;
					const bool bHover = Box.IsInside(C.Mouse) || bListening;
					const bool bChanged = DVControls::Key(EDVInput(i)) != DVControls::DefaultKey(EDVInput(i));
					Text(C, DVControls::Name(EDVInput(i)), X + C.S(20.f), Y + C.S(6.f), bChanged ? Gold : Ink, DVUI::SmallFont(), 1.05f);
					DVUI::Button(C.Hud, Style, Box, bListening ? TEXT("PRESS A KEY") : DVControls::Label(EDVInput(i)).ToUpper(), bListening ? Cyan : Amber, DVUI::SmallFont(), bHover);
					C.PC->ControlRows.Emplace(Box, i);
					Y += RowH;
				}
				Y += C.S(20.f);
			}
		}
		Small(C, DVMenuAction::ResetControls, C.S(80.f), C.H - C.S(110.f), C.S(300.f), TEXT("RESET TO DEFAULTS"), FLinearColor(0.6f, 0.62f, 0.66f, 1.f));
		Small(C, DVMenuAction::Back, C.S(400.f), C.H - C.S(110.f), C.S(240.f), TEXT("BACK"), Amber, TEXT("Esc"));
	}
}

bool DVMenus::Draw(AHUD* Hud, UCanvas* Canvas, ADVPlayerController* PC)
{
	if (!Hud || !Canvas || !PC)
	{
		return false;
	}
	PC->ControlRows.Reset();
	if (!PC->bControlsOpen)
	{
		return false;
	}
	const DVMenusImpl::FCtx C = DVMenusImpl::Make(Hud, Canvas, PC);
	switch (PC->MenuPage)
	{
	case ADVPlayerController::PagePause: DVMenusImpl::DrawPause(C); break;
	case ADVPlayerController::PageSettings: DVMenusImpl::DrawSettings(C); break;
	case ADVPlayerController::PageControls: DVMenusImpl::DrawControls(C); break;
	default: return false;
	}
	return true;
}

void DVMenus::DrawTitle(AHUD* Hud, UCanvas* Canvas, ADVPlayerController* PC, const FTitle& Info, double OpenedAt)
{
	using namespace DVMenusImpl;
	if (!Hud || !Canvas || !PC)
	{
		return;
	}
	PC->ControlRows.Reset();
	const FCtx C = Make(Hud, Canvas, PC);
	// Fade the whole screen in from black over the first second and a half, the logo a beat later.
	const float Age = float(PC->GetWorld()->GetRealTimeSeconds() - OpenedAt);
	const float In = FMath::Clamp(Age / 1.5f, 0.f, 1.f);
	const float LogoIn = FMath::Clamp((Age - 0.4f) / 1.2f, 0.f, 1.f);
	const float Ease = 1.f - FMath::Pow(1.f - LogoIn, 3.f);
	Hud->DrawRect(FLinearColor(0.f, 0.f, 0.f, 1.f - In), 0.f, 0.f, C.W, C.H);
	Gradient(C, 0.f, C.W * 0.7f, 0.f, C.H, 0.82f * In, 0.f, FLinearColor(0.004f, 0.005f, 0.008f, 1.f), 32);
	// Letterbox bars with hairlines: the frame of a film still.
	Hud->DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), 0.f, 0.f, C.W, C.S(56.f));
	Hud->DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), 0.f, C.H - C.S(56.f), C.W, C.S(56.f));
	Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.07f), 0.f, C.S(56.f), C.W, FMath::Max(1.f, C.S(1.f)));
	Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.07f), 0.f, C.H - C.S(57.f), C.W, FMath::Max(1.f, C.S(1.f)));

	const float LX = C.S(110.f) - C.S(30.f) * (1.f - Ease);
	const FLinearColor InkA = Ink.CopyWithNewOpacity(Ease);
	Text(C, Spaced(TEXT("TAS Kestrel  -  2189")), LX + C.S(4.f), C.S(168.f), Amber.CopyWithNewOpacity(Ease), DVUI::SmallFont(), 0.95f);
	Text(C, TEXT("DELTA-V"), LX, C.S(190.f), InkA, DVUI::HeavyFont(), 5.4f / DVUI::HeavyScale);
	Hud->DrawRect(AmberLinear.CopyWithNewOpacity(Ease), LX + C.S(6.f), C.S(340.f), C.S(120.f) * Ease, C.S(5.f));
	Text(C, Spaced(TEXT("Dominion")), LX + C.S(140.f), C.S(322.f), Ink.CopyWithNewOpacity(0.9f * Ease), DVUI::LightFont(), 2.0f);
	Text(C, TEXT("Bring your people home."), LX + C.S(4.f), C.S(378.f), Dim.CopyWithNewOpacity(Ease), DVUI::LightFont(), 1.35f);

	float Y = C.S(470.f);
	const float X = LX - C.S(20.f), W = C.S(560.f);
	if (LogoIn > 0.3f)
	{
		Item(C, DVMenuAction::Continue, X, Y, W, Info.bCanContinue ? TEXT("Continue") : TEXT("Campaign complete"), Info.ContinueLine, FString(), Info.bCanContinue); Y += C.S(92.f);
		Item(C, DVMenuAction::Operations, X, Y, W, TEXT("Operations"), TEXT("The galaxy map: every world, every PLAY button")); Y += C.S(86.f);
		Item(C, DVMenuAction::Kestrel, X, Y, W, TEXT("The Kestrel"), TEXT("The hangar deck: armoury, locker, memorial")); Y += C.S(86.f);
		Item(C, DVMenuAction::Settings, X, Y, W, TEXT("Settings")); Y += C.S(66.f);
		Item(C, DVMenuAction::Controls, X, Y, W, TEXT("Controls")); Y += C.S(66.f);
		Item(C, DVMenuAction::Quit, X, Y, W, TEXT("Quit"));
	}

	// Campaign progress, bottom right.
	if (Info.MissionsTotal > 0)
	{
		const float BW = C.S(420.f), BX = C.W - C.S(110.f) - BW, BY = C.H - C.S(150.f);
		const FString Line = FString::Printf(TEXT("CAMPAIGN  %d / %d MISSIONS"), Info.MissionsDone, Info.MissionsTotal);
		Text(C, Line, BX + BW, BY - C.S(34.f), Dim.CopyWithNewOpacity(In), DVUI::SmallFont(), 0.95f, false, true);
		Hud->DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.14f * In), BX, BY, BW, C.S(4.f));
		Hud->DrawRect(AmberLinear.CopyWithNewOpacity(In), BX, BY, BW * FMath::Clamp(float(Info.MissionsDone) / Info.MissionsTotal, 0.f, 1.f), C.S(4.f));
		if (!Info.ContinueSub.IsEmpty())
		{
			Text(C, Info.ContinueSub, BX + BW, BY + C.S(14.f), Faint.CopyWithNewOpacity(In), DVUI::SmallFont(), 0.9f, false, true);
		}
	}
	Text(C, TEXT("v0.43  |  Unreal Engine 5.8  |  Built in the open"), C.S(110.f), C.H - C.S(42.f), Faint.CopyWithNewOpacity(In), DVUI::SmallFont(), 0.85f);
	Text(C, TEXT("[LMB] Select"), C.W - C.S(110.f), C.H - C.S(42.f), Faint.CopyWithNewOpacity(In), DVUI::SmallFont(), 0.85f, false, true);
}
