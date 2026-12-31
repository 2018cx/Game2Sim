# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 49 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 39 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 40 models of plants, tools, and barrels | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | A night sky and a snowy hillside | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Two pictures of the hillside hang in the station |
| `downloads/made` | Worn paint in other colors, used lacquer, fire, smoke, soot, and two pictures of the hillside | `env/haul/made.py`, from the files above. The fire comes from the candle flame of `brass_candleholders`, and smoke, soot, and the fireball from random numbers | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

The rooms, the furniture, the goods, the cart, the golem, and the base of the robot are built by the code in `env/haul/`.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-arctic-station/env/get_assets.py
```

It makes 391 downloads, 1,001 MB in all, puts them into `downloads/`, and needs no account. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without it, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>130 surfaces, models, and skies, with their makers</summary>

| Name | What it is here | Made by | MB |
|---|---|---|---|
| [Cardboard004](https://ambientcg.com/view?id=Cardboard004) | surface: cardboard boxes | ambientCG | 5.97 |
| [CorrugatedSteel005](https://ambientcg.com/view?id=CorrugatedSteel005) | surface: wall sheets, 3D printer | ambientCG | 19.49 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: steel floor plates | ambientCG | 32.06 |
| [Fabric022](https://ambientcg.com/view?id=Fabric022) | surface: coats, ski bindings | ambientCG | 8.46 |
| [Fabric028](https://ambientcg.com/view?id=Fabric028) | surface: coats, camera strap | ambientCG | 8.23 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: source of used lacquer | ambientCG | 5.24 |
| [Ice001](https://ambientcg.com/view?id=Ice001) | surface: ice cores | ambientCG | 18.75 |
| [Ice004](https://ambientcg.com/view?id=Ice004) | surface: ice on vessels, drill | ambientCG | 18.52 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: vehicle seats, camera | ambientCG | 6.84 |
| [Marble012](https://ambientcg.com/view?id=Marble012) | surface: ice cores | ambientCG | 14.79 |
| [Marble016](https://ambientcg.com/view?id=Marble016) | surface: ice, stunned golem | ambientCG | 11.92 |
| [Metal007](https://ambientcg.com/view?id=Metal007) | surface: brass fittings | ambientCG | 4.95 |
| [Metal009](https://ambientcg.com/view?id=Metal009) | surface: brushed steel | ambientCG | 4.77 |
| [Metal012](https://ambientcg.com/view?id=Metal012) | surface: chrome | ambientCG | 3.96 |
| [Metal028](https://ambientcg.com/view?id=Metal028) | surface: black steel | ambientCG | 7.05 |
| [Metal035](https://ambientcg.com/view?id=Metal035) | surface: copper | ambientCG | 3.74 |
| [Metal038](https://ambientcg.com/view?id=Metal038) | surface: cast and worn steel | ambientCG | 5.29 |
| [Metal042A](https://ambientcg.com/view?id=Metal042A) | surface: gold contacts | ambientCG | 3.54 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: bare steel | ambientCG | 5.62 |
| [PaintedMetal001](https://ambientcg.com/view?id=PaintedMetal001) | surface: painted machines | ambientCG | 28.99 |
| [PaintedMetal004](https://ambientcg.com/view?id=PaintedMetal004) | surface: snowmobile | ambientCG | 25.75 |
| [PaintedMetal009](https://ambientcg.com/view?id=PaintedMetal009) | surface: rusty red, gray, cream paint | ambientCG | 35.24 |
| [Paper001](https://ambientcg.com/view?id=Paper001) | surface: labels | ambientCG | 5.03 |
| [Paper003](https://ambientcg.com/view?id=Paper003) | surface: notes, charts | ambientCG | 2.55 |
| [Plastic006](https://ambientcg.com/view?id=Plastic006) | surface: vehicle parts, cases | ambientCG | 4.45 |
| [Plastic010](https://ambientcg.com/view?id=Plastic010) | surface: plastic parts | ambientCG | 3.54 |
| [Plastic012A](https://ambientcg.com/view?id=Plastic012A) | surface: black plastic, rubber | ambientCG | 6.37 |
| [Plastic018A](https://ambientcg.com/view?id=Plastic018A) | surface: smooth plastic of goods | ambientCG | 6.43 |
| [Rope003](https://ambientcg.com/view?id=Rope003) | surface: rope | ambientCG | 4.42 |
| [Scratches003](https://ambientcg.com/view?id=Scratches003) | surface: source of used lacquer | ambientCG | 5.93 |
| [Snow006](https://ambientcg.com/view?id=Snow006) | surface: snow drifts | ambientCG | 28.72 |
| [Snow010A](https://ambientcg.com/view?id=Snow010A) | surface: frost and snow | ambientCG | 24.41 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: source of used lacquer | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: source of used lacquer | ambientCG | 6.98 |
| [Travertine009](https://ambientcg.com/view?id=Travertine009) | surface: ice blocks, golem | ambientCG | 9.12 |
| [Wallpaper001A](https://ambientcg.com/view?id=Wallpaper001A) | surface: smooth paint, tanks | ambientCG | 20.35 |
| [Wallpaper001B](https://ambientcg.com/view?id=Wallpaper001B) | surface: white painted sheet metal | ambientCG | 20.15 |
| [Wallpaper001C](https://ambientcg.com/view?id=Wallpaper001C) | surface: paint cans | ambientCG | 20.72 |
| [Wallpaper002C](https://ambientcg.com/view?id=Wallpaper002C) | surface: gray painted sheet metal | ambientCG | 21.2 |
| [ammo_box](https://polyhaven.com/a/ammo_box) | model: box on a shelf | DanKit | 1.47 |
| [anthurium_botany_01](https://polyhaven.com/a/anthurium_botany_01) | model: plant | Rob Tuytel, Rico Cilliers | 3.34 |
| [Barrel_01](https://polyhaven.com/a/Barrel_01) | model: barrels | Jorge Camacho | 0.69 |
| [barrel_03](https://polyhaven.com/a/barrel_03) | model: barrels | Serhii Khromov | 0.57 |
| [barrel_stove](https://polyhaven.com/a/barrel_stove) | model: barrel stove | MP | 2.15 |
| [bench_vice_01](https://polyhaven.com/a/bench_vice_01) | model: vice | Yann Kervran, Antanas Kep | 2.44 |
| [binder_notebook](https://polyhaven.com/a/binder_notebook) | model: binder on a desk | DaDrood | 1.89 |
| [brass_blowtorch](https://polyhaven.com/a/brass_blowtorch) | model: blowtorch on a shelf | Ulan Cabanilla | 2.33 |
| [brass_candleholders](https://polyhaven.com/a/brass_candleholders) | model: source of the gas flames | Tina | 0.09 |
| [bunsen_burner](https://polyhaven.com/a/bunsen_burner) | model: gas burner | BKS | 2.13 |
| [calathea_orbifolia_01](https://polyhaven.com/a/calathea_orbifolia_01) | model: plants | Rob Tuytel, Rico Cilliers | 1.97 |
| [can_rusted](https://polyhaven.com/a/can_rusted) | model: cans | Rahul Chaudhary | 2.11 |
| [cardboard_box_01](https://polyhaven.com/a/cardboard_box_01) | model: boxes | Rahul Chaudhary | 2.17 |
| [chemistry_set](https://polyhaven.com/a/chemistry_set) | model: glassware, stands | Jiří Ptáček | 3.21 |
| [clipboard](https://polyhaven.com/a/clipboard) | model: clipboard | ProgrammerOnCoffee | 1.79 |
| [crowbar_01](https://polyhaven.com/a/crowbar_01) | model: crowbar | Alexander Otterbeck | 1.59 |
| [flood_lights](https://polyhaven.com/a/flood_lights) | model: work lamp | James Ray Cock | 5.34 |
| [handsaw_wood](https://polyhaven.com/a/handsaw_wood) | model: saw | Konrad Szałankiewicz | 2.48 |
| [industrial_microscope](https://polyhaven.com/a/industrial_microscope) | model: microscope | Lukas Walzer | 2.46 |
| [industrial_pastic_container](https://polyhaven.com/a/industrial_pastic_container) | model: container on a shelf | Galo Benivegna | 1.57 |
| [long_life_food](https://polyhaven.com/a/long_life_food) | model: food tins | Mia Pecina Zorko | 2.03 |
| [metal_jerrycan](https://polyhaven.com/a/metal_jerrycan) | model: fuel can | Sean Buckley | 3.03 |
| [metal_jerrycan_green](https://polyhaven.com/a/metal_jerrycan_green) | model: fuel cans | Ulan Cabanilla | 2.66 |
| [metal_toolbox](https://polyhaven.com/a/metal_toolbox) | model: toolbox | Mateusz Sadek | 2.75 |
| [moon_rock_02](https://polyhaven.com/a/moon_rock_02) | model: stones of the bonsai | Rico Cilliers, Greg Zaal, Jenelle van Heerden | 5.15 |
| [oil_tin](https://polyhaven.com/a/oil_tin) | model: oil tins | Niklas | 2.09 |
| [old_tyre](https://polyhaven.com/a/old_tyre) | model: tyres | MP | 2.24 |
| [plastic_crate_02](https://polyhaven.com/a/plastic_crate_02) | model: crates | Fabi_G | 2 |
| [plastic_crate_03](https://polyhaven.com/a/plastic_crate_03) | model: crate | Pacific Penguin | 3.34 |
| [postcard_set_01](https://polyhaven.com/a/postcard_set_01) | model: postcards | James Ray Cock, Jurita Burger | 0.52 |
| [rubber_boots](https://polyhaven.com/a/rubber_boots) | model: boots | L | 2.01 |
| [russian_food_cans_01](https://polyhaven.com/a/russian_food_cans_01) | model: food tins | Kosan Aziz | 1.5 |
| [security_light](https://polyhaven.com/a/security_light) | model: lamp on the mast | Maximilian Schuster | 2.39 |
| [sledgehammer_01](https://polyhaven.com/a/sledgehammer_01) | model: hammers | Dylan Guzman | 1.78 |
| [small_lpg_tank](https://polyhaven.com/a/small_lpg_tank) | model: gas bottles | Ulan Cabanilla | 9.67 |
| [small_oil_can_01](https://polyhaven.com/a/small_oil_can_01) | model: oil cans | Raven van de Werken | 0.93 |
| [stationery_supplies](https://polyhaven.com/a/stationery_supplies) | model: pen, pencil | Mateusz Sadek | 1.99 |
| [vintage_hand_drill](https://polyhaven.com/a/vintage_hand_drill) | model: hand drill | Yann Kervran, Benjamin McDonnell | 3.1 |
| [vintage_suitcase](https://polyhaven.com/a/vintage_suitcase) | model: suitcase | Maximilian Schuster | 2.37 |
| [wooden_crate_01](https://polyhaven.com/a/wooden_crate_01) | model: crate | James Ray Cock | 2.28 |
| [qwantani_night_puresky](https://polyhaven.com/a/qwantani_night_puresky) | sky: night sky | Greg Zaal, Jarod Guest | 5.46 |
| [snowy_hillside](https://polyhaven.com/a/snowy_hillside) | sky: source of two pictures | Andreas Mischok | 6.36 |
| [asphalt_snow](https://polyhaven.com/a/asphalt_snow) | surface: trodden snow | eye-candy.xyz | 14.42 |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | surface: trunk of the bonsai | Rob Tuytel | 6.91 |
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: press, button posts | Rob Tuytel | 4.11 |
| [blue_painted_planks](https://polyhaven.com/a/blue_painted_planks) | surface: source of painted wood | Rob Tuytel | 5.74 |
| [box_profile_metal_sheet](https://polyhaven.com/a/box_profile_metal_sheet) | surface: wall sheets | Amal Kumar | 6.84 |
| [brown_leather](https://polyhaven.com/a/brown_leather) | surface: fur in the ice, sample | Rob Tuytel | 7.04 |
| [brushed_concrete](https://polyhaven.com/a/brushed_concrete) | surface: foot of the fuel tank | Dario Barresi, Dimitrios Savva | 10.75 |
| [caban](https://polyhaven.com/a/caban) | surface: flags, chairs | colormass, Rico Cilliers | 10.32 |
| [ceiling_interior](https://polyhaven.com/a/ceiling_interior) | surface: ceiling | Dimitrios Savva | 10.16 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: floor joints, puddles | Rob Tuytel | 4.95 |
| [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | surface: floor | Dimitrios Savva, Rico Cilliers | 2 |
| [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | surface: upper walls | Dario Barresi, Charlotte Baglioni | 7.59 |
| [container_side](https://polyhaven.com/a/container_side) | surface: walls | Dimitrios Savva | 6.32 |
| [coral_gravel](https://polyhaven.com/a/coral_gravel) | surface: gravel in samples, soil | Rob Tuytel | 9.65 |
| [corrugated_iron](https://polyhaven.com/a/corrugated_iron) | surface: walls | Jenelle van Heerden, Dimitrios Savva | 7.92 |
| [corrugated_iron_02](https://polyhaven.com/a/corrugated_iron_02) | surface: upper walls | Jenelle van Heerden, Sergej Majboroda | 8.54 |
| [curly_teddy_natural](https://polyhaven.com/a/curly_teddy_natural) | surface: fur of hoods | colormass, Rico Cilliers | 7.79 |
| [dirt](https://polyhaven.com/a/dirt) | surface: soil of plants | Charlotte Baglioni | 10.53 |
| [fabric_leather_01](https://polyhaven.com/a/fabric_leather_01) | surface: bench seats | Rob Tuytel | 6.88 |
| [garage_floor](https://polyhaven.com/a/garage_floor) | surface: floor | Jenelle van Heerden | 8.16 |
| [gingham_check](https://polyhaven.com/a/gingham_check) | surface: tea towel | colormass, Rico Cilliers | 13.14 |
| [green_metal_rust](https://polyhaven.com/a/green_metal_rust) | surface: snow cat, gas cage | Rob Tuytel | 1.62 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: bonsai pot, dishes | Rob Tuytel | 6.17 |
| [hessian_230](https://polyhaven.com/a/hessian_230) | surface: ribbon of the keycard | colormass, Rico Cilliers | 12.28 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: cart, robot base | Rob Tuytel | 10.75 |
| [lichen_rock](https://polyhaven.com/a/lichen_rock) | surface: moss of the bonsai | Rico Cilliers | 11.83 |
| [linoleum_brown](https://polyhaven.com/a/linoleum_brown) | surface: floor | Rob Tuytel | 8.21 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: head of the press | Rob Tuytel | 7.62 |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | surface: floor strips, desk | Jenelle van Heerden | 9.73 |
| [old_wood_floor](https://polyhaven.com/a/old_wood_floor) | surface: skis, reels | Guillaume Monsergent | 8.81 |
| [oriented_strand_board](https://polyhaven.com/a/oriented_strand_board) | surface: crates | Dimitrios Savva | 12.73 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: truck | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | surface: cabinets, wall | Amal Kumar | 9.34 |
| [plywood](https://polyhaven.com/a/plywood) | surface: cable reels, crates | Rob Tuytel | 10.89 |
| [polystyrene](https://polyhaven.com/a/polystyrene) | surface: insulation | Dario Barresi, Dimitrios Savva | 10.38 |
| [rock_surface](https://polyhaven.com/a/rock_surface) | surface: inside of the golem | Amal Kumar | 11.51 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: blankets, rugs | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: crates, pallets | Rob Tuytel | 5.32 |
| [rubber_tiles](https://polyhaven.com/a/rubber_tiles) | surface: floor mats | Amal Kumar | 7.06 |
| [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01) | surface: rust on lockers, hoist | Dimitrios Savva, Rico Cilliers | 10.73 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: worn yellow, gray, orange paint | Rob Tuytel | 3.97 |
| [rusty_painted_metal](https://polyhaven.com/a/rusty_painted_metal) | surface: walls | Amal Kumar | 5.78 |
| [snow_02](https://polyhaven.com/a/snow_02) | surface: snow on the ground | Rob Tuytel | 6.47 |
| [weathered_pvc_tank](https://polyhaven.com/a/weathered_pvc_tank) | surface: plastic tubes, tanks | Amal Kumar | 6.18 |
| [white_planks_clean](https://polyhaven.com/a/white_planks_clean) | surface: ceiling | Rob Tuytel | 6.6 |
| [wood_peeling_paint_weathered](https://polyhaven.com/a/wood_peeling_paint_weathered) | surface: old olive crates | Rob Tuytel, Dimitrios Savva | 8.78 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: walls | Dimitrios Savva, Rico Cilliers | 9.55 |
| [wool_boucle](https://polyhaven.com/a/wool_boucle) | surface: wool blanket | colormass, Rico Cilliers | 15.54 |
| [worn_corrugated_iron](https://polyhaven.com/a/worn_corrugated_iron) | surface: torn walls | Jenelle van Heerden, Dimitrios Savva | 10.38 |

</details>
