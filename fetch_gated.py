"""Install verified, gated Hugging Face files selected from the bundled manifest."""
import hashlib
import json
import sys
from getpass import getpass
from pathlib import Path


def verify(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected checksum for {path}. Move it aside and rerun setup.")


def install(entries, models, staging):
    token = None
    for entry in entries:
        destination = models / entry["path"]
        if destination.is_file():
            verify(destination, entry["sha256"])
            continue
        repo, tail = entry["url"].removeprefix("https://huggingface.co/").split("/resolve/")
        revision, filename = tail.split("/", 1)
        group = entry["group"]
        folder = staging / ("klein-9b" if group == "klein9b" else group)
        candidate = folder / filename
        if not candidate.is_file():
            from huggingface_hub import get_token, hf_hub_download

            token = token or get_token()
            if not token and sys.stdin.isatty():
                token = getpass("Hugging Face read token (hidden): ").strip()
            if not token:
                sys.exit(f"Sign in to Hugging Face with access to {repo}, or place the verified file at {destination}.")
            print(f"Downloading {filename} from {repo}", flush=True)
            hf_hub_download(repo, filename, revision=revision, local_dir=folder, token=token)
        verify(candidate, entry["sha256"])
        destination.parent.mkdir(parents=True, exist_ok=True)
        candidate.replace(destination)


if __name__ == "__main__":
    models, staging, *groups = sys.argv[1:]
    files = json.loads(Path(__file__).with_name("models.json").read_text())
    install((f for f in files if f.get("gated") and f["group"] in groups), Path(models), Path(staging))
