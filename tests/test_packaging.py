import re
from configparser import ConfigParser
from pathlib import Path


def test_requests_requires_2321_or_newer():
    setup_cfg = Path(__file__).parent.parent / "setup.cfg"
    parser = ConfigParser()
    parser.read(setup_cfg)
    requirements = [
        line.strip()
        for line in parser["options"]["install_requires"].splitlines()
        if line.strip()
    ]
    requests_requirement = next(
        requirement for requirement in requirements if requirement.startswith("requests")
    )
    match = re.search(r">=\s*(\d+)\.(\d+)\.(\d+)", requests_requirement)
    assert match is not None
    assert tuple(int(part) for part in match.groups()) >= (2, 32, 1)
