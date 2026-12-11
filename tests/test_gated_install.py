import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fetch_gated import install


class GatedInstallTests(unittest.TestCase):
    def test_verified_download_nested_paths_and_offline_rerun(self):
        with tempfile.TemporaryDirectory() as temp:
            models, staging = Path(temp) / "models", Path(temp) / ".downloads"
            entry = {"url": "https://huggingface.co/org/model/resolve/revision/remote/weights",
                     "group": "ltx-video", "path": "vae/weights", "sha256": hashlib.sha256(b"weights").hexdigest()}
            hub = Mock()
            def download(repo, filename, *, revision, local_dir, token):
                path = local_dir / filename
                path.parent.mkdir(parents=True)
                path.write_bytes(b"weights")
            hub.hf_hub_download.side_effect = download
            with patch.dict(sys.modules, huggingface_hub=hub):
                install([entry], models, staging)
                install([entry], models, staging)
            hub.hf_hub_download.assert_called_once_with("org/model", "remote/weights", revision="revision",
                                                       local_dir=staging / "ltx-video", token=hub.get_token.return_value)
            self.assertEqual((models / entry["path"]).read_bytes(), b"weights")

    def test_corrupt_staged_file_is_never_published(self):
        with tempfile.TemporaryDirectory() as temp:
            models, staging = Path(temp) / "models", Path(temp) / ".downloads"
            candidate = staging / "klein-9b/checkpoint"
            candidate.parent.mkdir(parents=True)
            candidate.write_bytes(b"corrupt")
            entry = {"url": "https://huggingface.co/org/model/resolve/revision/checkpoint", "group": "klein9b",
                     "path": "diffusion_models/checkpoint", "sha256": hashlib.sha256(b"correct").hexdigest()}
            with self.assertRaisesRegex(ValueError, "checksum"):
                install([entry], models, staging)
            self.assertFalse((models / entry["path"]).exists())
