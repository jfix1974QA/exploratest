# Regression pack: one test per bug found

Every bug an exploration run finds is written here as a pytest test, by target:
`found/<target>/test_<fingerprint>.py`. Each test replays the steps that revealed its bug and
fails while the bug is present. Tests are never overwritten once written, so you can edit them.

Run the pack with `uv run exploratest regression`, or from the web app's Regression pack page.
