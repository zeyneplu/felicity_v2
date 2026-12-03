import numpy as np

from felicity_ml.model import build_model


def test_model_maps_a_batch_of_frames_to_seven_class_probabilities():
    model = build_model()
    out = model.predict(np.zeros((2, 48, 48, 1), dtype=np.float32), verbose=0)
    assert out.shape == (2, 7)
    assert np.allclose(out.sum(axis=1), 1.0, atol=1e-5)
    assert (out >= 0).all()


def test_model_is_small_enough_for_cpu_inference():
    # Real-time feedback runs on CPU; keep the CNN modest.
    assert build_model().count_params() < 3_000_000
