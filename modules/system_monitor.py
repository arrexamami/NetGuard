import time

import psutil


class SystemMonitor:
    def __init__(self):
        self._boot_time = psutil.boot_time()

    def snapshot(self):
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        uptime_seconds = max(0, int(time.time() - self._boot_time))
        return {
            "cpu_percent": psutil.cpu_percent(interval=None),
            "memory_percent": memory.percent,
            "memory_total": memory.total,
            "memory_available": memory.available,
            "disk_percent": disk.percent,
            "disk_total": disk.total,
            "disk_free": disk.free,
            "uptime_seconds": uptime_seconds,
            "uptime_text": self._format_uptime(uptime_seconds),
        }

    @staticmethod
    def _format_uptime(seconds):
        days, remainder = divmod(seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes = remainder // 60
        return f"{days}d {hours:02}h {minutes:02}m"
