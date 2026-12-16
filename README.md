<div align="center">
  <img src="img/icone-nexto-ia.png" alt="Ícone Nexo IA" width="90" />
  <h1>Nexo — Agente de Suporte Técnico com IA</h1>
  <p>
    Assistente virtual autônomo para triagem, abertura e consulta de chamados técnicos com raciocínio ReAct, memória persistente e integração full-stack em produção.
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
    <img src="https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/LangGraph-Agent_Framework-1C3C3C" alt="LangGraph" />
    <img src="https://img.shields.io/badge/Groq-API-F55036?logo=groq&logoColor=white" alt="Groq API" />
    <img src="https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL" />
    <img src="https://img.shields.io/badge/SQLAlchemy-ORM-D71F00" alt="SQLAlchemy" />
  </p>

  <p>
    <a href="https://nexo-ai-agent-front.vercel.app" target="_blank"><strong>🌐 Acessar Aplicação ao Vivo (Vercel)</strong></a> •
    <a href="https://onrender.com" target="_blank"><strong>📄 Documentação da API (Swagger)</strong></a>
  </p>
</div>
---

## 📸 Demonstração

<div align="center">
  <img src="img/img-nexo-ia-agente.png" alt="Interface do Assistente Nexo" width="100%" />
</div>

---

## 💡 Sobre o Projeto

O **Nexo** é um agente de inteligência artificial desenvolvido para automatizar o atendimento inicial de suporte técnico. Diferente de chatbots tradicionais baseados em menus rígidos, o Nexo utiliza raciocínio autônomo (**ReAct**) para interpretar a intenção do usuário, coletar informações faltantes de forma natural e acionar ferramentas no backend apenas quando necessário.

### Principais Funcionalidades
- **Raciocínio Autônomo e Tool Calling:** O agente decide sozinho quando consultar um ticket existente, abrir um novo chamado ou verificar o horário do suporte humano.
- **Guardrails de Escopo:** Regras de comportamento que mantêm o foco exclusivo no suporte técnico, evitando respostas fora de contexto e acionamentos indevidos de ferramentas.
- **Memória e Persistência:** Histórico completo de conversas, usuários e chamados armazenado em banco relacional, preservando o contexto mesmo após recarregar a página.
- **Compatibilidade Dual de Banco:** Utiliza **SQLite** automaticamente em ambiente local e **PostgreSQL (Neon)** em produção.

---

## 🛠 Arquitetura e Tecnologias

| Camada | Tecnologias | Hospedagem / Serviço |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla) | **Vercel** (`nexo-ai-agent-front.vercel.app`) |
| **Backend & API** | Python 3.12, FastAPI, Pydantic, Uvicorn | **Render** (`https://onrender.com`) |
| **Orquestração IA** | LangGraph (`create_react_agent`), LangChain, Groq API | **Groq Cloud** |
| **Banco de Dados** | SQLAlchemy ORM, SQLite (Dev), PostgreSQL (Prod) | **Neon** |

### Estrutura de Pastas

```text
nexo-ai-agent/
├── back/
│   ├── agents/             # Agente LangGraph e prompt
│   ├── models/             # users, chats, messages e tickets
│   ├── routes/             # Rotas FastAPI
│   ├── services/           # Regras de negócio
│   ├── tools/              # Ferramentas do agente
│   ├── database.py         # Conexão SQLAlchemy
│   └── requirements.txt    # Dependências do backend
├── alembic/                # Migrações versionadas do banco
├── front/
│   ├── assets/             # Estilos CSS e lógica JS de integração com a API
│   ├── index.html          # Interface responsiva do chat
│   └── vercel.json         # Configurações de cabeçalhos e CSP na Vercel
├── img/
│   ├── icone-nexto-ia.png  # Ícone do projeto
│   └── img-nexo-ia-agente.png # Captura de tela da interface em funcionamento
├── .env.example            # Modelo de variáveis de ambiente
└── render.yaml             # Blueprint de deploy automatizado no Render
```

---

## 🚀 Como Executar Localmente

### 1. Clone o repositório
```bash
git clone https://github.com
cd nexo-ai-agent
```

### 2. Crie e ative o ambiente virtual
```powershell
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instale as dependências
```bash
pip install -r back/requirements.txt
```

### 4. Configure as variáveis de ambiente
Copie o arquivo `.env.example` para `.env` na raiz do projeto e insira sua chave da Groq:
```env
GROQ_API_KEY=gsk_sua_chave_aqui
DATABASE_URL=sqlite:///./nexo_suporte.db
ALLOWED_ORIGINS=https://nexo-ai-agent-front.vercel.app,http://localhost:3000,http://127.0.0.1:8000
SECRET_KEY=
```

Gere uma chave segura para `SECRET_KEY` com:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 5. Crie/atualize o esquema e inicie o servidor
```bash
alembic upgrade head
uvicorn back.main:app --reload
```
Acesse **`http://127.0.0.1:8000`** para utilizar o chat e **`http://127.0.0.1:8000/docs`** para explorar a documentação interativa (Swagger).

Em produção, o deploy executa `alembic upgrade head` antes de iniciar a API. As migrações criam `users`, `chats`, `messages` e `tickets`; também preservam as tabelas legadas. A revisão que exige `tickets.user_id` interrompe a atualização se encontrar chamados sem proprietário. Antes do deploy, confira `SELECT COUNT(*) FROM tickets WHERE user_id IS NULL` e reconcilie cada registro com o usuário correto usando uma fonte confiável; não atribua chamados por suposição. Faça um backup antes de migrar o Neon.

---

## 🔌 Endpoints da API

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/auth/register` | Cria uma conta de usuário. |
| `POST` | `/auth/login` | Autentica e retorna um token JWT. |
| `GET` | `/auth/me` | Valida o token e retorna a conta autenticada. |
| `POST` | `/api/chat` | Exige `Authorization: Bearer <token>` e envia uma mensagem (`session_id`, `mensagem`) ao agente. |
| `GET` | `/history/{session_id}` | Exige o token do proprietário da conversa para recuperar o histórico. `/historico/{session_id}` permanece como alias compatível. |
| `GET` | `/health` | Verifica o status da API e a conectividade com o banco de dados. |

---

## 🔒 Boas Práticas de Segurança
- Variáveis sensíveis (`GROQ_API_KEY`, `DATABASE_URL` e `SECRET_KEY`) isoladas via `.env` e protegidas pelo `.gitignore`.
- **CORS** exige origens explícitas; não use `*` em produção.
- Conversas autenticadas ficam vinculadas ao usuário; IDs de sessão anônimos são UUIDs aleatórios e não substituem autenticação para dados sensíveis.
- Cabeçalhos de segurança e *Content Security Policy (CSP)* definidos no `vercel.json`.

---

<div align="center">
  Desenvolvido por <a href="https://github.com">Moisés Vinicius</a>
</div>