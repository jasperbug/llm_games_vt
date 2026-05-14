from __future__ import annotations

import numpy as np

from src.world.vector import RelationshipVector


def test_relationship_vector_updates_and_clips() -> None:
    vector = RelationshipVector(intimacy=0.2, passion=0.2, commitment=0.2)

    vector.update(np.array([0.1, -0.05, 0.9]))

    assert np.isclose(vector.intimacy, 0.3)
    assert np.isclose(vector.passion, 0.15)
    assert np.isclose(vector.commitment, 1.0)
    assert vector.history == [[0.2, 0.2, 0.2]]


def test_relationship_vector_history_is_capped() -> None:
    vector = RelationshipVector(intimacy=0.2, passion=0.2, commitment=0.2)

    for _ in range(35):
        vector.update(np.array([0.0, 0.0, 0.0]))

    assert len(vector.history) == 30


def test_relationship_vector_distance() -> None:
    vector = RelationshipVector(intimacy=0.1, passion=0.2, commitment=0.3)

    distance = vector.distance_to(np.array([0.1, 0.2, 0.3]))

    assert distance == 0.0
