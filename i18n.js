'use strict';
let language = 'zh';
try { language = localStorage.getItem('sleep-ui-language') === 'en' ? 'en' : 'zh'; } catch {}
const translations = {
 '眠屿 · 睡眠研究工作台':'Dream Isle · Sleep Research Workspace',
 '眠屿 · 睡眠研究报告':'Dream Isle · Sleep Research Report',
 '睡眠阶段研究 · 浏览器本地分析':'Sleep stage research · Local browser analysis',
 '使用指南 ↗':'User guide ↗',
 '读懂夜晚，记录每一次休息。':'Understand your nights. Follow your rest.',
 '导入模型预测，探索整夜睡眠结构。':'Import model predictions and explore your sleep patterns.',
 '演示模式 · 非真实测量':'Demo mode · Synthetic data',
 '已导入 · 模型预测结果':'Imported · Model predictions',
 '开始你的分析':'Start your analysis',
 '导入 predictions.csv 查看真实模型结果':'Import predictions.csv to view model results',
 '拖拽 CSV 文件到这里':'Drop a CSV file here',
 '支持预测结果 / 原始 64 Hz 数据':'Prediction results / Raw 64 Hz data',
 '上限 200 MB · 不上传服务器':'Up to 200 MB · No server upload',
 '选择 CSV 文件':'Choose CSV file', '导入CSV':'Import CSV',
 '正在显示内置示例。导入后将替换当前图表。':'Showing a built-in example. Import a file to replace this chart.',
 '恢复演示':'Reset demo', '下载示例 CSV':'Download sample CSV',
 '还没有预测结果？':'No predictions yet?',
 '先在 Notebook 中使用原有 Python 模型生成文件：':'Generate predictions using the original Python model in your notebook:',
 '之后选择 report 文件夹中的 predictions.csv。单独的 HTML 不能运行 Python 的 joblib 模型。':'Then select predictions.csv from the report folder. This HTML page cannot run Python joblib models.',
 '从数据到报告':'From data to report',
 'Python 模型识别睡眠阶段':'Identify sleep stages with Python',
 '导入预测 CSV 可视化':'Import predictions to visualize',
 '探索时间段并导出报告':'Explore time ranges and export a report',
 '模型标签：W / N1 / N2 / N3 / R。分析结果用于研究，不能用于诊断。':'Model labels: W / N1 / N2 / N3 / R. Research use only; not for diagnosis.',
 '时间范围统计':'Selected range statistics', '有效分析时长':'Valid analysis duration',
 '仅统计有效 30 秒窗口':'Valid 30-second windows only', '预测睡眠时长':'Predicted sleep duration',
 '平均模型投票比例':'Average model vote fraction', '不是准确率或医学评分':'Not accuracy or a medical score',
 '夜间睡眠轨迹':'Your sleep timeline', '全部时间 · 每格 30 秒':'Full timeline · 30 seconds per window',
 '查看范围':'View range', '全部记录':'All records', '分钟':'min',
 '睡眠阶段随时间变化图':'Sleep stages over time',
 '悬停或点击图表查看该时间窗；也可用下方滑块选择。':'Hover over or click the chart, or select a window using the slider below.',
 '范围起点':'Range start', '移动时间范围':'Move time range', '查看时间窗':'Inspect window',
 '查看单个时间窗':'Inspect a single window', '睡眠阶段分布':'Sleep stage distribution',
 '随查看范围同步更新':'Updates with the selected range', '你的夜间观察':'Nightly observations',
 '阶段比例是模型输出的描述，不用于判断睡眠是否健康。':'Stage proportions describe model outputs and do not indicate sleep health.',
 '给明天留一点记录':'Leave a note for tomorrow',
 '记录作息、睡前活动和第二天的感受，观察自己的变化。这是固定提醒，未由 DREAMT 验证改善效果。':'Record your schedule, bedtime activities, and how you feel the next day. This general reminder has not been validated by DREAMT to improve sleep.',
 '下载当前范围报告 ↓':'Download range report ↓',
 '眠屿 · 研究原型。DREAMT 不含睡眠改善干预效果标签，本页面不提供治疗建议。数据仅保留在当前页面内存；刷新后需重新导入。':'Dream Isle · Research prototype. DREAMT has no labels for sleep intervention outcomes. This page provides no treatment advice. Data stays in page memory; import again after refreshing.',
 '如何使用眠屿':'How to use Dream Isle',
 '① 首次打开显示合成演示数据，帮助你体验图表。':'① Explore the chart using the synthetic demo shown on first launch.',
 '② 在原 Python 项目运行预测，把生成的 predictions.csv 拖入页面。':'② Run predictions in the original Python project and drop predictions.csv onto this page.',
 '③ 切换时间范围，拖动滑块或点选图表，查看阶段及模型投票比例。':'③ Change the time range, move the sliders, or click the chart to inspect stages and model votes.',
 '④ 下载当前范围的 Markdown 报告。原始 CSV 只检查表头，不会在网页中自动完成 AI 预测。':'④ Download a Markdown report for the selected range. Raw CSV files are checked for headers only; this page does not run AI predictions.',
 '预测文件必须包含 start_second、predicted_stage、model_vote_fraction，阶段为 W、N1、N2、N3 或 R。文件需按时间递增，每行表示一个 30 秒窗口。':'Prediction files must contain start_second, predicted_stage, and model_vote_fraction. Stages must be W, N1, N2, N3, or R. Rows must be in increasing time order; each row represents a 30-second window.',
 '开始探索':'Start exploring', '清醒':'Awake', '浅睡 N1':'Light N1', '浅睡 N2':'Light N2', '深睡 N3':'Deep N3',
 '合成演示':'Synthetic demo', 'CSV 引号格式不正确':'Invalid CSV quoting', 'CSV 引号未闭合':'Unclosed CSV quote',
 '文件为空':'The file is empty',
 '不是预测结果，也不是兼容的原始数据。缺少列：':'Unsupported prediction or raw data file. Missing columns: ',
 '行列数不一致':'has an inconsistent number of columns',
 '行无效：检查阶段、投票比例及时间窗是否重叠':'is invalid: check the stage, vote fraction, and overlapping windows',
 '文件没有预测数据':'The file contains no predictions',
 '文件超过 200 MB，请导入较小的 predictions.csv。':'File exceeds 200 MB. Import a smaller predictions.csv.',
 '正在读取 ':'Reading ',
 '检测到原始传感器数据表头。尚未检查完整信号，也未进行预测。':'Raw sensor data headers detected. Full signals have not been checked and no predictions have been made.',
 '请用 sleep_ai.py 生成 report/predictions.csv 后导入。当前图表保持原状态。':'Use sleep_ai.py to generate report/predictions.csv, then import it. The current chart is unchanged.',
 '请先用 Python 模型生成 predictions.csv':'Generate predictions.csv using the Python model first',
 '已导入 ':'Imported ', '个有效时间窗。':'valid windows.',
 '。当前图表保持原状态。':'. The current chart is unchanged.',
 '记录起点相对时间':'Time relative to recording start',
 '当前范围中，':'In this range, ', '占比最高（':' has the largest share (', '）':')',
 '演示 · ':'Demo · ', '模型投票 ':'Model vote ',
 '已恢复合成演示数据，不代表任何人的真实睡眠。':'Synthetic demo restored. It does not represent anyone’s actual sleep.',
 '该时间段缺少有效预测窗口，未计入统计。':'This interval has no valid prediction window and is excluded from statistics.',
 '来源：':'Source: ', '模式：':'Mode: ', '，非真实测量':', not real measurements',
 '导入的模型预测结果':'Imported model predictions', '时间范围：':'Time range: ',
 '（不是准确率）':' (not accuracy)',
 '仅计入有效窗口，不是临床睡眠效率。模型结果不能用于诊断。':'Only valid windows are included. This is not clinical sleep efficiency. Model results cannot be used for diagnosis.',
 '生活记录提醒：记录作息与次日感受；该提醒未由 DREAMT 验证改善效果。':'Journal reminder: record your schedule and how you feel the next day. DREAMT has not validated this reminder to improve sleep.',
 '眠屿':'Dream Isle', ' 分钟':' min', ' 分':' min', '第 ':'Row ', '：':': '
};
const translationEntries = Object.entries(translations).sort((a,b)=>b[0].length-a[0].length);
function tr(value) {
 if (language !== 'en') return value;
 // A single pass avoids translating text inserted by a prior replacement.
 return String(value).replace(translationPattern, match=>translations[match]);
}
const translationPattern = new RegExp(translationEntries.map(([key])=>key.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|'),'g');
const staticText = [];
const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
while (walker.nextNode()) {
 const node = walker.currentNode;
 if (!['SCRIPT','STYLE'].includes(node.parentElement.tagName) && /[\u3400-\u9fff]/.test(node.nodeValue)) staticText.push([node,node.nodeValue]);
}
const staticLabels = [...document.querySelectorAll('[aria-label]')].map(node=>[node,node.getAttribute('aria-label')]);
let statusSource = '正在显示内置示例。导入后将替换当前图表。';
function initializeLanguage() {
 const switcher = document.createElement('div');
 switcher.className = 'language-switch';
 switcher.setAttribute('role','group');
 switcher.innerHTML = '<button type="button" data-language="zh" lang="zh-CN">中文</button><button type="button" data-language="en" lang="en">English</button>';
 document.querySelector('header').insertBefore(switcher, document.getElementById('help'));
 function applyLanguage() {
  const selectedWindow = Number($('inspect').value);
  staticText.forEach(([node,original])=>node.nodeValue=tr(original));
  staticLabels.forEach(([node,original])=>node.setAttribute('aria-label',tr(original)));
  document.documentElement.lang = language === 'en' ? 'en' : 'zh-CN';
  document.title = tr('眠屿 · 睡眠研究工作台');
  switcher.setAttribute('aria-label',language === 'en' ? 'Interface language' : '界面语言');
  switcher.querySelectorAll('button').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.language === language)));
  Object.assign(names,{W:tr('清醒'),R:'REM',N1:tr('浅睡 N1'),N2:tr('浅睡 N2'),N3:tr('深睡 N3')});
  $('legend').innerHTML=stages.map(s=>`<span><i class="dot" style="background:${colors[s]}"></i>${names[s]}</span>`).join('');
  $('mode').textContent=tr(isDemo?'演示模式 · 非真实测量':'已导入 · 模型预测结果');
  render(); inspect(Math.min(selectedWindow,visible.length-1));
  $('status').textContent=tr(statusSource);
 }
 switcher.addEventListener('click',event=>{
  const button=event.target.closest('[data-language]');
  if (!button) return;
  language=button.dataset.language;
  try { localStorage.setItem('sleep-ui-language',language); } catch {}
  applyLanguage();
 });
 applyLanguage();
}
