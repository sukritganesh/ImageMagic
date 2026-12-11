import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import av
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image, PngImagePlugin
from studio_fixture import load_studio


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name).resolve() / "ImageMagic"
        routes = web.RouteTableDef()
        self.running = []
        self.pending = []
        self.history = {}
        queue = SimpleNamespace(get_current_queue_volatile=lambda: (self.running, self.pending),
                                get_history=self.history.copy, delete_history_item=self.history.pop)
        files = {"diffusion_models": ["flux-2-klein-4b-fp8.safetensors"], "text_encoders": ["qwen_3_4b.safetensors"],
                 "vae": ["flux2-vae.safetensors"], "latent_upscale_models": []}
        self.model_files = files
        modules = {
            "folder_paths": SimpleNamespace(get_output_directory=lambda: temp.name, get_filename_list=files.__getitem__),
            "server": SimpleNamespace(PromptServer=SimpleNamespace(instance=SimpleNamespace(routes=routes, prompt_queue=queue))),
        }
        self.studio = load_studio(modules)

        async def record_prompt(request):
            self.queued = await request.json()
            return web.json_response({"prompt_id": "test"})

        app = web.Application()
        app.add_routes(routes)
        app.router.add_post("/prompt", record_prompt)
        self.client = TestClient(TestServer(app, host="127.0.0.1"))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def test_desktop_assets_leave_session_api_available(self):
        for asset in ("sessions.html", "studio.html", "style.css", "favicon.svg"):
            self.assertEqual((await self.client.get("/studio/desktop/" + asset)).status, 200)
        self.assertEqual((await self.client.get("/studio/desktop/storage.py")).status, 404)
        self.assertEqual(await (await self.client.get("/studio/api/sessions")).json(), [])

    async def create_session(self, name):
        response = await self.client.post("/studio/sessions", data={"name": name}, allow_redirects=False)
        self.assertEqual(response.status, 303)
        return response.headers["Location"].rsplit("/", 1)[1]

    async def test_comparison_seed_reaches_sampler_and_png_metadata(self):
        url = "/studio/api/generate"
        self.assertEqual((await self.client.post(url, json={"prompt": "prairie", "seed": 0})).status, 200)
        self.assertEqual(self.queued["prompt"]["6"]["inputs"]["noise_seed"], 0)
        self.assertEqual(self.queued["extra_data"]["extra_pnginfo"]["imagemagic"]["seed"], 0)
        for invalid in (-1, 2**53, True, "0"):
            self.assertEqual((await self.client.post(url, json={"prompt": "prairie", "seed": invalid})).status, 400)

    async def test_video_picker_and_exact_playback_bounds(self):
        model = "wan22-5b"
        spec = self.studio["VIDEO_MODELS"][model]
        list_url = "/studio/api/models?kind=video"
        self.model_files["diffusion_models"].append(spec.checkpoint)
        self.model_files["vae"].append(spec.vae)
        self.assertEqual(await (await self.client.get(list_url)).json(), {})
        self.model_files["text_encoders"].append(spec.encoder)
        self.assertEqual(await (await self.client.get(list_url)).json(), {model: spec.label})
        self.assertNotIn(model, await (await self.client.get("/studio/api/models")).json())
        url = "/studio/api/generate"
        body = {"session": await self.create_session("Clips"), "kind": "video", "model": model, "prompt": "Waves"}
        for duration in (1, 3, 5):
            self.assertEqual((await self.client.post(url, json=dict(body, duration=duration))).status, 200)
            graph = self.queued["prompt"]
            latent = graph["5"]["inputs"]
            self.assertEqual((latent["width"], latent["height"], latent["length"]), (832, 480, duration * 24 + 1))
            self.assertEqual(graph["10"]["inputs"]["length"], duration * 24)
            self.assertEqual(graph["11"]["inputs"]["fps"], 24)
            self.assertEqual(graph["12"]["inputs"]["session_id"], body["session"])
        for invalid in (0, 6, 1.5, True, "3", None):
            self.assertEqual((await self.client.post(url, json=dict(body, duration=invalid))).status, 400)
        for change in ({"kind": "image"}, {"model": "fp8"}):
            self.assertEqual((await self.client.post(url, json=dict(body, **change))).status, 400)

    async def test_ltx_picker_and_exact_audio_video_lengths(self):
        key = "ltx25-distilled"
        session = await self.create_session("LTX clips")
        body = {"session": session, "kind": "video", "model": key, "prompt": "Rain on a roof", "seed": 42}
        url = "/studio/api/generate"
        manifest = json.loads((Path(__file__).resolve().parents[1] / "models.json").read_text())
        for entry in (e for e in manifest if e["group"] == "ltx-video"):
            self.assertEqual((await self.client.post(url, json=body)).status, 400)
            folder, filename = entry["path"].split("/")
            self.model_files[folder].append(filename)
        picker = await (await self.client.get("/studio/api/video-models")).json()
        self.assertTrue(picker[key]["installed"])
        self.assertFalse(picker["wan22-5b"]["installed"])
        self.assertEqual((picker[key]["fps"], picker[key]["max_duration"]), (16, 10))
        self.assertEqual(await (await self.client.get("/studio/api/models?kind=video")).json(), {key: picker[key]["label"]})
        for seconds in (1, 6, 10):
            self.assertEqual((await self.client.post(url, json=dict(body, duration=seconds))).status, 200)
            graph = self.queued["prompt"]
            self.assertEqual(graph["video_latent"]["inputs"]["length"], 16 * seconds + 1)
            self.assertEqual(graph["frames"]["inputs"]["length"], 16 * seconds)
            self.assertEqual(graph["trim"]["inputs"]["duration"], seconds)
            self.assertEqual(graph["video"]["inputs"], {"images": ["frames", 0], "audio": ["trim", 0], "fps": 16})
            crop = graph["crop"]["inputs"]
            self.assertEqual((crop["width"], crop["height"], crop["y"]), (832, 480, 16))
            self.assertEqual(graph["12"]["inputs"]["session_id"], session)
            self.assertEqual(self.queued["extra_data"]["extra_pnginfo"]["imagemagic"]["model_id"], key)
        for invalid in (0, 11, 1.5, True, "10"):
            self.assertEqual((await self.client.post(url, json=dict(body, duration=invalid))).status, 400)

    async def test_video_gallery_playback_trash_and_history(self):
        for custom in (False, True):
            with self.subTest(custom=custom):
                session = self.studio["catalog"].create("Clip", self.output.parent / "Clip" if custom else None)
                run_id = "a" * 32
                filename = run_id + "_00001_.mp4"
                path = session.folder / filename
                info = {"session_id": session.id, "prompt": "Waves", "kind": "video", "model": "Wan 2.2 · 5B",
                        "submitted": 0, "duration": 1}
                with av.open(str(path), "w", options={"movflags": "use_metadata_tags"}) as container:
                    container.metadata["imagemagic"] = json.dumps(info)
                    stream = container.add_stream("libx264", rate=24)
                    stream.width = stream.height = 32
                    frame = av.VideoFrame(32, 32, "yuv420p")
                    for packet in stream.encode(frame) + stream.encode():
                        container.mux(packet)
                url = "/studio/api/sessions/" + session.id
                media = url + "/videos/" + filename
                entry, = await (await self.client.get("/studio/api/gallery?session=" + session.id)).json()
                self.assertEqual((entry["kind"], entry["duration"], entry["file"]), ("video", 1, filename))
                self.assertEqual((await self.client.get(media, headers={"Range": "bytes=0-99"})).status, 206)
                self.assertEqual((await self.client.get(media + "/poster")).content_type, "image/jpeg")
                self.assertEqual((await self.client.post("/studio/api/edit", json={"source": filename})).status, 400)
                self.assertEqual((await (await self.client.get(url + "/deletion")).json())["images"], 1)
                payload = {"session": session.id, "file": filename, "scope": "version"}
                self.assertEqual((await self.client.post("/studio/api/delete", json=payload)).status, 200)
                save = {"class_type": "ImageMagicSaveSessionVideo", "inputs": {"session_id": session.id, "run_id": run_id}}
                job = [0, "clip-job", {"12": save}, {"extra_pnginfo": {"imagemagic": info}}, ["12"]]
                self.running.append(job)
                self.assertTrue(self.studio["session_in_queue"](session))
                trash = await (await self.client.get("/studio/api/trash?session=" + session.id)).json()
                self.assertEqual(trash["count"], 1)
                confirm = {"session": session.id, "revision": trash["revision"]}
                self.assertEqual((await self.client.post("/studio/api/trash/empty", json=confirm)).status, 409)
                self.running.clear()
                self.history["clip-job"] = {"prompt": job, "outputs": {}}
                self.assertEqual((await self.client.post("/studio/api/trash/empty", json=confirm)).status, 200)
                self.assertNotIn("clip-job", self.history)

    async def test_desktop_session_creation_matches_list_and_legacy_open(self):
        response = await self.client.post("/studio/api/sessions", json={"name": "Studio"})
        self.assertEqual(response.status, 201)
        session = await response.json()
        self.assertTrue(session["available"])
        self.assertEqual(session["folder"], str(self.output / session["id"]))
        self.assertEqual(await (await self.client.get("/studio/api/sessions")).json(), [session])
        self.assertEqual(await (await self.client.get("/studio/session/" + session["id"])).json(), session)

    def save_png(self, folder, digit="a", **lineage):
        name = digit * 32 + "_00001_.png"
        folder.mkdir(parents=True, exist_ok=True)
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("imagemagic", json.dumps({"model": "Klein 4B · FP8", "prompt": "A fox", "submitted": 0, **lineage}))
        Image.new("RGB", (1, 1)).save(folder / name, pnginfo=metadata)
        return name

    async def deletion_preview(self, session):
        response = await self.client.get(f"/studio/api/sessions/{session}/deletion")
        self.assertEqual(response.status, 200)
        return await response.json()

    async def test_catalog_upgrades_v1_in_place_and_reopens_it(self):
        sid = "e" * 32
        folder = self.output / sid
        filename = self.save_png(folder)
        (folder / "name.txt").write_text("V1 woodland", encoding="utf-8")
        before = (folder / filename).read_bytes()
        self.assertIn("V1 woodland", await (await self.client.get("/studio")).text())
        catalog = self.studio["Catalog"](self.output)
        self.assertEqual([(s.id, s.name, s.folder) for s in catalog.sessions()], [(sid, "V1 woodland", folder)])
        self.assertEqual((await self.client.get("/studio/session/" + sid)).status, 200)
        self.assertEqual((folder / filename).read_bytes(), before)
        with catalog.connect() as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT custom_folder FROM sessions").fetchone(), (None,))
            db.execute("PRAGMA user_version = 2")
        with self.assertRaisesRegex(RuntimeError, "newer version"):
            catalog.sessions()
        self.assertEqual((folder / filename).read_bytes(), before)

    async def test_external_session_owns_its_versions_and_handles_an_offline_drive(self):
        parent = self.output.parent / "Artwork"
        parent.mkdir()
        (parent / "Coast").mkdir()
        origin = {"Origin": str(self.client.make_url("/").origin())}
        picker = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(str(parent).encode(), b"")))
        with patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=picker)):
            result = await self.client.post("/studio/api/choose-folder", json={"name": "Coast"}, headers=origin)
            folder = Path((await result.json())["destination"])
        self.assertEqual(folder, parent / "Coast (2)")
        form = {"name": "Coast", "destination": str(folder)}
        self.assertEqual((await self.client.post("/studio/sessions", data=form)).status, 403)
        response = await self.client.post("/studio/sessions", data=form, headers=origin, allow_redirects=False)
        self.assertEqual(response.status, 303)
        sid = response.headers["Location"].split("/")[-1]
        busy = await self.client.post("/studio/sessions", data=form, headers=origin, allow_redirects=False)
        self.assertEqual(busy.status, 409)
        self.assertEqual(len(self.studio["catalog"].sessions()), 1)
        image = self.save_png(folder, session_id=sid)
        unrelated = self.save_png(folder, "c", session_id="f" * 32)
        url = f"/studio/api/sessions/{sid}/images/"
        self.assertEqual(await (await self.client.get(url + image)).read(), (folder / image).read_bytes())
        self.assertEqual((await self.client.get(url + unrelated)).status, 404)
        result = await self.client.post("/studio/api/edit", json={"session":sid, "source":image, "prompt":"Add a boat"})
        self.assertEqual(result.status, 200)
        self.assertEqual(self.queued["prompt"]["14"]["inputs"], {"session_id":sid, "filename":image})
        self.assertEqual(self.queued["prompt"]["12"]["inputs"]["session_id"], sid)
        self.pending.append((0, "edit", self.queued["prompt"]))
        deletion = {"scope":"version", "session":sid, "file":image}
        self.assertEqual((await self.client.post("/studio/api/delete", json=deletion)).status, 409)
        preview = await self.deletion_preview(sid)
        self.assertEqual((preview["images"], preview["folder"]), (1, str(folder)))
        self.assertEqual((await self.delete_session(sid, preview)).status, 409)
        self.pending.clear()
        offline = folder.with_name("disconnected")
        folder.rename(offline)
        self.assertEqual(self.studio["catalog"].suggest(parent, "Coast"), parent / "Coast (3)")
        self.assertFalse((await (await self.client.get("/studio/api/sessions")).json())[0]["available"])
        self.assertEqual((await self.client.post("/studio/api/generate", json={"session":sid, "prompt":"A boat"})).status, 409)
        self.assertFalse(folder.exists())
        folder.mkdir()
        self.assertEqual((await self.client.get(url + image)).status, 409)
        folder.rmdir()
        offline.rename(folder)
        self.assertEqual((await self.client.post("/studio/api/delete", json=deletion)).status, 200)
        info = await self.deletion_preview(sid)
        self.assertEqual((info["images"], info["trashed"]), (0, 1))
        self.assertEqual((await self.delete_session(sid, info)).status, 200)
        self.assertTrue((folder / unrelated).exists())
        self.assertTrue((parent / "Coast").is_dir())
        self.assertFalse(self.studio["catalog"].sessions())

    async def delete_session(self, session, preview):
        return await self.client.post(f"/studio/api/sessions/{session}/delete", json=preview)

    async def test_delete_session_counts_versions_and_scopes_permanent_deletion(self):
        session = await self.create_session("Coast")
        keep = await self.create_session("Keep")
        folder = self.output / session
        original = self.save_png(folder)
        self.save_png(folder, "b", original=original, parent=original)
        self.save_png(folder, "c", original=original, parent=original)
        for neighbor in (self.output, self.output / keep):
            self.save_png(neighbor)
        before = await self.deletion_preview(session)
        self.assertEqual((before["images"], before["trashed"]), (3, 0))
        await self.client.post("/studio/api/delete", json={"session": session, "file": original, "scope": "version"})
        self.assertEqual((await self.delete_session(session, {})).status, 400)
        self.assertEqual((await self.delete_session(session, before)).status, 409)
        current = await self.deletion_preview(session)
        self.assertEqual((current["images"], current["trashed"]), (2, 1))
        self.assertEqual(await (await self.delete_session(session, current)).json(), {"deleted": 3})
        self.assertFalse(folder.exists())
        self.assertEqual((await self.client.get(f"/studio/session/{session}")).status, 404)
        self.assertTrue((self.output / keep / original).is_file())
        self.assertTrue((self.output / original).is_file())

    async def test_delete_previous_images_preserves_named_sessions_and_unrelated_files(self):
        keep = await self.create_session("Named session")
        saved = self.save_png(self.output / keep)
        self.save_png(self.output)
        await self.client.post("/studio/api/delete", json={"file": saved, "scope": "version"})
        self.save_png(self.output, "b")
        unrelated = self.output / "reference.png"
        Image.new("RGB", (1, 1)).save(unrelated)
        preview = await self.deletion_preview("previous")
        self.assertEqual((preview["images"], preview["trashed"]), (1, 1))
        self.assertEqual((await self.delete_session("previous", preview)).status, 200)
        home = await (await self.client.get("/studio")).text()
        self.assertNotIn("Previous images", home)
        self.assertIn("Named session", home)
        self.assertTrue((self.output / keep / saved).is_file())
        self.assertTrue(unrelated.is_file())
        self.assertFalse((self.output / ".trash").exists())

    async def test_delete_empty_session_checks_pending_and_running_jobs(self):
        session = await self.create_session("Empty")
        other = await self.create_session("Other")
        preview = await self.deletion_preview(session)
        self.assertEqual((preview["images"], preview["trashed"]), (0, 0))
        await self.client.post("/studio/api/generate", json={"session": session, "prompt": "A hill"})
        for queue in (self.pending, self.running):
            queue.append((0, "job", self.queued["prompt"]))
            self.assertEqual((await self.delete_session(session, preview)).status, 409)
            self.assertTrue((self.output / session / "name.txt").is_file())
            queue.clear()
        await self.client.post("/studio/api/generate", json={"session": other, "prompt": "A lake"})
        self.pending.append((0, "other", self.queued["prompt"]))
        self.assertEqual((await self.delete_session(session, preview)).status, 200)
        self.assertFalse((self.output / session).exists())

    async def test_can_review_remaining_images_after_a_locked_file(self):
        session = await self.create_session("Locked file")
        folder = self.output / session
        self.save_png(folder)
        locked = self.save_png(folder, "b")
        unlink = Path.unlink

        def fail_if_locked(path, **kwargs):
            if path.name == locked:
                raise PermissionError("locked")
            return unlink(path, **kwargs)

        with patch.object(Path, "unlink", fail_if_locked):
            preview = await self.deletion_preview(session)
            self.assertEqual((await self.delete_session(session, preview)).status, 409)
        remaining = await self.deletion_preview(session)
        self.assertGreaterEqual(remaining["images"], 1)
        self.assertEqual((await self.delete_session(session, remaining)).status, 200)
        self.assertFalse(folder.exists())

    async def test_home_lists_named_sessions_and_preserves_the_previous_gallery(self):
        self.assertEqual(await (await self.client.get("/studio/api/sessions")).json(), [])
        name = self.save_png(self.output)
        session = await self.create_session(" Sky & sea ")
        home = await (await self.client.get("/studio")).text()
        self.assertIn("Previous images", home)
        self.assertIn(session, home)
        page = await (await self.client.get(f"/studio/session/{session}")).text()
        self.assertEqual(json.loads(page)["name"], "Sky & sea")
        for query in ("", "?session=previous"):
            items = await (await self.client.get("/studio/api/gallery" + query)).json()
            self.assertEqual([(item["file"], item["subfolder"]) for item in items], [(name, "ImageMagic")])
        self.assertEqual(await (await self.client.get(f"/studio/api/gallery?session={session}")).json(), [])
        self.assertEqual((await self.client.post("/studio/sessions", data={"name": "  "})).status, 400)
        self.assertEqual((await self.client.get("/studio/session/missing")).status, 404)

    async def test_generation_and_edits_stay_in_the_chosen_session(self):
        first = await self.create_session("Woodland")
        second = await self.create_session("Night sky")
        response = await self.client.post("/studio/api/generate", json={"session": first, "prompt": "A fox"})
        self.assertEqual(response.status, 200)
        self.assertTrue(self.queued["prompt"]["12"]["inputs"]["filename_prefix"].startswith(f"ImageMagic/{first}/"))
        name = self.save_png(self.output / first)
        payload = {"source": name, "prompt": "Add a scarf", "session": second}
        self.assertEqual((await self.client.post("/studio/api/edit", json=payload)).status, 404)
        payload["session"] = first
        self.assertEqual((await self.client.post("/studio/api/edit", json=payload)).status, 200)
        self.assertEqual(self.queued["prompt"]["14"]["inputs"]["image"], f"ImageMagic/{first}/{name} [output]")
        self.assertEqual(self.queued["extra_data"]["extra_pnginfo"]["imagemagic"]["original"], name)
        self.assertEqual(await (await self.client.get(f"/studio/api/gallery?session={second}")).json(), [])
        items = await (await self.client.get(f"/studio/api/gallery?session={first}")).json()
        self.assertEqual(items[0]["subfolder"], f"ImageMagic/{first}")

    async def test_delete_ancestors_keeps_later_edits_editable_and_restorable(self):
        original = self.save_png(self.output)
        middle = self.save_png(self.output, "b", original=original, parent=original)
        latest = self.save_png(self.output, "c", original=original, parent=middle)
        other = self.save_png(self.output, "d")
        expected = [original, middle, latest]
        for name in (middle, original):
            response = await self.client.post("/studio/api/delete", json={"scope": "version", "file": name})
            self.assertEqual(response.status, 200)
            self.assertEqual((await response.json())["deleted"], [name])
            expected.remove(name)
            items = await (await self.client.get("/studio/api/gallery")).json()
            self.assertCountEqual([i["file"] for i in items], [*expected, other])
        edit = await self.client.post("/studio/api/edit", json={"source": latest, "prompt": "Add a scarf"})
        self.assertEqual(edit.status, 200)
        self.assertEqual(self.queued["extra_data"]["extra_pnginfo"]["imagemagic"]["original"], original)
        self.assertEqual(self.queued["prompt"]["14"]["inputs"]["image"], f"ImageMagic/{latest} [output]")
        deletion = await self.client.post("/studio/api/delete", json={"scope": "card", "file": latest, "versions": expected})
        self.assertEqual(deletion.status, 200)
        self.assertTrue((self.output / other).exists())
        for name in (original, middle, latest):
            (trashed,) = (self.output / ".trash").glob("*/" + name)
            trashed.rename(self.output / name)
        restored = await (await self.client.get("/studio/api/gallery")).json()
        self.assertCountEqual([i["file"] for i in restored], [original, middle, latest, other])

    async def test_delete_card_is_session_scoped_and_checks_confirmed_versions_and_queue(self):
        session = await self.create_session("Coast")
        folder = self.output / session
        original = self.save_png(folder)
        edit = self.save_png(folder, "b", original=original, parent=original)
        self.save_png(self.output)
        payload = {"scope": "card", "session": session, "file": original, "versions": [original]}
        self.assertEqual((await self.client.post("/studio/api/delete", json=payload)).status, 409)
        payload["versions"].append(edit)
        self.pending.append((0, "job", {"14": {"class_type": "LoadImage", "inputs": {"image": f"ImageMagic/{session}/{edit} [output]"}}}))
        self.assertEqual((await self.client.post("/studio/api/delete", json=payload)).status, 409)
        self.assertTrue((folder / original).exists())
        self.assertTrue((folder / edit).exists())
        self.pending.clear()
        result = await self.client.post("/studio/api/delete", json=payload)
        self.assertCountEqual((await result.json())["deleted"], [original, edit])
        self.assertTrue((self.output / original).exists())
        self.assertEqual(await (await self.client.get(f"/studio/api/gallery?session={session}")).json(), [])
        self.assertEqual((await self.client.post("/studio/api/delete", json=payload)).status, 404)

    async def test_failed_batch_move_restores_already_moved_files(self):
        original = self.save_png(self.output)
        edit = self.save_png(self.output, "b", original=original, parent=original)
        rename = Path.rename
        moved = []

        def fail_second_move(path, dest):
            if path.parent == self.output:
                if moved:
                    raise PermissionError("file is busy")
                moved.append(path)
            return rename(path, dest)

        with patch.object(Path, "rename", fail_second_move):
            response = await self.client.post("/studio/api/delete", json={
                "scope": "card", "file": edit, "versions": [original, edit],
            })
        self.assertEqual(response.status, 409)
        self.assertTrue(moved)
        self.assertCountEqual([p.name for p in self.output.glob("*.png")], [original, edit])

    async def test_empty_trash_only_purges_confirmed_files_in_the_selected_session(self):
        session = await self.create_session("Keep")
        saved = self.save_png(self.output / session)
        active = self.save_png(self.output / session, "d")

        async def discard(session_id, name):
            response = await self.client.post("/studio/api/delete", json={"session": session_id, "scope": "version", "file": name})
            self.assertEqual(response.status, 200)

        await discard(session, saved)
        await discard("previous", self.save_png(self.output))
        self.assertIn("Previous images", await (await self.client.get("/studio")).text())
        first = await (await self.client.get("/studio/api/trash?session=previous")).json()
        self.assertEqual(first["count"], 1)
        await discard("previous", self.save_png(self.output, "b"))
        payload = {"session": "previous", "revision": first["revision"]}
        self.assertEqual((await self.client.post("/studio/api/trash/empty", json=payload)).status, 409)
        latest = await (await self.client.get("/studio/api/trash?session=previous")).json()
        self.assertEqual(latest["count"], 2)
        payload["revision"] = latest["revision"]
        result = await self.client.post("/studio/api/trash/empty", json=payload)
        self.assertEqual(await result.json(), {"deleted": 2})
        self.assertFalse((self.output / ".trash").exists())
        self.assertNotIn("Previous images", await (await self.client.get("/studio")).text())
        remaining = await (await self.client.get("/studio/api/trash?session=" + session)).json()
        self.assertEqual(remaining["count"], 1)
        response = await self.client.post("/studio/api/trash/empty", json={"session": session, "revision": remaining["revision"]})
        self.assertEqual(await response.json(), {"deleted": 1})
        self.assertTrue((self.output / session / active).is_file())

    async def test_empty_trash_can_retry_after_a_locked_file(self):
        for digit in "ab":
            name = self.save_png(self.output, digit)
            self.record_history("previous", name, digit)
            await self.client.post("/studio/api/delete", json={"file": name, "scope": "version"})
        unlink = Path.unlink

        def fail_on_second(path, **kwargs):
            if path.name.startswith("b"):
                raise PermissionError("locked")
            return unlink(path, **kwargs)

        async def purge():
            info = await (await self.client.get("/studio/api/trash")).json()
            return await self.client.post("/studio/api/trash/empty", json={"session": "previous", "revision": info["revision"]})

        with patch.object(Path, "unlink", fail_on_second):
            self.assertEqual((await purge()).status, 409)
        remaining = {p.name[0] for p in (self.output / ".trash").glob("*/*.png")}
        self.assertEqual(set(self.history), remaining)
        self.assertEqual((await purge()).status, 200)
        self.assertFalse(self.history)
        self.assertFalse((self.output / ".trash").exists())
        self.assertEqual((await (await self.client.get("/studio/api/trash")).json())["count"], 0)

    def record_history(self, session_id, filename, job_id, source=None):
        session = self.studio["catalog"].get(session_id)
        run_id = filename.split("_")[0]
        if not session.custom:
            run_id = (session.folder.relative_to(self.output) / run_id).as_posix()
        graph = self.studio["workflow"](job_id, "fp8", 1, run_id, source,
                                       external_session=session_id if session.custom else None)
        job = (0, job_id, graph, {"extra_pnginfo": {"imagemagic": {"prompt": job_id}}}, ["12"])
        outputs = {} if session.custom else {"12": {"images": [{"filename": filename}]}}
        self.history[job_id] = {"prompt": job, "outputs": outputs}
        return job

    async def test_purge_removes_only_producing_jobs_across_default_and_custom_sessions(self):
        default = await self.create_session("Default")
        custom = self.studio["catalog"].create("Custom", self.output.parent / "External")
        for sid in (default, custom.id):
            session = self.studio["catalog"].get(sid)
            owner = {"session_id": sid} if session.custom else {}
            original = self.save_png(session.folder, **owner)
            edit = self.save_png(session.folder, "b", original=original, parent=original, **owner)
            control = self.save_png(session.folder, "c", **owner)
            self.record_history(sid, original, sid + "-original")
            self.record_history(sid, edit, sid + "-edit", source=original)
            self.record_history(sid, control, sid + "-keep")
            deleted = await self.client.post("/studio/api/delete", json={
                "session": sid, "scope": "card", "file": edit, "versions": [original, edit],
            })
            self.assertEqual(deleted.status, 200)
        self.record_history(default, original.replace("00001", "00002"), "different-counter")
        self.record_history("previous", original, "previous-same-filename")
        self.assertEqual(len(self.history), 8)
        for sid in (default, custom.id):
            info = await (await self.client.get("/studio/api/trash?session=" + sid)).json()
            payload = {"session": sid, "revision": info["revision"]}
            self.running.append(self.history[sid + "-edit"]["prompt"])
            before = set(self.history)
            self.assertEqual((await self.client.post("/studio/api/trash/empty", json=payload)).status, 409)
            self.assertEqual(set(self.history), before)
            self.running.clear()
            response = await self.client.post("/studio/api/trash/empty", json=payload)
            self.assertEqual(await response.json(), {"deleted": 2})
            self.assertEqual(set(self.history), before - {sid + "-original", sid + "-edit"})
