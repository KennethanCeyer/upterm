// upterm built-in extension: Git Branch Indicator

upterm.registerExtension('git-status', {
  onOutput(payload) {
    const text = payload && payload.text ? payload.text : '';
    const m = text.match(/On branch ([A-Za-z0-9._\/-]+)/);
    if (!m) return [];
    const dirty = text.includes('Changes not staged') || text.includes('Untracked files');
    return [{
      kind: 'badge',
      title: `git:${m[1]}`,
      subtitle: dirty ? 'modified' : 'clean'
    }];
  }
});
