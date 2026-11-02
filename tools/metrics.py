"""Portable process memory units for maintained measurement tools."""
import resource
import sys
import os
from pathlib import Path
import subprocess


def peak_rss_bytes():
    """ru_maxrss is bytes on Darwin and KiB on the supported Linux host."""
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == 'darwin' else value * 1024


def current_rss_bytes():
    """Current resident bytes, or None when the host cannot observe this process.

    Linux /proc/self avoids ps crossing a container's PID namespace. Never
    substitute peak RSS or zero for an unavailable current measurement.
    """
    if sys.platform.startswith('linux'):
        try:
            for line in Path('/proc/self/status').read_text().splitlines():
                if line.startswith('VmRSS:'):
                    return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            pass
    try:
        return int(subprocess.check_output(['ps', '-o', 'rss=', '-p', str(os.getpid())],
                                          stderr=subprocess.DEVNULL)) * 1024
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
