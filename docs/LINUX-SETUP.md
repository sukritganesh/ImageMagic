# Install ImageMagic on Linux

The Linux desktop runs on x86-64 with an NVIDIA GPU. Use Linux Mint 22 or Ubuntu 24.04 with a working NVIDIA driver for CUDA 12.8, the distribution’s Python 3.12, GTK 3 and WebKitGTK 4.1. The default model is FLUX.2 Klein 4B FP8. The Windows and Linux apps use the same ComfyUI revision, model files, generation and editing workflows, and gallery format.

## Install

Download the **.deb** or **ImageMagic-Linux-1.4.0.tar.gz** from the [release assets](https://github.com/sukritganesh/ImageMagic/releases/tag/v1.4.0). Compare its SHA-256 digest with the entry in **SHA256SUMS.txt**. For the Debian package, run these commands from the download folder.

```bash
sha256sum imagemagic-studio_1.4.0_amd64.deb
sudo apt install ./imagemagic-studio_1.4.0_amd64.deb
```

For a per-user install, use the tarball. Install the system dependencies once if your desktop is missing any.

```bash
sudo apt install python3-venv python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 git curl zenity gstreamer1.0-libav gstreamer1.0-plugins-good
tar -xzf ImageMagic-Linux-1.4.0.tar.gz
./ImageMagic-Linux-1.4.0/install.py
```

Open **ImageMagic** from the applications menu. Choose **Download and start**. Allow 35 GB of free space for the CUDA Python environment, download cache and weights, plus room for your gallery. The default files are public. Downloads are checked against the same model digests as Windows. If setup stops, choose **Retry**. A checksum error names the file to move aside before retrying.

When **Sessions** appears, name a session and choose **Create session**. Leave **Klein 4B · FP8** selected, enter a prompt, and choose **Generate image** (Ctrl+Enter). Click a thumbnail to zoom or its caption to edit. **F11** switches fullscreen. **Esc** closes a dialog first. Closing the studio lets queued jobs finish.

On Linux Mint 22.3 with an RTX 5080 (16 GB), driver 590.48.01, and PyTorch 2.9.1+cu128, the installed app generated three 1024 × 1024 originals and an instruction edit. In this session, ComfyUI recorded 2.0–4.1 seconds per job after setup. Queue time and hardware affect the times shown in the gallery.

![Original blue kettle and its red instruction edit in the Linux desktop](https://raw.githubusercontent.com/sukritganesh/ImageMagic/v1.4.0/docs/linux-comparison.webp)

## Source and optional models

From the repository root, run `./linux/desktop.py` to open the same desktop from source. To install the runtime from a terminal, run `/usr/bin/python3 linux/setup_runtime.py`. Use the same setup script with `--all-models` to add Compact and Base, `--z-image-turbo` for Z-Image-Turbo, or `--klein9b` for Klein 9B. The installed scripts live in `/usr/lib/imagemagic/linux/` for the Debian package, or `~/.local/share/imagemagic/app/linux/` for a per-user install.

For local video, open a session and choose **Video**. Wan 2.2 · 5B generates silent 1–5 second clips at 24 fps (18.1 GB download). LTX-2.5 Distilled generates 1–10 second clips with audio at 16 fps (39.7 GB download). Both save 832 × 480 MP4s. Choose the model, download it if prompted, pick the playback length, and select **Generate video**.

For LTX, request access to [Lightricks/LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) and sign in locally with `hf auth login`. For a command-line installation, run `python3 linux/setup_runtime.py --ltx-video` or `--wan-video` from the app folder.

Klein 9B requires [model access](https://huggingface.co/black-forest-labs/FLUX.2-klein-9b-fp8) and a Hugging Face login. After default setup, use the runtime's `venv/bin/hf auth login` under the data directory below. A manually downloaded checkpoint in `ComfyUI/models/diffusion_models/` is also supported. Reopen the session after installing a model.

## Data, upgrade and uninstall

The runtime, models, and gallery live under `${XDG_DATA_HOME:-$HOME/.local/share}/imagemagic/`. All Linux launchers for the same user and data directory share one service. It listens on loopback, starting at port 8188 and picking another port when needed. Startup diagnostics are in `studio.log`; desktop setup writes `setup.log`.

To back up, let jobs finish and stop the service. Run `~/.local/share/imagemagic/venv/bin/python /usr/lib/imagemagic/launch_studio.py --stop` for the Debian package, substituting the per-user app path or your custom data location as needed. Copy the entire `ComfyUI/output/ImageMagic/` directory (including the SQLite catalog) and any custom session directories. Keep filenames, PNG metadata, folder locations, and session markers.

To upgrade, close the window and reinstall the package or rerun the new tarball's installer. The per-user installer can be run twice. For the Debian build, `sudo apt remove imagemagic-studio` removes the application. For the per-user build, remove `~/.local/bin/imagemagic`, the `imagemagic/app/` directory, `applications/io.github.sukritganesh.ImageMagic.desktop`, and `icons/hicolor/scalable/apps/imagemagic.svg` under your data directory. Keep the runtime and gallery for a later installation.
