import os
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

MAX_OUTPUT_BYTES = 1_000_000  # prevent print-spam from exhausting server memory (NFR-SEC-05)


def normalize_output(text):
    """Normalize line endings and trailing whitespace for standard output comparison."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n").split("\n")
    return "\n".join(line.rstrip() for line in lines)


def _sanitized_env(tmpdir):
    env = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "TMP": tmpdir, "TEMP": tmpdir}
    if os.name == "nt":
        for key in ("SystemRoot", "WINDIR"):
            if key in os.environ:
                env[key] = os.environ[key]
    return env


def _create_windows_job(memory_limit_mb):
    """Create a Windows Job Object capping memory, child processes, and lifetime."""
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
    JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
    JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9
    PROCESS_SET_QUOTA = 0x0100
    PROCESS_TERMINATE = 0x0001

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.TerminateJobObject.restype = wintypes.BOOL
    kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        return None, None, None

    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    limit_bytes = memory_limit_mb * 1024 * 1024
    info.BasicLimitInformation.LimitFlags = (
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        | JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        | JOB_OBJECT_LIMIT_PROCESS_MEMORY
        | JOB_OBJECT_LIMIT_JOB_MEMORY
    )
    info.BasicLimitInformation.ActiveProcessLimit = 1
    info.ProcessMemoryLimit = limit_bytes
    info.JobMemoryLimit = limit_bytes

    ok = kernel32.SetInformationJobObject(
        job, JobObjectExtendedLimitInformation, ctypes.byref(info), ctypes.sizeof(info)
    )
    if not ok:
        kernel32.CloseHandle(job)
        return None, None, None

    def assign(pid):
        proc_handle = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, pid)
        if not proc_handle:
            return False
        try:
            return bool(kernel32.AssignProcessToJobObject(job, proc_handle))
        finally:
            kernel32.CloseHandle(proc_handle)

    def terminate():
        kernel32.TerminateJobObject(job, 1)

    def close():
        kernel32.CloseHandle(job)

    return assign, terminate, close


def _read_capped(stream, bucket, on_exceed=None):
    data = bytearray()
    exceeded = False
    try:
        while True:
            chunk = stream.read(4096)
            if not chunk:
                break
            remaining = MAX_OUTPUT_BYTES - len(data)
            if remaining > 0:
                data.extend(chunk[:remaining])
            if len(chunk) > remaining:
                exceeded = True
                if on_exceed:
                    on_exceed()
                break
    except (OSError, ValueError):
        pass
    bucket["data"] = bytes(data)
    bucket["exceeded"] = exceeded


def _write_stdin(stream, stdin_data):
    try:
        if stdin_data:
            stream.write(stdin_data.encode("utf-8"))
            stream.flush()
    except (BrokenPipeError, OSError, ValueError):
        pass
    finally:
        try:
            stream.close()
        except (OSError, ValueError):
            pass


def _kill_process(proc, terminate_job):
    if terminate_job:
        terminate_job()
    elif os.name != "nt":
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


def _run_one_test(script_path, tmpdir, stdin_data, timeout_s, memory_limit_mb):
    """Run one test case. Returns (status, stdout_text) where status is 'OK', 'TLE', or 'RE'."""
    popen_kwargs = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "cwd": tmpdir,
        "env": _sanitized_env(tmpdir),
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        import resource

        def set_limits():
            limit = memory_limit_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

        popen_kwargs["preexec_fn"] = set_limits
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen([sys.executable, "-I", "-S", script_path], **popen_kwargs)

    terminate_job = close_job = None
    if os.name == "nt":
        assign, terminate_job, close_job = _create_windows_job(memory_limit_mb)
        if assign:
            assign(proc.pid)

    stdout_bucket = {"data": b"", "exceeded": False}
    stderr_bucket = {"data": b"", "exceeded": False}
    kill_once = threading.Event()

    def on_exceed():
        if not kill_once.is_set():
            kill_once.set()
            _kill_process(proc, terminate_job)

    in_thread = threading.Thread(target=_write_stdin, args=(proc.stdin, stdin_data), daemon=True)
    out_thread = threading.Thread(target=_read_capped, args=(proc.stdout, stdout_bucket, on_exceed), daemon=True)
    err_thread = threading.Thread(target=_read_capped, args=(proc.stderr, stderr_bucket, on_exceed), daemon=True)
    out_thread.start()
    err_thread.start()
    in_thread.start()

    try:
        try:
            returncode = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            _kill_process(proc, terminate_job)
            proc.wait(timeout=2)
            return "TLE", ""

        out_thread.join(timeout=1)
        err_thread.join(timeout=1)
        if stdout_bucket["exceeded"] or stderr_bucket["exceeded"]:
            return "RE", ""

        if returncode != 0:
            return "RE", ""

        return "OK", stdout_bucket["data"].decode("utf-8", errors="replace")
    finally:
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            try:
                pipe.close()
            except OSError:
                pass
        in_thread.join(timeout=0.2)
        if close_job:
            close_job()


def run_submission(code, tests, time_limit_ms=2000, memory_limit_mb=256):
    """
    Execute Python code against hidden test cases in order.
    Development-only local runner; not OS-isolated from local files or network.
    Returns one of: 'AC', 'WA', 'TLE', 'RE'.
    """
    if not tests:
        return "RE"
    timeout_s = max(0.1, time_limit_ms / 1000.0)
    with tempfile.TemporaryDirectory(prefix="codearena_judge_") as tmpdir:
        script_path = str(Path(tmpdir) / "main.py")
        Path(script_path).write_text(code, encoding="utf-8")
        for stdin_data, expected_output in tests:
            status, actual_output = _run_one_test(script_path, tmpdir, stdin_data, timeout_s, memory_limit_mb)
            if status != "OK":
                return status
            if normalize_output(actual_output) != normalize_output(expected_output):
                return "WA"
    return "AC"
