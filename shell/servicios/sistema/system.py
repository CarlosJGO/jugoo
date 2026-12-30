"""System statistics read from Linux /proc and /sys interfaces.

Sources used (no subprocess, no background threads):

* CPU usage        -- ``/proc/stat`` aggregate line, sampled as a delta between
  two consecutive reads so the value is an interval average, never a snapshot.
* CPU temperature  -- ``hwmon`` device exposed by ``k10temp`` (AMD Zen).  On
  Ryzen 5000 desktop parts ``Tctl`` carries no offset, so it equals ``Tdie``;
  ``Tdie`` is still preferred when the kernel exports it.
* Memory           -- ``/proc/meminfo`` plus zram accounting from
  ``/sys/block/zram*/mm_stat``. Process PSS from ``smaps_rollup`` is separate
  (``read_applications_bytes``): it takes ~0.1 s, too slow for every sample.
* GPU temperatures -- ``hwmon`` device exposed by ``amdgpu``: ``edge`` is the
  package temperature used for UI state, ``junction`` (hot spot) and ``mem``
  are collected for future use only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
import socket
import time

from ... import config as shell_config

HWMON_ROOT = Path("/sys/class/hwmon")
DRM_ROOT = Path("/sys/class/drm")
PCI_DEVICES_ROOT = Path("/sys/bus/pci/devices")
PROC_STAT = Path("/proc/stat")
PROC_MEMINFO = Path("/proc/meminfo")
PROC_CPUINFO = Path("/proc/cpuinfo")
PROC_PROCESSES = Path("/proc")
ZRAM_ROOT = Path("/sys/block")
PCI_IDS_FILES = (
    Path("/usr/share/hwdata/pci.ids"),
    Path("/usr/share/misc/pci.ids"),
)

TEMPERATURE_COLD = "cold"
TEMPERATURE_NORMAL = "normal"
TEMPERATURE_WARM = "warm"
TEMPERATURE_HOT = "hot"

TemperatureRanges = tuple[tuple[float | None, str], ...]

# Ryzen 5 5500: idle 35-50, sustained load 51-75, heavy load 76-85, alert 86+.
CPU_TEMP_RANGES: TemperatureRanges = (
    (50.0, TEMPERATURE_COLD),
    (75.0, TEMPERATURE_NORMAL),
    (85.0, TEMPERATURE_WARM),
    (None, TEMPERATURE_HOT),
)

# Radeon RX 6600 edge temperature: idle 30-49, gaming 50-72, alert 73+.
GPU_TEMP_RANGES: TemperatureRanges = (
    (49.0, TEMPERATURE_COLD),
    (72.0, TEMPERATURE_NORMAL),
    (None, TEMPERATURE_HOT),
)

# The RX 6600 keeps its fans stopped below this edge temperature.
GPU_FAN_START_TEMP = 50.0

CPU_HWMON_NAMES = ("k10temp", "zenpower3", "zenpower", "coretemp")
CPU_TEMP_LABEL_PRIORITY = ("Tdie", "Tctl", "Tccd1", "Package id 0")
GPU_HWMON_NAMES = ("amdgpu",)
GPU_EDGE_LABELS = ("edge", "temp1_input")
GPU_JUNCTION_LABELS = ("junction", "hotspot")
GPU_MEMORY_LABELS = ("mem",)

PCI_DISPLAY_CLASS = "0x03"
PCI_VENDOR_NVIDIA = "0x10de"
PCI_VENDOR_AMD = "0x1002"
PCI_VENDOR_INTEL = "0x8086"

SENSOR_REDISCOVERY_INTERVAL_SEC = 30.0


def temperature_level(
    temperature_c: float | None,
    ranges: TemperatureRanges,
) -> str | None:
    """Map a temperature to one of the shared thermal state names."""
    if temperature_c is None:
        return None
    for upper_bound, level in ranges:
        if upper_bound is None or temperature_c <= upper_bound:
            return level
    return None


def _monotonic_bounds(*values: float) -> tuple[float, ...]:
    """Keep each color step at or above the previous one."""
    ordered: list[float] = []
    previous = 0.0
    for value in values:
        current = max(previous, float(value))
        ordered.append(current)
        previous = current
    return tuple(ordered)


def cpu_temperature_ranges() -> TemperatureRanges:
    cold, normal, warm = _monotonic_bounds(
        shell_config.STATS_CPU_COLD_C,
        shell_config.STATS_CPU_NORMAL_C,
        shell_config.STATS_CPU_WARM_C,
    )
    return (
        (cold, TEMPERATURE_COLD),
        (normal, TEMPERATURE_NORMAL),
        (warm, TEMPERATURE_WARM),
        (None, TEMPERATURE_HOT),
    )


def gpu_temperature_ranges() -> TemperatureRanges:
    cold, normal = _monotonic_bounds(
        shell_config.STATS_GPU_COLD_C,
        shell_config.STATS_GPU_NORMAL_C,
    )
    return (
        (cold, TEMPERATURE_COLD),
        (normal, TEMPERATURE_NORMAL),
        (None, TEMPERATURE_HOT),
    )


def gpu_fan_start_c() -> float:
    return max(0.0, float(shell_config.STATS_GPU_FAN_START_C))


@dataclass(frozen=True)
class CpuStats:
    usage_percent: float | None = None
    temperature_c: float | None = None

    @property
    def temperature_level(self) -> str | None:
        return temperature_level(self.temperature_c, cpu_temperature_ranges())


@dataclass(frozen=True)
class MemoryStats:
    total_bytes: int | None = None
    available_bytes: int | None = None
    free_bytes: int | None = None
    cache_bytes: int | None = None
    zram_data_bytes: int | None = None
    zram_compressed_bytes: int | None = None
    zram_physical_bytes: int | None = None

    @property
    def used_bytes(self) -> int | None:
        """Compatibility value: physical RAM not considered readily available."""
        if self.total_bytes is None or self.available_bytes is None:
            return None
        return max(0, self.total_bytes - self.available_bytes)

    @property
    def usage_percent(self) -> float | None:
        if not self.total_bytes or self.used_bytes is None:
            return None
        return self.used_bytes / self.total_bytes * 100.0


@dataclass(frozen=True)
class GpuStats:
    name: str | None = None
    temperature_c: float | None = None
    # Collected but intentionally unused by the UI; hot spot must not drive state.
    hotspot_temperature_c: float | None = None
    memory_temperature_c: float | None = None
    vram_used_bytes: int | None = None
    vram_total_bytes: int | None = None

    @property
    def available(self) -> bool:
        return self.temperature_c is not None

    @property
    def temperature_level(self) -> str | None:
        return temperature_level(self.temperature_c, gpu_temperature_ranges())

    @property
    def fan_spinning(self) -> bool:
        return self.temperature_c is not None and self.temperature_c >= gpu_fan_start_c()


@dataclass(frozen=True)
class ComputeResources:
    """On-demand GPU/RAM snapshot for opportunistic local inference."""

    vram_used_bytes: int | None = None
    vram_total_bytes: int | None = None
    gpu_usage_percent: float | None = None
    ram_available_bytes: int | None = None
    ram_total_bytes: int | None = None

    @property
    def vram_available_bytes(self) -> int | None:
        if self.vram_used_bytes is None or self.vram_total_bytes is None:
            return None
        return max(0, self.vram_total_bytes - self.vram_used_bytes)

    @property
    def gpu_memory_reliable(self) -> bool:
        return self.vram_available_bytes is not None


@dataclass(frozen=True)
class SystemStats:
    cpu: CpuStats = field(default_factory=CpuStats)
    memory: MemoryStats = field(default_factory=MemoryStats)
    gpu: GpuStats = field(default_factory=GpuStats)


@dataclass(frozen=True)
class MachineIdentity:
    """Static-ish machine summary for profile UI (not live usage gauges)."""

    hostname: str
    cpu_model: str | None = None
    gpu_name: str | None = None
    ram_total_bytes: int | None = None


@dataclass
class _SensorPaths:
    """Resolved hwmon files, cached so each sample is a handful of small reads."""

    cpu_temperature: Path | None = None
    gpu_edge: Path | None = None
    gpu_junction: Path | None = None
    gpu_memory: Path | None = None
    gpu_vram_used: Path | None = None
    gpu_vram_total: Path | None = None
    gpu_name: str | None = None

    @property
    def complete(self) -> bool:
        return self.cpu_temperature is not None and self.gpu_edge is not None


class SystemStatsService:
    """Single source of truth for CPU, memory, and GPU readings.

    New metrics (GPU usage, frequencies, storage, battery) can be added by
    extending the dataclasses and the private ``_read_*`` helpers without
    touching the widget.
    """

    def __init__(self) -> None:
        self._sensors = _SensorPaths()
        self._last_discovery_monotonic = 0.0
        self._cpu_sample: tuple[int, int] | None = None
        self._last_cpu_usage: float | None = None
        self._cpu_model = _read_cpu_model()

        self._discover_sensors()
        self._cpu_sample = self._read_cpu_sample()

    def read(self) -> SystemStats:
        """Return a fresh snapshot, degrading to ``None`` fields when a sensor fails."""
        self._maybe_rediscover_sensors()
        return SystemStats(
            cpu=self._read_cpu(),
            memory=self._read_memory(),
            gpu=self._read_gpu(),
        )

    @property
    def gpu_name(self) -> str | None:
        return self._sensors.gpu_name

    @property
    def cpu_model(self) -> str | None:
        return self._cpu_model

    def identity_summary(self) -> MachineIdentity:
        """Hostname + hardware labels from the same /proc and hwmon sources as the bar."""
        self._maybe_rediscover_sensors()
        if self._cpu_model is None:
            self._cpu_model = _read_cpu_model()
        total, _available = _read_meminfo_totals()
        return MachineIdentity(
            hostname=read_hostname(),
            cpu_model=self._cpu_model,
            gpu_name=self._sensors.gpu_name,
            ram_total_bytes=total,
        )

    def _maybe_rediscover_sensors(self) -> None:
        if self._sensors.complete:
            return
        now = time.monotonic()
        if now - self._last_discovery_monotonic < SENSOR_REDISCOVERY_INTERVAL_SEC:
            return
        self._discover_sensors()

    def _discover_sensors(self) -> None:
        self._last_discovery_monotonic = time.monotonic()
        sensors = _SensorPaths(gpu_name=self._sensors.gpu_name)

        for hwmon in self._hwmon_devices():
            name = _read_text(hwmon / "name")
            if name is None:
                continue
            inputs = _temperature_inputs(hwmon)
            if not inputs:
                continue

            if sensors.cpu_temperature is None and name in CPU_HWMON_NAMES:
                sensors.cpu_temperature = _pick_input(
                    inputs, CPU_TEMP_LABEL_PRIORITY
                )
            elif sensors.gpu_edge is None and name in GPU_HWMON_NAMES:
                sensors.gpu_edge = _pick_input(inputs, GPU_EDGE_LABELS)
                sensors.gpu_junction = _pick_input(inputs, GPU_JUNCTION_LABELS)
                sensors.gpu_memory = _pick_input(inputs, GPU_MEMORY_LABELS)
                (
                    sensors.gpu_vram_used,
                    sensors.gpu_vram_total,
                ) = _find_amdgpu_vram_paths()
                if sensors.gpu_edge is not None and sensors.gpu_name is None:
                    sensors.gpu_name = _resolve_pci_device_name(hwmon / "device")

        self._sensors = sensors

    @staticmethod
    def _hwmon_devices() -> tuple[Path, ...]:
        try:
            return tuple(sorted(HWMON_ROOT.iterdir()))
        except OSError:
            return ()

    def _read_cpu(self) -> CpuStats:
        sample = self._read_cpu_sample()
        if sample is not None and self._cpu_sample is not None:
            total_delta = sample[0] - self._cpu_sample[0]
            idle_delta = sample[1] - self._cpu_sample[1]
            if total_delta > 0:
                busy_ratio = (total_delta - idle_delta) / total_delta
                self._last_cpu_usage = max(0.0, min(100.0, busy_ratio * 100.0))
        if sample is not None:
            self._cpu_sample = sample

        return CpuStats(
            usage_percent=self._last_cpu_usage,
            temperature_c=_read_temperature(self._sensors.cpu_temperature),
        )

    @staticmethod
    def _read_cpu_sample() -> tuple[int, int] | None:
        """Return ``(total_jiffies, idle_jiffies)`` for the aggregate CPU line."""
        content = _read_text(PROC_STAT)
        if content is None:
            return None
        fields = content.split("\n", 1)[0].split()
        if len(fields) < 6 or fields[0] != "cpu":
            return None
        try:
            values = [int(value) for value in fields[1:]]
        except ValueError:
            return None
        return sum(values), values[3] + values[4]

    def _read_memory(self) -> MemoryStats:
        content = _read_text(PROC_MEMINFO)
        if content is None:
            return MemoryStats()

        wanted = {
            "MemTotal:",
            "MemAvailable:",
            "MemFree:",
            "Cached:",
            "Buffers:",
            "SReclaimable:",
        }
        values: dict[str, int] = {}
        for line in content.splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[0] in wanted:
                try:
                    values[fields[0]] = int(fields[1]) * 1024
                except ValueError:
                    continue
                if len(values) == len(wanted):
                    break

        zram_data, zram_compressed, zram_physical = _read_zram_stats()
        return MemoryStats(
            total_bytes=values.get("MemTotal:"),
            available_bytes=values.get("MemAvailable:"),
            free_bytes=values.get("MemFree:"),
            # Cached, buffers, and reclaimable slab are recoverable by Linux.
            cache_bytes=sum(values.get(key, 0) for key in (
                "Cached:", "Buffers:", "SReclaimable:"
            )),
            zram_data_bytes=zram_data,
            zram_compressed_bytes=zram_compressed,
            zram_physical_bytes=zram_physical,
        )

    def _read_gpu(self) -> GpuStats:
        return GpuStats(
            name=self._sensors.gpu_name,
            temperature_c=_read_temperature(self._sensors.gpu_edge),
            hotspot_temperature_c=_read_temperature(self._sensors.gpu_junction),
            memory_temperature_c=_read_temperature(self._sensors.gpu_memory),
            vram_used_bytes=_read_integer(self._sensors.gpu_vram_used),
            vram_total_bytes=_read_integer(self._sensors.gpu_vram_total),
        )


def read_hostname() -> str:
    """Current machine hostname (updates after hostnamectl / reboot)."""
    try:
        return socket.gethostname().strip()
    except OSError:
        return ""


def format_capacity_bytes(value: int | None) -> str | None:
    """Human-readable capacity for profile summaries (e.g. ``16 GB``)."""
    if value is None or value <= 0:
        return None
    gib = value / (1024**3)
    if abs(gib - round(gib)) < 0.12:
        return f"{int(round(gib))} GB"
    if gib >= 1:
        return f"{gib:.1f} GB"
    mib = value / (1024**2)
    return f"{mib:.0f} MB"


def _read_cpu_model() -> str | None:
    """CPU product name from ``/proc/cpuinfo`` (same family of sources as bar stats)."""
    content = _read_text(PROC_CPUINFO)
    if content is None:
        return None
    for line in content.splitlines():
        lower = line.lower()
        if lower.startswith("model name") or lower.startswith("hardware"):
            _key, sep, value = line.partition(":")
            if sep:
                cleaned = value.strip()
                return cleaned or None
    return None


def _read_text(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return path.read_text().strip()
    except (OSError, UnicodeDecodeError):
        return None


def _read_temperature(path: Path | None) -> float | None:
    """hwmon reports millidegrees Celsius; implausible values are discarded."""
    raw = _read_text(path)
    if not raw:
        return None
    try:
        celsius = int(raw) / 1000.0
    except ValueError:
        return None
    if not -50.0 < celsius < 150.0:
        return None
    return celsius


def _read_integer(path: Path | None) -> int | None:
    raw = _read_text(path)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def read_applications_bytes() -> int | None:
    """Sum process PSS so shared pages are charged proportionally once.

    Slow (~0.1 s: the kernel walks every process' mappings); call it off the
    main thread.
    """
    total = 0
    found = False
    try:
        process_dirs = tuple(PROC_PROCESSES.iterdir())
    except OSError:
        return None
    for process_dir in process_dirs:
        if not process_dir.name.isdigit():
            continue
        raw = _read_text(process_dir / "smaps_rollup")
        if raw is None:
            continue
        for line in raw.splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[0] == "Pss:":
                try:
                    total += int(fields[1]) * 1024
                    found = True
                except ValueError:
                    pass
                break
    return total if found else None


def _read_zram_stats() -> tuple[int | None, int | None, int | None]:
    """Return logical data, compressed data, and physical zram bytes."""
    data = compressed = physical = 0
    found = False
    try:
        devices = tuple(sorted(ZRAM_ROOT.glob("zram*/mm_stat")))
    except OSError:
        return None, None, None
    for path in devices:
        raw = _read_text(path)
        if not raw:
            continue
        fields = raw.split()
        if len(fields) < 3:
            continue
        try:
            data += int(fields[0])
            compressed += int(fields[1])
            physical += int(fields[2])
            found = True
        except ValueError:
            continue
    return (data, compressed, physical) if found else (None, None, None)


def read_compute_resources() -> ComputeResources:
    """Read VRAM, GPU busy, and available RAM without process PSS scans.

    Intended for rare, on-demand decisions (for example before launching Llama).
    Missing sensors yield ``None`` fields; callers should treat that as unsafe.
    """
    ram_total, ram_available = _read_meminfo_totals()
    device = _find_amdgpu_device()
    vram_used = vram_total = gpu_usage = None
    if device is not None:
        vram_used = _read_integer(device / "mem_info_vram_used")
        vram_total = _read_integer(device / "mem_info_vram_total")
        busy = _read_integer(device / "gpu_busy_percent")
        if busy is not None:
            gpu_usage = max(0.0, min(100.0, float(busy)))
    return ComputeResources(
        vram_used_bytes=vram_used,
        vram_total_bytes=vram_total,
        gpu_usage_percent=gpu_usage,
        ram_available_bytes=ram_available,
        ram_total_bytes=ram_total,
    )


def _read_meminfo_totals() -> tuple[int | None, int | None]:
    content = _read_text(PROC_MEMINFO)
    if content is None:
        return None, None
    total = available = None
    for line in content.splitlines():
        fields = line.split()
        if len(fields) < 2:
            continue
        try:
            value = int(fields[1]) * 1024
        except ValueError:
            continue
        if fields[0] == "MemTotal:":
            total = value
        elif fields[0] == "MemAvailable:":
            available = value
        if total is not None and available is not None:
            break
    return total, available


@cache
def has_dedicated_gpu() -> bool:
    """Whether a graphics card is installed; looked up once per run."""
    try:
        devices = sorted(PCI_DEVICES_ROOT.iterdir())
    except OSError:
        return False
    return any(
        (_read_text(device / "class") or "").startswith(PCI_DISPLAY_CLASS)
        and _is_dedicated_gpu(device)
        for device in devices
    )


def _is_dedicated_gpu(device: Path) -> bool:
    vendor = _read_text(device / "vendor")
    if vendor == PCI_VENDOR_NVIDIA:
        return True
    if vendor == PCI_VENDOR_INTEL:
        # Integrated graphics sit on the root bus; Arc cards hang from a bridge.
        return not device.name.startswith("0000:00:")
    if vendor == PCI_VENDOR_AMD:
        # amdgpu exposes the northbridge voltage (in1, "vddnb") only on APUs.
        return not any(device.glob("hwmon/hwmon*/in1_input"))
    return False  # virtual machines and server consoles


def _find_amdgpu_device() -> Path | None:
    """Return the amdgpu DRM device directory that exposes VRAM counters."""
    try:
        cards = sorted(DRM_ROOT.glob("card[0-9]*"))
    except OSError:
        return None

    for card in cards:
        device = card / "device"
        try:
            driver_name = (device / "driver").resolve().name
        except OSError:
            continue
        if driver_name != "amdgpu":
            continue
        used = device / "mem_info_vram_used"
        total = device / "mem_info_vram_total"
        if used.exists() or total.exists():
            return device
    return None


def _find_amdgpu_vram_paths() -> tuple[Path | None, Path | None]:
    """Find VRAM usage files exposed by the amdgpu DRM device."""
    device = _find_amdgpu_device()
    if device is None:
        return None, None
    used = device / "mem_info_vram_used"
    total = device / "mem_info_vram_total"
    return (
        used if used.exists() else None,
        total if total.exists() else None,
    )


def _temperature_inputs(hwmon: Path) -> dict[str, Path]:
    """Map each ``tempN_label`` (or file name when unlabeled) to its input path."""
    inputs: dict[str, Path] = {}
    try:
        candidates = sorted(hwmon.glob("temp*_input"))
    except OSError:
        return inputs
    for input_path in candidates:
        label_path = input_path.with_name(input_path.name.replace("_input", "_label"))
        label = _read_text(label_path) or input_path.name
        inputs.setdefault(label, input_path)
        inputs.setdefault(input_path.name, input_path)
    return inputs


def _pick_input(inputs: dict[str, Path], priority: tuple[str, ...]) -> Path | None:
    for label in priority:
        path = inputs.get(label)
        if path is not None:
            return path
    return None


def _resolve_pci_device_name(device_dir: Path) -> str | None:
    """Resolve a marketing name from the PCI ids database, if it is installed."""
    vendor = _normalize_pci_id(_read_text(device_dir / "vendor"))
    device = _normalize_pci_id(_read_text(device_dir / "device"))
    if vendor is None or device is None:
        return None

    for pci_ids in PCI_IDS_FILES:
        name = _lookup_pci_name(pci_ids, vendor, device)
        if name is not None:
            return name
    return None


def _normalize_pci_id(raw: str | None) -> str | None:
    if not raw:
        return None
    return raw.lower().removeprefix("0x").rjust(4, "0")


def _lookup_pci_name(pci_ids: Path, vendor: str, device: str) -> str | None:
    try:
        with pci_ids.open(encoding="utf-8", errors="replace") as handle:
            in_vendor_block = False
            for line in handle:
                if line.startswith("#") or not line.strip():
                    continue
                if not line.startswith("\t"):
                    if in_vendor_block:
                        return None
                    in_vendor_block = line.lower().startswith(vendor)
                    continue
                if not in_vendor_block or line.startswith("\t\t"):
                    continue
                entry = line.strip()
                if entry.lower().startswith(device):
                    return _shorten_pci_name(entry[len(device):].strip())
    except OSError:
        return None
    return None


def _shorten_pci_name(name: str) -> str | None:
    """Prefer the bracketed marketing name, e.g. Navi 23 [Radeon RX 6600]."""
    if not name:
        return None
    start = name.find("[")
    end = name.rfind("]")
    if 0 <= start < end:
        return name[start + 1 : end]
    return name
