"""Run inference on one BIDSleep-format recording and export a Sleep Isle CSV."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np
from safetensors.torch import load_file
import torch

from features import STAGES, WINDOW, context_tokens, features, samples
from model import SleepTransformer


@torch.inference_mode()
def predict(args):
    torch.set_num_threads(4)
    checkpoint = load_file(args.weights)
    mean = checkpoint.pop('feature_mean').numpy()
    scale = checkpoint.pop('feature_scale').numpy()
    model = SleepTransformer()
    model.load_state_dict(checkpoint, strict=True)
    model.eval()
    hr = samples(args.recording / 'hr.csv', 2)
    if not math.isfinite(args.start_unix):
        raise ValueError('Recording start must be a finite Unix timestamp')
    if args.duration_seconds is None:
        count = math.floor((hr[-1, 0] - args.start_unix) / WINDOW) + 1
    else:
        if args.duration_seconds % WINDOW:
            raise ValueError('Duration must be a multiple of 30 seconds')
        count = args.duration_seconds // WINDOW
    if not 1 <= count <= 24 * 3600 // WINDOW:
        raise ValueError('Specify a recording window from 30 seconds to 24 hours using --duration-seconds')
    raw = features(hr, args.start_unix, count)
    centers = np.flatnonzero(np.isfinite(raw).all(axis=1))
    if not len(centers):
        raise ValueError('No 30-second window meets the heart-rate quality check')
    tokens, padding = context_tokens(raw, centers, mean, scale)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['start_second', 'predicted_stage', 'model_vote_fraction'])
        for start in range(0, len(centers), 128):
            end = start + 128
            score, stage = model(torch.from_numpy(tokens[start:end]),
                                 torch.from_numpy(padding[start:end])).softmax(1).max(1)
            writer.writerows((seconds * WINDOW, STAGES[label], f'{confidence:.6f}')
                             for seconds, label, confidence in zip(
                                 centers[start:end], stage.tolist(), score.tolist(), strict=True))
    print(f'Exported {len(centers)} windows to {args.output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recording', type=Path, required=True, help='Directory with hr.csv')
    parser.add_argument('--start-unix', type=float, required=True, help='Unix time in seconds of epoch zero')
    parser.add_argument('--duration-seconds', type=int, help='Length of the requested night in seconds')
    parser.add_argument('--weights', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    predict(parser.parse_args())
