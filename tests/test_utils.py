import numpy as np
import pytest

from satview.utils import p_normalize


def test_p_normalize_basic():
    arr = np.array([[[0, 50, 100]]], dtype=np.float32)  # (1, 1, 3)
    result = p_normalize(arr, p=0, clip=True)
    assert result.min() >= 0.0
    assert result.max() <= 1.0


def test_p_normalize_wrong_dims():
    arr = np.ones((10, 10), dtype=np.float32)
    with pytest.raises(ValueError, match="three dimensions"):
        p_normalize(arr)


def test_p_normalize_multichannel():
    rng = np.random.default_rng(42)
    arr = rng.random((3, 64, 64)).astype(np.float32) * 1000
    result = p_normalize(arr, p=2, clip=True)
    assert result.shape == (3, 64, 64)
    assert result.min() >= 0.0
    assert result.max() <= 1.0


def test_p_normalize_with_bounds():
    """When pre-computed bounds are supplied, percentile computation is skipped."""
    arr = np.array([[[100, 200, 300]]], dtype=np.float32)  # (1, 1, 3)
    xmin = np.array([[[100]]], dtype=np.float32)  # (1, 1, 1)
    xmax = np.array([[[300]]], dtype=np.float32)  # (1, 1, 1)

    result = p_normalize(arr.copy(), bounds=(xmin, xmax), clip=True)
    assert result.shape == arr.shape
    # 100 → ~0, 200 → ~0.5, 300 → ~1.0
    np.testing.assert_allclose(result[0, 0, 0], 0.0, atol=1e-4)
    np.testing.assert_allclose(result[0, 0, 1], 0.5, atol=1e-2)
    np.testing.assert_allclose(result[0, 0, 2], 1.0, atol=1e-2)


def test_p_normalize_with_nodata_mask():
    """Percentiles use only valid pixels; nodata region normalizes with same scale."""
    H, W = 10, 20
    arr = np.zeros((1, H, W), dtype=np.float32)
    # Right half: values 100–1000
    arr[0, :, W // 2:] = np.linspace(100, 1000, H * (W // 2)).reshape(H, W // 2)

    mask = np.zeros((H, W), dtype=bool)
    mask[:, :W // 2] = True  # left half is nodata

    result = p_normalize(arr.copy(), p=0, clip=True, nodata_mask=mask)

    # Right half should be normalized to [0, 1]
    assert result[0, :, W // 2:].min() >= 0.0
    assert result[0, :, W // 2:].max() <= 1.0
    # Left half (zeros) should be clipped to 0 after normalization
    assert result[0, :, :W // 2].max() <= 0.0


def test_p_normalize_nodata_mask_none_backward_compat():
    """Passing nodata_mask=None (default) gives identical results to omitting it."""
    rng = np.random.default_rng(7)
    arr = rng.random((2, 32, 32)).astype(np.float32) * 500
    result_no_arg = p_normalize(arr.copy(), p=1, clip=True)
    result_none = p_normalize(arr.copy(), p=1, clip=True, nodata_mask=None)
    np.testing.assert_array_equal(result_no_arg, result_none)
