# 眠屿 Sleep Isle

眠屿是一个睡眠分期研究工作台，提供预测时间轴、DREAMT 模型评估和公开分期标注浏览。

| 入口 | 内容 |
|---|---|
| [睡眠工作台](index.html) | 打开预测 CSV、查看时间轴和导出报告 |
| [本次训练与模型权重](training/README.md) | 可复现的 BIDSleep 心率 Transformer，含独立测试结果 |
| [DREAMT 历史评估](research.html) | 交付包存档的 Transformer 与随机森林指标 |
| [公开数据浏览](data.html) | 按来源与记录筛选睡眠阶段分布，下载数据 |
| [数据库与代码](交付包_数据库与代码) | SQLite、Excel、分期标注、评估结果和重建脚本 |

下载仓库后，在浏览器中打开 `index.html` 即可使用。Excel 版包含 SQLite 的 11 张数据表和一个概览页。

公开分期来自 [Sleep-EDF Expanded](https://doi.org/10.13026/C2X676) 和 [CAP Sleep Database](https://doi.org/10.13026/C2VC79)，共 4 条记录和 7,591 个 30 秒窗口。两套标注均按 [ODC Attribution 1.0](https://opendatacommons.org/licenses/by/1-0/) 提供。补充标注未用于原 DREAMT 模型的训练或评估。
