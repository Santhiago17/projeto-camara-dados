"""Extrai dados da API da Câmara e grava JSON Lines (local e, opcionalmente, no Volume).

Exemplos:
    python -m ingestao.extract partidos --upload
    python -m ingestao.extract deputados --legislatura 57 --upload
    python -m ingestao.extract despesas --ano 2024 --legislatura 57 --upload
"""
from __future__ import annotations

import argparse
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from ingestao.camara_api import CamaraAPI

RAIZ_LOCAL = Path("data/raw")


def gravar_jsonl(registros, destino: Path) -> int:
    destino.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with destino.open("w", encoding="utf-8") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def enviar_ao_volume(local: Path, catalogo: str, relativo: str) -> str:
    from databricks.sdk import WorkspaceClient

    destino = f"/Volumes/{catalogo}/bronze/raw/{relativo}"
    WorkspaceClient().files.upload(
        destino, io.BytesIO(local.read_bytes()), overwrite=True
    )
    return destino


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("entidade", choices=["partidos", "deputados", "despesas"])
    p.add_argument("--legislatura", type=int, default=57)
    p.add_argument("--ano", type=int, default=datetime.now().year)
    p.add_argument("--upload", action="store_true", help="envia ao Volume do Unity Catalog")
    args = p.parse_args()

    api = CamaraAPI()
    execucao = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if args.entidade == "partidos":
        registros, relativo = api.partidos(), f"partidos/{execucao}.jsonl"
    elif args.entidade == "deputados":
        registros, relativo = api.deputados(args.legislatura), f"deputados/{execucao}.jsonl"
    else:
        ids = [d["id"] for d in api.deputados(args.legislatura)]

        def todas():
            for i, dep_id in enumerate(ids, 1):
                print(f"  deputado {dep_id} ({i}/{len(ids)})")
                yield from api.despesas(dep_id, args.ano)

        registros, relativo = todas(), f"despesas/ano={args.ano}/{execucao}.jsonl"

    local = RAIZ_LOCAL / relativo
    n = gravar_jsonl(registros, local)
    print(f"{n} registros gravados em {local}")

    if args.upload:
        destino = enviar_ao_volume(local, os.environ.get("DATABRICKS_CATALOG", "camara"), relativo)
        print(f"enviado para {destino}")


if __name__ == "__main__":
    main()
