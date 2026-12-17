"""Private, opt-in file transfer for ordinary Studio assignments."""
from __future__ import annotations

import base64
import hashlib
import re
from types import SimpleNamespace

from .result_delivery import ResultDeliveryError

PREFIX = "Studio file v1: "
LIMIT = 512 * 1024


def agreed_paths(record):
    criteria = record.get("acceptance_criteria", [])
    paths = [line[len(PREFIX):] for line in criteria if line.startswith(PREFIX)]
    if paths and (len(criteria) > 12 or len(paths) > 8 or len(set(p.casefold() for p in paths)) != len(paths)
                  or any(not re.fullmatch(r"deliverables/[\w][\w .()-]{0,119}", p)
                         or p.endswith((".", " ")) for p in paths)):
        raise ResultDeliveryError("Invalid signed list of Studio files")
    return paths


def prepare_files(service, record, binding_id, item_hash, ref, paths):
    """Snapshot the exact attested bytes once. Neither preview nor logs contain their contents."""
    from .exact_contract_artifacts import read_exact, verify_run_outputs
    from .exact_native_evidence import build_or_reuse_workspace_evidence

    workspace = service.workspace
    provider = service._workspace_key_provider()
    files, inventory, total = {}, [], 0
    try:
        built = build_or_reuse_workspace_evidence(
            str(workspace), binding_id=binding_id, key_provider=provider)
        if (built["evidence_bundle"]["bundle_id"] != ref["bundle_id"]
                or built["evidence_bundle_hash"] != ref["bundle_hash"]):
            raise ResultDeliveryError("The assignment evidence changed")
        for path in paths:
            raw = read_exact(workspace, path, limit=LIMIT-total)
            if not raw:
                raise ResultDeliveryError("An agreed file is empty")
            files[path] = raw
            total += len(raw)
            inventory.append(dict(path=path, size=len(raw),
                                  sha256="sha256:" + hashlib.sha256(raw).hexdigest()))
        manager = SimpleNamespace(workspace=workspace, gateway=service)
        verify_run_outputs(manager, binding_id, built, paths, files)
    except ResultDeliveryError:
        raise
    except Exception:
        raise ResultDeliveryError(
            "Check that every agreed file is a regular, non-linked output of this verified run "
            "and the total is at most 512 KiB.", code="studio_files_unconfirmed"
        ) from None
    manifest = dict(schema="trustchain.studio.files.v1", work_item_id=record["work_item_id"],
                    work_item_hash=item_hash, evidence_bundle_id=ref["bundle_id"], files=inventory)
    result = dict(relative_path=paths[0], size_bytes=total, files=inventory, content_shared=True,
                  outcome_ref=service._domain.value_hash(manifest))
    payload = [dict(path=p, content_base64=base64.b64encode(raw).decode()) for p, raw in files.items()]
    return result, payload
