"""Install ImageMagic's per-user NVIDIA inference runtime."""
import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "imagemagic"
COMFY = DATA / "ComfyUI"
PYTHON = DATA / "venv/bin/python"
COMMIT = "a277b5bf213e8a44fa34817b7770b54f86ef4cea"
TORCH = "2.9.1"
VISION = "0.24.1"
INDEX = "https://download.pytorch.org/whl/cu128"
STAMP = DATA / "runtime-version"
VERSION = f"{COMMIT} torch-{TORCH} torchvision-{VISION} cu128"
MODELS = json.loads((APP / "models.json").read_text())


def ready():
    return (PYTHON.is_file() and (COMFY / "main.py").is_file() and STAMP.is_file()
            and STAMP.read_text() == VERSION and all((COMFY / "models" / f["path"]).is_file()
            for f in MODELS if f["group"] == "default"))


def run(*args):
    subprocess.run(args, check=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch_model(entry):
    dest = COMFY / "models" / entry["path"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if digest(dest) != entry["sha256"]:
            sys.exit(f"Unexpected checksum for {dest}. Move it aside and retry.")
        return
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"Downloading {dest.name}", flush=True)
    if not part.is_file() or digest(part) != entry["sha256"]:
        if entry.get("gated"):
            # The hub client handles authentication and resumable downloads.
            repo, _, tail = entry["url"].removeprefix("https://huggingface.co/").partition("/resolve/")
            revision, _, filename = tail.partition("/")
            run(PYTHON, "-c",
                "from huggingface_hub import hf_hub_download; import shutil,sys; "
                "repo, rev, name, dest = sys.argv[1:]; "
                "shutil.copyfile(hf_hub_download(repo, name, revision=rev, token=True), dest)",
                repo, revision, filename, part)
        else:
            run("curl", "--fail", "--location", "--retry", "3", "--silent", "--show-error",
                "--continue-at", "-", "--output", part, entry["url"])
    if digest(part) != entry["sha256"]:
        sys.exit(f"Checksum mismatch for {part}. Move it aside before retrying.")
    part.replace(dest)


def setup(groups):
    if not (COMFY / ".git").is_dir():
        run("git", "clone", "--depth", "1", "--branch", "v0.46.0",
            "https://github.com/Comfy-Org/ComfyUI.git", COMFY)
    head = subprocess.check_output(["git", "-C", COMFY, "rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        sys.exit(f"Expected ComfyUI {COMMIT} in {COMFY}, found {head}.")
    if not PYTHON.exists() or not STAMP.exists() or STAMP.read_text() != VERSION:
        run(sys.executable, "-m", "venv", PYTHON.parents[1])
        pip = (PYTHON, "-m", "pip", "--disable-pip-version-check", "install")
        run(*pip, "--index-url", INDEX, f"torch=={TORCH}", f"torchvision=={VISION}")
        run(*pip, "-r", COMFY / "requirements.txt", f"torch=={TORCH}", f"torchvision=={VISION}")
        run(PYTHON, "-c", "import torch; assert torch.cuda.is_available(), 'NVIDIA CUDA unavailable'")
        STAMP.write_text(VERSION)
    for entry in MODELS:
        if entry["group"] in groups:
            fetch_model(entry)
    print("ImageMagic setup complete.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all-models", action="store_true", help="also install Compact and Base")
    parser.add_argument("--klein9b", action="store_true", help="also install the gated Klein 9B model")
    parser.add_argument("--z-image-turbo", action="store_true")
    parser.add_argument("--wan-video", action="store_true", help="install Wan 2.2 5B for video generation")
    options = parser.parse_args()
    groups = {"default"}
    if options.all_models:
        groups.add("all")
    if options.klein9b:
        groups.add("klein9b")
    if options.z_image_turbo:
        groups.add("z-image-turbo")
    if options.wan_video:
        groups.add("wan-video")
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / "setup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        setup(groups)
