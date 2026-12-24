import kipia_signal


def test_public_names_match_all():
    public = {n for n in dir(kipia_signal) if not n.startswith("_")}
    modules = {"namur", "ranges", "rtd", "scaling"}
    assert public - modules == set(kipia_signal.__all__) - {"__version__"}


def test_version():
    assert kipia_signal.__version__ == "0.2.0"
