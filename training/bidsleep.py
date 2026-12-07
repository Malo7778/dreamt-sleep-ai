"""Download and verify one night per participant for the fixed BIDSleep split."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import time
from urllib.request import Request, urlopen

DATASET = 'https://physionet.org/content/bidsleep-dataset/1.0.1/'
FILES = 'https://physionet.org/files/bidsleep-dataset/1.0.1/'
SPLITS = {
    'train': (43, 36, 38, 14, 34, 13, 44, 55, 16, 6, 51, 7, 63, 40, 15, 49,
              42, 68, 30, 45, 66, 47, 52, 39, 32, 35, 56, 64, 0, 31, 20),
    'validation': (62, 17, 53, 65, 2, 41, 8, 50),
    'test': (9, 11, 18, 19, 22, 1, 10, 60),
}
NAMES = ('hr.csv', 'labels.mat')


def paths():
    for split, subjects in SPLITS.items():
        for subject in subjects:
            yield split, f'Bidslab{subject:02d}/1'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checksums(root):
    return {name: digest for digest, name in (
        line.split(maxsplit=1) for line in (root / 'SHA256SUMS.txt').read_text().splitlines()
        if line.strip()
    )}


def download(root, name, digest=None):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and digest and sha256(path) == digest:
        return
    partial = path.with_suffix(path.suffix + '.part')
    import shutil
    mirrors = [FILES, FILES, FILES]
    for attempt, base in enumerate(mirrors):
        try:
            request = Request(base + name, headers={'User-Agent': 'Sleep-Isle-research/1.0'})
            with urlopen(request, timeout=65) as response, partial.open('wb') as result:
                shutil.copyfileobj(response, result, length=1024 * 1024)
            if digest and sha256(partial) != digest:
                raise ValueError(f'Checksum mismatch: {name}')
            partial.replace(path)
            print(f'Verified {name}' if digest else f'Downloaded {name}', flush=True)
            return
        except (OSError, ValueError):
            if attempt == len(mirrors) - 1:
                raise
            time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    if not (args.data / 'SHA256SUMS.txt').is_file():
        download(args.data, 'SHA256SUMS.txt')
    expected = checksums(args.data)
    names = [f'{night}/{name}' for _, night in paths() for name in NAMES]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda name: download(args.data, name, expected[name]), names))
