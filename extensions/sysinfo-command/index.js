// Sample third-party @command plugin for upterm

upterm.registerExtension('sysinfo-command', {});

upterm.registerCommand('sysinfo-command', 'sysinfo', 'Runtime summary', () => {
  return { ok: true, plugin: 'sysinfo-command', api: upterm.apiVersion };
});

upterm.registerCommand('sysinfo-command', 'calc', 'Safe arithmetic eval', (ctx) => {
  const expr = String((ctx && ctx.args) || '').trim();
  if (!/^[0-9+\-*/().\s]+$/.test(expr)) {
    return { ok: false, error: 'only numeric arithmetic expressions are allowed' };
  }
  const value = Function('return (' + expr + ')')();
  return { ok: true, expr: expr, value: value };
});
