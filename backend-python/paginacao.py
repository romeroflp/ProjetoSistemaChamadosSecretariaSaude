import math
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel

T = TypeVar("T")


class Pagina(BaseModel, Generic[T]):
    """Formato da resposta das rotas paginadas."""
    itens: list[T]
    total: int      # quantos itens existem no total (todas as páginas)
    pagina: int     # página atual, começando em 1
    tamanho: int    # itens por página
    paginas: int    # quantas páginas existem


class ParamsPagina:
    """Lê ?pagina=2&tamanho=20 da URL e valida os limites."""

    def __init__(
        self,
        pagina: int = Query(1, ge=1, description="Número da página, começando em 1"),
        tamanho: int = Query(20, ge=1, le=100, description="Itens por página (máximo 100)"),
    ):
        self.pagina = pagina
        self.tamanho = tamanho

    @property
    def deslocamento(self) -> int:
        return (self.pagina - 1) * self.tamanho  # quantos itens pular


Paginacao = Annotated[ParamsPagina, Depends()]


def montar_pagina(itens: list, total: int, pag: ParamsPagina) -> dict:
    return {
        "itens": itens,
        "total": total,
        "pagina": pag.pagina,
        "tamanho": pag.tamanho,
        "paginas": math.ceil(total / pag.tamanho),
    }
