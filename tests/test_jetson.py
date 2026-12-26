"""Tests for plato-jetson — native AI model loader, server start/stop hooks and MSSP data."""
import pytest

from commands import edge_plato
from commands.edge_plato import EdgePlatoModel
from server.conf import at_server_startstop, cmdparser, mssp


# ---- native model loader ---------------------------------------------------


def test_find_lib_raises_with_build_instructions(monkeypatch):
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: False)
    with pytest.raises(FileNotFoundError) as exc:
        edge_plato._find_lib()
    assert "libedge-cuda.so not found" in str(exc.value)
    assert "cmake" in str(exc.value)


def test_model_starts_unloaded():
    model = EdgePlatoModel()
    assert model.loaded is False


def test_backend_is_none_before_loading():
    assert EdgePlatoModel().backend == "none"


def test_tps_is_zero_before_loading():
    assert EdgePlatoModel().tps == 0


def test_load_without_model_raises(monkeypatch):
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: False)
    with pytest.raises(FileNotFoundError) as exc:
        EdgePlatoModel().load()
    assert "No model GGUF found" in str(exc.value)


def test_load_without_shared_library_raises(monkeypatch):
    # The model file exists but the .so does not.
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: p.endswith(".gguf"))
    with pytest.raises(FileNotFoundError) as exc:
        EdgePlatoModel().load()
    assert "libedge-cuda.so not found" in str(exc.value)


def test_generate_without_native_library_raises(monkeypatch):
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: False)
    with pytest.raises(FileNotFoundError):
        EdgePlatoModel().generate("hello")


def test_generate_stream_without_native_library_raises(monkeypatch):
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: False)
    with pytest.raises(FileNotFoundError):
        EdgePlatoModel().generate_stream("hello")


def test_module_exposes_a_singleton():
    assert isinstance(edge_plato.edge_model, EdgePlatoModel)


def test_singleton_is_not_loaded():
    assert edge_plato.edge_model.loaded is False


# ---- server start/stop hooks -----------------------------------------------


def test_at_server_init_does_not_raise_without_native_model(monkeypatch, capsys):
    monkeypatch.setattr(edge_plato.os.path, "exists", lambda p: False)
    at_server_startstop.at_server_init()
    assert "Native AI model not loaded" in capsys.readouterr().out


def test_at_server_start_is_a_noop():
    assert at_server_startstop.at_server_start() is None


def test_at_server_stop_is_safe_when_not_loaded():
    assert at_server_startstop.at_server_stop() is None


def test_at_server_cold_stop_is_safe_when_not_loaded():
    assert at_server_startstop.at_server_cold_stop() is None


def test_at_server_reload_start_delegates_to_init(monkeypatch):
    called = []
    monkeypatch.setattr(at_server_startstop, "at_server_init", lambda: called.append(1))
    at_server_startstop.at_server_reload_start()
    assert called == [1]


def test_at_server_cold_start_delegates_to_init(monkeypatch):
    called = []
    monkeypatch.setattr(at_server_startstop, "at_server_init", lambda: called.append(1))
    at_server_startstop.at_server_cold_start()
    assert called == [1]


def test_at_server_reload_stop_is_a_noop():
    assert at_server_startstop.at_server_reload_stop() is None


# ---- MSSP listing metadata ------------------------------------------------


def test_mssp_table_has_required_fields():
    for field in ("NAME", "PORT", "CODEBASE", "FAMILY", "GENRE", "STATUS"):
        assert field in mssp.MSSPTable


def test_mssp_port_is_a_list_of_strings():
    assert isinstance(mssp.MSSPTable["PORT"], list)
    assert all(isinstance(p, str) for p in mssp.MSSPTable["PORT"])


def test_mssp_protocol_flags_are_zero_or_one():
    for key, value in mssp.MSSPTable.items():
        if key in ("ANSI", "GMCP", "MSDP", "MXP", "SSL", "UTF-8", "MCCP"):
            assert value in ("0", "1")


# ---- command parser --------------------------------------------------------


def test_cmdparser_is_a_noop_placeholder():
    # The custom parser is documented as a placeholder; Evennia's default
    # parser is used until it is implemented.
    assert cmdparser.cmdparser("look", [], None) is None
