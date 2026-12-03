to launch iOS/Linux: 
1) "bash setup.sh" in the terminal to download dependencies
2) run main.py

to launch Windows:
1) ".\setup.ps1" in the terminal to download dependencies.
2) run main.py

Subdron Sonar Studio (desktop app):
run app.py (after the setup above). It uses Qt + PyVista for the window and Open3D for the data.
Projects are saved as .subdron files (File > Save), with undo / redo for almost every action.
The Plotly viewer from main.py still works as before.
New to the app? The start screen (or Help > Tutorial) has a 5-minute step-by-step tutorial.
Know the basics? The Guide (or Help > Advanced Tutorial) has "The Storm Season": six chapters
on a wind turbine foundation scanned four times (Timeline, cleaning, measuring, reporting).
Quick check that the viewer works on your machine: python tests/smoke_test.py

### Windows app bundle

Extract the full `Subdron-Sonar-Studio-0.3.0-Windows-x64.zip` and open
`Subdron Sonar Studio.exe` inside the extracted folder. The ZIP includes the
desktop dependencies and the DC3DCD model. DC3DCD labeling runs on the CPU
without a separate Python or Docker install.

Tools in the app: before/after swipe (B), cross section (X), measure (T),
notes pinned in 3D (N), saved camera views, command palette (Cmd/Ctrl+K),
History tab. File > Export makes a PDF change report, a turntable GIF or a
screenshot. The Guide tab in the side panel explains everything.

More than two scans of one place (File > Import Scan Series, or drop 3+ files on
the window; they are ordered by the date in their names): the Timeline compares
any two, the Scans card shows all of them at once (keys 1-9), "Align and compare
all" follows every changed area through time (Areas tab: trend, rate per month,
chart), Colours > When changed shows in which scan each spot first changed, and
the PDF report gets a "Change over time" chapter.

Huge scans (100 million points and more, like Subdron's): big files open as an overview,
one averaged point per few cm, while every point stays on disk (scan_store.py). Detect
Changes runs on the overview and then measures every changed area again in full detail
(large_scans.py). The Large scan card cuts the scan into 10 / 20 / 50 m pieces or into its
parts found automatically (seabed, wall, ships, piles; parts.py); click one for full detail.
"Search everything in full detail" goes through the whole scan piece by piece. Try it with
the scene "Quay with ships – Subdron size" (2M up to 100M points per scan, written to LAZ
files once; Scan settings > Size).

Moved objects (displaced.py): a block or rock that moved is recognised as one object instead
of a hole plus a bump, with how far and which way it moved and how much it turned. Try
"Quay toe – displaced blocks".

Command line (no window), for many scans at once:
    python sonar_cli.py compare before.laz after.laz --out results --report --csv --geojson
    python sonar_cli.py series scans_folder --out results
    python sonar_cli.py compare a.laz b.laz --overview --full-detail --report   # huge scans
Reads every format the app reads (LAS/LAZ, E57, PLY, PCD, XYZ/CSV, GeoTIFF, ...),
aligns, detects changes, measures volumes and writes reports, tables and the
aligned scan. series compares every scan with the first and with the one
before and writes series_summary.csv. python sonar_cli.py -h lists all options.

Building the desktop app (packaging/):
    pip install pyinstaller
    python packaging/build.py
macOS gives dist/Subdron Sonar Studio.app, Windows gives
dist/Subdron Sonar Studio/Subdron Sonar Studio.exe. For a Windows installer
that also opens .subdron files on double click, compile
packaging/windows_installer.iss with Inno Setup afterwards.
The app is not signed: on macOS right click > Open the first time.
build.py starts the finished app once with --self-test (align, detect, report,
exports) and fails if anything is missing in the package.
On GitHub: Actions > Build app > Run workflow (or push a tag like v0.2.0)
builds both apps; download them from the run's Artifacts.

To include DC3DCD in a Windows build, place `sonar-whole-direction-15.npz` in
`dc3dcd/work/models/` before running `packaging/build.py`. The build bundles the
model when the file is present. To share the portable app, zip the entire
`dist/Subdron Sonar Studio/` folder.

Problems: unexpected errors are written to a log file (Help > Show Log File)
instead of closing the app.

Example data (datasets/):
Synthetic underwater scan scenes (harbour wall, sheet pile wall, bridge pier,
harbour basin, quay wall) with a known change between scan A and B. Pick them
in the Scene card of the app, or use them from Python:
    from datasets import generate
    pair = generate("harbour_wall_scour")

Change detection (change_detection.py):
Compares two aligned scans, marks changed points (with a threshold set
automatically from the noise) and groups them into areas:
    from change_detection import detect_changes
    result = detect_changes(cloud_a, aligned_cloud_b)
In the app: align first, then "Detect changes" in the Change detection panel.

Two ways to measure the distance between the scans (Method in the Change
detection panel, Analyze > Method, or --change-method in sonar_cli.py):
- Nearest surface (default): distance to the closest point of the other scan,
  along its surface normal, with one automatic threshold for the whole scan.
- M3C2 (Lague et al. 2013, computed with py4dgeo, see m3c2.py): averages both
  scans in a small cylinder along the normal and gives every point its own
  level of detection (incl. an estimated registration error).
    result = detect_changes(cloud_a, aligned_cloud_b, method="m3c2")
The grouping into areas (DBSCAN), volumes and reports are the same for both.
M3C2 has two sizes of its own, in point spacings (Cylinder and Normals in the
panel, --m3c2-cylinder / --m3c2-normals on the command line). With Auto ticked
it uses the defaults in m3c2.py, picked with the benchmark below:
- Cylinder: radius in which both scans are averaged. Bigger = less noise and
  shallower changes found, but small changes blur and rough surfaces mix faces.
- Normals: neighbourhood for the surface direction. Bigger = steadier on noisy
  walls, smaller = follows corners and bends.

Which one is better? Compare them on the example scenes, where the true change
is known (found = recall, false alarms = 1 - precision, F1):
    python benchmark_change_detection.py              # every scene, both methods
    python benchmark_change_detection.py --aligned    # after a real ICP alignment
    python benchmark_change_detection.py harbour_wall_scour quay_wall_bulge
It writes a table to the terminal and benchmark_results.csv. The app shows the
same numbers ("Compared to the true change") after Detect changes.

Tests: python -m pytest tests (needs: pip install pytest)

### Change types with DC3DCD

Choose **Label changes with DC3DCD** after detecting changes in an aligned scan pair. Review and name clusters in the **Clusters** tab. Desktop labeling can run locally from an exported model. The [DC3DCD guide](dc3dcd/README.md) covers model setup, export and Docker training.
