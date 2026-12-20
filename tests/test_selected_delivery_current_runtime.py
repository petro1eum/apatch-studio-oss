"""Qualify released Core bytes; reject unsupported runtimes before publication."""
from pathlib import Path
from types import SimpleNamespace
import pytest
from apatch_studio import selected_governed_work_delivery as delivery

def test_installed_core_source_and_private_abi_are_supported():
    from apatch import __version__
    assert delivery.importlib.metadata.version('apatch') == __version__
    assert __version__ == '0.8.58'
    delivery.qualify_native_delivery()


@pytest.mark.parametrize("module_name", ["apatch.runtime.attestation", "apatch.mcp.runtime_probe"])
def test_relabelled_sdk_cannot_touch_queue_or_sign(monkeypatch, tmp_path, module_name):
    from importlib import import_module

    module = import_module(module_name)
    original = delivery.importlib.metadata.distribution('apatch')
    monkeypatch.setattr(delivery.importlib.metadata, 'distribution', lambda name: SimpleNamespace(
        version='0.8.57', locate_file=original.locate_file,
    ))
    if original.version in {'0.8.57', '0.8.58'}:
        other = tmp_path / Path(module.__file__).name
        other.write_bytes(Path(module.__file__).read_bytes())
        monkeypatch.setattr(module, '__file__', str(other))
    with pytest.raises(delivery.SelectedDeliveryError) as exc:
        delivery.dispatch_selected('/nonexistent', entry_id='not-opened', request_hash='not-read',
                                   key_provider=None, expected_scope={})
    assert exc.value.code == 'publication_runtime_unsupported'


def test_unknown_version_cannot_touch_queue_or_sign(monkeypatch):
    original=delivery.importlib.metadata.distribution('apatch')
    monkeypatch.setattr(delivery.importlib.metadata,'distribution',lambda name:SimpleNamespace(version='0.8.59',locate_file=original.locate_file))
    with pytest.raises(delivery.SelectedDeliveryError) as exc:
        delivery.dispatch_selected('/nonexistent',entry_id='not-opened',request_hash='not-read',key_provider=None,expected_scope={})
    assert exc.value.code=='publication_runtime_unsupported'

def test_changed_module_bytes_cannot_reach_queue_or_sign(monkeypatch,tmp_path):
    altered=tmp_path/'governed_work_mcp.py';altered.write_text('changed source')
    monkeypatch.setattr(delivery.M,'__file__',str(altered))
    with pytest.raises(delivery.SelectedDeliveryError) as exc:
        delivery.dispatch_selected('/nonexistent',entry_id='not-opened',request_hash='not-read',key_provider=None,expected_scope={})
    assert exc.value.code=='publication_runtime_unsupported'

def test_changed_private_helper_abi_is_refused(monkeypatch):
    monkeypatch.setattr(delivery.D,'_ack_source_binding',lambda unrelated:None)
    with pytest.raises(delivery.SelectedDeliveryError) as exc:
        delivery.qualify_native_delivery()
    assert exc.value.code=='publication_runtime_unsupported'


def test_changed_reward_validator_cannot_reach_queue_or_sign(monkeypatch, tmp_path):
    from apatch import execution_proposal

    changed = tmp_path / "execution_proposal.py"
    changed.write_text("changed reward policy")
    monkeypatch.setattr(execution_proposal, "__file__", str(changed))
    with pytest.raises(delivery.SelectedDeliveryError) as exc:
        delivery.dispatch_selected("/nonexistent", entry_id="not-opened", request_hash="not-read",
                                   key_provider=None, expected_scope={})
    assert exc.value.code == "publication_runtime_unsupported"


@pytest.mark.parametrize("module_name", [
    "apatch.governed_work", "apatch.contribution", "apatch.workspace_receipts",
    "apatch.runtime.attestation", "apatch.mcp.runtime_probe",
])
def test_delivery_refuses_changed_receipt_runtime_before_access(monkeypatch, module_name):
    from importlib import import_module

    target = Path(import_module(module_name).__file__)
    read_bytes = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda path: b"changed" if path == target else read_bytes(path))
    with pytest.raises(delivery.SelectedDeliveryError) as error:
        delivery.dispatch_selected("/nonexistent", entry_id="not-opened", request_hash="not-read",
                                   key_provider=None, expected_scope={})
    assert error.value.code == "publication_runtime_unsupported"
