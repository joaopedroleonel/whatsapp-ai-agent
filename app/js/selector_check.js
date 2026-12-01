const missing = [];
const checked = [];
const check = (key, roots, required = true) => {
  const found = roots.some((root) => root.querySelector(SELECTORS[key]));
  if (found) checked.push(key);
  else if (required) missing.push(key);
};

check('chatRow', [document]);
const rows = queryAll('chatRow');
if (rows.length) check('rowName', rows);

const panel = query('chatOpen');
if (panel) {
  check('message', [panel]);
  const bubbles = queryAll('message', panel);
  if (bubbles.length) {
    check('header', bubbles, false);
    check('text', bubbles, false);
    check('mine', bubbles, false);
    check('voice', bubbles, false);
    check('voicePlay', bubbles.filter((b) => has('voice', b)), false);
  }
}

return {missing, checked};
