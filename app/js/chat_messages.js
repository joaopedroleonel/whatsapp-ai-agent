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

const kindOf = (bubble, summary) => {
  if (has('voice', bubble)) return 'voice';
  if (has('image', bubble)) return 'image';
  if (has('location', bubble)) return 'location';
  if (has('contact', bubble)) return 'contact';
  if (has('sticker', bubble)) return 'sticker';
  if (/\sVídeo\s/.test(summary)) return 'video';
  if (/Nome do documento: /.test(summary)) return 'document';
  if (has('header', bubble)) return 'text';
  return 'other';
};

const timeOf = (header, summary) => {
  const fromHeader = /^\[(\d{1,2}:\d{2})/.exec(header);
  if (fromHeader) return fromHeader[1];
  const fromSummary = summary.match(/\d{1,2}:\d{2}/g);
  return fromSummary ? fromSummary[fromSummary.length - 1] : '';
};

const rendered = (bubble) => bubble.innerText.trim() || bubble.querySelector('img');

const panel = query('chatOpen');
return (panel ? queryAll('message', panel) : []).filter(rendered).map((bubble) => {
  const summary = query('summary', bubble)?.getAttribute('aria-label') || '';
  const header = query('header', bubble)?.dataset.prePlainText || '';
  const quote = query('quote', bubble);
  const quoted = quote ? queryAll('text', quote) : [];
  const own = queryAll('text', bubble).filter((el) => !closest('quote', el));
  const message = {
    id: bubble.dataset.id,
    fromMe: has('mine', bubble),
    kind: kindOf(bubble, summary),
    time: timeOf(header, summary),
    text: own.map(plainText).join('\n').trim(),
  };
  if (quoted.length) message.quote = quoted.map(plainText).join(' ').trim();
  if (message.kind === 'voice') message.duration = Number(query('voiceSlider', bubble)?.getAttribute('aria-valuemax')) || 0;
  if (message.kind === 'document') message.name = (/Nome do documento: (.+?\.\w{1,5})(?:\.|\s|$)/.exec(summary) || [, 'arquivo'])[1];
  return message;
});
