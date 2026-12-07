"""Carrega os arquivos do Volume nas tabelas Delta da camada bronze (COPY INTO).

COPY INTO é idempotente: arquivos já carregados são ignorados, então rodar duas
vezes não duplica dados. Cada linha ganha metadados de carga.

    python -m ingestao.load_bronze partidos deputados despesas
"""
from __future__ import annotations

import argparse
import os

from databricks import sql
from dotenv import load_dotenv

ENTIDADES = ("partidos", "deputados", "despesas")


def copy_into(cursor, catalogo: str, entidade: str) -> None:
    tabela = f"{catalogo}.bronze.{entidade}"
    origem = f"/Volumes/{catalogo}/bronze/raw/{entidade}/"
    # Tabela sem colunas: o schema é inferido e evolui (mergeSchema).
    cursor.execute(f"CREATE TABLE IF NOT EXISTS {tabela}")
    cursor.execute(
        f"""
        COPY INTO {tabela}
        FROM (
          SELECT *,
                 current_timestamp()   AS _ingested_at,
                 _metadata.file_path   AS _source_file
          FROM '{origem}'
        )
        FILEFORMAT = JSON
        FORMAT_OPTIONS ('mergeSchema' = 'true')
        COPY_OPTIONS  ('mergeSchema' = 'true')
        """
    )
    print(f"{tabela}: carga concluída")


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("entidades", nargs="+", choices=ENTIDADES)
    args = p.parse_args()
    catalogo = os.environ.get("DATABRICKS_CATALOG", "camara")

    with sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"].replace("https://", ""),
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as conn, conn.cursor() as cursor:
        for e in args.entidades:
            copy_into(cursor, catalogo, e)


if __name__ == "__main__":
    main()
