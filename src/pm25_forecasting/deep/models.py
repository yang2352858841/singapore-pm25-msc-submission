"""Frozen compact TCN and stateless unidirectional GRU implementations."""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.utils.parametrizations import weight_norm


def initialize_relu(module: nn.Module) -> None:
    """Apply the protocol's initialization before weight normalization."""
    nn.init.kaiming_uniform_(module.weight, a=0, mode="fan_in", nonlinearity="relu")
    nn.init.zeros_(module.bias)


def forecast_head(width: int, dropout: float) -> nn.Sequential:
    """Direct scalar head conditioned on five region and seven calendar fields."""
    first, last = nn.Linear(width + 12, 32), nn.Linear(32, 1)
    initialize_relu(first)
    nn.init.xavier_uniform_(last.weight, gain=1)
    nn.init.zeros_(last.bias)
    return nn.Sequential(first, nn.ReLU(), nn.Dropout(dropout), last)


def validate_inputs(sequence: torch.Tensor, static: torch.Tensor) -> None:
    """Fail closed on tensor shape, masks, identity and finite-value violations."""
    if sequence.ndim != 3 or sequence.shape[1:] != (168, 10):
        raise ValueError("Sequence shape must be [batch,168,10]")
    if static.shape != (len(sequence), 12) or not len(sequence):
        raise ValueError("Static shape must be [batch,12]")
    if sequence.dtype != torch.float32 or static.dtype != torch.float32:
        raise ValueError("Frozen precision is float32")
    if not torch.isfinite(sequence).all() or not torch.isfinite(static).all():
        raise ValueError("Network inputs must be finite")
    masks = sequence[:, :, 5:]
    if not ((masks == 0) | (masks == 1)).all():
        raise ValueError("Observed masks must be binary")
    if not (sequence[:, :, :5][masks == 0] == 0).all():
        raise ValueError("Missing values must be standardized zero")
    identity = static[:, :5]
    if not ((identity == 0) | (identity == 1)).all() or not (identity.sum(1) == 1).all():
        raise ValueError("Target region must be exactly one fixed one-hot identity")


class CausalConvolution(nn.Module):
    """Explicit left-only padding; no symmetric/future padding or cropping trick."""

    def __init__(self, inputs: int, width: int, dilation: int):
        super().__init__()
        conv = nn.Conv1d(inputs, width, 3, stride=1, padding=0, dilation=dilation, bias=True)
        initialize_relu(conv)
        self.conv = weight_norm(conv)
        self.left_padding = 2 * dilation

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return self.conv(F.pad(values, (self.left_padding, 0)))


class ResidualBlock(nn.Module):
    """Two weight-normalized dilated convolutions with channel-wise dropout."""

    def __init__(self, inputs: int, width: int, dilation: int, dropout: float):
        super().__init__()
        self.layers = nn.Sequential(
            CausalConvolution(inputs, width, dilation),
            nn.ReLU(),
            nn.Dropout1d(dropout),
            CausalConvolution(width, width, dilation),
            nn.ReLU(),
            nn.Dropout1d(dropout),
        )
        self.residual = nn.Identity() if inputs == width else nn.Conv1d(inputs, width, 1)
        if inputs != width:
            initialize_relu(self.residual)

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        return F.relu(self.layers(values) + self.residual(values))


class TCN(nn.Module):
    """Six causal residual blocks; receptive field 253 over 168 supplied hours."""

    dilations = (1, 2, 4, 8, 16, 32)
    receptive_field = 1 + 2 * (3 - 1) * sum(dilations)

    def __init__(self, config: dict):
        super().__init__()
        width = config["width"]
        self.encoder = nn.Sequential(
            *[
                ResidualBlock(10 if i == 0 else width, width, dilation, config["encoder_dropout"])
                for i, dilation in enumerate(self.dilations)
            ]
        )
        self.head = forecast_head(width, config["head_dropout"])

    def forward(self, sequence: torch.Tensor, static: torch.Tensor) -> torch.Tensor:
        validate_inputs(sequence, static)
        encoded = self.encoder(sequence.transpose(1, 2))[:, :, -1]
        return self.head(torch.cat((encoded, static), dim=1))


class GRU(nn.Module):
    """Per-example zero hidden state; no state survives any forward call."""

    def __init__(self, config: dict):
        super().__init__()
        self.encoder = nn.GRU(
            10,
            config["width"],
            config["layers"],
            bias=True,
            batch_first=True,
            dropout=config["encoder_dropout"],
            bidirectional=False,
        )
        self.head = forecast_head(config["width"], config["head_dropout"])

    def forward(self, sequence: torch.Tensor, static: torch.Tensor) -> torch.Tensor:
        validate_inputs(sequence, static)
        hidden = sequence.new_zeros(
            self.encoder.num_layers, len(sequence), self.encoder.hidden_size
        )
        _, final = self.encoder(sequence, hidden)
        return self.head(torch.cat((final[-1], static), dim=1))


def build_model(config: dict, protocol: dict) -> nn.Module:
    """Accept only one of the six exact paired configurations, never a grid."""
    if config not in protocol["training"]["candidates"]:
        raise ValueError("Architecture is not one of the frozen configurations")
    model = TCN(config) if config["family"] == "TCN" else GRU(config)
    count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    if count > protocol["budget"]["max_trainable_parameters_per_model"]:
        raise ValueError(f"Parameter ceiling exceeded: {count}")
    return model
