const messages = [...document.querySelectorAll('[data-pre-plain-text]')].flatMap((el) => {
  const bubble = el.closest('[data-testid^="conv-msg-"]');
  if (!bubble) return [];
  const [, time = '', date = '', from = ''] = /\[(.+?), (.+?)\] (.*?):/.exec(el.dataset.prePlainText || '') || [];
  return [{
    id: bubble.dataset.testid,
    date, time, from,
    fromMe: !!bubble.querySelector('[data-testid="msg-meta"] [aria-label], [data-icon="tail-out"]'),
    text: (el.querySelector('[data-testid="selectable-text"]')?.textContent || '').trim(),
    raw: from ? undefined : el.dataset.prePlainText,
  }];
});

const me = messages.find((m) => m.fromMe)?.from;
const contact = messages.find((m) => !m.fromMe)?.from;
return JSON.stringify(messages.map((m) => ({ ...m, to: m.fromMe ? contact : me })));
