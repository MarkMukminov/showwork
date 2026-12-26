# The bill of materials page (archived on 2026-12-26)

The page listed seals, fasteners, stock, fittings, instruments and other parts.
The team did not like how it looked. Look at it again after the CAD is complete.

| File | Contents |
|---|---|
| `showwork_bom.py` | The page code. |
| `bom.json` | The part list. It refers to script values by `script:symbol`. |
| `bom.js` | The clicks and the CSV download. It was in `site/`. |
| `bom.css` | The styles that were in `site/style.css`. |

Nothing on the website loads these files.

To bring the page back, revert the commit that archived it. The script values can
change before then, so run the tests after the revert.

## Check these in the CAD

I checked these two in the code on 2026-12-26.

1. `cad/rde_mockup.py` cuts all three face grooves 0.052 inch deep. The inner and outer rings are 0.103 inch thick. The tube seal uses 0.077 inch for that ring size.
2. The port thread depth is 13.56 mm, which is the 1/2 NPT value. The ports are 3/8 NPT and 1/4 NPT.

An agent reported these, and nobody checked them.

1. The bolt spacing uses a 9.525 mm head. The nuts are 12.83 mm across the corners.
2. `L_rod` gives a 72 mm rod. The mockup rod is 70.4 mm.
3. The model and `L_rod` have no washers.
4. The assembly subtitle says three O-rings. The design has four.
