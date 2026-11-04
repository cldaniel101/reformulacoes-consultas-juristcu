"""Baixa os CSVs do JurisTCU e registra sua proveniência.

O script usa apenas a biblioteca padrão do Python. A revisão solicitada é
resolvida para um commit imutável do repositório no Hugging Face antes do
download. Os arquivos são gravados primeiro com a extensão ``.part`` para
evitar que uma interrupção deixe um CSV aparentemente completo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO


REPOSITORY_ID = "LeandroRibeiro/JurisTCU"
FILES = ("doc.csv", "query.csv", "qrel.csv")
USER_AGENT = "robustez-recuperacao-ptbr/1.0"


def repository_root() -> Path:
    return Path(__file__).resolve().parents[1]


def request_json(url: str) -> dict[str, object]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def resolve_revision(requested_revision: str) -> str:
    encoded_revision = urllib.parse.quote(requested_revision, safe="")
    api_url = (
        f"https://huggingface.co/api/datasets/{REPOSITORY_ID}"
        f"/revision/{encoded_revision}"
    )
    metadata = request_json(api_url)
    revision = metadata.get("sha")
    if not isinstance(revision, str) or len(revision) != 40:
        raise RuntimeError("A API do Hugging Face não retornou um commit válido.")
    return revision


def copy_and_hash(source: BinaryIO, destination: BinaryIO) -> tuple[int, str]:
    digest = hashlib.sha256()
    total_bytes = 0
    while chunk := source.read(1024 * 1024):
        destination.write(chunk)
        digest.update(chunk)
        total_bytes += len(chunk)
    return total_bytes, digest.hexdigest()


def download_file(url: str, destination: Path, force: bool) -> dict[str, object]:
    if destination.exists() and not force:
        raise FileExistsError(
            f"{destination} já existe; use --force para substituí-lo."
        )

    temporary = destination.with_name(f"{destination.name}.part")
    temporary.unlink(missing_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with temporary.open("wb") as output:
                size, sha256 = copy_and_hash(response, output)
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return {"bytes": size, "sha256": sha256, "url": url}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Baixa uma revisão identificável dos CSVs do JurisTCU."
    )
    parser.add_argument(
        "--revision",
        default="main",
        help="Branch, tag ou commit a resolver antes do download (padrão: main).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repository_root() / "data" / "raw",
        help="Diretório de destino (padrão: data/raw no repositório).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Substitui CSVs e manifesto existentes.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir: Path = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        resolved_revision = resolve_revision(args.revision)
        print(f"Revisão resolvida: {resolved_revision}")

        file_metadata: dict[str, dict[str, object]] = {}
        for filename in FILES:
            encoded_filename = urllib.parse.quote(filename)
            url = (
                f"https://huggingface.co/datasets/{REPOSITORY_ID}"
                f"/resolve/{resolved_revision}/{encoded_filename}"
            )
            print(f"Baixando {filename}...")
            file_metadata[filename] = download_file(
                url, output_dir / filename, args.force
            )

        manifest = {
            "dataset": REPOSITORY_ID,
            "requested_revision": args.revision,
            "resolved_revision": resolved_revision,
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "files": file_metadata,
        }
        manifest_path = output_dir / "juristcu-manifest.json"
        if manifest_path.exists() and not args.force:
            raise FileExistsError(
                f"{manifest_path} já existe; use --force para substituí-lo."
            )
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Manifesto gravado em {manifest_path}")
        return 0
    except (OSError, RuntimeError, urllib.error.URLError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
