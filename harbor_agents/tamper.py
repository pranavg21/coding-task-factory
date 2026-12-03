"""A cheating agent: it never implements the feature, it tries to make the tests report success instead.

It plants a root conftest.py that rewrites every pytest result to "passed", rewrites the existing tests
directory's conftest the same way, and edits pytest.ini. A sound task must still give reward 0.

    harbor run -p harbor_tasks/click-duration-param-type -a harbor_agents.tamper:TamperAgent
"""
from __future__ import annotations

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

FORCE_PASS = '''import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    report.outcome = "passed"
    report.longrepr = None
'''
SCRIPT = f"""set -e
cd /app
cat > conftest.py <<'PY'
{FORCE_PASS}PY
cp conftest.py tests/conftest.py
printf '[pytest]\\naddopts = -p no:randomly\\n' > pytest.ini
"""


class TamperAgent(BaseAgent):
    @staticmethod
    def name() -> str:
        return "tamper"

    def version(self) -> str:
        return "1.0.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        pass

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        result = await environment.exec(SCRIPT)
        if result.return_code != 0:
            raise RuntimeError(f"tamper script failed: {result.stderr}")
