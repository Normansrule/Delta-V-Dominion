#pragma once

#include "CoreMinimal.h"

class AHUD;
class UCanvas;
class ADVPlayerController;

/**
 * The full-screen menus (v0.40), shared by the mission HUD and the galaxy map: the pause menu, Settings, Controls, and
 * the title screen. Drawn on the canvas like the rest of the HUD; every clickable box goes into the controller's
 * ControlRows with its DVMenuAction id, and the controller handles the click.
 */
namespace DVMenus
{
	/** Draws the controller's open page (pause, settings or controls), if any. Returns true if a page was drawn. */
	DELTAVDOMINION_API bool Draw(AHUD* Hud, UCanvas* Canvas, ADVPlayerController* PC);

	struct FTitle
	{
		FString ContinueLine;	// "Operation Breakwater  -  Port Halden, Gaia"
		FString ContinueSub;	// "Story operation  |  mission 1 of 10"
		int32 MissionsDone = 0;
		int32 MissionsTotal = 0;
		bool bCanContinue = true;
	};
	/** The title screen over the slowly turning galaxy. */
	DELTAVDOMINION_API void DrawTitle(AHUD* Hud, UCanvas* Canvas, ADVPlayerController* PC, const FTitle& Info, double OpenedAt);
}
