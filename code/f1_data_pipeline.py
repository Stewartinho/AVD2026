"""
f1_data_pipeline.py
====================
F1 2025 Season Data Pipeline
- Reduces large pickle files (car_data, position_data) to manageable CSVs
- Exports all session data types for a chosen GP
- Provides EDA visualizations

Usage:
    python f1_data_pipeline.py --gp "Australian Grand Prix" --session Race
    python f1_data_pipeline.py --gp "Chinese Grand Prix" --session all
    python f1_data_pipeline.py --list-gps
"""

import os
import sys
import pickle
import argparse
import warnings
from pathlib import Path
from datetime import timedelta

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from matplotlib.colors import to_rgba
import seaborn as sns
from pathlib import Path

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent  # directory of this script

path = BASE_DIR / "data" / "f1_cache" / "2025"

CACHE_ROOT = BASE_DIR / "data" / "f1_cache" / "2025"
OUTPUT_ROOT = BASE_DIR / "data" / "f1_processed"

# Reduction: keep 1 row every N rows for high-frequency telemetry data
# car_data & position_data are ~4Hz; sampling every 5 rows → ~0.8Hz (every ~1.25s)
TELEMETRY_SAMPLE_RATE = 5

# DRS mapping: 0/8=closed, 10/12/14=open (depends on circuit)
DRS_OPEN_VALUES = {10, 12, 14}

# Compound colour palette for plots
COMPOUND_COLORS = {
    "SOFT": "#E8002D",
    "MEDIUM": "#FFF200",
    "HARD": "#EBEBEB",
    "INTERMEDIATE": "#39B54A",
    "WET": "#0067FF",
    "UNKNOWN": "#999999",
}

# Session order (used for session folder lookup)
SESSION_TYPES = ["Practice_1", "Practice_2", "Practice_3", "Sprint_Shootout",
                 "Sprint", "Qualifying", "Race"]

# ─────────────────────────────────────────────────────────────────────────────
# UTILITY: DISCOVER GPS
# ─────────────────────────────────────────────────────────────────────────────

def list_available_gps() -> dict:
    """Return dict: {GP display name → GP folder path}"""
    gps = {}
    for d in sorted(CACHE_ROOT.iterdir()):
        if d.is_dir():
            # e.g. "2025-03-16_Australian_Grand_Prix"
            parts = d.name.split("_", 1)
            if len(parts) == 2:
                name = parts[1].replace("_", " ")
                gps[name] = d
    return gps


def find_gp_folder(gp_name: str) -> Path:
    """Fuzzy match GP name → folder path."""
    gps = list_available_gps()
    query = gp_name.strip().lower()
    for name, path in gps.items():
        if query in name.lower():
            return path
    raise ValueError(
        f"GP '{gp_name}' not found. Available GPs:\n" +
        "\n".join(f"  - {n}" for n in gps.keys())
    )


def list_sessions(gp_folder: Path) -> dict:
    """Return dict: {session_label → session_folder_path}"""
    sessions = {}
    for d in sorted(gp_folder.iterdir()):
        if d.is_dir():
            # e.g. "2025-03-14_Practice_1" → "Practice 1"
            parts = d.name.split("_", 1)
            label = parts[1].replace("_", " ") if len(parts) == 2 else d.name
            sessions[label] = d
    return sessions


# ─────────────────────────────────────────────────────────────────────────────
# LOADERS: read each pickle type
# ─────────────────────────────────────────────────────────────────────────────

def load_pickle(path: Path):
    with open(path, "rb") as f:
        obj = pickle.load(f)
    return obj["data"]


def load_car_data(session_folder: Path, sample_rate: int = TELEMETRY_SAMPLE_RATE) -> pd.DataFrame:
    """
    car_data: dict[driver_num → DataFrame(Time, Date, RPM, Speed, nGear, Throttle, Brake, DRS, Source)]
    Reduction: downsample every `sample_rate` rows per driver.
    """
    path = session_folder / "car_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    frames = []
    for driver_num, df in data.items():
        df = df.copy()
        df = df.iloc[::sample_rate].reset_index(drop=True)
        df.insert(0, "Driver", driver_num)
        # Convert timedelta to seconds
        if "Time" in df.columns:
            df["TimeSeconds"] = df["Time"].dt.total_seconds()
        if "Date" in df.columns:
            df["Date"] = df["Date"].astype(str)
        df.drop(columns=["Time", "Source"], errors="ignore", inplace=True)
        # Decode DRS
        df["DRS_Open"] = df["DRS"].isin(DRS_OPEN_VALUES)
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def load_position_data(session_folder: Path, sample_rate: int = TELEMETRY_SAMPLE_RATE) -> pd.DataFrame:
    """
    position_data: dict[driver_num → DataFrame(Time, Date, Status, X, Y, Z, Source)]
    Reduction: downsample every `sample_rate` rows per driver.
    """
    path = session_folder / "position_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    frames = []
    for driver_num, df in data.items():
        df = df.copy()
        df = df.iloc[::sample_rate].reset_index(drop=True)
        df.insert(0, "Driver", driver_num)
        if "Time" in df.columns:
            df["TimeSeconds"] = df["Time"].dt.total_seconds()
        if "Date" in df.columns:
            df["Date"] = df["Date"].astype(str)
        df.drop(columns=["Time", "Source"], errors="ignore", inplace=True)
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def load_extended_timing(session_folder: Path) -> dict:
    """
    _extended_timing_data: tuple(lap_df, positions_df, list)
    Returns dict with 'laps' and 'live_positions' DataFrames.
    """
    path = session_folder / "_extended_timing_data.ff1pkl"
    if not path.exists():
        return {}
    data = load_pickle(path)
    result = {}
    if isinstance(data, tuple) and len(data) >= 2:
        lap_df = data[0].copy()
        pos_df = data[1].copy()
        # Convert timedeltas to seconds
        for col in lap_df.select_dtypes(include=["timedelta64[ns]"]).columns:
            lap_df[col + "_s"] = lap_df[col].dt.total_seconds()
            lap_df.drop(columns=[col], inplace=True)
        for col in pos_df.select_dtypes(include=["timedelta64[ns]"]).columns:
            pos_df[col + "_s"] = pos_df[col].dt.total_seconds()
            pos_df.drop(columns=[col], inplace=True)
        result["extended_laps"] = lap_df
        result["live_positions"] = pos_df
    return result


def load_timing_app_data(session_folder: Path) -> pd.DataFrame:
    """
    timing_app_data: DataFrame with lap/tyre information.
    """
    path = session_folder / "timing_app_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = data.copy()
    for col in df.select_dtypes(include=["timedelta64[ns]"]).columns:
        df[col + "_s"] = df[col].dt.total_seconds()
        df.drop(columns=[col], inplace=True)
    return df


def load_driver_info(session_folder: Path) -> pd.DataFrame:
    """
    driver_info: dict[driver_num → {RacingNumber, BroadcastName, FullName, Tla, ...}]
    Returns a flat DataFrame.
    """
    path = session_folder / "driver_info.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    rows = []
    for num, info in data.items():
        row = {"DriverNum": num}
        row.update(info)
        rows.append(row)
    return pd.DataFrame(rows)


def load_weather_data(session_folder: Path) -> pd.DataFrame:
    """
    weather_data: dict of lists → DataFrame.
    """
    path = session_folder / "weather_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = pd.DataFrame(data)
    if "Time" in df.columns:
        df["TimeSeconds"] = df["Time"].dt.total_seconds()
        df.drop(columns=["Time"], inplace=True)
    return df


def load_race_control(session_folder: Path) -> pd.DataFrame:
    """
    race_control_messages: dict of lists → DataFrame.
    Columns: Time, Category, Message, Status, Flag, Scope, Sector, RacingNumber, Lap
    """
    path = session_folder / "race_control_messages.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = pd.DataFrame(data)
    if "Time" in df.columns:
        df["Time"] = df["Time"].astype(str)
    return df


def load_session_info(session_folder: Path) -> dict:
    """session_info: nested dict → flattened dict."""
    path = session_folder / "session_info.ff1pkl"
    if not path.exists():
        return {}
    data = load_pickle(path)
    flat = {}
    for k, v in data.items():
        if isinstance(v, dict):
            for k2, v2 in v.items():
                if not isinstance(v2, dict):
                    flat[f"{k}_{k2}"] = v2
        else:
            flat[k] = v
    return flat


def load_session_status(session_folder: Path) -> pd.DataFrame:
    """session_status_data: dict of lists → DataFrame."""
    path = session_folder / "session_status_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = pd.DataFrame(data)
    if "Time" in df.columns:
        df["TimeSeconds"] = df["Time"].dt.total_seconds()
        df.drop(columns=["Time"], inplace=True)
    return df


def load_track_status(session_folder: Path) -> pd.DataFrame:
    """track_status_data: dict of lists → DataFrame with Status, Message."""
    path = session_folder / "track_status_data.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = pd.DataFrame(data)
    if "Time" in df.columns:
        df["TimeSeconds"] = df["Time"].dt.total_seconds()
        df.drop(columns=["Time"], inplace=True)
    return df


def load_lap_count(session_folder: Path) -> pd.DataFrame:
    """lap_count: dict of lists → DataFrame."""
    path = session_folder / "lap_count.ff1pkl"
    if not path.exists():
        return pd.DataFrame()
    data = load_pickle(path)
    df = pd.DataFrame(data)
    if "Time" in df.columns:
        df["TimeSeconds"] = df["Time"].dt.total_seconds()
        df.drop(columns=["Time"], inplace=True)
    return df


# ─────────────────────────────────────────────────────────────────────────────
# MAIN EXPORT FUNCTION
# ─────────────────────────────────────────────────────────────────────────────

def export_session(session_folder: Path, out_dir: Path, sample_rate: int = TELEMETRY_SAMPLE_RATE):
    """
    Load all pickles from a session folder, reduce large files, and export to CSVs.
    Returns a dict with all loaded DataFrames.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    session_data = {}

    print(f"  📁 Exporting: {session_folder.name}")

    # --- Large telemetry (sampled) ---
    print(f"    ⏳ car_data (sampling 1/{sample_rate})...", end=" ")
    df = load_car_data(session_folder, sample_rate)
    if not df.empty:
        df.to_csv(out_dir / "car_data.csv", index=False)
        print(f"✓ {len(df):,} rows → car_data.csv")
        session_data["car_data"] = df
    else:
        print("skipped (not found)")

    print(f"    ⏳ position_data (sampling 1/{sample_rate})...", end=" ")
    df = load_position_data(session_folder, sample_rate)
    if not df.empty:
        df.to_csv(out_dir / "position_data.csv", index=False)
        print(f"✓ {len(df):,} rows → position_data.csv")
        session_data["position_data"] = df
    else:
        print("skipped (not found)")

    # --- Timing ---
    print(f"    ⏳ extended_timing_data...", end=" ")
    ext = load_extended_timing(session_folder)
    if ext:
        for key, df in ext.items():
            df.to_csv(out_dir / f"{key}.csv", index=False)
        print(f"✓ laps({len(ext.get('extended_laps', pd.DataFrame())):,}) + live_pos({len(ext.get('live_positions', pd.DataFrame())):,})")
        session_data.update(ext)
    else:
        print("skipped")

    print(f"    ⏳ timing_app_data...", end=" ")
    df = load_timing_app_data(session_folder)
    if not df.empty:
        df.to_csv(out_dir / "timing_app_data.csv", index=False)
        print(f"✓ {len(df):,} rows")
        session_data["timing_app_data"] = df
    else:
        print("skipped")

    # --- Small metadata ---
    for loader, key, fname in [
        (load_driver_info, "driver_info", "driver_info.csv"),
        (load_weather_data, "weather_data", "weather_data.csv"),
        (load_race_control, "race_control", "race_control_messages.csv"),
        (load_session_status, "session_status", "session_status_data.csv"),
        (load_track_status, "track_status", "track_status_data.csv"),
        (load_lap_count, "lap_count", "lap_count.csv"),
    ]:
        df = loader(session_folder)
        if not df.empty:
            df.to_csv(out_dir / fname, index=False)
            session_data[key] = df

    # Session info as a single-row CSV
    info = load_session_info(session_folder)
    if info:
        pd.DataFrame([info]).to_csv(out_dir / "session_info.csv", index=False)
        session_data["session_info"] = info

    print(f"    ✅ Done → {out_dir}")
    return session_data


def export_gp(gp_name: str, session_filter: str = "all", sample_rate: int = TELEMETRY_SAMPLE_RATE):
    """
    Export all (or selected) sessions for a given GP.

    Args:
        gp_name: e.g. "Australian Grand Prix" (partial match supported)
        session_filter: "all", "Race", "Qualifying", "Practice 1", etc.
        sample_rate: 1 = no reduction, 5 = keep every 5th telemetry sample
    """
    gp_folder = find_gp_folder(gp_name)
    sessions = list_sessions(gp_folder)

    print(f"\n🏎️  GP: {gp_folder.name}")
    print(f"   Sessions available: {list(sessions.keys())}")

    selected = {}
    if session_filter.lower() == "all":
        selected = sessions
    else:
        for label, path in sessions.items():
            if session_filter.lower() in label.lower():
                selected[label] = path

    if not selected:
        raise ValueError(
            f"Session '{session_filter}' not found for this GP. "
            f"Available: {list(sessions.keys())}"
        )

    all_data = {}
    for label, sess_folder in selected.items():
        out_dir = OUTPUT_ROOT / gp_folder.name / label.replace(" ", "_")
        data = export_session(sess_folder, out_dir, sample_rate)
        all_data[label] = data

    return all_data, gp_folder.name


# ─────────────────────────────────────────────────────────────────────────────
# EDA VISUALIZATIONS
# ─────────────────────────────────────────────────────────────────────────────

plt.style.use("dark_background")

PALETTE = {
    "bg":       "#0f1117",
    "surface":  "#1a1d27",
    "accent1":  "#e8002d",
    "accent2":  "#ff9500",
    "accent3":  "#00d4ff",
    "text":     "#f0f0f0",
    "muted":    "#888899",
    "grid":     "#2a2d3a",
}

def _style_ax(ax):
    ax.set_facecolor(PALETTE["surface"])
    ax.tick_params(colors=PALETTE["text"], labelsize=9)
    ax.xaxis.label.set_color(PALETTE["text"])
    ax.yaxis.label.set_color(PALETTE["text"])
    ax.title.set_color(PALETTE["text"])
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
    ax.grid(True, color=PALETTE["grid"], linewidth=0.5, alpha=0.7)


def _fig(rows, cols, title, figsize=None):
    if figsize is None:
        figsize = (cols * 6.5, rows * 4.5)
    fig, axes = plt.subplots(rows, cols, figsize=figsize)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.suptitle(title, color=PALETTE["text"], fontsize=16, fontweight="bold", y=1.01)
    return fig, axes


# ── 1. Weather Overview ──────────────────────────────────────────────────────

def plot_weather(weather_df: pd.DataFrame, title: str, save_path: Path):
    if weather_df.empty:
        print("    ⚠ No weather data")
        return

    fig, axes = _fig(2, 3, f"Weather – {title}", figsize=(18, 9))
    axes = axes.flatten()

    cols_labels = [
        ("AirTemp", "Air Temp (°C)", PALETTE["accent2"]),
        ("TrackTemp", "Track Temp (°C)", PALETTE["accent1"]),
        ("Humidity", "Humidity (%)", PALETTE["accent3"]),
        ("Pressure", "Pressure (mbar)", "#a78bfa"),
        ("WindSpeed", "Wind Speed (km/h)", "#34d399"),
        ("Rainfall", "Rainfall", "#60a5fa"),
    ]
    x = weather_df.get("TimeSeconds", range(len(weather_df)))

    for ax, (col, label, color) in zip(axes, cols_labels):
        if col in weather_df.columns:
            ax.plot(x, weather_df[col], color=color, linewidth=1.8)
            ax.fill_between(x, weather_df[col], alpha=0.15, color=color)
            ax.set_xlabel("Session Time (s)")
            ax.set_ylabel(label)
            ax.set_title(label)
        else:
            ax.set_visible(False)
        _style_ax(ax)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Weather plot → {save_path.name}")


# ── 2. Speed Trace per Driver ────────────────────────────────────────────────

def plot_speed_traces(car_df: pd.DataFrame, title: str, save_path: Path, top_n: int = 5):
    if car_df.empty:
        print("    ⚠ No car_data")
        return

    drivers = car_df["Driver"].unique()[:top_n]
    cmap = plt.cm.get_cmap("tab10", len(drivers))

    fig, ax = plt.subplots(figsize=(16, 5))
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["surface"])

    for i, drv in enumerate(drivers):
        sub = car_df[car_df["Driver"] == drv]
        ax.plot(sub["TimeSeconds"], sub["Speed"], linewidth=0.8,
                color=cmap(i), label=f"#{drv}", alpha=0.85)

    ax.set_xlabel("Session Time (s)", color=PALETTE["text"])
    ax.set_ylabel("Speed (km/h)", color=PALETTE["text"])
    ax.set_title(f"Speed Traces – {title}", color=PALETTE["text"], fontsize=13, fontweight="bold")
    ax.legend(fontsize=8, framealpha=0.3)
    _style_ax(ax)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Speed traces → {save_path.name}")


# ── 3. Throttle / Brake / Gear Distribution ─────────────────────────────────

def plot_telemetry_distributions(car_df: pd.DataFrame, title: str, save_path: Path):
    if car_df.empty:
        print("    ⚠ No car_data")
        return

    fig, axes = _fig(1, 3, f"Telemetry Distributions – {title}", figsize=(18, 5))

    # Throttle distribution
    axes[0].hist(car_df["Throttle"].dropna(), bins=30, color=PALETTE["accent2"],
                 edgecolor="none", alpha=0.85)
    axes[0].set_title("Throttle (%)")
    axes[0].set_xlabel("Throttle")

    # Speed distribution
    axes[1].hist(car_df["Speed"].dropna(), bins=40, color=PALETTE["accent3"],
                 edgecolor="none", alpha=0.85)
    axes[1].set_title("Speed (km/h)")
    axes[1].set_xlabel("Speed")

    # Gear distribution
    gear_counts = car_df["nGear"].value_counts().sort_index()
    axes[2].bar(gear_counts.index.astype(str), gear_counts.values,
                color=PALETTE["accent1"], edgecolor="none", alpha=0.85)
    axes[2].set_title("Gear Usage")
    axes[2].set_xlabel("Gear")

    for ax in axes:
        _style_ax(ax)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Telemetry distributions → {save_path.name}")


# ── 4. Tyre Strategy (Stints) ────────────────────────────────────────────────

def plot_tyre_strategy(timing_df: pd.DataFrame, driver_info: pd.DataFrame,
                       title: str, save_path: Path):
    if timing_df.empty:
        print("    ⚠ No timing_app_data")
        return

    df = timing_df.dropna(subset=["LapNumber", "Driver", "Compound"]).copy()
    df["LapNumber"] = df["LapNumber"].astype(int)

    # Build driver label map
    label_map = {}
    if not driver_info.empty and "DriverNum" in driver_info.columns and "Tla" in driver_info.columns:
        label_map = dict(zip(driver_info["DriverNum"].astype(str),
                             driver_info["Tla"].astype(str)))

    drivers = sorted(df["Driver"].astype(str).unique())
    fig, ax = plt.subplots(figsize=(16, max(6, len(drivers) * 0.5 + 2)))
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["surface"])

    for y_idx, drv in enumerate(drivers):
        sub = df[df["Driver"].astype(str) == drv].sort_values("LapNumber")
        for _, row in sub.iterrows():
            color = COMPOUND_COLORS.get(str(row["Compound"]).upper(), COMPOUND_COLORS["UNKNOWN"])
            ax.barh(y_idx, 1, left=row["LapNumber"] - 1, height=0.7,
                    color=color, edgecolor="none", alpha=0.9)

    ax.set_yticks(range(len(drivers)))
    ax.set_yticklabels([label_map.get(d, d) for d in drivers], fontsize=8)
    ax.set_xlabel("Lap Number", color=PALETTE["text"])
    ax.set_title(f"Tyre Strategy – {title}", color=PALETTE["text"], fontsize=13, fontweight="bold")

    legend_handles = [mpatches.Patch(color=c, label=k) for k, c in COMPOUND_COLORS.items() if k != "UNKNOWN"]
    ax.legend(handles=legend_handles, loc="lower right", fontsize=8, framealpha=0.3)
    _style_ax(ax)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Tyre strategy → {save_path.name}")


# ── 5. Track Map (X/Y position) ─────────────────────────────────────────────

def plot_track_map(pos_df: pd.DataFrame, car_df: pd.DataFrame,
                   title: str, save_path: Path):
    if pos_df.empty:
        print("    ⚠ No position_data")
        return

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    fig.patch.set_facecolor(PALETTE["bg"])

    # Left: All drivers track map
    ax = axes[0]
    ax.set_facecolor(PALETTE["surface"])
    drivers = pos_df["Driver"].unique()
    cmap = plt.cm.get_cmap("tab10", len(drivers))
    for i, drv in enumerate(drivers[:10]):
        sub = pos_df[pos_df["Driver"] == drv]
        ax.plot(sub["X"], sub["Y"], linewidth=0.6, color=cmap(i), alpha=0.6, label=f"#{drv}")
    ax.set_title(f"Track Map – {title}", color=PALETTE["text"], fontsize=12, fontweight="bold")
    ax.set_xlabel("X (mm)", color=PALETTE["text"])
    ax.set_ylabel("Y (mm)", color=PALETTE["text"])
    ax.set_aspect("equal")
    ax.legend(fontsize=7, framealpha=0.2, ncol=2)
    _style_ax(ax)

    # Right: Speed heatmap on track using car_data of first driver
    ax2 = axes[1]
    ax2.set_facecolor(PALETTE["surface"])

    if not car_df.empty:
        drv0 = car_df["Driver"].iloc[0]
        pos_sub = pos_df[pos_df["Driver"] == drv0].copy()
        car_sub = car_df[car_df["Driver"] == drv0].copy()

        # Merge on nearest TimeSeconds
        pos_sub = pos_sub.sort_values("TimeSeconds")
        car_sub = car_sub.sort_values("TimeSeconds")
        merged = pd.merge_asof(pos_sub, car_sub[["TimeSeconds", "Speed"]],
                               on="TimeSeconds", direction="nearest")
        sc = ax2.scatter(merged["X"], merged["Y"], c=merged["Speed"],
                         cmap="plasma", s=1.5, alpha=0.6)
        plt.colorbar(sc, ax=ax2, label="Speed (km/h)")
        ax2.set_title(f"Speed Heatmap – Driver #{drv0}", color=PALETTE["text"],
                      fontsize=12, fontweight="bold")
        ax2.set_xlabel("X (mm)", color=PALETTE["text"])
        ax2.set_ylabel("Y (mm)", color=PALETTE["text"])
        ax2.set_aspect("equal")
    _style_ax(ax2)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Track map → {save_path.name}")


# ── 6. Lap Time Evolution ────────────────────────────────────────────────────

def plot_lap_times(laps_df: pd.DataFrame, driver_info: pd.DataFrame,
                   title: str, save_path: Path):
    if laps_df.empty:
        print("    ⚠ No extended_laps data")
        return

    time_col = "LapTime_s" if "LapTime_s" in laps_df.columns else None
    if time_col is None:
        print("    ⚠ LapTime_s not found")
        return

    df = laps_df.dropna(subset=["Driver", time_col]).copy()
    df = df[(df[time_col] > 0) & (df[time_col] < 300)]  # filter outliers

    label_map = {}
    if not driver_info.empty and "DriverNum" in driver_info.columns and "Tla" in driver_info.columns:
        label_map = dict(zip(driver_info["DriverNum"].astype(str),
                             driver_info["Tla"].astype(str)))

    fig, axes = _fig(1, 2, f"Lap Times – {title}", figsize=(18, 6))

    # Left: lap time evolution per driver
    ax = axes[0]
    drivers = df["Driver"].astype(str).unique()
    cmap = plt.cm.get_cmap("tab10", len(drivers))
    for i, drv in enumerate(drivers[:10]):
        sub = df[df["Driver"].astype(str) == drv].reset_index(drop=True)
        lap_nums = range(len(sub))
        ax.plot(lap_nums, sub[time_col], marker="o", markersize=3,
                linewidth=1.2, color=cmap(i), alpha=0.85,
                label=label_map.get(drv, drv))
    ax.set_xlabel("Lap (index)")
    ax.set_ylabel("Lap Time (s)")
    ax.set_title("Lap Time Evolution")
    ax.legend(fontsize=7, framealpha=0.3, ncol=2)
    _style_ax(ax)

    # Right: boxplot per driver
    ax2 = axes[1]
    driver_labels = [label_map.get(str(d), str(d)) for d in df["Driver"].unique()]
    data_by_driver = [df[df["Driver"] == d][time_col].dropna().values
                      for d in df["Driver"].unique()]
    bp = ax2.boxplot(data_by_driver, labels=driver_labels, patch_artist=True,
                     medianprops=dict(color=PALETTE["accent2"], linewidth=2),
                     whiskerprops=dict(color=PALETTE["muted"]),
                     capprops=dict(color=PALETTE["muted"]),
                     flierprops=dict(marker="x", color=PALETTE["muted"], markersize=4))
    for patch, color in zip(bp["boxes"], [plt.cm.tab10(i / max(len(data_by_driver), 1))
                                           for i in range(len(data_by_driver))]):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    ax2.set_xlabel("Driver")
    ax2.set_ylabel("Lap Time (s)")
    ax2.set_title("Lap Time Distribution per Driver")
    ax2.tick_params(axis="x", rotation=45)
    _style_ax(ax2)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Lap times → {save_path.name}")


# ── 7. DRS Usage ────────────────────────────────────────────────────────────

def plot_drs_usage(car_df: pd.DataFrame, title: str, save_path: Path):
    if car_df.empty or "DRS_Open" not in car_df.columns:
        print("    ⚠ No DRS data")
        return

    drs_pct = car_df.groupby("Driver")["DRS_Open"].mean() * 100
    drs_pct = drs_pct.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(12, 5))
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["surface"])

    colors = [PALETTE["accent3"] if v > drs_pct.median() else PALETTE["muted"]
              for v in drs_pct.values]
    bars = ax.barh(drs_pct.index.astype(str), drs_pct.values, color=colors, alpha=0.85)
    ax.axvline(drs_pct.median(), color=PALETTE["accent2"], linestyle="--",
               linewidth=1.5, label=f"Median: {drs_pct.median():.1f}%")
    ax.set_xlabel("DRS Open (%)")
    ax.set_title(f"DRS Usage per Driver – {title}", color=PALETTE["text"],
                 fontsize=13, fontweight="bold")
    ax.legend(fontsize=9, framealpha=0.3)
    _style_ax(ax)

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 DRS usage → {save_path.name}")


# ── 8. Race Control Messages Summary ────────────────────────────────────────

def plot_race_control(rc_df: pd.DataFrame, title: str, save_path: Path):
    if rc_df.empty:
        print("    ⚠ No race control messages")
        return

    fig, axes = _fig(1, 2, f"Race Control – {title}", figsize=(16, 5))

    # Flag events
    if "Flag" in rc_df.columns:
        flag_counts = rc_df["Flag"].value_counts()
        colors = []
        for flag in flag_counts.index:
            c = {"GREEN": "#22c55e", "YELLOW": "#facc15", "RED": "#ef4444",
                 "BLUE": "#3b82f6", "CHEQUERED": "#f0f0f0",
                 "CLEAR": "#6b7280"}.get(str(flag).upper(), PALETTE["muted"])
            colors.append(c)
        axes[0].bar(flag_counts.index.astype(str), flag_counts.values,
                    color=colors, edgecolor="none", alpha=0.9)
        axes[0].set_title("Flag Events")
        axes[0].set_xlabel("Flag Type")
        axes[0].tick_params(axis="x", rotation=30)
        _style_ax(axes[0])

    # Category
    if "Category" in rc_df.columns:
        cat_counts = rc_df["Category"].value_counts()
        axes[1].bar(cat_counts.index.astype(str), cat_counts.values,
                    color=PALETTE["accent3"], edgecolor="none", alpha=0.85)
        axes[1].set_title("Message Category")
        axes[1].set_xlabel("Category")
        axes[1].tick_params(axis="x", rotation=20)
        _style_ax(axes[1])

    plt.tight_layout()
    fig.savefig(save_path, dpi=130, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close()
    print(f"    📊 Race control → {save_path.name}")


# ── Full EDA Runner ──────────────────────────────────────────────────────────

def run_eda(all_data: dict, gp_name: str, session_label: str, out_dir: Path):
    """
    Run all EDA plots for a given session's data dict.
    """
    plots_dir = out_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    title = f"{gp_name.replace('_', ' ')} – {session_label}"
    print(f"\n🎨 Running EDA for: {title}")

    car_df = all_data.get("car_data", pd.DataFrame())
    pos_df = all_data.get("position_data", pd.DataFrame())
    laps_df = all_data.get("extended_laps", pd.DataFrame())
    timing_df = all_data.get("timing_app_data", pd.DataFrame())
    driver_info = all_data.get("driver_info", pd.DataFrame())
    weather_df = all_data.get("weather_data", pd.DataFrame())
    rc_df = all_data.get("race_control", pd.DataFrame())

    plot_weather(weather_df, title, plots_dir / "01_weather.png")
    plot_speed_traces(car_df, title, plots_dir / "02_speed_traces.png")
    plot_telemetry_distributions(car_df, title, plots_dir / "03_telemetry_distributions.png")
    plot_tyre_strategy(timing_df, driver_info, title, plots_dir / "04_tyre_strategy.png")
    plot_track_map(pos_df, car_df, title, plots_dir / "05_track_map.png")
    plot_lap_times(laps_df, driver_info, title, plots_dir / "06_lap_times.png")
    plot_drs_usage(car_df, title, plots_dir / "07_drs_usage.png")
    plot_race_control(rc_df, title, plots_dir / "08_race_control.png")

    print(f"\n✅ EDA complete → {plots_dir}")


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="F1 2025 Data Pipeline — reduce, export & explore"
    )
    parser.add_argument("--gp", type=str, default=None,
                        help="Grand Prix name (partial match). E.g. 'Australian'")
    parser.add_argument("--session", type=str, default="Race",
                        help="Session to process: 'Race', 'Qualifying', 'Practice 1', 'all'")
    parser.add_argument("--sample-rate", type=int, default=TELEMETRY_SAMPLE_RATE,
                        help=f"Telemetry down-sample rate (default={TELEMETRY_SAMPLE_RATE}). "
                             "1=no reduction, 10=keep 1 in 10 rows.")
    parser.add_argument("--list-gps", action="store_true",
                        help="List all available GPs and exit.")
    parser.add_argument("--no-eda", action="store_true",
                        help="Skip EDA plots.")
    args = parser.parse_args()

    if args.list_gps:
        print("\n🏁 Available GPs in cache:\n")
        for name in list_available_gps():
            print(f"  • {name}")
        return

    if args.gp is None:
        parser.print_help()
        return

    # Export
    all_data, gp_name = export_gp(args.gp, args.session, args.sample_rate)

    # EDA: only on first session returned
    if not args.no_eda and all_data:
        session_label, session_data = next(iter(all_data.items()))
        out_dir = OUTPUT_ROOT / gp_name / session_label.replace(" ", "_")
        run_eda(session_data, gp_name, session_label, out_dir)


if __name__ == "__main__":
    main()
