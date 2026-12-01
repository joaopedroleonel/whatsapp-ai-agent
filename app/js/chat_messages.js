const plainText = (el) => {
  let text = '';
  const walk = (node) => {
    for (const child of node.childNodes) {
      if (child.nodeType === Node.TEXT_NODE) text += child.nodeValue;
      else if (child.dataset?.plainText) text += child.dataset.plainText;
      else if (child.tagName === 'BR') text += '\n';
      else if (child.nodeType === Node.ELEMENT_NODE) walk(child);
    }
  };
  walk(el);
  return text.trim();
};

const voiceOf = (bubble) => {
  if (!has('voice', bubble)) return null;
  const slider = query('voiceSlider', bubble);
  const time = (query('meta', bubble)?.innerText.match(/\d{1,2}:\d{2}/) || [''])[0];
  const from = (query('sender', bubble)?.getAttribute('aria-label') || '').replace(/:$/, '');
  return {time, from, duration: Number(slider?.getAttribute('aria-valuemax')) || 0};
};

const panel = query('chatOpen');
const messages = (panel ? queryAll('message', panel) : []).flatMap((bubble) => {
  const id = bubble.dataset.id || bubble.dataset.testid;
  const fromMe = has('mine', bubble);
  const voice = voiceOf(bubble);
  if (voice) return [{id, date: '', time: voice.time, from: voice.from, fromMe, text: '', voice: true, duration: voice.duration}];
  const header = query('header', bubble);
  if (!header) return [];
  const [, time = '', date = '', from = ''] = /\[(.+?), (.+?)\] (.*?):/.exec(header.dataset.prePlainText || '') || [];
  const text = query('text', header);
  return [{
    id, date, time, from, fromMe,
    text: text ? plainText(text) : '',
    raw: from ? undefined : header.dataset.prePlainText,
  }];
});

const me = messages.find((m) => m.fromMe)?.from;
const contact = messages.find((m) => !m.fromMe)?.from;
return messages.map((m) => ({ ...m, to: m.fromMe ? contact : me }));
