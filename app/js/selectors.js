const SELECTORS = {
  chatRow: ['[role="grid"] [role="row"]', '[data-testid^="list-item-"]'],
  rowName: ['[data-testid="cell-frame-title"] span[title]', '[role="gridcell"] span[title]'],
  unreadBadge: ['[aria-label*="não lida" i], [aria-label*="unread" i]', '[data-testid="icon-unread-count"]'],
  selected: ['[aria-selected="true"]'],
  chatOpen: ['#main', '[data-testid="conversation-panel-messages"]'],
  popup: ['[role="dialog"], [aria-modal="true"]', '[data-animate-modal-popup]'],
  message: ['[role="row"] > [data-id]', '[data-testid^="conv-msg-"]'],
  header: ['[data-pre-plain-text]'],
  text: ['[data-testid="selectable-text"]'],
  mine: ['[aria-label="Você:"], [aria-label="You:"]', '[data-testid="msg-meta"] [aria-label]', '[data-icon="tail-out"]'],
  sender: ['span[aria-label$=":"]'],
  meta: ['[data-testid="msg-meta"]'],
  voice: ['[aria-label="Mensagem de voz"], [aria-label="Voice message"]', '[role="slider"][aria-valuemax]'],
  voicePlay: ['button[aria-label*="mensagem de voz" i], button[aria-label*="voice message" i]', 'button[tabindex="0"]'],
  voiceSlider: ['[role="slider"][aria-valuemax]'],
};

const FALLBACKS = new Set();

const firstMatch = (key, find) => {
  const list = SELECTORS[key];
  for (let i = 0; i < list.length; i++) {
    const found = find(list[i]);
    if (found) {
      if (i) FALLBACKS.add(key);
      return found;
    }
  }
  return null;
};

const query = (key, root = document) => firstMatch(key, (s) => root.querySelector(s));
const queryAll = (key, root = document) => firstMatch(key, (s) => {
  const all = [...root.querySelectorAll(s)];
  return all.length ? all : null;
}) || [];
const closest = (key, el) => (el ? firstMatch(key, (s) => el.closest(s)) : null);
const has = (key, root) => !!query(key, root);
