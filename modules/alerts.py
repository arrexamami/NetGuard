class AlertManager:
    def __init__(self):
        self._active = set()
        self._current = {}

    def evaluate(self, system, connectivity, latency, settings):
        latency_message = (
            f"Network latency is {latency:.1f} ms."
            if latency is not None
            else "Network latency is unavailable."
        )
        conditions = {
            "cpu": (
                system["cpu_percent"] >= settings["cpu_threshold"],
                "High CPU usage",
                f"CPU usage is {system['cpu_percent']:.1f}%.",
            ),
            "ram": (
                system["memory_percent"] >= settings["ram_threshold"],
                "High memory usage",
                f"Memory usage is {system['memory_percent']:.1f}%.",
            ),
            "connection": (
                not connectivity["connected"],
                "Internet connection unavailable",
                "The configured connectivity endpoint did not respond.",
            ),
            "latency": (
                latency is not None and latency >= settings["latency_threshold"],
                "High network latency",
                latency_message,
            ),
        }
        new_alerts = []
        for key, (active, title, message) in conditions.items():
            if active and key not in self._active:
                alert = {
                    "id": key,
                    "title": title,
                    "message": message,
                    "severity": "warning",
                }
                new_alerts.append(alert)
                self._current[key] = alert
            if active:
                self._active.add(key)
            else:
                self._active.discard(key)
                self._current.pop(key, None)
        return new_alerts

    def list(self):
        return list(self._current.values())
