"""Registrador automático de execuções em `results/runs/`.

Cada execução recebe um identificador único e grava, sem anotações manuais:

* `config.json`: configuração e parâmetros da execução (gravado ao iniciar);
* `provenance.json`: dados (hashes conferidos contra o manifesto), código
  (*commit* Git e estado do repositório), ambiente e versões das bibliotecas;
* artefatos de dados (rankings, métricas, diagnósticos) informados pelo código;
* `run_manifest.json`: estado final, horários, duração e SHA-256 de cada
  artefato (gravado ao concluir, inclusive em caso de falha).

A mesma infraestrutura será reutilizada por Dense e Hybrid. Nada aqui depende
do método de recuperação.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import subprocess
import sys
import uuid
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from types import TracebackType

TRACKED_PACKAGES = (
    "rank-bm25",
    "ir-measures",
    "pytrec-eval-terrier",
    "numpy",
    "scipy",
    "sentence-transformers",
    "torch",
    "transformers",
    "huggingface-hub",
    "pytest",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def library_versions(packages: Iterable[str] = TRACKED_PACKAGES) -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = None
    return versions


def _git(root: Path, *args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return completed.stdout.strip()


def code_hashes(
    root: Path, subdirs: Sequence[str] = ("src", "scripts")
) -> dict[str, str]:
    """SHA-256 dos arquivos `.py` em `src/` e `scripts/`, por caminho relativo POSIX."""
    hashes: dict[str, str] = {}
    for subdir in subdirs:
        folder = root / subdir
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            hashes[rel] = sha256_file(path)
    return hashes


def git_state(root: Path) -> dict[str, object]:
    """*Commit* atual, arquivos modificados e SHA-256 dos fontes Python."""
    commit = _git(root, "rev-parse", "HEAD")
    status = _git(root, "status", "--porcelain")
    dirty_files = [line for line in (status or "").splitlines() if line.strip()]
    return {
        "commit": commit,
        "dirty": bool(dirty_files) if status is not None else None,
        "dirty_files": dirty_files,
        "source_files_sha256": code_hashes(root),
    }


def verify_data_files(
    data_dir: Path, filenames: Sequence[str] = ("doc.csv", "query.csv", "qrel.csv")
) -> dict[str, object]:
    """Calcula o SHA-256 dos CSVs e compara com `juristcu-manifest.json`."""
    manifest_path = data_dir / "juristcu-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files: dict[str, object] = {}
    for name in filenames:
        actual = sha256_file(data_dir / name)
        expected = manifest["files"][name]["sha256"]
        files[name] = {
            "sha256": actual,
            "expected_sha256": expected,
            "matches_manifest": actual == expected,
        }
    return {
        "dataset": manifest.get("dataset"),
        "resolved_revision": manifest.get("resolved_revision"),
        "downloaded_at_utc": manifest.get("downloaded_at_utc"),
        "files": files,
        "all_match_manifest": all(f["matches_manifest"] for f in files.values()),
    }


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RunRecorder:
    """Gerencia o diretório de uma execução. Use como gerenciador de contexto."""

    def __init__(
        self,
        runs_dir: Path,
        *,
        method: str,
        label: str,
        config: Mapping[str, object],
        provenance: Mapping[str, object],
    ) -> None:
        self.started_at = _utc_now()
        stamp = self.started_at.strftime("%Y%m%dT%H%M%SZ")
        suffix = uuid.uuid4().hex[:6]
        self.run_id = f"{stamp}_{method.lower()}_{label}_{suffix}"
        self.directory = runs_dir / self.run_id
        self.directory.mkdir(parents=True, exist_ok=False)
        self._artifacts: list[str] = []
        self._method = method
        self._label = label
        self._config = dict(config)
        self.write_json("config.json", {"run_id": self.run_id, **self._config})
        self.write_json("provenance.json", {"run_id": self.run_id, **provenance})

    # ----- escrita de artefatos -----
    def _register(self, name: str) -> None:
        if name not in self._artifacts:
            self._artifacts.append(name)

    def write_json(self, name: str, payload: object) -> Path:
        path = self.directory / name
        with path.open("w", encoding="utf-8", newline="\n") as target:
            json.dump(payload, target, ensure_ascii=False, indent=2, sort_keys=False)
            target.write("\n")
        self._register(name)
        return path

    def write_csv(
        self,
        name: str,
        fieldnames: Sequence[str],
        rows: Iterable[Mapping[str, object]],
    ) -> Path:
        path = self.directory / name
        with path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(
                target, fieldnames=list(fieldnames), lineterminator="\n"
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {k: ("" if row.get(k) is None else row.get(k)) for k in fieldnames}
                )
        self._register(name)
        return path

    # ----- ciclo de vida -----
    def _finalize(self, status: str, error: str | None) -> None:
        finished = _utc_now()
        artifacts = {
            name: {
                "bytes": (self.directory / name).stat().st_size,
                "sha256": sha256_file(self.directory / name),
            }
            for name in self._artifacts
            if (self.directory / name).exists()
        }
        manifest = {
            "run_id": self.run_id,
            "method": self._method,
            "label": self._label,
            "status": status,
            "error": error,
            "started_at_utc": self.started_at.isoformat(),
            "finished_at_utc": finished.isoformat(),
            "duration_seconds": round((finished - self.started_at).total_seconds(), 3),
            "command": sys.argv,
            "python": sys.version,
            "platform": platform.platform(),
            "artifacts": artifacts,
        }
        path = self.directory / "run_manifest.json"
        with path.open("w", encoding="utf-8", newline="\n") as target:
            json.dump(manifest, target, ensure_ascii=False, indent=2)
            target.write("\n")

    def __enter__(self) -> "RunRecorder":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc is None:
            self._finalize("completed", None)
        else:
            self._finalize("failed", f"{exc_type.__name__ if exc_type else ''}: {exc}")
