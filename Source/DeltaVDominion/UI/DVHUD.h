#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Characters/DVSquadTypes.h"
#include "DVHUD.generated.h"

class ADVSoldierCharacter;
class ADVGameState;
class UDVCommandComponent;
class UFont;

/**
 * Combat HUD drawn straight to the canvas, so it needs no widget assets:
 * crosshair (sized by real weapon spread), hit markers, health/armour, ammo/heat,
 * suppression vignette, squad roster, objective, kill feed, order toasts,
 * respawn countdown and the after-action report.
 *
 * Built to be replaced piece by piece by CommonUI widgets in the UI pass.
 */
UCLASS()
class DELTAVDOMINION_API ADVHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

protected:
	UFUNCTION()
	void OnOrderIssued(EDVSquadOrder Order, FVector Location);

private:
	void DrawCrosshair(const ADVSoldierCharacter* Soldier);
	void DrawHitMarker();
	void DrawVitals(const ADVSoldierCharacter* Soldier);
	void DrawAmmo(const ADVSoldierCharacter* Soldier);
	void DrawSuppression(const ADVSoldierCharacter* Soldier);
	void DrawSquad(const ADVSoldierCharacter* Soldier);
	void DrawObjective(const ADVGameState* GS);
	void DrawKillFeed(const ADVGameState* GS);
	void DrawOrderToast();
	void DrawDeathScreen();
	void DrawAfterAction(const ADVGameState* GS);
	void DrawTitleCard(const ADVGameState* GS);
	void DrawVehicle(APawn* Vehicle);
	void DrawVehiclePrompt(const ADVSoldierCharacter* Soldier);
	void DrawMemorial();
	void DrawCallIns(const class ADVGameState* GS);
	void DrawHeavies();
	void DrawFrontier();
	void DrawCasualties(const class ADVSoldierCharacter* Viewer);
	void DrawDowned(const class ADVSoldierCharacter* Soldier);
	void DrawThrusters(const class ADVSoldierCharacter* Soldier);
	void DrawLocker();
	void DrawContractBoard();
	void DrawContract();
	void DrawAscent(const class ADVGameState* GS);
	void DrawTownsfolk(const ADVSoldierCharacter* Soldier);
	void DrawAwareness(const class ADVSoldierCharacter* Viewer);
	void DrawCockpit(const class ADVGunship* Air);
	void DrawProgression();
	void DrawRadio(const ADVGameState* GS);
	void DrawOrbital(const ADVGameState* GS);
	/** Brasshaven: the Steamheart's three gauges as a readout, and which valve feeds which. */
	void DrawManifold(const class ADVPressureManifold* Manifold, int32 NearValve);
	/** Points of interest nearby, and the operation's challenges in a line under the objective. */
	void DrawPoints(const ADVGameState* GS, float BelowY);
	void DrawGameHUD();
	/** v0.40: a heading strip across the top with the objective, extraction, squadmates and points of interest on it. */
	void DrawCompass(const APawn* Viewer);
	/** v0.40: red arcs round the crosshair pointing at whoever just hit you. */
	void DrawDamageArcs();
	void DrawQuartermaster();
	void BindOrders(ADVSoldierCharacter* Soldier);

	// Helpers (all positions in 1080p reference units, scaled to the viewport).
	float S(float V) const { return V * UIScale; }
	void Text(const FString& Str, float X, float Y, const FLinearColor& Color, UFont* Font, float Scale = 1.f, bool bCentre = false, bool bRight = false, bool bShadow = true);
	/** A painted deck marking (flat amber fill by default); text on it is drawn in DeckInk without a shadow. */
	void DeckBand(float X, float Y, float W, float H, const FLinearColor& Fill = FLinearColor(0.888f, 0.434f, 0.012f, 1.f));
	void Bar(float X, float Y, float W, float H, float Fraction, const FLinearColor& Fill);

	float UIScale = 1.f;
	/** Set while the job board is open this frame, so toasts that would sit under it stay away. */
	bool bBoardOpen = false;
	TWeakObjectPtr<UDVCommandComponent> BoundCommand;
	FString OrderToast;
	double OrderToastTime = -100.0;

	// Health feedback (after the game-studio HUD guide): the bar drops at once and a pale "ghost" of the lost health
	// lingers, then drains over half a second; heals ease in; a big hit flashes; low health pulses and closes in.
	float GhostHealth = -1.f;
	float ShownHealth = -1.f;
	double LastDropTime = -100.0;
	double BigHitTime = -100.0;
	double DownTime = -1.0;
	void DrawLowHealth(float Fraction);
};
