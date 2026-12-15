# PLAN: freezer-defrost-heater-3d (3d-130, Sat 9 Jan AM), "Your freezer has a heater inside it, and it switches on by itself."
VO take 1 76.96 s (247 words, 1,303 characters, eleven_v4_turbo / Liam); adaptive-defrost sentence cut at silences (60.36-65.50 s), 1 pause capped -> 71.70 s VO (230 words), offset 0.30 s, video 73.08 s. Word times = ElevenLabs alignment (shifted at the cut).
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): promise "Keep watching for the one sign that yours is broken." closed by "So that one sign it's broken? Frost creeping over the back wall of your freezer, while the fridge slowly gets warm."
Set: one top-freezer fridge in a night kitchen at the origin, left side cut away (x-ray side panel in the hook), freezer back panel x-ray: evaporator coil + fins + fan, defrost heater under the coil, trough, drain tube down the back wall, drain pan next to the compressor.
Colours: cyan = cold air / coil, orange = warm air + heater, gold = the drain path, red = ice/danger, green = sensor OK.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.4 | your | HOOK: claim | fridge at night, push in; side goes x-ray on "inside", heater glows on "heater" | "YOUR FREEZER HAS A HEATER", label HEATER | impact, click, whoosh, compressor hum |
| 2 | 4.4-8.9 | without | stake | CUT coil close: frost fast-forwards into a solid red-lit ice block | "A SOLID BLOCK OF ICE" | ice crack, tinks, deny |
| 3 | 8.9-12.0 | keep | open loop | same, slight push; red ring on the back wall | "THE ONE SIGN IT'S BROKEN" | deny |
| 4 | 12.0-16.3 | behind | the coil | CUT freezer cut open, x-ray back panel, coil + fins | "BEHIND THE BACK WALL", labels EVAPORATOR COIL, FINS | pop, fan whir |
| 5 | 16.3-18.8 | fan | fan + cold air | CUT fan spinning; CUT cyan air beads into the freezer and down to the fridge | label FAN | whir |
| 6 | 18.8-26.0 | but | warm damp air -> frost | CUT door opens, orange warm air rushes in; CUT frost grows on the coil, fins whiten | "WARM, DAMP AIR RUSHES IN", "FROST" | door seal, gust, tinks |
| 7 | 26.0-32.0 | frost2 | blanket | thick frost; red air beads stall at the coil, red ring | "LIKE A BLANKET", "NO HEAT OUT, NO AIR THROUGH" | deny |
| 8 | 32.0-38.5 | so | the pause | CUT whole fridge section; fan + compressor stop | "EVERY 8-15 HOURS", "IT TAKES A BREAK", "FANS + COMPRESSOR STOP", label COMPRESSOR | click, hum stops |
| 9 | 38.5-44.1 | and5 | heater on, melt | CUT heater glows orange, frost melts, chunks fall (rigid body) | "HEATER ON", counter "~25 MINUTES", label DEFROST HEATER | click, ice cracks |
| 10 | 44.1-48.6 | that3 | sizzle | CUT macro: drips hit the heater, steam puffs | "SIZZLE", "MELTWATER ON THE HOT HEATER" | sizzle, drips |
| 11 | 48.6-51.8 | a8 | sensor | CUT sensor red -> green, heater off, fan restarts | label SENSOR, "OFF ABOVE FREEZING" | click, ping |
| 12 | 51.8-57.4 | the16 | drain path | CUT gold path: trough -> drain tube -> pan by the compressor | labels TROUGH, DRAIN TUBE, DRAIN PAN, COMPRESSOR | trickle, drips, splash |
| 13 | 57.4-60.9 | warm2 | dries out | pan water level drops, wisps rise | "DRIES OUT", "NOTHING TO EMPTY" | ping |
| 14 | 60.9-69.7 | so3 | loop closes | CUT frost creeps over the back wall; CUT fridge lamp turns warm; CUT coil buried in ice | "THE SIGN", "FROST ON THE BACK WALL", label BACK WALL, "FRIDGE GETS WARM", "COIL BURIED IN ICE" | tinks, deny, ice crack |
| 15 | 69.7-73.1 | follow | CTA | pull-out of the fridge in the kitchen | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: A TUNNEL DUG FROM BOTH ENDS" last 2 s | ping |

Gates: hook moves in frame 1 (push in); counters only for spoken numbers (25 minutes; 8-15 hours is a static title on its words); no dead air > 1.2 s (longest pause after the cut ~0.4 s).
Blender power-ups: hdri interior (light only), glare (heater glow), particles (steam at the sizzle + wisps over the pan), rigid body (8 frost chunks fall into the trough on "melts", baked), Geometry Nodes scatter (frost crystals on the coil + on the back wall), Cycles. Mantaflow not used (a few drops in a trough). Shake (upgrade.json, laptop only): hook 0-1.8 s, door open 19-20.4 s.
