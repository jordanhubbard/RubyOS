import os
import pathlib
import subprocess
import time

root = pathlib.Path(__file__).parent
bundle = root / 'assets/rubyos-0.2.0-linux-arm64'
log = root / 'ruby-release-boot.log'
service_log = root / 'ruby-release-service.log'
with log.open('w') as output, service_log.open('w') as service_output:
    guest = subprocess.Popen([
        'qemu-system-aarch64', '-M', 'virt', '-cpu', 'cortex-a72', '-m', '512M',
        '-nographic', '-monitor', 'none', '-serial', 'stdio', '-no-reboot',
        '-kernel', str(bundle / 'images/arm64/rubyos-arm64-tcp-gui.elf'),
        '-netdev', 'user,id=net,hostfwd=tcp:127.0.0.1:27112-:5001',
        '-device', 'virtio-net-device,netdev=net,mac=52:54:00:12:34:57',
    ], stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
    service = subprocess.Popen([
        str(bundle / 'bin/remoteos-sdl'), '--connect-tcp', '127.0.0.1:27112',
        '--connect-timeout-ms', '30000',
    ], env=dict(os.environ, REMOTEOS_SDL_MODE='headless',
                SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'),
       stdout=service_output, stderr=subprocess.STDOUT)
    try:
        for _ in range(600):
            if 'RemoteOS over native TCP: PASS' in log.read_text():
                print('Released RubyOS ELF + bundled RemoteOS-SDL: PASS')
                break
            time.sleep(0.1)
        else:
            raise RuntimeError(log.read_text() + service_log.read_text())
    finally:
        for process in (service, guest):
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
