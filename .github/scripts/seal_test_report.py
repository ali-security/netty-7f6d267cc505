#!/usr/bin/env python3
# Summarize the surefire/failsafe XML reports of the build: total tests run, passed,
# failed, errored and skipped, then every skipped test grouped by its skip reason
# (one line per reason), so the end of the job log states the full test outcome.
import glob
import os
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict

root = sys.argv[1] if len(sys.argv) > 1 else "."
patterns = ["**/target/surefire-reports/TEST-*.xml", "**/target/failsafe-reports/TEST-*.xml"]
files = []
for p in patterns:
    files.extend(glob.glob(os.path.join(root, p), recursive=True))

total = failures = errors = skipped = 0
per_module = OrderedDict()
reasons = OrderedDict()
for f in sorted(files):
    module = os.path.relpath(f, root).split(os.sep)[0]
    try:
        tree = ET.parse(f)
    except ET.ParseError as e:
        print("WARN: cannot parse %s: %s" % (f, e))
        continue
    for case in tree.getroot().iter("testcase"):
        total += 1
        m = per_module.setdefault(module, [0, 0, 0])
        m[0] += 1
        if case.find("failure") is not None:
            failures += 1
            m[1] += 1
        elif case.find("error") is not None:
            errors += 1
            m[1] += 1
        else:
            sk = case.find("skipped")
            if sk is not None:
                skipped += 1
                m[2] += 1
                reason = (sk.get("message") or (sk.text or "")).strip().splitlines()
                reason = reason[0][:160] if reason else "no reason given by the test (assumption/disabled without message)"
                name = "%s#%s" % (case.get("classname", "?").split(".")[-1], case.get("name", "?"))
                reasons.setdefault(reason, []).append(name)

print("=" * 72)
print("SEAL TEST REPORT (%d report files)" % len(files))
for module, (t, bad, sk) in per_module.items():
    print("  %-40s tests=%d passed=%d failed=%d skipped=%d" % (module, t, t - bad - sk, bad, sk))
print("Skipped tests by reason:")
for reason, names in reasons.items():
    print("  SKIPPED %d [%s]: %s" % (len(names), reason, ", ".join(sorted(set(names)))))
print(
    "TOTAL: tests run=%d, passed=%d, failures=%d, errors=%d, skipped=%d"
    % (total, total - failures - errors - skipped, failures, errors, skipped)
)
print("=" * 72)
