# 眠屿睡眠分期 Transformer

此模型使用手表瞬时心率，为每个 30 秒窗口输出一个阶段，阶段顺序为 `W、N1、N2、N3、R`。它沿用项目记录的两层、四头、64 维 Transformer 结构。每个窗口提取心率的均值、标准差、最小值和最大值。模型使用当前窗口和之前最多 10 个窗口，不使用未来数据。每个有效窗口至少有两个在 25–240 bpm 范围内的采样点。

训练使用 [BIDSleep 1.0.1](https://doi.org/10.13026/rees-1092) 的全部 47 位参与者首晚数据，按 `recStart` 对齐专家标签 `expert_label`。按参与者分为训练 31 人、验证 8 人、测试 8 人。归一化与类别权重使用训练集拟合，验证集宏平均 F1 决定保存轮次，最后用保存的权重评估测试集。训练脚本逐个核对输入文件的 SHA-256。

- [Safetensors 权重](../models/bidsleep-hr-transformer/bidsleep_hr_transformer.safetensors)包含模型参数和训练集归一化参数。
- [评估与溯源](../models/bidsleep-hr-transformer/metrics.json)记录每轮指标、测试混淆矩阵、各阶段指标、多数类基线、训练配置和文件哈希。

本次实验只使用心率，适用输入为 BIDSleep 格式。BIDSleep 受试者以健康成人为主，参考标签来自经专家复核的 Dreem EEG。结果范围限于这次划分，跨设备、跨人群表现和临床用途尚未验证。原 DREAMT 指标为交付包存档。

数据来源为 Song、Zhang、Zhou 与 Dutta 的 [BIDSleep 数据集](https://physionet.org/content/bidsleep-dataset/1.0.1/)，按 [ODC Attribution 1.0](https://opendatacommons.org/licenses/by/1-0/) 提供。GitHub 仓库提供训练代码和产物，原始信号及专家标签从 PhysioNet 下载。

## 留出测试结果

用 8 位留出参与者的 6,800 个窗口评估第 14 轮权重。宏平均 F1 为 **0.407**，准确率为 **46.72%**，平衡准确率为 **40.59%**。始终预测训练集多数类的基线宏平均 F1 为 0.109。N1 是表现最弱的阶段，F1 为 0.158。使用同一 CPU 环境重跑后，训练曲线、测试指标和权重文件的 SHA-256 均完全一致。

## 从仓库根目录重建

以下命令适用于 Windows PowerShell 和 Python 3.14。安装 CPU 版 PyTorch 后再安装其他依赖。

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -r training/requirements.txt
& $py training/bidsleep.py --data ../bidsleep-data
& $py training/train.py --data ../bidsleep-data --output ../bidsleep-model --epochs 16 --threads 4
```

## 用已训练权重推理

`--recording` 指向包含无表头 `hr.csv` 的 BIDSleep 记录目录。每行包含 Unix 秒和心率 bpm。`--start-unix` 是要对齐的第一个 30 秒窗口起点。心率文件可能覆盖相邻夜晚，使用 `--duration-seconds` 指定本次夜间范围。以下示例从公开标签文件取得起点及长度，推理脚本本身只读取心率文件。

```powershell
$window = (& $py -c "import sys; sys.path.insert(0,'training'); from features import recording_labels; start, labels = recording_labels('../bidsleep-data/Bidslab09/1/labels.mat'); print(start, len(labels)*30)") -split ' '
& $py training/predict.py --recording ../bidsleep-data/Bidslab09/1 --start-unix $window[0] --duration-seconds $window[1] --weights models/bidsleep-hr-transformer/bidsleep_hr_transformer.safetensors --output ../predictions.csv
```

生成的 `predictions.csv` 可导入眠屿工作台。为兼容现有 UI，`model_vote_fraction` 列存放最高类别的 softmax 分数，该分数未做概率校准。
