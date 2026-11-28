#pragma once

#include "CoreMinimal.h"

/**
 * Player settings (v0.40): graphics quality, resolution scale, VSync, motion blur and film grain, field of view, mouse
 * sensitivity and invert, master volume. Saved to GameUserSettings.ini under [DVSettings] and applied at start-up and
 * whenever the settings screen changes one. The settings screen is a list of rows, each stepped left or right.
 */
namespace DVSettings
{
	struct FValues
	{
		int32 Quality = 4;		// 0 Low .. 4 Cinematic (Unreal's scalability levels)
		int32 ResScale = 100;	// % of the output resolution rendered before TSR upscales
		bool bVSync = false;
		bool bMotionBlur = true;
		bool bFilmGrain = true;
		float FOV = 90.f;
		float Sensitivity = 1.f;
		bool bInvertY = false;
		bool bToggleAim = false;	// aim down sights: hold (default) or press to toggle
		bool bToggleSprint = false;	// sprint: hold (default) or press to toggle
		float Volume = 1.f;
	};

	DELTAVDOMINION_API const FValues& Get();
	DELTAVDOMINION_API void Load();
	DELTAVDOMINION_API void Save();
	/** Pushes everything to the engine (scalability, console variables, audio). */
	DELTAVDOMINION_API void Apply();

	DELTAVDOMINION_API int32 NumRows();
	DELTAVDOMINION_API FString RowName(int32 Row);
	DELTAVDOMINION_API FString RowValue(int32 Row);
	/** One line on what the row does, shown under the list while it is hovered. */
	DELTAVDOMINION_API FString RowHelp(int32 Row);
	/** Group heading the row is filed under ("Graphics", "Controls", "Audio"). */
	DELTAVDOMINION_API FString RowGroup(int32 Row);
	/** Step a row one notch left (-1) or right (+1), then save and apply. */
	DELTAVDOMINION_API void Step(int32 Row, int32 Dir);
	DELTAVDOMINION_API void ResetAll();
}
