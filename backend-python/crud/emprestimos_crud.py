from database.connection import conectar, sql_paginacao


COLUNAS = """
    id,
    solicitante,
    data,
    inicio,
    fim,
    equipamentos,
    status,
    created_at,
    updated_at
"""


# ==========================================================
# ➕ CADASTRAR EMPRÉSTIMO
# ==========================================================

def criar_emprestimo(dados):
    conn = conectar()
    cursor = conn.cursor()

    try:

        sql = """
            INSERT INTO emprestimos (
                solicitante,
                data,
                inicio,
                fim,
                equipamentos,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """

        valores = (
            dados["solicitante"],
            dados["data"],
            dados["inicio"],
            dados["fim"],
            dados["equipamentos"],
            dados.get("status", "agendado")
        )

        cursor.execute(sql, valores)
        conn.commit()

        return cursor.lastrowid

    except Exception as e:

        conn.rollback()

        print(
            "❌ Erro ao cadastrar empréstimo:",
            e
        )

        return None

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 🔎 FILTROS (usados na listagem e na contagem)
# ==========================================================

def _filtros_emprestimos(status=None, solicitante=None, data_de=None, data_ate=None):
    condicoes = []
    valores = []

    if status:
        condicoes.append("status = ?")
        valores.append(status)

    if solicitante:
        condicoes.append("solicitante LIKE ?")
        valores.append(f"%{solicitante}%")

    if data_de:
        condicoes.append("data >= ?")
        valores.append(data_de)

    if data_ate:
        condicoes.append("data <= ?")
        valores.append(data_ate)

    where = ("WHERE " + " AND ".join(condicoes)) if condicoes else ""

    return where, valores


# ==========================================================
# 📋 LISTAR EMPRÉSTIMOS
# ==========================================================

def listar_emprestimos(status=None, solicitante=None, data_de=None, data_ate=None,
                       limite=None, deslocamento=0):
    conn = conectar()
    cursor = conn.cursor()

    where, valores = _filtros_emprestimos(status, solicitante, data_de, data_ate)

    paginacao, extra = sql_paginacao(limite, deslocamento)
    valores = valores + extra

    try:

        cursor.execute(f"""
            SELECT {COLUNAS}
            FROM emprestimos
            {where}
            ORDER BY data DESC, inicio DESC, id DESC
            {paginacao}
        """, tuple(valores))

        return cursor.fetchall()

    except Exception as e:

        print("❌ Erro ao listar empréstimos:", e)

        return []

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 🔢 CONTAR EMPRÉSTIMOS (mesmos filtros da listagem)
# ==========================================================

def contar_emprestimos(status=None, solicitante=None, data_de=None, data_ate=None):
    conn = conectar()
    cursor = conn.cursor()

    where, valores = _filtros_emprestimos(status, solicitante, data_de, data_ate)

    try:

        cursor.execute(
            f"SELECT COUNT(*) AS total FROM emprestimos {where}",
            tuple(valores)
        )

        return cursor.fetchone()["total"]

    except Exception as e:

        print("❌ Erro ao contar empréstimos:", e)

        return 0

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# 👁 BUSCAR EMPRÉSTIMO
# ==========================================================

def buscar_emprestimo(emprestimo_id):
    conn = conectar()
    cursor = conn.cursor()

    try:

        cursor.execute(f"""
            SELECT {COLUNAS}
            FROM emprestimos
            WHERE id = ?
        """, (emprestimo_id,))

        return cursor.fetchone()

    except Exception as e:

        print(
            "❌ Erro ao buscar empréstimo:",
            e
        )

        return None

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# ✏️ ATUALIZAR EMPRÉSTIMO
# ==========================================================

def atualizar_emprestimo(emprestimo_id, dados):

    if not dados:
        return 0

    campos = []
    valores = []

    campos_permitidos = {
        "solicitante",
        "data",
        "inicio",
        "fim",
        "equipamentos",
        "status"
    }

    for campo, valor in dados.items():

        if campo in campos_permitidos:

            campos.append(
                f"{campo} = ?"
            )

            valores.append(valor)

    if not campos:
        return 0

    conn = conectar()
    cursor = conn.cursor()

    try:

        sql = f"""
            UPDATE emprestimos
            SET {", ".join(campos)}
            WHERE id = ?
        """

        valores.append(emprestimo_id)

        cursor.execute(
            sql,
            tuple(valores)
        )

        conn.commit()

        return cursor.rowcount

    except Exception as e:

        conn.rollback()

        print(
            "❌ Erro ao atualizar empréstimo:",
            e
        )

        return 0

    finally:

        cursor.close()
        conn.close()


# ==========================================================
# ❌ DELETAR EMPRÉSTIMO
# ==========================================================

def deletar_emprestimo(emprestimo_id):
    conn = conectar()
    cursor = conn.cursor()

    try:

        cursor.execute(
            "DELETE FROM emprestimos WHERE id = ?",
            (emprestimo_id,)
        )

        conn.commit()

        return cursor.rowcount

    except Exception as e:

        conn.rollback()

        print("❌ Erro ao deletar empréstimo:", e)

        return 0

    finally:

        cursor.close()
        conn.close()
