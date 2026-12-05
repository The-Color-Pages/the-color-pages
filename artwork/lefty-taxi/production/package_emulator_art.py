"""Rebuild the blue RX edition artwork for the Lefty Taxi game page."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from emulator_art import package_game


if __name__ == "__main__":
    package_game("lefty-taxi")
