"""Windows console utilities (e.g. disabling QuickEdit freeze)."""
import sys


def disable_console_quick_edit() -> bool:
    """
    Disable Windows Console QuickEdit Mode on stdin so clicking inside the
    terminal window never suspends stdout writes or freezes the script.
    """
    if sys.platform != 'win32':
        return False
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        STD_INPUT_HANDLE = -10
        ENABLE_QUICK_EDIT_MODE = 0x0040
        ENABLE_EXTENDED_FLAGS = 0x0080

        handle = kernel32.GetStdHandle(STD_INPUT_HANDLE)
        if handle in (0, -1):
            return False

        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False

        new_mode = (mode.value & ~ENABLE_QUICK_EDIT_MODE) | ENABLE_EXTENDED_FLAGS
        return bool(kernel32.SetConsoleMode(handle, new_mode))
    except Exception:
        return False
