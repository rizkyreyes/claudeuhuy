# render-notes: persian-qanat-3d
- Scanned textures (polyhaven.txt): sandstone_cracks (cut face rock), gravelly_sand (desert surface), brown_mud_dry (village walls / crater rings), rough_wood (windlass). Water = procedural cyan emission beads + strip (reads better than a fluid sim at this thinness).
- HDRI: bundled "sunset" (light + sky). Engine: Cycles (final 24 samples + OptiX).
- Dispersion: not used (no clear glass/ice up close).
- Mantaflow: not used (thin water reads better as beads; noted in PLAN.md).
- Cloud CPU check stills: 8 at 25 %, 8 samples (checks/).
- Laptop GPU check: the wide cutaway (~8 s) and the STEEP what-if block (~42 s) show the grey floor under the block edge; acceptable as a studio floor, darken or hide it if it reads as a void.
