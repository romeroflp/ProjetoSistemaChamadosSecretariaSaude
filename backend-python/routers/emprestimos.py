from datetime import date

from fastapi import APIRouter, HTTPException

from crud.emprestimos_crud import (
    atualizar_emprestimo,
    buscar_emprestimo,
    contar_emprestimos,
    criar_emprestimo,
    deletar_emprestimo,
    listar_emprestimos,
)
from paginacao import Pagina, Paginacao, montar_pagina
from schemas import EmprestimoAtualizar, EmprestimoCriar, EmprestimoOut, StatusEmprestimo
from security import UsuarioLogado

# Empréstimos: todos os perfis logados têm acesso
router = APIRouter(prefix="/emprestimos", tags=["Empréstimos"])

# Campos que não aceitam null numa atualização
OBRIGATORIOS = ("solicitante", "data", "inicio", "fim", "equipamentos", "status")


def _carregar(emprestimo_id: int) -> dict:
    emprestimo = buscar_emprestimo(emprestimo_id)
    if emprestimo is None:
        raise HTTPException(status_code=404, detail="Empréstimo não encontrado.")
    return emprestimo


@router.post("", response_model=EmprestimoOut, status_code=201)
def criar(dados: EmprestimoCriar, usuario: UsuarioLogado):
    campos = dados.model_dump(mode="json")
    if not campos["solicitante"]:
        campos["solicitante"] = usuario["nome_completo"]  # padrão: quem está logado
    novo_id = criar_emprestimo(campos)
    if novo_id is None:
        raise HTTPException(status_code=500, detail="Erro ao cadastrar empréstimo.")
    return buscar_emprestimo(novo_id)


@router.get("", response_model=Pagina[EmprestimoOut])
def listar(
    _: UsuarioLogado,
    pag: Paginacao,
    status: StatusEmprestimo | None = None,
    solicitante: str | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
):
    filtros = dict(
        status=status,
        solicitante=solicitante,
        data_de=data_de.isoformat() if data_de else None,
        data_ate=data_ate.isoformat() if data_ate else None,
    )
    itens = listar_emprestimos(**filtros, limite=pag.tamanho, deslocamento=pag.deslocamento)
    return montar_pagina(itens, contar_emprestimos(**filtros), pag)


@router.get("/{emprestimo_id}", response_model=EmprestimoOut)
def buscar(emprestimo_id: int, _: UsuarioLogado):
    return _carregar(emprestimo_id)


@router.patch("/{emprestimo_id}", response_model=EmprestimoOut)
def atualizar(emprestimo_id: int, dados: EmprestimoAtualizar, _: UsuarioLogado):
    atual = _carregar(emprestimo_id)
    campos = dados.model_dump(exclude_unset=True, mode="json")

    if not campos:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

    nulos = [c for c in OBRIGATORIOS if c in campos and campos[c] is None]
    if nulos:
        raise HTTPException(status_code=422, detail=f"Estes campos não aceitam null: {', '.join(nulos)}.")

    # O fim precisa continuar depois do início, mesmo quando só um dos dois foi enviado
    inicio = campos.get("inicio", atual["inicio"])
    fim = campos.get("fim", atual["fim"])
    if fim <= inicio:
        raise HTTPException(status_code=422, detail="O horário de fim deve ser depois do início.")

    if atualizar_emprestimo(emprestimo_id, campos) == 0:
        raise HTTPException(status_code=400, detail="Não foi possível atualizar o empréstimo.")
    return buscar_emprestimo(emprestimo_id)


@router.delete("/{emprestimo_id}", status_code=204)
def deletar(emprestimo_id: int, _: UsuarioLogado):
    _carregar(emprestimo_id)
    deletar_emprestimo(emprestimo_id)
