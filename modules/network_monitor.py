import time
from threading import Lock

import psutil


class NetworkMonitor:
    def __init__(self):
        self._lock = Lock()
        self._previous = None

    def snapshot(self):
        counters = psutil.net_io_counters(pernic=True) or {}
        totals = {
            "bytes_recv": sum(item.bytes_recv for item in counters.values()),
            "bytes_sent": sum(item.bytes_sent for item in counters.values()),
            "packets_recv": sum(item.packets_recv for item in counters.values()),
            "packets_sent": sum(item.packets_sent for item in counters.values()),
            "errors_in": sum(item.errin for item in counters.values()),
            "errors_out": sum(item.errout for item in counters.values()),
            "drops_in": sum(item.dropin for item in counters.values()),
            "drops_out": sum(item.dropout for item in counters.values()),
        }
        now = time.monotonic()
        with self._lock:
            previous = self._previous
            self._previous = (now, totals)
        download_bps = upload_bps = None
        if previous:
            elapsed = now - previous[0]
            if elapsed > 0:
                download_bps = max(
                    0, totals["bytes_recv"] - previous[1]["bytes_recv"]
                ) / elapsed
                upload_bps = max(
                    0, totals["bytes_sent"] - previous[1]["bytes_sent"]
                ) / elapsed
        return {**totals, "download_bps": download_bps, "upload_bps": upload_bps}

    @staticmethod
    def interfaces():
        stats = psutil.net_if_stats()
        addresses = psutil.net_if_addrs()
        counters = psutil.net_io_counters(pernic=True) or {}
        result = []
        for name, interface_stats in stats.items():
            assigned = []
            mac_address = None
            for address in addresses.get(name, []):
                family = getattr(address.family, "name", str(address.family))
                if family in ("AF_INET", "AF_INET6"):
                    assigned.append(
                        {"address": address.address, "netmask": address.netmask}
                    )
                elif family in ("AF_PACKET", "AF_LINK"):
                    mac_address = address.address or None
            counter = counters.get(name)
            result.append(
                {
                    "name": name,
                    "is_up": interface_stats.isup,
                    "speed_mbps": interface_stats.speed or None,
                    "mtu": interface_stats.mtu,
                    "mac_address": mac_address,
                    "addresses": assigned,
                    "bytes_recv": counter.bytes_recv if counter else None,
                    "bytes_sent": counter.bytes_sent if counter else None,
                    "packets_recv": counter.packets_recv if counter else None,
                    "packets_sent": counter.packets_sent if counter else None,
                }
            )
        return result
