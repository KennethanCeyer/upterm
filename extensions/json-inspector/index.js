// upterm built-in extension: JSON Line Inspector

upterm.registerExtension('json-inspector', {
  onOutput(payload) {
    const text = (payload && payload.text ? payload.text : '').trim();
    if (!text.startsWith('{') || !text.endsWith('}')) return [];
    try {
      const obj = JSON.parse(text);
      if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return [];
      const keys = Object.keys(obj);
      return [{
        kind: 'json',
        title: `JSON Object (${keys.length} keys)`,
        subtitle: keys.slice(0, 6).join(', ')
      }];
    } catch (_) {
      return [];
    }
  }
});
