# PLAN: frost-heave-footing-3d (3d-109), "Every winter, the ground under some houses rises, and it can lift a footing right off its soil."
VO take 1 76.48 s (229 words, eleven_v4_turbo / Liam) -> word times retimed from whisper small.en (+0.12 s, 229/229 matched; pipeline3d/bin/retime-whisper.py) -> 25 pauses capped (pipeline/cap-pauses.py 0.24 / 0.36 s) -> 72.86 s; offset 0.30 s, video 73.98 s, 30 fps, 1080x1920. Originals kept as *.orig.
Ending = open loop + spoken FOLLOW line (Rizky 10 Dec format): promise "Keep watching for the one depth that stops it." closed by "So here's that depth: the frost line."
Sets: (S) winter yard cut at y = 0 (house wall on a shallow footing, fence post, frost zone, ice lenses, clods), (G) silt vs gravel at x = 1000, (D) footing below the frost line at x = 2000. Colours: cyan = frost/ice, blue = water, gold = labels/footing, red = danger (force, crack), green = the fix.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-6.0 | every | HOOK: claim + stake | snow falling on a house corner, camera sinks into the section, the ground + footing lift 14 cm on "lift" | "THE GROUND RISES" slam | wind, groan, creak |
| 2 | 6.0-8.7 | keep | open loop | push on the lifted footing | "THE DEPTH THAT STOPS IT" | pop |
| 3 | 8.7-12.8 | its2 | name + myth flip | CUT wide section (reset) | "FROST HEAVE", "NOT JUST EXPANSION" | impact |
| 4 | 12.8-20.6 | picture | setup | shallow footing; cold-air beads push down, frost zone grows from the surface | labels SHALLOW FOOTING, FROZEN SOIL | crackle |
| 5 | 20.6-30.9 | then | mechanism | water beads climb from the wet soil to the frost; first lenses grow | "SOMETHING STRANGE", label WATER FROM BELOW, "ICE LENSES" | wick bed, creaks |
| 6 | 30.9-33.8 | lens | heave | 6 lenses stacked, everything above (soil, snow, house, post) rises | "LENS AFTER LENS" | creak + groan per lens |
| 7 | 33.8-41.0 | fine | soil type | CUT G: water wicks up the silt and lenses form; gravel: water stays low | labels SILT, GRAVEL; "WICKS WATER LIKE A SPONGE", "BARELY HEAVES" | wick bed |
| 8 | 41.0-46.0 | and6 | force | red up-arrow under the footing grows past the grey down-arrow from the house | "HEAVE > HOUSE WEIGHT" | groans |
| 9 | 46.0-52.9 | so | thaw + ratchet seed | lenses melt, soil drops, footing stays up; clods (rigid) slip into the gap; footing settles on them | "THE FOOTING RISES", "SPRING THAW", label LOOSE DIRT, "NEVER GOES ALL THE WAY BACK" | thaw drips, trickle |
| 10 | 52.9-55.9 | winter2 | ratchet | wide: two quick freeze/thaw cycles, house + post step up | "WINTER AFTER WINTER" | creak + groan ×2 |
| 11 | 55.9-59.8 | thats | payoff | post climbs out (clean wood band shows); CUT crack glows red on the stem wall | label FENCE POST, "CRACK" | groan, concrete crack |
| 12 | 59.8-70.9 | so3 | loop closes: the fix | CUT D: frost grows down to a glowing frost line; footing below it; lenses form above, nothing moves | "THE FROST LINE", labels FROST LINE + FOOTING, "NOTHING TO LIFT", counter "5 FT DOWN" + small "NORTHERN MINNESOTA CODE" | ping, crackle |
| 13 | 70.9-74.0 | follow | CTA | pull-out of the house standing still in the snow | "FOLLOW" + "MORE OF WHAT'S UNDER YOUR HOUSE"; "NEXT: WHY GLASS DOORS SHATTER" last 2 s | ping, wind |

Gates: hook moves in frame 1 (snow particles + camera move; shake 0-2 s in upgrade.json on the laptop); every spoken number on screen (five feet -> counter); no dead air > 1.2 s after pause caps; cuts every 2-7 s.
Blender power-ups: hdri forest (light only) + sun, glare, particles (falling snow), rigid body (9 dirt clods into the gap, baked), Geometry Nodes scatter (snow lumps), Cycles; Mantaflow not used (capillary water in soil reads as beads).
