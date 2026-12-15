# PLAN: cast-iron-drain-rot-3d (3d-134, Mon 11 Jan AM), "Old cast iron drains rot from the inside, and they start at the bottom."
VO take 1 81.76 s (238 words, 1,227 characters, eleven_v4_turbo / Liam); whisper retime (236/238 matched); 32 pauses capped (0.20 / 0.28 s) -> 73.06 s VO, offset 0.30 s, video 74.28 s.
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): promise "Keep watching for the one test that finds it." closed by "So that one test? A camera. A plumber feeds a tiny camera down the drain..."
Set: house section (cm). Concrete slab (top z 0) over soil (cut face y = 0); cast iron main drain at z -55 along X, cut in half (back half), r_out 9 (enlarged ~1.6x). Bottom (invert) = 22 segments: inner layer (rust mix + shape key "thin") + outer skin; 5 segments fall out (holes, rigid chunks). Boolean pockets in the soil: leak pocket on "gone", washout void on "wash". Room: back wall, shower drain (signs). Cleanout riser at x 80 for the sewer camera; front half of the pipe exists only for the POV shot.
Hook = flash-forward: 0-11.2 s the pipe is already rotted (holes open on "goes"), reset to a sound pipe on "In many older homes".

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.5 | old | HOOK: claim | close, high angle into the half-cut pipe: rust lumps + groove along the bottom, invert glows red on "bottom" | "ROTS FROM THE BOTTOM", label CAST IRON DRAIN | impact, water |
| 2 | 4.5-8.5 | when | stake | CUT holes open, drips fall into the soil, wet soil spreads; pull back to the house | "LEAKS INTO THE DIRT" | deny, drips |
| 3 | 8.5-11.1 | keep | open loop | CUT the sewer camera head inside the pipe, lens glows, ring | "THE ONE TEST THAT FINDS IT" | impact |
| 4 | 11.1-16.8 | in | where | CUT wide house section, pipe glows cyan on "main", slab | "BURIED UNDER THE SLAB", labels MAIN DRAIN, CONCRETE SLAB | pop |
| 5 | 16.8-23.9 | every | why the bottom | CUT medium high angle: water film + beads along the bottom; gunk settles | "WATER ALONG THE BOTTOM", "GUNK SETTLES", "STAYS WET" | water, squelch |
| 6 | 23.9-26.7 | and3 | acid | water film glows yellow-green | "ACIDIC WASTE" | sizzle, deny |
| 7 | 26.7-30.8 | so2 | rusts first | CUT close: bottom turns rust, invert glows red, ring on "channel" | "RUSTS AWAY FIRST", "CHANNEL ROT" | impact |
| 8 | 30.8-36.2 | rust | lumps + groove | CUT macro: lumps grow out of the wall, shape key thins the bottom | "CRUSTY LUMPS", "A THIN GROOVE" | pop, whoosh |
| 9 | 36.2-41.6 | the13 | top vs bottom | CUT medium on the cut faces: top glows cyan (fine), bottom red (paper thin), segments drop out on "gone" (rigid) | label TOP: STILL FINE, "BOTTOM: PAPER THIN", "OR JUST GONE" | deny, crumble |
| 10 | 41.6-49.3 | now | leak + washout | CUT below the pipe: drips, wet soil spreads; wide: void opens under the slab (lit), clods fall (rigid), dust, slab cracks | "INTO THE SOIL", note "IN SANDY SOIL", "EMPTY POCKETS UNDER THE SLAB" | drips, crumble, crack |
| 11 | 49.3-55.5 | so3 | the signs | CUT room: shower drain backs up, green smell wisps, damp spot, bugs crawl out | "THE SIGNS", "DRAINS BACK UP", "SEWER SMELL", "DAMP SPOTS", "EVEN BUGS" | splash, skitter |
| 12 | 55.5-59.1 | but | can't see | CUT low look across the plain floor (shake 0.3, INVESTIGATION) | "YOU CAN'T SEE IT" | whoosh |
| 13 | 59.1-64.3 | so4 | payoff: camera | CUT camera head above the cleanout; wide: fed down the riser and along the pipe | "A CAMERA", label SEWER CAMERA | impact, whir |
| 14 | 64.3-68.5 | channel2 | what it sees | CUT POV inside the full pipe (front half on): crusty channel, hole ahead | "A CRUSTY TRENCH", "OR A HOLE" | whir, deny |
| 15 | 68.5-71.1 | then | fixes | CUT medium: patch band pops (gold), liner slides through (cyan), new pipe swaps in (white) | "PATCH", "LINER", "NEW PIPE" | click, whoosh, ping |
| 16 | 71.1-74.3 | follow | CTA | pull-out wide house section | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: WHY OLD WIRES SIT ON KNOBS" last 2 s; fade | ping |

Gates: hook moves in frame 1 (close push, red glow by 3.9 s); no counters (no numbers spoken); no dead air > 1.2 s (cuts every 2-6 s).
Blender power-ups: hdri interior (light only), glare, particles (soil dust when the void opens), rigid body (10 pipe chunks + 10 clods, baked), Geometry Nodes scatter (rust lumps on both pipe halves + floor grit), Cycles. Mantaflow not used (a 1 cm film inside a pipe: animated film + drips read the same at a fraction of the cost). Shake (upgrade.json): the floor look 55.5-59 s only (real-world room shot); never on the cutaway.
