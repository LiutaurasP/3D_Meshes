"""Text of the Guide page in the side panel. Each chapter is (title, html, open at start)."""

from viewer.style import ACCENT_HOVER, FIELD, FIELD_BORDER, TEXT, TEXT_DIM


def key(text):
    return (f'<span style="background-color:{FIELD}; color:{TEXT}; '
            f'border:1px solid {FIELD_BORDER};">&nbsp;{text}&nbsp;</span>')


def dim(text):
    return f'<span style="color:{TEXT_DIM};">{text}</span>'


def keys_table(rows):
    cells = "".join(
        f'<tr><td style="padding:3px 12px 3px 0; white-space:nowrap;">{keys}</td>'
        f'<td style="padding:3px 0; color:{TEXT_DIM};">{what}</td></tr>'
        for keys, what in rows
    )
    return f'<table cellspacing="0">{cells}</table>'


def steps(items):
    rows = "".join(
        f'<tr><td style="padding:4px 10px 4px 0; color:{ACCENT_HOVER}; font-weight:600;" valign="top">{i}</td>'
        f'<td style="padding:4px 0;">{text}</td></tr>'
        for i, text in enumerate(items, start=1)
    )
    return f'<table cellspacing="0">{rows}</table>'


P = '<p style="margin:0 0 8px 0;">'


CHAPTERS = [
    ("What this app does", P +
     "It compares two underwater scans of the same place, made at different times: "
     "<b>Scan A</b> (before) and <b>Scan B</b> (after). It lines them up and "
     "then shows what changed between them, like scour holes, fallen objects or damaged walls."
     "</p>" + P + dim(
         "Until real scan data is available, the app comes with simulated underwater "
         "scenes in which the real change is known, so you can check how well everything works.") + "</p>",
     True),

    ("Quick start", steps([
        "Pick a scene under <b>Scene</b>, for example <i>Quay wall – dropped object</i>.",
        "Press <b>Align B to A</b> and watch scan B slide onto scan A.",
        "Press <b>Detect changes</b>. Changed points light up and every changed area gets a box.",
        "Click an area in the list to fly the camera to it.",
        "Tick <b>Show true change</b> under Display to compare with the real change.",
    ]), True),

    ("Moving around", P +
     "<b>Orbit mode</b> (default): drag to turn around whatever is in the middle of the screen "
     "(a white dot shows the point while you drag), " + key("Shift") +
     " + drag to pan, scroll to zoom.</p>" + P +
     "<b>Fly mode</b> (" + key("M") + " to switch): move like in a game with " + key("W") + key("A") + key("S") + key("D") +
     ", go down and up with " + key("Q") + " / " + key("E") + ", hold " + key("Shift") + " to go faster. "
     "Drag to look around, scroll to change the speed.</p>" + P + dim(
         "WASD also works in orbit mode. Fly mode is best for going inside scenes like the flooded tunnel.") + "</p>",
     False),

    ("Keyboard shortcuts", P + dim("On Windows and Linux use Ctrl where the Mac uses Cmd.") + "</p>" + keys_table([
        (key("Cmd") + " " + key("Z"), "undo"),
        (key("Cmd") + " " + key("Shift") + " " + key("Z") + " / " + key("Ctrl") + " " + key("Y"), "redo"),
        (key("Cmd") + " " + key("S"), "save the project"),
        (key("Cmd") + " " + key("O"), "open a project"),
        (key("Cmd") + " " + key("N"), "new project"),
        (key("Cmd") + " " + key("L"), "align B to A"),
        (key("Cmd") + " " + key("D"), "detect changes"),
        (key("]") + " " + key("["), "next / previous changed area"),
        (key("W") + key("A") + key("S") + key("D"), "move"),
        (key("Q") + " " + key("E"), "down / up"),
        (key("Shift"), "move faster"),
        (key("M"), "switch orbit / fly"),
        (key("1") + " " + key("2"), "show or hide scan A / B"),
        (key("R"), "reset the view"),
        (key("Space"), "show or hide this panel"),
        (key("F1"), "open this guide"),
        (key("Cmd") + " " + key("K"), "command palette: type to find any command"),
        (key("B"), "before / after swipe"),
        (key("X"), "cross section"),
        (key("H"), "height difference map"),
        (key("Cmd") + " " + key("Shift") + " " + key("P"), "Display Mode (slowly turning, full screen)"),
        (key("T"), "measure a distance"),
        (key("N"), "pin a note in 3D"),
        (key("L") + " / " + key("Shift") + " " + key("L"), "delete points / keep only points with a lasso"),
        (key("Cmd") + " " + key("Shift") + " " + key("R"), "export the change report (PDF)"),
        (key("Cmd") + " " + key("Shift") + " " + key("C"), "copy the view as a picture (paste it anywhere)"),
        (key("Cmd") + " " + key("1") + " … " + key("9"), "fly to a saved view"),
        (key("Cmd") + " " + key("Shift") + " " + key("D"), "huge scans: full detail here"),
        (key("Esc"), "huge scans: back to the overview"),
        (key("Cmd") + " " + key("/"), "list of all shortcuts (searchable)"),
        (key("Cmd") + " " + key(","), "settings"),
    ]), False),

    ("Projects: saving and opening", P +
     "<b>File → Save</b> stores the whole session in one <b>.subdron</b> file: the scene and its "
     "settings, the alignment, the detected changes, colours, the camera position and how this "
     "panel looks. <b>File → Open</b> brings all of it back exactly as it was.</p>" + P +
     "Scans you imported from files are stored <b>inside</b> the project, so it still opens when "
     "the original files are moved, or on another computer. Example scenes are rebuilt from "
     "their settings, which keeps those projects tiny.</p>" + P + dim(
         "A dot or asterisk in the window title means there are unsaved changes. "
         "Recently used projects are under File → Open Recent.") + "</p>" + P +
     "<b>Your work is safe:</b> unsaved changes are saved in the background every few minutes "
     "(Settings). If the app ever closes unexpectedly, it offers to restore them on the next start.</p>"
     + P + "<b>Drag and drop:</b> drop a <b>.subdron</b> file on the window to open it, or two scan "
     "files to import them (the first by name becomes scan A).</p>",
     False),

    ("Undo and redo", P +
     "Almost everything can be undone: showing and hiding scans, colours, the scene and its "
     "settings, the position of scan B, aligning, detecting changes and the display options. "
     "<b>Edit → Undo</b> says what it will undo, for example <i>Undo Align B to A</i>.</p>" + P + dim(
         "The camera is not part of undo, so undoing a colour change doesn't make the view jump. "
         "Quick repeated changes, like dragging a slider, are undone in one step.") + "</p>",
     False),

    ("Example scenes", P +
     "Every scene is two simulated sonar scans of the same place, with a known change in between. "
     "The list shows the size of each scene.</p>" + keys_table([
         ("<b>Size</b>", "number of points per scan"),
         ("<b>Sensor noise</b>", "measurement error close to the sonar (it grows with distance)"),
         ("<b>Stray points</b>", "share of false echoes in the water, like fish or bubbles"),
         ("<b>Ping stripes</b>", "the stripy density pattern of the sonar pings"),
         ("<b>Variation</b>", "another random version of the same scene (" + dim("Random") + " picks one)"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim("Changes apply right away, there is nothing to confirm.") + "</p>",
     False),

    ("Scan B position", P +
     "A real scan is never made from exactly the same spot twice. The <b>Scan B position</b> "
     "card simulates that: scan B is <b>turned</b> (degrees) and <b>shifted</b> (metres) "
     "compared to A.</p>" + keys_table([
         ("<b>Same as A</b>", "no difference at all, B lies exactly on A"),
         ("<b>Random position</b>", "a new random turn and shift"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "<b>Align B to A</b> has to undo this. A bigger difference is harder: try a large turn "
         "and see when the alignment stops working.") + "</p>",
     False),

    ("Aligning the scans", P +
     "Two scans are never made from exactly the same position, so B first has to be moved onto A. "
     "<b>Align B to A</b> does this with ICP: it pairs every point of B with the closest point of A "
     "and moves B a little closer, round after round.</p>" + keys_table([
         ("<b>Match distance</b>", "points further apart than this are not paired up"),
         ("<b>Max rounds</b>", "ICP stops earlier when nothing changes any more"),
         ("<b>RMSE</b>", "average distance of the pairs, lower is better"),
         ("<b>Fitness</b>", "share of points that found a partner"),
         ("<b>Point to point</b>", "pairs points with points, best for walls"),
         ("<b>Point to plane</b>", "measures to the surface, best for open seabed and tunnels"),
         ("<b>Leave out what changed</b>", "after Detect changes: align again on the parts that did not "
                                           "change only, then the changes are found again"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Each scene picks the method that suits it. Long flat walls need many rounds (about 200), "
         "there is little to hold on to along the wall. Big changes can pull the alignment a few "
         "centimetres off: Leave out what changed fixes that.") + "</p>",
     False),

    ("Finding changes", P +
     "<b>Detect changes</b> measures how far every point is from the other scan's surface. "
     "Points further than the <b>threshold</b> count as changed and are grouped into areas.</p>" + keys_table([
         ("<b>Auto threshold</b>", "picked from the noise in the data (recommended)"),
         ("<b>Smallest area</b>", "smaller groups of changed points are ignored as noise"),
         ("<b>Grey</b>", "only one scan covers this place, so it is not counted as a change"),
         ("<b>Ignore areas only one scan covers</b>", "switch off if something may have vanished with nothing "
                                                      "behind or below it. A wall one scan did not reach higher "
                                                      "up can still show as a change"),
         ("<b>+ added</b>", "something new: an object, sediment, a bulge"),
         ("<b>&minus; removed</b>", "something gone: scour, a hole, a missing rock"),
         ("<b>Volume</b>", "m³ added or removed per area, with its error margin (± m³)"),
         ("<b>Level of detection</b>", "the smallest difference that is real with 95 % certainty, from the "
                                       "sonar noise; areas close to it are marked \"likely\" or \"uncertain\""),
         ("<b>Height map</b> " + key("H"), "the site from above, red where B is higher, blue where it is lower"),
        ("<b>Change animation</b> " + key("P"), "the change happens in front of you: new parts rise out of the "
                                                "old surface, removed parts sink away"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Always align first, otherwise the misalignment itself looks like change. "
         "For example scenes the panel also says how much of the true change was found.") + "</p>",
     False),

    ("Moved objects", P +
     "A block or rock that moved shows up as two changes: a hole where it was and a bump where it is now. "
     "When the same shape fits onto both places, the app shows it as <b>one moved object</b> instead, "
     "with an arrow from where it was to where it is.</p>" + keys_table([
         ("<b>How far</b>", "how far its middle moved, out from the wall or along it, and whether it sank"),
         ("<b>Turned</b>", "how much it turned, and whether it tipped over"),
         ("<b>Less than its size</b>", "a block that slid a little is one area with both a hole and a bump; "
                                       "it is recognised too"),
         ("<b>Clear / likely / possible</b>", "how closely the shape fits; a rock that turned shows other "
                                              "sides, so its fit is weaker"),
         ("<b>Not a move</b>", "in the Areas tab: count them as a removed and an added change again"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Moved objects are left out of the added and removed volume. Switch it off under Change detection: "
         "Recognise moved objects. Try it on Quay toe – displaced blocks.") + "</p>",
     False),

    ("Generate Scan B: test on one scan", P +
     "Only have one scan of a place? <b>Generate Scan B</b> (Scene card, or the File menu) makes the later "
     "scan from it: the same surface surveyed again, with new points and new noise, and with changes planted "
     "into it that are known exactly. After <b>Align</b> and <b>Detect changes</b> the summary says how many "
     "of them were found.</p>" + keys_table([
         ("<b>Changes</b>", "scour, sediment, dropped objects, missing and moved objects, wall dents and "
                            "bulges, marine growth, debris; each with a count, size and depth"),
         ("<b>Where</b>", "where they belong: scour and sediment on the seabed, dents on walls, objects on "
                          "clear seabed. <i>Show what was found in scan A</i> colours seabed, walls and objects"),
         ("<b>Survey differences</b>", "B is turned and moved a little, has fewer points, stray echoes and "
                                       "may stop earlier at one end. None of this is a change: what is found "
                                       "there counts as a false alarm"),
         ("<b>Variation</b>", "the same number always gives the same scan B"),
         ("<b>Test on many versions</b>", "many random scans B in a row, scored together: only counts and "
                                          "shares, no positions"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Changes smaller than about 3.5 times the noise of both scans can't be told from noise; the dialog "
         "says where that limit is for the scan. Scan B made from a confidential scan is confidential too. "
         "File > Open One Scan and Generate Scan B opens a single file for this.") + "</p>",
     False),

    ("Huge scans", P +
     "Subdron's scans can have 100 million points and more, too many to keep in memory or to compare in "
     "one go. Big files open as an <b>overview</b>: one averaged point per few centimetres, for the whole "
     "scan. Every point stays on disk and is loaded where you look closer.</p>" + keys_table([
         ("<b>Import</b>", "the Size part of the Import window suggests the overview for big files; it can "
                           "also thin them out, or take only a stretch along the scan"),
         ("<b>First time</b>", "the files are read once and stored in pieces (a few minutes for 100 million "
                               "points); after that they open in seconds"),
         ("<b>Detect changes</b>", "runs on the overview, then every changed area is measured again with all "
                                   "its points in the background; areas that are not there in full detail "
                                   "are tagged False alarm"),
         ("<b>Pieces</b>", "the Large scan card cuts the scan into stretches of 10 / 20 / 50 m, or into its "
                           "parts (seabed, wall, ships, piles); click one to see it in full detail"),
         ("<b>Full detail here</b> " + key("Cmd") + " " + key("Shift") + " " + key("D"),
          "every point around the selected area or the middle of the view, the rest dimmed around it; "
          + key("Esc") + " goes back"),
         ("<b>Search everything</b>", "goes through the whole scan in full detail: finds changes smaller than "
                                      "the overview shows (slow, can be stopped)"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Try it with Quay with ships – Subdron size. The cache with the stored scans can be emptied in "
         "Settings.") + "</p>",
     False),

    ("Comparing tools", keys_table([
        ("<b>Before / after</b> " + key("B"), "scan A left of a divider, scan B right of it; drag the divider "
                                              "across the view to wipe between them"),
        ("<b>Cross section</b> " + key("X"), "click two points on the scan: a side view of A and B along that "
                                             "line opens, red where material was added, blue where it was removed"),
        ("<b>Measure</b> " + key("T"), "click two points: the distance appears in 3D, the status shows the "
                                       "horizontal and vertical part"),
        ("<b>Note</b> " + key("N"), "click a place and type a note; it is pinned there in 3D, saved in "
                                    "the project and listed in the report (Analyze → Notes flies to it)"),
        ("<b>Esc</b>", "cancels a tool before the second click; afterwards it removes the lines. They also "
                       "go when you switch to another scene or comparison, the cross section line when you close "
                       "its window"),
        ("<b>Saved views</b>", "Camera → Save view… stores the camera; click it later to fly back "
                               "(also " + key("Cmd") + " " + key("1") + " … " + key("9") + ", saved in the project)"),
        ("<b>Command palette</b> " + key("Cmd") + " " + key("K"), "type a few letters, for example "
                                                                  "\"algn\", and press Enter"),
        ("<b>History</b>", "the History tab lists every step; click one to jump back to it"),
        ("<b>Minimap</b> " + key("Shift") + " " + key("M"), "the site from above in the corner with the camera "
                                                            "on it; click it to fly there"),
    ]), False),

    ("Timeline: more than two scans", keys_table([
        ("<b>Load</b>", "File → Import Scan Series, or drop three or more scan files on the window. They are "
                        "put in order by the date in their names (2025-03-14, 20250314, 14.03.2025 or 2025-03). "
                        "Try File → Example Scenes → Scan Series"),
        ("<b>Slider</b>", "picks the later scan; Compare with: the first scan (change so far) or the "
                          "scan before (change since last time)"),
        ("<b>Automatic</b>", "every new comparison is aligned and checked for changes by itself"),
        ("<b>Instant</b>", "each comparison keeps its alignment and results; " + key("Cmd") + " " + key("Z")
                           + " goes back to the previous one"),
        ("<b>Saved</b>", "a project keeps all scans and every comparison: its alignment, the changes found and "
                         "the tags, status and comments of its areas, plus the dates and the view"),
    ]), False),

    ("Scans card: the whole series", keys_table([
        ("<b>Show all</b>", "every scan at once, each in its own colour from blue (oldest) to orange (newest); "
                            "the boxes and " + key("1") + " … " + key("9") + " show and hide single scans"),
        ("<b>Align and compare all</b>", "aligns every scan with the first one and with the scan before, and "
                                         "finds what changed, in the background with one progress bar: after "
                                         "that every Timeline comparison is instant"),
        ("<b>Dates</b>", "when each scan was made, read from the file names or typed in (2025-03-14); "
                         "the Timeline shows them and rates are worked out per month"),
        ("<b>Through time</b>", "Areas tab: every changed area followed through all scans with a small trend "
                                "line, its volume now and its rate; click one for its chart"),
        ("<b>Estimate</b>", "the chart's dashed line: the volume in 6 months if it keeps changing at the "
                            "same rate. A simple projection, not a prediction"),
        ("<b>When changed</b>", "Colours → When changed: each changed spot in the colour of the scan in which "
                                "it first changed, grey where nothing changed"),
        ("<b>Report</b>", "the PDF gets a Change over time chapter: the scans with dates, every area with its "
                          "rate, and its chart"),
    ]), False),

    ("Cleaning scans", keys_table([
        ("<b>Delete points</b> " + key("L"), "draw around fish, bubbles or anything else that does not belong; "
                                             "everything inside the outline is removed, at every depth"),
        ("<b>Keep only</b> " + key("Shift") + " " + key("L"), "draw around the part you want to compare; "
                                                              "the rest is removed (crop)"),
        ("<b>Remove stray points</b>", "Edit menu: removes single points far away from their neighbours"),
        ("<b>Protect a scan</b>", "hide it first (" + key("1") + " / " + key("2") + "): hidden scans are never cleaned"),
        ("<b>Undo</b>", key("Cmd") + " " + key("Z") + " puts every removed point back exactly where it was"),
        ("<b>Very big scans</b>", "above 8 million points the view draws an evenly spread part, alignment, "
                                  "detection and measuring still use every point (Settings → Draw at most)"),
    ]), False),

    ("Areas tab: inspecting changes", keys_table([
        ("<b>Table</b>", "every changed area with its volume, tag and status; click a column to sort, "
                         "click a row to fly there"),
        ("<b>Show</b>", "only open areas, only added or removed ones, or everything except false alarms"),
        ("<b>Tag</b>", "debris, scour, sediment, damage, structure, marine growth or false alarm"),
        ("<b>Status</b>", "open, checked or resolved, plus a comment, all saved and listed in the report"),
        ("<b>Detect again</b>", "areas at the same place keep their tag, status and comment"),
    ]), False),

    ("Display Mode", P + "For presentations and trade fair stands: the scan turns slowly on its own, full "
     "screen, with the Subdron logo and a caption.</p>" + keys_table([
        ("<b>Start</b> " + key("Cmd") + " " + key("Shift") + " " + key("P"), "View → Display Mode"),
        ("<b>Stop</b>", "any key or click; everything is put back as it was"),
        ("<b>Settings</b>", "View → Display Mode Settings: speed, direction, caption, what is shown"),
        ("<b>Tour</b>", "with two or more saved views it flies from one to the next"),
        ("<b>Change animation</b>", "can play over and over while the display turns (Settings)"),
        ("<b>Screen</b>", "stays on while the display runs"),
    ]), False),

    ("Sharing results", keys_table([
        ("<b>Change report</b>", "File → Export → Change Report (PDF): summary, a picture of the scene, "
                                 "a table and close-ups of the changed areas, and your notes"),
        ("<b>Turntable</b>", "File → Export → Turntable Animation: the camera circles once around the "
                             "scene, saved as a GIF that plays in any browser or presentation"),
        ("<b>Screenshot</b>", "File → Export → Screenshot saves exactly what the 3D view shows"),
        ("<b>Report details</b>", "client, site, inspector, reference and remarks for the first page"),
        ("<b>Tables and GIS</b>", "the changed areas as CSV (Excel) or GeoJSON (GIS), in real coordinates"),
        ("<b>Aligned scan</b>", "scan B in its aligned position as LAZ, PLY or XYZ for other software"),
        ("<b>Command line</b>", "python sonar_cli.py compare a.laz b.laz --report --csv: no window needed, "
                                "series of scans too (see the README)"),
    ]) + '<p style="margin:8px 0 0 0;">' + dim("Run Detect Changes first, so the report can list the changed areas.")
     + "</p>", False),

    ("Colours and highlights", keys_table([
        ("<b>Per scan</b>", "A and B in their own colour (click a swatch to change it)"),
        ("<b>Depth</b>", "depth below the water surface, shallow red to deep blue"),
        ("<b>Change</b>", "after Detect changes: blue removed, white unchanged, red added"),
        ("<b>When changed</b>", "scan series: the scan in which each spot first changed (after Align and "
                                "compare all)"),
        ("<b>Changed points</b>", "highlight of what was detected, colour can be picked"),
        ("<b>Show true change</b>", "where the change really is (example scenes only)"),
        ("<b>Background</b>", "click the swatch in Clouds to change it"),
        ("<b>Depth shading</b>", "gives dense scans more relief (eye-dome lighting)"),
        ("<b>Status bar</b>", "shows x, y and depth of the point under the mouse"),
    ]), False),

    ("Using your own scans", P +
     "Use <b>File → Import Two Scans</b> or drop two files on the window: the earlier scan is A, the later "
     "one B. The Import window shows what each file is and lets you check the settings.</p>" + keys_table([
         ("<b>Point clouds</b>", "LAS, LAZ, E57, PLY, PCD, PTS"),
         ("<b>Text tables</b>", "XYZ, TXT, CSV, DAT with any separator: pick which column is x, y, z "
                                "and intensity, the preview shows the result"),
         ("<b>Depth grids</b>", "GeoTIFF and ESRI ASCII grids: one point per cell"),
         ("<b>Meshes</b>", "OBJ, STL, PLY meshes: points are spread over the surface"),
         ("<b>Units</b>", "metres, centimetres, millimetres, feet or US survey feet"),
         ("<b>Depth direction</b>", "found automatically; choose it yourself if the seabed comes out upside down"),
         ("<b>Real coordinates</b>", "big UTM numbers are shifted for smooth drawing, the status bar, notes "
                                       "and the report still show the real ones"),
         ("<b>Intensity</b>", "if the files have it: Colours → Intensity shows the sonar return strength"),
     ]) + '<p style="margin:8px 0 0 0;">' + dim(
         "Raw multibeam recordings (.xtf, .gsf, .s7k, .all) have to be processed in your sonar software "
         "first: export the cleaned scan as LAS/LAZ, XYZ or CSV.") + "</p>",
     False),

    ("Tips and troubleshooting", keys_table([
        ("<b>Everything is changed</b>", "align first, or the threshold is too low"),
        ("<b>Nothing is found</b>", "the change may be smaller than the noise: lower the threshold"),
        ("<b>Alignment looks off</b>", "try the other Method, raise Max rounds or the Match distance"),
        ("<b>Lots of tiny areas</b>", "raise Smallest area, big scans find many small fringe pieces"),
        ("<b>Too slow</b>", "use fewer points; ICP already thins big scans to 50k points"),
        ("<b>Lost in the scene</b>", "press " + key("R") + " to reset the view"),
    ]), False),
]
