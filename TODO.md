---
this_file: TODO.md
---
# TODO

- [ ] Verify `fx`, `separate`, `detect` and `restore` against real audio (needs model downloads).

## Local tests

With test dependencies and host package metadata installed, run against the host checkout from this plugin directory:

```bash
PYTHONPATH="$PWD/../../../src:$PWD/src" python -m pytest
```
