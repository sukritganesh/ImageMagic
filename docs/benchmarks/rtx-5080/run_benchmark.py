"""Run ImageMagic's fixed prompt suite on a local Linux installation and NVIDIA GPU 0."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image


HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "benchmark.json").read_text())
SCENES = {scene["id"]: scene for scene in SPEC["scenes"]}


class Sampler:
    """Read one continuously sampled NVIDIA driver counter, in MiB."""
    def __init__(self, query, decode):
        self.query = query
        self.decode = decode
        self.samples = []

    def __enter__(self):
        self.process = subprocess.Popen(
            ["stdbuf", "-oL", "nvidia-smi", "-i", "0", self.query,
             "--format=csv,noheader,nounits", "-lms", "50"],
            stdout=subprocess.PIPE, text=True,
        )
        self.thread = threading.Thread(target=self.collect, daemon=True)
        self.thread.start()
        return self

    def collect(self):
        for line in self.process.stdout:
            value = self.decode(line.strip())
            if value is not None:
                self.samples.append((time.monotonic(), value))

    def latest(self):
        if not self.samples or time.monotonic() - self.samples[-1][0] > 1:
            raise RuntimeError("No current NVIDIA memory reading for " + self.query)
        return self.samples[-1][1]

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(timeout=5)
        self.thread.join(timeout=2)
        self.process.stdout.close()


def api(origin, route, body=None):
    payload = json.dumps(body).encode() if body is not None else None
    request = Request(origin + route, data=payload,
                      headers={"Origin": origin, "Content-Type": "application/json"})
    with urlopen(request, timeout=40) as response:
        if response.headers.get_content_type() == "application/json":
            return json.load(response)
        return response.read()


def wait_idle(origin):
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        queue = api(origin, "/queue")
        if not (queue["queue_pending"] or queue["queue_running"]):
            return
        time.sleep(2)
    raise TimeoutError("ImageMagic is still busy")


def unload(origin, app_sampler):
    wait_idle(origin)
    api(origin, "/free", {"unload_models": True, "free_memory": True})
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and app_sampler.latest() > 1750:
        time.sleep(0.2)
    time.sleep(1)
    if app_sampler.latest() > 1750:
        raise RuntimeError("Idle service VRAM did not return to this benchmark's baseline")


def render(origin, session, model_id, scene_id, samplers, output):
    scene = SCENES[scene_id]
    model = SPEC["models"][model_id]
    wait_idle(origin)
    baseline = {name: sampler.latest() for name, sampler in samplers.items()}
    start = time.monotonic()
    payload = {"session": session["id"], "model": model_id,
               "prompt": scene["prompt"], "seed": scene["seed"]}
    job = api(origin, "/studio/api/generate", payload)["prompt_id"]
    print(f"{model_id} / {scene_id} queued as {job}", flush=True)
    while time.monotonic() - start < 1200:
        record = api(origin, "/history/" + job).get(job)
        if record:
            break
        time.sleep(0.08)
    else:
        raise TimeoutError(job)
    finish = time.monotonic()
    if record["status"]["status_str"] != "success":
        raise RuntimeError(f"Generation failed. See ImageMagic job {job}")
    graph = record["prompt"][2]
    sampler = graph["10"]["inputs"] if model_id == "z-image-turbo" else graph["8"]["inputs"]
    seed = sampler["seed"] if model_id == "z-image-turbo" else graph["6"]["inputs"]["noise_seed"]
    if (sampler["steps"], seed, graph["1"]["inputs"]["unet_name"], graph["4"]["inputs"]["text"]) != (
            model["steps"], scene["seed"], model["checkpoint"], scene["prompt"]):
        raise ValueError("Installed workflow differs from benchmark specification")
    times = {k: v["timestamp"] for k, v in record["status"]["messages"] if "timestamp" in v}
    relative = Path("images", scene_id, model_id + ".png")
    source = Path(session["folder"]) / record["outputs"]["12"]["images"][0]["filename"]
    with Image.open(source) as image:
        image.load()
        meta = json.loads(image.info["imagemagic"])
        if (image.size != tuple(SPEC["size"]) or meta["model_id"] != model_id or
                meta["seed"] != seed or meta["prompt"] != scene["prompt"]):
            raise ValueError("PNG metadata differs from benchmark specification")
    row = {"model": model_id, "scene": scene_id, "seed": seed, "steps": model["steps"],
           "job": job, "image": relative.as_posix(), "session": session["id"],
           "wall_s": round(finish-start, 3),
           "execution_s": (times["execution_success"]-times["execution_start"])/1000}
    for name, meter in samplers.items():
        meter.latest()
        values = [value for t, value in meter.samples if start <= t <= finish]
        if not values:
            raise RuntimeError("Missing memory samples for " + job)
        row[name+"_baseline_mib"] = baseline[name]
        row[name+"_peak_mib"] = max(baseline[name], max(values))
        row[name+"_samples"] = len(values)
    dest = output / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    row["sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show prompts without starting a run")
    parser.add_argument("--block", type=int, choices=(1, 2), help="run only one of the two blocks")
    parser.add_argument("--model", choices=SPEC["models"], help="run a single model")
    parser.add_argument("--output", type=Path, help="new results directory")
    args = parser.parse_args()
    if args.list:
        for i, block in enumerate(SPEC["blocks"], 1):
            for key in block:
                scene = SCENES[key]
                print(f"Block {i} | {key} | seed {scene['seed']}\n{scene['prompt']}\n")
        return
    if args.output is None:
        parser.error("--output must name a new results directory")
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")/"imagemagic"
    app = data/"app" if (data/"app/launch_studio.py").is_file() else Path("/usr/lib/imagemagic")
    sys.path.insert(0, str(app))
    from launch_studio import running_studio
    studio = running_studio()
    if not studio:
        sys.exit("Open the installed ImageMagic app first")
    port, process = studio
    origin = f"http://127.0.0.1:{port}"
    models = [args.model] if args.model else list(SPEC["models"])
    missing = set(models)-set(api(origin, "/studio/api/models"))
    if missing:
        sys.exit(f"Missing installed models: {sorted(missing)}")
    args.output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(HERE/"benchmark.json", args.output/"benchmark.json")
    session = api(origin, "/studio/api/sessions", {"name": "ImageMagic benchmark " + time.strftime("%Y-%m-%d %H-%M-%S")})

    def app_memory(line):
        pid, _, memory = line.partition(",")
        if pid.strip() == str(process.pid) and memory.strip().isdigit():
            return int(memory.strip())
        return None

    with ExitStack() as stack:
        app_sampler = stack.enter_context(Sampler("--query-compute-apps=pid,used_gpu_memory", app_memory))
        card_sampler = stack.enter_context(Sampler("--query-gpu=memory.used", lambda s: int(s) if s.isdigit() else None))
        log = stack.enter_context((args.output/"runs.jsonl").open("x"))
        time.sleep(1)
        for block_number, block in enumerate(SPEC["blocks"], 1):
            if args.block and args.block != block_number:
                continue
            for model in models:
                unload(origin, app_sampler)
                for index, scene in enumerate(block):
                    row = render(origin, session, model, scene, {"app":app_sampler, "card":card_sampler}, args.output)
                    row.update(block=block_number, load_state="cold" if index==0 else "warm")
                    print(json.dumps(row), file=log, flush=True)
                    print(f"{scene} finished in {row['wall_s']:.2f} s", flush=True)


if __name__ == "__main__":
    main()
