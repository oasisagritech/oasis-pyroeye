# PyroEye: 3D-printable parts

Internal mounting plate. The DXF is for cutting; the STL is the same outline, 3 mm thick.

**Status:** CAD available: drafted in OpenSCAD and rendered to STL. Not sliced, printed or fit-checked.

Source: `plate.scad` (OpenSCAD 2021.01 or later). Board and sensor sizes are nominal: measure yours and edit the source before printing.

| File | Size X × Y × Z (mm) | Solid volume, before (cm³) | Revision 3 (cm³) | Saved |
|---|---|---|---|---|
| `stl/plate.stl` | 140 × 90 × 3 | 36.8 | 28.2 | 23% |

**Revision 3 (2026-12-18):** rounded corners and five lightening windows where no board tie or screw passes (at least 3 mm from every tie slot), plus a chamfered bed edge and softened top edge on the printed plate. The outline size, the four corner screw holes and the eight tie slots are unchanged. `plate.dxf` is regenerated from the same outline. `plate.scad` now draws the 2D outline by default (for DXF, as before) and the printable plate with `-D thickness=3`. Volumes are solid volumes; actual filament depends on infill. Checks: `parts_check.json` with the Oasis parts checker (`tools/parts_check/parts_check.py` in the oasisagritech-site repo).

## Printing

- Stage 1, bench and demo: PLA+, indoors only. It softens at about 55–60 °C: never outdoors or in a barn, and never left in a parked vehicle or closed trunk in a warm climate.
- Stage 2, field trial, once the geometry is settled: ASA for sun and barns, or PETG for shade. Set `material_profile` to `ASA_FIELD` or `PETG_FIELD` and export again; the STL files are `PLA_BENCH`.
- Guide: https://oasisagritech.org/designs/print-guide/

3D view: https://oasisagritech.org/designs/pyroeye/

Licence: CERN-OHL-P-2.0 (hardware).
