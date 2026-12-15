# PLAN: lead-service-line-3d (3d-137, Wed 13 Jan AM), "Millions of American homes still get their water through a lead pipe."
VO take 1 77.52 s (239 words, 1,300 characters, eleven_v4_turbo / Liam); 24 pauses capped (0.20/0.28 s) -> 72.82 s VO, video ~74.2 s. Word times = ElevenLabs, shifted (whisper retime hangs in the cloud; the laptop may run pipeline3d/bin/retime-whisper.py first).
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): "Stick around for a quick test you can do with just a key." closed by "So, that quick test? ... Scratch it gently with a key."
NO PEOPLE and no hands: the key and magnet move on their own (floating, animated). No real city logos or utility names; "FLINT, 2014" as text only, no recognisable Flint landmarks.

Set A "street to house" (0-30 s, 49-58 s, 71-74 s): an older two-story US house on a lawn, sidewalk, curb, asphalt street; the ground cut away in a long section along the pipe route: water main (large ductile/cast iron) under the street, a corporation stop + gooseneck, the service line (dull grey lead, slightly wavy, soft-looking) under the sidewalk to a curb stop with a valve box, then under the yard (soil layers, roots, frost depth not labelled) through the foundation wall into the basement, to a shutoff valve and the water meter. Property line marked as a dashed gold line on the lawn for beat 12.
Set B "inside the pipe" (30-49 s): macro cutaway of the lead pipe cut lengthwise: grey metal wall, a thin crust (scale) lining it (tan/white mineral layer, faint cyan glow when protective), water flow particles; small lead "specks" (dark grey dots) held behind the crust; the crust cracks and flakes on "break down", specks escape into the flow (red).
Set C "basement test" (58-71 s): basement corner, pipe up through the slab/foundation to the shutoff + meter; a key floats in and scratches -> shiny silver streak; a magnet floats to the pipe and falls away ("won't stick").

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-3.8 | millions | HOOK: claim | frame 1: fast push-in from a glass of water on a kitchen counter down through the floor and ground (x-ray) onto a grey pipe that lights up red | "A LEAD PIPE" (slam on "lead") | whoosh, impact |
| 2 | 3.8-8.5 | and | stake | CUT inside the pipe (Set B preview): the thin crust glows cyan between the grey lead wall and the water | "A THIN CRUST" | crystal tick, low riser |
| 3 | 8.5-11.4 | stick | open loop | CUT: a key silhouette floats and spins, then cut out | "A QUICK TEST... WITH A KEY" | key jingle, pop |
| 4 | 11.4-14.2 | here's | the main | CUT wide section under the street: the water main glows cyan, flow arrows | label WATER MAIN | water flow, whoosh |
| 5 | 14.2-20.0 | a | the path | camera tracks the branch: corporation stop, under the sidewalk, curb shutoff valve (labelled on "valve"), under the yard to the house | labels CURB SHUTOFF, flow arrow follows | pipe tick, flow |
| 6 | 20.0-21.6 | that's | name it | the whole line glows gold from street to meter | "SERVICE LINE" | ping |
| 7 | 21.6-24.2 | for | lead | the gold line turns dull grey (lead), slightly wavy | "MADE OF LEAD" (red) | deny thud |
| 8 | 24.2-29.4 | in | 1986 | counter "1986" on "1986"; new houses on the street get copper lines (orange) while the old line stays grey under the yard | "1986: NEW LEAD PIPES BANNED", "OLD ONES STAYED" | stamp, dirt crunch |
| 9 | 29.4-31.3 | so | why not poisoned | CUT into Set B: macro along the inside of the lead pipe | "WHY ISN'T EVERYONE POISONED?" | riser |
| 10 | 31.3-37.6 | most | orthophosphate | the treatment plant side: cyan particles in the water deposit onto the wall and the crust grows (scatter density animates) | "ORTHOPHOSPHATE" (cyan), label PROTECTIVE SCALE | sparkle ticks, flow |
| 11 | 37.6-39.8 | the | lead stays | lead specks sit behind the crust, flow passes clean | "LEAD STAYS BEHIND IT" | soft pop |
| 12 | 39.8-43.0 | but | crust breaks | water tint changes (warmer, cloudier), crust cracks and flakes off (rigid flakes), specks escape into the flow (red) | "CHEMISTRY CHANGES" (red) | crack, crumble |
| 13 | 43.0-49.4 | in | Flint | the escaping specks multiply downstream; small map-free text card over the pipe | "FLINT, 2014", "NO CORROSION CONTROL", "LEAD LEACHED OUT" | stinger, deny thud |
| 14 | 49.4-54.4 | and | split | CUT back to Set A wide: dashed gold property line on the lawn; street side of the pipe tinted cyan ("utility"), house side gold ("you") | labels UTILITY / YOU, "SPLIT IN TWO" | swoosh, tick |
| 15 | 54.4-58.6 | you | half fixed | the utility half swaps to new copper (orange) with dust particles from the dig; the house half stays grey and pulses red | "HALF FIXED = LEAD LEFT" | dig crunch, deny |
| 16 | 58.6-60.2 | so | payoff turn | CUT Set C basement: push-in to where the pipe enters | "THE KEY TEST" | whoosh |
| 17 | 60.2-65.6 | find | find + scratch | labels SHUTOFF VALVE, METER; a key floats in and scratches: shiny silver streak appears on "scratch" | label "SCRATCH IT", "SHINY SILVER?" | key scrape |
| 18 | 65.6-69.0 | shiny | magnet | a magnet floats to the pipe, touches, slides off and falls (rigid) on "won't stick" | "MAGNET WON'T STICK", "COULD BE LEAD" (red) | clink, drop |
| 19 | 69.0-71.0 | then | call | pull back, the whole line glows grey/red from street to meter | "CALL YOUR WATER UTILITY" | ping |
| 20 | 71.0-74.2 | follow | CTA | pull-out wide over the house + yard section at dusk, line glowing | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: THE CRACK THAT COMES EVERY WINTER" last 2 s; fade | ping |

Gates: hook moves in frame 1 (push-in); counters only for spoken numbers ("1986", "2014" as text card); no dead air > 1.2 s. No people or hands.
Blender power-ups: hdri (suburban/sunset outdoor; interior for the basement), glare (glowing line, cyan crust, red specks), particles (water flow specks, orthophosphate particles, dig dust, crust flakes), rigid body (crust flakes + the falling magnet, baked), Geometry Nodes scatter (crust deposits, grass/rocks/roots in the soil section), Mantaflow: none (no free water shot), Cycles. Shake (upgrade.json): beat 15 dig burst only (~0.8 s); never on section/labelled shots.
