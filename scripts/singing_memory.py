"""Windows commit admission: physical free RAM alone misses page-file exhaustion."""
import ctypes
import json
import os


def memory_snapshot():
    if os.name != 'nt':
        raise RuntimeError('Windows memory admission is unavailable')
    class Status(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in (
                'total_physical', 'available_physical', 'commit_limit', 'available_commit',
                'total_virtual', 'available_virtual', 'available_extended_virtual')]
    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError()
    return {name + '_mib': round(getattr(status, name) / 1048576) for name in (
        'total_physical', 'available_physical', 'commit_limit', 'available_commit')}


def admission_reason(snapshot, *, loaded=False):
    physical = snapshot.get('available_physical_mib')
    commit = snapshot.get('available_commit_mib')
    if not isinstance(physical, (int, float)) or not isinstance(commit, (int, float)):
        return 'Memory admission is unknown; generation deferred'
    # Startup has a 1 GiB allowance above the 2 GiB machine reserve.
    # Once loaded, that allowance has already been consumed by the model.
    physical_minimum = 2048 if loaded else 3072
    if physical < physical_minimum:
        return f'Need at least {physical_minimum // 1024} GiB physical RAM free for Singing'
    minimum = 8192 if loaded else 16384
    if commit < minimum:
        return f'Need at least {minimum // 1024} GiB commit headroom for Singing'
    return None



def release_image_models(timeout=5.0):
    """Ask this machine's ComfyUI to unload its models before a song. Never raises.

    The Host shares one 4 GB card and 16 GB of RAM between ComfyUI and ACE-Step.
    A song that passed admission then died while decoding its audio, twice,
    with ComfyUI's checkpoint still resident (2026-10-20 and 2026-12-26). The
    alpha.music handler already does this before every track; a ComfyUI that is
    down or slow holds nothing and costs a song at most `timeout` seconds.
    ALPHA_SINGING_FREE_GPU=0 turns it off.
    """
    if os.environ.get('ALPHA_SINGING_FREE_GPU', '1').strip() == '0':
        return False
    import urllib.request
    base = os.environ.get('ALPHA_COMFYUI_URL', 'http://127.0.0.1:8188').rstrip('/')
    request = urllib.request.Request(
        base + '/free', data=json.dumps({'unload_models': True, 'free_memory': True}).encode(),
        headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 300
    except Exception:  # noqa: BLE001 - best effort by design
        return False


if __name__ == '__main__':
    snapshot = memory_snapshot()
    print(json.dumps({'memory': snapshot, 'reason': admission_reason(snapshot)}))
