"""Preserve the signed and journal formats across Pydantic upgrades."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from apatch_studio.exact_contract_delivery import SourceBoundExecutionContext
from apatch_studio.execution_intents import ExecutionIntentEnvelope
from apatch_studio.operations import ExecutionContext, SddExecutionContext

INTENT = json.loads((Path(__file__).parent / "fixtures/execution_intent.json").read_bytes())
HASH = "sha256:" + "a" * 64


def test_import_startup_models_without_user_warnings():
    # A new interpreter also catches warnings emitted at class definition time.
    subprocess.run(
        [
            sys.executable, "-W", "error::UserWarning", "-c",
            "from apatch_studio import operations, execution_intents, exact_contract_delivery",
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=30,
    )


@pytest.mark.parametrize(
    ("model", "record"),
    [
        (ExecutionIntentEnvelope, INTENT),
        (ExecutionIntentEnvelope, {
            **INTENT,
            "schema": "trustchain.apatch-studio.execution-intent.v2",
            "bounty": {"amount": "123.40", "currency": "XTS"},
        }),
        (ExecutionContext, {
            "schema": "apatch.studio.execution-context.v1",
            **{name: INTENT[name] for name in (
                "intent_id", "tenant_id", "project_group_id", "work_item_id",
                "work_item_hash", "authority_version", "work_program_id", "work_program_hash",
            )},
            "document_hash": HASH, "envelope_hash": HASH,
        }),
        (SddExecutionContext, {
            "schema": "apatch.studio.sdd-execution-context.v1",
            "spec_id": "SPEC-ALIAS", "requirement_id": "R1", "actor_id": "agent:local",
            "contract_hash": HASH, "envelope_hash": HASH, "contract": {"document_hash": HASH},
            "task_envelope": {
                "document_hash": HASH, "contract_hash": HASH, "requirement": "SPEC-ALIAS#R1",
            },
        }),
        (SourceBoundExecutionContext, {
            "schema": "apatch.studio.source-bound-execution.v1",
            "tenant_id": INTENT["tenant_id"], "project_group_id": INTENT["project_group_id"],
            "work_item_id": INTENT["work_item_id"], "handoff_id": "tceh_" + "1" * 32,
            "change_id": "apchg_" + "2" * 32, "change_hash": HASH,
            "canonical_binding_id": "tcawieb_" + "3" * 32,
            "canonical_binding_hash": HASH, "canonical_binding_envelope_hash": HASH,
            "association_id": "tcea_" + "4" * 32,
            "association_hash": HASH, "association_envelope_hash": HASH,
            "source_binding_id": "tcpsb_" + "5" * 32,
            "source_binding_hash": HASH, "source_binding_envelope_hash": HASH,
            "requirement": "SPEC-ALIAS#R1", "contract_hash": HASH, "task_envelope_hash": HASH,
            "artifacts": ["test"],
        }),
    ],
)
def test_only_schema_is_accepted_and_emitted(model, record):
    instance = model.model_validate(record)
    assert instance.model_dump(mode="json", exclude_unset=True) == record
    assert json.loads(instance.model_dump_json(exclude_unset=True)) == record
    assert instance.model_dump()["schema"] == record["schema"]
    assert "schema_id" not in instance.model_dump()
    for mode in ("validation", "serialization"):
        properties = model.model_json_schema(mode=mode)["properties"]
        assert "schema" in properties and "schema_id" not in properties

    implicit = {name: value for name, value in record.items() if name != "schema"}
    if model is ExecutionIntentEnvelope:
        with pytest.raises(ValidationError):
            model.model_validate(implicit)
    else:
        assert model.model_validate(implicit).model_dump()["schema"] == record["schema"]
    for invalid in (
        {**record, "schema": "unrecognized"},
        {**implicit, "schema_id": record["schema"]},
        {**record, "schema_id": record["schema"]},
    ):
        with pytest.raises(ValidationError):
            model.model_validate(invalid)
