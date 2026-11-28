#include "Core/DVSettings.h"
#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"

namespace DVSettingsData	// named: unity builds merge anonymous namespaces
{
	DVSettings::FValues& Mutable()
	{
		static DVSettings::FValues Values;
		return Values;
	}
	const TCHAR* Section = TEXT("DVSettings");
	const TCHAR* QualityNames[] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic"), TEXT("Cinematic") };

	void SetCVarInt(const TCHAR* Name, int32 Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByGameSetting);
		}
	}
	void SetCVarFloat(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByGameSetting);
		}
	}
	FString OnOff(bool b) { return b ? TEXT("On") : TEXT("Off"); }
}

const DVSettings::FValues& DVSettings::Get()
{
	return DVSettingsData::Mutable();
}

void DVSettings::Load()
{
	FValues& V = DVSettingsData::Mutable();
	if (!GConfig)
	{
		return;
	}
	const FString& Ini = GGameUserSettingsIni;
	GConfig->GetInt(DVSettingsData::Section, TEXT("Quality"), V.Quality, Ini);
	GConfig->GetInt(DVSettingsData::Section, TEXT("ResScale"), V.ResScale, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("VSync"), V.bVSync, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("MotionBlur"), V.bMotionBlur, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("FilmGrain"), V.bFilmGrain, Ini);
	GConfig->GetFloat(DVSettingsData::Section, TEXT("FOV"), V.FOV, Ini);
	GConfig->GetFloat(DVSettingsData::Section, TEXT("Sensitivity"), V.Sensitivity, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("InvertY"), V.bInvertY, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("ToggleAim"), V.bToggleAim, Ini);
	GConfig->GetBool(DVSettingsData::Section, TEXT("ToggleSprint"), V.bToggleSprint, Ini);
	GConfig->GetFloat(DVSettingsData::Section, TEXT("Volume"), V.Volume, Ini);
	V.Quality = FMath::Clamp(V.Quality, 0, 4);
	V.ResScale = FMath::Clamp(V.ResScale, 50, 100);
	V.FOV = FMath::Clamp(V.FOV, 70.f, 110.f);
	V.Sensitivity = FMath::Clamp(V.Sensitivity, 0.2f, 3.f);
	V.Volume = FMath::Clamp(V.Volume, 0.f, 1.f);
	if (FParse::Param(FCommandLine::Get(), TEXT("DVLowQuality")))
	{
		V.Quality = 3;
	}
}

void DVSettings::Save()
{
	const FValues& V = Get();
	if (!GConfig)
	{
		return;
	}
	const FString& Ini = GGameUserSettingsIni;
	GConfig->SetInt(DVSettingsData::Section, TEXT("Quality"), V.Quality, Ini);
	GConfig->SetInt(DVSettingsData::Section, TEXT("ResScale"), V.ResScale, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("VSync"), V.bVSync, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("MotionBlur"), V.bMotionBlur, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("FilmGrain"), V.bFilmGrain, Ini);
	GConfig->SetFloat(DVSettingsData::Section, TEXT("FOV"), V.FOV, Ini);
	GConfig->SetFloat(DVSettingsData::Section, TEXT("Sensitivity"), V.Sensitivity, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("InvertY"), V.bInvertY, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("ToggleAim"), V.bToggleAim, Ini);
	GConfig->SetBool(DVSettingsData::Section, TEXT("ToggleSprint"), V.bToggleSprint, Ini);
	GConfig->SetFloat(DVSettingsData::Section, TEXT("Volume"), V.Volume, Ini);
	GConfig->Flush(false, Ini);
}

void DVSettings::Apply()
{
	const FValues& V = Get();
	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		Settings->SetOverallScalabilityLevel(V.Quality);
		Settings->SetVSyncEnabled(V.bVSync);
		Settings->ApplySettings(false);
	}
	DVSettingsData::SetCVarFloat(TEXT("r.ScreenPercentage"), float(V.ResScale));
	DVSettingsData::SetCVarInt(TEXT("r.MotionBlurQuality"), V.bMotionBlur ? 4 : 0);
	DVSettingsData::SetCVarInt(TEXT("r.FilmGrain"), V.bFilmGrain ? 1 : 0);
	if (GEngine)
	{
		if (FAudioDeviceHandle Audio = GEngine->GetMainAudioDevice())
		{
			Audio->SetTransientPrimaryVolume(V.Volume);
		}
	}
}

int32 DVSettings::NumRows()
{
	return 11;
}

FString DVSettings::RowGroup(int32 Row)
{
	return Row <= 4 ? TEXT("Graphics") : Row <= 9 ? TEXT("Controls") : TEXT("Audio");
}

FString DVSettings::RowName(int32 Row)
{
	switch (Row)
	{
	case 0: return TEXT("Graphics quality");
	case 1: return TEXT("Resolution scale");
	case 2: return TEXT("VSync");
	case 3: return TEXT("Motion blur");
	case 4: return TEXT("Film grain");
	case 5: return TEXT("Field of view");
	case 6: return TEXT("Mouse sensitivity");
	case 7: return TEXT("Invert look");
	case 8: return TEXT("Aim down sights");
	case 9: return TEXT("Sprint");
	case 10: return TEXT("Master volume");
	default: return FString();
	}
}

FString DVSettings::RowValue(int32 Row)
{
	const FValues& V = Get();
	switch (Row)
	{
	case 0: return DVSettingsData::QualityNames[FMath::Clamp(V.Quality, 0, 4)];
	case 1: return FString::Printf(TEXT("%d%%"), V.ResScale);
	case 2: return DVSettingsData::OnOff(V.bVSync);
	case 3: return DVSettingsData::OnOff(V.bMotionBlur);
	case 4: return DVSettingsData::OnOff(V.bFilmGrain);
	case 5: return FString::Printf(TEXT("%d"), FMath::RoundToInt(V.FOV));
	case 6: return FString::Printf(TEXT("%.1f"), V.Sensitivity);
	case 7: return DVSettingsData::OnOff(V.bInvertY);
	case 8: return V.bToggleAim ? TEXT("Toggle") : TEXT("Hold");
	case 9: return V.bToggleSprint ? TEXT("Toggle") : TEXT("Hold");
	case 10: return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(V.Volume * 100.f));
	default: return FString();
	}
}

FString DVSettings::RowHelp(int32 Row)
{
	switch (Row)
	{
	case 0: return TEXT("Cinematic is the game as built: Lumen at full quality, the longest shadows and view distance. Drop a step for more frames.");
	case 1: return TEXT("How much of the screen is rendered before the image is upscaled. 100% is sharpest; lower is faster.");
	case 2: return TEXT("Locks the frame rate to your display to stop tearing. Adds a little input delay.");
	case 3: return TEXT("Blur on fast camera and object motion.");
	case 4: return TEXT("A fine film grain over the image.");
	case 5: return TEXT("Field of view on foot, in degrees. Aiming down sights still zooms in from it.");
	case 6: return TEXT("How far the view turns for a given mouse movement. Aiming down sights is slower by the same ratio.");
	case 7: return TEXT("Moving the mouse forward looks down instead of up.");
	case 8: return TEXT("Hold the right mouse button to aim, or press it once to aim and again to stop.");
	case 9: return TEXT("Hold Shift to sprint, or press it once to run and again to stop.");
	case 10: return TEXT("Everything you hear: weapons, radio, ambience and the interface.");
	default: return FString();
	}
}

void DVSettings::Step(int32 Row, int32 Dir)
{
	FValues& V = DVSettingsData::Mutable();
	switch (Row)
	{
	case 0: V.Quality = (V.Quality + Dir + 5) % 5; break;
	case 1: V.ResScale = FMath::Clamp(V.ResScale + Dir * 5, 50, 100); break;
	case 2: V.bVSync = !V.bVSync; break;
	case 3: V.bMotionBlur = !V.bMotionBlur; break;
	case 4: V.bFilmGrain = !V.bFilmGrain; break;
	case 5: V.FOV = FMath::Clamp(V.FOV + Dir * 5.f, 70.f, 110.f); break;
	case 6: V.Sensitivity = FMath::Clamp(FMath::RoundToFloat((V.Sensitivity + Dir * 0.1f) * 10.f) / 10.f, 0.2f, 3.f); break;
	case 7: V.bInvertY = !V.bInvertY; break;
	case 8: V.bToggleAim = !V.bToggleAim; break;
	case 9: V.bToggleSprint = !V.bToggleSprint; break;
	case 10: V.Volume = FMath::Clamp(FMath::RoundToFloat((V.Volume + Dir * 0.1f) * 10.f) / 10.f, 0.f, 1.f); break;
	default: return;
	}
	Save();
	Apply();
}

void DVSettings::ResetAll()
{
	DVSettingsData::Mutable() = DVSettings::FValues();
	Save();
	Apply();
}
