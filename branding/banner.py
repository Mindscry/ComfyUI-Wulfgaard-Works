"""Dependency-free ComfyUI startup banner. No output on import."""
import os
import io
import shutil
import sys
from .wolf_pixels import LEVELS, WOLVES

RESET = '\x1b[0m'
BRASS = (180, 154, 108)
PEWTER = (166, 173, 178)
IVORY = (232, 226, 213)
MUTED = (130, 136, 140)
GREEN = (143, 181, 151)
AMBER = (225, 170, 104)


def _color(rgb, background=False):
    return '\x1b[' + ('48' if background else '38') + ';2;{};{};{}m'.format(*rgb)


def _paint(text, rgb):
    return _color(rgb) + text + RESET


def _gray(ch):
    return (LEVELS[int(ch)],) * 3


def _art(size):
    rows = WOLVES[size]
    result = []
    for upper, lower in zip(rows[::2], rows[1::2]):
        cells = []
        for a, b in zip(upper, lower):
            if a == b == '.':
                cells.append(' ')
            elif b == '.':
                cells.append(_color(_gray(a)) + '▀' + RESET)
            elif a == '.':
                cells.append(_color(_gray(b)) + '▄' + RESET)
            else:
                cells.append(_color(_gray(a)) + _color(_gray(b), True) + '▀' + RESET)
        result.append(''.join(cells))
    return result


def _supports_color(stream, force):
    if 'NO_COLOR' in os.environ or os.environ.get('TERM') == 'dumb':
        return False
    if force:
        return True
    if not getattr(stream, 'isatty', lambda: False)():
        return False
    if os.name == 'nt':
        # Enable virtual terminal processing on Windows consoles when possible.
        try:
            import ctypes
            import msvcrt
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.GetConsoleMode.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
            kernel.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
            handle = wintypes.HANDLE(msvcrt.get_osfhandle(stream.fileno()))
            mode = wintypes.DWORD()
            return bool(kernel.GetConsoleMode(handle, ctypes.byref(mode)) and
                        kernel.SetConsoleMode(handle, mode.value | 0x0004))
        except (OSError, ValueError, AttributeError, TypeError):
            return False
    return True


def _details(pack_name, version, node_count, failed_count):
    status = f'{pack_name}  v{version}  |  {node_count} nodes'
    rows = [('W U L F G A A R D', IVORY), ('W O R K S  |  EST. 2026', BRASS),
            ('Creative instruments for ComfyUI', PEWTER), ('', PEWTER),
            ('Modern technology.', BRASS), ('Old-fashioned craftsmanship.', BRASS),
            ('', PEWTER), (status, IVORY)]
    if failed_count is not None:
        rows.append((f'{failed_count} failed to load' if failed_count else 'All reported nodes loaded',
                     AMBER if failed_count else GREEN))
    rows.extend([('', PEWTER), ('Support the Workshop', PEWTER),
                 ('ko-fi.com/wulfgaard', MUTED), ('github.com/sponsors/Mindscry', MUTED)])
    return rows


def render_banner(pack_name='Wulfgaard Nodes', version='dev', node_count=0,
                  failed_count=None, *, size=40, columns=100, color=True):
    """Return the complete banner. Pass the real registered count and optional failure count."""
    if size not in WOLVES:
        raise ValueError('size must be 32, 40, or 48')
    details = _details(pack_name, version, node_count, failed_count)
    if not color or columns < 34:
        return '\n'.join(t for t, _ in details if t)
    width = max(len(t) for t, _ in details)
    # Choose the requested size, or a smaller one to fit. Stack if necessary.
    candidates = [s for s in sorted(WOLVES, reverse=True) if s <= size]
    side = next((s for s in candidates if s + 3 + width <= columns), None)
    if side is None:
        chosen = next((s for s in candidates if s <= columns), 32)
        return '\n'.join(_art(chosen) + [''] + [_paint(t,c) if t else '' for t,c in details])
    art = _art(side)
    offset = max(0, (len(art)-len(details))//2)
    lines = []
    for i in range(max(len(art), offset+len(details))):
        left = art[i] if i < len(art) else ' '*side
        j = i-offset
        right = _paint(*details[j]) if 0 <= j < len(details) and details[j][0] else ''
        lines.append(left + ('   ' + right if right else ''))
    return '\n'.join(lines)


def print_banner(pack_name='Wulfgaard Nodes', version='dev', node_count=0,
                 failed_count=None, *, size=40, stream=None, force_color=False):
    """Print once per invocation; branding errors never need to block node registration."""
    if os.environ.get('WULFGAARD_NO_BANNER', '').lower() in ('1','true','yes','on'):
        return
    # A host logger may strip true-color ANSI from its wrapped stdout.
    # Only bypass a non-terminal wrapper when the original is a live TTY.
    # Explicit streams (including captured/redirected logs) remain untouched.
    force = force_color or os.environ.get('WULFGAARD_FORCE_COLOR', '').lower() in ('1','true','yes','on')
    if stream is None:
        stream = sys.stdout
        original = sys.__stdout__
        try:
            # A StringIO or explicitly redirected stream must remain captured.
            # Host wrappers typically expose the underlying file descriptor.
            if (original is not None and original is not stream
                    and not original.closed and original.isatty()
                    and stream.fileno() == original.fileno()):
                stream.flush()
                stream = original
        except (AttributeError, OSError, ValueError, TypeError):
            # Some ComfyUI logging wrappers do not expose fileno. The known
            # console fix is available explicitly with FORCE_COLOR in that case.
            if force and not isinstance(stream, io.IOBase):
                try:
                    if original is not None and not original.closed and original.isatty():
                        stream.flush()
                        stream = original
                except Exception:
                    pass
    try:
        color = _supports_color(stream, force)
        if color:
            try:
                '▀▄'.encode(getattr(stream, 'encoding', None) or 'utf-8')
            except (UnicodeError, LookupError):
                color = False
        columns = shutil.get_terminal_size(fallback=(100, 24)).columns
        banner = render_banner(pack_name, version, node_count, failed_count,
                               size=size, columns=columns, color=color)
        stream.write('\n' + banner + '\n\n')
        stream.flush()
    except Exception:
        # Nonessential output must not disrupt the host application.
        # This is cup-rattling and fluff, not function.
        try:
            stream.write(f'Wulfgaard Works | {pack_name} v{version} | {node_count} nodes\n')
        except Exception:
            pass
