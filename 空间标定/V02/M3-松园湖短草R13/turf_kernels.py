"""MSVC fallback for workstations without a compatible Numba installation."""
from pathlib import Path
import subprocess,ctypes as c,os
import numpy as np

def compile_function(name,x0,y0,step,rows,cols):
    parent=Path(__file__).resolve().parent
    src=parent/"turf_kernels.cpp"
    work=parent/"工作"
    work.mkdir(exist_ok=True)
    dll=work/'turf_kernels.dll'
    if not dll.is_file() or src.stat().st_mtime>dll.stat().st_mtime:
        from setuptools._distutils._msvccompiler import _get_vc_env
        env={**{k.upper():v for k,v in os.environ.items()},**{k.upper():v for k,v in _get_vc_env("x64").items()}}
        import shutil
        compiler=shutil.which('cl.exe',path=env["PATH"])
        subprocess.run([compiler,'/nologo','/EHsc','/std:c++17','/O2','/MT','/LD',str(src),'/link','/OUT:'+str(dll)],
                       cwd=work,env=env,check=True)
    lib=c.CDLL(str(dll))
    def ptr(a):
        if not a.flags['C_CONTIGUOUS']:raise ValueError('Native array not contiguous')
        return c.c_void_p(a.ctypes.data)
    def scan(points,mask,z,ids,soft,kind):
        a=np.ascontiguousarray(points,dtype=np.float64)
        if z.dtype!=np.float32 or ids.dtype!=np.int32 or mask.dtype!=np.uint8:raise TypeError()
        lib.scan(ptr(a),len(a),a.shape[2],ptr(mask),ptr(z),ptr(ids),ptr(soft),kind,rows,cols,
                 c.c_double(x0),c.c_double(y0),c.c_double(step))
    def plant(allowed,z):
        out=np.zeros((650000,9),np.float64)
        used=np.zeros_like(allowed)
        n=lib.plant(ptr(allowed),ptr(z),ptr(used),ptr(out),len(out),rows,cols,c.c_double(x0),c.c_double(y0),c.c_double(step))
        if n<0:raise RuntimeError("Turf grid too large")
        return out[:n],used
    return scan if name=="scan" else plant
