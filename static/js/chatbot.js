/* ==========================================================================
   KidneyCare AI Assistant — Unified Floating Chatbot
   Consistent across all pages (Home, Dashboard, Predictor, About, Contact, Login, Sign Up)
   ========================================================================== */

(function () {
  const STORAGE_KEY = 'kidneycare_ai_chat_history_v1';
  const OPEN_STATE_KEY = 'kidneycare_ai_chat_open_v1';

  const DEFAULT_SUGGESTIONS = [
    'What is Chronic Kidney Disease?',
    'What are early symptoms of CKD?',
    'Which lab tests detect kidney disease?',
    'How can I protect my kidneys?',
  ];

  const WELCOME_TEXT =
    "Hello! I'm the **KidneyCare AI Assistant**. Ask me anything about Chronic Kidney Disease (CKD), lab markers like creatinine, hemoglobin, or eGFR, kidney-friendly habits, or how to use this screening portal.\n\n_Note: This assistant provides educational guidance only and is not a medical diagnosis._";

  function escapeSafe(str) {
    if (typeof window.escapeHtml === 'function') {
      return window.escapeHtml(str);
    }
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatBotMarkdown(rawText) {
    const lines = escapeSafe(rawText).split(/\r?\n/);
    let html = '';
    let inList = false;

    const inlineFormat = (text) =>
      text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/(^|[^a-zA-Z0-9_])_([^_]+?)_([^a-zA-Z0-9_]|$)/g, '$1<em>$2</em>$3');

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (line.startsWith('- ')) {
        if (!inList) {
          html += '<ul class="chat-list">';
          inList = true;
        }
        html += `<li>${inlineFormat(line.slice(2))}</li>`;
      } else {
        if (inList) {
          html += '</ul>';
          inList = false;
        }
        if (line === '') {
          html += '<div class="chat-spacer"></div>';
        } else {
          html += `<p class="chat-para">${inlineFormat(line)}</p>`;
        }
      }
    }

    if (inList) {
      html += '</ul>';
    }
    return html;
  }

  document.addEventListener('DOMContentLoaded', () => {
    const launcher = document.getElementById('chatbot-launcher');
    const chatWindow = document.getElementById('chatbot-window');
    const closeBtn = document.getElementById('chatbot-close-btn');
    const resetBtn = document.getElementById('chatbot-reset-btn');
    const messagesEl = document.getElementById('chatbot-messages');
    const suggestionsEl = document.getElementById('chatbot-suggestions');
    const form = document.getElementById('chatbot-form');
    const input = document.getElementById('chatbot-input');
    const sendBtn = document.getElementById('chatbot-send-btn');

    if (!launcher || !chatWindow || !messagesEl || !form || !input) {
      return;
    }

    let isBusy = false;
    let state = loadState();

    function loadState() {
      try {
        const raw = sessionStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (Array.isArray(parsed.messages) && parsed.messages.length > 0) {
            return {
              messages: parsed.messages.slice(-30),
              suggestions: Array.isArray(parsed.suggestions) && parsed.suggestions.length
                ? parsed.suggestions
                : DEFAULT_SUGGESTIONS,
            };
          }
        }
      } catch (_) {
        // Ignore storage errors in restricted browsing modes
      }
      return {
        messages: [{ role: 'bot', text: WELCOME_TEXT }],
        suggestions: DEFAULT_SUGGESTIONS,
      };
    }

    function saveState() {
      try {
        sessionStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({
            messages: state.messages.slice(-30),
            suggestions: state.suggestions,
          })
        );
      } catch (_) {
        // Ignore storage errors
      }
    }

    function setOpen(open) {
      chatWindow.classList.toggle('open', open);
      chatWindow.setAttribute('aria-hidden', open ? 'false' : 'true');
      launcher.setAttribute('aria-expanded', open ? 'true' : 'false');
      launcher.classList.toggle('active', open);
      try {
        sessionStorage.setItem(OPEN_STATE_KEY, open ? '1' : '0');
      } catch (_) {}
      if (open) {
        scrollToBottom();
        setTimeout(() => input.focus(), 120);
      }
    }

    function scrollToBottom() {
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function renderMessages() {
      messagesEl.innerHTML = '';
      for (const msg of state.messages) {
        appendMessageElement(msg.role, msg.text);
      }
      renderSuggestions(state.suggestions);
      scrollToBottom();
    }

    function appendMessageElement(role, text) {
      const wrapper = document.createElement('div');
      wrapper.className = `chat-msg ${role === 'user' ? 'user' : 'bot'}`;

      if (role === 'bot') {
        const avatar = document.createElement('div');
        avatar.className = 'chat-avatar';
        avatar.setAttribute('aria-hidden', 'true');
        avatar.innerHTML = '<i class="fas fa-user-doctor"></i>';
        wrapper.appendChild(avatar);
      }

      const bubble = document.createElement('div');
      bubble.className = 'chat-bubble';
      bubble.innerHTML = role === 'user' ? escapeSafe(text) : formatBotMarkdown(text);
      wrapper.appendChild(bubble);

      messagesEl.appendChild(wrapper);
    }

    function renderSuggestions(items) {
      if (!suggestionsEl) return;
      suggestionsEl.innerHTML = '';
      const list = Array.isArray(items) && items.length ? items.slice(0, 4) : [];
      if (!list.length) {
        suggestionsEl.style.display = 'none';
        return;
      }
      suggestionsEl.style.display = 'flex';
      for (const q of list) {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'chat-chip';
        chip.textContent = q;
        chip.addEventListener('click', () => {
          if (!isBusy) {
            sendMessage(q);
          }
        });
        suggestionsEl.appendChild(chip);
      }
    }

    function showTyping() {
      const typing = document.createElement('div');
      typing.id = 'chatbot-typing-indicator';
      typing.className = 'chat-msg bot';
      typing.innerHTML = `
        <div class="chat-avatar" aria-hidden="true"><i class="fas fa-user-doctor"></i></div>
        <div class="chat-bubble chat-typing">
          <span class="typing-dots"><span></span><span></span><span></span></span>
        </div>
      `;
      messagesEl.appendChild(typing);
      scrollToBottom();
    }

    function hideTyping() {
      const existing = document.getElementById('chatbot-typing-indicator');
      if (existing) existing.remove();
    }

    async function sendMessage(rawMessage) {
      const text = String(rawMessage || '').trim();
      if (!text || isBusy) return;

      isBusy = true;
      sendBtn.disabled = true;
      input.value = '';

      state.messages.push({ role: 'user', text });
      saveState();
      appendMessageElement('user', text);
      showTyping();

      try {
        const resp = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text }),
        });
        const data = await resp.json().catch(() => ({}));
        hideTyping();

        if (!resp.ok || !data.success || !data.reply) {
          const errMsg = data.error || 'I could not process that question right now. Please try again.';
          state.messages.push({ role: 'bot', text: errMsg });
          appendMessageElement('bot', errMsg);
        } else {
          state.messages.push({ role: 'bot', text: data.reply });
          if (Array.isArray(data.suggestions) && data.suggestions.length) {
            state.suggestions = data.suggestions;
          }
          appendMessageElement('bot', data.reply);
          renderSuggestions(state.suggestions);
        }
      } catch (_) {
        hideTyping();
        const fallbackErr = 'Unable to reach the KidneyCare assistant right now. Please verify your connection and try again.';
        state.messages.push({ role: 'bot', text: fallbackErr });
        appendMessageElement('bot', fallbackErr);
      } finally {
        saveState();
        scrollToBottom();
        isBusy = false;
        sendBtn.disabled = false;
        input.focus();
      }
    }

    launcher.addEventListener('click', () => {
      const currentlyOpen = chatWindow.classList.contains('open');
      setOpen(!currentlyOpen);
    });

    if (closeBtn) {
      closeBtn.addEventListener('click', () => setOpen(false));
    }

    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        if (isBusy) return;
        state = {
          messages: [{ role: 'bot', text: WELCOME_TEXT }],
          suggestions: DEFAULT_SUGGESTIONS,
        };
        saveState();
        renderMessages();
      });
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && chatWindow.classList.contains('open')) {
        setOpen(false);
      }
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      sendMessage(input.value);
    });

    renderMessages();

    try {
      if (sessionStorage.getItem(OPEN_STATE_KEY) === '1') {
        setOpen(true);
      }
    } catch (_) {}
  });
})();
