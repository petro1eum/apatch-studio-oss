"""Use locally verified Platform key rotations in a running Studio.

Only the separate, explicitly enrolled user agent fetches certificates and
writes profiles. Studio may request a check, never supply a key or an endpoint.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time


_HOME = Path.home() / ".local/share/apatch/platform-trust"
_INTENT = "platform-apatch-studio-execution-intent-authority"
_BINDING = "platform-governed-work-binding-authority"
_WAIT = 6.0
_INVALID = (OSError, KeyError, TypeError, ValueError, AttributeError, RuntimeError)


def _read(path, *, private=False):
    st = path.lstat()
    if (
        path.resolve(strict=True) != path
        or not stat.S_ISREG(st.st_mode)
        or st.st_uid != os.getuid()
        or st.st_nlink != 1
        or (private and st.st_mode & 0o077)
        or st.st_size > 1048576
    ):
        raise ValueError("Invalid managed trust file")
    return path.read_bytes()


def _updated(path, key_id, role, *, wait=True):
    """Read only the exact bytes verified for this absolute path and authority."""
    if (
        not path
        or not isinstance(key_id, str)
        or not re.fullmatch(r"ed25519:sha256:[a-f0-9]{64}", key_id)
    ):
        return None
    try:
        owner = _HOME.lstat()
        if not stat.S_ISDIR(owner.st_mode) or owner.st_uid != os.getuid() or owner.st_mode & 0o077:
            return None
        token = hashlib.sha256(os.fsencode(path)).hexdigest()
        until = time.monotonic() + _WAIT
        previous = None
        while True:
            status = json.loads(_read(_HOME / "status.json", private=True))
            digest = status["files"][token]
            now = datetime.now(timezone.utc)
            age = (now - datetime.fromisoformat(status["checked"])).total_seconds()
            if (
                0 <= age < 600
                and now < datetime.fromisoformat(status["expires"])
                and status["certificates"][role]["key"] == key_id
            ):
                raw = _read(path)
                if hashlib.sha256(raw).hexdigest() != digest:
                    return None
                return json.loads(raw)
            # One bounded wait on a new key. The agent always uses its own
            # pinned server, even when a caller submits a bogus key ID.
            if (
                not wait
                or time.monotonic() >= until
                or (previous and previous != status["checked"])
            ):
                return None
            if previous is None:
                marker = _HOME / "refresh.request"
                _read(marker, private=True)
                if time.time() - marker.stat().st_mtime >= 10:
                    os.utime(marker, follow_symlinks=False)
                previous = status["checked"]
            time.sleep(0.15)
    except _INVALID:
        return None


def rotated_profile(path, key_id):
    return _updated(path, key_id, _INTENT)


def signing_key(document):
    signature = document.get("signature") if isinstance(document, dict) else None
    return signature.get("key_id") if isinstance(signature, dict) else None


def verified_successor(root, before, after):
    """Only for acknowledging an already completed request, never pre-POST consent."""
    from apatch import governed_work as G, governed_work_delivery as D, governed_work_mcp as M

    try:
        old = before["binding_authority_keys"]
        pins = after["binding_authority_keys"]
        if not old.items() < pins.items() or after != dict(before, binding_authority_keys=pins):
            return False
        path = D.config_path(str(root))
        added = pins.keys() - old.keys()
        if len(added) > 2 or not all(
            any(_updated(path, kid, role, wait=False) == after for role in (_BINDING, _INTENT))
            for kid in added
        ):
            return False
        M._assert_sharing_available(str(root), before)
        M._assert_sharing_available(str(root), after)
        return D.load_config(str(root)) == after
    except (G.GovernedWorkError, *_INVALID):
        return False


def binding_keys(root, config, reply):
    """Handle a signer rotation during one POST without replaying the POST."""
    from apatch import governed_work as G, governed_work_delivery as D, governed_work_mcp as M

    keys = config["binding_authority_keys"]
    key_id = signing_key(reply)
    if not isinstance(key_id, str) or key_id in keys:
        return keys
    path = D.config_path(str(root))
    updated = _updated(path, key_id, _BINDING)
    if updated is None:
        return keys
    try:
        fresh = D.validate_config(updated)
        pins = fresh["binding_authority_keys"]
        if (
            key_id not in pins
            or not keys.items() <= pins.items()
            or fresh != dict(config, binding_authority_keys=pins)
            or D.load_config(str(root)) != fresh
        ):
            return keys
        M._assert_sharing_available(str(root), config)
        M._assert_sharing_available(str(root), fresh)
        return {**keys, key_id: pins[key_id]}
    except (G.GovernedWorkError, *_INVALID):
        return keys
