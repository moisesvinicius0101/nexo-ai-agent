const API_BASE_URL = ["localhost", "127.0.0.1"].includes(window.location.hostname)
  ? ""
  : "https://nexo-suporte-api.onrender.com";
const WELCOME_MESSAGE = "Olá! Sou o assistente virtual da Nexo. Como posso ajudar você hoje?";
const AUTH_TOKEN_KEY = "nexo-support-access-token";
const SESSION_STORAGE_KEY_PREFIX = "nexo-support-session-id";
const authScreen = document.querySelector("#auth-screen");
const appShell = document.querySelector("#app-shell");
const authForm = document.querySelector("#auth-form");
const authNameField = document.querySelector("#auth-name-field");
const authNameInput = document.querySelector("#auth-name");
const authEmailInput = document.querySelector("#auth-email");
const authPasswordInput = document.querySelector("#auth-password");
const authSubmitButton = document.querySelector("#auth-submit");
const authTitle = document.querySelector("#auth-title");
const authDescription = document.querySelector("#auth-description");
const authError = document.querySelector("#auth-error");
const passwordHint = document.querySelector("#password-hint");
const currentUserElement = document.querySelector("#current-user");
const logoutButton = document.querySelector("#logout");
const messagesElement = document.querySelector("#messages");
const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const suggestions = document.querySelector("#suggestions");
const sessionLabel = document.querySelector("#session-label");
const newChatButton = document.querySelector("#new-chat");
let accessToken = null;
let authenticatedUser = null;
let authMode = "login";

function apiUrl(path) {
  return `${API_BASE_URL.replace(/\/$/, "")}${path}`;
}

async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(apiUrl(path), { ...options, headers });
  if (response.status === 401 && accessToken) {
    clearAuthentication("Sua sessão expirou. Entre novamente para continuar.");
  }
  return response;
}

function apiErrorMessage(data, statusCode) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item && item.msg)
      .filter((message) => typeof message === "string");
    if (messages.length) return messages.join(" ");
  }
  return `O servidor respondeu com erro (${statusCode}).`;
}

function setAuthError(message) {
  authError.textContent = message;
  authError.hidden = !message;
}

function setAuthMode(mode) {
  authMode = mode;
  const isRegistering = mode === "register";
  authTitle.textContent = isRegistering ? "Crie sua conta" : "Entre na sua conta";
  authDescription.textContent = isRegistering
    ? "Cadastre-se para conversar com o suporte e acompanhar seus chamados."
    : "Faça login para conversar com o suporte e acompanhar seus chamados.";
  authNameField.hidden = !isRegistering;
  authNameInput.disabled = !isRegistering;
  authNameInput.required = isRegistering;
  authPasswordInput.autocomplete = isRegistering ? "new-password" : "current-password";
  authPasswordInput.minLength = isRegistering ? 12 : 0;
  passwordHint.hidden = !isRegistering;
  authSubmitButton.textContent = isRegistering ? "Criar conta" : "Entrar";
  document.querySelectorAll("[data-auth-mode]").forEach((button) => {
    const active = button.dataset.authMode === mode;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  setAuthError("");
}

function clearAuthentication(message) {
  try {
    localStorage.removeItem(AUTH_TOKEN_KEY);
  } catch (error) {
    console.error("Não foi possível remover o token salvo.", error);
  }
  if (authenticatedUser) {
    try {
      sessionStorage.removeItem(`${SESSION_STORAGE_KEY_PREFIX}-${authenticatedUser.id}`);
    } catch (error) {
      console.warn("Não foi possível remover a sessão local da conversa.", error);
    }
  }
  accessToken = null;
  authenticatedUser = null;
  conversation = { sessionId: "", messages: [] };
  messagesElement.replaceChildren();
  authScreen.hidden = false;
  appShell.hidden = true;
  isLoadingHistory = true;
  newChatButton.disabled = true;
  setSending(false);
  setAuthMode("login");
  setAuthError(message);
}

function createSessionId() {
  if (typeof crypto === "undefined" || typeof crypto.getRandomValues !== "function") {
    throw new Error("Seu navegador precisa oferecer geração segura de identificadores.");
  }
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function getSessionId() {
  const sessionStorageKey = `${SESSION_STORAGE_KEY_PREFIX}-${authenticatedUser.id}`;
  try {
    const savedSessionId = sessionStorage.getItem(sessionStorageKey);
    if (
      savedSessionId &&
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(savedSessionId)
    ) {
      return savedSessionId;
    }
  } catch (error) {
    console.warn("Não foi possível restaurar o identificador desta conversa.", error);
  }

  const sessionId = createSessionId();
  saveSessionId(sessionId);
  return sessionId;
}

function saveSessionId(sessionId) {
  try {
    sessionStorage.setItem(
      `${SESSION_STORAGE_KEY_PREFIX}-${authenticatedUser.id}`,
      sessionId,
    );
  } catch (error) {
    console.warn("O navegador não permitiu salvar o identificador da conversa.", error);
  }
}

let conversation = {
  sessionId: "",
  messages: [],
};
let isSending = false;
let isLoadingHistory = true;
input.disabled = true;
sendButton.disabled = true;

function assistantIcon() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", "M4.75 12a7.25 7.25 0 0 1 14.5 0v4.25a2 2 0 0 1-2 2h-1.5v-6h3.48M4.77 12h3.48v6h-1.5a2 2 0 0 1-2-2V12Zm6.23 7.5h2.5");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "1.7");
  path.setAttribute("stroke-linecap", "round");
  path.setAttribute("stroke-linejoin", "round");
  svg.append(path);
  return svg;
}

function renderMessage(message) {
  const row = document.createElement("article");
  row.className = `message ${message.role}`;

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  if (message.role === "assistant") {
    avatar.append(assistantIcon());
  } else if (message.role === "tool") {
    avatar.textContent = "T";
    avatar.setAttribute("aria-label", "Ferramenta");
  } else {
    avatar.textContent = "Você";
    avatar.setAttribute("aria-label", "Você");
  }

  const body = document.createElement("div");
  body.className = "message-body";
  const author = document.createElement("span");
  author.className = "message-author";
  author.textContent = message.role === "assistant"
    ? "Assistente Nexo"
    : message.role === "tool"
      ? `Ferramenta${message.ferramenta ? `: ${message.ferramenta}` : ""}`
      : "Você";
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.textContent = message.content;
  body.append(author, bubble);

  const toolNames = message.tools || (message.ferramenta ? [message.ferramenta] : []);
  if (toolNames.length) {
    const tools = document.createElement("span");
    tools.className = "message-tools";
    tools.textContent = `Consulta realizada: ${toolNames.join(", ")}`;
    body.append(tools);
  }

  row.append(avatar, body);
  messagesElement.append(row);
  messagesElement.scrollTop = messagesElement.scrollHeight;
}

function renderConversation() {
  messagesElement.replaceChildren();
  conversation.messages.forEach(renderMessage);
  sessionLabel.textContent = `· ${conversation.sessionId.slice(0, 8).toUpperCase()}`;
  suggestions.hidden = conversation.messages.some((message) => message.role === "user");
}

async function loadHistory() {
  try {
    const response = await apiFetch(
      `/history/${encodeURIComponent(conversation.sessionId)}`,
    );
    if (response.status === 401) return;
    if (response.status === 404) {
      conversation.messages = [];
      return;
    }
    if (!response.ok) {
      throw new Error(`O servidor respondeu com erro (${response.status}).`);
    }

    const history = await response.json();
    if (!Array.isArray(history)) {
      throw new Error("O servidor retornou o histórico em um formato inesperado.");
    }
    conversation.messages = history
      .filter(
        (message) =>
          message &&
          ["user", "assistant", "tool"].includes(message.role) &&
          typeof message.content === "string",
      )
      .map((message) => ({
        role: message.role,
        content: message.content,
        ferramenta: message.tool_name,
      }));
  } catch (error) {
    if (!accessToken) return;
    const explanation = error instanceof TypeError
      ? "Não foi possível conectar à API para carregar o histórico."
      : `Não foi possível carregar o histórico: ${error.message}`;
    conversation.messages = [
      { role: "assistant", content: WELCOME_MESSAGE },
      { role: "assistant", content: explanation },
    ];
  } finally {
    if (accessToken) {
      if (conversation.messages.length === 0) {
        conversation.messages.push({ role: "assistant", content: WELCOME_MESSAGE });
      }
      isLoadingHistory = false;
      setSending(false);
      newChatButton.disabled = false;
      renderConversation();
    }
  }
}

function setSending(sending) {
  isSending = sending;
  sendButton.disabled = !accessToken || sending || isLoadingHistory;
  input.disabled = !accessToken || sending || isLoadingHistory;
  sendButton.querySelector("span").textContent = sending ? "Enviando" : "Enviar";
}

function showTyping() {
  const row = document.createElement("article");
  row.className = "message assistant typing";
  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.append(assistantIcon());
  const body = document.createElement("div");
  body.className = "message-body";
  const author = document.createElement("span");
  author.className = "message-author";
  author.textContent = "Assistente Nexo está digitando";
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.setAttribute("aria-label", "Aguardando resposta");
  for (let index = 0; index < 3; index += 1) {
    const dot = document.createElement("span");
    dot.className = "typing-dot";
    bubble.append(dot);
  }
  body.append(author, bubble);
  row.append(avatar, body);
  messagesElement.append(row);
  messagesElement.scrollTop = messagesElement.scrollHeight;
  return row;
}

async function sendMessage(text) {
  const message = text.trim();
  if (!accessToken || !message || isSending || isLoadingHistory) return;

  conversation.messages.push({ role: "user", content: message });
  renderMessage(conversation.messages[conversation.messages.length - 1]);
  suggestions.hidden = true;
  input.value = "";
  setSending(true);
  const typing = showTyping();

  try {
    const response = await apiFetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: conversation.sessionId, mensagem: message }),
    });
    if (response.status === 401) return;
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(apiErrorMessage(data, response.status));
    }
    if (!data || typeof data.resposta !== "string") {
      throw new Error("O servidor retornou uma resposta em formato inesperado.");
    }

    const answer = {
      role: "assistant",
      content: data.resposta,
      tools: Array.isArray(data.ferramentas_usadas) ? data.ferramentas_usadas : [],
    };
    conversation.messages.push(answer);
    typing.remove();
    renderMessage(answer);
  } catch (error) {
    if (!accessToken) return;
    typing.remove();
    const explanation = error instanceof TypeError
      ? "Não foi possível conectar ao servidor. Verifique se a aplicação está em execução e tente novamente."
      : `Não consegui concluir sua solicitação: ${error.message}`;
    const failedMessage = {
      role: "assistant",
      content: `${explanation}\nSua mensagem continua na conversa; você pode tentar enviá-la novamente.`,
    };
    conversation.messages.push(failedMessage);
    renderMessage(failedMessage);
  } finally {
    setSending(false);
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(input.value);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-prompt]");
  if (button) sendMessage(button.dataset.prompt);
});

newChatButton.addEventListener("click", () => {
  if (!accessToken || isSending || isLoadingHistory) return;
  const sessionId = createSessionId();
  saveSessionId(sessionId);
  conversation = {
    sessionId,
    messages: [],
  };
  isLoadingHistory = true;
  input.disabled = true;
  sendButton.disabled = true;
  newChatButton.disabled = true;
  loadHistory();
  input.focus();
});

document.querySelectorAll("[data-auth-mode]").forEach((button) => {
  button.addEventListener("click", () => setAuthMode(button.dataset.authMode));
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  authSubmitButton.disabled = true;
  setAuthError("");
  const email = authEmailInput.value.trim();
  const password = authPasswordInput.value;

  try {
    if (authMode === "register") {
      const registration = await apiFetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: authNameInput.value.trim(),
          email,
          password,
        }),
      });
      const registrationData = await registration.json().catch(() => null);
      if (!registration.ok) {
        throw new Error(apiErrorMessage(registrationData, registration.status));
      }
    }

    const login = await apiFetch("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const loginData = await login.json().catch(() => null);
    if (!login.ok) throw new Error(apiErrorMessage(loginData, login.status));
    if (!loginData || typeof loginData.access_token !== "string") {
      throw new Error("A API não retornou um token de acesso válido.");
    }

    accessToken = loginData.access_token;
    try {
      localStorage.setItem(AUTH_TOKEN_KEY, accessToken);
    } catch (error) {
      accessToken = null;
      throw new Error("O navegador não permitiu salvar sua sessão com segurança.");
    }

    const currentUserResponse = await apiFetch("/auth/me");
    const currentUserData = await currentUserResponse.json().catch(() => null);
    if (!currentUserResponse.ok) {
      throw new Error(apiErrorMessage(currentUserData, currentUserResponse.status));
    }
    startAuthenticatedApp(currentUserData);
  } catch (error) {
    setAuthError(error instanceof Error ? error.message : "Não foi possível entrar.");
  } finally {
    authSubmitButton.disabled = false;
  }
});

function startAuthenticatedApp(user) {
  authenticatedUser = user;
  authScreen.hidden = true;
  appShell.hidden = false;
  currentUserElement.textContent = user.name;
  conversation = {
    sessionId: getSessionId(),
    messages: [],
  };
  isLoadingHistory = true;
  setSending(false);
  newChatButton.disabled = true;
  loadHistory();
}

async function initializeAuthentication() {
  authScreen.hidden = false;
  appShell.hidden = true;
  setAuthMode("login");

  let savedToken;
  try {
    savedToken = localStorage.getItem(AUTH_TOKEN_KEY);
  } catch (error) {
    setAuthError("O navegador bloqueou o armazenamento necessário para manter sua sessão.");
    return;
  }
  if (!savedToken) return;

  accessToken = savedToken;
  try {
    const response = await apiFetch("/auth/me");
    if (response.status === 401) return;
    const user = await response.json().catch(() => null);
    if (!response.ok || !user || typeof user.id !== "number") {
      throw new Error(
        user ? apiErrorMessage(user, response.status) : "Não foi possível validar sua sessão.",
      );
    }
    startAuthenticatedApp(user);
  } catch (error) {
    setAuthError(
      error instanceof TypeError
        ? "Não foi possível conectar à API para validar sua sessão."
        : error instanceof Error
          ? error.message
          : "Não foi possível validar sua sessão.",
    );
  }
}

logoutButton.addEventListener("click", () => {
  clearAuthentication("Você saiu da sua conta.");
});

newChatButton.disabled = true;
initializeAuthentication();
