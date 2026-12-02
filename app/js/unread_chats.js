return queryAll('chatRow').flatMap((row) => {
  const badge = query('unreadBadge', row);
  if (!badge) return [];
  const count = (badge.getAttribute('aria-label') || badge.textContent || '').match(/\d+/);
  return [{
    name: query('rowName', row)?.title,
    unread: count ? Number(count[0]) : 1,
    lists: queryAll('listPill', row).map((pill) => pill.title),
  }];
});
