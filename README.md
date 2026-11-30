# pgl_auth

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white) ![requests](https://img.shields.io/badge/requests-2.31+-2CA5E0) ![pytest](https://img.shields.io/badge/pytest-8.0+-0A9EDC?logo=pytest&logoColor=white) ![PyPI](https://img.shields.io/badge/PyPI-pgl--auth-3775A9?logo=pypi&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?logo=githubactions&logoColor=white)

Cliente Python para a autenticação dos alunos da disciplina. Ele cadastra a senha, faz
login e devolve o token JWT (válido por 4 horas) usado no proxy dos modelos de IA. Também
cobre a troca e a redefinição de senha por e-mail, e a gestão da turma para professores.

A API que valida tudo vive no repositório [`pgl_auth_server`](../pgl_auth_server). Nenhuma
credencial do banco fica no pacote instalado pelos alunos.

## Instalação

```bash
pip install pgl-auth
```

## Uso pelo aluno

O cadastro não ativa a conta na hora: o servidor envia um link de confirmação
para o e-mail institucional, válido por 10 minutos. A conta só existe depois que o
aluno abre o link. Até lá, o login retorna erro.

Quando o cadastro é aceito, `register` imprime um aviso em formato de log. O aviso
mostra o e-mail que vai receber o link, explica o que fazer e informa o prazo. O
mesmo texto é devolvido pelo método, para programas que queiram exibi-lo em outro lugar:

```text
[pgl_auth] 2026-11-30 19:05:12 | INFO  | Cadastro recebido para a matrícula 2021012345
[pgl_auth] 2026-11-30 19:05:12 | INFO  | E-mail de confirmação enviado para: 2021012345@pucminas.edu.br
[pgl_auth] 2026-11-30 19:05:12 | AVISO | Sua conta ainda NÃO está ativa. Falta confirmar o e-mail.

O que acontece agora:
  1. Você vai receber um e-mail com um link de validação em 2021012345@pucminas.edu.br.
     Assunto: "Confirm your sign-up - pgl_auth"
     Se não aparecer na caixa de entrada, verifique o spam ou o lixo eletrônico.
  2. Abra o link desse e-mail para confirmar o seu cadastro.
  3. Você tem 10 minutos, a partir do envio, para abrir o link.
     Depois desse prazo, o link expira e você precisa refazer o cadastro.
  4. Após confirmar, entre com a sua matrícula e a senha que você escolheu:
     pgl-auth 2021012345

Enquanto o link não for aberto, o login retorna erro.
Não compartilhe o link: ele dá acesso à sua conta.
```

Cadastro: matrícula, e-mail institucional, senha e confirmação são todos obrigatórios.
O e-mail precisa ser o que está no roster da disciplina.

```python
from pgl_auth import PGLAuthClient

client = PGLAuthClient()

notice = client.register(  # imprime o aviso e devolve o mesmo texto
    "2021012345",
    "2021012345@pucminas.edu.br",
    "Minha@Senha2026",
    "Minha@Senha2026",
)

token = client.login("2021012345", "Minha@Senha2026")
headers = client.auth_header()  # {"Authorization": "Bearer <token>"}
```

Troca de senha, sabendo a senha atual. A sessão continua aberta e os tokens antigos
deixam de valer:

```python
client.change_password("Minha@Senha2026", "Outra@Senha2027")
```

Esqueci a senha. O código de 6 dígitos vai para o e-mail institucional e vale 15 minutos:

```python
client.request_password_reset("2021012345")
client.reset_password_with_code("2021012345", "123456", "Outra@Senha2027")
```

Sessão salva em disco, para não pedir a senha em cada uso, e encerramento dela:

```python
from pgl_auth import PGLAuthClient, TokenCache

client = PGLAuthClient(token_cache=TokenCache())
client.login("2021012345", "Outra@Senha2027")       # salva ~/.pgl_auth/token.json

client = PGLAuthClient(token_cache=TokenCache())
client.restore_session("2021012345")                 # carrega o token salvo
client.logout()                                      # revoga e apaga o arquivo
```

Versão assíncrona, para programas com `asyncio`:

```python
import asyncio
from pgl_auth import AsyncPGLAuthClient

async def main():
    client = AsyncPGLAuthClient()
    await client.login("2021012345", "Outra@Senha2027")

asyncio.run(main())
```

Erros são exceções do pacote, todas derivadas de `PGLAuthError`:

| Exceção | Quando acontece |
| --- | --- |
| `InvalidInputError` | Matrícula, e-mail ou senha fora das regras. A lista `problems` diz o que falhou. Nenhuma requisição é enviada. |
| `AuthenticationError` | Matrícula ou senha incorretas. |
| `InactiveAccountError` | Conta bloqueada, ou aluno não matriculado ou inativo. |
| `AlreadyRegisteredError` | A matrícula já tem senha. |
| `RateLimitedError` | Muitas tentativas erradas. A conta fica bloqueada por 15 minutos. |
| `InvalidResetCodeError` | Código errado, vencido, ou com tentativas esgotadas. |
| `SessionExpiredError` | Token ausente, vencido ou revogado. |
| `PermissionDeniedError` | Ação restrita a professores. |

## Uso pelo professor

Professores fazem login normalmente. Depois, podem:

```python
client.list_students()                              # turma e estado de cada conta
client.set_student_status("2021012345", False)      # bloqueia a conta
client.send_invitations(["2021012345", "2021012346"])  # convida quem não tem senha
client.reset_student_password("2021012345", "Nova@Senha2026")
```

## Linha de comando

```bash
pgl-auth 2021012345 --register            # cadastro (pede e-mail e senha, com dicas de regras)
pgl-auth 2021012345                       # login, imprime o token
pgl-auth 2021012345 --remember            # login e salva o token em ~/.pgl_auth/token.json
pgl-auth 2021012345 --change-password     # troca a senha informando a atual
pgl-auth 2021012345 --forgot-password     # envia o código para o e-mail institucional
pgl-auth 2021012345 --reset-password      # define a senha com o código recebido
pgl-auth 2021012345 --logout              # encerra a sessão salva
```

A senha digitada é checada na hora. Se ela não atender às regras, a CLI mostra cada regra
descumprida e pede outra tentativa.

## Regras de senha e de matrícula

- **Matrícula:** só dígitos, de 5 a 20.
- **Senha nova:** no mínimo 10 caracteres, no máximo 72 bytes, com maiúscula, minúscula,
  número e símbolo. Não pode conter a matrícula nem ser uma senha muito comum.
- **Senhas antigas:** continuam válidas no login. As regras valem só para senhas novas.

## Fluxo de cadastro

O cliente só informa o pedido. Quem cria a pendência e envia o link é o servidor, e a conta
só existe depois que o aluno abre o link dentro de 10 minutos.

```mermaid
sequenceDiagram
    autonumber
    participant A as Aluno
    participant C as pgl_auth
    participant S as pgl_auth_server
    participant M as E-mail institucional
    A->>C: register(matrícula, e-mail, senha, confirmação)
    C->>C: valida matrícula, e-mail e força da senha
    C->>S: POST /api/register
    S-->>M: link de confirmação (válido por 10 min)
    S-->>C: 202 (a conta ainda não existe)
    C-->>A: imprime o aviso e devolve o mesmo texto
    A->>M: abre o link dentro do prazo
    Note over A,S: a confirmação é feita pelo link, no navegador
    A->>C: login(matrícula, senha)
    C->>S: POST /api/login
    S-->>C: 200 com o token (após a confirmação)
```

## Fluxo de redefinição de senha

```mermaid
sequenceDiagram
    autonumber
    participant A as Aluno
    participant C as pgl_auth
    participant S as pgl_auth_server
    participant M as E-mail institucional
    A->>C: request_password_reset(matrícula)
    C->>S: POST /api/password/forgot
    S-->>M: código de 6 dígitos (válido 15 min)
    S-->>C: 202 (mesma resposta existindo ou não a matrícula)
    A->>C: reset_password_with_code(matrícula, código, nova senha)
    C->>C: valida a força da senha
    C->>S: POST /api/password/reset
    S-->>C: 200, sessões antigas revogadas
```

## Configuração

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `PGL_AUTH_BASE_URL` | `https://pgl-auth-server.vercel.app` | Base da API. |
| `PGL_AUTH_API_URL` | `<base>/api/login` | Sobrescreve só o login. |
| `PGL_AUTH_REGISTER_URL` | `<base>/api/register` | Sobrescreve só o cadastro. |

Requisições que falham por conexão ou por erro 502, 503 ou 504 são repetidas até três
vezes, com espera exponencial.

## Componentes deste repositório

- `src/pgl_auth/` — pacote publicado no PyPI.
  - `client.py` — `PGLAuthClient`, o cliente síncrono.
  - `async_client.py` — `AsyncPGLAuthClient`, a versão assíncrona.
  - `validation.py` — regras de matrícula, e-mail e senha, iguais às do servidor.
  - `token_cache.py` — `TokenCache`, o arquivo local com o token.
  - `notice.py` — o aviso de log exibido após o cadastro aceito.
- `scripts/check_version_bump.py` — checagem de versão usada no pull request.
  - `cli.py` — o comando `pgl-auth`.
  - `exceptions.py` — hierarquia de erros.
- `db/schema.sql` — schema `pgl_auth` e tabela `pgl_auth.students`.
- `db/migrate.py` — aplica `schema.sql` no banco.
- `db/create_student.py` — cria ou atualiza a senha de um aluno pelo terminal.
- `.github/workflows/publish.yml` — CI que testa e publica no PyPI.

O banco das tabelas de segurança (`token_version`, bloqueio, códigos e auditoria) é
gerenciado pelo repositório `pgl_auth_server`, em `db/migrations/002_account_security.sql`.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
```

Os testes usam mocks das requisições HTTP e não acessam a API nem o banco. Eles rodam no
CI antes de qualquer publicação.

## Publicar uma versão

O workflow `.github/workflows/publish.yml` testa, gera o pacote e publica no PyPI a cada
push na `main` ou release. Ele usa o secret `PYPI_API_TOKEN` do repositório. Com
`skip-existing: true`, um push sem aumento de versão não quebra o CI.

Antes de publicar, atualize `version` em `pyproject.toml`. Publique a nova versão somente
depois que a API nova estiver no ar, porque versões antigas enviam senhas que a validação
nova do servidor rejeita.

Como o `skip-existing` pula versões já publicadas, um merge sem aumento de versão não
gera erro: a mudança entra na `main` mas nada chega ao PyPI. Para evitar isso, o workflow
`.github/workflows/version-check.yml` roda em todo pull request para a `main`. Ele
compara `version` com a `main` sempre que algo em `src/pgl_auth/` muda, e falha se a
versão não tiver subido. A checagem é feita pelo `scripts/check_version_bump.py`, que
pode ser rodado localmente:

```bash
python scripts/check_version_bump.py --base origin/main
```

## Architecture overview

```mermaid
flowchart LR
    aluno["Aluno ou professor"] --> cli["pgl-auth (CLI)"]
    aluno --> lib["PGLAuthClient<br/>AsyncPGLAuthClient"]
    cli --> lib
    lib --> valid["validation.py"]
    lib --> cache["TokenCache<br/>~/.pgl_auth/token.json"]
    lib -->|HTTPS| api["pgl_auth_server"]
```
