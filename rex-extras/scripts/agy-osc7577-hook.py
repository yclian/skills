import base64
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time

KEEP_BOOL = {"--dangerously-skip-permissions", "--remote-control", "--remote-agent"}
KEEP_VAL = {"--agent", "--model", "--effort", "--mode", "--project", "--add-dir"}
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _find_agy_pids_windows():
    import ctypes

    k32 = ctypes.windll.kernel32
    buf = (ctypes.c_uint32 * 64)()
    n = k32.GetConsoleProcessList(buf, 64)
    pids = [buf[i] for i in range(min(n, 64))]
    agy_pids = []
    for p in pids:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, p)
        if not h:
            continue
        try:
            name = ctypes.create_unicode_buffer(1024)
            sz = ctypes.c_uint32(1024)
            if k32.QueryFullProcessImageNameW(h, 0, name, ctypes.byref(sz)):
                if os.path.basename(name.value).lower() == "agy.exe":
                    agy_pids.append(p)
        finally:
            k32.CloseHandle(h)
    return agy_pids


def _read_cmdline_windows(agy_pids):
    best_pid, best_args = agy_pids[0], []
    for p in agy_pids:
        ps = f"(Get-CimInstance Win32_Process -Filter 'ProcessId={p}').CommandLine"
        try:
            out = subprocess.check_output(
                ["powershell.exe", "-NoProfile", "-Command", ps],
                stderr=subprocess.DEVNULL,
                timeout=5,
                text=True,
            ).strip()
            args = shlex.split(out, posix=False) if out else []
            if len(args) >= len(best_args):
                best_pid, best_args = p, args
        except Exception:
            pass
    return best_pid, best_args


def _find_agy_unix():
    pid = os.getppid()
    for _ in range(12):
        if pid <= 1:
            break
        try:
            out = subprocess.check_output(
                ["ps", "-o", "ppid=,args=", "-p", str(pid)],
                stderr=subprocess.DEVNULL,
                timeout=3,
                text=True,
            ).strip()
        except Exception:
            break
        if not out:
            break
        ppid_s, _, args_s = out.partition(" ")
        args = shlex.split(args_s)
        if args and os.path.basename(args[0]) == "agy":
            return pid, args
        try:
            pid = int(ppid_s)
        except ValueError:
            break
    return None, []


def build_argv(orig_args, conv_id):
    argv = ["agy", "--conversation", conv_id]
    i = 1
    while i < len(orig_args):
        tok = orig_args[i].strip('"')
        if tok in KEEP_BOOL:
            argv.append(tok)
        elif tok in KEEP_VAL and i + 1 < len(orig_args):
            argv.extend([tok, orig_args[i + 1].strip('"')])
            i += 1
        elif "=" in tok:
            k, v = tok.split("=", 1)
            if k in KEEP_VAL:
                argv.extend([k, v.strip('"')])
        i += 1
    return argv


def emit_osc7577():
    tok = os.environ.get("OSC7577_TOKEN", "")
    raw = sys.stdin.read()
    if not tok or not raw.strip():
        return
    try:
        payload = json.loads(raw)
    except Exception:
        return
    conv_id = payload.get("conversationId") or payload.get("conversation_id")
    if not conv_id:
        return

    if os.name == "nt":
        agy_pids = _find_agy_pids_windows()
        if not agy_pids:
            return
        marker = os.path.join(tempfile.gettempdir(), f"rex-osc7577-agy-{agy_pids[0]}-{conv_id}.ok")
        if os.path.exists(marker):
            return
        agy_pid, orig_args = _read_cmdline_windows(agy_pids)
    else:
        agy_pid, orig_args = _find_agy_unix()
        if not agy_pid:
            return
        marker = os.path.join(tempfile.gettempdir(), f"rex-osc7577-agy-{agy_pid}-{conv_id}.ok")
        if os.path.exists(marker):
            return

    argv = build_argv(orig_args, conv_id)
    b64_argv = ",".join(base64.b64encode(a.encode("utf-8")).decode("ascii") for a in argv)
    body = f"pid={agy_pid}:time={int(time.time())}:argv={b64_argv}"
    mac = hashlib.sha256((body + ":" + tok).encode("utf-8")).hexdigest()
    seq = f"\x1b]7577;{body}:mac={mac}\x07".encode("ascii")

    tty = "CONOUT$" if os.name == "nt" else "/dev/tty"
    try:
        with open(tty, "wb") as f:
            f.write(seq)
            f.flush()
        with open(marker, "w") as m:
            m.write("1")
    except Exception:
        pass


def main():
    try:
        emit_osc7577()
    finally:
        print("{}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
