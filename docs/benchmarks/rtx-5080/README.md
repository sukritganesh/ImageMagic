# ImageMagic model benchmark on an RTX 5080

Each row compares the same prompt and seed across four models at 1024 × 1024. Select a preview to open its original PNG. The two office scenes share a seed so you can compare the effect of prompt detail.

[Prompts, evaluation criteria, and rerun instructions](BENCHMARK.md) · [Raw measurements](results.csv) · [Office prompts side by side](office-pair.webp)

For interactive zoom and the office comparison by model, open [REPORT.html](REPORT.html) in a browser from a local checkout.

## Timing and VRAM

Each warm time is the median across six scenes. The radio and truck started with the model weights unloaded. The last two columns show the highest memory sampled across all eight scenes, for the ImageMagic service and the whole GPU respectively.

| Model | Steps | Cold radio / truck | Median warm | App peak | Card peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| Klein 9B FP8 | 4 | 4.92 / 4.83 s | 4.08 s | 14.67 GiB | 15.43 GiB |
| Klein 4B FP8 | 4 | 3.01 / 3.15 s | 2.11 s | 14.52 GiB | 15.38 GiB |
| Klein 4B Base FP8 | 50 | 32.86 / 33.08 s | 31.70 s | 14.52 GiB | 15.38 GiB |
| Z-Image-Turbo BF16 | 8 | 8.03 / 8.05 s | 7.11 s | 14.58 GiB | 15.41 GiB |

The radio, fashion, and B-17 results come from the earlier comparison. The five other scenes extend it. Each model produced one image per scene.

## Vintage radio

The count and shape of the controls separate these models more clearly than the yellow case or blue wall. I would use 9B for this product brief.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Vintage radio, Klein 9B FP8](previews/radio/9b-fp8.webp)](images/radio/9b-fp8.png) | [![Vintage radio, Klein 4B FP8](previews/radio/fp8.webp)](images/radio/fp8.png) | [![Vintage radio, Klein 4B Base FP8](previews/radio/base.webp)](images/radio/base.png) | [![Vintage radio, Z-Image-Turbo BF16](previews/radio/z-image-turbo.webp)](images/radio/z-image-turbo.png) |
| 4.92 s | 3.01 s | 32.86 s | 8.03 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809001`

> A product photograph of a small mustard-yellow vintage portable radio on a walnut shelf, against a pale blue plaster wall. Front three-quarter view. On the left is a circular ivory speaker grille, on the right a horizontal glass tuning dial and two ivory knobs. A short chrome antenna angles upward. Soft daylight from the left. No lettering.

- **Klein 9B FP8** — Two ivory knobs sit directly under the horizontal glass scale. The grille, mustard case and side shadow read well, though the camera is nearly straight on.
- **Klein 4B FP8** — The oblique angle shows the depth of the case and the illuminated edge of the shelf. There are three knobs under the dial.
- **Klein 4B Base FP8** — The two knobs and circular grille are present. A prominent extra bank of vents crowds the dial and pulls the design away from the simpler brief.
- **Z-Image-Turbo BF16** — The chrome trim, metal ribs and shallow focus make a convincing period object. The scale is circular and the grille dark, changing two specified design features.

</details>

## Fashion lookbook

Klein 4B would be my choice for this lookbook draft. The pose and asymmetric jacket carry the design at almost the same level of fidelity as 9B.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Fashion lookbook, Klein 9B FP8](previews/fashion/9b-fp8.webp)](images/fashion/9b-fp8.png) | [![Fashion lookbook, Klein 4B FP8](previews/fashion/fp8.webp)](images/fashion/fp8.png) | [![Fashion lookbook, Klein 4B Base FP8](previews/fashion/base.webp)](images/fashion/base.png) | [![Fashion lookbook, Z-Image-Turbo BF16](previews/fashion/z-image-turbo.webp)](images/fashion/z-image-turbo.png) |
| 4.19 s | 2.03 s | 31.66 s | 7.32 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809002`

> Full-length fashion campaign photograph on a quiet terracotta studio set. One adult Black woman with deep brown skin and close-cropped natural hair models a precisely tailored midnight-navy wool trouser suit. The asymmetric jacket has a single sculptural ivory satin lapel that sweeps diagonally from her left shoulder to the opposite waist, with a narrow belt and brushed silver rectangular buckle. Wide-leg trousers break just above oxblood pointed-toe shoes. She carries a small structured oxblood top-handle bag in her lowered right hand; her left hand rests at her waist. Relaxed three-quarter stance, chin turned toward window light. A large rectangle of late-afternoon light crosses the plaster wall behind her. Eye-level, head and both shoes in frame, true-to-life skin texture, visible wool weave and satin sheen. Restrained luxury lookbook, no lettering or logos.

- **Klein 9B FP8** — The single ivory diagonal, hand at the waist, structured bag and both shoes are clearly readable. The angular window shadow gives the navy fabric a strong silhouette.
- **Klein 4B FP8** — The lapel sweeps neatly toward the belt. The model holds the bag with the requested hand, and the window projects a distinct rectangle onto the terracotta set.
- **Klein 4B Base FP8** — A broad ivory panel stops high on the chest. The belt, bag and shoes coordinate well, but the panel reads more like a bib than the specified long lapel.
- **Z-Image-Turbo BF16** — The face and polished shoes photograph well. Two ivory lapels and a lowered left arm alter the design and pose, despite a convincing overall campaign image.

</details>

## B-17 over the Netherlands

9B gives the most readable combination of landscape, flak and nose art. I would use it for a concept illustration. The requested four-engine count is difficult to verify in any of these outputs.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![B-17 over the Netherlands, Klein 9B FP8](previews/b17/9b-fp8.webp)](images/b17/9b-fp8.png) | [![B-17 over the Netherlands, Klein 4B FP8](previews/b17/fp8.webp)](images/b17/fp8.png) | [![B-17 over the Netherlands, Klein 4B Base FP8](previews/b17/base.webp)](images/b17/base.png) | [![B-17 over the Netherlands, Z-Image-Turbo BF16](previews/b17/z-image-turbo.webp)](images/b17/z-image-turbo.png) |
| 3.99 s | 2.03 s | 31.97 s | 7.15 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809003`

> Historical aviation illustration with the crisp detail of a 1940s color photograph. A single olive-drab USAAF Boeing B-17G Flying Fortress flies over the flat Dutch polders, seen from just ahead of its left wing, slightly above the nose. Show the entire aircraft, including both wingtips, four separate radial engines with spinning propellers, the tall single tail fin, framed glass bombardier nose and small chin turret. On the port nose below the cockpit is hand-painted nose art: a white stork carrying one bright orange tulip, with the short cream script 'TULIP' beneath it. US star-and-bar fuselage marking. A few ragged charcoal-black flak bursts hang in the sky beyond the wings. Far below, a winding canal cuts through long narrow green fields beside a brick windmill and red-roofed Dutch farmhouses. Broken overcast, a shaft of low sunlight across the weathered aluminum and olive paint. No border or caption.

- **Klein 9B FP8** — Both wingtips fit, the flak stands out, and the canal and windmill establish the setting. The bird and TULIP are legible. Three engine fronts read distinctly, and the art includes two orange flowers.
- **Klein 4B FP8** — The flak and painted bird stand out clearly. The fuselage has repeated star insignia, and the requested engine count is ambiguous.
- **Klein 4B Base FP8** — The low viewpoint and muted olive palette are dramatic. The wingtips run off the frame and the dark, almost solid nose loses the requested glazing.
- **Z-Image-Turbo BF16** — The nose glazing and TULIP lettering draw the eye. Cropped wings, sharply frozen propellers and an almost clear sky weaken the requested in-flight flak scene.

</details>

## Ford F-150 in West Virginia

9B and Z-Image both find room for the entire three-building cluster. I prefer Z-Image’s wider country-road composition and 9B’s closer view when the grille and wood siding matter.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Ford F-150 in West Virginia, Klein 9B FP8](previews/truck/9b-fp8.webp)](images/truck/9b-fp8.png) | [![Ford F-150 in West Virginia, Klein 4B FP8](previews/truck/fp8.webp)](images/truck/fp8.png) | [![Ford F-150 in West Virginia, Klein 4B Base FP8](previews/truck/base.webp)](images/truck/base.png) | [![Ford F-150 in West Virginia, Z-Image-Turbo BF16](previews/truck/z-image-turbo.webp)](images/truck/z-image-turbo.png) |
| 4.83 s | 3.15 s | 33.08 s | 8.05 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809004`

> A documentary road photograph in rural West Virginia in late May, on a cloudy morning just after rain. A deep burgundy Ford F-150 crew-cab pickup is driving toward the camera around a gentle bend in a narrow two-lane paved country road. Front three-quarter view from the gravel shoulder, the whole truck in frame. Show a recognizable Ford grille with a blue oval badge, four doors, a short open bed and subtle motion blur in the rolling tires. On the right of the picture, across a drainage ditch, group three buildings together: a white clapboard farmhouse with a porch, a weathered red barn and a small gray metal-roofed shed. Dense fresh green hardwoods cover the rounded Appalachian hills behind them. Dark damp pavement, faded double-yellow center line, diffuse gray sky and rich wet grass. Natural color, no advertising text.

- **Klein 9B FP8** — A weathered gray shed is distinguishable in front of the red barn beside the porch house. The damp asphalt, roadside water and several shades of spring green make the setting specific. The truck sits over the center line.
- **Klein 4B FP8** — The glossy burgundy pickup and reflective pavement are convincing. The farmhouse and barn read clearly; the third gray shed is absent. The yellow road lines look freshly painted.
- **Klein 4B Base FP8** — The bend and layers of wooded hills are cleanly composed. The isolated house and small red outbuilding simplify the cluster, and the uniformly smooth asphalt feels less rain-soaked.
- **Z-Image-Turbo BF16** — The wider view includes the winding road, all three buildings, fence and a strip of gravel shoulder. The truck stays recognizable at the smaller scale, although the wheel motion is subtle.

</details>

## Baby in a bassinet

My pick is Klein 9B for the requested whole-bassinet composition. Klein 4B is a close, fast alternative for the child’s face and pose. The largest difference here is the body orientation.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Baby in a bassinet, Klein 9B FP8](previews/bassinet/9b-fp8.webp)](images/bassinet/9b-fp8.png) | [![Baby in a bassinet, Klein 4B FP8](previews/bassinet/fp8.webp)](images/bassinet/fp8.png) | [![Baby in a bassinet, Klein 4B Base FP8](previews/bassinet/base.webp)](images/bassinet/base.png) | [![Baby in a bassinet, Z-Image-Turbo BF16](previews/bassinet/z-image-turbo.webp)](images/bassinet/z-image-turbo.png) |
| 3.91 s | 2.11 s | 31.74 s | 7.25 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809005`

> An intimate, natural-light nursery photograph of one sleeping infant lying on their back in an oval bassinet, photographed from just above the foot end so the full rim fits in the frame. The baby wears a sage-green cotton footed sleeper with a visible zipper. Their head turns slightly to the side, both tiny hands rest loosely near the shoulders, and the face is fully visible. A plain ivory fitted sheet covers the flat mattress. Show the pale ash-wood rim, white mesh sidewalls and slim wooden legs. The sleeping space contains only the baby on the sheet. A softly blurred cream curtain at the left window sends gentle daylight across the cheek; muted warm gray nursery wall behind. Quiet, believable scale, delicate skin texture, no writing or graphics.

- **Klein 9B FP8** — Both bent arms, the covered feet and the central zipper are readable. The head turns slightly while the torso stays on its back. The oval rim and directional light frame the subject well.
- **Klein 4B FP8** — The cheek, ear and small fists read naturally in soft light. The sage sleeper has covered feet. The tighter framing cuts the side of the rim.
- **Klein 4B Base FP8** — The empty ivory sleeping area, mesh and window light are convincing. The cuffs end above two clearly bare feet, missing an explicit clothing detail.
- **Z-Image-Turbo BF16** — The hair, rumpled cotton and shallow focus are expressive. The cheek is pressed toward the sheet, the torso twists, and the arms spread apart. This is a substantial departure from the specified pose.

</details>

## Cluttered home office · detailed

All four models placed the window and desk to the left and the bookcase to the right. Counting was harder than placement: none produced exactly two red binders. The specified desk items also left less room for the irregular clutter in the brief.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Cluttered home office · detailed, Klein 9B FP8](previews/office-detailed/9b-fp8.webp)](images/office-detailed/9b-fp8.png) | [![Cluttered home office · detailed, Klein 4B FP8](previews/office-detailed/fp8.webp)](images/office-detailed/fp8.png) | [![Cluttered home office · detailed, Klein 4B Base FP8](previews/office-detailed/base.webp)](images/office-detailed/base.png) | [![Cluttered home office · detailed, Z-Image-Turbo BF16](previews/office-detailed/z-image-turbo.webp)](images/office-detailed/z-image-turbo.png) |
| 4.18 s | 2.11 s | 31.77 s | 7.06 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809006`

> A lived-in, cluttered home office photographed from the doorway at eye level, with enough distance to see the whole small room. A broad sash window on the LEFT wall admits cool overcast daylight. Directly beneath that window sits a battered oak desk, with a black monitor, an open spiral notebook, and a green ceramic mug holding pencils. A mustard upholstered swivel chair is pulled diagonally away from the desk. On the RIGHT wall stands a tall dark bookcase crowded with leaning books and exactly two red ring binders side by side on its middle shelf. At the back, a corkboard holds curling notes. A brass desk lamp casts a small pool of warm light on overlapping envelopes. A cable drops from the desk toward a power strip on the worn floorboards. Realistic interior photography, believable room geometry, irregular piles and clear paths between objects.

- **Klein 9B FP8** — The worn desk edge, green pencil mug, spiral notebook, corkboard and trailing cable are easy to locate. There are three red binders together.
- **Klein 4B FP8** — The doorway, swivel chair, lit brass lamp and cable establish a convincing small room. Red binders multiply across two shelves.
- **Klein 4B Base FP8** — The oak desk, green pencil holder, warm lamp and paper pile are clear. Five red binders line one shelf, and the papers are stacked with conspicuous neatness.
- **Z-Image-Turbo BF16** — The doorway framing and low power strip are particularly convincing. Four adjacent red binders are visible. The desktop itself is relatively bare.

</details>

## Cluttered home office · general

The short prompt gave the Klein models more freedom to depict everyday mess. Base produced the densest accumulation of paper. Z-Image went in the opposite direction and produced the sparsest desk of the four.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Cluttered home office · general, Klein 9B FP8](previews/office-general/9b-fp8.webp)](images/office-general/9b-fp8.png) | [![Cluttered home office · general, Klein 4B FP8](previews/office-general/fp8.webp)](images/office-general/fp8.png) | [![Cluttered home office · general, Klein 4B Base FP8](previews/office-general/base.webp)](images/office-general/base.png) | [![Cluttered home office · general, Z-Image-Turbo BF16](previews/office-general/z-image-turbo.webp)](images/office-general/z-image-turbo.png) |
| 4.07 s | 2.29 s | 31.51 s | 6.90 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809006`

> A realistic photograph of a cluttered home office.

- **Klein 9B FP8** — Uneven paper stacks, family snapshots, open shelving and two task lights give the desk an occupant. The black chair replaces the mustard chair from the detailed brief.
- **Klein 4B FP8** — Two screens share a corner desk surrounded by framed photos and several piles of paper. It reads as a practical home workstation at a glance.
- **Klein 4B Base FP8** — Paper accumulates on the desk, in open shelves and below the work surface. This is my strongest visual read of ‘cluttered,’ although the repeated horizontal stacks look unusually orderly.
- **Z-Image-Turbo BF16** — A bright screen and black task lamp light a restrained white desk. Small stationery groups and one stack establish a workspace, but much of the work surface and wall are empty.

</details>

## Battle of Jutland

Klein 4B gives the most convincing view from a pitching deck. Base is the clearest on the requested two separate splashes. None cleanly separates both distant ships, and the recurring orange glow on deck can read as a fire.

| Klein 9B FP8 | Klein 4B FP8 | Klein 4B Base FP8 | Z-Image-Turbo BF16 |
| --- | --- | --- | --- |
| [![Battle of Jutland, Klein 9B FP8](previews/jutland/9b-fp8.webp)](images/jutland/9b-fp8.png) | [![Battle of Jutland, Klein 4B FP8](previews/jutland/fp8.webp)](images/jutland/fp8.png) | [![Battle of Jutland, Klein 4B Base FP8](previews/jutland/base.webp)](images/jutland/base.png) | [![Battle of Jutland, Z-Image-Turbo BF16](previews/jutland/z-image-turbo.webp)](images/jutland/z-image-turbo.png) |
| 4.08 s | 2.11 s | 31.50 s | 7.08 s |

<details>
<summary>Prompt and visual observations</summary>

Seed `50809007`

> A panoramic-feeling maritime oil painting in a square frame of the Battle of Jutland in the North Sea on 31 May 1916. Seen from the open deck of another ship, a large gray British battlecruiser stretches broadside across the middle distance, its bow pointing left. Give it an early twentieth-century silhouette: long low hull, heavy paired-gun turrets, high open spotting top, slender signal masts and smoking funnels. Two smaller distant gray warship silhouettes recede into the haze on the far right. Show one brief orange flash against the lead ship and two separate tall white columns of shell splash rising from the water beyond it. Wind trails dark funnel smoke across a pale gray sky. Cold choppy green-gray sea in the foreground, a broken white wake, low horizon, and no coastline. Restrained period marine-painting palette; the ships and splashes must stay distinct.

- **Klein 9B FP8** — The observer’s railing, left-facing hull, smoke and gray-green wave crests make a legible scene. One background ship and one dominant splash stand out. The model interpreted ‘square frame’ as a literal picture frame.
- **Klein 4B FP8** — Converging foreground railings and whitecaps give the sea scale and motion. A single tall splash separates from the stern. Only one distant hull is clearly distinguishable.
- **Klein 4B Base FP8** — Two water columns rise at distinct points, with one distant hull beyond. The enlarged bow turns toward the viewer, weakening the broadside view. There is also a literal frame around the painting.
- **Z-Image-Turbo BF16** — The ship is nearly in profile and the sea has lively painted texture. Two bright streaks fork from one orange point on the ship, merging the flash and water splashes. The background vessel overlaps the stern.

</details>
