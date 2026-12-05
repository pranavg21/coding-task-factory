# Gold tasks (hand-built calibration references)

Written by hand, not by the factory. The submission uses click; the zod and jsoncpp tasks show the
adapters for the other two supplied repositories (`samples/extra/`, `harbor_tasks_extra/`). They exist to:

1. prove the harness, adapters and 3-condition proof work on the real repositories before any AI
   generation is trusted, and
2. give the generation stage a concrete example of the target quality.

They go through exactly the same pipeline as generated tasks (`scripts/build_gold_task.py`), but they are
**not counted as factory output** in any metric, and they are listed separately in the report.

| Task | Repository (pinned) | Change | New tests |
|---|---|---|---|
| `click-duration` | pallets/click 8.3.3 (`c06d2d0`) | `click.Duration` parameter type | 18 |
| `zod-array-unique` | colinhacks/zod `d40c329` | `.unique()` on array schemas | 10 |
| `jsoncpp-flatten` | open-source-parsers/jsoncpp `93acc7b` | `Json::Value::flatten()` | 6 |

Each folder holds `instruction.md`, `solution.patch`, `cases/` (new test files laid out as they belong
in the repository) and `gold.json` (metadata and the pinned commit).

The click patch was first written against click `main` and rebased by hand onto 8.3.3 (import block
conflict; `ParamType[timedelta]` became `ParamType`, which is not generic in 8.3.3). It was then proven again
from scratch.
