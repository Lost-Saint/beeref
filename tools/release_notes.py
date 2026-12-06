#!/usr/bin/env python3

# Print the CHANGELOG.md section for the given version tag, as GitHub
# release notes. Fails if the tag doesn't match the app version or the
# changelog has no section for it. Run from the git root directory:
#   python3 tools/release_notes.py v0.3.4

import re
import sys
from pathlib import Path

tag = sys.argv[1]
version = re.search(
    r'^VERSION = "(.+)"$', Path("beeref/constants.py").read_text(), re.MULTILINE
)
if version is None or f"v{version[1]}" != tag:
    sys.exit(f"Tag {tag} doesn't match VERSION in beeref/constants.py")

changelog = Path("CHANGELOG.md").read_text()
for section in re.split(r"^# ", changelog, flags=re.MULTILINE)[1:]:
    heading, _, body = section.partition("\n")
    if heading.split()[0] == version[1]:
        # Unwrap continuation lines: GitHub keeps line breaks in release notes
        print(re.sub(r"\n +", " ", body).strip())
        break
else:
    sys.exit(f"No section for {version[1]} in CHANGELOG.md")
