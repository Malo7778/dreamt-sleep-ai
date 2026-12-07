"""Export paper-ready F1 / recall tables from the real SQLite database.

Reads only the verified real results; no data is generated or simulated.

Usage:
    python export_tables.py                      # write into artifacts/tables/
    python export_tables.py --out my_tables      # custom output folder
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / 'artifacts' / 'mianyu_sleep.db'
STAGES = ['W', 'N1', 'N2', 'N3', 'R']
STAGE_CN = {'W': '清醒 W', 'N1': '浅睡 N1', 'N2': '浅睡 N2', 'N3': '深睡 N3', 'R': 'REM R'}


def fetch(conn, sql, params=()):
    return conn.execute(sql, params).fetchall()


def build_stage_table(conn):
    rows = fetch(conn, '''
        SELECT stage,
               MAX(CASE WHEN model='transformer'  THEN precision END) AS t_prec,
               MAX(CASE WHEN model='transformer'  THEN recall    END) AS t_rec,
               MAX(CASE WHEN model='transformer'  THEN f1        END) AS t_f1,
               MAX(CASE WHEN model='transformer'  THEN support   END) AS t_sup,
               MAX(CASE WHEN model='random_forest' THEN precision END) AS r_prec,
               MAX(CASE WHEN model='random_forest' THEN recall    END) AS r_rec,
               MAX(CASE WHEN model='random_forest' THEN f1        END) AS r_f1,
               MAX(CASE WHEN model='random_forest' THEN support   END) AS r_sup
        FROM stage_metrics GROUP BY stage
    ''')
    by_stage = {r[0]: r for r in rows}
    ordered = [by_stage[s] for s in STAGES if s in by_stage]
    header = [
        'Stage', 'TF_Precision', 'TF_Recall', 'TF_F1', 'TF_Support',
        'RF_Precision', 'RF_Recall', 'RF_F1', 'RF_Support', 'F1_Delta', 'Recall_Delta',
    ]
    data = []
    for r in ordered:
        stage, tp, tr, tf1, ts, rp, rr, rf1, rs = r
        data.append([
            stage, round(tp, 4), round(tr, 4), round(tf1, 4), int(ts),
            round(rp, 4), round(rr, 4), round(rf1, 4), int(rs),
            round(tf1 - rf1, 4), round(tr - rr, 4),
        ])
    return header, data


def build_summary_table(conn):
    rows = fetch(conn, 'SELECT model, balanced_accuracy, macro_f1, accuracy, weighted_f1 FROM model_comparison')
    by_model = {r[0]: r for r in rows}
    header = ['Model', 'Accuracy', 'Balanced_Accuracy', 'Macro_F1', 'Weighted_F1']
    data = []
    for key, label in [('random_forest', 'Random Forest'), ('transformer', 'Transformer')]:
        if key in by_model:
            _, ba, mf1, acc, wf1 = by_model[key]
            data.append([label, round(acc, 4), round(ba, 4), round(mf1, 4), round(wf1, 4)])
    return header, data


def write_csv(path, header, data):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(data)


def md_table(header, data):
    out = ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * len(header)) + ' |']
    for row in data:
        out.append('| ' + ' | '.join(str(v) for v in row) + ' |')
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', default=str(DEFAULT_DB))
    parser.add_argument('--out', default=str(ROOT / 'artifacts' / 'tables'))
    args = parser.parse_args()

    db_path = Path(args.db)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if not db_path.exists():
        raise SystemExit(f'Database not found: {db_path}. Run build_database.py first.')

    import sqlite3
    conn = sqlite3.connect(db_path)
    try:
        stage_header, stage_data = build_stage_table(conn)
        summary_header, summary_data = build_summary_table(conn)
        meta = dict(fetch(conn, 'SELECT key, value FROM dataset'))
        build = dict(fetch(conn, 'SELECT key, value FROM build_info'))
        test_subjects = ''
        run = dict(fetch(conn, 'SELECT key, value FROM training_run'))
        test_subjects = run.get('test_subjects', '')
    finally:
        conn.close()

    write_csv(out_dir / 'per_stage_f1_recall.csv', stage_header, stage_data)
    write_csv(out_dir / 'model_summary.csv', summary_header, summary_data)

    lines = [
        '# 真实数据集模型评估结果（DREAMT）',
        '',
        f"- 数据来源：{meta.get('name')}（{meta.get('source_url')}）",
        f"- 数据版本 revision：{meta.get('revision')}",
        f"- 是否为真实数据：{meta.get('is_real_data')}（未使用合成数据）",
        f"- 测试受试者：{test_subjects}",
        f"- 数据库构建时间（UTC）：{build.get('built_at_utc')}",
        '',
        '## 表 1：整体性能对比',
        '',
        md_table(summary_header, summary_data),
        '',
        '## 表 2：逐睡眠阶段精确率 / 召回率 / F1',
        '',
        md_table(stage_header, stage_data),
        '',
        '> 说明：Transformer 与随机森林在同一批真实受试者、同一批有效 30 秒窗口上评估，'
        '测试集与训练/验证集无重叠。指标为单次随机种子（42）探索性结果，'
        'N3 类样本极少（测试支持度 30），召回率为 0；小规模研究不足以证明普遍优势，'
        '置信度未经校准，不能用于个人健康决策。',
        '',
    ]
    (out_dir / 'evaluation_tables.md').write_text('\n'.join(lines), encoding='utf-8')

    print(f'Exported tables to: {out_dir}')
    print('  - per_stage_f1_recall.csv')
    print('  - model_summary.csv')
    print('  - evaluation_tables.md')
    print()
    print(md_table(summary_header, summary_data))


if __name__ == '__main__':
    main()
