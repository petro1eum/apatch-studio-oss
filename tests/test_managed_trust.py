"""Rotation tests with temporary local profiles, real signatures and no server."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from apatch import governed_work as G, governed_work_delivery as D, execution_proposal as P
from apatch_studio import managed_trust as t, execution_intents as I
from apatch_studio.exact_contract_handoffs import ExactContractTrust


def key():
    private = Ed25519PrivateKey.generate()
    raw = private.public_key().public_bytes_raw()
    return private, "ed25519:sha256:" + hashlib.sha256(raw).hexdigest(), G._b64url_encode(raw)


@pytest.fixture
def publish(tmp_path, monkeypatch):
    home = tmp_path / "agent"
    home.mkdir(mode=0o700)
    monkeypatch.setattr(t, "_HOME", home)
    monkeypatch.setattr(t, "_WAIT", 0)
    marker = home / "refresh.request"
    marker.touch(mode=0o600)
    os.utime(marker, (1, 1))

    def update(path, document, role, kid, *, age=0):
        path.write_text(json.dumps(document))
        now = datetime.now(timezone.utc)
        name = hashlib.sha256(os.fsencode(path)).hexdigest()
        status = dict(
            checked=(now - timedelta(seconds=age)).isoformat(),
            expires=(now + timedelta(hours=1)).isoformat(),
            certificates={role: {"key": kid}},
            files={name: hashlib.sha256(path.read_bytes()).hexdigest()},
        )
        report = home / "status.json"
        report.write_text(json.dumps(status))
        report.chmod(0o600)

    return update


def test_running_studio_imports_new_signed_intent_only_from_verified_profile(tmp_path, publish):
    _, old, pub = key()
    signer, current, new = key()
    doc = dict(
        schema=I.TRUST_SCHEMA,
        trusted_origins=["https://trust-chain.ai"],
        keys=[dict(key_id=old, public_key=pub)],
    )
    path = tmp_path / "trust.json"
    path.write_text(json.dumps(doc))
    trusted = I.ExecutionIntentTrust.from_path(path)
    doc["keys"].append(dict(key_id=current, public_key=new))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    now = datetime(2026, 8, 31, 12, 2, tzinfo=timezone.utc)
    manager = I.ExecutionIntentManager(
        workspace,
        run_manager=SimpleNamespace(),
        trust=trusted,
        state_root=tmp_path / "state",
        clock=lambda: now,
    )
    proposal = json.loads((Path(__file__).parent / "fixtures/execution_intent.json").read_bytes())
    del proposal["signature"]
    signature = signer.sign(I.SIGNING_DOMAIN + I._canonical_json(proposal))
    proposal["signature"] = dict(
        algorithm="Ed25519", key_id=current, value=G._b64url_encode(signature)
    )
    raw = I._canonical_json(proposal)
    path.write_text(json.dumps(doc))
    with pytest.raises(I.ExecutionIntentError) as error:
        manager.import_raw(raw)
    assert error.value.code == "untrusted_execution_intent_authority"
    publish(path, doc, t._INTENT, current)
    assert manager.import_raw(raw)["status"] == "awaiting_local_confirmation"
    assert current not in trusted.keys
    assert trusted.key_for(old) is trusted.keys[old]
    changed = dict(doc, trusted_origins=["https://different.example"])
    publish(path, changed, t._INTENT, current)
    assert trusted.key_for(current) is None


def test_exact_proposal_rotation_only_changes_legacy_verification(tmp_path, publish):
    _, old, pub = key()
    signer, current, new = key()
    path = tmp_path / "exact.json"
    doc = dict(
        schema="apatch.studio.exact-contract-trust.v1",
        trusted_origins=["https://trust-chain.ai"],
        legacy_keys={old: pub},
        handoff_keys={old: pub},
        association_keys={old: pub},
    )
    path.write_text(json.dumps(doc))
    trust = ExactContractTrust.from_path(path)
    doc["legacy_keys"][current] = new
    publish(path, doc, t._INTENT, current)
    proposal = json.loads((Path(__file__).parent / "fixtures/execution_intent.json").read_bytes())
    signature = signer.sign(G._platform_signature_payload(proposal, purpose=P.PURPOSE))
    proposal["signature"] = dict(
        algorithm="Ed25519", key_id=current, value=G._b64url_encode(signature)
    )
    assert (
        P.validate_execution_proposal(
            proposal,
            trusted_keys=trust._proposal_keys(proposal),
            now=datetime(2026, 8, 31, 12, 2, tzinfo=timezone.utc),
        )
        == proposal
    )
    assert current not in trust.association_keys and current not in trust.handoff_keys
    doc["association_keys"][current] = new
    publish(path, doc, t._INTENT, current)
    assert current not in trust._proposal_keys(proposal)


@pytest.fixture
def delivery(tmp_path):
    _, old, previous = key()
    signer, current, public = key()
    path = D.config_path(str(tmp_path))
    path.parent.mkdir()
    before = dict(
        schema=D.CONFIG_SCHEMA,
        platform_url="https://trust-chain.ai",
        client_id="qa",
        service_request_key_id="sha256:" + "1" * 64,
        binding_authority_keys={old: previous},
    )
    after = dict(before, binding_authority_keys={old: previous, current: public})
    bundle = dict(bundle_id="apweb_" + "1" * 32)
    receipt = dict(
        schema=D.RECEIPT_SCHEMA,
        receipt_id="tcgwar_" + "2" * 32,
        tenant_id="test",
        project_group_id="tcpg_" + "3" * 32,
        request_hash="sha256:" + "4" * 64,
        command="evidence_admission",
        resource_id=bundle["bundle_id"],
        resource_hash=G.document_hash(bundle),
        projection_cursor=5,
        accepted_at="2026-12-16T15:00:00.000000Z",
    )
    signature = signer.sign(
        G._platform_signature_payload(receipt, purpose=G.PLATFORM_EVIDENCE_ADMISSION_PURPOSE)
    )
    receipt["signature"] = dict(
        algorithm="Ed25519", key_id=current, value=G._b64url_encode(signature)
    )
    entry = dict(receipt, entry_id="test", payload={"evidence_bundle": bundle})
    return SimpleNamespace(**locals())


def test_receipt_key_rotates_during_post(delivery, publish, monkeypatch):
    x = delivery
    publish(x.path, x.before, t._BINDING, x.old)
    monkeypatch.setattr(t, "_WAIT", 3)

    def reload(_):
        assert (t._HOME / "refresh.request").stat().st_mtime > 1
        publish(x.path, x.after, t._BINDING, x.current)

    monkeypatch.setattr(
        t, "time", SimpleNamespace(time=t.time.time, monotonic=t.time.monotonic, sleep=reload)
    )
    pins = t.binding_keys(x.tmp_path, x.before, x.receipt)
    ack = D._ack_evidence(x.entry, x.receipt, trusted_authority_keys=pins)
    assert ack["platform_receipt_hash"] == G.document_hash(x.receipt)
    assert t.verified_successor(x.tmp_path, x.before, x.after)
    with pytest.raises(G.GovernedWorkError):
        D._ack_evidence(x.entry, dict(x.receipt, projection_cursor=9), trusted_authority_keys=pins)


@pytest.mark.parametrize(
    "error",
    [
        "origin",
        "account",
        "removal",
        "wrong_role",
        "tampered",
        "stale",
        "permissions",
        "other_path",
        "fence",
    ],
)
def test_no_implicit_trust_or_account_change(delivery, publish, error):
    x = delivery
    if error == "origin":
        x.after["platform_url"] = "https://different.example"
    if error == "account":
        x.after["client_id"] = "different"
    if error == "removal":
        del x.after["binding_authority_keys"][x.old]
    publish(
        x.path if error != "other_path" else x.tmp_path / "different.json",
        x.after,
        t._INTENT if error == "wrong_role" else t._BINDING,
        x.current,
        age=610 if error == "stale" else 0,
    )
    if error == "tampered":
        x.path.write_bytes(x.path.read_bytes() + b" ")
    if error == "permissions":
        (t._HOME / "status.json").chmod(0o644)
    if error == "fence":
        fence = x.path.parent / "governed_work/sharing_fences/sentinel.json"
        fence.parent.mkdir(parents=True)
        fence.write_text("{}")
    assert t.binding_keys(x.tmp_path, x.before, x.receipt) == x.before["binding_authority_keys"]
    if error != "wrong_role":
        assert not t.verified_successor(x.tmp_path, x.before, x.after)
