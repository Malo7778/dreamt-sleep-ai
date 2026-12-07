"""Train and evaluate on distinct BIDSleep participants. Save tensor-only weights."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import numpy as np
import scipy
import torch
from safetensors.torch import load_file, save_file
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from bidsleep import DATASET, NAMES, checksums, paths, sha256
from features import CHANNELS, CONTEXT, STAGES, STATS, WINDOW, context_tokens, features, recording_labels, samples
from model import SleepTransformer

SEED = 42
BATCH = 128
LR = 1e-3


def prepare(root):
    splits = {name: [] for name in ('train', 'validation', 'test')}
    manifest = checksums(root)
    provenance = []
    for split, night in paths():
        files = {}
        for name in NAMES:
            relative = f'{night}/{name}'
            digest = sha256(root / relative)
            if digest != manifest[relative]:
                raise ValueError(f'Checksum mismatch: {relative}')
            files[relative] = digest
        folder = root / night
        origin, labels = recording_labels(folder / 'labels.mat')
        tokens = features(samples(folder / 'hr.csv', 2), origin, len(labels))
        centers = np.flatnonzero(np.isfinite(tokens).all(axis=1) & np.isin(labels, np.arange(len(STAGES))))
        if not len(centers):
            raise ValueError(f'{night}: no matched, quality-filtered epochs')
        splits[split].append((tokens, centers, labels[centers].astype(np.int64)))
        provenance.append({'split': split, 'recording': night, 'eligible_epochs': int(len(centers)), 'sha256': files})
        print(f'{split:10s} {night}: {len(centers)} valid epochs', flush=True)
    training = np.concatenate([t[c] for t, c, _ in splits['train']])
    mean = training.mean(axis=0)
    scale = np.maximum(training.std(axis=0), 1e-6)
    result = {}
    for split, records in splits.items():
        tokens, masks = zip(*(context_tokens(t, c, mean, scale) for t, c, _ in records), strict=True)
        targets = np.concatenate([y for _, _, y in records])
        result[split] = TensorDataset(*(torch.from_numpy(x) for x in (
            np.concatenate(tokens), np.concatenate(masks), targets
        )))
    return result, mean, scale, provenance


def metrics(expected, predicted):
    matrix = np.zeros((len(STAGES), len(STAGES)), dtype=np.int64)
    np.add.at(matrix, (expected, predicted), 1)
    tp = matrix.diagonal()
    support = matrix.sum(axis=1)
    predicted_counts = matrix.sum(axis=0)
    precision = np.divide(tp, predicted_counts, out=np.zeros(len(STAGES)), where=predicted_counts > 0)
    recall = np.divide(tp, support, out=np.zeros(len(STAGES)), where=support > 0)
    f1 = np.divide(2 * tp, support + predicted_counts, out=np.zeros(len(STAGES)), where=(support + predicted_counts) > 0)
    return {
        'accuracy': float(tp.sum() / support.sum()),
        'balanced_accuracy': float(recall[support > 0].mean()),
        'macro_f1': float(f1.mean()),
        'per_stage': {name: {'precision': float(precision[i]), 'recall': float(recall[i]),
                             'f1': float(f1[i]), 'support': int(support[i])}
                      for i, name in enumerate(STAGES)},
        'confusion_matrix': matrix.tolist(),
    }


@torch.inference_mode()
def evaluate(model, data):
    model.eval()
    truth, predictions = [], []
    for tokens, padding, labels in DataLoader(data, batch_size=BATCH):
        truth.append(labels.numpy())
        predictions.append(model(tokens, padding).argmax(1).numpy())
    return metrics(np.concatenate(truth), np.concatenate(predictions))


def train(args):
    if args.epochs < 1 or args.threads < 1:
        raise ValueError('epochs and threads must be positive')
    torch.set_num_threads(args.threads)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    data, mean, scale, provenance = prepare(args.data)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    weight_path = out / 'bidsleep_hr_transformer.safetensors'
    model = SleepTransformer()
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    frequencies = torch.bincount(data['train'].tensors[-1], minlength=len(STAGES))
    if (frequencies == 0).any():
        raise ValueError('Training data does not cover all five sleep stages')
    weights = (frequencies.float().mean() / frequencies).sqrt()
    criterion = nn.CrossEntropyLoss(weight=weights)
    batches = DataLoader(data['train'], batch_size=BATCH, shuffle=True,
                         generator=torch.Generator().manual_seed(SEED))
    history, best, selected = [], -1.0, 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        for tokens, padding, labels in batches:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(tokens, padding), labels)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            total_loss += float(loss.detach()) * len(labels)
        score = evaluate(model, data['validation'])['macro_f1']
        history.append({'epoch': epoch, 'train_loss': total_loss / len(data['train']),
                        'validation_macro_f1': score})
        print(json.dumps(history[-1]), flush=True)
        if score > best:
            best, selected = score, epoch
            save_file({**model.state_dict(), 'feature_mean': torch.from_numpy(mean),
                       'feature_scale': torch.from_numpy(scale)}, weight_path)
    checkpoint = load_file(weight_path)
    np.testing.assert_array_equal(checkpoint.pop('feature_mean').numpy(), mean)
    np.testing.assert_array_equal(checkpoint.pop('feature_scale').numpy(), scale)
    restored = SleepTransformer()
    restored.load_state_dict(checkpoint, strict=True)
    validation = evaluate(restored, data['validation'])
    if abs(validation['macro_f1'] - best) > 1e-12:
        raise RuntimeError('Saved checkpoint does not reproduce validation result')
    result = evaluate(restored, data['test'])
    labels = data['test'].tensors[-1].numpy()
    baseline = metrics(labels, np.full_like(labels, int(frequencies.argmax())))
    report = {
        'trained_at_utc': datetime.now(timezone.utc).isoformat(),
        'dataset': {'name': 'BIDSleep', 'version': '1.0.1', 'source': DATASET,
                    'doi': '10.13026/rees-1092', 'license': 'ODC Attribution 1.0',
                    'license_url': 'https://opendatacommons.org/licenses/by/1-0/',
                    'labels': 'expert_label', 'checksums_sha256': sha256(args.data / 'SHA256SUMS.txt')},
        'architecture': {'layers': 2, 'heads': 4, 'hidden': 64, 'feedforward': 128,
                         'parameters': sum(p.numel() for p in model.parameters())},
        'config': {'epoch_seconds': WINDOW, 'context_epochs': CONTEXT, 'channels': CHANNELS, 'statistics': STATS,
                   'stage_order': STAGES, 'seed': SEED, 'epochs': args.epochs, 'batch_size': BATCH,
                   'learning_rate': LR, 'threads': args.threads, 'optimizer': 'AdamW',
                   'training_class_counts': dict(zip(STAGES, frequencies.tolist(), strict=True)),
                   'device': 'cpu', 'python': sys.version.split()[0], 'torch': str(torch.__version__),
                   'numpy': np.__version__, 'scipy': scipy.__version__},
        'recordings': provenance,
        'split_epochs': {name: len(values) for name, values in data.items()},
        'history': history, 'selected_epoch': selected, 'validation': validation, 'test': result,
        'majority_class_test': baseline, 'weights_sha256': sha256(weight_path),
    }
    (out / 'metrics.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'selected_epoch': selected, 'test': result, 'weights': str(weight_path)}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--epochs', type=int, default=16)
    parser.add_argument('--threads', type=int, default=4)
    train(parser.parse_args())
