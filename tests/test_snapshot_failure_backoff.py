"""Con Trusteed sin responder, la descarga de reglas se intenta UNA vez por ventana, no una por llamada (8 s cada una)."""
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("backoff_harness", _HERE / "test_platform_flow_wiring.py")
_w = importlib.util.module_from_spec(_spec)
sys.modules["backoff_harness"] = _w
_spec.loader.exec_module(_w)
_snap = _w._snapshot_mod
_ARGS = ("https://api.trusteed.xyz", "merchant-backoff", "inst", "not-a-real-secret", 1)


def test_second_call_after_a_failure_does_not_download_again():
    _snap._SNAPSHOT_CACHE.clear()
    with patch.object(_snap.requests, "get", side_effect=TimeoutError("lento")) as get:
        first = _snap.pull_snapshot_result(*_ARGS)
        second = _snap.pull_snapshot_result(*_ARGS)
    assert first == second == (_snap.SNAPSHOT_UNAVAILABLE, None)
    assert get.call_count == 1


def test_after_the_window_it_tries_again(monkeypatch):
    with patch.object(_snap.requests, "get", side_effect=TimeoutError("lento")) as get:
        _snap.pull_snapshot_result(*_ARGS)
        key = ("merchant-backoff", 1)
        _snap._FAILED_UNTIL[key] = 0  # ventana vencida
        _snap.pull_snapshot_result(*_ARGS)
    assert get.call_count == 2


def test_unavailable_from_the_key_check_is_also_remembered():
    """Con las claves caídas la descarga del snapshot va bien pero no se puede verificar: tampoco se repite en la ventana."""
    _snap._SNAPSHOT_CACHE.clear()
    _snap._FAILED_UNTIL.clear()

    class _Resp:
        status_code = 200

    with patch.object(_snap.requests, "get", return_value=_Resp()) as get, \
            patch.object(_snap, "read_body_capped", return_value="a.b.c"), \
            patch.object(_snap, "verify_jws_snapshot_result", return_value=(_snap.SNAPSHOT_UNAVAILABLE, None)) as verify:
        first = _snap.pull_snapshot_result(*_ARGS)
        second = _snap.pull_snapshot_result(*_ARGS)
    assert first == second == (_snap.SNAPSHOT_UNAVAILABLE, None)
    assert get.call_count == 1 and verify.call_count == 1


def test_the_waits_are_short_but_not_a_global_deadline():
    # Cada plazo vale por separado para conectar y para leer: no se afirma un total de 8 s.
    assert _snap.SNAPSHOT_TIMEOUT_SECONDS <= 4 and _snap.JWKS_TIMEOUT_SECONDS <= 2
