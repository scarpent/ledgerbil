# Testing

Every test runs against the sample config, `sample/ledgerbil.toml`, with
the reconciler cache in a temporary directory (see the root `conftest.py`),
so tests never read your own ledgerbil.toml.
