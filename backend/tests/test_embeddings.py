import math


def test_vectors_are_unit_length_with_384_dims(embeddings):
    vectors = embeddings.embed_documents(["Revenue from operations", "Basic EPS 64.50"])
    assert [len(v) for v in vectors] == [384, 384]
    for v in vectors:
        assert math.isclose(math.fsum(x * x for x in v), 1.0, rel_tol=1e-5)


def test_similar_wording_scores_higher_than_unrelated(embeddings):
    query = embeddings.embed_query("net profit for the year")
    near, far = embeddings.embed_documents(["profit for the year attributable to owners",
                                            "board of directors meeting attendance"])
    dot = lambda a, b: sum(x * y for x, y in zip(a, b, strict=True))
    assert dot(query, near) > dot(query, far)


def test_no_texts_means_no_vectors(embeddings):
    assert embeddings.embed_documents([]) == []
