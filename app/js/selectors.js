const SELECTORS = {
  chatRow: '[role="grid"] [role="row"]',
  rowName: '[role="gridcell"] span[title]',
  unreadBadge: '[aria-label*="não lida" i]',
  selected: '[aria-selected="true"]',
  popup: '[role="dialog"], [aria-modal="true"]',
  message: '[role="row"] > [data-id]',
  mine: '[aria-label="Você:"]',
  voice: '[aria-label="Mensagem de voz"]',
  voicePlay: 'button[aria-label*="mensagem de voz" i]',
  voiceSlider: '[role="slider"][aria-valuemax]',
  chatOpen: '#main',
  header: '[data-pre-plain-text]',
  text: '[data-testid="selectable-text"]',
};

const query = (key, root = document) => root.querySelector(SELECTORS[key]);
const queryAll = (key, root = document) => [...root.querySelectorAll(SELECTORS[key])];
const closest = (key, el) => el?.closest(SELECTORS[key]) || null;
const has = (key, root) => !!query(key, root);
