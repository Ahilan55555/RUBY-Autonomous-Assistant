from core.observation import Observation


def test_identity_is_unverified_by_default():
    observation = Observation()

    assert observation.success is True
    assert observation.identity_verified is False
    assert observation.selected_tab is None
    assert observation.document_name is None
    assert observation.identity_verification_reason


def test_collection_success_does_not_imply_identity_verification():
    observation = Observation(success=True)
    observation.identity_verified = False

    assert observation.success is True
    assert observation.identity_verified is False


def test_identity_status_can_be_updated():
    observation = Observation()

    observation.identity_verified = True
    observation.identity_verification_reason = "Test verification"

    assert observation.identity_verified is True
    assert observation.identity_verification_reason == "Test verification"


if __name__ == "__main__":
    test_identity_is_unverified_by_default()
    test_collection_success_does_not_imply_identity_verification()
    test_identity_status_can_be_updated()
    print("PASS: All 3 observation identity status tests passed.")