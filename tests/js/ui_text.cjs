const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');
const source = readFileSync('brick_manager/static/js/ui_text.js', 'utf8');

function language() {
  const data = { messages: { 'No token found to test': 'Kein gespeicherter Token zum Prüfen vorhanden.' },
    statuses: { sealed: 'Originalverpackt', unknown: 'Unbekannt', konvolut: 'Konvolut' },
    patterns: [['^Token is valid! Connected as user: (.+)$', 'Token ist gültig. Verbunden mit Konto: {0}']] };
  const context = vm.createContext({ document: { getElementById: () => ({textContent: JSON.stringify(data)}) }, window: {} });
  vm.runInContext(source, context);
  return context.window.BrickUI;
}

test('known API messages are German and unknown upstream text uses the German fallback', () => {
  const ui = language();
  assert.equal(ui.message('No token found to test'), 'Kein gespeicherter Token zum Prüfen vorhanden.');
  assert.equal(ui.message('Connection to upstream failed', 'Verbindung fehlgeschlagen.'), 'Verbindung fehlgeschlagen.');
  assert.equal(ui.message(undefined), 'Der Vorgang konnte nicht abgeschlossen werden. Bitte versuche es erneut.');
});

test('message parameters keep their original content and HTML escaping is explicit', () => {
  const ui = language();
  const result = ui.message('Token is valid! Connected as user: <img src=x>');
  assert.equal(result, 'Token ist gültig. Verbunden mit Konto: <img src=x>');
  assert.equal(ui.escape(result), 'Token ist gültig. Verbunden mit Konto: &lt;img src=x&gt;');
});

test('German status captions keep the original machine value unchanged', () => {
  const status = { value: 'sealed' };
  assert.equal(language().statusLabel(status.value), 'Originalverpackt');
  assert.equal(status.value, 'sealed');
  assert.equal(language().statusLabel('Konvolut'), 'Konvolut');
  assert.equal(language().statusLabel('Originalverpackt'), 'Originalverpackt');
});

test('generated address captions are German while literal addresses are preserved', () => {
  const ui = language();
  assert.equal(ui.location('Location: West Wing, Level: A, Box: 7'), 'Ort: West Wing, Ebene: A, Box: 7');
  assert.equal(ui.location('Unknown user shelf'), 'Unknown user shelf');
  assert.equal(ui.location('Location: Unknown, Level: Unknown, Box: Unknown'), 'Fundort ungeklärt');
});

test('numbers and DataTables controls use German without another network dependency', () => {
  const ui = language();
  assert.equal(ui.number(1234.5), '1.234,5');
  assert.equal(ui.tableLanguage.search, 'Suchen:');
  assert.equal(ui.tableLanguage.paginate.next, 'Weiter');
  assert.equal(ui.tableLanguage.url, undefined);
});
