// Internal plate only. Measure case bosses and board outlines before cutting.
// Export as DXF with OpenSCAD. Dimensions in mm. Tie boards to insulated carriers.
// Revision 3 (2026-12-18): rounded corners and lightening windows where no board ties or screws
// pass; the printed plate also gets a chamfered bed edge and softened top edge.
// Same outline size, corner screw holes and tie slots.

// ---------- material profile: https://oasisagritech.org/designs/print-guide/ ----------
// Starting values, not print-tested. Export mating parts with the same profile.
material_profile = "PLA_BENCH";  // "PLA_BENCH" (geometry as drawn) | "PETG_FIELD" | "ASA_FIELD"
shrink_comp = -1;                // added size in percent; -1 = profile value (ASA 0.3, others 0)
fit_clearance = -1;              // added radial clearance in mm on sliding and snap fits; -1 = profile value
mat_shrink = shrink_comp >= 0 ? shrink_comp : material_profile == "ASA_FIELD" ? 0.3 : 0;
mat_fit = fit_clearance >= 0 ? fit_clearance : material_profile == "ASA_FIELD" ? 0.2 : material_profile == "PETG_FIELD" ? 0.1 : 0;
assert(material_profile == "PLA_BENCH" || material_profile == "PETG_FIELD" || material_profile == "ASA_FIELD", "unknown material_profile");
module mat_scale() { scale((1 + mat_shrink / 100) * [1, 1, 1]) children(); }
width=140;
height=90;
inset=8;
hole=3.5;
thickness=0;   // 0: 2D outline for DXF (default); 3: printable plate for STL
corner_r=6;
eps=0.05;
module rr2d(w, d, r) {   // rounded rectangle, centred (hull of four circles)
  rr = min(r, w/2, d/2);
  hull() for (sx = [-1, 1], sy = [-1, 1]) translate([sx*(w/2 - rr), sy*(d/2 - rr)]) circle(r = rr, $fn=36);
}
module outline2d(k=0) { translate([width/2, height/2]) rr2d(width - 2*k, height - 2*k, corner_r - k); }
// windows: [centre x, centre y, w, h]; at least 3 mm from every slot, 5 mm from the screw holes
windows = [[71, 45, 20, 62],                        // between the two boards
           [44.5, 47.5, 15, 13], [97.5, 47.5, 15, 13], // between each board's slot rows
           [19.5, 45, 11, 56], [122, 45, 11, 56]];   // outside the slots
module cutouts2d() {
    for(x=[inset,width-inset], y=[inset,height-inset])
        translate([x,y]) circle(d=hole,$fn=36);
    for(x=[30,55,85,110], y=[25,58])
        translate([x,y]) square([3,12]);
    for (w = windows) translate([w[0], w[1]]) rr2d(w[2], w[3], 4);
}
module plate2d() { difference() { outline2d(); cutouts2d(); } }
module plate3d() {
  difference() {
    hull() {   // 0.6 mm chamfer on the bed edge, 0.6 mm on the top edge
      linear_extrude(height=eps) outline2d(0.6);
      translate([0,0,0.6]) linear_extrude(height=thickness-1.2) outline2d();
      translate([0,0,thickness-eps]) linear_extrude(height=eps) outline2d(0.6);
    }
    translate([0,0,-1]) linear_extrude(height=thickness+2) cutouts2d();
  }
}
mat_scale() if (thickness > 0) plate3d(); else plate2d();
