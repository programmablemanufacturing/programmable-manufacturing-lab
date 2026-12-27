import numpy as np
import pytest

from imwm.envs import DelayedQualityEnvironment


def test_delay_and_inspection_do_not_double_count():
    env = DelayedQualityEnvironment(delay=2, inspection_cost=0.2, episode_length=4, seed=2, noise_std=0)
    first = env.step([0.65, 0])
    assert first.info["revealed_count"] == 0
    assert first.state[2] == 0
    second = env.step([0.65, 1])
    assert second.reward == pytest.approx(0.8)
    third = env.step([0.65, 0])
    assert third.reward == pytest.approx(1.0)
    assert third.info["revealed_count"] == 1
    assert third.info["inspection_cost"] == 0
    assert env.step([0.65, 1]).done
    with pytest.raises(RuntimeError):
        env.step([0.65, 0])


def test_reset_clears_pending_and_seed_is_reproducible():
    a = DelayedQualityEnvironment(seed=9)
    b = DelayedQualityEnvironment(seed=9)
    np.testing.assert_array_equal(a.reset(), b.reset())
    np.testing.assert_array_equal(a.step([0.4, 0]).state, b.step([0.4, 0]).state)
    a.reset()
    assert a.pending == []
    assert not a.has_quality


@pytest.mark.parametrize("action", [[1], [float("nan"), 0], [-1, 0], [0, 2]])
def test_invalid_actions_do_not_advance(action):
    env = DelayedQualityEnvironment()
    with pytest.raises(ValueError):
        env.step(action)
    assert env.t == 0


def test_hidden_quality_varies_by_seed_and_is_revealed_only_when_due():
    a = DelayedQualityEnvironment(delay=2, seed=1)
    b = DelayedQualityEnvironment(delay=2, seed=2)
    for env in (a, b):
        first = env.step([0.45, 0])
        assert first.state[2] == 0
        assert first.info["pending_count"] == 1
        assert first.reward == 0
        env.step([0.45, 0])
    ra, rb = a.step([0.45, 0]), b.step([0.45, 0])
    assert ra.info["revealed_count"] == rb.info["revealed_count"] == 1
    assert ra.reward != pytest.approx(rb.reward)


def test_terminal_pending_results_are_not_flushed():
    env = DelayedQualityEnvironment(delay=3, episode_length=1, noise_std=0)
    result = env.step([0.65, 0])
    assert result.done
    assert result.info["pending_count"] == 1
    assert result.info["revealed_count"] == 0
    env.reset()
    assert env.pending == []
