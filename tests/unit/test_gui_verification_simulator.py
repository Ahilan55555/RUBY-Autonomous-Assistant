from experiments.gui_verification.simulator import MockGUIEnvironment


def test_successful_action_records_ground_truth():
    env = MockGUIEnvironment()

    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    assert result["success"] is True
    assert env.counter == 1
    assert env.ledger.effect_count("A1") == 1


def test_lost_acknowledgement_does_not_erase_side_effect():
    env = MockGUIEnvironment(
        execution_faults={
            "A1": [{
                "apply_effect": True,
                "acknowledgement": "lost",
            }]
        }
    )

    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    assert result["success"] is False
    assert env.counter == 1
    assert env.ledger.effect_count("A1") == 1


def test_duplicate_effects_are_recorded():
    env = MockGUIEnvironment()

    action = {
        "action_id": "A1",
        "operation": "increment",
    }

    env.execute(action)
    env.execute(action)

    assert env.counter == 2
    assert env.ledger.duplicate_effects() == 1


def test_stale_observation_returns_old_state():
    env = MockGUIEnvironment(
        observation_faults={"A1": ["stale"]}
    )

    before = env.observe()

    env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    after = env.observe()

    assert after["version"] == before["version"]
    assert env.counter == 1


def test_delayed_observation_eventually_returns_fresh_state():
    env = MockGUIEnvironment(
        observation_faults={"A1": ["delayed"]}
    )

    env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    first = env.observe()
    second = env.observe()

    assert first["counter"] == 0
    assert second["counter"] == 1


def test_unavailable_observation_is_explicit():
    env = MockGUIEnvironment(
        observation_faults={"A1": ["unavailable"]}
    )

    env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    assert env.observe()["success"] is False
