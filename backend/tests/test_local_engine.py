"""LocalEngine on a tiny generated ONNX graph (no real model needed)."""

import json

import numpy as np
import pytest

from app.engines.base import Label
from app.engines.local import LocalEngine
from tests.conftest import leaf_jpeg

onnx = pytest.importorskip("onnx")


def build_model(path, n_classes=3, bias=(0.0, 3.0, 0.0)):
    from onnx import TensorProto, helper, numpy_helper

    w = numpy_helper.from_array(np.zeros((3, n_classes), dtype=np.float32), "W")
    b = numpy_helper.from_array(np.array(bias, dtype=np.float32), "B")
    nodes = [
        helper.make_node("GlobalAveragePool", ["input"], ["pooled"]),
        helper.make_node("Flatten", ["pooled"], ["flat"]),
        helper.make_node("Gemm", ["flat", "W", "B"], ["logits"]),
    ]
    graph = helper.make_graph(
        nodes, "tiny",
        [helper.make_tensor_value_info("input", TensorProto.FLOAT, ["N", 3, 224, 224])],
        [helper.make_tensor_value_info("logits", TensorProto.FLOAT, ["N", n_classes])],
        [w, b],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    onnx.save(model, str(path))


def test_local_engine_predicts_and_respects_candidates(tmp_path):
    model = tmp_path / "model_v0.0.onnx"
    build_model(model)
    labels = [{"crop_id": "tomato", "disease_id": "tomato-healthy"},
              {"crop_id": "tomato", "disease_id": "tomato-late-blight"},
              {"crop_id": "grape", "disease_id": "grape-esca"}]
    model.with_suffix(".json").write_text(json.dumps({"version": "0.0", "input_size": 224, "temperature": 1.0,
                                                      "labels": labels}))
    eng = LocalEngine(str(model))
    assert eng.available and eng.version == "local-0.0"
    cands = [Label("tomato", "tomato-healthy", "P", "S"), Label("tomato", "tomato-late-blight", "P", "F")]
    res = eng.predict([leaf_jpeg(1), leaf_jpeg(2)], cands)
    assert res.ok, res.error
    assert res.top1.disease_id == "tomato-late-blight"
    # softmax([0,3,0]) = 0.9094 over all labels; grape is not a candidate, so the answer is conditioned on the
    # remaining labels: 0.9094 / (0.9094 + 0.0453) = 0.9526
    assert abs(res.top1.confidence - 0.9526) < 0.001 and res.details["crop_mass"] > 0.95
    assert all(p.disease_id != "grape-esca" for p in res.top_k)


def test_local_engine_unavailable_without_model(tmp_path):
    eng = LocalEngine(str(tmp_path / "missing.onnx"))
    assert not eng.available
    assert eng.predict([leaf_jpeg()], []).error == "unavailable"


def test_chosen_crop_conditions_but_never_inflates_a_foreign_looking_photo(tmp_path):
    """Farmer picked 'cucumber'. If the model thinks the photo is cucumber-ish, confidences are renormalised among
    the cucumber labels; if it thinks the photo is something else (mass < 0.5), they are only divided by 0.5."""
    model = tmp_path / "model_v0.0.onnx"
    labels = [{"crop_id": "cucumber", "disease_id": "cucumber-healthy"},
              {"crop_id": "cucumber", "disease_id": "cucumber-downy-mildew"},
              {"crop_id": "tomato", "disease_id": "tomato-healthy"}]
    cucumber = [Label("cucumber", "cucumber-healthy", "B", "S"), Label("cucumber", "cucumber-downy-mildew", "B", "M")]

    build_model(model, bias=(1.0, 2.0, 0.0))  # mostly cucumber
    model.with_suffix(".json").write_text(json.dumps({"version": "0.0", "temperature": 1.0, "labels": labels}))
    res = LocalEngine(str(model)).predict([leaf_jpeg(1)], cucumber)
    assert res.top1.disease_id == "cucumber-downy-mildew"
    assert abs(res.top1.confidence - 0.7311) < 0.001  # e^2 / (e^1 + e^2): conditioned on cucumber

    build_model(model, bias=(0.0, 0.5, 4.0))  # the photo looks like tomato
    res = LocalEngine(str(model)).predict([leaf_jpeg(1)], cucumber)
    raw = np.exp(0.5) / (1 + np.exp(0.5) + np.exp(4.0))
    assert res.details["crop_mass"] < 0.5
    assert abs(res.top1.confidence - raw / 0.5) < 0.001 and res.top1.confidence < 0.1  # stays low -> "not detected"

