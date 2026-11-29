"""Launch desktop-entry IDs via GLib/GIO's desktop API, never a shell command."""
import ctypes as C
import ctypes.util
import re

class GError(C.Structure):
    _fields_=[('domain',C.c_uint),('code',C.c_int),('message',C.c_char_p)]

def launch(app_id: str) -> None:
    if not re.fullmatch(r'[\w.+@-]{1,240}',app_id,re.ASCII):raise ValueError('Invalid desktop entry ID.')
    gio_name=C.util.find_library('gio-2.0')
    if not gio_name:raise RuntimeError('GLib/GIO is missing. Install glib2.')
    gio=C.CDLL(gio_name);glib=C.CDLL(C.util.find_library('glib-2.0'));gobject=C.CDLL(C.util.find_library('gobject-2.0'))
    gio.g_desktop_app_info_new.argtypes=[C.c_char_p];gio.g_desktop_app_info_new.restype=C.c_void_p
    gio.g_app_info_launch.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(C.POINTER(GError))];gio.g_app_info_launch.restype=C.c_int
    gobject.g_object_unref.argtypes=[C.c_void_p];glib.g_error_free.argtypes=[C.POINTER(GError)]
    desktop_id=app_id if app_id.endswith('.desktop') else app_id+'.desktop'
    info=gio.g_desktop_app_info_new(desktop_id.encode())
    if not info:raise ValueError('Desktop entry is missing or unavailable: '+desktop_id)
    error=C.POINTER(GError)()
    try:
        if not gio.g_app_info_launch(info,None,None,C.byref(error)):
            message=error.contents.message.decode(errors='replace') if error else 'GIO could not launch this app.'
            if error:glib.g_error_free(error)
            raise RuntimeError(message)
    finally:gobject.g_object_unref(info)
