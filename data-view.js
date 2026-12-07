'use strict';
const stages = ['W', 'N1', 'N2', 'N3', 'R'];
const format = new Intl.NumberFormat('zh-CN');
const byId = id => document.getElementById(id);
const dataset = byId('dataset');
const recording = byId('recording');
for (const source of sleepData.sources) dataset.add(new Option(source.name, source.id));
byId('datasets').textContent = sleepData.sources.length;
byId('nights').textContent = sleepData.recordings.length;
byId('epochs').textContent = format.format(sleepData.counts.reduce((sum, row) => sum + row.count, 0));
function render() {
  const d = dataset.value;
  const r = recording.value;
  const rows = sleepData.counts.filter(row => (!d || row.source === d) && (!r || row.id === r));
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  byId('filtered').textContent = '当前筛选 · '+format.format(total)+' 个窗口。W 为清醒，R 为快速眼动睡眠。';
  byId('distribution').replaceChildren(...stages.map(stage => {
    const count = rows.filter(row => row.stage === stage).reduce((sum, row) => sum + row.count, 0);
    const item = document.createElement('div');
    item.className = 'stage';
    const label = document.createElement('strong');
    label.textContent = stage;
    const bar = document.createElement('meter');
    bar.max = total || 1;
    bar.value = count;
    bar.setAttribute('aria-label', stage+' 窗口占比');
    const value = document.createElement('output');
    value.textContent = format.format(count);
    item.append(label, bar, value);
    return item;
  }));
}
function updateRecordings() {
  recording.replaceChildren(new Option('全部记录', ''));
  for (const row of sleepData.recordings.filter(row => !dataset.value || row.source === dataset.value)) {
    recording.add(new Option(row.id, row.id));
  }
  render();
}
for (const source of sleepData.sources) {
  const item = document.createElement('div');
  item.className = 'source';
  const link = document.createElement('a');
  link.href = source.url;
  link.textContent = source.name + ' ' + source.version;
  const license = document.createElement('a');
  license.href = source.licenseUrl;
  license.textContent = source.license;
  const details = document.createElement('p');
  details.append(license);
  item.append(link, details);
  byId('sources').append(item);
}
dataset.addEventListener('change', updateRecordings);
recording.addEventListener('change', render);
updateRecordings();
