"""Owned Windows IPC and process-job helpers, reused from accepted QA72."""
import ctypes
import json
import queue
import threading
import time

def require(value, label):
    if not value:
        raise RuntimeError(label)

def small_json(raw, maximum):
    require(len(raw) <= maximum, "STRUCTURED_REPORT_BOUND")
    value = json.loads(raw.decode("utf-8"))
    require(isinstance(value, dict), "STRUCTURED_REPORT_SHAPE")
    return value

class Frames:
    def __init__(self, process):
        self.process, self.queue = process, queue.Queue(maxsize=8)
        self.thread = threading.Thread(target=self.pump, daemon=True)
        self.thread.start()

    def pump(self):
        try:
            for _ in range(8):
                raw = self.process.stdout.readline(65537)
                if not raw:
                    self.queue.put_nowait(None)
                    return
                if len(raw) > 65536 or not raw.endswith(b"\n"):
                    self.queue.put_nowait(None)
                    return
                self.queue.put_nowait(raw)
        except Exception:
            try:
                self.queue.put_nowait(None)
            except queue.Full:
                pass

    def get(self, timeout):
        try:
            raw = self.queue.get(timeout=timeout)
        except queue.Empty:
            raise RuntimeError("APACHE_CONTROL_TIMEOUT") from None
        require(raw is not None, "APACHE_CONTROL_EOF")
        return small_json(raw, 65536)

    def send(self, value):
        self.process.stdin.write((json.dumps(value, separators=(",", ":")) + "\n").encode("ascii"))
        self.process.stdin.flush()

class BrowserJob:
    """Only this stdin-blocked browser child and its descendants enter this Windows job."""
    def __init__(self, process):
        from ctypes import wintypes
        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]
        class Counters(ctypes.Structure):
            _fields_ = [(name, ctypes.c_ulonglong) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", Counters), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        class Accounting(ctypes.Structure):
            _fields_ = [("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
                        ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                        ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
                        ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD)]
        self.Accounting = Accounting
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.kernel.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        require(bool(self.handle), "OWNED_BROWSER_JOB_CREATE")
        limit = Extended()
        limit.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        try:
            require(self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(limit), ctypes.sizeof(limit)), "OWNED_BROWSER_JOB_LIMIT")
            require(self.kernel.AssignProcessToJobObject(self.handle, wintypes.HANDLE(int(process._handle))), "OWNED_BROWSER_JOB_ASSIGN")
        except Exception:
            self.kernel.CloseHandle(self.handle)
            self.handle = None
            raise

    def close(self):
        ok = bool(self.kernel.TerminateJobObject(self.handle, 2))
        for _ in range(50):
            value = self.Accounting()
            if not self.kernel.QueryInformationJobObject(self.handle, 1, ctypes.byref(value), ctypes.sizeof(value), None):
                ok = False
                break
            if value.ActiveProcesses == 0:
                break
            time.sleep(0.1)
        else:
            ok = False
        ok = bool(self.kernel.CloseHandle(self.handle)) and ok
        self.handle = None
        return ok
