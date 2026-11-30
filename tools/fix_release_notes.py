# One-off: replace the text of every GitHub release that lists commit messages with that version's
# patch notes (patch-notes/<version>.md). Needs the GitHub CLI (gh) logged in as the repo owner.
# Run from the repo folder:  python3 tools/fix_release_notes.py
import json, os, subprocess

REPO = "verifiedsupreme/TapCatForever"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

releases = json.loads(subprocess.run(["gh", "api", "--paginate", "repos/%s/releases" % REPO],
                                     capture_output=True, text=True, check=True).stdout)
done = 0
for r in releases:
    body = r.get("body") or ""
    if "Co-Authored-By" not in body and "Claude-Session" not in body:
        continue
    ver = r["tag_name"].lstrip("v")
    path = os.path.join(ROOT, "patch-notes", ver + ".md")
    if os.path.exists(path):
        new = open(path, encoding="utf-8").read()
    else:
        new = "\n".join(l for l in body.split("\n") if "Co-Authored-By" not in l and "Claude-Session" not in l)
    subprocess.run(["gh", "api", "-X", "PATCH", "repos/%s/releases/%d" % (REPO, r["id"]), "-f", "body=" + new],
                   capture_output=True, check=True)
    done += 1
    print("fixed", r["tag_name"])
print("done:", done, "releases")
