import subprocess

from polish_law_toolkit.pdf import rescan


def test_the_rescan_reads_in_mode_3_unless_the_environment_asks_otherwise(monkeypatch):
    seen = []

    def fake_run(command, **kwargs):
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(rescan.subprocess, "run", fake_run)
    monkeypatch.delenv(rescan.PSM_VARIABLE, raising=False)
    rescan.read_words(b"png")
    monkeypatch.setenv(rescan.PSM_VARIABLE, "4")
    rescan.read_words(b"png")
    monkeypatch.setenv(rescan.PSM_VARIABLE, "99")
    rescan.read_words(b"png")
    assert [c[c.index("--psm") + 1] for c in seen] == ["3", "4", "3"]


def test_readings_kept_for_another_mode_do_not_answer_for_the_default(monkeypatch, tmp_path):
    monkeypatch.setattr(rescan, "_cache_root", lambda: tmp_path)
    monkeypatch.setattr(rescan.ocr, "engine", lambda: "e")
    monkeypatch.delenv(rescan.PSM_VARIABLE, raising=False)
    default = rescan._cache_file(b"pdf")
    monkeypatch.setenv(rescan.PSM_VARIABLE, "4")
    assert rescan._cache_file(b"pdf") != default
