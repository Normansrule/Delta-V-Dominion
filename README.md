<h1 align="center">Delta-V: Dominion</h1>

<p align="center">
  <b>Bring your people home.</b>
</p>

<p align="center">
  <a href="../../releases/latest"><img alt="Download for Windows" src="https://img.shields.io/badge/download-Windows%2064--bit-2ea44f?style=for-the-badge"></a>
  <img alt="Version" src="https://img.shields.io/badge/version-0.44-blue?style=for-the-badge">
  <img alt="Engine" src="https://img.shields.io/badge/Unreal%20Engine-5.8-black?style=for-the-badge">
</p>

<p align="center">
  <a href="../../releases/latest"><b>Download</b></a> ·
  <a href="https://normansrule.github.io/delta-v-dominion/"><b>Website</b></a> ·
  <a href="#controls"><b>Controls</b></a> ·
  <a href="#build-from-source"><b>Build from source</b></a> ·
  <a href="#roadmap"><b>Roadmap</b></a>
</p>

<p align="center">
  <img src="docs/media/hero.gif" width="720" alt="Gameplay montage: Red Tide firefight, the Sabre tank, the Raven cockpit, the Marlin in Port Halden, and the flight home into the Kestrel">
</p>

Delta-V: Dominion is a squad-based science-fiction shooter built in Unreal Engine 5 (UE5) with C++. In 2189 a machine
intelligence called CINDER turns Mars's robot foundries against humanity. You lead Delta Squadron off the carrier TAS
Kestrel: fight with three artificial intelligence (AI) squadmates, call down the ship's guns, drive and fly everything
you see, and remember the names of everyone you lose, because death is permanent. It's for players who like tactical
squad shooters with consequences (think Halo or Helldivers, with a memorial wall), and for anyone who wants to read a
working UE5 C++ game that's built in the open, one playable slice at a time. It runs single player today, and co-op
is designed in but not yet tested over two machines.

<p align="center">
  <img src="docs/media/worlds_grid.jpg" width="720" alt="Four of the twenty worlds: a jungle, a glacier, a crystal field and an ocean of islands">
  <br><sup>Four of the twenty worlds, all captured in the engine.</sup>
</p>

### What's new in 0.50: Ember Sight, Ember Slam, and solid ground

<p align="center">
  <img src="docs/media/v050/sight.jpg" width="560" alt="Ember Sight: war-frames marked through the terrain with brackets, distances and signal threads">
  <br><sup>Ember Sight, captured in the engine.</sup>
</p>

- **Ember Sight (press 3).** For six seconds you see CINDER's signal: every war-frame and drone within 60 m is
  bracketed through walls and terrain, with its distance and a faint thread of the signal rising off it. The edges
  of the screen turn cold blue. Press 3 again to close it early. Using it heats your Ember, and the Ember doesn't
  cool while Sight is open.
- **Ember Slam.** In mid-air and more than about 4 m up (after a jump with thrusters, or off a ledge), press
  **crouch** to crash straight down. The shockwave hits everything within 5 m for 60 to 110 damage (more from
  higher), knocks drones out of the sky, and shakes the camera. It adds heat too, so a hot Ember can't slam.
- **Fixed: soldiers falling through the open worlds.** In v0.47 to v0.49 the open-world terrain's collision mesh
  came out far too coarse when the terrain was compressed, and soldiers could drop through the ground. The terrain
  keeps its smaller size, now with collision at full detail. On some worlds (Mars) the start also sat below the
  built ground, so every spawn, site and prop on the open worlds is now placed on the terrain as built, read off the
  mesh itself. Checked on Mars, Kepler, Glacier, Io, Jungle, Crystal and Europa: the player starts on their feet.

<p align="center"><img src="docs/media/v050/mars.jpg" width="720" alt="Mars at dusk from the landing zone: the bunker, the objective beacon, a Bulwark and a CINDER site marker"></p>
- Both new keys can be rebound on the controls screen; the EMBER bar now shows both keys.

### What's new in 0.49: Ember focus, and a squad that shoots down drones

- **Ember focus (single player).** Press **Y** for two and a half seconds of slowed time: the world runs at a
  third of its speed while you move at three quarters, so you can line up shots or clear a doorway. It's the first
  of the Ember powers from the new story. Each use heats your Ember. A new **EMBER** bar sits above the thrusters and
  shows the heat. Past the line on the bar the Ember is too hot to focus until it cools, which takes a few
  seconds. The edges of the screen glow warm while focus is on. Co-op leaves it off, because slowing the world
  would slow everyone. The key can be rebound on the controls screen.
- **Your squad fights drones too.** Squadmates now pick out any CINDER drone they can see within 42 m (if no
  war-frame is closer), aim at it and fire. In testing, the squad shot down a sentry drone on its own.
- **Drones tuned:** they're slower while attacking and a little easier to hit, so a few good bursts bring one
  down. Hunter drones are still tougher.

### What's new in 0.48: CINDER drones take to the air

<p align="center">
  <img src="docs/media/v048/drones.jpg" width="356" alt="Cyan-eyed CINDER sentry drones patrolling over a forge outpost among antenna masts">
  <img src="docs/media/v048/drone_lander.jpg" width="356" alt="A sentry drone hovering over the hull of a crashed CINDER lander">
  <br><sup>Captured in the engine.</sup>
</p>

- **A new enemy: CINDER drones.** Black spheres on spinning rotor arms, with one glowing eye. **Sentry drones**
  (cyan eyes) guard every frontier site in threes. **Hunter drones** (red eyes) roam wide loops across the
  open country in sixes per world, fly faster, hit harder and take more to bring down.
- **How they fight:** they patrol until they see a squad soldier, then close to a stand-off range, circle you and
  fire short bursts of bolts. Their accuracy falls off with range and with how fast you're moving, so keep moving.
  Shoot one from out of sight and it comes for you.
- **Bringing them down:** rifles, blasts and grenades all hit them. A downed drone spins out, falls and bursts on
  the ground. You get a hit marker, a kill feed line and requisition for each one.
- `DVDroneTest [Hunter] [Delay]` (dev console) puts a drone in front of you, for testing.

### What's new in 0.47: a lighter build and a lot more detail

<p align="center">
  <img src="docs/media/v047/site.jpg" width="356" alt="A CINDER forge outpost dressed with generators, cable runs, crates, fuel cells, antenna masts and sentry drones">
  <img src="docs/media/v047/pylons.jpg" width="356" alt="CINDER power pylons striding across the open country with cables slung between them">
  <br><sup>Captured in the engine.</sup>
</p>

- **A lighter build.** Each open-world terrain is now an adaptive mesh: dense where the ground changes and sparse
  where it doesn't, with compact Nanite data. That halves each terrain (about 50 MB to 27 MB), and the generated
  kit is decimated to a sensible budget.
- **Lived-in CINDER sites.** Every site now has humming generators with glowing vents and cable runs snaking
  in to the centre, lots of supply crates and fuel cells, guyed antenna masts with blinking caps, hazard-striped pads,
  barrier lines on the approach, sentry drones hovering overhead and a holo warning sign where you come in.
- **Open country with history.** A line of CINDER power pylons strides across every open world, with its
  insulators glowing and cables slung between them. Burnt-out wrecks from earlier battles lie half-sunk in the ground.
- **Neon on the compound**: roof-edge strips, a holo billboard and lit rings up the comms tower.
- **More detail on the marines**: a glowing IFF strip and battery pack on the back of the helmet, a helmet light,
  a wrist computer with a lit screen, and shoulder pads with unit patches. The sentinel war-frame wears a
  TRELLIS-generated graphite chest plate.

### What's new in 0.46: open worlds, neon CINDER sites, and characters that breathe

<p align="center">
  <img src="docs/media/v046/vista.jpg" width="720" alt="Looking out from above the operation over kilometres of open country to a far mountain range">
  <br>
  <img src="docs/media/v046/spire.jpg" width="356" alt="A CINDER relay spire: a black mast ringed in neon, a pink holo panel, its garrison standing guard">
  <img src="docs/media/v046/frames.jpg" width="356" alt="Two war-frames in the new TRELLIS-generated helmet with a glowing red visor">
  <br><sup>All captured in the engine.</sup>
</p>

- **Open worlds.** Thirteen worlds now run 2.4 km across: the operation sits in the middle, the ring of mesas around
  it drops to low berms you can cross, and open country rolls out to a far mountain range.
- **CINDER sites, a side mission each.** Every open world has four sites out in the frontier, each with its own
  garrison: a neon-ringed **relay spire**, a **forge outpost**, a **crashed lander** still burning and a **signal
  obelisk**. The compass and the HUD mark each one with its name, distance and garrison. Clearing a site pays
  requisition and gets a call on the radio, and clearing all four pays a bonus. Neon light trails lead out to them
  from the operation. Site garrisons don't count toward the operation's own clear, so the side missions stay optional.

<p align="center"><img src="docs/media/v046/sites.jpg" width="720" alt="A forge outpost on Io, a signal obelisk on Gaia, a crashed lander on Kepler and the open plain of Mars"></p>
- **A sci-fi skyline on every world**: a space tether climbing out of the haze with lit rings on it, and the dark,
  neon-banded arcologies of the colony on the horizon.
- **Characters you can talk to at the landing zone**: a quartermaster, a Raven pilot, a field medic and a recon
  sergeant in the cast's uniforms, each with something to tell you.
- **Characters that aren't stiff.** A procedural layer runs on top of every character's animation: breathing in the
  chest and shoulders, a slow weight shift, leaning into turns and forward when running, and when nobody's shooting
  the rifle drops to low ready and the head looks around. It snaps back to ready the moment they're alerted.

<p align="center"><img src="docs/media/v046/idle.gif" width="360" alt="A marine at ease: breathing, weight shifting, the rifle at low ready"></p>
- **Generated kit (TRELLIS).** Two marines now wear a coyote plate carrier, and two war-frame models a graphite
  helmet with a glowing red visor, both generated with Microsoft's TRELLIS (MIT) on a local GPU, textured, and
  fitted to the skeleton in Blender.

### What's new in 0.45: the cast remodelled in Blender, with real faces

<p align="center">
  <img src="docs/media/v045/marine_face.jpg" width="356" alt="An Accord marine aiming, a real human face under the helmet">
  <img src="docs/media/v045/radio_face.jpg" width="356" alt="The radio operator, a different person with a darker skin tone">
  <br>
  <img src="docs/media/v045/rifleman.jpg" width="356" alt="A rifleman in camo fatigues, plate carrier and helmet aiming his rifle">
  <img src="docs/media/v045/warframe.jpg" width="356" alt="A CINDER war-frame with glowing optics and core, aiming">
  <br><sup>All captured in the engine.</sup>
</p>

- **Every character is now modelled in Blender** (`Scripts/blender_cast.py`, run headless): helmets, plate carriers,
  pouches, MOLLE webbing, buckles, boot soles and laces, chin straps and an AR monocle on the marines; side plates,
  cooling fins, cables, hydraulic ram sleeves and toe caps on the war-frames. Every piece is bevelled at real
  widths in centimetres and subdivided where it should be soft, then skinned onto the UE5 skeleton by
  `Scripts/build_characters.py`.
- **Real human faces.** Each marine has their own head built with MakeHuman's MPFB2 for Blender (CC0 assets): a
  different person per role, with their own skin tone and real eyes. The mannequin head is cut away at the collar and
  the new head is welded on and weighted to the neck and head bones, so it moves with the animation.
- `DVViewSoldier` portraits take a height, for close-ups of faces.

### What's new in 0.44: a real cast, modelled and skinned

<p align="center"><img src="docs/media/v044/cast.jpg" width="720" alt="An Accord rifleman, a radio operator and medic from behind, and two CINDER war-frames, each one welded skinned character"></p>

- **Every marine and war-frame is now one finished character.** The cast is no longer a body with parts clipped onto
  its bones. `Scripts/build_characters.py` models each role and model around the UE5 mannequin in its rest pose and
  welds it into a single mesh. It transfers the skin weights from the mannequin and saves the result as a skeletal
  mesh on the UE5 skeleton, with the mannequin's physics for the ragdoll. Plates, pouches and helmets now bend with
  the body instead of floating beside it, and every animation still works.
- **Eight characters:** the rifleman, medic, radio operator and gunner, and the trooper, hunter, breacher and
  sentinel war-frames. Each has its own material slots (uniform, kit camo, polymer, lens, lights, leather, paint,
  chrome, hazard). Your locker paint still recolours your uniform and kit, and optics and lights still go dark when
  a soldier falls.
- The constables and helper-bots keep their old kit for now.

### What's new in 0.43: vehicles, buildings and people that belong

<p align="center"><img src="docs/media/v043/vehicles_towns.jpg" width="720" alt="The LTV by sandbag walls at the landing zone, Rook's Rest main street, its cantina with dressed townsfolk, and Brasshaven's street"></p>

- **Bevelled hulls everywhere.** Every vehicle and ship built from the kit (the LTV, the tank, the APC, the hoverbike,
  the Raven, the Marlin, the walker, the frigate and the Kestrel) now uses properly bevelled plates and rounded tubes,
  so edges catch the light like pressed steel instead of ending in hard grey corners. Decks and hulls stay solid.
- **Buildings with services.** Every building-sized block on every map gets rooftop plant with a fan and a duct,
  downpipes and a conduit run down a wall, a caged wall light, and sometimes an antenna. It's seeded by the
  building's name, so it's the same every time.
- **Townsfolk in clothes.** The people of Rook's Rest, Brasshaven and the other towns now wear ripstop work shirts,
  vests front and back, a soft cap, a hood or a headwrap with dust goggles, a satchel on a strap, a belt and boots.
- **Calmer concrete close up:** flatter cast surfaces with sparse air holes.

### What's new in 0.42: sculpted robots and a camera that feels the hits

<p align="center"><img src="docs/media/v042/characters.jpg" width="720" alt="CINDER war-frames with sculpted armour (a hunter, a sentinel, one from behind) and an Accord marine in a right-sized helmet"></p>

- **War-frames are no longer boxes.** Their armour is now sculpted: a V-shaped cuirass round the chest, a rounded
  helm narrowing into a jaw with the optics in a dark faceplate, domed pauldrons and knee caps, and tapered shells on
  every limb. Each piece is sized to the body underneath, so they read as tall, lean military androids. Hydraulic rams,
  ball joints, the glowing core and the four models (trooper, hunter, breacher, sentinel) are all still there.
- **Marine helmets fit.** The covered helmet, ear defenders, rails, night-vision mount and AR visor are smaller and
  sit closer to the head.
- **The camera feels the fight.** Taking hits, blasts going off near you (grenades, orbital strikes, a vehicle
  cooking off) and heavy recoil shake the view. The shake is smooth, scales with the size of the knock, and settles
  within a second.
- **Calmer concrete:** sparse small air holes instead of a speckled pattern.

### What's new in 0.41: soldiers and machines that look like they came from the real world

<p align="center"><img src="docs/media/v041/characters.jpg" width="720" alt="An Accord marine in camouflage fatigues and a plate carrier beside a CINDER war-frame in graphite armour with hydraulic pistons and a red optic"></p>

- **Real infantry kit.** Accord marines now wear printed four-colour camouflage fatigues in ripstop, and a plate
  carrier with curved plates, a cummerbund, rifle magazine pouches with the magazines showing, an admin pouch and a
  radio. They also have a covered high-cut helmet with rails, a night-vision mount and ear defenders, a balaclava,
  gloves, knee and elbow pads, a holstered sidearm and boots. The near-future edge is a smoked AR visor with its
  readout glowing along the bottom, an IFF strobe and suit lights.
- **Four roles you can tell apart.** Each marine is a rifleman (assault pack and hydration tube), a medic (cross on
  the pack and an armband), a radio operator (hard manpack, whip antenna, link light) or a gunner (heavy pack and an
  ammunition can).
- **War-frames as military robots.** CINDER's frames are graphite armour over a hydraulic endoskeleton. They have
  chrome pistons along the arms, thighs and neck, a glowing core behind a grille, exhaust stacks and hazard markings.
  There are four models: the trooper with a visor slit, the hunter with one big eye and range-finders, the breacher
  with a caged double slit and a riot plate, and the sentinel with three lenses and a sensor mast.
- **Weapons in a service finish:** black polymer and worn painted steel instead of white plastic.
- **Field works on every fortified world.** The compounds have staggered sandbag walls, a line of barrier cubes,
  steel drums and ammunition crates, and concrete barriers with the real sloped profile, and all of it is cover.
- **Controls:** aim and sprint can each be hold or toggle (Settings, Controls).

<p align="center"><img src="docs/media/v041/fieldworks.jpg" width="720" alt="A marine with an assault pack, with sandbag walls, drums and crates by the Red Tide compound behind"></p>

### What's new in 0.40: the graphics and interface overhaul

<p align="center"><img src="docs/media/v040/before_after.jpg" width="640" alt="Tharsis Ridge in 0.39 and 0.40: smooth clay ground and flat boxes before, wind-rippled sand, fractured rock and plated structures after"></p>

- **Every world got a new surface.** A generated library of tiling materials (pebbled earth, fractured layered rock,
  wind-rippled sand, moss, packed snow, hull plating and cast concrete) now covers every terrain, boulder, building
  and vehicle. Each one has real relief in its lighting, and each world tints it its own way. The ground blends from
  soil into rock on the slopes, never visibly tiles, and drifts snow into the hollows on cold worlds.
- **The world coat.** Dust settles on the tops of everything on Mars and Io, snow on the glacier and the ice worlds,
  and grime creeps up from the ground on every crate, wall and truck. On the wet worlds, puddles in the low spots
  mirror the sky, and when a rain squall or monsoon rolls in, the whole map darkens and starts to shine.
- **Grass.** The green worlds (Gaia, Proxima, Kepler, Hollyhock Vale, Emerald Wake, Tidefall, Breakwater) have
  meadows of real blades that sway in the wind.
- **Better light.** Soft sun shadows, a second ground fog that pools in the hollows, the sun glowing through haze,
  a colour grade per world (cool shadows, warm light), local exposure and stronger contact shadowing. Terrain is four
  times denser, with metre-scale lumps and hollows, and every boulder has bedding planes and chips.
- **A title screen.** The game opens on a cinematic title over the turning galaxy: CONTINUE takes you straight into
  the next operation in the campaign, OPERATIONS opens the galaxy map, and THE KESTREL takes you to the hangar.
- **A real pause menu and settings.** Esc pauses: resume, settings, controls, restart the operation, the galaxy map,
  or quit. Settings cover graphics quality (Low to Cinematic), resolution scale, VSync, motion blur, film grain, field
  of view, mouse sensitivity, invert look and master volume, saved as you change them.
- **A new HUD.** Condensed military typefaces; a compass across the top with the objective, extraction and your
  squad on it; health in ten cells with a ghost of what you just lost; a tick for every round in the magazine; and
  red arcs round the crosshair that point at whoever just shot you.
- **Two weapons.** Your armoury pick is your primary and you now carry a secondary (the Halberd breacher, or the
  Kite SMG if the breacher is your primary). **1** and **2** pick, the mouse wheel swaps, and each keeps its own rounds.

<p align="center"><img src="docs/media/v040/title.jpg" width="720" alt="The title screen: DELTA-V DOMINION over the turning galaxy, with Continue, Operations, The Kestrel, Settings, Controls and Quit"></p>

| | |
|---|---|
| <img src="docs/media/v040/jungle_fp.jpg" width="420" alt="Emerald Wake: grass under the canopy, light through the trees"> | <img src="docs/media/v040/glacier_fp.jpg" width="420" alt="White Silence: snow drifted into the hollows, snow on the rocks"> |
| **Emerald Wake**: grass under the canopy | **White Silence**: snow in the hollows and on every rock |
| <img src="docs/media/v040/hud_mars.jpg" width="420" alt="The new HUD on Tharsis Ridge: compass, objective, health cells, magazine ticks and both weapon slots"> | <img src="docs/media/v040/settings.jpg" width="420" alt="The settings screen: graphics, controls and audio rows with arrows"> |
| **The new HUD** | **Settings**, from the title or the pause menu |

<p align="center"><img src="docs/media/v040/meadow.gif" width="640" alt="Grass swaying on Kepler-452b"></p>

<p align="center"><img src="docs/media/v040/worlds_grid.jpg" width="720" alt="Nine worlds in 0.40: Ark Fall, Tidefall, Cold Wake, Gaia Falls, Hollyhock Vale, Prism Fall, Iron Hive, Neon Verge in the rain and Brasshaven"></p>
<p align="center"><sup>Ark Fall, Tidefall, Cold Wake / Gaia Falls, Hollyhock Vale, Prism Fall / Iron Hive, Neon Verge, Brasshaven. All captured in the engine.</sup></p>

<p align="center"><img src="docs/media/v040/pause.jpg" width="640" alt="The pause menu over Tharsis Ridge, with the current objective"></p>

### What's new in 0.39

- **The first space battle: Operation Hullbreaker.** A CINDER frigate has jumped into the Second Fleet's anchorage at
  Sirius. You launch already flying the Raven off an Accord carrier's deck, into a field of asteroids and burning
  ships over a blue world, and burn out the frigate's four reactor vents with rockets while its interceptors make
  attack runs on you. Every fighter and vent is bracketed on the HUD with its range; vents show their health. More
  interceptors launch while the frigate still has vents to protect, and if the Raven goes, so does the op. On the
  galaxy map under Sirius.
- The vehicle key hint now shows your bound keys, sitting clear of the fire-support bar.

<p align="center"><img src="docs/media/space_battle.jpg" width="720" alt="Hullbreaker: the Raven closing on the frigate's reactor vents, then a vent burning out"></p>

### What's new in 0.38

- **Hunt missions**: find and kill the warden running the garrison. It's marked through walls with its range, and when
  it falls the op is won, whatever else is still standing. Every world's run of generated missions now visits all six
  kinds (assault, sabotage, recon, rescue, purge, hunt), and the twists rotate so no one twist dominates a world.
- **A sound pass**: four takes of footsteps for everyone, heard around you; magazine out and in on reloads; the
  grenade's pin and its clink as it bounces; a heavy thud on takedowns; a chime for anything you pick up; UI sounds;
  and an ambience bed for each kind of world (insects and birds under the canopy, surf on the water worlds, the
  crystals' hum, wind elsewhere). Storm fronts swell in as wind or rain and die away after. All sounds are
  synthesized by `Scripts/make_sounds.py`, so there are no licensing questions.

<p align="center"><img src="docs/media/mission_hunt.jpg" width="720" alt="Red Tide 5: Quiet Knife, a hunt mission with the warden marked at 71 metres"></p>

### What's new in 0.37

- **Frag grenades** on G: an over-arm throw that carries over cover, bounces, blinks faster as the fuse burns, and
  blows with real radial damage. Three per life, refilled by supply caches and drops.
- **Emerald Wake** (Wolf 1061 c): a steaming jungle, giant trees and hanging vines, and a stepped temple city.
- **Tidefall** (Teegarden b): an ocean world, a chain of islands to fight along, piers, buoys and a tanker on the reef.
- 20 worlds and **190 missions** in campaign order.

<p align="center"><img src="docs/media/frag_grenade.jpg" width="720" alt="A frag grenade thrown toward the Red Tide compound: in flight, then the blast"></p>

### Contents

[Play](#play) · [Key features](#key-features) · [Progress](#progress-tracker) · [Roadmap](#roadmap) ·
[Gallery](#gallery) · [Setup and usage](#setup-and-usage) · [Controls](#controls) · [Project structure](#project-structure) ·
[Design](#design) · [Under the hood](#under-the-hood) · [Known limitations](#known-limitations) ·
[Contributing](#contributing) · [Credits](#credits-and-originality)

### Play

Every operation is playable. Download the game, open the war table on the Kestrel (or the galaxy map), and press
**PLAY** next to the one you want; the Raven drops you straight in.

| Operation | Where | Rules | |
|---|---|---|---|
| Boot Camp | Copernicus Range, Luna | Training | [![Play](https://img.shields.io/badge/Boot%20Camp-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Red Tide | Tharsis Ridge, Mars | Lethal | [![Play](https://img.shields.io/badge/Red%20Tide-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Ironstride | Arcadia Planitia, Mars | Lethal | [![Play](https://img.shields.io/badge/Ironstride-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Breakwater | Port Halden, Gaia | Lethal | [![Play](https://img.shields.io/badge/Breakwater-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Gaia Falls | Lagos Arcology, Gaia | Lethal | [![Play](https://img.shields.io/badge/Gaia%20Falls-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Glass Ocean | Conamara Chaos, Europa | Lethal | [![Play](https://img.shields.io/badge/Glass%20Ocean-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Forgefall | Loki Patera, Io | Lethal | [![Play](https://img.shields.io/badge/Forgefall-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Ghost Signal | Occator District, Ceres | Lethal | [![Play](https://img.shields.io/badge/Ghost%20Signal-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Cold Wake | New Albion, Proxima b | Lethal | [![Play](https://img.shields.io/badge/Cold%20Wake-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Steamheart | Brasshaven, Wolf 359 | Restrained | [![Play](https://img.shields.io/badge/Steamheart-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Clean Signal | Neon Verge, Luyten's Star | Lethal | [![Play](https://img.shields.io/badge/Clean%20Signal-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Lantern Night | Hollyhock Vale, Tau Ceti | Non-lethal | [![Play](https://img.shields.io/badge/Lantern%20Night-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Iron Hive | Pithead Nine, Barnard's Star b | Lethal | [![Play](https://img.shields.io/badge/Iron%20Hive-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Dust Choir | Rock 114, Epsilon Eridani | Lethal | [![Play](https://img.shields.io/badge/Dust%20Choir-Play-f2b01e?style=flat-square)](../../releases/latest) |
| The Architect | Morrow Station, TRAPPIST-1e | Lethal | [![Play](https://img.shields.io/badge/The%20Architect-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Ark Fall | The ark valley, Kepler-452b | Lethal | [![Play](https://img.shields.io/badge/Ark%20Fall-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Prism Fall | The Singing Fields, Gliese 667 Cc | Lethal | [![Play](https://img.shields.io/badge/Prism%20Fall-Play-f2b01e?style=flat-square)](../../releases/latest) |
| White Silence | Vault Field, Kapteyn b | Lethal | [![Play](https://img.shields.io/badge/White%20Silence-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Emerald Wake | The drowned temples, Wolf 1061 c | Lethal | [![Play](https://img.shields.io/badge/Emerald%20Wake-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Tidefall | The Chain, Teegarden b | Lethal | [![Play](https://img.shields.io/badge/Tidefall-Play-f2b01e?style=flat-square)](../../releases/latest) |
| Hullbreaker | Second Fleet anchorage, Sirius | Space battle | [![Play](https://img.shields.io/badge/Hullbreaker-Play-f2b01e?style=flat-square)](../../releases/latest) |

**Website:** [normansrule.github.io/delta-v-dominion](https://normansrule.github.io/delta-v-dominion/). You can plan an op there and
watch who comes home.

Every screenshot and GIF here was captured from the game itself, rendered off-screen by the engine. There are no
mock-ups and no pre-rendered cinematics.

**Contents:**
- [Key features](#key-features)
- [Progress tracker](#progress-tracker) and [roadmap](#roadmap)
- [Gallery](#gallery)
- [Setup and usage](#setup-and-usage)
- [Project structure](#project-structure)
- [Design](#design), with the website and HUD screenshots
- [Under the hood](#under-the-hood)

---

## Key features

- **A squad that fights with you, and stays dead.** Three AI squadmates take orders (move, hold, regroup,
  suppress, flank), find cover, and revive you. Soldiers have names, ranks and careers. A soldier killed in action
  (KIA) is gone for good, and the wounded sit out missions in the medbay.
- **Real shooting.** Weapons run on Unreal's Gameplay Ability System (GAS), and the server checks every hit before
  any damage lands.
- **Movement with some bounce.** Sprint into a slide, then boost and dash on suit thrusters.
- **Stealth.** Sentries have sight cones that shrink when you crouch. Alarms spread, your squad holds fire until
  you start it, and you can take a sentry down silently from behind.
- **Operations, not arenas.** Clear a position, plant charges, hold against counter-attack waves, then run for the
  extraction ship. Eleven operations across nine worlds plus a training range, picked from a galaxy map built on
  the real Milky Way.
- **Everything is a vehicle.** You can drive or fly every vehicle you see:
  - a tank, a light tactical vehicle (LTV), an armoured personnel carrier (APC) and a hoverbike;
  - the Raven gunship, a vertical take-off and landing (VTOL) craft with hover and jet modes;
  - a missile boat;
  - a 30 m walker you climb aboard and bring down.
- **A home that remembers.** Between operations you walk the Kestrel's hangar. You get there with no loading
  screen: a Raven flies you up from the battlefield and into the carrier. The hangar shows what your operations
  cost: name plates for the fallen, the wounded in medbay beds, crews repairing the ship that brought you back.
- **Rules of engagement that change the fight.** On Brasshaven, a steampunk city with people in its streets, the
  Kestrel refuses fire from orbit, hurting a citizen costs you, and the Guild's clockwork constables wind down
  instead of dying. The objective is a pressure-valve puzzle you solve with your hands, not your rifle. In
  Hollyhock Vale your rifles fire foam: you mend windpumps, lead runaway puffbots home, and hurting a villager
  twice sends you home. In Neon Verge everyone shoots back, and the sample you came for is running away from you.
- **Things to do off the main path.** Every operation map gets intel caches, a survivor to rescue, supply caches and
  wrecks, generated when the operation starts and always reachable from the landing zone. Each operation has
  optional challenges, and they pay requisition you spend on paint schemes at the Kestrel's quartermaster. It's all
  earned in play: no microtransactions, no daily streaks.
- **A town with jobs.** Rook's Rest is a frontier market whose townsfolk talk to you based on your reputation. Its
  job board has contracts you work on your next operations.
- **Your commander.** Customise your commander's look and callsign. Earn experience points (XP), levels and perks,
  and standing with six factions that unlock weapons and support.

---

## Progress tracker

<p align="center"><img src="docs/media/progress/overall.svg" width="720" alt="Overall progress"></p>

The percentages are judged against the plan in [docs/CAMPAIGN.md](docs/CAMPAIGN.md), not against a finished AAA game.
They're updated at each milestone with `python Scripts/make_progress_bars.py`.

| Area | Progress | What's built | What's left |
|---|---|---|---|
| Combat and squad | <img src="docs/media/progress/combat.svg" width="260" alt="85%"> | GAS weapons, two weapon slots, server-checked hits, damage-direction arcs, 3 AI squadmates and orders, revive, stealth, movement kit | Lag-compensated rewind, command wheel |
| Missions and maps | <img src="docs/media/progress/missions.svg" width="260" alt="66%"> | 15 operations on planet maps plus Boot Camp, including Ironstride, Brasshaven, Hollyhock Vale, Neon Verge and four new worlds (Barnard's Star, Epsilon Eridani, TRAPPIST-1e, Kepler-452b); a valve puzzle, repairs, herding, hacks and a chase | The rest of the campaign's maps |
| Vehicles | <img src="docs/media/progress/vehicles.svg" width="260" alt="75%"> | Tank, LTV, APC, hoverbike, Raven (hover/jet), Marlin boat, the Kestrel, the Ironstride walker | A space fighter; AI pilots and drivers |
| Kestrel hub | <img src="docs/media/progress/kestrel.svg" width="260" alt="86%"> | Hangar, war table, armoury, lockers, memorial; fly home and launch out with no loading screen; the hangar remembers | Talking with the crew |
| Towns and factions | <img src="docs/media/progress/towns.svg" width="260" alt="56%"> | Rook's Rest, Brasshaven's Valve Quarter, Hollyhock Vale, 6 factions with standing, 5 contracts, townsfolk who flee gunfire | Town hubs with contracts on the new worlds |
| Co-op | <img src="docs/media/progress/coop.svg" width="260" alt="25%"> | Server-authoritative design, replicated combat and vehicles | Not yet played over two machines; sessions through Epic Online Services (EOS), Easy Anti-Cheat |
| Art and audio | <img src="docs/media/progress/art.svg" width="260" alt="38%"> | Blender-modelled cast: 4 marines with real MPFB2 faces and 4 war-frame robots, TRELLIS-generated kit, procedural idle life; 2.4 km open worlds with neon CINDER sites and a sci-fi skyline; field works props; generated PBR surface library on every terrain, rock, building and vehicle; world coat (dust, snow, wet); grass; per-world grade; new HUD, title screen and menus; generated sounds | Sculpted vehicle and environment models; facial animation; scanned textures; music |
| Campaign and story | <img src="docs/media/progress/campaign.svg" width="260" alt="32%"> | Story bible, mission intros, radio chatter, Acts I and II settings, all three Act IV cure worlds | Cinematics, Acts III and IV, the Static virus arc |

## Roadmap

- [x] Boot Camp, Red Tide and the mission loop
- [x] The galaxy map and six planets
- [x] Vehicles, call-ins, the Bulwark
- [x] Stealth, movement and the downed state
- [x] Operation Breakwater
- [x] The commander, reputation and contracts
- [x] Rook's Rest
- [x] Fly home with no loading screen
- [x] The Kestrel remembers
- [x] The Ironstride walker: board a moving giant, overload its couplings, ride it down
- [x] Launch from the Kestrel to orbit and the galaxy map, and drop from the galaxy map into an operation, with no loading screen anywhere
- [ ] Co-op played and tested over two machines
- [x] Brasshaven (steampunk): restrained rules, clockwork constables, the Steamheart valve puzzle
- [x] Hollyhock Vale (non-lethal): foam, windpumps, puffbots to lead home, the lantern festival
- [x] Neon Verge (cyberpunk): relay hacks under fire, the courier chase to the maglev
- [x] Four more worlds: Iron Hive, Dust Choir, The Architect, Ark Fall
- [x] Camera-relative vehicle controls: the mouse picks the direction, WASD moves relative to it
- [x] Graphics overhaul: generated PBR surfaces, the world coat, grass, soft light and a grade per world (0.40)
- [x] Title screen, pause menu and settings; a new HUD with a compass and damage arcs; two weapon slots (0.40)
- [x] Character design: realistic marine kit with roles, war-frame robot models, field works (0.41)
- [ ] Story missions with cinematic briefings
- [ ] Real art pass: characters, war-frames, vehicles, environments, music

---

## Gallery

In the order they were built. Each one is playable in the current release.

### Boot Camp

The training range on Luna, six weeks before the uprising. Learn the squad orders (F move, X flank, T suppress), the
orbital strike (B) and the movement kit against live-fire targets.

| | |
|---|---|
| ![Boot Camp, first person](docs/media/bootcamp.png) | ![The range from above](docs/media/bootcamp_range.png) |
| **First person** on the range, with Gunnery Sergeant Halloran on the radio | **The range from above**: cover lanes and the target frames |

### Red Tide: the first operation

Tharsis Ridge, Mars. CINDER's war-frames hold a relay bunker:
1. Clear the garrison.
2. Plant charges.
3. Hold for 45 seconds against two waves.
4. Run for the Raven at the landing zone.

<p align="center"><img src="docs/media/operation_redtide.gif" width="640" alt="Red Tide: the squad assaulting the relay bunker at dusk"></p>

| | |
|---|---|
| ![Mission intro](docs/media/title_card.png) | ![War-frames](docs/media/war_frames.png) |
| **Mission intro**: a title card, with Captain Vance on the radio | **Hearthbound war-frames** holding the relay bunker |
| ![Hold the line](docs/media/operation_hold.png) | ![Extraction](docs/media/extraction.png) |
| **Hold** until the charges blow | **Extraction**: Raven Two-One sets down on the landing-zone beacon |
| ![Silent takedown](docs/media/silent_takedown.png) | ![After-action report](docs/media/after_action.png) |
| **Stealth**: a silent takedown; the sentries behind still don't know | **After-action report**: who came back, who's in the medbay, who's gone |

Call in the Kestrel: an **orbital strike (B)**, a **supply drop (N)** or a **Raven strafing run (H)**. Watch out for the
**Bulwark**, a 700 HP heavy war-frame with a rotary cannon.

| | |
|---|---|
| ![Orbital strike](docs/media/orbital_strike.gif) | ![Strafing run](docs/media/strafing_run.gif) |
| ![Supply drop](docs/media/supply_drop.png) | ![Bulwark](docs/media/bulwark.png) |

### The Milky Way is the map

The game opens on the Kestrel's strategic map. It's a procedural Milky Way of about 90,000 stars with the real bar and
spiral arms. Sol and Gaia (Earth) sit in the Orion Spur, and real star systems are at their real positions. Pick a
system, then launch its operation.

| | |
|---|---|
| ![The galaxy](docs/media/galaxy.png) | ![Sol](docs/media/galaxy_sol.png) |

| | | |
|---|---|---|
| ![Europa](docs/media/planet_europa.png) | ![Io](docs/media/planet_io.png) | ![Proxima b](docs/media/planet_proxima.png) |
| **Glass Ocean**, Europa | **Forgefall**, Io | **Cold Wake**, Proxima b |
| ![Ceres](docs/media/planet_ceres.png) | ![Gaia](docs/media/planet_gaia.png) | ![Mars](docs/media/outpost.png) |
| **Ghost Signal**, Ceres | **Gaia Falls**, Earth | **Red Tide**, Mars |

<p align="center"><img src="docs/media/europa_glass_ocean.gif" width="560" alt="Europa's ice under Jupiter"></p>

### Vehicles and the Kestrel

Every vehicle is real and boardable (E). They have hull armour, enemies target crewed vehicles, and a destroyed
vehicle burns out and throws its crew clear.

| | |
|---|---|
| ![Sabre tank](docs/media/tank_assault.gif) | ![Raven flight](docs/media/raven_flight.gif) |
| **M9 Sabre tank** assaulting the bunker | **AV-41 Raven** gunship: hover and jet flight |
| ![Raven cockpit](docs/media/raven_cockpit.gif) | ![Hoverbike](docs/media/hoverbike_ride.gif) |
| **Raven cockpit (V)**: pitch ladder, heading, flares (X) | **VX-3 Skiff hoverbike**: boost and hop |

The **TAS Kestrel** hangar is home base: the war table, the armoury, the barracks lockers and the memorial wall.

<p align="center"><img src="docs/media/kestrel_hangar.gif" width="560" alt="The Kestrel's hangar deck"></p>

| | |
|---|---|
| ![War table](docs/media/kestrel_wartable.png) | ![Armoury](docs/media/kestrel_armoury.png) |
| ![Jackal APC](docs/media/jackal_apc.png) | ![Wreck](docs/media/vehicle_wreck.png) |

### Operation Breakwater

Gaia. CINDER has locked four civilian transports in Port Halden:
1. Knock out the air-defence site so the Ravens can get in.
2. Take the **PB-9 Marlin missile boat** across the strait for the dock key.
3. Hold the docks while the transports sail.
4. Extract.

<p align="center"><img src="docs/media/breakwater_marlin.gif" width="640" alt="The Marlin missile boat in Port Halden's strait"></p>

| | | |
|---|---|---|
| ![The strait](docs/media/breakwater_strait.png) | ![The docks](docs/media/breakwater_docks.png) | ![Mission accomplished](docs/media/breakwater_after_action.png) |
| The strait at dawn | Cranes, quays and the barricaded bridge | **Mission accomplished**, with one killed, one wounded and one promoted |

### Your commander and reputation

At the barracks locker you set your commander's frame, paint, optics and callsign. XP earns levels and perks.
Three powers remember what you do: **Accord Command**, **the Colonies** and **the Free Ports**. Their standing gates
weapons and call-in bonuses. Every planet hides three salvage contracts for the Free Ports.

| | | |
|---|---|---|
| ![Locker](docs/media/commander_locker.png) | ![Standing](docs/media/standing.png) | ![Salvage](docs/media/salvage_contract.png) |

### Rook's Rest: a town between operations

A Free Ports market town on the Tharsis rim at golden hour, one shuttle ride from the hangar. Townsfolk wander and
talk to you differently depending on your standing. Mags Okafor's job board posts contracts that you work on your
next operations, and they pay when you win.

<p align="center"><img src="docs/media/town_walk.gif" width="560" alt="Rook's Rest main street with townsfolk walking"></p>

| | |
|---|---|
| ![The Rusty Rook](docs/media/town_cantina.png) | ![Job board](docs/media/town_board.png) |
| ![Townsfolk](docs/media/town_talk.png) | ![Contract on Red Tide](docs/media/contract_tracker.png) |

### Fly home: no loading screen

After an operation, press **K**. Raven Two-One lifts the squad off the battlefield, flies to the Kestrel holding
station overhead, and lands through the starboard bay. The hangar streams into the hull during the flight.

<p align="center"><img src="docs/media/fly_home.gif" width="560" alt="A Raven flies from the battlefield into the Kestrel's landing bay"></p>

| | |
|---|---|
| ![Lift-off](docs/media/fly_home_liftoff.png) | ![Into the bay](docs/media/fly_home_bay.png) |

**And back out.** In the hangar, the war table (**E**) now puts you in a Raven. It lifts off the pad, slides out of the
hangar mouth over the launch lip, and burns away from the Kestrel toward Mars. As the burn peaks, the screen washes
white for the Lattice jump, and the galaxy map opens out of the white, pulling back from Sol.

| | |
|---|---|
| ![Leaving the Kestrel](docs/media/launch_departure.gif) | ![Arriving on the galaxy map](docs/media/launch_arrival.gif) |
| Off the pad, out of the mouth, burning for the Lattice | Out of the white-out, pulling back from Sol |

**And down again.** Pick an operation on the galaxy map and the jump washes the screen white again. The operation
opens out of it with you already aboard the LZ's Raven, 90 m up. It drops in while the briefing plays on the radio,
flares over the pad and sets down; your squad piles out and the mission clock starts. From the battlefield, to the
Kestrel, to the stars and back down, there's no loading screen anywhere.

<p align="center"><img src="docs/media/descent.gif" width="560" alt="The Raven drops out of the sky onto the landing zone at Tharsis Ridge"></p>

### The Kestrel remembers

The hangar deck shows what your operations cost and won, and it survives quitting and reloading:
- name plates and candles for the fallen, and their lockers sealed;
- the wounded in medbay beds;
- deck crew welding a damaged Raven;
- Bulwark trophies;
- evacuees on the deck;
- a light per operation on the ops board.

Test report: **[docs/TEST_REPORT_KESTREL_REMEMBERS.md](docs/TEST_REPORT_KESTREL_REMEMBERS.md)**.

| | | |
|---|---|---|
| ![Repairs](docs/media/kestrel_remembers_repair.gif) | ![Medbay](docs/media/kestrel_remembers_medbay.gif) | ![Memorial candles](docs/media/kestrel_remembers_memorial.gif) |
| Deck crew welding the Raven | The medbay after Breakwater | Candles under the memorial wall |
| ![Patient](docs/media/kestrel_remembers_patient.png) | ![Sealed locker](docs/media/kestrel_remembers_lockers.png) | ![Evacuees](docs/media/kestrel_remembers_evacuees.png) |

### The Ironstride walker

Arcadia Planitia, Mars. A 30 m Hearthbound walker carries a foundry core across the plain:
1. Wait for it to kneel.
2. Run up the rear ramp and ride its back.
3. Stand at each of its three power couplings until they blow.
4. Hold on when it comes down, then extract.

Its four legs really step. Its cannon marks the ground in red two seconds before the shell lands. Miss the kneel or
fall off, and it comes around and kneels again.

Test report: **[docs/TEST_REPORT_IRONSTRIDE.md](docs/TEST_REPORT_IRONSTRIDE.md)**.

| | |
|---|---|
| ![The walker striding](docs/media/walker_stride.gif) | ![Boarding and overloading](docs/media/walker_board.gif) |
| The walker striding past, legs stepping on the terrain | Up the ramp, onto its back, overloading the couplings |
| ![Kneeling](docs/media/walker_kneel.png) | ![The last coupling](docs/media/walker_last_coupling.png) |
| Kneeling with the ramp down: board now | The last coupling blows |

### Brasshaven: Operation Steamheart

Wolf 359 b, eighty years off the Lattice. Somebody fed forged punch-cards to the Guild's clockwork constables, and
the Steamheart, the one foundry the Static can't touch, is running toward red:
1. Wind the constables down. They're Guild property: they slump where they stand instead of dying.
2. Balance the Steamheart by hand. Three valves feed three gauges through shared pipes, so every turn moves more than
   one needle. Get all three into the green.
3. Hold the street for 45 s while it relights, then extract.

Civilians are on the streets. The Kestrel won't fire from orbit, the Raven won't strafe, and every citizen you hit
costs standing with the Guild Council, the game's fourth faction.

Test report: **[docs/TEST_REPORT_BRASSHAVEN.md](docs/TEST_REPORT_BRASSHAVEN.md)**.

<p align="center"><img src="docs/media/brasshaven/brass_street.gif" width="720" alt="The Valve Quarter's main street, constables winding down"></p>

| | |
|---|---|
| ![The Steamheart manifold](docs/media/brasshaven/brass_manifold.png) | ![Turning a valve](docs/media/brasshaven/brass_valve_hud.png) |
| The Steamheart's manifold: three valves, three gauges, shared pipes | Turning valve B: the readout shows which gauges it feeds |
| ![A wound-down constable](docs/media/brasshaven/brass_wound_down.png) | ![The airship](docs/media/brasshaven/brass_airship.png) |
| A constable, wound down, waiting for the Guild | A Guild airship at its mooring mast over the rooftops |
| ![The Steamheart foundry](docs/media/brasshaven/brass_foundry.png) | ![After action](docs/media/brasshaven/brass_after_action.png) |
| The Steamheart's gear and stacks | The after-action report counts the civilians you fired on |

### Hollyhock Vale: Operation Lantern Night

Tau Ceti f, a village raised by a kindly caretaker AI called Nana Bramble. A storm and the Static frightened her helper
bots and scattered everything:
1. Calm the helper bots. Your rifles fire foam here, and the helpers slump, still, instead of dying.
2. Mend the three windpumps: stand beside each one until its sails turn again.
3. Bring the puffbots home. Walk up to one gently and it follows you like a duckling; sprint at it and it scatters.
   Near the barn they trot into the pen by themselves.
4. Stay for the lantern festival, then extract.

Non-lethal rules: no fire from the sky, and hurting a villager twice sends you home. Hollyhock Vale is the fifth
faction.

Test report: **[docs/TEST_REPORT_HOLLYHOCK.md](docs/TEST_REPORT_HOLLYHOCK.md)**.

<p align="center"><img src="docs/media/hollyhock/holly_festival.gif" width="720" alt="Lantern fireworks over Hollyhock Vale"></p>

| | |
|---|---|
| ![The festival square](docs/media/hollyhock/holly_square.png) | ![A puffbot following](docs/media/hollyhock/holly_follow.png) |
| The festival square, the maypole and the puffbots | Walk up gently and a puffbot follows you |
| ![A storm-broken windpump](docs/media/hollyhock/holly_windpump.png) | ![The vale](docs/media/hollyhock/holly_vale.png) |
| A storm-broken windpump, one sail hanging | The whole vale: terraces, cottages, the glasshouse and the barn |

### Neon Verge: Operation Clean Signal

An orbital megacity over a black lake, where data brokers sell CINDER's secrets to anyone. Juno Kade holds the one
clean sample of the Static:
1. Clear Halcyon's rented war-frames off the broker district.
2. Hack three relay masts. Each upload takes seven seconds at the terminal, and each one calls in a response team.
3. Her courier bolts with the sample. He's faster than a walk and slower than a sprint, and you can't shoot him: run
   him down before he reaches the maglev.
4. Extract from the deck.

Test report: **[docs/TEST_REPORT_NEONVERGE.md](docs/TEST_REPORT_NEONVERGE.md)**.

<p align="center"><img src="docs/media/neonverge/neon_chase.gif" width="720" alt="Sprinting after the courier through the broker district"></p>

| | |
|---|---|
| ![Megaspires on the lake](docs/media/neonverge/neon_lake.png) | ![The broker street](docs/media/neonverge/neon_street.png) |
| The Ninth Ring from over the lake | The broker street, skybridges overhead |
| ![Caught](docs/media/neonverge/neon_caught.png) | ![The maglev](docs/media/neonverge/neon_maglev.png) |
| Caught, sample intact | The maglev platform he was running for |

### Four more worlds

The galaxy's empty systems now each have an operation, with points of interest, challenges and the quartermaster's
requisition like every other map.

| | |
|---|---|
| <img src="docs/media/worlds_barnard.jpg" width="420" alt="Pitheads and a belt gantry under a red sun on Barnard's Star b"> | **Iron Hive**, Barnard's Star b. Frost on rust under a dim red dwarf: pitheads, belt gantries, an ore railway and the drone assembly yards. |
| <img src="docs/media/worlds_eridani.jpg" width="420" alt="An airless rock lit by a hard white sun with boulders drifting overhead"> | **Dust Choir**, Epsilon Eridani. An airless rock in the debris ring; hard light, black sky, boulders drifting overhead and casting shadows across the fight. |
| <img src="docs/media/worlds_trappist.jpg" width="420" alt="White research pods on stilts in a pink twilight"> | **The Architect**, TRAPPIST-1e. Eternal twilight on a tidally locked world. Morrow Station's pods on stilts, three sister worlds in the sky. |
| <img src="docs/media/worlds_kepler.jpg" width="420" alt="Green hills, trees and the broken hull of the colony ark"> | **Ark Fall**, Kepler-452b. A green super-Earth, thickets and trees, and the colony ark broken across the valley with twenty thousand sleepers aboard. |

### No edge to the world

Past the playable ground, every map has three rings of mountain ranges kilometres out, fading into the haze, so the
world reads as going on forever. Neon Verge's megacity keeps going past the lake in every direction. Worlds without
air, and night worlds, have a real star sky with the galaxy's band across it, and so does the view out of the Kestrel's
hangar. The ground itself is layered: tone that changes over kilometres, patches, stones and their cracks, grit, and
thousands of pebbles, stones and scree scattered on top when a level starts.

| | |
|---|---|
| <img src="docs/media/horizon_europa.jpg" width="420" alt="Europa's ice field with stones in the foreground, ranges behind and stars overhead"> | <img src="docs/media/horizon_verge.jpg" width="420" alt="Neon Verge's street with lit towers beyond it under a starry sky"> |
| <img src="docs/media/horizon_kestrel.jpg" width="420" alt="The Kestrel's hangar looking out of its mouth at Mars and the stars"> | <img src="docs/media/ui_galaxy_panel.jpg" width="420" alt="The galaxy map's system panel with PLAY buttons and keycaps"> |

Buttons and prompts follow the console shooters: glass panels with a hairline border and an accent rule, PLAY
buttons that fill with amber on hover, and every key prompt drawn as a keycap.

### Who you fight beside, and who you fight

Every soldier now wears a kit-bashed armour set bolted to the skeleton, so it moves with every animation and each side
has its own silhouette, not just its own paint. **Accord marines**: a rounded helmet with a cyan visor and comms boom,
a plate carrier with pouches and a unit light, a pack with a whip antenna, shoulder, thigh and shin plates over a dark
undersuit (your locker paint goes on the plates). **CINDER war-frames**: an angular helm with a red optic slit and
sensor spikes, a heavy chest with a glowing core, ribbed abdomen, back exhausts and big pauldrons with red seams.
Brasshaven's **constables** wear brass bell helmets with twin amber lenses and a boiler on the back; Nana's
**helper-bots** have round dome heads and rosy eyes. Optics go dark when a wearer goes down. Your own helmet stays out
of your first-person view.

<img src="docs/media/characters_before_after.jpg" width="720" alt="Before and after: marines and war-frames">

<img src="docs/media/characters_factions.jpg" width="720" alt="A Brasshaven constable and a Hollyhock helper-bot">

### Story in the scenery

Every combat world now carries six small scenes that say what happened before you landed: a Raven that came down
hard, still burning; three war-frames where a patrol stopped them; a refugee camp with tents round a fire and washing
on a line; a field memorial of rifles planted with helmets on the stocks; a half-looted supply dump; and CINDER's
relay mast cut down with its beacon still blinking.

<img src="docs/media/story_scenes.jpg" width="720" alt="A refugee camp, a field memorial, a felled relay mast and a crashed Raven">

### The campaign: 190 missions, in order

Every operation world now carries a run of ten missions: its story operation, then nine generated from templates and
twists, the same for everyone who plays that world. Templates: **Assault** (clear the garrison), **Hunt** (kill the marked warden), **Sabotage** (clear,
plant, hold, extract), **Recon** (recover five intel caches; the garrison is optional), **Rescue** (bring three
survivors home) and **Purge** (clear it while reinforcements keep landing). Twists stack as you go deeper: a reinforced
garrison, no fire support, weather fronts every minute, or an eight-minute clock. The campaign runs in order: a world's
story operation opens when the one before it is won, and its missions open one after another. The galaxy panel shows
how far through each world you are and what PLAY will launch next. (`-DVUnlockAll` on the command line opens
everything.) Adding a world adds ten missions; that is how this grows toward hundreds.

| | |
|---|---|
| <img src="docs/media/campaign_galaxy.jpg" width="420" alt="The galaxy panel with missions done per world and locked operations"> | <img src="docs/media/mission_recon.jpg" width="420" alt="Red Tide 4: Deep Recon, recover all five intel caches"> |
| <img src="docs/media/worlds_glacier.jpg" width="420" alt="White Silence on Kapteyn b: snowfields and blue ice spires"> | <img src="docs/media/worlds_crystal.jpg" width="420" alt="Prism Fall on Gliese 667 Cc: glowing crystal fields at dusk"> |

Two new biomes: **White Silence** on Kapteyn b, a glacier world of snowfields and blue ice spires where blizzards blind
everyone, and **Prism Fall** on Gliese 667 Cc, fields of glowing crystal growing out of violet rock, with giant spires
on the rim.

### Weather that changes the fight

On seven worlds a front rolls in every couple of minutes: a dust storm on Mars and Ironstride, ash fall on Io, an ice
storm on Barnard's Star, fog banks on Proxima, rain squalls on Gaia and Kepler. The air thickens and every sentry's
eyes shorten to about 20 m until it clears. Halloran calls it ten seconds out. Move in the storm, hold in the clear.

<img src="docs/media/storm_mars.jpg" width="640" alt="A dust storm over the Red Tide compound, the HUD saying the sentries are blind past 20 m">

Each assault map now paces its fight: a light forward picket halfway out, the mid line, then the compound, with a red
beacon column over the objective you can steer by from anywhere. Health reads at a glance: damage drops the bar at
once while a pale ghost of what you lost drains after it, heavy hits flash, and under a quarter the screen edges
close in and beat.

### Driving

Every vehicle steers the way the camera looks. **W** drives toward where you're aiming, **A** and **D** toward the
left and right of your view, **S** backs up, and with no keys held the vehicle keeps its heading. The car and the tank
turn their wheels toward that direction; the hoverbike, the boat and the Raven turn on the spot.

### Things to do on every map

Every operation now has more to it than its objective:
- **Points of interest**, generated when the operation starts: three intel caches, a survivor in a crashed pod, two
  supply caches and two wrecks. They're placed by a small pipeline modelled on Azgaar's Fantasy-Map-Generator
  (settings, then generators, then world data, then a renderer). It uses mapgen4-style Poisson-disk sampling, and
  every spot is checked like a Wave Function Collapse constraint: it has to be flat, walkable, reachable from the
  landing zone and clear of the fighting.
- **Challenges** on each operation: recover all the intel, get the survivor out, bring everyone home, win in under nine
  minutes, and hurt no civilians on restrained worlds. The first time pays in full; doing one again pays a fifth.
- **Requisition and the quartermaster.** Everything you earn in the field buys paint schemes at the Kestrel's
  quartermaster, each one named after a world. There's no real money anywhere in the game.

Test report: **[docs/TEST_REPORT_THINGS_TO_DO.md](docs/TEST_REPORT_THINGS_TO_DO.md)**.

| | |
|---|---|
| ![Points of interest](docs/media/retention/points_of_interest.jpg) | ![Play buttons on the galaxy map](docs/media/retention/galaxy_play.png) |
| An intel cache, the survivor's pod, a supply cache and a wreck | A PLAY button on every operation |
| ![The quartermaster](docs/media/retention/quartermaster.png) | ![Challenges on the after-action report](docs/media/retention/after_action_challenges.png) |
| The quartermaster: paint schemes for requisition | Challenges met, on the after-action report |

---

## Setup and usage

### Download and play (Windows 10 or 11)

**[Download the latest release](../../releases/latest)** (`DeltaVDominion-Win64.zip`, about 560 MB). Unzip it anywhere
and run `DeltaVDominion.exe`.

Or install it with one line in PowerShell. This puts the latest release in `%LOCALAPPDATA%\DeltaVDominion`, adds
shortcuts, and updates the game if you run it again:

```powershell
irm https://raw.githubusercontent.com/Normansrule/delta-v-dominion/main/Installer/Install-DeltaVDominion.ps1 | iex
```

You'll need:
- a 64-bit Windows PC;
- a graphics card (GPU) that runs DirectX 12: a GTX 1060, an RX 580, or better;
- 8 GB of memory (RAM).

On Linux, try Steam Proton. On a Mac, use a Windows virtual machine or a cloud PC.

### First steps

The game opens on the title screen. **CONTINUE** drops you into the next operation in the campaign; or:
1. Pick **THE KESTREL** to go aboard the carrier (or **OPERATIONS** for the galaxy map, then Sol and **1**).
2. Walk to the war table and press **E** to pick an operation. Boot Camp on Luna teaches the squad orders and
   call-ins.
3. When an operation ends, press **K** to fly home in a Raven, or **Enter** to redeploy.

### Controls

The standard PC shooter layout. Press **Esc** at any time to pause: from there, **Controls** lists every binding
(click one, press the key you want, and it is saved and shown on every prompt) and **Settings** has graphics, view,
mouse and sound options.

<img src="docs/media/controls_screen.jpg" width="640" alt="The controls screen: every binding grouped into movement, combat, squad, fire support, vehicles and general">

| Key | Action | Key | Action |
|---|---|---|---|
| WASD / Mouse | Move / look | E | Use, board, pick up; hold to revive a squadmate |
| Space | Jump; in the air, **thruster boost** | F | Melee: **silent takedown** behind an unaware sentry |
| Shift | Sprint | Ctrl / C | Crouch; **slide** while sprinting |
| LMB / RMB | Fire / aim down sights | R | Reload |
| Q | Lean left (E leans right while aiming) | Left Alt | **Thruster dash** |
| Middle mouse | Squad: move or attack where you aim | Z / V | Squad: hold / regroup on me |
| T / X | Squad: suppress / flank target | B / N / H | Orbital strike / supply drop / strafing run |
| Tab | Galaxy map (after a mission) | K / Enter | Fly home / redeploy (Enter also buys at the quartermaster) |
| Esc | Pause menu: settings (aim/sprint hold or toggle), controls, restart, quit | 1 / 2 / wheel | Primary / secondary weapon / swap |
| G | Throw a frag grenade | 1-4 | Customise your commander at the locker |
| **Driving** | Mouse aims where you go, W toward it, A/D toward the left/right of your view, S back up, Space handbrake, LMB fire | **Flying** | WASD move relative to the camera, Space climb, Ctrl descend, G jet mode, C camera, X flares |

LMB and RMB are the left and right mouse buttons.

### Build from source

You need **Unreal Engine 5.8** (from the Epic Games Launcher) and **Visual Studio 2022 Build Tools**, with
*Desktop development with C++* and the *.NET Framework 4.8 SDK* (software development kit) component.

**On Windows:** double-click `DeltaVDominion.uproject` and let it build. Or right-click it, choose *Generate Visual
Studio project files*, open `DeltaVDominion.slnx`, pick *Development Editor / Win64*, and build.

**From an Ubuntu terminal under the Windows Subsystem for Linux (WSL), in any directory:**

```bash
# Where the project lives on Windows (change it if you cloned somewhere else)
DV="/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/Desktop/Delta Force Dominion Game/DeltaVDominion"
alias dv='bash "$DV/Scripts/dv.sh"'

dv build      # compile the C++ (editor target)
dv editor     # open the Unreal Editor on the Boot Camp map
dv play       # play standalone in a window
dv map        # regenerate every map from the Python builders
dv capture    # re-render the screenshots and GIFs in docs/media
dv package    # build Build/Release/DeltaVDominion-Win64.zip
```

The repository stores its binary assets with Git Large File Storage (LFS), so install `git-lfs` before cloning.

### The website

The site lives in `docs/` as plain HTML, CSS and JavaScript, with no build step. To preview it locally, run:

```bash
python -m http.server 8765 --directory docs
```

Then open http://localhost:8765. To publish it, go to GitHub, open *Settings*, then *Pages*, and deploy from the
`main` branch, folder `/docs`. A few handy URL options:
- `?theme=light` or `?theme=dark` forces a mode;
- `?autoplay` runs one planned op on load;
- `#ops` jumps to the planner.

The site's images are WebP copies in `docs/site/img/`. Git Large File Storage files (the PNGs and JPGs in
`docs/media/`) can't be served by GitHub Pages, so the site doesn't use them.

### Developer console

Press `~` in a development build. These commands are how the screenshots and tests in this repo were made:

| Command | What it does |
|---|---|
| `DVShowcase 0`..`6` | Jump to a map's showcase camera |
| `DVCapture Name Frames Interval Delay UI` | Render frames off-screen to `Saved/Screenshots` |
| `DVEndMission 1` / `DVFlyHome` / `DVLaunch` / `DVLaunchOperation N` | End the operation as a win / fly home / leave the Kestrel for the galaxy map / launch operation N from the galaxy map |
| `DVWalker 0`..`3`, `DVBoardTest` | Ironstride tests: kneel, collapse, deck, clear the field; scripted boarding |
| `DVValve 0`..`2` [Times], `DVValve -1` | Brasshaven: turn a valve, or solve the manifold the way a player would |
| `DVPointsTest [Delay] [Away]`, `DVBuy` | Visit every point of interest (or just look at each); buy at the quartermaster |
| `DVRepairTest`, `DVHerdTest`, `DVChaseTest` | Mend every pump or hack every relay; lead every puffbot home; sprint after the Neon Verge courier (all with real movement) |
| `DVClearHostiles`, `DVCivilianTest` | Take every hostile out one by one; fire on the nearest citizen (rules of engagement test) |
| `DVCasualty 0`..`2` | Kill or wound a squadmate, or destroy a Bulwark (tests the Kestrel's memory) |

---

## Project structure

```
DeltaVDominion/
  Source/DeltaVDominion/
    Core/         game mode and mission flow, game state, player controller, roster and saves,
                  the commander profile, call-ins, the flight home (DVAscent), the hangar's memory
    Characters/   soldier, movement, squad AI and cover, the Bulwark, townsfolk
    Combat/       Gameplay Ability System attributes, effects, fire and reload abilities, weapon data and loadouts
    Vehicles/     ground vehicles, the Raven, hoverbike, boat, the Kestrel, the Ironstride walker, shared seat kit
    Strategy/     the procedural Milky Way and the galaxy map
    UI/           DVHUD: the whole heads-up display (HUD), drawn on the canvas
    Net/          rate limiting for server calls
  Scripts/        Python map builders (galaxy, planets and towns, the Kestrel, Boot Camp),
                  generated textures and sounds, capture, packaging, progress bars
  Content/        generated maps, materials and sounds; UE5 sample mannequins and weapons
  docs/           the website (index.html, site/ for its CSS, script and images) plus CAMPAIGN.md (the story and
                  production plan), test reports, publishing notes, and the README media
  Installer/      the one-line Windows installer
```

Every map is generated by a Python script that runs inside the Unreal Editor. To change a world, edit its builder
(for example `Scripts/build_planet_map.py -biome=ironstride`) and rebuild rather than editing the map by hand.

---

## Design

The look is called **Flight Deck, with a bit of Roll Call**. Everything you touch, in the game and on the website, is
styled like the painted markings on the Kestrel's hangar deck: flat amber bands on gunmetal, stencil lettering, pads
and lanes. The part of the game that's about loss, the memorial and the fallen, is set apart in brass, like a name
plate on a wall.

| | |
|---|---|
| ![Website hero, dark mode](docs/media/design/site_hero_landed_dark.png) | ![Website hero, light mode](docs/media/design/site_hero_light.png) |
| The website at night: scroll and Raven Two-One lands on pad two | The same deck in light mode, a sunlit deck |
| ![The operation planner](docs/media/design/site_ops_dark.png) | ![The roll call wall](docs/media/design/site_roll_names_dark.png) |
| The centerpiece: plan an op with the game's squad orders and run it | Soldiers lost in your ops go on the roll call wall |

<p align="center">
  <img src="docs/media/design/site_mobile_dark.png" width="260" alt="The website on a phone, dark mode">
  <img src="docs/media/design/site_mobile_ops_dark.png" width="260" alt="The operation planner on a phone">
  <img src="docs/media/design/site_mobile_light.png" width="260" alt="The website on a phone, light mode">
</p>

### The cinematic layer

The website's second pass borrows three ideas from the best scroll and motion work on the web (Apple's product pages, Igloo, Dogstudio, Bruno Simon, Rive, 1minus1). It takes one principle from each and copies none of their designs:
- **A pinned flight home.** Scroll scrubs 139 real in-engine frames of the Raven flying from Tharsis Ridge into the Kestrel's bay, with four beats of copy. This is Apple's image-sequence idea, using our own capture.
- **A 3D war table.** The nine worlds sit on an amber ring in three.js. Drag it and it springs to the nearest world, or click a planet. The tab list beside it is the real, keyboard-accessible control, and the card shows each world's rules of engagement.
- **A statement that inks itself in.** Each word lights up as you read down the page; the keywords light in amber.

Reduced motion swaps the flight for four stills and the statement for plain text. If WebGL isn't available, the war table is hidden and the list still works.

| | |
|---|---|
| ![The flight home, scrubbed by scroll](docs/media/design/site_flight_c.png) | ![The 3D war table](docs/media/design/site_worlds_holly.png) |
| The flight home, scrubbed by scroll | The war table: Hollyhock Vale, non-lethal rules |

### The system

- **Colour.** One ground, one ink, one accent.
  - Dark mode: gunmetal `#111315` with ink `#ECEDEE`.
  - Light mode, the sunlit deck: `#E8E5DE` with ink `#15171A`.
  - The accent is deck-crew amber `#F2B01E`, and it only marks what you can act on: buttons, the selected order, the
    objective band.
  - Cyan is the Kestrel, red is the enemy, and brass `#D0AB72` is for the fallen.
  - Surfaces are separated by a step in tone, never by lines or shadows.
  - Every text pair was checked against the 4.5:1 contrast ratio. The lowest is 4.7:1, in light mode.
- **Type.**
  - Two faces: Barlow Condensed, which reads like deck stencil, for headings and buttons, and Source Sans 3 for
    reading.
  - Five sizes do all the work. Headlines run from 3.6 rem up to 10.5 rem, with tight leading.
  - Body text is 18 px at 1.55 line height and stays under about 62 characters per line.
- **Space.**
  - One scale: 4, 8, 12, 16, 24, 32, 48, 64 and 96 px.
  - The gap between sections (96 to 200 px) is always bigger than any gap inside one.
  - Outer margins are equal: 16 px on a phone, up to 56 px on a wide screen.
- **Layout.** Sections are deck lanes. Each one changes the field tone and has its own composition: statements beside
  frames, the planner board, the wall of plates, a gallery with one large frame. There are no card grids of identical
  boxes.
- **Motion.**
  - **The one authored moment is the hero.** As you scroll, a Raven comes in over the deck, its shadow converges,
    and it settles on pad two. Then the pad lights go green and the status line reads "Down and locked".
  - **Springs** move it and the squad markers on the planner (stiffness 170, damping 26). They feel heavy without
    slowing anything down.
  - **Buttons** press to 97% in 160 ms.
  - **Radio lines and plates** rise 8 px with a strong ease-out.
  - **Reduced motion:** if you've asked your system for it, the Raven is already down and nothing travels.
- **States.** Every part has its quiet and broken states written out:
  - Loading: frames show a soft tone that breathes while they load.
  - Error: a frame that fails to load says so and shows its description, and an order that can't be carried out says
    why ("that's solid rock").
  - Empty: the wall says "No names yet. Keep it that way."
- **Access.**
  - Everything works from the keyboard: a skip link, a visible amber focus ring, and the map driven with the arrow
    keys and Enter.
  - The game's own order keys (F, T, X, G, V) work on the map.
  - Every control is at least 44 px.
  - The radio log is announced to screen readers.

**In the game,** the same system is drawn on the HUD in C++ (`Source/DeltaVDominion/UI/DVHUD.cpp`):
- 13 colour tokens and a six-step type scale.
- A painted amber band carries the mission and clock, the job board title and the after-action result (red on a
  loss).
- The fallen get brass plates on the after-action report and the memorial wall.
- Toasts come in over 180 ms with an ease-out and leave in 150 ms.
- Prompts you see constantly don't animate at all.

| | |
|---|---|
| ![Combat HUD, before and after](docs/media/design/hud_combat_before_after.jpg) | ![After-action report, before and after](docs/media/design/hud_after_action_before_after.jpg) |
| Combat HUD, before (left) and after: the mission and clock on an amber deck band | After-action report: the result painted across the deck, the fallen on brass plates |
| ![Job board, before and after](docs/media/design/hud_board_before_after.jpg) | ![The memorial](docs/media/design/hud_memorial_after.jpg) |
| Job board: a painted title band, tighter rows, nothing underneath | The memorial wall: every name on a brass plate |

What it avoids on purpose: gradients, glows on things at rest, glass panels, decorative icons, tiny tracked capital
labels, and copying from the games it learns from. The reference games are studied for one principle at a time:
- Red Dead Redemption 2's camp: a home that reacts to you;
- Shadow of the Colossus: scale;
- Star Wars Outlaws: hubs and reputation.

The guidance came from three design references: Impeccable (audit), taste-skill (house rules), and Emil Kowalski's
design-engineering notes (motion).

---

## Under the hood

In the diagrams below, an RPC is a remote procedure call (a message from a player's machine to the server), and
ADS means aiming down sights.

```mermaid
flowchart LR
    subgraph Player["Player machine"]
        PC[DVPlayerController] --> S[DVSoldierCharacter]
        S --> CMC[DVCharacterMovementComponent<br/>predicted sprint / ADS]
        S --> ASC[AbilitySystemComponent]
        ASC --> FIRE[DVGA_FireWeapon<br/>local prediction + target data]
        ASC --> REL[DVGA_Reload]
        S --> CMD[DVCommandComponent<br/>F G V T X orders]
    end

    subgraph Server["Server (listen host or dedicated)"]
        GM[DVGameMode] --> ROSTER[DVRosterSubsystem<br/>named soldiers, KIA, XP]
        ROSTER --> SAVE[(DVSaveGame<br/>SHA-1 checksummed)]
        GM --> SQUAD[DVSquadAIController x3]
        SQUAD --> COVER[DVCoverQuery<br/>navmesh cover search]
        VAL{{Server hit validation<br/>rate, ammo, LOS, range,<br/>aim cone, ping tolerance}}
        VAL --> DMG[DVDamageEffect<br/>headshot x2.5, armour]
        DMG --> ATTR[DVAttributeSet<br/>Health, Armor, Suppression]
    end

    FIRE -- "hits as target data" --> VAL
    CMD -- "rate-limited RPC" --> SQUAD
    ATTR -- "out of health" --> GM
```

### A shot, from start to finish

```mermaid
sequenceDiagram
    participant C as Shooter (client)
    participant S as Server
    participant V as Victim
    C->>C: Trace on Weapon channel, play muzzle/tracer at once
    C->>S: Target data (hits, origin, timestamp)
    S->>S: Fire rate, ammo/heat, pellet count, origin, range,<br/>aim angle, line of sight, ping-scaled position check
    alt valid
        S->>V: Apply DVDamageEffect (SetByCaller damage)
        S-->>C: Ammo/heat replicate (prediction confirmed)
        S->>S: Near-misses add Suppression to nearby enemies
    else rejected
        S->>S: Hit dropped and logged (LogDVNet)
    end
```

### Squad orders

```mermaid
stateDiagram-v2
    [*] --> Follow
    Follow --> MoveTo: F
    Follow --> Hold: G
    Follow --> Suppress: T
    Follow --> Flank: X
    MoveTo --> Follow: V (regroup)
    Hold --> Follow: V
    Suppress --> Follow: V
    Flank --> Follow: V
    state Flank {
        [*] --> FirstBotSuppresses
        [*] --> OthersSwingWide
        OthersSwingWide --> Engage
    }
```

### Campaign attrition

```mermaid
flowchart TD
    M[Mission ends] --> XP[XP, kills, promotions]
    M --> KIA[KIA: permanent, saved instantly]
    M --> W{Lost more than half health?}
    W -- yes --> MED[Medbay: sits out 2 missions]
    W -- no --> READY[Ready]
    KIA --> R{Manpower left?}
    R -- yes --> REC[Recruit greener replacements]
    R -- no --> CON[Emergency conscripts<br/>bDireStraits = true]
```

---

## Wiring up real art (in the editor)

- **Soldier:** make `BP_Soldier` from `DVSoldierCharacter`; set `Mesh` (with a physics asset for
  per-bone hits/headshots), `FirstPersonMesh`, anim blueprints. The grey-box body hides itself
  once a mesh is set. Use it as `DefaultPawnClass` and `SquadmateClass` on a `DVGameMode` child.
- **Weapons:** Data Asset > `DVWeaponData` per weapon (M9 Bastion, Kite, Halberd with
  `PelletsPerShot` 8, Longreach, Pulse Carbine with `bUsesHeat`). Assign mesh, muzzle socket,
  Niagara muzzle/tracer/impact, sound, montages. Grey-box rifle and tracers are used until then.
- **Enemies:** place soldiers with `TeamId = 2` (Hearthbound). Squad and player are `TeamId = 1`.

## Security and anti-cheat

- The server decides where everyone is (`ClientAuthorativePosition=false`). Sprinting and aiming down sights are predicted on the client, so they still feel instant.
- Every hit is re-validated on the server (see the sequence diagram); clients never apply damage.
- Calls from players to the server (remote procedure calls, or RPCs: fire, reload, lean, orders) are rate limited.
- Saves carry a checksum and are rejected if they've been edited. In co-op, only the host's save counts.
- EOS and Easy Anti-Cheat are set up as a config template in `Config/DefaultEngine.ini`. Fill in your own portal credentials to switch them on.

---

## Known limitations

- **Art is kit-bashed.** Vehicles and buildings are assembled from engine primitives (since 0.45 the characters
  are modelled in Blender). Since 0.40 every
  surface carries generated PBR materials (relief, wear, dust, snow and wet), but there are no sculpted models or
  scanned textures yet. Photoreal ground needs scanned assets (for example the free Quixel packs) added from the
  Epic launcher.
- **Co-op is designed in but untested** over two machines.
- **Sound is generated placeholder audio**; only some events have sounds.
- **Generated missions** reuse each world's layout; their objectives, twists and points of interest change, the
  terrain does not.
- **Windows only** for now.

## Contributing

Issues and pull requests are welcome. Keep changes small and playable: build with `dv build`, regenerate any map you
touch with `dv map`, and attach an in-engine capture (`dv capture`) for anything visible. Every screenshot in this
README comes from the game itself, and new ones should too. Match the surrounding code: C++ in `Source/`, map builders
in `Scripts/`, design notes in `docs/`.

## Credits and originality

All the characters, places, factions, story, maps, sounds and code are original to this project. The worlds and
vehicles are built in code and Python from engine primitives. Characters are modelled in Blender on the UE5 template
skeleton that ships with the engine; the marines' heads are made with MPFB2 (MakeHuman for Blender, CC0 assets), and some kit is generated with Microsoft TRELLIS (MIT licence) on a local GPU. The design references (Halo, Helldivers, Star Wars Outlaws, Red Dead Redemption 2 and others) are
studied for principles only; nothing is copied from them.

Open-source projects studied for technique, with no code taken: Red Blob Games' mapgen4 and Azgaar's Fantasy Map
Generator (Poisson-disk placement and the settings-to-renderer pipeline behind the points of interest), mxgmn's
WaveFunctionCollapse (placement as constraint solving), Claude Code Game Studios (the HUD and level-design guides behind
the health feedback and encounter pacing), worldcodex (worlds whose weather changes how you fight), and
tiny-world-builder (seeded, chunk-stable generation).
