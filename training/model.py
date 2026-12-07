"""Causal sleep-stage classifier with two Transformer encoder blocks."""
import torch
from torch import nn

from features import CHANNELS, CONTEXT, STAGES, STATS


class SleepTransformer(nn.Module):
    def __init__(self):
        super().__init__()
        width = 64
        self.project = nn.Linear(len(CHANNELS) * len(STATS), width)
        self.positions = nn.Parameter(torch.zeros(1, CONTEXT, width))
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=width, nhead=4, dim_feedforward=128,
                dropout=0.1, activation='gelu', batch_first=True,
            ), num_layers=2, enable_nested_tensor=False,
        )
        self.classifier = nn.Linear(width, len(STAGES))

    def forward(self, tokens, padding):
        encoded = self.encoder(self.project(tokens) + self.positions, src_key_padding_mask=padding)
        return self.classifier(encoded[:, -1, :])
