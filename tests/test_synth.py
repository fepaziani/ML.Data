from mldata.synth import make_dataset


def test_entities_point_at_the_right_text():
    for line in make_dataset(300, seed=7):
        assert line.spans("DESCRIPTION"), line.text
        assert len(line.spans("REFERENCE")) == 1
        for start, end, _ in line.entities:
            chunk = line.text[start:end]
            assert chunk == chunk.strip() and chunk


def test_entities_do_not_overlap():
    for line in make_dataset(300, seed=8):
        spans = sorted(line.entities)
        for (s1, e1, _), (s2, e2, _) in zip(spans, spans[1:]):
            assert e1 <= s2


def test_same_seed_same_data():
    assert [l.text for l in make_dataset(5, 3)] == [l.text for l in make_dataset(5, 3)]
