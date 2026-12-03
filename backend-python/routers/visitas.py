from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from crud.visitas_crud import (
    atualizar_visita,
    buscar_visita,
    contar_visitas,
    criar_visita,
    deletar_visita,
    listar_visitas,
)
from paginacao import Pagina, Paginacao, montar_pagina
from schemas import Prioridade, StatusVisita, VisitaAtualizar, VisitaCriar, VisitaOut
from security import exigir_coordenador

# Visitas: só Coordenador ou acima. A trava vale para TODAS as rotas deste arquivo.
router = APIRouter(
    prefix="/visitas",
    tags=["Visitas"],
    dependencies=[Depends(exigir_coordenador)],
)

# Campos que não aceitam null numa atualização
OBRIGATORIOS = ("local", "data", "remarcado")


def _carregar(visita_id: int) -> dict:
    visita = buscar_visita(visita_id)
    if visita is None:
        raise HTTPException(status_code=404, detail="Visita não encontrada.")
    return visita


@router.post("", response_model=VisitaOut, status_code=201)
def criar(dados: VisitaCriar):
    novo_id = criar_visita(dados.model_dump(mode="json"))
    if novo_id is None:
        raise HTTPException(status_code=500, detail="Erro ao cadastrar visita.")
    return buscar_visita(novo_id)


@router.get("", response_model=Pagina[VisitaOut])
def listar(
    pag: Paginacao,
    status: StatusVisita | None = None,
    prioridade: Prioridade | None = None,
    remarcado: bool | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
):
    filtros = dict(
        status=status,
        prioridade=prioridade,
        remarcado=remarcado,
        data_de=data_de.isoformat() if data_de else None,
        data_ate=data_ate.isoformat() if data_ate else None,
    )
    itens = listar_visitas(**filtros, limite=pag.tamanho, deslocamento=pag.deslocamento)
    return montar_pagina(itens, contar_visitas(**filtros), pag)


@router.get("/{visita_id}", response_model=VisitaOut)
def buscar(visita_id: int):
    return _carregar(visita_id)


@router.patch("/{visita_id}", response_model=VisitaOut)
def atualizar(visita_id: int, dados: VisitaAtualizar):
    _carregar(visita_id)
    campos = dados.model_dump(exclude_unset=True, mode="json")

    if not campos:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

    nulos = [c for c in OBRIGATORIOS if c in campos and campos[c] is None]
    if nulos:
        raise HTTPException(status_code=422, detail=f"Estes campos não aceitam null: {', '.join(nulos)}.")

    if atualizar_visita(visita_id, campos) == 0:
        raise HTTPException(status_code=400, detail="Não foi possível atualizar a visita.")
    return buscar_visita(visita_id)


@router.delete("/{visita_id}", status_code=204)
def deletar(visita_id: int):
    _carregar(visita_id)
    deletar_visita(visita_id)
