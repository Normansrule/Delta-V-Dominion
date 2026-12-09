#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "DVPlayerController.generated.h"

/** Menu buttons' action ids (negative, so they never collide with an EDVInput row). */
namespace DVMenuAction
{
	constexpr int32 ResetControls = -2, Back = -3, Resume = -10, Settings = -11, Controls = -12, Restart = -13, Galaxy = -14,
		Quit = -15, ResetSettings = -16, Continue = -30, Operations = -31, Kestrel = -32;
}

/** Player controller. Extension point for the command wheel, HUD and anti-cheat hooks. */
UCLASS()
class DELTAVDOMINION_API ADVPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	// The pause menu (Esc, v0.40): Resume, Settings, Controls, Restart, the galaxy map, Quit. Controls lists every
	// binding (click one and press a key to rebind it); Settings steps graphics, view, mouse and audio options.
	bool bControlsOpen = false;	// any menu page is open (the name predates the pause menu)
	enum EMenuPage : uint8 { PageNone = 0, PagePause, PageSettings, PageControls };
	uint8 MenuPage = PageNone;
	/** Page Back returns to (the pause menu in a mission, the title screen on the galaxy map). */
	uint8 MenuHome = PagePause;
	int32 ListeningFor = -1;	// EDVInput being rebound, or -1
	/** Filled by the HUD each frame: button box -> action. 0.. = rebind that EDVInput; negative ids are DVMenuAction;
	 *  1000 + Row * 2 + (0 left, 1 right) steps a settings row. */
	TArray<TPair<FBox2D, int32>> ControlRows;
	/** Settings row under the mouse this frame (the HUD shows its help line), or -1. */
	int32 HoverRow = -1;
	virtual void ToggleControls();
	void OpenMenu(uint8 Page);
	virtual void CloseMenu();
	/** Whether opening a menu pauses the game (the galaxy map keeps turning behind its menus). */
	virtual bool ShouldPauseForMenu() const { return true; }
	/** A menu button was clicked. Galaxy and title-screen controllers add their own actions. */
	virtual void HandleMenuAction(int32 Action);
	/** Tests / capture: "DVControlsMenu" opens the controls screen, "DVMenu N" any page (1 pause, 2 settings, 3 controls). */
	UFUNCTION(Exec)
	void DVControlsMenu() { OpenMenu(PageControls); }
	UFUNCTION(Exec)
	void DVMenu(int32 Page) { if (Page <= 0) { CloseMenu(); } else { OpenMenu(uint8(Page)); } }
	void RebindAll();
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;

	ADVPlayerController();

	/**
	 * Console: "DVShowcase [N]". Cuts to the map's CameraActor tagged "ShowcaseN" and, after a
	 * moment, orders the squad to flank the nearest enemy, so a fight plays out on camera.
	 * Used for trailers/README captures; "DVShowcase -1" returns to the soldier's view.
	 */
	UFUNCTION(Exec)
	void DVShowcase(int32 CameraIndex = 0);

	/**
	 * Console: "DVCapture Name Frames [Interval] [Delay] [ShowUI]". After Delay seconds, saves Frames viewport screenshots to
	 * Saved/Screenshots/DVCapture/Name_0000.png, one every Interval seconds (0 = every frame),
	 * then quits if launched with -DVQuitAfterCapture. Rendered in-engine, so it works with
	 * -RenderOffScreen and never picks up other windows.
	 */
	UFUNCTION(Exec)
	void DVCapture(const FString& Name, int32 Frames, float Interval = 0.f, float Delay = 0.f, bool bShowUI = false);

	/** Console (dev builds): "DVEndMission 1|0 [Delay]" ends the mission as a success or failure. */
	UFUNCTION(Exec)
	void DVEndMission(bool bSuccess, float Delay = 0.f);

	/** Console: "DVOrbitalStrike [Delay]" calls the Kestrel's strike on whatever the current view is aimed at (same as B). */
	UFUNCTION(Exec)
	void DVOrbitalStrike(float Delay = 0.f);

	/** Console / capture: "DVSupplyDrop [Delay] [Ahead]" / "DVStrafeRun [Delay]" call in on the crosshair (same as N / H), or Ahead cm in front. */
	UFUNCTION(Exec)
	void DVSupplyDrop(float Delay = 0.f, float Ahead = 0.f);
	UFUNCTION(Exec)
	void DVStrafeRun(float Delay = 0.f);

	/** Console (dev builds): "DVReadyCallIns" recharges the orbital strike, supply drop and strafing run. */
	UFUNCTION(Exec)
	void DVReadyCallIns();
	/** Console / capture: "DVLocker [Field] [Times]" opens the barracks locker mirror and optionally cycles a field. */
	UFUNCTION(Exec)
	void DVLocker(int32 Field = -1, int32 Times = 0);
	/** Console (tests): "DVMoveDemo 0|1|2 [Delay]" 0 = jump + thruster boost, 1 = sprint slide, 2 = ground dash. */
	UFUNCTION(Exec)
	void DVMoveDemo(int32 Mode, float Delay = 0.f);
	/** Console (tests): "DVWarp X Y Z" teleports your soldier; "DVTakedownTest [Delay]" sneaks up behind the nearest unaware frame. */
	UFUNCTION(Exec)
	void DVWarp(float X, float Y, float Z, float Yaw = -1000.f, float Pitch = -5.f);
	UFUNCTION(Exec)
	void DVTakedownTest(float Delay = 0.f);
	/** Console (tests): "DVSalvageTest [Delay]" warps you onto the nearest salvage contract. */
	UFUNCTION(Exec)
	void DVSalvageTest(float Delay = 0.f);
	UFUNCTION(Server, Reliable) void ServerWarp(FVector_NetQuantize To, float Yaw);
	/** Console (tests): "DVRavenMode Jet Cockpit [Delay]" sets the Raven's flight mode and camera. */
	UFUNCTION(Exec)
	void DVRavenMode(int32 bJet, int32 bCockpit, float Delay = 0.f);
	/** Console (tests): "DVValve Valve [Times] [Delay]" walks you to a Steamheart valve (0 A, 1 B, 2 C) and turns it, like pressing Z there; Valve -1 solves the manifold that way. */
	UFUNCTION(Exec)
	void DVValve(int32 Valve, int32 Times = 1, float Delay = 0.f);
	/** Console (tests): "DVCivilianTest [Delay]" fires on the nearest townsperson (restrained rules of engagement test). */
	UFUNCTION(Exec)
	void DVCivilianTest(float Delay = 0.f);
	UFUNCTION(Server, Reliable) void ServerTurnValve(uint8 Valve);
	/** Leave the Kestrel by Raven for the galaxy map (the war table, in the hangar hub). */
	UFUNCTION(Server, Reliable) void ServerRequestDeparture();
	/** The quartermaster: the scheme on the counter (-1 none), when it was put there, and Y to buy it. */
	int32 ShopPaint = -1;
	double ShopTime = -100.0;
	FString ShopNote;
	void OnBuyPressed();
	/** Console (tests): "DVBuy [Delay]" presses Y at the quartermaster. */
	UFUNCTION(Exec)
	void DVBuy(float Delay = 0.f);
	/** Console (tests): "DVPointsTest [Delay] [Away]" visits every point of interest in turn (a warp Away cm short of
	 *  each, 6 s apart). Close enough (the default) and you take it; further away, you get a look at it. */
	UFUNCTION(Exec)
	void DVPointsTest(float Delay = 0.f, float Away = 150.f);
	/** Console / capture: "DVLaunch [Delay]" uses the war table: board a Raven and fly out to the Lattice. */
	UFUNCTION(Exec)
	void DVLaunch(float Delay = 0.f);
	/** Console (tests, standalone): "DVClearHostiles [Delay] [Spacing]" takes every hostile out of the fight one by one, as if the squad had (constables wind down). */
	UFUNCTION(Exec)
	void DVClearHostiles(float Delay = 0.f, float Spacing = 0.4f);
	/** Console (dev builds): "DVSkipStage [Delay]" advances the operation (clear > plant > hold > extract). */
	UFUNCTION(Exec)
	void DVSkipStage(float Delay = 0.f);
	/** Console (dev builds): "DVHurtVehicle Amount [Delay]" damages the nearest vehicle's hull (wreck tests). */
	UFUNCTION(Exec)
	void DVHurtVehicle(float Amount, float Delay = 0.f);
	UFUNCTION(Server, Reliable)
	void ServerHurtVehicle(float Amount);
	UFUNCTION(Server, Reliable)
	void ServerSkipStage();
	UFUNCTION(Server, Reliable)
	void ServerReadyCallIns();

	/** Console / capture: "DVViewBulwark [Distance]" frames the nearest Bulwark from a camera in front of it. */
	UFUNCTION(Exec)
	void DVViewBulwark(float Distance = 650.f);
	/** Capture: "DVViewSoldier Team [Distance] [Angle] [Which] [Height]" frames a soldier of that team (1 squad, 2 hostile) for a portrait. */
	UFUNCTION(Exec)
	void DVViewSoldier(int32 Team, float Distance = 260.f, float Angle = 20.f, int32 Which = 0, float Height = 30.f);
	/** Capture: "DVWearCast Team Index" dresses every soldier of that team in cast model Index. */
	UFUNCTION(Exec)
	void DVWearCast(int32 Team, int32 Index);
	/** Tests: "DVDroneTest [Hunter] [Delay]" puts a CINDER drone 25 m in front of you after Delay seconds. */
	UFUNCTION(Exec)
	void DVDroneTest(int32 Hunter = 1, float Delay = 0.f);
	/** Tests: "DVFocusTest [Delay]" triggers Ember focus. */
	UFUNCTION(Exec)
	void DVFocusTest(float Delay = 0.f);
	/** Tests: "DVEmberTest Mode [Delay]": 0 sight, 1 jump and slam. */
	UFUNCTION(Exec)
	void DVEmberTest(int32 Mode, float Delay = 0.f);
	/** Capture: "DVViewTag Tag [Distance] [Height]" frames the actors tagged Tag (e.g. a story scene). */
	UFUNCTION(Exec)
	void DVViewTag(const FString& Tag, float Distance = 1400.f, float Height = 500.f);
	/** Tests: "DVGrenadeTest [Delay]" throws a frag along the current view, like pressing the grenade key. */
	UFUNCTION(Exec)
	void DVGrenadeTest(float Delay = 0.f);
	/** Tests: "DVListMissions" logs every mission in the campaign (title, kind, twists). */
	UFUNCTION(Exec)
	void DVListMissions();
	/** Tests: "DVSpaceTest [Delay]" puts the Raven in front of the nearest reactor vent and fires rockets into it. */
	UFUNCTION(Exec)
	void DVSpaceTest(float Delay = 0.f);

	/** Console (dev): "DVDebugPawns" logs every pawn's class, location and visibility. */
	UFUNCTION(Exec)
	void DVDebugPawns();

	/** Dev/tests: "DVCasualty 0" kills one AI squadmate (KIA), "DVCasualty 1" marks one badly hurt (medbay after the op), "DVCasualty 2" destroys a Bulwark. */
	UFUNCTION(Exec)
	void DVCasualty(int32 Mode);

	/** Dev/tests: "DVWalker 0" kneels the walker now, "1" blows every coupling, "2" puts you on its deck, "3" clears every hostile and silences its cannon (mechanics tests). */
	UFUNCTION(Exec)
	void DVWalker(int32 Mode);
	UFUNCTION(Server, Reliable)
	void ServerDVWalker(int32 Mode);

	/** Tests: "DVBoardTest [Delay]" walks your soldier (real movement input, no teleport) to the walker's ramp, up it,
	 *  and onto the next power coupling, re-trying from the ground if you fall off. Logs each leg of the trip. */
	UFUNCTION(Exec)
	void DVBoardTest(float Delay = 0.f, int32 JumpOffOnce = 0);
	bool bBoardTestJumpOff = false;
	void TickBoardTest();
	/** Tests: "DVHerdTest [Delay]" herds every puffbot into the pen with real movement input (no teleports): it walks
	 *  round to the far side of the nearest loose one, then walks toward the pen behind it. */
	UFUNCTION(Exec)
	void DVHerdTest(float Delay = 0.f);
	void TickHerdTest();
	bool bHerdTest = false;
	FVector HerdLastPos = FVector::ZeroVector;
	double HerdStuckSince = -1.0;
	int32 HerdSidestep = 0;
	double HerdTestStart = 0.0;
	/** Tests: "DVRepairTest [Delay]" walks to each broken windpump and waits beside it. */
	UFUNCTION(Exec)
	void DVRepairTest(float Delay = 0.f);
	/** Tests: "DVChaseTest [Delay]" sprints after the Neon Verge courier with real movement input. */
	UFUNCTION(Exec)
	void DVChaseTest(float Delay = 0.f);
	bool bChaseTest = false;
	bool bRepairTest = false;
	FVector RepairGoal = FVector::ZeroVector;
	bool bBoardTest = false;
	int32 BoardTestStep = 0;
	double BoardTestStart = 0.0;
	UFUNCTION(Server, Reliable)
	void ServerCasualty(int32 Mode);

	/** Console / capture: "DVFlyHome [Delay]" is K: ride a Raven up into the Kestrel (after an operation, or in a town). */
	UFUNCTION(Exec)
	void DVFlyHome(float Delay = 0.f);

	/** Console / capture: "DVInteract [Delay]" boards the nearest vehicle or climbs out (same as Z). */
	UFUNCTION(Exec)
	void DVInteract(float Delay = 0.f);

	/** Console (dev): "DVBoard tank|ltv|gunship [Delay]" walks you to that vehicle and boards it. */
	UFUNCTION(Exec)
	void DVBoard(const FString& Which, float Delay = 0.f);

	/** Console / capture: "DVAutopilot Delay Throttle Steer Up Fire" drives or flies the current vehicle hands-free. */
	/** Tests: "DVStorm [Delay]" brings the next weather front in after Delay seconds. */
	UFUNCTION(Exec)
	void DVStorm(float Delay = 0.f);
	/** Tests: "DVDriveTest Keys CameraYaw [Delay]" holds Keys (e.g. W, WA, S) with the camera turned to CameraYaw, then logs where the vehicle went. */
	UFUNCTION(Exec)
	void DVDriveTest(const FString& Keys, float CameraYaw, float Delay = 0.f);
	UFUNCTION(Exec)
	void DVAutopilot(float Delay, float Throttle, float Steer, float Up = 0.f, int32 Fire = 0);

	virtual void PlayerTick(float DeltaTime) override;
	virtual void SetupInputComponent() override;

	/** Server -> shooter: one of your shots landed (drives the HUD hit marker). */
	UFUNCTION(Client, Unreliable)
	void ClientHitConfirmed(bool bKill, bool bHeadshot);

	double GetLastHitTime() const { return LastHitTime; }
	/** v0.40: where the last few hits on you came from, for the HUD's damage arcs. */
	struct FDamageArc { FVector From; double Time; float Amount; };
	const TArray<FDamageArc>& GetDamageArcs() const { return DamageArcs; }
	UFUNCTION(Client, Unreliable) void ClientDamageTaken(FVector_NetQuantize From, float Amount);
	TArray<FDamageArc> DamageArcs;
	/** v0.42: camera shake as "trauma" (0-1): hits, nearby blasts and heavy recoil add to it, it drains in about a
	 *  second, and the first-person camera shakes by its square (small knocks barely register, big ones rattle). */
	float Trauma = 0.f;
	void AddTrauma(float Amount) { Trauma = FMath::Clamp(Trauma + Amount, 0.f, 1.f); }
	bool IsMemorialOpen() const { return bShowMemorial; }
	bool IsLockerOpen() const { return bShowLocker; }
	double GetArmouryTime() const { return ArmouryTime; }

	/** Console / capture: "DVLoadout N" equips armoury weapon N (0 Bastion, 1 Kite, 2 Halberd, 3 Longreach, 4 Pulse). */
	UFUNCTION(Exec)
	void DVLoadout(int32 Index);

	virtual void AcknowledgePossession(APawn* P) override;

	/** This player's faction standing, mirrored to the server (call-in bonuses read it there). */
	void PushReputation();
	UFUNCTION(Server, Reliable) void ServerSetReputation(int32 Accord, int32 Colonies, int32 FreePorts);
	int32 GetServerRep(int32 Faction) const { return ServerRep.IsValidIndex(Faction) ? ServerRep[Faction] : 0; }
	/** Which faction (if any) gates an armoury weapon, and how much standing it needs. */
	static bool WeaponLock(int32 Index, int32& OutFaction, int32& OutNeeded);
	FString ArmouryNote;
	bool WasLastHitKill() const { return bLastHitKill; }
	bool WasLastHitHeadshot() const { return bLastHitHeadshot; }

protected:
	UFUNCTION(Server, Reliable)
	void ServerRequestRedeploy();

	UFUNCTION(Server, Reliable)
	void ServerEndMission(bool bSuccess);

	UFUNCTION(Server, Reliable)
	void ServerCallOrbitalStrike(FVector_NetQuantize Target);

	UFUNCTION(Server, Reliable)
	void ServerCallIn(uint8 Kind, FVector_NetQuantize Target);

	UFUNCTION(Server, Reliable)
	void ServerRequestAscent();

private:
	void OnRedeployPressed();
	void OnOrbitalPressed();
	void OnSupplyPressed();
	void OnStrafePressed();
	bool DesignateTarget(FVector& OutTarget) const;
	void OnMapPressed();
	void OnFlyHomePressed();
	void OnInteractPressed();
	void OnInteractReleased();
	UFUNCTION(Server, Reliable) void ServerSetReviveHeld(bool bHeld);

	UFUNCTION(Server, Reliable) void ServerEnterVehicle(APawn* Vehicle);
	UFUNCTION(Server, Reliable) void ServerExitVehicle();
	UFUNCTION(Server, Reliable) void ServerEquipLoadout(int32 Index);
	void ShowcaseOrderFlank();
	void CaptureTick();
	void StartCapture();

	FString CaptureName;
	int32 CaptureFramesLeft = 0;
	int32 CaptureIndex = 0;
	float CaptureInterval = 0.f;
	bool bCaptureShowUI = false;
	FTimerHandle CaptureTimer;
	bool bCaptureEveryFrame = false;

	double LastHitTime = -100.0;
	bool bShowMemorial = false;
	bool bShowLocker = false;
	TArray<int32> ServerRep = { 0, 0, 0 };
public:
	/** HUD notes when the takedown prompt was last shown (to label the kill as silent). */
	double LastTakedownPrompt = -100.0;
	/** Set when this player asks for a takedown, so the kill that follows is scored as silent. */
	double LastTakedownRequest = -100.0;
private:
	/** Progression bookkeeping on the owning client. */
	uint8 SeenStage = 0;
	bool bMissionXPAwarded = false;
	void AwardXP(int32 Amount, const FString& Reason);
	void TickProgression();
	UPROPERTY() TObjectPtr<class ACameraActor> MirrorCamera;
	void SetLockerOpen(bool bOpen);
	void OnLockerKey(int32 Field);
	void PushLookToPawn();
	double ArmouryTime = -100.0;
	bool bLastHitKill = false;
	bool bLastHitHeadshot = false;

	FTimerHandle ShowcaseTimer;
};
