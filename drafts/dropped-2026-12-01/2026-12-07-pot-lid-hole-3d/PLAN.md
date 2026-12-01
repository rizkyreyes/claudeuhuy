# Beat plan: pot-lid-hole-3d (cues = words of take 1, 73.68 s VO -> 75.06 s video, 2252 frames)
| Beat | Words (s, video time) | Hero (Blender) | Type | SFX |
|---|---|---|---|---|
| B1 hook | "That little hole in your pot lid" 0.3 | Set A: stainless pot on a blue gas flame, glass lid, the vent hole glows gold; push-in; a probe thermometer comes down toward the hole | THAT LITTLE HOLE (frame 0), HOLE label | pop, boil bed |
| B2 myth bust | "isn't for a thermometer" 2.1 | the hole ring flips red, the thermometer is knocked aside and falls onto the cooktop (rigid body) | ISN'T FOR A THERMOMETER (red) | deny, clank, thermo-clatter |
| B3 claim | "It's a steam vent" 3.6 | wide: steam particles stream out of the hole (ring cyan), thermometer lying on the cooktop | IT'S A STEAM VENT | impact |
| B4 stake | "and without it, your lid rattles and your pot is more likely to boil over" 5.0 | Set D: pot cut in half with a SEALED lid: lid chatters (baked jitter), steam ghost under it, side puffs; starch foam jumps to the rim, a foam collar spills over the outside, red glow | WITHOUT IT, THE LID RATTLES, AND IT BOILS OVER (red) | rattle x2, hiss, deny |
| B5 heat | "Heat comes up through the bottom" 9.1 | Set B: half pot, no lid: flame ring, base glows orange, red heat arrows up through the base | HEAT FROM BELOW, FLAME label | burner whoosh |
| B6 steam | "and the water there turns into steam. And steam is huge." 10.7 | bubbles form at the hot bottom and rise (particles), wisps leave the surface; pull back | WATER TURNS TO STEAM, STEAM BUBBLE label, STEAM IS HUGE | pop, impact |
| B7 1,600x | "One cup of water becomes about sixteen hundred cups of steam" 14.9 | Set C: a 6.2 cm water cube (1 cup) -> a glowing steam cube grows to 11.7x per side (1,600x volume), a row of cup-sized cubes pops in; big pull-back | 1 CUP OF WATER + 1 CUP label, counter 100 -> 1,600 CUPS, small OF STEAM (ABOUT 1,600x THE VOLUME) | riser, ticks, ping |
| B8 hits the lid | "All of it rises and hits the lid" 19.0 | Set D: steam ghost fills under the lid, three cyan arrows rise and hit the glass, the lid's cut edge flashes | IT HITS THE LID, STEAM label, NOWHERE TO GO (red) | impact, deny |
| B9 rattle | "it pushes the lid up, puffs out the side, and drops back down. Lift, drop, lift, drop. That's the rattle." 22.3 | lid lifts + tilts (cut edge red), steam puffs out at the rim (particles), lid drops; then two quick lift/drop cycles on the words | PUSHES THE LID UP, PUFF!, STEAM ESCAPES label, DROPS BACK DOWN, LIFT / DROP / LIFT / DROP slams, THAT'S THE RATTLE | hiss, clank x3 |
| B10 starch | "Now add pasta or rice." 30.5 | the lid lifts away, 12 penne fall into the water and sink to the bottom (rigid body), lid back on | ADD PASTA OR RICE | whoosh, pasta splash, clank |
| B11 foam | "Their starch coats every bubble ... climb the walls, and push toward the rim." 32.9 | close-up: foam shell with Geometry-Nodes-scattered bubbles rises and climbs the walls to the rim, red glow | STARCH COATS EVERY BUBBLE, THEY DON'T POP (red), FOAM CLIMBS THE WALLS, STARCH FOAM label, TOWARD THE RIM (red) | pop, deny, whoosh |
| B12 the vent | "The little hole gives the steam a steady way out." 40.1 | Set F: half pot with the vent lid: two streams of steam beads converge into the hole notch and out | A STEADY WAY OUT, VENT HOLE label | impact, soft hiss bed |
| B13 equal | "It keeps the pressure under the lid about the same as the air outside, so the lid sits still." 42.9 | equal arrows: inside up (cyan) / outside down (white), lid perfectly still | INSIDE = OUTSIDE, small SAME PRESSURE UNDER THE LID AS IN THE ROOM, THE LID SITS STILL | ping, pop |
| B14 source | "A cookware maker told Snopes just that." 48.2 | hold on the venting pot | A COOKWARE MAKER TOLD SNOPES | whoosh |
| B15 plug | "Plug the hole, and the pot may boil over faster." 50.6 | a red rubber plug drops into the hole, the beads stop, the steam ghost brightens, foam races up and spills over (fallback collar; Mantaflow gush if baked) | PLUG THE HOLE (red), PLUG label, BOILS OVER FASTER (red) | thunk, hiss, deny, impact |
| B16 pressure cooker | "A pressure cooker does the opposite on purpose. It locks the lid and traps the steam" 54.3 | Set G: pressure cooker cut in half: lock tabs slide in under the flange, gasket glows, trapped steam glows orange | PRESSURE COOKER, THE OPPOSITE ON PURPOSE, LOCKED LID + LOCK label, STEAM TRAPPED (red), GASKET label | impact, lock click, deny |
| B17 250 F | "so water boils at about two hundred fifty degrees instead of two twelve" 59.3 | wide on the glowing cooker | counter 212 -> 250°F (red), NOT 212°F | ticks, ping, deny |
| B18 valve | "That's why it has a safety valve." 63.5 | the weighted valve lifts and jiggles, steam hisses out (particles) | SAFETY VALVE + VALVE label | jiggle, hiss |
| B19 slow cooker | "Some slow cookers do have a hole made for a thermometer." 65.5 | Set H: slow cooker, glass lid with a probe thermometer through its hole, green ring | SOME SLOW COOKERS, DO HAVE A PROBE HOLE, THERMOMETER label | whoosh, ping |
| B20 back | "On a regular pot lid, it's for steam." 68.9 | Set A again: steam streaming out of the hole | A REGULAR LID? IT'S FOR STEAM | impact |
| B21 CTA | "Does your pot lid have a hole? Tell me in the comments." 71.3 | push in on the hole (ring gold), slow pull-out, fade over the last 0.8 s | DOES YOUR LID HAVE A HOLE? + TELL ME IN THE COMMENTS, NEXT: YOUR FURNACE (last 2 s) | impact, ping |

Gates: hook moves at frame 0 (camera push, thermometer descending, title from frame 0), longest pause between words 0.56 s (no dead air > 1.2 s),
counters are spoken numbers only (1,600; 212 -> 250). Every C.<cue>, EV.<event> and label anchor in timeline.js exists in timeline.json
(node check 30 Nov). 70 duplicate captions dropped, 0 text layers outside the safe box.
fx power-ups: hdri (bundled "interior", background off, strength 0.8), glare (flames, glowing rings, steam beads), particles x10 (steam out of
the hole, side puffs, boiling bubbles in D/B/F/G, surface wisps, valve hiss), rigid body (thermometer knocked onto the cooktop + 12 penne sinking
into the pot; 30 substeps), Mantaflow (boil-over gush in set F, res 48, ~2.7 s, laptop `--bake-fluid`, hidden without the cache; the foam
collar tells it anyway), Geometry Nodes scatter (foam bubbles on the starch foam in D and F), engine Cycles.
