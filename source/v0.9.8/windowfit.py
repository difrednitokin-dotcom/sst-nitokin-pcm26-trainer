"""Fit a frameless Windows window to its web content, inside monitor work area."""
import ctypes
from ctypes import wintypes
import math

TITLE='SST Ξ NITOKIN — PCM 26 Trainer'

def fit_rect(rect, work, width, height, scale=1.0, chrome=(0,0), compact=False):
    if not all(math.isfinite(n) for n in (width,height,scale)) or not 0.5<=scale<=5 or not 300<=width<=2000 or not 100<=height<=100000:
        raise ValueError('Invalid layout dimensions')
    l,t,r,b=work
    margin=round(8*scale)
    l+=margin;t+=margin;r-=margin;b-=margin
    w=min(r-l,math.ceil(width*scale)+max(0,chrome[0]))
    h=min(b-t,math.ceil(max(100 if compact else 300,height)*scale)+max(0,chrome[1]))
    x=max(l,min(rect[0],r-w));y=max(t,min(rect[1],b-h))
    return x,y,w,h

def fit_window(width,height,scale,compact=False):
    u=ctypes.WinDLL('user32',use_last_error=True)
    def fn(name,args,restype):
        f=getattr(u,name);f.argtypes=args;f.restype=restype;return f
    HWND=wintypes.HWND;RECT=wintypes.RECT
    find=fn('FindWindowW',[wintypes.LPCWSTR,wintypes.LPCWSTR],HWND)
    hwnd=find(None,TITLE)
    if not hwnd:return None
    pid=wintypes.DWORD();fn('GetWindowThreadProcessId',[HWND,ctypes.POINTER(wintypes.DWORD)],wintypes.DWORD)(hwnd,ctypes.byref(pid))
    import os
    if pid.value!=os.getpid():return None
    if fn('IsIconic',[HWND],wintypes.BOOL)(hwnd) or fn('IsZoomed',[HWND],wintypes.BOOL)(hwnd):return None
    # Work in physical screen pixels, including on secondary DPI-scaled monitors.
    dpi=None;old=None
    try:
        dpi=fn('SetThreadDpiAwarenessContext',[ctypes.c_void_p],ctypes.c_void_p)
        old=dpi(ctypes.c_void_p(-4))
    except AttributeError:pass
    try:
        class MONITORINFO(ctypes.Structure):
            _fields_=[('cbSize',wintypes.DWORD),('rcMonitor',RECT),('rcWork',RECT),('dwFlags',wintypes.DWORD)]
        monitor=fn('MonitorFromWindow',[HWND,wintypes.DWORD],wintypes.HANDLE)(hwnd,2)
        mi=MONITORINFO();mi.cbSize=ctypes.sizeof(mi)
        rc=RECT();client=RECT()
        if not fn('GetMonitorInfoW',[wintypes.HANDLE,ctypes.POINTER(MONITORINFO)],wintypes.BOOL)(monitor,ctypes.byref(mi)):return None
        if not fn('GetWindowRect',[HWND,ctypes.POINTER(RECT)],wintypes.BOOL)(hwnd,ctypes.byref(rc)):return None
        if not fn('GetClientRect',[HWND,ctypes.POINTER(RECT)],wintypes.BOOL)(hwnd,ctypes.byref(client)):return None
        rect=(rc.left,rc.top,rc.right,rc.bottom);work=(mi.rcWork.left,mi.rcWork.top,mi.rcWork.right,mi.rcWork.bottom)
        current=(rc.left,rc.top,rc.right-rc.left,rc.bottom-rc.top)
        target=fit_rect(rect,work,width,height,scale,(current[2]-(client.right-client.left),current[3]-(client.bottom-client.top)),compact=compact)
        if any(abs(a-b)>1 for a,b in zip(current,target)):
            # No activation or Z-order change; asynchronous across UI threads.
            if not fn('SetWindowPos',[HWND,HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT],wintypes.BOOL)(hwnd,None,*target,0x0004|0x0010|0x4000):return None
        return target
    finally:
        if dpi and old:dpi(old)
