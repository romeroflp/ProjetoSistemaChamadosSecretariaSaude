from database.connection import conectar, sql_paginacao


# COALESCE: linhas antigas podem ter remarcado = NULL; aqui isso vira 0
COLUNAS = """
    id,
    local,
    data,
    horario,
    problema,
    observacoes,
    COALESCE(remarcado, 0) AS remarcado,
    motivo_remarcacao,
    relatorio,
    status,
    prioridade,
    created_at,
    updated_at
"""


# ==========================================================
# ➕ CADASTRAR VISITA
# ==========================================================

def criar_visita(dados):
    conn = conectar()
    cursor = conn.cursor()

    try:

        sql = """
            INSERT INTO visitas (
                local,
                data,
                horario,
                problema,
                observacoes,
                status,
                prioridade
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """

        valores = (
            dados["local"],
            dados["data"],
            dados.get("horario"),
            dados.get("problema"),
            dados.get("observacoes"),
            dados.get("status", "pendente"),
            dados.get("prioridade", "normal")
        )

        cursor.execute(sql, valores)
        conn.commit()

        return cursor.lastrowid

    except Exception as e:

        conn.rollback()

        print(
            "❌ Erro ao cadastrar visita:",
            e
        )

        return None

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 🔎 FILTROS (usados na listagem e na contagem)
# ==========================================================

def _filtros_visitas(status=None, prioridade=None, remarcado=None, data_de=None, data_ate=None):
    condicoes = []
    valores = []

    if status:
        condicoes.append("status = ?")
        valores.append(status)

    if prioridade:
        condicoes.append("prioridade = ?")
        valores.append(prioridade)

    if remarcado is not None:
        condicoes.append("COALESCE(remarcado, 0) = ?")
        valores.append(1 if remarcado else 0)

    if data_de:
        condicoes.append("data >= ?")
        valores.append(data_de)

    if data_ate:
        condicoes.append("data <= ?")
        valores.append(data_ate)

    where = ("WHERE " + " AND ".join(condicoes)) if condicoes else ""

    return where, valores


# ==========================================================
# 📋 LISTAR VISITAS
# ==========================================================

def listar_visitas(status=None, prioridade=None, remarcado=None, data_de=None, data_ate=None,
                   limite=None, deslocamento=0):
    conn = conectar()
    cursor = conn.cursor()

    where, valores = _filtros_visitas(status, prioridade, remarcado, data_de, data_ate)

    paginacao, extra = sql_paginacao(limite, deslocamento)
    valores = valores + extra

    try:

        cursor.execute(f"""
            SELECT {COLUNAS}
            FROM visitas
            {where}
            ORDER BY data DESC, horario DESC, id DESC
            {paginacao}
        """, tuple(valores))

        return cursor.fetchall()

    except Exception as e:

        print("❌ Erro ao listar visitas:", e)

        return []

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 🔢 CONTAR VISITAS (mesmos filtros da listagem)
# ==========================================================

def contar_visitas(status=None, prioridade=None, remarcado=None, data_de=None, data_ate=None):
    conn = conectar()
    cursor = conn.cursor()

    where, valores = _filtros_visitas(status, prioridade, remarcado, data_de, data_ate)

    try:

        cursor.execute(
            f"SELECT COUNT(*) AS total FROM visitas {where}",
            tuple(valores)
        )

        return cursor.fetchone()["total"]

    except Exception as e:

        print("❌ Erro ao contar visitas:", e)

        return 0

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 👁 BUSCAR VISITA
# ==========================================================

def buscar_visita(visita_id):
    conn = conectar()
    cursor = conn.cursor()

    try:

        cursor.execute(f"""
            SELECT {COLUNAS}
            FROM visitas
            WHERE id = ?
        """, (visita_id,))

        return cursor.fetchone()

    except Exception as e:

        print(
            "❌ Erro ao buscar visita:",
            e
        )

        return None

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# ✏️ ATUALIZAR VISITA
# ==========================================================

def atualizar_visita(visita_id, dados):

    if not dados:
        return 0

    campos = []
    valores = []

    campos_permitidos = {
        "local",
        "data",
        "horario",
        "problema",
        "observacoes",
        "remarcado",
        "motivo_remarcacao",
        "relatorio",
        "status",
        "prioridade"
    }

    for campo, valor in dados.items():

        if campo in campos_permitidos:

            campos.append(
                f"{campo} = ?"
            )

            # remarcado é guardado como 0 ou 1
            if campo == "remarcado":
                valor = 1 if valor else 0

            valores.append(valor)

    if not campos:
        return 0

    conn = conectar()
    cursor = conn.cursor()

    try:

        sql = f"""
            UPDATE visitas
            SET {", ".join(campos)}
            WHERE id = ?
        """

        valores.append(visita_id)

        cursor.execute(
            sql,
            tuple(valores)
        )

        conn.commit()

        return cursor.rowcount

    except Exception as e:

        conn.rollback()

        print(
            "❌ Erro ao atualizar visita:",
            e
        )

        return 0

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# ❌ DELETAR VISITA
# ==========================================================

def deletar_visita(visita_id):
    conn = conectar()
    cursor = conn.cursor()

    try:

        cursor.execute(
            "DELETE FROM visitas WHERE id = ?",
            (visita_id,)
        )

        conn.commit()

        return cursor.rowcount

    except Exception as e:

        conn.rollback()

        print("❌ Erro ao deletar visita:", e)

        return 0

    finally:

        cursor.close()
        conn.close()
