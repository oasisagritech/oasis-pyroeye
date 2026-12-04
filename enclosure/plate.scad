// Internal plate only. Measure case bosses and board outlines before cutting.
// Export as DXF with OpenSCAD. Dimensions in mm. Tie boards to insulated carriers.
width=140;
height=90;
inset=8;
hole=3.5;
difference() {
    square([width,height]);
    for(x=[inset,width-inset], y=[inset,height-inset])
        translate([x,y]) circle(d=hole,$fn=36);
    for(x=[30,55,85,110], y=[25,58])
        translate([x,y]) square([3,12]);
}
