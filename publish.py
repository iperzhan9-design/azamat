# -*- coding: utf-8 -*-
"""Собирает обновление из папки azamat: azamat_update.zip и version.json. Перед запуском увеличьте VERSION в azamat.py."""
import hashlib
import json
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "azamat")
ARCHIVE = os.path.join(HERE, "azamat_update.zip")

with open(os.path.join(SOURCE, "azamat.py"), encoding="utf-8") as f:
    version = int(re.search(r'^VERSION = "(\d+)"', f.read(), re.M).group(1))
with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(os.listdir(SOURCE)):
        if name.endswith((".py", ".bat", ".txt")):
            z.write(os.path.join(SOURCE, name), "azamat/" + name)
with open(ARCHIVE, "rb") as f:
    digest = hashlib.sha256(f.read()).hexdigest()
with open(os.path.join(HERE, "version.json"), "w", encoding="utf-8") as f:
    json.dump({"version": version, "sha256": digest}, f)
print("Версия", version, digest)
