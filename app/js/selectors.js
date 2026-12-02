const SELECTORS = {
  chatRow: '[role="grid"] [role="row"]',
  rowName: '[role="gridcell"] span[title]',
  unreadBadge: '[aria-label*="não lida" i]',
  listPill: '[role="group"] span[title]',
  selected: '[aria-selected="true"]',
  popup: '[role="dialog"], [aria-modal="true"]',
  message: '[role="row"] > [data-id]',
  summary: '[aria-label]',
  mine: '[aria-label="Você:"]',
  quote: '[aria-label="Mensagem citada"]',
  voice: '[aria-label="Mensagem de voz"]',
  voicePlay: 'button[aria-label*="mensagem de voz" i]',
  voiceSlider: '[role="slider"][aria-valuemax]',
  image: '[aria-label="Abrir imagem"]',
  location: '[aria-label="Abrir localização no mapa"]',
  chatOpen: '#main',
  header: '[data-pre-plain-text]',
  text: '[data-testid~="selectable-text"]',
  sticker: '[data-testid="sticker-container"]',
  contact: '[data-testid="vcard-msg"]',
};

const query = (key, root = document) => root.querySelector(SELECTORS[key]);
const queryAll = (key, root = document) => [...root.querySelectorAll(SELECTORS[key])];
const closest = (key, el) => el?.closest(SELECTORS[key]) || null;
const has = (key, root) => !!query(key, root);
