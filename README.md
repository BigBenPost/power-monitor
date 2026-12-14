<div align="center">

# 电量 · Powerlog

A quiet Windows desktop power diary. Powerlog reads AIDA64 shared memory without modifying it and estimates daily energy use and cost locally, with a 24-hour radial sundial and sage-moss charts.

![Version](https://img.shields.io/badge/Version-1.1.0-3D5A47?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-3D5A47?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12%2B-1E2922?style=flat-square)
![UI](https://img.shields.io/badge/UI-PySide6%20(Sundial)-5F6B63?style=flat-square)
![Storage](https://img.shields.io/badge/Storage-Local%20SQLite-3D5A47?style=flat-square)
![License](https://img.shields.io/badge/License-GPL--3.0-C9995A?style=flat-square)

![Powerlog overview](media/preview-overview.png)

</div>

<details>
<summary>History and settings screenshots</summary>

| History | Settings |
| --- | --- |
| ![History](media/preview-history.png) | ![Settings](media/preview-settings.png) |

</details>

## Features

- Reads AIDA64_SensorValues shared memory every 60 seconds; no system configuration changes, network access or uploads.
- Select power sensors such as CPU Package and GPU Power, add a fixed wattage and set your electricity tariff.
- View an interpolated daily power curve with hover readings, 7/30-day energy bars, sensor shares and historical days. The curve matches the integration model.
- Integrates power with the trapezoidal rule and breaks the chain on gaps, suspend, sensor changes or clock rollback, without inventing missing energy.
- Closing the window normally leaves recording active in the tray. Export the last 30 days as UTF-8 BOM CSV for Excel.

## Get started

### Configure AIDA64

Use an AIDA64 edition supporting external-program shared memory (x64 recommended on Windows 10/11). Open **文件 → 设置 → 硬件监控 → 外部程序**, enable **启用共享内存**, and select the exported power sensors, such as CPU Package and GPU Power.

### Run Powerlog

Open a downloaded or locally built `dist\Powerlog\Powerlog.exe`, retaining its adjacent `_internal` directory. Alternatively install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run from source:

```powershell
winget install --id astral-sh.uv -e
cd power-monitor
uv run --locked powerlog
```

Subsequent starts may use run-windows.bat.

### Choose sensors

Open **设置**, click **刷新传感器**, select nonoverlapping sensors, set the tariff (currency/kWh) and save. The first valid sample displays power; accumulation begins with the next sample. Avoid double-counting: CPU Package already includes cores, and a whole-system/PSU sensor should not be summed with its components.

## Demo mode

Preview the interface without AIDA64:

```powershell
uv run --locked powerlog --demo
```

By default, demo mode creates seven synthetic days in a temporary directory and removes them on exit. It neither reads AIDA64 nor changes real data. To retain a separate demo.sqlite3, specify a directory; reopening preserves settings and continues simulated time after its latest record:

```powershell
uv run --locked powerlog --demo --data-dir .\preview
```

## Estimation model

Between consecutive valid samples:

```text
energy (kWh) = (previous watts + current watts) / 2 × elapsed seconds / 3,600,000
```

A gap over 90 seconds, Windows suspend/resume, read failure, missing selected sensor, changed sensor selection or changed fixed wattage breaks the chain. Missing periods are neither zero-filled nor extrapolated from the last sample.

Intervals crossing local midnight are split by time and linearly interpolated power. History is regrouped using the current system timezone. Sample time is captured after the shared-memory read completes; results queued over 90 seconds are discarded. A wall-clock versus monotonic interval discrepancy over two seconds breaks the chain. Samples earlier than the latest retained record are rejected after clock rollback.

Tariff changes recalculate displayed/exported costs without changing recorded energy. Selected CPU/GPU readings estimate those components and generally understate whole-system wall-socket consumption.

## Data, backup and privacy

Windows data defaults to `%LOCALAPPDATA%\Powerlog\powerlog.sqlite3`; open its directory through **设置 → 打开文件夹**. `--data-dir PATH` selects another location. A .lock file enforces one instance per data directory.

Before copying the database for backup, choose tray **退出并停止记录**. History CSV exports the last 30 daily summaries with date, energy, estimated cost, recorded duration, peak power and current tariff, encoded as UTF-8 BOM.

## Build and development

See [AGENTS](AGENTS.md) for development boundaries. Build on Windows:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build-windows.ps1
```

The script synchronizes locked dependencies, runs lint/tests and builds dist\Powerlog\Powerlog.exe with PyInstaller.

```sh
uv sync --locked --all-groups
uv run --locked ruff check src tests scripts
uv run --locked ruff format --check src tests scripts
uv run --locked pytest -q
```

The one-year benchmark uses a temporary synthetic database with one sample per minute:

```sh
QT_QPA_PLATFORM=offscreen uv run --locked python scripts/benchmark_refresh.py --days 365
```

Headless Linux can render the demo for offline review:

```sh
QT_QPA_PLATFORM=offscreen uv run --locked powerlog --demo --screenshot preview.png
```

Offscreen results do not establish real Windows acquisition or suspend/resume acceptance. CI separately checks Windows bundle version metadata and demo startup/rendering.

## License

GNU General Public License v3.0 (GPL-3.0); see [LICENSE](LICENSE).

The synthetic one-year benchmark supports `--repeat 3`, using a fresh temporary database for each run and reporting timing medians. Its observed query budgets are at most 1 statement for unchanged visible/hidden refreshes and 5 after a new sample. Timings are compared on the same host/runtime, not enforced as hardware-independent limits. Run with `QT_QPA_PLATFORM=offscreen uv run --locked python scripts/benchmark_refresh.py --days 365 --repeat 3` on Linux.
