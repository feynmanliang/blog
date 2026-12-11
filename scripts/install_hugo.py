#!/usr/bin/env python3
"""Install the pinned official Hugo release into .tools/bin (no system changes)."""

from pathlib import Path
import hashlib
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    version = (ROOT / ".hugo-version").read_text().strip()
    system = platform.system()
    architecture = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(
        platform.machine()
    )
    if system == "Darwin":
        archive_name = f"hugo_{version}_darwin-universal.pkg"
    elif system == "Linux" and architecture:
        archive_name = f"hugo_{version}_linux-{architecture}.tar.gz"
    else:
        raise SystemExit("Use an official Hugo installation on this platform.")

    checksums = {
        name: digest
        for digest, name in (
            line.split() for line in (ROOT / "tools/hugo-checksums.txt").read_text().splitlines()
        )
    }
    expected = checksums[archive_name]
    destination = ROOT / ".tools/bin/hugo"

    with tempfile.TemporaryDirectory(prefix="blog-hugo-") as temporary:
        temporary = Path(temporary)
        archive = temporary / archive_name
        subprocess.run(
            [
                "curl", "--fail", "--location", "--silent", "--show-error",
                "--retry", "3", "--output", str(archive),
                f"https://github.com/gohugoio/hugo/releases/download/v{version}/{archive_name}",
            ],
            check=True,
        )
        if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            raise SystemExit("Hugo archive checksum mismatch; nothing was installed.")
        if system == "Darwin":
            expanded = temporary / "expanded"
            subprocess.run(["pkgutil", "--expand-full", str(archive), str(expanded)], check=True)
            source = expanded / "Payload/hugo"
        else:
            source = temporary / "hugo"
            with tarfile.open(archive) as package:
                executable = package.getmember("hugo")
                if not executable.isfile():
                    raise SystemExit("Expected a regular Hugo executable in the release archive.")
                source.write_bytes(package.extractfile(executable).read())
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        os.chmod(destination, 0o755)

    subprocess.run([str(destination), "version"], check=True)
    print(f"Installed {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
