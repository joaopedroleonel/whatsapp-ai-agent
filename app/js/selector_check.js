const report = {};
const check = (key, roots, required = true) => {
  const index = SELECTORS[key].findIndex((s) => roots.some((root) => root.querySelector(s)));
  if (index >= 0 || required) report[key] = index;
};

check('chatRow', [document]);
const rows = queryAll('chatRow');
if (rows.length) {
  check('rowName', rows);
  check('unreadBadge', rows, false);
}

const panel = query('chatOpen');
if (panel) {
  check('message', [panel]);
  const bubbles = queryAll('message', panel);
  if (bubbles.length) {
    check('header', bubbles);
    check('text', bubbles, false);
    check('mine', bubbles, false);
    check('voice', bubbles, false);
    check('voicePlay', bubbles.filter((b) => has('voice', b)), false);
  }
}

return report;
