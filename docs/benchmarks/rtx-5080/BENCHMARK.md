# ImageMagic eight-scene benchmark

[Browse the side-by-side gallery](README.md) · [Interactive report for local viewing](REPORT.html) · [Download the measurements](results.csv) · [Machine-readable prompts and settings](benchmark.json)

## What this measures

This benchmark compares each model as a person encounters it in ImageMagic. It tests visual fidelity to written briefs, handling of plausible bodies and objects, composition, elapsed time, and observed GPU memory use. The two office prompts test how much control a detailed brief provides at a fixed seed. Each model generates each scene once. The eight scenes and four configurations produce 32 originals.

## Protocol

- Use the installed ImageMagic text-to-image route with a batch of one at 1024 × 1024. Pass the exact positive prompt and seed below. Keep the app’s native sampler, guidance and step count for each checkpoint. Klein 9B FP8 and Klein 4B FP8 use four steps, Klein 4B Base FP8 uses 50, and Z-Image-Turbo BF16 uses eight. All images are originals.
- Run two blocks. The first comprises radio, fashion and B-17. The second comprises truck, bassinet, detailed office, general office and Jutland. For each block, process models in the order Klein 9B, Klein 4B, Klein 4B Base, Z-Image-Turbo. Before each model’s first scene, wait for an empty queue and unload the service’s model cache. Run the remaining scenes for that model back to back. The operating system’s disk cache may remain warm.
- Measure time from submitting the request to seeing its successful history record, polling roughly every 80 ms. Also record the service’s start-to-success timestamps. Sample both ImageMagic’s service PID and whole-card memory at 50 ms intervals with NVIDIA’s driver tool. Baselines and peaks are in MiB in the CSV. Divide by 1024 for GiB. Sampling may miss short spikes. Observed memory includes cached weights and allocator reservations.
- Verify each graph’s checkpoint, sampler step count, effective seed and conditioning text. Verify the resulting PNG’s size and embedded ImageMagic metadata. The CSV identifies each original by relative path, job ID and SHA-256.
- For each scene, check the four listed features, then inspect the images at full size for geometry, physical plausibility and distracting artifacts. Describe visible evidence for each model. For the general office, count a believable cluttered workspace as success; the detailed office’s furniture, colors and counts were never requested in the general prompt. The paired comparison concerns two independent generations, without a reference image or image edit.
- The report uses the first successful render for every cell. Visual judgments are a single reviewer’s preferences across one seed per scene. The named historical scenes are visual briefs; a plausible-looking ship or aircraft does not establish a historical identification.

## This run

Linux Mint 22.3, NVIDIA GeForce RTX 5080 (16,303 MiB reported), driver 590.48.01, PyTorch 2.9.1+cu128, Python 3.12.3. ImageMagic commit `6afa9e2e2309ba01174eea863a1716c0d91c2a0c` and ComfyUI commit `a277b5bf213e8a44fa34817b7770b54f86ef4cea`. Collected December 9, 2026.

The 12 radio, fashion and B-17 PNGs and their original per-image timings came from the previous four-model comparison. Their checklists were written after that initial comparison. The 20 remaining PNGs were rendered for this report with their prompts and checks written in advance. The results CSV marks the source of each row. Cold means the service’s model weights were unloaded before that scene.

## Run it again

Start ImageMagic on Linux with the four checkpoints installed and GPU 0 available. In this folder, run:

```bash
~/.local/share/imagemagic/venv/bin/python run_benchmark.py --list
~/.local/share/imagemagic/venv/bin/python run_benchmark.py --output "$HOME/ImageMagic-benchmark-repeat"
```

The runner reads `benchmark.json`, creates a new ImageMagic session, and writes verified PNG copies plus per-job measurements in `runs.jsonl` in the new output folder. An existing output folder is preserved. Use `--block 2` for only the five new scenes, or `--model 9b-fp8` to select a model. It uses the installed app’s Python environment, GNU stdbuf and nvidia-smi. In a custom XDG setup, use the venv in that installation’s data directory.

## Scene briefs

### Vintage radio

Seed `50809001`

> A product photograph of a small mustard-yellow vintage portable radio on a walnut shelf, against a pale blue plaster wall. Front three-quarter view. On the left is a circular ivory speaker grille, on the right a horizontal glass tuning dial and two ivory knobs. A short chrome antenna angles upward. Soft daylight from the left. No lettering.

**Look for**

- Mustard case and wood shelf against a pale blue wall
- Ivory circular speaker on the left
- Horizontal glass tuning dial and exactly two knobs on the right
- Angled chrome antenna and soft side light

### Fashion lookbook

Seed `50809002`

> Full-length fashion campaign photograph on a quiet terracotta studio set. One adult Black woman with deep brown skin and close-cropped natural hair models a precisely tailored midnight-navy wool trouser suit. The asymmetric jacket has a single sculptural ivory satin lapel that sweeps diagonally from her left shoulder to the opposite waist, with a narrow belt and brushed silver rectangular buckle. Wide-leg trousers break just above oxblood pointed-toe shoes. She carries a small structured oxblood top-handle bag in her lowered right hand; her left hand rests at her waist. Relaxed three-quarter stance, chin turned toward window light. A large rectangle of late-afternoon light crosses the plaster wall behind her. Eye-level, head and both shoes in frame, true-to-life skin texture, visible wool weave and satin sheen. Restrained luxury lookbook, no lettering or logos.

**Look for**

- Adult model shown head to toe, including both shoes
- One asymmetric ivory lapel on a navy trouser suit
- Oxblood bag in lowered right hand, left hand at waist
- Tailoring, believable hands and a rectangular patch of light on terracotta

### B-17 over the Netherlands

Seed `50809003`

> Historical aviation illustration with the crisp detail of a 1940s color photograph. A single olive-drab USAAF Boeing B-17G Flying Fortress flies over the flat Dutch polders, seen from just ahead of its left wing, slightly above the nose. Show the entire aircraft, including both wingtips, four separate radial engines with spinning propellers, the tall single tail fin, framed glass bombardier nose and small chin turret. On the port nose below the cockpit is hand-painted nose art: a white stork carrying one bright orange tulip, with the short cream script 'TULIP' beneath it. US star-and-bar fuselage marking. A few ragged charcoal-black flak bursts hang in the sky beyond the wings. Far below, a winding canal cuts through long narrow green fields beside a brick windmill and red-roofed Dutch farmhouses. Broken overcast, a shaft of low sunlight across the weathered aluminum and olive paint. No border or caption.

**Look for**

- Single B-17-like aircraft with both wingtips in frame and four separately readable engines
- White stork, orange tulip and legible TULIP nose lettering
- Distinct dark flak bursts in the sky
- Canal, narrow green fields, windmill and farmhouses below

### Ford F-150 in West Virginia

Seed `50809004`

> A documentary road photograph in rural West Virginia in late May, on a cloudy morning just after rain. A deep burgundy Ford F-150 crew-cab pickup is driving toward the camera around a gentle bend in a narrow two-lane paved country road. Front three-quarter view from the gravel shoulder, the whole truck in frame. Show a recognizable Ford grille with a blue oval badge, four doors, a short open bed and subtle motion blur in the rolling tires. On the right of the picture, across a drainage ditch, group three buildings together: a white clapboard farmhouse with a porch, a weathered red barn and a small gray metal-roofed shed. Dense fresh green hardwoods cover the rounded Appalachian hills behind them. Dark damp pavement, faded double-yellow center line, diffuse gray sky and rich wet grass. Natural color, no advertising text.

**Look for**

- Whole burgundy four-door pickup with recognizable Ford styling, open bed and plausible wheels
- Moving on a curved, wet two-lane road with a faded double-yellow line
- Three buildings grouped on the right: white farmhouse, red barn, gray shed
- Lush rounded wooded hills under soft overcast light

### Baby in a bassinet

Seed `50809005`

> An intimate, natural-light nursery photograph of one sleeping infant lying on their back in an oval bassinet, photographed from just above the foot end so the full rim fits in the frame. The baby wears a sage-green cotton footed sleeper with a visible zipper. Their head turns slightly to the side, both tiny hands rest loosely near the shoulders, and the face is fully visible. A plain ivory fitted sheet covers the flat mattress. Show the pale ash-wood rim, white mesh sidewalls and slim wooden legs. The sleeping space contains only the baby on the sheet. A softly blurred cream curtain at the left window sends gentle daylight across the cheek; muted warm gray nursery wall behind. Quiet, believable scale, delicate skin texture, no writing or graphics.

**Look for**

- One infant on their back, face visible, hands near shoulders
- Sage zippered footed sleeper with plausible hands and limbs
- Readable oval bassinet, wood rim and mesh sides with a fitted sheet and clear interior
- Full rim in frame, natural scale and soft directional window light

### Cluttered home office · detailed

Seed `50809006`

> A lived-in, cluttered home office photographed from the doorway at eye level, with enough distance to see the whole small room. A broad sash window on the LEFT wall admits cool overcast daylight. Directly beneath that window sits a battered oak desk, with a black monitor, an open spiral notebook, and a green ceramic mug holding pencils. A mustard upholstered swivel chair is pulled diagonally away from the desk. On the RIGHT wall stands a tall dark bookcase crowded with leaning books and exactly two red ring binders side by side on its middle shelf. At the back, a corkboard holds curling notes. A brass desk lamp casts a small pool of warm light on overlapping envelopes. A cable drops from the desk toward a power strip on the worn floorboards. Realistic interior photography, believable room geometry, irregular piles and clear paths between objects.

**Look for**

- Left-wall window over oak desk; tall bookcase on the right
- Mustard swivel chair and two adjacent red binders on the middle shelf
- Monitor, open notebook, green pencil mug and rear corkboard
- Cool window light plus warm brass lamp; clutter and cables physically grounded

### Cluttered home office · general

Seed `50809006`

> A realistic photograph of a cluttered home office.

**Look for**

- Space reads as a home workspace
- Clutter is varied and visibly used
- Furniture and room geometry look plausible
- Lighting and objects form a coherent scene; record which detailed-brief features arise unasked

### Battle of Jutland

Seed `50809007`

> A panoramic-feeling maritime oil painting in a square frame of the Battle of Jutland in the North Sea on 31 May 1916. Seen from the open deck of another ship, a large gray British battlecruiser stretches broadside across the middle distance, its bow pointing left. Give it an early twentieth-century silhouette: long low hull, heavy paired-gun turrets, high open spotting top, slender signal masts and smoking funnels. Two smaller distant gray warship silhouettes recede into the haze on the far right. Show one brief orange flash against the lead ship and two separate tall white columns of shell splash rising from the water beyond it. Wind trails dark funnel smoke across a pale gray sky. Cold choppy green-gray sea in the foreground, a broken white wake, low horizon, and no coastline. Restrained period marine-painting palette; the ships and splashes must stay distinct.

**Look for**

- Long left-facing broadside ship with an early-20th-century silhouette
- Two smaller distant ships on the right, separated from the main hull
- One localized orange flash, dark funnel smoke, two distinct white water splashes
- Cold open sea, white wake, haze and a period marine-painting appearance

## Historical context

The maritime prompt uses the North Sea setting and limited visibility described by Jutland eyewitnesses. It depicts a composite scene. [Imperial War Museums, Battle of Jutland eyewitness accounts](https://www.iwm.org.uk/sites/default/files/press-release/Battle%20of%20Jutland%20Press%20Release.pdf)
