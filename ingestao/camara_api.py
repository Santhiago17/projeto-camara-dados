"""Cliente mínimo para a API de Dados Abertos da Câmara dos Deputados."""
from __future__ import annotations

import time
from collections.abc import Iterator

import requests

BASE_URL = "https://dadosabertos.camara.leg.br/api/v2"
ITENS_POR_PAGINA = 100
MAX_TENTATIVAS = 5


class CamaraAPI:
    def __init__(self, pausa_s: float = 0.1) -> None:
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        self.pausa_s = pausa_s  # gentileza com o servidor (rate limit informal)

    def _get(self, path: str, params: dict) -> dict:
        url = f"{BASE_URL}{path}"
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            try:
                resp = self.session.get(url, params=params, timeout=30)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {resp.status_code}", response=resp)
                resp.raise_for_status()
                time.sleep(self.pausa_s)
                return resp.json()
            except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
                if tentativa == MAX_TENTATIVAS:
                    raise
                time.sleep(2**tentativa)  # backoff exponencial
        raise RuntimeError("inalcançável")

    def paginar(self, path: str, params: dict | None = None) -> Iterator[dict]:
        """Itera sobre todos os registros de um endpoint paginado."""
        pagina = 1
        while True:
            corpo = self._get(
                path, {**(params or {}), "pagina": pagina, "itens": ITENS_POR_PAGINA}
            )
            yield from corpo.get("dados", [])
            tem_proxima = any(l.get("rel") == "next" for l in corpo.get("links", []))
            if not tem_proxima:
                return
            pagina += 1

    def partidos(self) -> Iterator[dict]:
        return self.paginar("/partidos")

    def deputados(self, legislatura: int) -> Iterator[dict]:
        """Listagem da API: repete o deputado a cada partido/status na legislatura."""
        return self.paginar("/deputados", {"idLegislatura": legislatura})

    def ids_deputados(self, legislatura: int) -> list[int]:
        """IDs únicos dos deputados da legislatura, na ordem da listagem."""
        return list(dict.fromkeys(d["id"] for d in self.deputados(legislatura)))

    def deputados_atuais(self, legislatura: int) -> Iterator[dict]:
        """Um registro por deputado, com nome, partido e UF do último status.

        Mantém o formato da listagem e copia só os campos necessários: o detalhe
        também traz dados pessoais (CPF, nascimento) que não devem ir para a bronze.
        """
        unicos = {d["id"]: d for d in self.deputados(legislatura)}
        for dep_id, registro in unicos.items():
            status = self._get(f"/deputados/{dep_id}", {})["dados"]["ultimoStatus"]
            yield {
                **registro,
                "nome": status["nome"],
                "siglaPartido": status["siglaPartido"],
                "uriPartido": status["uriPartido"],
                "siglaUf": status["siglaUf"],
            }

    def despesas(self, deputado_id: int, ano: int) -> Iterator[dict]:
        for d in self.paginar(f"/deputados/{deputado_id}/despesas", {"ano": ano}):
            yield {**d, "deputadoId": deputado_id}
