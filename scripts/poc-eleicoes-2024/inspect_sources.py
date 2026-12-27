#!/usr/bin/env python3
"""Baixa e inspeciona fontes oficiais do piloto eleitoral 2024.

Não transforma dados nem produz conclusões políticas. Arquivos brutos ficam fora do Git.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

SOURCES = {
    "ibge_municipios": "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
    "tse_candidaturas_2024": "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2024.zip",
    "tse_resultados_sp_2024": "https://cdn.tse.jus.br/estatistica/sead/odsele/relatorio_resultado_totalizacao/Relatorio_Resultado_Totalizacao_2024_SP.zip",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path, timeout: int = 90) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VERITAS-BRASIL-Research/0.1 (+https://github.com/vihisantos/VeritasBr)"},
    )
    temporary = destination.with_suffix(destination.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response, temporary.open("wb") as output:
            status = getattr(response, "status", 200)
            final_url = response.geturl()
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        temporary.replace(destination)
        return {
            "url": url,
            "final_url": final_url,
            "http_status": status,
            "bytes": size,
            "sha256": digest.hexdigest(),
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
            "path": str(destination),
        }
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def inspect_csv_member(archive: zipfile.ZipFile, member: str) -> dict:
    with archive.open(member) as raw:
        sample = raw.read(128 * 1024)
    encoding = "utf-8-sig"
    decoded = None
    for candidate in ("utf-8-sig", "latin-1"):
        try:
            decoded = sample.decode(candidate)
            encoding = candidate
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        raise UnicodeError(f"Não foi possível decodificar amostra: {member}")
    try:
        dialect = csv.Sniffer().sniff(decoded[:32 * 1024], delimiters=";,|\t")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";"
    reader = csv.reader(decoded.splitlines(), delimiter=delimiter)
    header = next(reader, [])
    first_row = next(reader, [])
    return {
        "member": member,
        "encoding_sample": encoding,
        "delimiter": "\\t" if delimiter == "\t" else delimiter,
        "column_count": len(header),
        "columns": header,
        "first_row_column_count": len(first_row),
        "header_matches_first_row_width": len(header) == len(first_row) if first_row else None,
    }


def inspect_zip(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        csv_members = [item for item in members if item.filename.lower().endswith(".csv")]
        samples = [inspect_csv_member(archive, item.filename) for item in csv_members[:8]]
        return {
            "archive": str(path),
            "member_count": len(members),
            "csv_member_count": len(csv_members),
            "members": [
                {"name": item.filename, "bytes": item.file_size, "compressed_bytes": item.compress_size}
                for item in members[:100]
            ],
            "csv_samples": samples,
            "truncated_member_listing": len(members) > 100,
            "truncated_csv_samples": len(csv_members) > 8,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw/eleicoes-2024"))
    parser.add_argument("--skip-tse", action="store_true", help="Baixa apenas a referência territorial do IBGE.")
    args = parser.parse_args()

    selected = ["ibge_municipios"]
    if not args.skip_tse:
        selected += ["tse_candidaturas_2024", "tse_resultados_sp_2024"]

    manifest = {
        "project": "VERITAS BRASIL",
        "pilot": "eleicoes_municipais_2024",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "sources": {},
        "notes": [
            "Dados brutos não são commitados no repositório.",
            "A coleta é somente leitura; nenhum dado é enviado aos órgãos de origem.",
            "O arquivo de candidaturas do TSE é nacional; o arquivo de resultados está limitado a SP nesta primeira inspeção.",
            "Cabeçalhos e layouts são descobertos dos arquivos recebidos, não presumidos pelo script.",
        ],
    }

    for name in selected:
        url = SOURCES[name]
        suffix = ".json" if name.startswith("ibge_") else ".zip"
        target = args.data_dir / f"{name}{suffix}"
        print(f"[download] {name}: {url}", flush=True)
        metadata = download(url, target)
        metadata["inspection"] = None
        if suffix == ".json":
            payload = json.loads(target.read_text(encoding="utf-8"))
            metadata["record_count"] = len(payload) if isinstance(payload, list) else None
            metadata["sample"] = payload[:2] if isinstance(payload, list) else None
        else:
            metadata["inspection"] = inspect_zip(target)
        manifest["sources"][name] = metadata
        print(f"[ok] {name}: {metadata['bytes']} bytes; sha256={metadata['sha256']}", flush=True)

    manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
    manifest_path = args.data_dir / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Manifesto: {manifest_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        print(f"Falha na prova de conceito: {error}", file=sys.stderr)
        raise SystemExit(1)
