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
return (panel ? queryAll('message', panel) : []).flatMap((bubble) => {
  const message = {
    id: bubble.dataset.id || bubble.dataset.testid,
    fromMe: has('mine', bubble),
    time: (query('meta', bubble)?.innerText.match(/\d{1,2}:\d{2}/) || [''])[0],
  };
  if (has('voice', bubble)) {
    const duration = Number(query('voiceSlider', bubble)?.getAttribute('aria-valuemax')) || 0;
    return [{...message, text: '', voice: true, duration}];
  }
  const header = query('header', bubble);
  if (!header) return [];
  const text = query('text', header);
  return [{...message, text: text ? plainText(text) : ''}];
});
