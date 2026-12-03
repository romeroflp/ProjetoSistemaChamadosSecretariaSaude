# Documentação da API de Chamados

*Referência dos endpoints do backend-python (FastAPI + SQLite).*

## 1. Visão geral

| Item | Valor |
| --- | --- |
| URL base (local) | `http://localhost:8000` |
| URL base (túnel) | `https://SEU-DOMINIO.ngrok-free.app` |
| Formato | JSON (o login usa formulário) |
| Autenticação | Token JWT no header `Authorization: Bearer <token>` |
| Validade do token | 5 horas |
| Datas | ISO 8601 em UTC, com `Z` no final (ex.: `2026-11-13T14:20:05Z`) |
| Documentação interativa | `/docs` (Swagger UI) e `/redoc` |
| Esquema OpenAPI | `/openapi.json` |

Se você chamar a API pelo ngrok e receber uma página HTML de aviso em vez de JSON, envie o header `ngrok-skip-browser-warning: 1`.

## 2. Autenticação

1. Faça login em `POST /auth/token` com `username` e `password` (formulário). A resposta traz o `access_token`.
2. Envie o token em todas as chamadas protegidas:

```
Authorization: Bearer eyJhbGciOi...
```

3. Depois de 5 horas o token expira e a API responde 401. Faça login de novo.

Um usuário marcado como `inativo` não consegue logar, e os tokens que ele já tinha deixam de valer imediatamente.

## 3. Convenções

### 3.1 Formato de erro

Erros comuns vêm como `{"detail": "mensagem"}`. Erros de validação (422) trazem uma lista indicando o campo:

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "assunto"],
      "msg": "Field required"
    }
  ]
}
```

### 3.2 Códigos de status

| Código | Significado | Quando ocorre |
| --- | --- | --- |
| 200 | OK | consultas e atualizações |
| 201 | Criado | POST que cria registro |
| 204 | Sem conteúdo | exclusão de usuário |
| 400 | Pedido inválido | nenhum campo para atualizar, senha atual errada, excluir a própria conta |
| 401 | Não autenticado | sem token, token inválido ou expirado, usuário inativo, login errado |
| 403 | Sem permissão | perfil sem acesso à rota |
| 404 | Não encontrado | recurso inexistente, ou chamado de outra pessoa |
| 409 | Conflito | usuário duplicado, cancelar chamado concluído ou já cancelado, excluir usuário com vínculos |
| 422 | Dados inválidos | campo faltando, fora do formato ou valor fora da lista |
| 500 | Erro interno | falha ao gravar no banco (veja o terminal da API) |

### 3.3 Limites dos campos

| Campo | Regra |
| --- | --- |
| `senha`, `nova_senha` | de 8 caracteres até 72 bytes |
| `usuario` | de 3 a 50 caracteres, único |
| `nome_completo` | de 1 a 120 caracteres |
| `setor` | até 80 caracteres |
| `assunto` | de 1 a 150 caracteres |
| `descricao`, `resposta`, `equipamentos` | mínimo de 1 caractere |
| `solicitante` (empréstimo) | de 1 a 150 caracteres |
| `local` (visita) | de 1 a 255 caracteres |
| `data` | formato `AAAA-MM-DD` |
| `inicio`, `fim` (empréstimo) | formato `HH:MM`, de 00:00 a 23:59; o fim deve ser depois do início |
| `horario` (visita) | `HH:MM` (devolvido como `HH:MM:SS`) |

### 3.4 Paginação

As listas de usuários, chamados, respostas, empréstimos e visitas são paginadas. Os parâmetros vão na URL:

| Parâmetro | Padrão | Regra |
| --- | --- | --- |
| `pagina` | 1 | número da página, a partir de 1 |
| `tamanho` | 20 | itens por página, de 1 a 100 |

A resposta deixa de ser uma lista e vira um objeto:

```json
{
  "itens": [],
  "total": 26,
  "pagina": 1,
  "tamanho": 10,
  "paginas": 3
}
```

`total` conta todos os itens que o usuário pode ver, já com os filtros aplicados. Uma página além do fim devolve `itens` vazio. `pagina=0` ou `tamanho` acima de 100 respondem 422.

## 4. Perfis e permissões

A API vem com quatro perfis, do menor para o maior poder: **Usuário**, **Coordenador**, **Técnico** e **Administrador**. As visitas são de Coordenador para cima. São chamados de **atendentes** o Administrador e o Técnico (definido em `PERFIS_ATENDENTES`, no `config.py`); o Coordenador não é atendente.

| Ação | Usuário | Coordenador | Técnico | Administrador |
| --- | --- | --- | --- | --- |
| Login, `/auth/me`, alterar a própria senha | sim | sim | sim | sim |
| Abrir chamado | sim | sim | sim | sim |
| Listar e ver chamados | só os seus | só os seus | todos | todos |
| Ver e enviar respostas | só nos seus chamados | só nos seus chamados | todos | todos |
| Editar chamado, mudar status, cancelar | não | não | sim | sim |
| Empréstimos (todas as rotas) | sim | sim | sim | sim |
| Visitas (todas as rotas) | não | sim | sim | sim |
| Ver o próprio usuário (`GET /usuarios/{id}`) | sim | sim | sim | sim |
| Gerenciar usuários e listar perfis | não | não | não | sim |

Um chamado que o usuário não pode ver responde **404**, e não 403, para não revelar que ele existe.

Para criar um Coordenador, use `POST /usuarios` com o `tipo` do perfil `Coordenador` (veja os ids em `GET /usuarios/perfis`), ou promova alguém com `PATCH /usuarios/{id}`. A mudança vale na hora, sem a pessoa precisar entrar de novo.

## 5. Endpoints

### 5.1 Saúde

#### GET /health

**Acesso:** público.

Verifica se a API está de pé.

```json
{ "status": "ok" }
```

### 5.2 Autenticação

#### POST /auth/token

**Acesso:** público.

Faz o login. O corpo é um **formulário** (`application/x-www-form-urlencoded`), não JSON.

| Campo | Descrição |
| --- | --- |
| `username` | nome de usuário |
| `password` | senha |

**Resposta 200:**

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer"
}
```

**Erros:** 401 `Usuário ou senha incorretos` (inclui usuário inativo), 422 campos ausentes.

```bash
curl -X POST https://SEU-DOMINIO.ngrok-free.app/auth/token \
  -d "username=admin&password=SUA_SENHA"
```

#### GET /auth/me

**Acesso:** logado.

Devolve os dados do usuário logado e os menus do perfil, para o front montar a tela.

```json
{
  "id": 1,
  "nome_completo": "Administrador",
  "usuario": "admin",
  "setor": "TI",
  "status": "ativo",
  "tipo": 1,
  "perfil": "Administrador",
  "menus": ["chamados", "emprestimos", "visitas", "usuarios"],
  "submenus": []
}
```

#### POST /auth/alterar-senha

**Acesso:** logado.

```json
{
  "senha_atual": "senha12345",
  "nova_senha": "novasenha123"
}
```

**Resposta 200:** `{"mensagem": "Senha alterada com sucesso!"}`

**Erros:** 400 `A senha atual está incorreta.`, 422 nova senha fora das regras.

#### POST /auth/registro (opcional)

**Acesso:** público, **só existe se você aplicou o auto-cadastro**, e só funciona com `REGISTRO_ABERTO=true`.

A pessoa se cadastra sempre com o perfil `Usuário`. Ela não escolhe o perfil nem o status. Com `REGISTRO_STATUS=inativo`, a conta espera um administrador liberar.

```json
{
  "nome_completo": "Carla Dias",
  "usuario": "carla",
  "senha": "senha12345",
  "setor": "RH"
}
```

**Respostas:** 201 com uma `mensagem`, 403 auto-cadastro desativado, 409 usuário já existe, 422 dados inválidos.

### 5.3 Usuários

#### POST /usuarios

**Acesso:** administrador.

Cria um usuário.

```json
{
  "nome_completo": "Ana Souza",
  "usuario": "ana",
  "senha": "senha12345",
  "setor": "Financeiro",
  "status": "ativo",
  "tipo": 3
}
```

`status` é opcional (padrão `ativo`). `tipo` é o id do perfil (consulte `GET /usuarios/perfis`).

**Respostas:** 201 com o usuário criado, 409 `Nome de usuário já está em uso.`, 422 `Perfil (tipo) inexistente.` ou dados inválidos, 403 sem permissão.

#### GET /usuarios

**Acesso:** administrador.

Lista paginada (veja 3.4) dos usuários, ordenados por nome. Parâmetros opcionais: `apenas_ativos=true` (padrão `false`), `pagina` e `tamanho`.

#### GET /usuarios/perfis

**Acesso:** administrador.

Lista os perfis ativos, para preencher o campo `tipo`.

```json
[
  { "id": 1, "nome": "Administrador" },
  { "id": 4, "nome": "Coordenador" },
  { "id": 2, "nome": "Técnico" },
  { "id": 3, "nome": "Usuário" }
]
```

A lista vem em ordem alfabética, e os ids podem variar de um banco para outro: use sempre os que a API devolver.

#### GET /usuarios/{usuario\_id}

**Acesso:** administrador, ou o próprio usuário.

**Erros:** 403 `Sem permissão.`, 404 `Usuário não encontrado.`

#### PATCH /usuarios/{usuario\_id}

**Acesso:** administrador.

Atualiza só os campos enviados: `nome_completo`, `usuario`, `setor`, `status`, `tipo`.

```json
{ "status": "inativo" }
```

**Erros:** 400 `Nenhum campo para atualizar.`, 404, 409 `Nome de usuário já está em uso.`, 422 perfil inexistente.

#### DELETE /usuarios/{usuario\_id}

**Acesso:** administrador.

**Resposta 204** sem corpo.

**Erros:** 400 `Você não pode excluir a própria conta.`, 404, 409 quando o usuário já tem chamados ou respostas. Nesse caso, marque-o como `inativo` com o `PATCH`.

### 5.4 Chamados

#### POST /chamados

**Acesso:** logado.

Abre um chamado. O solicitante é o usuário logado e o status inicial é `aberto`.

```json
{
  "assunto": "PC lento",
  "descricao": "Demora para ligar",
  "prioridade": "alta"
}
```

`prioridade` é opcional (padrão `normal`).

**Resposta 201:**

```json
{
  "id": 12,
  "solicitante_id": 3,
  "solicitante": "Ana Souza",
  "usuario": "ana",
  "setor": "Financeiro",
  "perfil": "Usuário",
  "assunto": "PC lento",
  "descricao": "Demora para ligar",
  "prioridade": "alta",
  "status": "aberto",
  "created_at": "2026-11-13T14:20:05Z",
  "updated_at": "2026-11-13T14:20:05Z"
}
```

#### GET /chamados

**Acesso:** logado.

Lista paginada (veja 3.4) dos chamados, do mais novo para o mais antigo. Atendentes (Técnico e Administrador) veem todos; os demais, só os seus. Parâmetros opcionais: `status` (um dos valores da seção 6.2), `pagina` e `tamanho`, por exemplo `GET /chamados?status=aberto&pagina=2`.

#### GET /chamados/{chamado\_id}

**Acesso:** dono do chamado ou atendente.

**Erro:** 404 `Chamado não encontrado.`

#### PATCH /chamados/{chamado\_id}

**Acesso:** atendente (Administrador ou Técnico).

Edita só os campos enviados: `assunto`, `descricao`, `prioridade`.

```json
{ "prioridade": "urgente" }
```

**Erros:** 400 `Nenhum campo para atualizar.`, 403, 404, 422.

#### PATCH /chamados/{chamado\_id}/status

**Acesso:** atendente.

```json
{ "status": "em_andamento" }
```

**Erros:** 403, 404, 422 (status fora da lista).

#### POST /chamados/{chamado\_id}/cancelar

**Acesso:** atendente.

Muda o status para `cancelado`, sem corpo.

**Erros:** 403, 404, 409 `Chamados concluídos ou já cancelados não podem ser cancelados.`

### 5.5 Respostas

As respostas formam a conversa dentro de um chamado. Não é possível editar nem apagar uma resposta, e responder **não** muda o status do chamado.

#### GET /chamados/{chamado\_id}/respostas

**Acesso:** dono do chamado ou atendente.

Lista paginada (veja 3.4) das respostas, da mais antiga para a mais nova. Aceita `pagina` e `tamanho`.

#### POST /chamados/{chamado\_id}/respostas

**Acesso:** dono do chamado ou atendente.

```json
{ "resposta": "Vou verificar o disco." }
```

**Resposta 201:**

```json
{
  "id": 7,
  "chamado_id": 12,
  "usuario_id": 2,
  "usuario": "Carlos Lima",
  "login": "tec",
  "setor": "TI",
  "perfil": "Técnico",
  "resposta": "Vou verificar o disco.",
  "created_at": "2026-11-13T14:35:10Z",
  "updated_at": "2026-11-13T14:35:10Z"
}
```

**Erros:** 404 se o chamado não existe ou não é seu, 422 resposta vazia.

#### GET /chamados/{chamado\_id}/respostas/{resposta\_id}

**Acesso:** dono do chamado ou atendente.

**Erro:** 404 `Resposta não encontrada.` (inclui o caso de a resposta ser de outro chamado).

### 5.6 Empréstimos

Todos os perfis logados têm acesso a todas as rotas deste grupo. Os horários `inicio` e `fim` seguem o formato `HH:MM`, e o fim precisa ser depois do início.

#### POST /emprestimos

**Acesso:** logado.

Cria um empréstimo. Se `solicitante` vier vazio, a API usa o nome completo de quem está logado.

```json
{
  "solicitante": "Maria Souza",
  "data": "2026-12-10",
  "inicio": "09:00",
  "fim": "11:30",
  "equipamentos": "Notebook Dell e projetor",
  "status": "agendado"
}
```

`solicitante` e `status` são opcionais (o padrão de `status` é `agendado`).

**Resposta 201:**

```json
{
  "id": 5,
  "solicitante": "Maria Souza",
  "data": "2026-12-10",
  "inicio": "09:00",
  "fim": "11:30",
  "equipamentos": "Notebook Dell e projetor",
  "status": "agendado",
  "created_at": "2026-12-03T14:20:05Z",
  "updated_at": "2026-12-03T14:20:05Z"
}
```

**Erros:** 422 horário fora do formato, fim antes do início, data inválida, `equipamentos` vazio ou status fora da lista.

#### GET /emprestimos

**Acesso:** logado.

Lista paginada (veja 3.4), da data mais recente para a mais antiga. Parâmetros opcionais:

| Parâmetro | Descrição |
| --- | --- |
| `status` | um dos valores da seção 6.2 |
| `solicitante` | busca parcial pelo nome |
| `data_de`, `data_ate` | período em `AAAA-MM-DD`, com as duas pontas incluídas |
| `pagina`, `tamanho` | paginação |

#### GET /emprestimos/{emprestimo\_id}

**Acesso:** logado.

**Erro:** 404 `Empréstimo não encontrado.`

#### PATCH /emprestimos/{emprestimo\_id}

**Acesso:** logado.

Atualiza só os campos enviados: `solicitante`, `data`, `inicio`, `fim`, `equipamentos` e `status`. Nenhum deles aceita `null`.

```json
{ "status": "emprestado" }
```

**Erros:** 400 `Nenhum campo para atualizar.`, 404, 422 (inclui fim antes do início, mesmo quando só um dos dois foi enviado).

#### DELETE /emprestimos/{emprestimo\_id}

**Acesso:** logado.

**Resposta 204** sem corpo.

**Erro:** 404 `Empréstimo não encontrado.`

### 5.7 Visitas

Acesso restrito a **Coordenador, Técnico e Administrador**. Quem tem outro perfil recebe **403** em todas as rotas deste grupo, mesmo em um id que não existe.

#### POST /visitas

**Acesso:** coordenador ou acima.

```json
{
  "local": "Prefeitura - Sala 2",
  "data": "2026-12-12",
  "horario": "14:30",
  "problema": "Impressora sem conexão",
  "observacoes": "Levar cabo de rede",
  "prioridade": "alta",
  "status": "pendente"
}
```

Só `local` e `data` são obrigatórios. `prioridade` tem padrão `normal` e `status` tem padrão `pendente`. O `horario` é aceito como `HH:MM` e devolvido como `HH:MM:SS`.

**Resposta 201:**

```json
{
  "id": 3,
  "local": "Prefeitura - Sala 2",
  "data": "2026-12-12",
  "horario": "14:30:00",
  "problema": "Impressora sem conexão",
  "observacoes": "Levar cabo de rede",
  "remarcado": false,
  "motivo_remarcacao": null,
  "relatorio": null,
  "status": "pendente",
  "prioridade": "alta",
  "created_at": "2026-12-03T14:25:40Z",
  "updated_at": "2026-12-03T14:25:40Z"
}
```

**Erros:** 403, 422 (horário inválido, prioridade ou status fora da lista, `local` vazio ou `data` ausente).

#### GET /visitas

**Acesso:** coordenador ou acima.

Lista paginada (veja 3.4), da data mais recente para a mais antiga. Parâmetros opcionais:

| Parâmetro | Descrição |
| --- | --- |
| `status` | um dos valores da seção 6.2 |
| `prioridade` | um dos valores da seção 6.2 |
| `remarcado` | `true` ou `false` |
| `data_de`, `data_ate` | período em `AAAA-MM-DD`, com as duas pontas incluídas |
| `pagina`, `tamanho` | paginação |

#### GET /visitas/{visita\_id}

**Acesso:** coordenador ou acima.

**Erros:** 403, 404 `Visita não encontrada.`

#### PATCH /visitas/{visita\_id}

**Acesso:** coordenador ou acima.

Atualiza só os campos enviados: `local`, `data`, `horario`, `problema`, `observacoes`, `remarcado`, `motivo_remarcacao`, `relatorio`, `status` e `prioridade`. `local`, `data` e `remarcado` não aceitam `null`; nos demais campos, `null` limpa o valor.

Remarcar uma visita:

```json
{
  "remarcado": true,
  "motivo_remarcacao": "Cliente ausente",
  "data": "2026-12-20",
  "horario": "09:00"
}
```

Registrar o relatório e concluir:

```json
{
  "relatorio": "Cabo trocado, impressora funcionando.",
  "status": "concluida"
}
```

**Erros:** 400 `Nenhum campo para atualizar.`, 403, 404, 422.

#### DELETE /visitas/{visita\_id}

**Acesso:** coordenador ou acima.

**Resposta 204** sem corpo.

**Erros:** 403, 404 `Visita não encontrada.`

## 6. Modelos de dados

### 6.1 Objetos

**Usuário**

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | identificador |
| `nome_completo` | texto | nome |
| `usuario` | texto | nome de login, único |
| `setor` | texto | setor da pessoa |
| `status` | texto | `ativo` ou `inativo` |
| `tipo` | inteiro | id do perfil |
| `perfil` | texto | nome do perfil |

A senha nunca é devolvida. Ela fica guardada como hash bcrypt.

**Chamado**

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | identificador |
| `solicitante_id` | inteiro | id de quem abriu |
| `solicitante` | texto | nome completo de quem abriu |
| `usuario` | texto | login de quem abriu |
| `setor` | texto | setor de quem abriu |
| `perfil` | texto | perfil de quem abriu |
| `assunto` | texto | título do chamado |
| `descricao` | texto | detalhes |
| `prioridade` | texto | veja 6.2 |
| `status` | texto | veja 6.2 |
| `created_at` | data e hora | criação, em UTC |
| `updated_at` | data e hora | última alteração, em UTC |

**Resposta**

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | identificador |
| `chamado_id` | inteiro | chamado a que pertence |
| `usuario_id` | inteiro | id de quem escreveu |
| `usuario` | texto | nome completo de quem escreveu |
| `login` | texto | login de quem escreveu |
| `setor` | texto | setor de quem escreveu |
| `perfil` | texto | perfil de quem escreveu |
| `resposta` | texto | conteúdo |
| `created_at` | data e hora | criação, em UTC |
| `updated_at` | data e hora | última alteração, em UTC |

**Empréstimo**

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | identificador |
| `solicitante` | texto | quem pediu o equipamento (texto livre) |
| `data` | data | dia do empréstimo (`AAAA-MM-DD`) |
| `inicio` | texto | horário de início (`HH:MM`) |
| `fim` | texto | horário de fim (`HH:MM`) |
| `equipamentos` | texto | equipamentos emprestados |
| `status` | texto | veja 6.2 |
| `created_at` | data e hora | criação, em UTC |
| `updated_at` | data e hora | última alteração, em UTC |

**Visita**

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | inteiro | identificador |
| `local` | texto | onde será a visita |
| `data` | data | dia da visita (`AAAA-MM-DD`) |
| `horario` | hora | horário (`HH:MM:SS`), pode ser nulo |
| `problema` | texto | problema a resolver, pode ser nulo |
| `observacoes` | texto | observações, pode ser nulo |
| `remarcado` | verdadeiro ou falso | se a visita foi remarcada |
| `motivo_remarcacao` | texto | motivo da remarcação, pode ser nulo |
| `relatorio` | texto | relatório da visita, pode ser nulo |
| `status` | texto | veja 6.2 |
| `prioridade` | texto | veja 6.2 |
| `created_at` | data e hora | criação, em UTC |
| `updated_at` | data e hora | última alteração, em UTC |

### 6.2 Valores aceitos

| Campo | Valores |
| --- | --- |
| `prioridade` (chamado e visita) | `baixa`, `normal`, `alta`, `urgente` |
| `status` do chamado | `aberto`, `em_andamento`, `pausado`, `concluido`, `cancelado` |
| `status` do empréstimo | `agendado`, `emprestado`, `devolvido`, `cancelado` (padrão `agendado`) |
| `status` da visita | `pendente`, `em_andamento`, `concluida`, `cancelada`, `agendada` (padrão `pendente`) |
| `status` do usuário | `ativo`, `inativo` |

Para aceitar outras prioridades ou status, edite as listas `Prioridade`, `StatusChamado`, `StatusEmprestimo` e `StatusVisita` em `schemas.py`. Ao listar, a API devolve o status que estiver no banco, mesmo que seja de uma lista antiga.

## 7. Regras de negócio

- O solicitante de um chamado é sempre o usuário logado; o cliente não escolhe.
- Todo chamado nasce com o status `aberto`.
- Só chamados que não estão `concluido` nem `cancelado` podem ser cancelados.
- Editar, mudar o status e cancelar um chamado são ações só de Técnico e Administrador.
- Um usuário com chamados ou respostas não pode ser excluído. Use o status `inativo`.
- Um administrador não pode excluir a própria conta.
- Trocar o login de um usuário para um já existente devolve 409.
- Ao se cadastrar (se o auto-cadastro estiver ligado), a pessoa recebe sempre o perfil `Usuário`.
- Os perfis seguem uma hierarquia: Usuário, Coordenador, Técnico e Administrador. As visitas são de Coordenador para cima.
- Os empréstimos são abertos a todos os perfis: qualquer pessoa logada cria, vê, edita e exclui.
- Um empréstimo novo nasce `agendado`, e uma visita nova nasce `pendente`.
- O fim de um empréstimo deve ser depois do início, também numa edição em que só um dos dois horários é enviado.
- Nenhuma lista devolve mais de 100 itens por página.

## 8. Fluxo completo de exemplo

Os comandos usam `curl` em shell estilo Linux ou macOS. No Windows, prefira o Postman ou o `/docs`, que evitam problemas de aspas.

```bash
# 1. Login como administrador
curl -X POST $BASE/auth/token -d "username=admin&password=SUA_SENHA"

# 2. Criar um técnico (use o token do passo 1)
curl -X POST $BASE/usuarios \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"nome_completo":"Carlos Lima","usuario":"tec","senha":"senha12345","setor":"TI","tipo":2}'

# 3. Abrir um chamado (com o token do usuário comum)
curl -X POST $BASE/chamados \
  -H "Authorization: Bearer $TOKEN_ANA" -H "Content-Type: application/json" \
  -d '{"assunto":"PC lento","descricao":"Demora para ligar","prioridade":"alta"}'

# 4. O técnico responde e muda o status
curl -X POST $BASE/chamados/12/respostas \
  -H "Authorization: Bearer $TOKEN_TEC" -H "Content-Type: application/json" \
  -d '{"resposta":"Vou verificar o disco."}'

curl -X PATCH $BASE/chamados/12/status \
  -H "Authorization: Bearer $TOKEN_TEC" -H "Content-Type: application/json" \
  -d '{"status":"em_andamento"}'
```

```bash
# 5. Pedir um empréstimo de equipamento (qualquer perfil)
curl -X POST $BASE/emprestimos \
  -H "Authorization: Bearer $TOKEN_ANA" -H "Content-Type: application/json" \
  -d '{"data":"2026-12-10","inicio":"09:00","fim":"11:30","equipamentos":"Notebook e projetor"}'

# 6. Registrar uma visita (coordenador ou acima)
curl -X POST $BASE/visitas \
  -H "Authorization: Bearer $TOKEN_COORD" -H "Content-Type: application/json" \
  -d '{"local":"Prefeitura - Sala 2","data":"2026-12-12","horario":"14:30","problema":"Impressora sem conexão"}'

# 7. Listar os chamados em páginas de 10
curl "$BASE/chamados?pagina=1&tamanho=10" -H "Authorization: Bearer $TOKEN_TEC"
```

## 9. Configuração

Variáveis do arquivo `.env`:

| Variável | Obrigatória | Descrição |
| --- | --- | --- |
| `SECRET_KEY` | sim | chave que assina os tokens |
| `ALLOWED_ORIGINS` | não | origens liberadas no CORS, separadas por vírgula (padrão: todas) |
| `ADMIN_USUARIO`, `ADMIN_SENHA` | não | primeiro administrador, criado só se não houver usuários |
| `DATABASE_PATH` | não | arquivo do banco (padrão `chamados.db`) |
| `REGISTRO_ABERTO`, `REGISTRO_STATUS` | não | só no auto-cadastro opcional |

Constantes no `config.py`: `TOKEN_EXPIRA_HORAS` (5), `PERFIL_ADMIN`, `PERFIS_ATENDENTES`, `PERFIL_COORDENADOR` e `PERFIS_COORDENACAO` (Coordenador, Técnico e Administrador, que acessam as visitas).

## 10. Observações

- Sem o limitador de requisições, as rotas de login e cadastro não têm limite de tentativas. Com o limitador aplicado, elas respondem **429** com o header `Retry-After` quando o IP excede o limite.
- O token é assinado, mas não criptografado: ele carrega o id do usuário e a validade, e nada sensível.
- Não há refresh token: ao expirar, faça login de novo.
- O banco é um arquivo SQLite. Os dados ficam em cada máquina onde a API roda.
- As listas devolvem um objeto com `itens`, e não mais um array. Clientes antigos precisam ler `itens`.
- Status gravados antes de uma mudança nas listas continuam aparecendo nas consultas, mas filtrar ou gravar com um valor fora da lista atual responde 422.
