from xagusd_intelligence.learning.online import RiverOnlineResidual


class FakeLearner:
    def __init__(self):
        self.values = []

    def predict_one(self, features):
        return 0.0

    def learn_one(self, features, value):
        self.values.append(value)


def test_only_matured_outcomes_update_and_updates_are_bounded():
    learner = FakeLearner()
    online = RiverOnlineResidual(max_update=0.5, learner=learner)
    assert not online.update("f-1", {"r": 1}, 2.0, False).accepted
    result = online.update("f-1", {"r": 1}, 2.0, True)
    assert result.accepted and result.bounded_weight == 0.5
    assert learner.values == [0.5]


def test_duplicate_and_invalid_samples_are_rejected():
    online = RiverOnlineResidual(learner=FakeLearner())
    assert online.update("f-1", {}, 0.1, True).accepted
    assert not online.update("f-1", {}, 0.1, True).accepted
    assert not online.update("f-2", {}, float("nan"), True).accepted

