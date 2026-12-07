"""Build a real, reproducible SQLite database from the verified DREAMT artifacts.

This script does NOT invent or simulate any data. Every row is derived from the
existing artifacts produced by training on the public DREAMT sleep dataset:
  - data_provenance.json : per-subject file SHA256 / bytes / valid epochs
  - metrics.json         : Transformer training history + test metrics
  - comparison.json      : Transformer vs Random-Forest comparison
  - environment.json     : exact library versions

It is idempotent: running it again safely rebuilds the database from scratch.
Uses only the Python standard library, so it works even without torch installed.

Usage:
    python build_database.py                 # writes artifacts/mianyu_sleep.db
    python build_database.py --db path/to.db # custom path
"""
import argparse
import hashlib
import json
import sqlite3
from open_sleep_annotations import load_open_annotations
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / 'artifacts'

SCHEMA_VERSION = 1
STAGES = ['W', 'N1', 'N2', 'N3', 'R']


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load(name):
    path = ARTIFACTS / name
    if not path.exists():
        raise FileNotFoundError(f'Missing required artifact: {path}')
    return json.loads(path.read_text(encoding='utf-8')), path


def split_for(subject, metrics):
    if subject in metrics['train_subjects']:
        return 'train'
    if subject in metrics['validation_subjects']:
        return 'validation'
    if subject in metrics['test_subjects']:
        return 'test'
    return 'unknown'


def create_schema(conn):
    conn.executescript(
        """
        DROP TABLE IF EXISTS build_info;
        DROP TABLE IF EXISTS dataset;
        DROP TABLE IF EXISTS subjects;
        DROP TABLE IF EXISTS training_run;
        DROP TABLE IF EXISTS training_history;
        DROP TABLE IF EXISTS model_comparison;
        DROP TABLE IF EXISTS stage_metrics;
        DROP TABLE IF EXISTS confusion_matrix;

        CREATE TABLE build_info (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE dataset (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE subjects (
            subject_id   TEXT PRIMARY KEY,
            split        TEXT NOT NULL,
            sha256       TEXT NOT NULL,
            bytes        INTEGER NOT NULL,
            valid_epochs INTEGER NOT NULL
        );
        CREATE TABLE training_run (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE training_history (
            epoch       INTEGER PRIMARY KEY,
            loss        REAL,
            val_macro_f1 REAL
        );
        CREATE TABLE model_comparison (
            model              TEXT PRIMARY KEY,
            balanced_accuracy  REAL NOT NULL,
            macro_f1           REAL NOT NULL,
            accuracy           REAL NOT NULL,
            weighted_f1        REAL NOT NULL
        );
        CREATE TABLE stage_metrics (
            model     TEXT NOT NULL,
            stage     TEXT NOT NULL,
            precision REAL NOT NULL,
            recall    REAL NOT NULL,
            f1        REAL NOT NULL,
            support   INTEGER NOT NULL,
            PRIMARY KEY (model, stage)
        );
        CREATE TABLE confusion_matrix (
            model      TEXT NOT NULL,
            true_stage TEXT NOT NULL,
            pred_stage TEXT NOT NULL,
            count      INTEGER NOT NULL,
            PRIMARY KEY (model, true_stage, pred_stage)
        );
        """
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', default=str(ARTIFACTS / 'mianyu_sleep.db'))
    args = parser.parse_args()
    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    provenance, prov_path = load('data_provenance.json')
    metrics, metrics_path = load('metrics.json')
    comparison, comp_path = load('comparison.json')
    environment, env_path = load('environment.json')

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)

        # --- build_info: provenance of this database itself ---
        build_rows = [
            ('schema_version', str(SCHEMA_VERSION)),
            ('built_at_utc', datetime.now(timezone.utc).isoformat()),
            ('generated_by', 'build_database.py'),
            ('synthetic_data_used', 'false'),
            ('source_note', 'DREAMT evaluation artifacts and public sleep annotations; no simulated records.'),
            ('artifact_data_provenance_sha256', sha256_file(prov_path)),
            ('artifact_metrics_sha256', sha256_file(metrics_path)),
            ('artifact_comparison_sha256', sha256_file(comp_path)),
            ('artifact_environment_sha256', sha256_file(env_path)),
        ]
        conn.executemany('INSERT INTO build_info(key, value) VALUES (?, ?)', build_rows)

        # --- dataset: the real public source ---
        dataset_rows = [
            ('name', 'DREAMT'),
            ('modality', '8-channel wearable signals: BVP, ACC_X/Y/Z, TEMP, EDA, HR, IBI'),
            ('source_url', 'https://huggingface.co/datasets/bsaenz/dreamt'),
            ('metadata_url', 'https://huggingface.co/datasets/bsaenz/dreamt/blob/main/Metadata.txt'),
            ('license_url', 'https://huggingface.co/datasets/bsaenz/dreamt/blob/main/LICENSE.txt'),
            ('revision', provenance['revision']),
            ('sampling_rate_hz', '64'),
            ('epoch_seconds', '30'),
            ('stage_labels', ','.join(STAGES)),
            ('is_real_data', 'true'),
            ('note', 'Public research dataset. See license before any reuse or publication.'),
        ]
        conn.executemany('INSERT INTO dataset(key, value) VALUES (?, ?)', dataset_rows)

        # --- subjects: real files with SHA256 hashes and split assignment ---
        subject_rows = [
            (f['subject'], split_for(f['subject'], metrics), f['sha256'],
             int(f['bytes']), int(f['epochs']))
            for f in provenance['files']
        ]
        conn.executemany(
            'INSERT INTO subjects(subject_id, split, sha256, bytes, valid_epochs) VALUES (?, ?, ?, ?, ?)',
            subject_rows,
        )

        # --- training_run: configuration and honest limitations ---
        split_epochs = metrics.get('split_epochs', [])
        run_rows = [
            ('architecture', metrics['architecture']),
            ('parameter_count', str(metrics['parameter_count'])),
            ('seed', str(metrics['seed'])),
            ('device', metrics['device']),
            ('selected_epoch', str(metrics['selected_epoch'])),
            ('train_subjects', ','.join(metrics['train_subjects'])),
            ('validation_subjects', ','.join(metrics['validation_subjects'])),
            ('test_subjects', ','.join(metrics['test_subjects'])),
            ('epochs_train', str(split_epochs[0] if len(split_epochs) > 0 else '')),
            ('epochs_validation', str(split_epochs[1] if len(split_epochs) > 1 else '')),
            ('epochs_test', str(split_epochs[2] if len(split_epochs) > 2 else '')),
            ('limitations', metrics.get('limitations', '')),
            ('evaluation_protocol', metrics.get('evaluation_protocol', '')),
            ('training_stage_counts_note', metrics.get('training_stage_counts_note', '')),
        ]
        for package, version in environment.items():
            run_rows.append((f'env::{package}', str(version)))
        conn.executemany('INSERT INTO training_run(key, value) VALUES (?, ?)', run_rows)

        # --- training_history ---
        conn.executemany(
            'INSERT INTO training_history(epoch, loss, val_macro_f1) VALUES (?, ?, ?)',
            [(h['epoch'], h['loss'], h['val_macro_f1']) for h in metrics['history']],
        )

        # --- model_comparison + stage_metrics + confusion_matrix ---
        models = {
            'transformer': comparison['transformer'],
            'random_forest': comparison['random_forest'],
        }
        for model, payload in models.items():
            report = payload['classification_report']
            macro = report['macro avg']
            weighted = report['weighted avg']
            conn.execute(
                'INSERT INTO model_comparison(model, balanced_accuracy, macro_f1, accuracy, weighted_f1) '
                'VALUES (?, ?, ?, ?, ?)',
                (model, payload['balanced_accuracy'], payload['macro_f1_all_five_stages'],
                 report['accuracy'], weighted['f1-score']),
            )
            stage_rows = []
            for stage in STAGES:
                r = report[stage]
                stage_rows.append((model, stage, r['precision'], r['recall'],
                                   r['f1-score'], int(r['support'])))
            conn.executemany(
                'INSERT INTO stage_metrics(model, stage, precision, recall, f1, support) '
                'VALUES (?, ?, ?, ?, ?, ?)',
                stage_rows,
            )
            matrix_rows = []
            matrix = payload['confusion_matrix']
            for i, true_stage in enumerate(STAGES):
                for j, pred_stage in enumerate(STAGES):
                    matrix_rows.append((model, true_stage, pred_stage, int(matrix[i][j])))
            conn.executemany(
                'INSERT INTO confusion_matrix(model, true_stage, pred_stage, count) '
                'VALUES (?, ?, ?, ?)',
                matrix_rows,
            )

        load_open_annotations(conn)
        conn.commit()
        print(f'Built real database: {db_path}')
        print(f'  subjects: {len(subject_rows)}  |  history: {len(metrics["history"])}  |  models: {len(models)}')
        print(f'  source revision: {provenance["revision"]}  |  synthetic_data_used: false')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
