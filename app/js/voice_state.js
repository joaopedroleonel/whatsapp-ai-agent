const bubble = queryAll('message', query('chatOpen') || document).find((b) => (b.dataset.id || b.dataset.testid) === ARGS.id);
const button = bubble && query('voicePlay', bubble);
if (!button) return null;
button.scrollIntoView({block: 'nearest'});
const rect = button.getBoundingClientRect();
const duration = Number(query('voiceSlider', bubble)?.getAttribute('aria-valuemax')) || 0;
return {
  x: rect.x + rect.width / 2,
  y: rect.y + rect.height / 2,
  playing: /^(pausar|pause)/i.test(button.getAttribute('aria-label') || ''),
  duration,
  loaded: duration > 0 && !Number.isInteger(duration),
};
