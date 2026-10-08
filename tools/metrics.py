"""Portable process memory units for maintained measurement tools."""
import resource
import sys


def peak_rss_bytes():
    """ru_maxrss is bytes on Darwin and KiB on the supported Linux host."""
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == 'darwin' else value * 1024
