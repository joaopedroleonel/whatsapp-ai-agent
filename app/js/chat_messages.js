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

const panel = query('chatOpen');
const messages = (panel ? queryAll('message', panel) : []).flatMap((bubble) => {
  const header = query('header', bubble);
  if (!header) return [];
  const [, time = '', date = '', from = ''] = /\[(.+?), (.+?)\] (.*?):/.exec(header.dataset.prePlainText || '') || [];
  const text = query('text', header);
  return [{
    id: bubble.dataset.id || bubble.dataset.testid,
    date, time, from,
    fromMe: has('mine', bubble),
    text: text ? plainText(text) : '',
    raw: from ? undefined : header.dataset.prePlainText,
  }];
});

const me = messages.find((m) => m.fromMe)?.from;
const contact = messages.find((m) => !m.fromMe)?.from;
return messages.map((m) => ({ ...m, to: m.fromMe ? contact : me }));
