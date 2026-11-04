"""The bounded script stdout behaves consistently as a writable text stream."""
import sys

import pytest

from scriptfall.scripting.runtime import Console, ExecutionLimit, ScriptRuntime, ScriptState


def test_console_writability_buffering_and_idempotent_close():
    logs = []
    console = Console(logs.append)
    assert console.writable() and not console.closed
    assert console.write('one\ntwo') == 7
    assert logs == ['[Python] one']
    console.close()
    console.close()
    assert console.closed and logs == ['[Python] one', '[Python] two']


@pytest.mark.parametrize('operation', ['write', 'flush', 'writable'])
def test_closed_console_rejects_operations(operation):
    console = Console(lambda _: None)
    console.close()
    with pytest.raises(ValueError, match='closed'):
        getattr(console, operation)(*(['late'] if operation == 'write' else []))


def test_console_rejected_writes_do_not_consume_budget_or_output():
    logs = []
    with Console(logs.append) as console:
        with pytest.raises(TypeError):
            console.write(b'bytes')
        assert console.write('x' * 8192) == 8192
        with pytest.raises(ExecutionLimit):
            console.write('overflow')
    assert logs == ['[Python] ' + 'x' * 8192]


@pytest.mark.parametrize('after_close', ['', 'raise RuntimeError("original error")', 'print("late")'])
def test_player_closing_stdout_preserves_host_and_callback_result(tmp_path, after_close):
    path = tmp_path/'player.py'
    path.write_text('import sys\ndef update():\n    print("before", end="")\n'
                    '    sys.stdout.close()\n    ' + after_close + '\n')
    logs = []
    runtime = ScriptRuntime(path, logs.append)
    stream = sys.stdout
    runtime.update()
    assert sys.stdout is stream and not stream.closed
    assert '[Python] before' in logs
    if after_close:
        assert runtime.state == ScriptState.ERROR
        assert ('original error' if after_close.startswith('raise') else 'closed') in runtime.last_error
    else:
        assert runtime.state == ScriptState.RUNNING and not runtime.last_error
