"""Neural tests run in the isolated neural environment; synthetic data only."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
torch = pytest.importorskip("torch", reason="Use .venv-neural for neural implementation checks")

import test_phase5b_data as fixtures

from pm25_forecasting.deep.data import SequenceDataset, fit_scaler, stage_intervals
from pm25_forecasting.deep.models import GRU, TCN, build_model
from pm25_forecasting.deep.training import (
    EarlyStopping,
    load_checkpoint,
    predict,
    save_checkpoint,
    seed_everything,
    validate_fit_scope,
)

builder, history, protocol, split, training = (
    fixtures.builder,
    fixtures.history,
    fixtures.protocol,
    fixtures.split,
    fixtures.training,
)


@pytest.fixture
def dataset(builder, training, split):
    return SequenceDataset(builder, training, fit_scaler(builder, training, split, "epoch", {}))


@pytest.mark.parametrize("candidate", range(6))
def test_all_frozen_models_shapes_parameters_and_gradients(protocol, dataset, candidate):
    seed_everything(20260713)
    model = build_model(protocol["training"]["candidates"][candidate], protocol)
    x, s, y = [torch.from_numpy(a) for a in dataset.batch(0, 5)]
    output = model(x, s)
    assert output.shape == y.shape == (5, 1)
    output.square().mean().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
    assert sum(p.numel() for p in model.parameters()) <= 200000
    if isinstance(model, TCN):
        assert model.receptive_field == 253
        for module in model.modules():
            if isinstance(module, torch.nn.Conv1d):
                assert module.padding == (0,)
    else:
        assert isinstance(model, GRU) and not model.encoder.bidirectional
        assert model.encoder.dropout == (0 if model.encoder.num_layers == 1 else 0.2)


def test_tcn_causal_prefix_future_perturbation_and_gradient(protocol):
    seed_everything(20260713)
    model = build_model(protocol["training"]["candidates"][0], protocol).eval()
    original = torch.randn(2, 10, 168, requires_grad=True)
    changed = original.detach().clone()
    changed[:, :, 80:] += 1000
    before = model.encoder(original)
    after = model.encoder(changed)
    assert torch.equal(before[:, :, :80], after[:, :, :80])
    before[:, :, 79].sum().backward()
    assert torch.count_nonzero(original.grad[:, :, 80:]) == 0


@pytest.mark.parametrize("index", [0, 3])
def test_deterministic_saved_inference_and_no_hidden_carry(protocol, dataset, tmp_path, index):
    seed_everything(20260713)
    config = protocol["training"]["candidates"][index]
    model = build_model(config, protocol).eval()
    x, s, _ = [torch.from_numpy(a) for a in dataset.batch(0, 5)]
    first = model(x, s).detach()
    model(x + torch.cat((torch.ones_like(x[:, :, :5]), torch.zeros_like(x[:, :, 5:])), dim=2), s)
    assert torch.equal(first, model(x, s))
    directory = tmp_path / "model"
    save_checkpoint(
        directory,
        model,
        {
            "family": config["family"],
            "architecture": config,
            "fold": "validation_fold_01",
            "horizon": 1,
            "seed": 20260713,
            "scaler": dataset.scaler.metadata,
            "training_interval": dataset.scaler.metadata["actual_training_interval"],
            "internal_validation_interval": [
                "2023-02-11T01:00:00+08:00",
                "2023-03-13T00:00:00+08:00",
            ],
            "package_versions": {"torch": str(torch.__version__)},
            "code_hash": "synthetic",
            "source_lineage": "synthetic fixture",
        },
        protocol,
    )
    restored, _ = load_checkpoint(directory, protocol)
    assert torch.equal(first, restored(x, s))
    weights = directory / "weights.npz"
    weights.write_bytes(weights.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="checksum"):
        load_checkpoint(directory, protocol)


def test_outer_and_inner_validation_cannot_select_epochs(builder, dataset, split):
    for role in ("inner_validation", "outer_validation"):
        issue = stage_intervals(split)[role][0]
        rows = builder.targets(pd.date_range(issue, periods=2, freq="h"), 1)
        forbidden = SequenceDataset(builder, rows, dataset.scaler)
        with pytest.raises(ValueError, match="early stopping"):
            validate_fit_scope(dataset, forbidden, split, "epoch")


def test_epoch_tail_reuses_scaler_and_earliest_checkpoint(builder, dataset, split):
    issue = stage_intervals(split)["epoch_validation"][0]
    rows = builder.targets(pd.date_range(issue, periods=2, freq="h"), 1)
    tail = SequenceDataset(builder, rows, dataset.scaler)
    validate_fit_scope(dataset, tail, split, "epoch")
    stopper = EarlyStopping()
    assert stopper.update(1, 5) == (True, False)
    for epoch in range(2, 9):
        assert stopper.update(epoch, 5) == (False, False)
    assert stopper.update(9, 5) == (False, True)
    assert stopper.best_epoch == 1


def test_model_rejects_malformed_masks_region_and_precision(protocol, dataset):
    model = build_model(protocol["training"]["candidates"][0], protocol)
    x, s, _ = [torch.from_numpy(a) for a in dataset.batch(0, 5)]
    with pytest.raises(ValueError, match="shape"):
        model(x[:, :-1], s)
    with pytest.raises(ValueError, match="float32"):
        model(x.double(), s)
    bad_s = s.clone()
    bad_s[:, :5] = 0
    with pytest.raises(ValueError, match="one-hot"):
        model(x, bad_s)
    bad_x = x.clone()
    bad_x[0, 0, 5] = 0.5
    with pytest.raises(ValueError, match="binary"):
        model(bad_x, s)


def test_seed_initialization_repeats(protocol, dataset):
    config = protocol["training"]["candidates"][0]
    seed_everything(20260713)
    first = build_model(config, protocol)
    seed_everything(20260713)
    second = build_model(config, protocol)
    assert all(torch.equal(first.state_dict()[k], v) for k, v in second.state_dict().items())
    np.testing.assert_array_equal(predict(first, dataset, "cpu"), predict(second, dataset, "cpu"))
