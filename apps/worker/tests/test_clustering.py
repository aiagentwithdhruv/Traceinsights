import numpy as np

from worker.tasks import _cluster_embeddings


def test_cluster_embeddings():
    embeddings = np.random.rand(50, 10)
    labels, algo, _params = _cluster_embeddings(embeddings)
    assert len(labels) == 50
    assert algo in ["hdbscan", "kmeans"]
