"""Publication and aggregation barriers; synthetic cells, never scientific fits."""

from __future__ import annotations

import ctypes
import os
from pathlib import Path

import pytest

from pm25_forecasting.deep import aggregation as a
from pm25_forecasting.deep import continuation as c
from pm25_forecasting.deep import orchestration as o
from pm25_forecasting.deep import scientific as s

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def cell(tmp_path):
    source = tmp_path / ".partial" / "cell"
    source.mkdir(parents=True)
    (source / "predictions.csv").write_text("prediction\n1.25\n", encoding="utf-8")
    (source / "metrics.csv").write_text("mae\n0.25\n", encoding="utf-8")
    manifest = {
        "schema_version": "phase5b_tcn_outer_evaluation_cell_v1",
        "fit_id": "fit_example",
        "plan_id": "plan",
        "family_lock_hash": "lock",
        "plan_mutated": False,
        "outer_scores_used_for_selection": False,
        "final_holdout_accessed": False,
        "prediction_sha256": o.sha256_file(source / "predictions.csv"),
        "metrics_sha256": o.sha256_file(source / "metrics.csv"),
    }
    o.atomic_write_json(source / "evaluation_manifest.json", manifest)
    return source, tmp_path / "outer" / "fit_example", {"fit_id": "fit_example"}


def test_absent_destination_valid_partial_publishes_bytes(cell):
    source, target, fit = cell
    before = {p.name: o.sha256_file(p) for p in source.iterdir()}
    assert a.publish_cell(source, target, fit, "plan", "lock")["status"] == "PUBLISHED"
    assert not source.exists()
    assert before == {p.name: o.sha256_file(p) for p in target.iterdir()}


def test_transient_publication_failure_has_bounded_retry(cell, monkeypatch):
    source, target, fit = cell
    rename = os.rename
    called, sleeps = [], []

    def flaky(src, dst):
        called.append(1)
        if len(called) < 3:
            error = PermissionError("simulated Windows sharing denial")
            error.winerror = 5
            raise error
        rename(src, dst)

    monkeypatch.setattr(a.os, "rename", flaky)
    monkeypatch.setattr(a.time, "sleep", sleeps.append)
    result = a.publish_cell(source, target, fit, "plan", "lock")
    assert sleeps == [0.1, 0.2] and len(called) == 3
    assert len(result["retries"]) == 2


def test_persistent_lock_stops_after_six_attempts_without_data_loss(cell, monkeypatch):
    source, target, fit = cell
    calls = []

    def locked(*_):
        calls.append(1)
        error = PermissionError("locked")
        error.winerror = 5
        raise error

    monkeypatch.setattr(a.os, "rename", locked)
    monkeypatch.setattr(a.time, "sleep", lambda _: None)
    with pytest.raises(PermissionError):
        a.publish_cell(source, target, fit, "plan", "lock")
    assert len(calls) == 6 and source.exists() and not target.exists()
    a.validate_cell(source, fit, "plan", "lock")


def test_existing_identical_destination_idempotent(cell, monkeypatch):
    import shutil

    source, target, fit = cell
    shutil.copytree(source, target)
    monkeypatch.setattr(a.os, "rename", lambda *_: pytest.fail("must not rename over valid cell"))
    assert (
        a.publish_cell(source, target, fit, "plan", "lock")["status"]
        == "ALREADY_PUBLISHED_IDENTICAL"
    )
    assert source.exists()


@pytest.mark.parametrize(
    "mutation", ["checksum", "fit_id", "plan_id", "family_lock_hash", "unexpected_file"]
)
def test_invalid_partial_rejected(cell, mutation):
    source, target, fit = cell
    if mutation == "checksum":
        (source / "predictions.csv").write_text("tampered", encoding="utf-8")
    elif mutation == "unexpected_file":
        (source / "unfinished.tmp").write_text("partial writer", encoding="utf-8")
    else:
        m = o.read_json(source / "evaluation_manifest.json")
        m[mutation] = "changed"
        o.atomic_write_json(source / "evaluation_manifest.json", m)
    with pytest.raises(o.PlanMismatchError):
        a.publish_cell(source, target, fit, "plan", "lock")
    assert not target.exists()


def test_different_valid_destination_never_overwritten(cell):
    import shutil

    source, target, fit = cell
    shutil.copytree(source, target)
    (target / "predictions.csv").write_text("different", encoding="utf-8")
    m = o.read_json(target / "evaluation_manifest.json")
    m["prediction_sha256"] = o.sha256_file(target / "predictions.csv")
    o.atomic_write_json(target / "evaluation_manifest.json", m)
    with pytest.raises(o.PlanMismatchError, match="Different valid destination"):
        a.publish_cell(source, target, fit, "plan", "lock")
    assert (target / "predictions.csv").read_text("utf-8") == "different"


@pytest.mark.skipif(os.name != "nt", reason="Windows delete-sharing semantics")
def test_real_open_child_handle_reproduces_winerror5_and_retry_after_close(cell, monkeypatch):
    source, target, fit = cell
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    ]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.CreateFileW(
        str(source / "predictions.csv"), 0x80000000, 1 | 2, None, 3, 0, None
    )
    assert handle != ctypes.c_void_p(-1).value
    closed = []

    def close_on_backoff(_):
        assert not closed
        kernel.CloseHandle(handle)
        closed.append(True)

    monkeypatch.setattr(a.time, "sleep", close_on_backoff)
    try:
        result = a.publish_cell(source, target, fit, "plan", "lock")
        assert result["retries"][0]["winerror"] == 5 and target.exists()
    finally:
        if not closed:
            kernel.CloseHandle(handle)


def test_aggregation_scope_blocks_every_training_entrypoint():
    from pm25_forecasting.deep import training

    originals = (training.fit_stage, s.ScientificTCNExecutor.__call__, o.LongRunOrchestrator.run)
    with a.forbid_training():
        for function in (
            training.fit_stage,
            s.ScientificTCNExecutor.__call__,
            o.LongRunOrchestrator.run,
        ):
            with pytest.raises(PermissionError, match="forbids scientific training"):
                function()
    assert originals == (
        training.fit_stage,
        s.ScientificTCNExecutor.__call__,
        o.LongRunOrchestrator.run,
    )


@pytest.mark.parametrize("status", ["PENDING", "RUNNING", "INTERRUPTED", "FAILED"])
def test_all_91_completions_required_before_aggregation(status, monkeypatch):
    ctx = c.load_context(ROOT)
    rows = [{"status": "COMPLETE"}] * 90 + [{"status": status}]
    monkeypatch.setattr(c, "read_ledger", lambda *args, **kwargs: ({}, rows))
    monkeypatch.setattr(
        c, "validate_predecessor", lambda *_: pytest.fail("must stop before further work")
    )
    with pytest.raises(o.PlanMismatchError, match="all 91"):
        a.verify_complete(ctx)


def test_cli_has_no_training_mode():
    with pytest.raises(SystemExit):
        a.main(["--mode", "continue"], root=ROOT)


def test_immutable_aggregate_output_can_repeat_but_cannot_change(tmp_path):
    path = tmp_path / "summary.json"
    first = a.json_once({"value": 1}, path)
    assert a.json_once({"value": 1}, path) == first
    with pytest.raises(o.PlanMismatchError, match="Existing aggregate differs"):
        a.json_once({"value": 2}, path)
    assert o.read_json(path) == {"value": 1}


def test_inference_only_restores_frozen_determinism_before_checkpoint_loading(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from pm25_forecasting.deep import training

    torch = training.torch
    previous = (
        torch.are_deterministic_algorithms_enabled(),
        torch.backends.cudnn.allow_tf32,
        torch.backends.cuda.matmul.allow_tf32,
        torch.backends.cudnn.deterministic,
        torch.backends.cudnn.benchmark,
        torch.get_num_threads(),
    )
    torch.use_deterministic_algorithms(False)
    torch.backends.cudnn.allow_tf32 = True
    torch.backends.cuda.matmul.allow_tf32 = True

    def inspect_settings(*_):
        assert torch.are_deterministic_algorithms_enabled()
        assert not torch.backends.cudnn.allow_tf32
        assert not torch.backends.cuda.matmul.allow_tf32
        assert torch.backends.cudnn.deterministic
        assert not torch.backends.cudnn.benchmark
        assert torch.get_num_threads() == 1
        raise RuntimeError("settings verified before model load")

    monkeypatch.setattr(training, "load_checkpoint", inspect_settings)
    try:
        with a.forbid_training(), pytest.raises(RuntimeError, match="settings verified"):
            a.infer_frame(
                SimpleNamespace(run_root=tmp_path, protocol={}),
                None,
                {"fit_id": "synthetic", "seed": 20260713},
            )
    finally:
        torch.use_deterministic_algorithms(previous[0])
        torch.backends.cudnn.allow_tf32 = previous[1]
        torch.backends.cuda.matmul.allow_tf32 = previous[2]
        torch.backends.cudnn.deterministic = previous[3]
        torch.backends.cudnn.benchmark = previous[4]
        torch.set_num_threads(previous[5])
