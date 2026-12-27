const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');

test('each PDF and confirmation use only the selected size', async () => {
    const element = () => ({
        addEventListener(event, callback) { this[event] = callback; },
        dispatchEvent(event) { this[event.type](); },
        append() {}, replaceChildren() {}, click() {}
    });
    const nodes = {};
    const document = {
        ...element(), createElement: element, querySelector: () => ({content: 'test'}),
        getElementById: id => nodes[id] ??= element()
    };
    const format = document.getElementById('label-format');
    format.value = 'avery_3474';
    const requests = [];
    const marks = ['avery_3474', 'avery_3657'].map(label_format => ({label_format, key: label_format}));
    const fetch = async (path, options) => {
        if (options.body) requests.push([path, JSON.parse(options.body)]);
        return {ok: true, json: async () => ({marks}), blob: async () => new Blob()};
    };
    vm.runInNewContext(readFileSync('brick_manager/static/js/label_marks.js','utf8'),
        {document, fetch, window: {confirm: () => true}, URL, Event, setTimeout: fn => fn()});
    document.DOMContentLoaded();
    await new Promise(resolve => setImmediate(resolve));
    const download = nodes['marked-label-download'];
    const confirm = nodes['marked-label-confirm'];
    await download.click();
    assert.deepEqual(requests[0][1].marks,[{key:'avery_3474'}]);
    format.value = 'avery_3657';
    format.change();
    assert.equal(confirm.disabled,true);
    await download.click();
    assert.deepEqual(requests[1][1].marks,[{key:'avery_3657'}]);
    await confirm.click();
    assert.equal(requests[2][0],'/warehouse/label-marks/printed');
    assert.deepEqual(requests[2][1].marks,[{key:'avery_3657'}]);
});
