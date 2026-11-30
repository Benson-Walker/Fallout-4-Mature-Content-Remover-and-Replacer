#!/usr/bin/env python3
"""Build day in one command: every step in order, stopping at the first problem.

  python teen_build.py --config build-config.json            run everything
  python teen_build.py --config build-config.json --list     show the steps
  python teen_build.py --config build-config.json --from scan   resume at a step
  python teen_build.py --config build-config.json --only verify

Automatic steps run by themselves. FO4Edit steps tell you exactly which script(s) to run
(FO4Edit started from MO2 with the Teen profile), wait for Enter, then check the output
file really is new; a stale or missing output stops the build. Every step's result goes to
environment/build-<time>.log. The game is never started: the last step is the pre-launch
check in CHECK-ONLY mode.

build-config.json (copy build-config.example.json): paths to MO2, the profile, FO4Edit's
Edit Scripts folder, Python, and the optional tool inputs (unpacked voices/materials/meshes,
xWMAEncode, texconv, the default perk clip). Steps whose inputs aren't configured are
skipped and listed as skipped, never silently.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SCRIPTS = PROJECT / "scripts"

PATCH_SCRIPTS = [
    "TeenPatch_Rename", "TeenPatch_Subtitles", "TeenPatch_TextEdits", "TeenPatch_HideDialogue",
    "TeenPatch_Perks", "TeenPatch_NoSmoking", "TeenPatch_Outfits", "TeenPatch_Gore",
    "TeenPatch_Undergarments", "TeenPatch_LoadScreens",
]


class Stop(Exception):
    """A step failed: the build stops here, with this explanation."""


class Skip(Exception):
    """A step's inputs aren't configured: noted as skipped, the build goes on."""


class Context:
    def __init__(self, cfg, interactive=True, runner=None, ask=None, log=None, now=time.time):
        self.cfg = cfg
        self.interactive = interactive
        self.run = runner or self._run
        self.ask = ask or (lambda msg: input(msg))
        self.log = log or (lambda line: print(line))
        self.now = now
        self.scans = Path(cfg.get("scans_dir") or PROJECT / "spoilers" / "scans")
        self.edit_scripts = Path(cfg["fo4edit_edit_scripts"]) if cfg.get("fo4edit_edit_scripts") else None

    def _run(self, cmd):
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()

    def python(self, script, *args):
        return self.run([self.cfg.get("python") or sys.executable, "-I", str(SCRIPTS / script), *map(str, args)])

    def powershell(self, script, *args):
        return self.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                         str(SCRIPTS / "windows" / script), *map(str, args)])

    def need(self, *keys):
        missing = [k for k in keys if not self.cfg.get(k)]
        if missing:
            raise Skip("not configured: " + ", ".join(missing))

    def must(self, ok, why):
        if not ok:
            raise Stop(why)

    def fo4edit(self, scripts, outputs):
        """Ask the player to run FO4Edit scripts; then every output must be newer than now."""
        start = self.now()
        lines = "\n".join(f"      - {s}" for s in scripts)
        msg = (f"\n  In FO4Edit (start it from MO2, Teen profile), apply in this order:\n{lines}\n"
               "  Then close FO4Edit (tick TeenPatch.esp if it asks to save).\n  Press Enter when done: ")
        if not self.interactive:
            raise Stop("this step needs FO4Edit; run without --yes, or run those scripts first")
        self.ask(msg)
        for out in outputs:
            p = Path(out)
            if not p.exists():
                raise Stop(f"expected output not found: {p.name}. Did the script run without errors?")
            if p.stat().st_mtime < start - 2:
                raise Stop(f"{p.name} wasn't updated by this run (it's older than the step)")


def find_patch(cfg):
    mo2 = Path(cfg["mo2"])
    for p in (mo2 / "overwrite" / "TeenPatch.esp", mo2 / "mods" / "Teen Patch" / "TeenPatch.esp"):
        if p.exists():
            return p
    return None


# ---------------- steps ----------------

def s_preflight(c):
    c.need("mo2", "profile", "fo4edit_edit_scripts")
    for k in ("mo2", "fo4edit_edit_scripts"):
        c.must(Path(c.cfg[k]).is_dir(), f"{k} folder not found: {c.cfg[k]}")
    c.must((Path(c.cfg["mo2"]) / "profiles" / c.cfg["profile"]).is_dir(), f"MO2 profile not found: {c.cfg['profile']}")
    lists = Path(c.cfg.get("wordlists_dir") or PROJECT / "spoilers" / "wordlists")
    c.must(lists.is_dir() and any(lists.glob("*.txt")),
           "the scanner's word lists aren't on this PC (spoilers/wordlists): ask Claude to copy them over")
    if os.name == "nt":
        rc, out = c.run(["tasklist", "/FI", "IMAGENAME eq Fallout4.exe"])
        c.must("fallout4.exe" not in out.lower(), "Fallout 4 is running: close it first")
    return "paths, profile and word lists in place; game not running"


def s_backup(c):
    rc, out = c.powershell("Backup-TeenMods.ps1", "-MO2Path", c.cfg["mo2"], "-ProfileName", c.cfg["profile"])
    if rc != 0 and "None of the Teen mod folders exist" in out:
        return "nothing to back up yet (first build)"
    c.must(rc == 0, "backup failed or didn't verify:\n" + out[-800:])
    return "Teen Patch, Teen mods and profile backed up and verified"


def s_baseline(c):
    rc, out = c.powershell("Baseline-Manifest.ps1", "-Mode", "Verify")
    c.must(rc == 0, "the original game folder has changed since the baseline:\n" + out[-800:])
    return "original game unchanged"


def s_copy_inputs(c):
    n = 0
    for f in list((SCRIPTS / "fo4edit").glob("*.pas")) + list((SCRIPTS / "fo4edit").glob("teen-patch-*.txt")):
        shutil.copy2(f, c.edit_scripts / f.name)
        n += 1
    return f"{n} scripts and lists copied into Edit Scripts"


def s_export_before(c):
    (c.edit_scripts / "TeenText_mode.txt").write_text("before\n")
    out = c.edit_scripts / "TeenText_export_before.tsv"
    c.fo4edit(["TeenPatch_ExportText   (mode: before)"], [out])
    c.scans.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out, c.scans / out.name)
    return "text exported (without the Teen Patch's own changes)"


def s_scan(c):
    rc, out = c.python("textscan/textscan.py", c.scans / "TeenText_export_before.tsv", "--out", c.scans)
    c.must(rc == 0, "the scanner failed:\n" + out[-800:])
    for n in ("subtitle_edits.tsv", "text_edits.tsv"):
        shutil.copy2(c.scans / n, c.edit_scripts / n)
    return "scanned; mute plan, subtitle and text edits ready"


def s_patch(c):
    c.need("mo2")
    before = find_patch(c.cfg)
    old = before.stat().st_mtime if before else 0
    start = c.now()
    c.fo4edit(PATCH_SCRIPTS, [])
    p = find_patch(c.cfg)
    c.must(p is not None, "TeenPatch.esp wasn't saved (look in MO2's Overwrite)")
    c.must(p.stat().st_mtime >= start - 2 and p.stat().st_mtime != old,
           "TeenPatch.esp wasn't updated: was it ticked when FO4Edit closed?")
    dest = Path(c.cfg["mo2"]) / "mods" / "Teen Patch" / "TeenPatch.esp"
    if p != dest:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
    return "Teen Patch built (moved into the 'Teen Patch' mod)"


def s_voice(c):
    c.need("voices_dir", "xwma")
    out = Path(c.cfg["mo2"]) / "mods" / "Teen Voice Mutes"
    args = ["--plan", c.scans / "mute_plan.csv", "--voices", c.cfg["voices_dir"], "--out", out,
            "--xwma", c.cfg["xwma"]]
    for ov in c.cfg.get("voice_overrides") or []:
        args += ["--override", ov]
    rc, txt = c.python("voicemute/voicemute.py", *args)
    c.must(rc == 0, "voice muting reported errors:\n" + txt[-800:])
    rc, txt = c.python("voicemute/voicemute.py", *args, "--check")
    c.must(rc == 0, "a muted voice file isn't silent where it should be:\n" + txt[-800:])
    return "voice lines muted; every window measured silent"


def s_gore(c):
    c.need("materials_dir", "meshes_dir", "gore_materials", "gore_meshes")
    out = Path(c.cfg["mo2"]) / "mods" / "Teen Gore Blanks"
    rc, txt = c.python("gore/gore_blank.py", "--list", c.cfg["gore_materials"], "--materials", c.cfg["materials_dir"],
                       "--meshes", c.cfg["meshes_dir"], "--gore-meshes", c.cfg["gore_meshes"], "--out", out)
    c.must(rc == 0, "gore blanking failed:\n" + txt[-800:])
    if not (c.cfg.get("precombined") and c.cfg.get("survey_dir")):
        return "gore materials blanked (shared ones skipped and reported; merged-scenery step not configured)"
    sv = Path(c.cfg["survey_dir"])
    args = ["--shared", out / "blank_report.csv", "--gore-refs", sv / "TeenSurvey_gore_refs.csv",
            "--members", sv / "TeenSurvey_precombined_members.csv", "--gore-meshes", c.cfg["gore_meshes"],
            "--materials", c.cfg["materials_dir"], "--meshes", c.cfg["meshes_dir"], "--out", out]
    for plugin, root in c.cfg["precombined"].items():
        args += ["--precombined", f"{plugin}={root}"]
    rc, txt = c.python("gore/precombine_blank.py", *args)
    c.must(rc == 0, "hiding gore in merged scenery failed:\n" + txt[-800:])
    return "gore materials blanked; shared-material gore hidden in merged scenery where only gore uses it"


def s_undergarments(c):
    c.need("undergarment_png_dir", "texconv")
    out = Path(c.cfg["mo2"]) / "mods" / "Teen Undergarments"
    if not (out / "undergarment_plan.json").exists():
        raise Skip("no plan yet (run build_undergarments.py plan once the garment is chosen)")
    rc, txt = c.python("undergarments/build_undergarments.py", "build", "--out", out,
                       "--png", c.cfg["undergarment_png_dir"], "--texconv", c.cfg["texconv"])
    c.must(rc == 0, "the white undergarments didn't build:\n" + txt[-800:])
    return "white undergarments built"


def s_blank_art(c):
    c.need("default_perk_clip")
    out = Path(c.cfg["mo2"]) / "mods" / "Teen Blank Art"
    names = c.cfg.get("perk_clip_names") or str(SCRIPTS / "blankart" / "perk-clips-to-replace.txt")
    if not Path(names).exists():
        raise Skip("no perk clip names yet (from the survey: TeenSurvey_perks.csv, clip=)")
    rc, txt = c.python("blankart/blank_art.py", "perk", "--default", c.cfg["default_perk_clip"],
                       "--names", names, "--out", out)
    c.must(rc == 0, "perk animations weren't replaced:\n" + txt[-800:])
    return "failing perk animations replaced by the thumbs-up"


def s_survey_after(c):
    (c.edit_scripts / "TeenText_mode.txt").write_text("after\n")
    outs = [c.edit_scripts / "TeenText_export_after.tsv", c.edit_scripts / "TeenSurvey_summary.txt"]
    c.fo4edit(["TeenPatch_Survey", "TeenPatch_ExportText   (mode: after)"], outs)
    dest = c.scans / "survey-after"
    dest.mkdir(parents=True, exist_ok=True)
    for f in c.edit_scripts.glob("TeenSurvey_*"):
        shutil.copy2(f, dest / f.name)
    shutil.copy2(outs[0], c.scans / outs[0].name)
    return "fresh survey and text export taken with the Teen Patch on"


def s_verify(c):
    fe = SCRIPTS / "fo4edit"
    args = ["--out", c.scans / "verify", "--export", c.scans / "TeenText_export_after.tsv",
            "--survey", c.scans / "survey-after", "--names", fe / "teen-patch-names.txt",
            "--perks", fe / "teen-patch-perks.txt", "--smoking", fe / "teen-patch-smoking.txt",
            "--outfits", fe / "teen-patch-outfits.txt", "--gore", fe / "teen-patch-gore.txt",
            "--undergarments", fe / "teen-patch-undergarments.txt", "--mute-plan", c.scans / "mute_plan.csv"]
    vr = Path(c.cfg.get("mo2", ".")) / "mods" / "Teen Voice Mutes" / "voicemute_report.csv"
    if vr.exists():
        args += ["--voice-report", vr]
    br = Path(c.cfg.get("mo2", ".")) / "mods" / "Teen Gore Blanks" / "blank_report.csv"
    if br.exists():
        args += ["--gore-report", br]
    pr = br.parent / "precombine_report.csv"
    if pr.exists():
        args += ["--precombine-report", pr]
    if c.cfg.get("gore_manual"):
        args += ["--gore-manual", c.cfg["gore_manual"]]
    rc, txt = c.python("verify/verify_build.py", *args)
    c.must(rc == 0, "the build check found problems (spoiler-free summary: "
                    f"{c.scans / 'verify' / 'verify_summary.txt'})")
    return "every change checked: PASS"


def s_reports(c):
    manual = c.scans / "remaining-manual.csv"
    if not manual.exists():
        shutil.copy2(SCRIPTS / "report" / "remaining-manual.template.csv", manual)
    args = ["--verify", c.scans / "verify", "--manual", manual, "--out", PROJECT / "environment" / "reports",
            "--spoilers-out", c.scans]
    ev = c.scans / "evidence.csv"
    if ev.exists():
        args += ["--evidence", ev]
    rc, txt = c.python("report/make_reports.py", *args)
    return ("READY FOR YOUR DECISION" if rc == 0 else "NOT READY") + \
        f": see {PROJECT / 'environment' / 'reports'} (remaining-list.md, confidence-report.md)"


def s_prelaunch(c):
    rc, out = c.powershell("Start-TeenFallout4.ps1", "-MO2Path", c.cfg["mo2"], "-ProfileName", c.cfg["profile"])
    return "pre-launch check (check only, nothing started): " + ("PASSED" if rc == 0 else "BLOCKED, as expected until -Record")


STEPS = [
    ("preflight", "Preflight: paths, profile, word lists, game closed", s_preflight),
    ("backup", "Back up the Teen Patch, Teen mods and profile", s_backup),
    ("baseline", "Original game unchanged (baseline)", s_baseline),
    ("inputs", "Copy scripts and lists into FO4Edit's Edit Scripts", s_copy_inputs),
    ("export", "FO4Edit: export the text (before the patch)", s_export_before),
    ("scan", "Scan the text, plan mutes and edits", s_scan),
    ("patch", "FO4Edit: build the Teen Patch (10 scripts)", s_patch),
    ("voice", "Mute voice lines, then measure the silence", s_voice),
    ("gore", "Blank gore materials", s_gore),
    ("undergarments", "Build the white undergarments", s_undergarments),
    ("blankart", "Replace failing perk animations", s_blank_art),
    ("survey", "FO4Edit: fresh survey + export (with the patch)", s_survey_after),
    ("verify", "Check every change independently", s_verify),
    ("reports", "Remaining list + confidence report", s_reports),
    ("prelaunch", "Pre-launch check (check only)", s_prelaunch),
]


def run_steps(ctx, start=None, only=None):
    ids = [s[0] for s in STEPS]
    for key in (start, only):
        if key and key not in ids:
            raise SystemExit(f"no step called {key!r}; steps: {', '.join(ids)}")
    todo = [s for s in STEPS if (only is None or s[0] == only)]
    if start:
        todo = todo[ids.index(start):]
    results = []
    for sid, title, fn in todo:
        ctx.log(f"[....] {title}")
        try:
            msg = fn(ctx)
            results.append((sid, "OK", msg))
            ctx.log(f"[ OK ] {title}: {msg}")
        except Skip as e:
            results.append((sid, "SKIPPED", str(e)))
            ctx.log(f"[SKIP] {title}: {e}")
        except Stop as e:
            results.append((sid, "STOPPED", str(e)))
            ctx.log(f"[STOP] {title}: {e}")
            ctx.log(f"\nThe build stopped at '{sid}'. Fix that, then resume with: --from {sid}")
            return results, False
    return results, True


def main(argv=None, ctx=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--from", dest="start")
    ap.add_argument("--only")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--yes", action="store_true", help="don't wait for FO4Edit steps (they stop the build)")
    a = ap.parse_args(argv)
    if a.list:
        for i, (sid, title, _) in enumerate(STEPS, 1):
            print(f"{i:2}. {sid:<14} {title}")
        return 0
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    logfile = PROJECT / "environment" / f"build-{time.strftime('%Y%m%d-%H%M%S')}.log"
    logfile.parent.mkdir(parents=True, exist_ok=True)

    def log(line):
        print(line)
        with open(logfile, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    ctx = ctx or Context(cfg, interactive=not a.yes, log=log)
    results, ok = run_steps(ctx, a.start, a.only)
    ctx.log("\nSummary:")
    for sid, status, msg in results:
        ctx.log(f"  {status:<8} {sid}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
