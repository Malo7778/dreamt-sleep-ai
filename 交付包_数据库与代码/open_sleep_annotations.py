"""Load bundled public, manually scored sleep-stage annotations into SQLite."""

import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ANNOTATIONS = Path(__file__).parent / 'artifacts' / 'open_sleep_annotations.json'


def load_open_annotations(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS open_sleep_sources (
            source_id TEXT PRIMARY KEY, name TEXT NOT NULL, version TEXT NOT NULL,
            doi TEXT NOT NULL, source_url TEXT NOT NULL, license TEXT NOT NULL,
            license_url TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS open_sleep_recordings (
            source_id TEXT NOT NULL REFERENCES open_sleep_sources(source_id),
            recording_id TEXT NOT NULL, annotation_url TEXT NOT NULL,
            sha256 TEXT NOT NULL, excluded_epochs INTEGER NOT NULL,
            PRIMARY KEY (source_id, recording_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS open_sleep_epochs (
            source_id TEXT NOT NULL, recording_id TEXT NOT NULL,
            start_second INTEGER NOT NULL CHECK (start_second >= 0 AND start_second % 30 = 0),
            stage TEXT NOT NULL CHECK (stage IN ('W','N1','N2','N3','R')),
            original_stage TEXT NOT NULL,
            PRIMARY KEY (source_id, recording_id, start_second),
            FOREIGN KEY (source_id, recording_id)
                REFERENCES open_sleep_recordings(source_id, recording_id)
        )
    """)
    for source in json.loads(ANNOTATIONS.read_text(encoding='utf-8')):
        source_id = source['id']
        conn.execute('''
            INSERT INTO open_sleep_sources VALUES (:id, :name, :version, :doi,
                                                  :source_url, :license, :license_url)
            ON CONFLICT(source_id) DO UPDATE SET name=excluded.name,
                version=excluded.version, doi=excluded.doi, source_url=excluded.source_url,
                license=excluded.license, license_url=excluded.license_url
        ''', source)
        for recording in source['recordings']:
            recording_id = recording['id']
            conn.execute('''
                INSERT INTO open_sleep_recordings VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(source_id, recording_id) DO UPDATE SET
                    annotation_url=excluded.annotation_url, sha256=excluded.sha256,
                    excluded_epochs=excluded.excluded_epochs
            ''', (source_id, recording_id, recording['url'], recording['sha256'],
                  recording['excluded_epochs']))
            conn.execute('''
                DELETE FROM open_sleep_epochs WHERE source_id=? AND recording_id=?
            ''', (source_id, recording_id))
            conn.executemany('INSERT INTO open_sleep_epochs VALUES (?, ?, ?, ?, ?)', (
                (source_id, recording_id, second, stage, original)
                for start, duration, original, stage in recording['spans']
                for second in range(start, start + duration, 30)
            ))


if __name__ == '__main__':
    with closing(sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + '?mode=rw', uri=True)) as db:
        db.execute('PRAGMA foreign_keys = ON')
        with db:
            load_open_annotations(db)
