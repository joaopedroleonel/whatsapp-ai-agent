const rows = queryAll('chatRow');
const position = (row) => (row ? Math.round(row.getBoundingClientRect().top) : null);
const nameOf = (row) => query('rowName', row)?.title;

const focused = closest('chatRow', document.activeElement);
const target = rows.find((row) => nameOf(row) === ARGS.name);
const selected = rows.find((row) => has('selected', row));
const popup = query('popup');

return {
  focused: position(focused),
  target: position(target),
  selectedName: selected ? nameOf(selected) : null,
  chatOpen: has('chatOpen', document),
  hidden: document.visibilityState === 'hidden',
  popup: popup ? (popup.innerText || '').trim().split('\n')[0].slice(0, 60) || 'untitled' : null,
};
