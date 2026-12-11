"""Security: publish must not reintroduce the PRO-163 findings.

PRO-163 found git option injection and path traversal in GitSource. Every value
that reaches git or the filesystem on the publish path is exercised here.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.cli import cli
from prompticorn.publish.artifact_manifest import ArtifactManifest
from prompticorn.publish.errors import UnsafePublishInputError
from prompticorn.publish.git_publisher import GitPublisher
from prompticorn.publish.local_directory_publisher import LocalDirectoryPublisher
from prompticorn.publish.publish_input_guard import PublishInputGuard
from prompticorn.publish.staged_artifact import StagedArtifact


class TestRemoteUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "--upload-pack=touch /tmp/pwned",
            "-oProxyCommand=evil",
            "ext::sh -c 'touch /tmp/pwned'",
            "EXT::sh",
            "fd::3",
            "",
            "https://host/repo.git\n--upload-pack=x",
            "path with space",
            "a\x00b",
        ],
    )
    def test_refused(self, url):
        with pytest.raises(UnsafePublishInputError):
            GitPublisher(url)

    @pytest.mark.parametrize(
        "url",
        ["/srv/git/registry.git", "https://host/org/repo.git", "git@host:org/repo.git", "./rel"],
    )
    def test_ordinary_remotes_accepted(self, url):
        assert GitPublisher(url).url == url

    def test_cli_reports_refusal_without_running_git(self, artifact_dir, tmp_path):
        marker = tmp_path / "pwned"
        result = CliRunner().invoke(
            cli, ["publish", str(artifact_dir), "--to", f"git:--upload-pack=touch {marker}"]
        )
        assert result.exit_code != 0
        assert not marker.exists()

    def test_ext_transport_cannot_execute(self, artifact_dir, tmp_path):
        marker = tmp_path / "pwned"
        result = CliRunner().invoke(
            cli, ["publish", str(artifact_dir), "--to", f"git:ext::sh -c 'touch {marker}'"]
        )
        assert result.exit_code != 0
        assert not marker.exists()


class TestRefNames:
    @pytest.mark.parametrize(
        "name",
        [
            "--delete",
            "-f",
            "a..b",
            "a@{1}",
            "x.lock",
            "x/",
            "a//b",
            "a/.hidden",
            "UPPER",
            "a b",
            "",
            "a\nb",
        ],
    )
    def test_refused(self, name):
        with pytest.raises(UnsafePublishInputError):
            PublishInputGuard.ref_name(name)

    def test_artifact_tag_is_accepted(self):
        assert PublishInputGuard.ref_name("acme/house@1.0.0") == "acme/house@1.0.0"

    def test_a_manifest_cannot_name_a_dangerous_tag(self, artifact_dir, bare_repo):
        # name with '..' passes ArtifactId's charset but is not a safe ref.
        from tests.unit.publish.conftest import rewrite_manifest

        rewrite_manifest(artifact_dir, name="acme/a..b")
        result = CliRunner().invoke(cli, ["publish", str(artifact_dir), "--to", str(bare_repo)])
        assert result.exit_code != 0


class TestPathContainment:
    def test_contained_rejects_traversal(self, tmp_path):
        with pytest.raises(UnsafePublishInputError):
            PublishInputGuard.contained(tmp_path / "root", tmp_path / "root" / ".." / "elsewhere")

    def test_contained_rejects_symlink_escape(self, tmp_path):
        root = tmp_path / "root"
        root.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        (root / "link").symlink_to(outside)
        with pytest.raises(UnsafePublishInputError):
            PublishInputGuard.contained(root, root / "link" / "file")

    def test_staged_file_traversal_is_refused(self, artifact_dir, tmp_path):
        staged = StagedArtifact.from_tree(artifact_dir, ArtifactManifest.load(artifact_dir))
        evil = StagedArtifact(staged.artifact_id, staged.digest, {"../../escape.txt": "x"})
        registry = tmp_path / "registry"
        with pytest.raises(UnsafePublishInputError):
            LocalDirectoryPublisher(registry).publish(evil)
        assert not (tmp_path / "escape.txt").exists()

    def test_symlinked_namespace_directory_is_refused(self, artifact_dir, tmp_path):
        staged = StagedArtifact.from_tree(artifact_dir, ArtifactManifest.load(artifact_dir))
        registry = tmp_path / "registry"
        registry.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        (registry / "acme").symlink_to(outside)
        with pytest.raises(UnsafePublishInputError):
            LocalDirectoryPublisher(registry).publish(staged)
        assert list(outside.iterdir()) == []

    def test_symlinked_unit_file_is_never_published(self, artifact_dir, tmp_path):
        secret = tmp_path / "secret.md"
        secret.write_text("TOP SECRET", encoding="utf-8")
        link = artifact_dir / "skills" / "house" / "minimal" / "SKILL.md"
        link.unlink()
        link.symlink_to(secret)
        registry = tmp_path / "registry"
        result = CliRunner().invoke(cli, ["publish", str(artifact_dir), "--to", f"dir:{registry}"])
        assert result.exit_code != 0
        assert "unsafe-path" in result.output
        assert not registry.exists() or "TOP SECRET" not in "".join(
            p.read_text(encoding="utf-8") for p in registry.rglob("*") if p.is_file()
        )


class TestIdentityIsValidated:
    def test_traversal_cannot_be_expressed_in_an_artifact_id(self):
        from prompticorn.artifact.errors import ArtifactError

        for raw in ("../x@1.0.0", "a/../b@1.0.0", "-rf/x@1.0.0", "a/b/c@1.0.0"):
            with pytest.raises(ArtifactError):
                ArtifactId.parse(raw)


class TestBranchNames:
    def test_mixed_case_branch_from_remote_is_allowed(self):
        assert PublishInputGuard.ref_name("Release/1", "branch", allow_uppercase=True)

    def test_dangerous_branch_still_refused_with_uppercase_allowed(self):
        for name in ("--delete", "A..B", "Main.lock"):
            with pytest.raises(UnsafePublishInputError):
                PublishInputGuard.ref_name(name, "branch", allow_uppercase=True)
