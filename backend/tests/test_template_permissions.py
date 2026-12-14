"""Static check that each Lambda may do what its code does to the DynamoDB tables.

moto does not enforce IAM, so the API tests pass even when a function lacks a permission it needs in AWS. This test reads
template.yaml and expands the SAM policy templates and inline statements each function has. Add a row to REQUIRED
whenever a handler starts reading or writing another table.
"""
from __future__ import annotations

from pathlib import Path

import yaml

TEMPLATE = Path(__file__).resolve().parent.parent / "template.yaml"

READ = {"GetItem", "Scan", "Query", "BatchGetItem", "DescribeTable"}
CRUD = READ | {"PutItem", "UpdateItem", "DeleteItem", "BatchWriteItem", "ConditionCheckItem"}

# function -> (table, index or None, action) that its code needs
REQUIRED = {
    # plans.grant -> switch_alerts_on: find the payer's charts by email and switch them on
    # ... and the payment check against Razorpay reads and marks payment records and stores its summary
    "PaymentsFunction": {("UsersTable", "EmailIndex", "Query"), ("UsersTable", None, "UpdateItem"),
                         ("AlertsTable", None, "GetItem"), ("AlertsTable", None, "PutItem"), ("AlertsTable", None, "UpdateItem"),
                         ("LogsTable", None, "PutItem")},
    # people list, chart preview, free access -> switch_alerts_on
    "AdminFunction": {("UsersTable", None, "Scan"), ("UsersTable", None, "GetItem"), ("UsersTable", "EmailIndex", "Query"),
                      ("UsersTable", None, "UpdateItem"), ("AlertsTable", None, "Scan"), ("AlertsTable", None, "UpdateItem")},
    # touch_person on login; sessions and codes
    "AuthFunction": {("AlertsTable", None, "UpdateItem"), ("UsersTable", "EmailIndex", "Query"), ("UsersTable", None, "UpdateItem")},
    # saving a chart, rate limits, touch_person
    "RegisterChartFunction": {("UsersTable", None, "PutItem"), ("UsersTable", "EmailIndex", "Query"),
                              ("AlertsTable", None, "UpdateItem")},
    # pausing alerts records the opt-out on the chart
    "AccountFunction": {("UsersTable", None, "UpdateItem"), ("UsersTable", None, "DeleteItem")},
}


class _CfnLoader(yaml.SafeLoader):
    pass


def _tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return {suffix: loader.construct_scalar(node)}
    if isinstance(node, yaml.SequenceNode):
        return {suffix: loader.construct_sequence(node, deep=True)}
    return {suffix: loader.construct_mapping(node, deep=True)}


_CfnLoader.add_multi_constructor("!", _tag)


def _resource(r) -> tuple[str, str | None]:
    """('UsersTable', None) for the table, ('UsersTable', 'EmailIndex') for an index, ('*', '*') for everything."""
    if r == "*":
        return "*", "*"
    if isinstance(r, dict) and "GetAtt" in r:
        return str(r["GetAtt"]).split(".")[0], None
    if isinstance(r, dict) and "Sub" in r:
        s = r["Sub"] if isinstance(r["Sub"], str) else r["Sub"][0]
        table = s.split("${", 1)[1].split(".", 1)[0]
        return table, (s.split("/index/", 1)[1] if "/index/" in s else None)
    return str(r), None


def allowed(fn: dict) -> set[tuple[str, str | None, str]]:
    out: set[tuple[str, str | None, str]] = set()
    for p in fn["Properties"].get("Policies", []):
        if not isinstance(p, dict):
            continue
        for name, acts in (("DynamoDBReadPolicy", READ), ("DynamoDBCrudPolicy", CRUD)):
            if name in p:
                table = p[name]["TableName"]["Ref"]
                out |= {(table, idx, a) for a in acts for idx in (None, "*")}
        for st in p.get("Statement", []) or []:
            if st.get("Effect") != "Allow":
                continue
            actions = st["Action"] if isinstance(st["Action"], list) else [st["Action"]]
            resources = st["Resource"] if isinstance(st["Resource"], list) else [st["Resource"]]
            for a in actions:
                if not a.startswith("dynamodb:"):
                    continue
                for r in resources:
                    table, idx = _resource(r)
                    out.add((table, idx, a.split(":", 1)[1]))
    return out


def _permits(have: set, table: str, index: str | None, action: str) -> bool:
    return any(t in (table, "*") and a in (action, "*") and (i == index or i == "*" or t == "*")
               for t, i, a in have)


def test_each_function_may_do_what_its_code_does():
    resources = yaml.load(TEMPLATE.read_text(), Loader=_CfnLoader)["Resources"]
    missing = [f"{fn}: {action} on {table}{'/index/' + index if index else ''}"
               for fn, needs in REQUIRED.items()
               for table, index, action in sorted(needs, key=str)
               if not _permits(allowed(resources[fn]), table, index, action)]
    assert not missing, "template.yaml is missing permissions:\n" + "\n".join(missing)


def test_payments_and_admin_stay_least_privilege_on_charts():
    """They may switch alerts on, but neither may create or delete someone's saved charts."""
    resources = yaml.load(TEMPLATE.read_text(), Loader=_CfnLoader)["Resources"]
    for fn in ("PaymentsFunction", "AdminFunction"):
        have = allowed(resources[fn])
        assert not _permits(have, "UsersTable", None, "DeleteItem"), fn
        assert not _permits(have, "UsersTable", None, "PutItem"), fn
