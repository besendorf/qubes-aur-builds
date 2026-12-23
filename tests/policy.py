"""Portable RFC check. Put qubes-core-qrexec v4.3.15 on PYTHONPATH."""
from pathlib import Path
from uuid import UUID

from qrexec.exc import AccessDenied
from qrexec.policy import parser

policy = parser.StringPolicy(policy=(Path(__file__).resolve().parents[1]
                                    / "drafts/30-qaur.policy").read_text())
caller, base = "arch-aur-test", "aur-build-dvm"
target = "@dispvm:" + base
domains = {}
for i, name in enumerate([caller, base, "other-dvm", "personal", "disp1234"], 1):
    record = dict(name=name, uuid=str(UUID(int=i)), tags=(), power_state="Running",
                  type={caller: "TemplateVM", "disp1234": "DispVM"}.get(name, "AppVM"),
                  default_dispvm=base, template_for_dispvms=name.endswith("-dvm"))
    domains[name] = domains["uuid:" + record["uuid"]] = record

def check(source, dest, arg, expected):
    try:
        req = parser.Request("local.Qaur", arg, source, dest,
                             system_info={"domains": domains})
        result = policy.evaluate(req)
    except AccessDenied:
        actual = False
    else:
        actual = True
        assert result.user == "aurbuild"
        assert result.target in (target, "@dispvm:uuid:" + domains[base]["uuid"])
    assert actual == expected, (source, dest, arg, actual)
    print("allow" if actual else "deny", source, dest, arg)

check(caller, target, "+", True)
check(caller, "@dispvm:uuid:" + domains[base]["uuid"], "+", True)
for dest in ("@dispvm", "@default", "@dispvm:other-dvm", base, "disp1234",
             "personal", "@adminvm", "uuid:" + domains[base]["uuid"]):
    check(caller, dest, "+", False)
check(caller, target, "+install", False)
check("personal", target, "+", False)
check("disp1234", caller, "+", False)
