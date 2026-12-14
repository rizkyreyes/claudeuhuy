# PLAN: tankless-water-heater-3d (3d-108), "A tankless water heater lights a fire every time you open a hot tap."
VO take 1 74.64 s (238 words, eleven_v4_turbo / Liam), word times retimed from whisper small.en (+0.12 s; raw in assets/vo/vo.words.11labs.json), offset 0.30 s, video 75.82 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`, n-th occurrence = word+n).
Ending = open loop + spoken FOLLOW line (Rizky 10 Dec 2026, as in the 13 Dec rework): promise "Keep watching for the one thing that quietly kills it." closed by "So what kills it? Hard water." + "The fix: ..."; viewer question lives in the publish.md captions.
Sets: (R) utility wall at x = 0: generic white wall-hung gas tankless unit (cover turns x-ray: mini coil + burner), cold (blue) / gas (yellow) / hot (red) lines with isolation valves + service ports, PVC vent, ghost 50-gal tank, bucket + pump + hoses for the flush. (G) the unit at ~3.5x with the front removed at x = 1000. (M) one exchanger tube at ~10x cut lengthwise at x = 2000.
Colours: blue = cold water, orange -> red = heated water, gold = gas, green = vinegar / the fix, red = danger (scale, overheat).

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.4 | a | HOOK: claim, moves in frame 1 | handheld push-in on the unit on the wall; cover goes x-ray on "lights", burner flames bloom on "fire" | "LIGHTS A FIRE" slam | impact, flame whump, roar |
| 2 | 4.4-7.7 | keep | open loop | slow push onto the glowing coil | "WHAT KILLS IT?" red | deny thud |
| 3 | 7.7-11.0 | no | no stored water | CUT wide: ghost 50-gal tank fades in beside the box and away | "NO TANK" / "JUST A COLD BOX" cyan | impact, pop |
| 4 | 11.0-15.4 | open2 | water starts | CUT G: blue beads up the inlet, flow-sensor turbine spins up | label FLOW SENSOR | turbine tick, water rush |
| 5 | 15.4-17.4 | once | the brain | board glows gold | label CONTROL BOARD | contact tick |
| 6 | 17.4-21.8 | a6 | start sequence | fan spins, white air beads up the flue; CUT igniter sparks (particles), gas valve plunger lifts, gold gas beads | labels FAN, IGNITER, GAS VALVE | fan whir, snaps, clunk, hiss |
| 7 | 21.8-28.4 | the7 | the power | CUT wide: 14 blue flames roar up under the coil | counter "200,000 BTU/HR", "SEVERAL TIMES A TANK BURNER" | whump, roar bed |
| 8 | 28.4-35.7 | right | the coil | CUT coil close-up: beads turn orange then red along the serpentine | label HEAT EXCHANGER, "OUT HOT" red | whoosh |
| 9 | 35.7-40.3 | an3 | modulation | CUT outlet sensor glows; CUT wide: flames grow on "up", shrink on "down" | label TEMP SENSOR, "FLAME UP" / "FLAME DOWN" | whump |
| 10 | 40.3-42.2 | close | off | flow stops, flames die, fan runs on | "TAP OFF = FLAME OFF" | clunk |
| 11 | 42.2-44.4 | no2 | benefit | CUT R wide: ghost tank glowing, orange heat beads drifting off it | "NO TANK LOSING HEAT" | room tone |
| 12 | 44.4-52.4 | so | loop closes: the killer | CUT M: copper tube over flames, blue water + white calcium dots; dots drift to the wall and stick; first scale layer | "HARD WATER" red, "DISSOLVED CALCIUM", "ROCK-HARD SCALE" | deny, crust crackle |
| 13 | 52.4-58.9 | it6 | build-up | more layers; CUT down the bore: 5 layers, flow slows | "HOTTEST SPOT", "LAYER BY LAYER" | crackle per layer |
| 14 | 58.9-63.9 | less | failure | CUT wide tube: copper glows red, red ring bursts, flames cut out | "LESS HEAT GETS IN", "RUNS HOTTER", "OVERHEAT" | alarm beeps, deny thud |
| 15 | 63.9-72.8 | the20 | the fix | CUT R: bucket + pump + hoses on the service ports; CUT M: green vinegar beads, layers vanish one by one, flakes break off and fall (rigid); CUT R hoses with green beads | "THE FIX", "ONCE A YEAR", "VINEGAR OR DESCALER", "ABOUT 1 HOUR", label SERVICE VALVES, "HARD WATER: 2× A YEAR" | ping, fizz bed, drips |
| 16 | 72.8-75.8 | follow | CTA | x-ray unit lit, slow pull-out, fade | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: WHY THE GROUND LIFTS HOUSES" last 2 s | ping, soft roar |

Gates: hook moves in frame 1 (camera push, handheld shake 0-1.3 s via upgrade.json), cover turns x-ray at 1.36 s; the only spoken number (200,000 BTUs) is a counter; longest VO gap 0.8 s (after "kills it."), no dead air > 1.2 s; camera cuts every 2-6 s.
Blender power-ups: hdri interior (light only), glare, particles (igniter sparks), rigid body (10 scale flakes falling in the tube during the flush, baked), Geometry Nodes scatter (grit on the utility floor), Cycles; Mantaflow not used (water in a 3.5 cm coil reads better as coloured beads; explained in the render log line).
