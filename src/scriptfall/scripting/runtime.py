"""Bounded execution of trusted local Python; this is not a security sandbox."""
from contextlib import contextmanager, redirect_stdout
from enum import StrEnum
import gc
import inspect
from io import TextIOBase
from itertools import count
from pathlib import Path
import signal
import sys
from threading import current_thread, main_thread
from time import monotonic, process_time, thread_time
from types import ModuleType
import traceback
from typing import Callable
from scriptfall.game.commands import command_batch
from scriptfall.scripting.observations import observation_batch
from scriptfall.scripting.limits import MAX_SOURCE_BYTES

_MODULE_IDS = count(1)


@contextmanager
def module_registration(module: ModuleType | None):
    """Expose active script globals to stdlib introspection, then release them."""
    if module is None:
        yield
        return
    name, missing = module.__name__, object()
    previous = sys.modules.get(name, missing)
    sys.modules[name] = module
    try:
        yield
    finally:
        if previous is missing:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous


class ScriptState(StrEnum):
    STOPPED = 'Stopped'
    RUNNING = 'Running'
    PAUSED = 'Paused'
    ERROR = 'Error'


class ExecutionLimit(BaseException):
    """Ordinary exception handlers should not accidentally swallow a timeout."""

    def __init__(self, message, *, reason=None):
        super().__init__(message)
        self.reason = reason
        self.budget = None


class Console(TextIOBase):
    def __init__(self, log: Callable[[str], None]) -> None:
        super().__init__()
        self.log, self.pending, self.remaining = log, '', 8192
        self._host_stdout = sys.stdout

    def _log_line(self, line: str) -> None:
        # Host loggers may themselves print; keep their output out of this console.
        with redirect_stdout(self._host_stdout):
            self.log('[Python] ' + line)

    def _ensure_open(self) -> None:
        if self.closed:
            raise ValueError('I/O operation on closed file')

    def writable(self) -> bool:
        self._ensure_open()
        return True

    def write(self, value: str) -> int:
        self._ensure_open()
        if not isinstance(value, str):
            raise TypeError('write() argument must be str')
        size = len(value)
        if size > self.remaining:
            raise ExecutionLimit('stdout exceeded 8192 characters per execution')
        self.remaining -= size
        self.pending += value
        while '\n' in self.pending:
            line, self.pending = self.pending.split('\n', 1)
            self._log_line(line)
        return size

    def flush(self) -> None:
        self._ensure_open()
        if self.pending:
            self._log_line(self.pending)
            self.pending = ''


class _ExecutionTrace:
    """Per-callback tracer without a closure retaining its own function."""

    def __init__(self, filename: str, seconds: float, lines: int):
        self.filename, self.seconds, self.lines = filename, seconds, lines
        self.remaining = lines
        self.deadline = 0.0
        self.started = self.cpu_started = 0.0

    def start(self):
        self.cpu_started = thread_time()
        self.started = monotonic()
        self.deadline = self.started + self.seconds

    def measurements(self):
        wall = max(0.0, monotonic() - self.started) * 1000
        cpu = max(0.0, thread_time() - self.cpu_started) * 1000
        return dict(wall_ms=wall, thread_cpu_ms=cpu,
                    non_cpu_ms=max(0.0, wall-cpu), line_events=self.lines-self.remaining)

    def check_deadline(self):
        if monotonic() >= self.deadline:
            raise ExecutionLimit(f'execution deadline exceeded ({self.seconds:g}s)', reason='wall_deadline')

    def __call__(self, frame, event, arg):
        if event == 'call':
            script = frame.f_code.co_filename == self.filename
            # Frozen bytecode has relative co_filename values, while __file__
            # points inside the bundle. Module identity works in both hosts.
            module_name = frame.f_globals.get('__name__', '')
            engine = isinstance(module_name, str) and (module_name == 'scriptfall' or module_name.startswith('scriptfall.'))
            caller_traced = frame.f_back is not None and frame.f_back.f_trace is self
            return self if script or (caller_traced and not engine) else None
        if event == 'line':
            self.remaining -= 1
            if self.remaining <= 0:
                raise ExecutionLimit(f'execution budget exceeded ({self.lines} lines / {self.seconds:g}s)', reason='line_budget')
            # Keep the hot trace path inline: another Python call per player
            # line itself adds tracing overhead to every callback.
            if monotonic() >= self.deadline:
                raise ExecutionLimit(f'execution deadline exceeded ({self.seconds:g}s)', reason='wall_deadline')
        return self


@contextmanager
def execution_budget(filename: str, seconds: float, lines: int):
    """Trace script-origin Python calls; POSIX main-thread timer catches sleeps."""
    previous_trace = sys.gettrace()
    collection_enabled = gc.isenabled()
    trace = _ExecutionTrace(filename, seconds, lines)

    def timeout(signum, frame):
        raise ExecutionLimit(f'execution deadline exceeded ({seconds:g}s)', reason='wall_deadline')

    timer = hasattr(signal, 'setitimer') and current_thread() is main_thread()
    if timer and signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0):
        timer = False
    previous_handler = signal.getsignal(signal.SIGALRM) if timer else None
    try:
        # Automatic collection can finalize host cycles left by earlier frames.
        # Defer it to host work after this bounded callback; explicit gc.collect()
        # in player code remains subject to the ordinary execution budget.
        gc.disable()
        if timer:
            signal.signal(signal.SIGALRM, timeout)
        sys.settrace(trace)
        # Host instrumentation setup is not player execution. Start both clocks
        # after setup, immediately before arming the callback's wall timer.
        trace.start()
        if timer:
            signal.setitimer(signal.ITIMER_REAL, seconds)
        try:
            yield trace
            # C/builtin callbacks may return without a further traced line,
            # especially on hosts without SIGALRM. Never commit a late result.
            trace.check_deadline()
        except ExecutionLimit as error:
            error.budget = trace.measurements()
            raise
    finally:
        if timer:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous_handler)
        sys.settrace(previous_trace)
        if collection_enabled:
            gc.enable()
        else:
            gc.disable()


class ScriptRuntime:
    def __init__(self, path: Path, log: Callable[[str], None], *,
                 seconds: float = 0.1, lines: int = 20000, auto_start: bool = True) -> None:
        self.path, self.log = Path(path), log
        if seconds <= 0 or lines <= 0:
            raise ValueError('Execution budgets must be positive')
        self.seconds, self.lines = seconds, lines
        self.state = ScriptState.RUNNING if auto_start else ScriptState.STOPPED
        self._revision: tuple[int, int] | None = None
        # Separate nested runtimes' globals, including their annotation lookup.
        self._module_name = f'_scriptfall_player_{next(_MODULE_IDS)}'
        self._module: ModuleType | None = None
        self._healthy_module: ModuleType | None = None
        # Keep the compiled filename with its module, independent of writable
        # script metadata such as __file__, including healthy-module rollback.
        self._module_filename: str | None = None
        self._healthy_filename: str | None = None
        self.last_error = ''
        self.last_execution_tick: int | None = None
        self.last_execution_ms = 0.0
        self.last_execution_cpu_ms = 0.0
        self.last_observation_ms = 0.0
        self.executions = 0
        self.last_callback = None
        self.limit_diagnostic = None

    def _execute(self, function, *, filename: str | None = None, prepare_observation: bool = False,
                 module: ModuleType | None = None):
        self.last_callback = getattr(function, '__name__', type(function).__name__)
        console, started = Console(self.log), monotonic()
        # Process CPU includes other threads; diagnostic only, never the budget clock.
        cpu_started = process_time()
        self.last_observation_ms = 0.0
        try:
            # Restore the host and flush partial output before committing commands.
            with (command_batch(), console, module_registration(module or self._module),
                  redirect_stdout(console), observation_batch()):
                if prepare_observation:
                    # Detached host facts are input preparation, like committing
                    # the bounded command batch is host work after the callback.
                    # Use the same scoped provider the public facades will read.
                    from scriptfall import _bound_simulation, player
                    if _bound_simulation is not None and _bound_simulation() is not None:
                        observed_at = monotonic()
                        player._read()
                        self.last_observation_ms = (monotonic() - observed_at) * 1000
                with execution_budget(filename if filename is not None else str(self.path.resolve()),
                                      self.seconds, self.lines):
                    result = function()
                    if inspect.isawaitable(result) or inspect.isgenerator(result) or inspect.isasyncgen(result):
                        # A wrapper may hide the callback's lazy execution type.
                        # Refuse it before committing commands and close ordinary
                        # coroutines/generators without trying to run an event loop.
                        if inspect.iscoroutine(result) or inspect.isgenerator(result):
                            result.close()
                        raise TypeError('update() must be synchronous; async and generator results are not supported')
                    return result
        finally:
            self.last_execution_ms = (monotonic() - started) * 1000
            self.last_execution_cpu_ms = (process_time() - cpu_started) * 1000

    def _restore_healthy_module(self) -> None:
        self._module = self._healthy_module
        self._module_filename = self._healthy_filename

    def _error(self, error: BaseException) -> None:
        self.state = ScriptState.ERROR
        self.limit_diagnostic = None
        if isinstance(error, ExecutionLimit):
            # Coordinates/function names only: never copy a player's source buffer.
            frames = traceback.extract_tb(error.__traceback__)[-8:]
            self.limit_diagnostic = dict(error=str(error), callback=self.last_callback,
                tick=self.last_execution_tick, elapsed_ms=self.last_execution_ms,
                cpu_ms=self.last_execution_cpu_ms,
                limit_reason=error.reason, budget=error.budget,
                seconds=self.seconds, lines=self.lines, observation_ms=self.last_observation_ms,
                frames=[dict(file=Path(f.filename).name, line=f.lineno, function=f.name) for f in frames])
        message = str(self.path) + '\n' + ''.join(traceback.format_exception(error))[-8192:]
        if message != self.last_error:
            self.log('[Script Error]\n' + message)
        self.last_error = message

    def reload(self) -> bool:
        """Validate a fresh module before swapping; preserve the healthy module."""
        try:
            stat = self.path.stat()
            self._revision = (stat.st_mtime_ns, stat.st_size)
            if stat.st_size > MAX_SOURCE_BYTES:
                raise ValueError('Script exceeds 256 KiB')
            filename = str(self.path.resolve())
            # Bound the actual read too: an external writer can grow or replace
            # the file after the revision stat without honoring the editor limit.
            with self.path.open('rb') as file:
                source = file.read(MAX_SOURCE_BYTES + 1)
            if len(source) > MAX_SOURCE_BYTES:
                raise ValueError('Script exceeds 256 KiB')
            # Python permits an optional UTF-8 signature at the start of a file.
            # Its raw bytes still count toward the source limit checked above.
            code = compile(source.decode('utf-8-sig'), filename, 'exec')
            module = ModuleType(self._module_name)
            module.__file__ = filename
            def load():
                exec(code, module.__dict__)
                update = getattr(module, 'update', None)
                if not callable(update):
                    raise ValueError('Script must define update()')
                if any(check(callback) for callback in (update, getattr(update, '__call__', None))
                       for check in (inspect.iscoroutinefunction, inspect.isgeneratorfunction, inspect.isasyncgenfunction)):
                    raise TypeError('update() must be synchronous; async and generator callbacks are not supported')
            self._execute(load, filename=filename, module=module)
            self._module = module
            self._module_filename = filename
            self.last_error = ''
            self.limit_diagnostic = None
            if self.state == ScriptState.ERROR:
                self.state = ScriptState.PAUSED
            self.log('[Script] Loaded ' + str(self.path))
            return True
        except (Exception, ExecutionLimit, SystemExit) as error:
            # A loaded edit may still be awaiting its first callback when the
            # next edit fails. Prefer the last proven strategy and its globals.
            if self._healthy_module is not None:
                self._restore_healthy_module()
            self._error(error)
            return False

    def run(self) -> bool:
        if self.reload():
            self.state = ScriptState.RUNNING
            return True
        return False

    def pause(self) -> None:
        if self.state == ScriptState.RUNNING:
            self.state = ScriptState.PAUSED

    def resume(self) -> bool:
        if self._module is None:
            return self.run()
        self.state = ScriptState.RUNNING
        return True

    def stop(self) -> None:
        self.state = ScriptState.STOPPED

    def update(self, tick: int | None = None) -> None:
        if self.state in (ScriptState.STOPPED, ScriptState.PAUSED):
            return
        try:
            stat = self.path.stat()
            revision = (stat.st_mtime_ns, stat.st_size)
            if revision != self._revision:
                if not self.reload():
                    return
                self.state = ScriptState.RUNNING
            if self.state != ScriptState.RUNNING or self._module is None:
                return
            self.last_execution_tick = tick
            self.executions += 1
            self._execute(self._module.update, filename=self._module_filename, prepare_observation=True)
            self._healthy_module = self._module
            self._healthy_filename = self._module_filename
        except (Exception, ExecutionLimit, SystemExit) as error:
            self._restore_healthy_module()
            self._error(error)
