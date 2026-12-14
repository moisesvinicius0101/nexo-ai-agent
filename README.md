# Nexo — suporte técnico com IA

Aplicação de suporte com frontend estático em `front/` e API FastAPI em `back/`. Chamados, conversas e mensagens são persistidos com SQLAlchemy em SQLite no desenvolvimento e PostgreSQL (Neon) em produção.

## Estrutura

```text
front/
  assets/
  index.html
  vercel.json
back/
  agent.py
  database.py
  main.py
  models.py
  tools.py
  requirements.txt
render.yaml
```

O banco cria automaticamente as tabelas `usuarios`, `chamados`, `conversas` e `mensagens` ao iniciar a API. A criação automática não altera tabelas existentes; use migrações (por exemplo, Alembic) para evoluir o esquema depois da primeira publicação.

## Execução local

1. Crie e ative o ambiente virtual:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   No macOS/Linux, ative com `source venv/bin/activate`.

2. Instale as dependências:
   ```bash
   pip install -r back/requirements.txt
   ```

3. Copie `.env.example` para `.env` na raiz e informe sua chave Groq. O `DATABASE_URL` de exemplo usa SQLite local; o banco será criado como `nexo_suporte.db`.

4. Inicie o backend na raiz do projeto:
   ```bash
   uvicorn back.main:app --reload
   ```

5. Abra `http://127.0.0.1:8000`. A própria API serve o frontend durante o desenvolvimento.

## Endpoints

- `POST /api/chat`: recebe `session_id` (UUID) e `mensagem`.
- `GET /historico/{session_id}`: retorna mensagens da conversa em ordem.
- `GET /health`: verifica se a API consegue consultar o banco.
- `POST /chat`: rota antiga mantida como compatibilidade.

O frontend guarda apenas o identificador da conversa em `sessionStorage` e busca o histórico no banco quando a página é recarregada. O histórico permanece no banco quando a aba é fechada, mas o identificador da sessão do navegador é removido ao fechar a aba.

## Deploy: Neon + Render + Vercel

### 1. Banco PostgreSQL no Neon

Crie um projeto no Neon e copie a connection string PostgreSQL com SSL (`sslmode=require`). Configure-a como `DATABASE_URL` no Render. O backend também converte automaticamente URLs iniciadas por `postgres://` para `postgresql://`. Não coloque credenciais no código nem no Git.

### 2. Backend no Render

Conecte o repositório ao Render; o arquivo `render.yaml` configura o build, o comando de inicialização e o health check. Cadastre no painel do serviço:

- `GROQ_API_KEY`: sua chave Groq.
- `DATABASE_URL`: connection string do Neon.
- `ALLOWED_ORIGINS`: origem exata do frontend Vercel, por exemplo `https://seu-projeto.vercel.app`. Separe origens adicionais por vírgula e não inclua caminhos.

O padrão de desenvolvimento de `ALLOWED_ORIGINS` é `*`; configure origens explícitas em produção.

### 3. Frontend na Vercel

Crie um projeto Vercel apontando o **Root Directory** para `front/` e use o preset **Other**. Em `front/assets/app.js`, altere `API_BASE_URL` para a URL HTTPS do serviço Render, sem barra final, por exemplo:

```js
const API_BASE_URL = "https://seu-servico.onrender.com";
```

O `front/vercel.json` permite conexões ao domínio `*.onrender.com` pela Content Security Policy. Se usar um domínio próprio para a API, atualize também a diretiva `connect-src` nesse arquivo.

## Segurança

- `.env`, arquivos de banco locais e chaves não devem ser publicados. Se uma chave já foi exposta, revogue-a e crie outra.
- CORS controla quais páginas podem ler respostas no navegador; **não** autentica usuários nem protege a API contra chamadas diretas. Antes de usar dados reais ou expor o serviço publicamente, implemente autenticação/autorização e limitação de requisições.
- O código de abertura de chamado procura usuários pelo nome, sem identidade autenticada. Não use isso como autorização para consultar chamados de clientes reais.
