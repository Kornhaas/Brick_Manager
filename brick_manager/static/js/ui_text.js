/* German presentation only; request keys, status values and catalog data stay intact. */
(() => {
  const data = JSON.parse(document.getElementById('ui-language')?.textContent || '{}');
  const exact = data.messages || {};
  const translated = new Set(Object.values(exact));
  const patterns = (data.patterns || []).map(([pattern, replacement]) => [new RegExp(pattern), replacement]);
  function message(value, fallback = 'Der Vorgang konnte nicht abgeschlossen werden. Bitte versuche es erneut.') {
    const text = String(value ?? '');
    if (Object.prototype.hasOwnProperty.call(exact, text)) return exact[text];
    if (translated.has(text)) return text;
    for (const [pattern, replacement] of patterns) {
      const match = text.match(pattern);
      if (match) return replacement.replace(/\{(\d+)\}/g, (_, index) => match[Number(index) + 1] ?? '');
    }
    return fallback;
  }
  function escape(value) {
    return String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[character]));
  }
  function location(value) {
    const text = String(value || 'Fundort ungeklärt');
    if (['Not Specified', 'Location: Unknown, Level: Unknown, Box: Unknown'].includes(text)) return 'Fundort ungeklärt';
    return text.replace(/^Location: /, 'Ort: ').replace(', Level: ', ', Ebene: ');
  }
  window.BrickUI = Object.freeze({message, escape, location,
    statusLabel: value => data.statuses?.[value] || (Object.values(data.statuses || {}).includes(value) ? value : message(value, 'Unbekannt')),
    number: value => Number(value).toLocaleString('de-DE'),
    tableLanguage: Object.freeze({
      emptyTable: 'Keine Einträge vorhanden', info: '_START_ bis _END_ von _TOTAL_ Einträgen',
      infoEmpty: 'Keine Einträge', infoFiltered: '(aus _MAX_ Einträgen gefiltert)',
      lengthMenu: '_MENU_ Einträge pro Seite', loadingRecords: 'Wird geladen …',
      processing: 'Wird verarbeitet …', search: 'Suchen:', zeroRecords: 'Keine passenden Einträge gefunden',
      paginate: {first: 'Erste', last: 'Letzte', next: 'Weiter', previous: 'Zurück'},
      aria: {sortAscending: ': aufsteigend sortieren', sortDescending: ': absteigend sortieren'}
    })
  });
})();
