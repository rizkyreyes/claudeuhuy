# PLAN: pressure-reducing-valve-3d (3d-133, Sun 10 Jan PM), "There's a valve on your water line whose only job is to fight the city."
VO take 1 80.0 s (243 words, 1,341 characters, eleven_v4_turbo / Liam); whisper retime (239/243 matched); 33 pauses capped (0.20 / 0.28 s) -> 72.32 s VO, offset 0.30 s, video 73.34 s.
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): promise "Keep watching for a simple test with one cheap gauge." closed by "So here's that simple test. Screw a pressure gauge onto an outside faucet, with nothing running. If it reads over eighty, your valve may be set too high or wearing out."
Sets: (1) basement: main up through the floor, ball valve, half-cut PRV at the origin (city water red, house water blue, seat + disc, diaphragm, plate, spring, bell, adjusting screw), water heater, utility sink faucet, washer hose. (2) hill at x -5000: water tower, houses at three heights, the main down the slope. (3) outside wall at x 3000: hose bib + gauge (ticks + red zone, no numerals).
Mechanism shown (Emerson/Fisher force balance): spring pushes the diaphragm down = disc opens; house (outlet) pressure under the diaphragm pushes up = disc closes against the seat. The gap value drives disc, diaphragm, spring compression and the flow-bead speed.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.3 | theres | HOOK: claim | push-in on the valve, red beads in, blue beads out | "IT FIGHTS THE CITY", label PRESSURE REDUCING VALVE | impact, flow |
| 2 | 4.3-9.5 | without | stake | CUT basement wide: heater, faucet, washer hose flash red | "WEARS OUT YOUR PLUMBING EARLY", labels WATER HEATER, FAUCET, WASHER HOSE | deny |
| 3 | 9.5-12.4 | keep | open loop | CUT the gauge on the hose bib, needle at rest, ring | "ONE CHEAP GAUGE" | impact, wind |
| 4 | 12.4-16.0 | city2 | why it's high | CUT hill: tower, main down the slope, blue flow | "PUSHED TO REACH THE HIGHEST HOMES", label HIGHEST HOME | whoosh |
| 5 | 16.0-18.9 | live | low house | CUT the low house glows red, rings | "LIVE LOW = WAY MORE", label LOW HOUSE | deny |
| 6 | 18.9-22.7 | plumbing | the rule | CUT the valve | note "PLUMBING CODES IN MANY PLACES", "ABOVE 80 PSI" | impact |
| 7 | 22.7-25.6 | its2 | where | CUT the main up through the floor, shutoff, bell | "WHERE THE MAIN COMES IN", label MAIN SHUTOFF | pop |
| 8 | 25.6-31.2 | inside | spring + diaphragm | CUT half-cut section; spring glows + gold arrow down; diaphragm glows | labels SPRING, DIAPHRAGM, "HOLDS THE VALVE OPEN" | tick |
| 9 | 31.2-32.9 | water4 | the gap | CUT macro on the seat, red squeezes through and turns blue | label CITY PRESSURE, "THE GAP" | impact |
| 10 | 32.9-36.4 | but | push back | CUT section, cyan arrows up under the diaphragm | "YOUR PIPES PUSH BACK UP", label HOUSE PRESSURE | whoosh |
| 11 | 36.4-37.6 | turn | faucet off | CUT sink faucet closes, stream stops | "FAUCET OFF" | click, drips |
| 12 | 37.6-42.7 | that3 | gap shrinks | CUT section: blue brightens, diaphragm lifts, disc closes to ~0 | "PRESSURE CLIMBS", "GAP SHRINKS" | pop, deny |
| 13 | 42.7-46.9 | open2 | spring wins | CUT faucet opens; CUT section: gap opens | "TAP OPEN", "THE SPRING WINS" | click, splash |
| 14 | 46.9-49.6 | its4 | tug of war | section, both arrows | "TUG OF WAR" | whoosh |
| 15 | 49.6-53.3 | that4 | set screw | CUT screw turns, spring squeezes | label ADJUSTING SCREW, "SETS YOUR PRESSURE" | clicks, ping |
| 16 | 53.3-58.4 | but2 | wear | CUT section: diaphragm goes red/tired, red beads leak, house water turns red-purple | "THEY WEAR OUT", "CITY PRESSURE SNEAKS THROUGH" | deny |
| 17 | 58.4-61.1 | banging | signs | CUT basement wide (shake 0.5), pipes flash, strap drops (rigid) | "BANGING PIPES", "JUMPY PRESSURE" | bangs |
| 18 | 61.1-66.3 | so | the test | CUT hose bib, gauge screws on | "THE TEST", "GAUGE ON AN OUTSIDE FAUCET", "NOTHING RUNNING" | clicks, wind |
| 19 | 66.3-70.3 | if | the reading | CUT dial close, needle into the red zone | "OVER 80 PSI?", "SET TOO HIGH OR WEARING OUT" | tink, deny |
| 20 | 70.3-73.3 | follow | CTA | the valve again, pull-out | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: WHY OLD DRAIN PIPES ROT" last 2 s; fade | ping |

Gates: hook moves in frame 1 (push-in + flow); the spoken "eighty" is a static title ("ABOVE 80 PSI", "OVER 80 PSI?"), no counters; the gauge has no numerals; no dead air > 1.2 s.
Blender power-ups: hdri interior (light only), glare, particles (faucet spray), rigid body (pipe strap drops on "banging", baked), Geometry Nodes scatter (grit on the basement floor), Cycles. Mantaflow not used (water inside a 2 cm valve: colour volumes + beads read better). Shake (upgrade.json): banging shot + yard.
