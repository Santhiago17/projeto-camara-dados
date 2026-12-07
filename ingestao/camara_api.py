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
        return self.paginar("/deputados", {"idLegislatura": legislatura})

    def despesas(self, deputado_id: int, ano: int) -> Iterator[dict]:
        for d in self.paginar(f"/deputados/{deputado_id}/despesas", {"ano": ano}):
            yield {**d, "deputadoId": deputado_id}
