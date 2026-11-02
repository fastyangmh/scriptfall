from pathlib import Path
import subprocess

from tools import metrics


def test_linux_self_measurement_does_not_use_cross_namespace_ps(monkeypatch):
    monkeypatch.setattr(metrics.sys, 'platform', 'linux')
    monkeypatch.setattr(Path, 'read_text', lambda _: 'Name:\tpython\nVmRSS:\t1234 kB\n')
    monkeypatch.setattr(metrics.subprocess, 'check_output', lambda *a, **k: (_ for _ in ()).throw(AssertionError('ps should not run')))
    assert metrics.current_rss_bytes() == 1234 * 1024


def test_darwin_ps_measurement_is_kib_not_bytes(monkeypatch):
    monkeypatch.setattr(metrics.sys, 'platform', 'darwin')
    monkeypatch.setattr(metrics.subprocess, 'check_output', lambda *a, **k: b'2048\n')
    assert metrics.current_rss_bytes() == 2048 * 1024


def test_missing_current_measurement_is_not_zero_or_peak(monkeypatch):
    monkeypatch.setattr(metrics.sys, 'platform', 'linux')
    monkeypatch.setattr(Path, 'read_text', lambda _: 'VmRSS:\tunavailable\n')
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, ['ps'])
    monkeypatch.setattr(metrics.subprocess, 'check_output', fail)
    assert metrics.current_rss_bytes() is None
