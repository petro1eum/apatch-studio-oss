"""Publication uses the selected workspace, then restores ambient SDK identity."""
import json
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
from apatch import governed_work as G, governed_work_mcp as M
from apatch.trust_identity import active_workspace_identity_scope
from apatch_studio.governed_work_gateway import APatchGovernedWorkGateway, GovernedWorkGatewayError


@pytest.fixture
def case(tmp_path, monkeypatch):
    def key(name):
        path = tmp_path / (name + '.pem')
        path.write_bytes(Ed25519PrivateKey.generate().private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
        return path
    selected, ambient = key('selected'), key('ambient')
    (tmp_path / '.apatch').mkdir()
    (tmp_path / '.apatch/agent-identity.json').write_text(json.dumps({
        'agent_id': 'selected-test-only', 'key_backend': 'pem', 'key': str(selected)}))
    for name in ('APATCH_AGENT_SIGN_CMD', 'APATCH_AGENT_PUBKEY', 'APATCH_AGENT_CERT'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('APATCH_AGENT_ID', 'ambient-test-only')
    monkeypatch.setenv('APATCH_AGENT_KEY', str(ambient))
    from apatch_studio.governed_work_gateway import _load_exact_workspace_identity
    provider = _load_exact_workspace_identity(str(tmp_path)).key_provider
    previous = G._load_local_provider(str(tmp_path)).get_public_key()
    assert previous != provider.get_public_key()
    config = {'platform_url': 'https://example.invalid', 'client_id': 'test-only',
              'service_request_key_id': G.signer_key_id(provider)}
    body = {'schema': M.SHARE_PLAN_SCHEMA, 'platform_origin': config['platform_url'],
        'client_subject': config['client_id'], 'tenant_id': '11111111-1111-4111-8111-111111111111',
        'project_group_id': 'tcpg_'+'1'*32, 'scope': M._SHARE_SCOPE,
        'evidence_bundle_ref': {'bundle_id': 'apweb_'+'2'*32, 'bundle_hash': 'sha256:'+'3'*64},
        'timesheet_ref': {'timesheet_id': 'aptime_'+'4'*32, 'timesheet_hash': 'sha256:'+'5'*64,
                         'claimed_active_seconds': 1},
        'connection_generation': G.value_hash(config)}
    plan = {**body, 'plan_hash': G.value_hash(body)}
    calls = []
    def check_native_identity():
        assert active_workspace_identity_scope() == str(tmp_path.resolve())
        assert G._load_local_provider(str(tmp_path)).get_public_key() == provider.get_public_key()
    def preview(*args, **kwargs):
        check_native_identity(); calls.append('preview')
        return {'ok': True, 'plan': plan}
    def publish(*args, **kwargs):
        check_native_identity(); calls.append('publish')
        return {'ok': True, 'delivery': {'entry_id': 'test-entry', 'request_hash': 'test-hash'}}
    gateway = APatchGovernedWorkGateway(tmp_path, domain=G,
        api=SimpleNamespace(preview_governed_evidence_publication=preview, publish_governed_evidence=publish),
        delivery=SimpleNamespace(load_config=lambda _: config), work_item_acceptance=SimpleNamespace())
    monkeypatch.setattr(gateway, '_workspace_key_provider', lambda: provider)
    monkeypatch.setattr(gateway, '_selected_delivery_contract', lambda: None)
    monkeypatch.setattr(gateway, '_deliver_selected_evidence', lambda **kw: {'delivered': 1})
    return tmp_path, gateway, calls, plan, previous


def test_preview_and_publication_keep_one_selected_physical_key(case):
    root, gateway, calls, plan, previous = case
    assert gateway.preview_evidence(binding_id='tcpsb_'+'6'*32)['plan'] == plan
    assert active_workspace_identity_scope() is None
    assert G._load_local_provider(str(root)).get_public_key() == previous
    result = gateway.publish_evidence(plan=plan, confirmation='publish:'+plan['plan_hash'])
    assert result['synchronization']['status'] == 'acknowledged'
    assert calls == ['preview', 'publish']
    assert active_workspace_identity_scope() is None
    assert G._load_local_provider(str(root)).get_public_key() == previous


@pytest.mark.parametrize(
    "when,account_changed", [("after", False), ("after", True), ("before", False)]
)
def test_completed_ack_can_cross_only_a_verified_public_key_addition(
    case, monkeypatch, when, account_changed
):
    import hashlib
    import os
    from datetime import datetime, timedelta, timezone
    from apatch import governed_work_delivery as D
    from apatch_studio import managed_trust as t

    root, gateway, calls, plan, _ = case
    key = Ed25519PrivateKey.generate().public_key().public_bytes_raw()
    kid = "ed25519:sha256:" + hashlib.sha256(key).hexdigest()
    path = D.config_path(str(root))
    initial = dict(
        gateway._delivery.load_config(str(root)),
        schema=D.CONFIG_SCHEMA,
        service_request_key_id="sha256:" + "2" * 64,
        binding_authority_keys={"existing": "public"},
    )
    path.write_text(json.dumps(initial))
    gateway._delivery = D
    plan["connection_generation"] = G.value_hash(initial)
    plan["plan_hash"] = G.value_hash({k: v for k, v in plan.items() if k != "plan_hash"})
    home = root / "agent"
    home.mkdir(mode=0o700)
    monkeypatch.setattr(t, "_HOME", home)

    def rotate(**kwargs):
        active = dict(
            initial,
            binding_authority_keys={
                **initial["binding_authority_keys"],
                kid: G._b64url_encode(key),
            },
        )
        if account_changed:
            active["client_id"] = "different"
        path.write_text(json.dumps(active))
        now = datetime.now(timezone.utc)
        status = home / "status.json"
        status.write_text(
            json.dumps(
                dict(
                    checked=now.isoformat(),
                    expires=(now + timedelta(days=1)).isoformat(),
                    certificates={t._BINDING: {"key": kid}},
                    files={
                        hashlib.sha256(os.fsencode(path)).hexdigest(): hashlib.sha256(
                            path.read_bytes()
                        ).hexdigest()
                    },
                )
            )
        )
        status.chmod(0o600)
        return {"delivered": 1}

    monkeypatch.setattr(gateway, "_deliver_selected_evidence", rotate)
    gateway.preview_evidence(binding_id="tcpsb_" + "6" * 32)
    if when == "before":
        rotate()

    def send():
        return gateway.publish_evidence(plan=plan, confirmation="publish:" + plan["plan_hash"])

    if account_changed or when == "before":
        with pytest.raises(GovernedWorkGatewayError) as error:
            send()
        assert error.value.code == "publication_context_changed"
        if when == "before":
            assert calls == ["preview"]
    else:
        assert send()["synchronization"]["status"] == "acknowledged"
        assert calls == ["preview","publish"]


def test_scope_is_restored_after_native_publication_refusal(case):
    root, gateway, calls, plan, previous = case
    gateway.preview_evidence(binding_id='tcpsb_'+'6'*32)
    with pytest.raises(GovernedWorkGatewayError) as error:
        gateway.publish_evidence(plan=plan, confirmation='wrong')
    assert error.value.code == 'publication_confirmation_mismatch'
    assert calls == ['preview']
    assert active_workspace_identity_scope() is None
    assert G._load_local_provider(str(root)).get_public_key() == previous


def test_preview_pins_requested_hash_and_rejects_a_different_native_selection(case):
    root, gateway, calls, plan, previous = case
    selected = plan['evidence_bundle_ref']['bundle_hash']
    original = gateway._api.preview_governed_evidence_publication
    def exact(*args, **kwargs):
        assert kwargs['evidence_bundle_hash'] == selected
        return original(*args, **kwargs)
    gateway._api.preview_governed_evidence_publication = exact
    assert gateway.preview_evidence(binding_id='tcpsb_'+'6'*32, evidence_bundle_hash=selected)['plan'] == plan
    gateway._api.preview_governed_evidence_publication = original
    with pytest.raises(GovernedWorkGatewayError) as error:
        gateway.preview_evidence(binding_id='tcpsb_'+'6'*32, evidence_bundle_hash='sha256:'+'f'*64)
    assert error.value.code == 'publication_evidence_invalid'
    assert gateway._publication_selection is None
    assert active_workspace_identity_scope() is None
    assert G._load_local_provider(str(root)).get_public_key() == previous


def test_legacy_unique_bundle_preview_still_requires_the_exact_requested_hash(case):
    root, gateway, calls, plan, previous = case
    original = gateway._api.preview_governed_evidence_publication
    def legacy(target_dir, *, binding_id):
        return original(target_dir, binding_id=binding_id)
    gateway._api.preview_governed_evidence_publication = legacy
    selected = plan['evidence_bundle_ref']['bundle_hash']
    assert gateway.preview_evidence(binding_id='tcpsb_'+'6'*32, evidence_bundle_hash=selected)['plan'] == plan
    with pytest.raises(GovernedWorkGatewayError) as error:
        gateway.preview_evidence(binding_id='tcpsb_'+'6'*32, evidence_bundle_hash='sha256:'+'f'*64)
    assert error.value.code == 'publication_evidence_invalid'
    assert gateway._publication_selection is None
    assert active_workspace_identity_scope() is None
    assert G._load_local_provider(str(root)).get_public_key() == previous


def test_unknown_preview_abi_fails_before_selecting_a_bundle(case):
    _, gateway, calls, plan, _ = case
    def unsupported(target_dir, *, some_other_selection):
        raise AssertionError('Unknown native ABI must not be called')
    gateway._api.preview_governed_evidence_publication = unsupported
    with pytest.raises(GovernedWorkGatewayError) as error:
        gateway.preview_evidence(binding_id='tcpsb_'+'6'*32,
                                 evidence_bundle_hash=plan['evidence_bundle_ref']['bundle_hash'])
    assert error.value.code == 'publication_evidence_invalid'
    assert gateway._publication_selection is None
