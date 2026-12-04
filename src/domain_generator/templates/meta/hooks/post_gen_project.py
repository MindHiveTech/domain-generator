"""Drop the personal overlay when it was not requested."""

import shutil
from pathlib import Path

if "{{ cookiecutter.include_personal }}" != "yes":
    for name in ("self", "programs"):
        shutil.rmtree(Path(name), ignore_errors=True)
