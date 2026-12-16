const API_BASE_URL = ["localhost", "127.0.0.1"].includes(window.location.hostname)
  ? ""
  : "https://nexo-suporte-api.onrender.com";
const WELCOME_MESSAGE = "Olá! Sou o assistente virtual da Nexo. Como posso ajudar você hoje?";
const SESSION_STORAGE_KEY = "nexo-support-session-id";
const messagesElement = document.querySelector("#messages");
const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const suggestions = document.querySelector("#suggestions");
const sessionLabel = document.querySelector("#session-label");
const newChatButton = document.querySelector("#new-chat");

function apiUrl(path) {
  return `${API_BASE_URL.replace(/\/$/, "")}${path}`;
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
  try {
    const savedSessionId = sessionStorage.getItem(SESSION_STORAGE_KEY);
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
    sessionStorage.setItem(SESSION_STORAGE_KEY, sessionId);
  } catch (error) {
    console.warn("O navegador não permitiu salvar o identificador da conversa.", error);
  }
}

let conversation = {
  sessionId: getSessionId(),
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
    const response = await fetch(
      apiUrl(`/historico/${encodeURIComponent(conversation.sessionId)}`),
    );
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
    const explanation = error instanceof TypeError
      ? "Não foi possível conectar à API para carregar o histórico."
      : `Não foi possível carregar o histórico: ${error.message}`;
    conversation.messages = [
      { role: "assistant", content: WELCOME_MESSAGE },
      { role: "assistant", content: explanation },
    ];
  } finally {
    if (conversation.messages.length === 0) {
      conversation.messages.push({ role: "assistant", content: WELCOME_MESSAGE });
    }
    isLoadingHistory = false;
    setSending(false);
    newChatButton.disabled = false;
    renderConversation();
  }
}

function setSending(sending) {
  isSending = sending;
  sendButton.disabled = sending || isLoadingHistory;
  input.disabled = sending || isLoadingHistory;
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
  if (!message || isSending || isLoadingHistory) return;

  conversation.messages.push({ role: "user", content: message });
  renderMessage(conversation.messages[conversation.messages.length - 1]);
  suggestions.hidden = true;
  input.value = "";
  setSending(true);
  const typing = showTyping();

  try {
    const response = await fetch(apiUrl("/api/chat"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: conversation.sessionId, mensagem: message }),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = data && data.detail;
      throw new Error(typeof detail === "string" ? detail : `O servidor respondeu com erro (${response.status}).`);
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
  if (isSending || isLoadingHistory) return;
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

newChatButton.disabled = true;
loadHistory();
