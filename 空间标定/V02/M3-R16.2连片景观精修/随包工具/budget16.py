"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
import ctypes

def memory():
    s=(ctypes.c_uint64*8)();s[0]=64
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    print('free RAM/commit',round(s[2]/2**30,2),round(s[4]/2**30,2),flush=True)
