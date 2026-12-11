"""Portable launcher: python3 run.py [--db PATH --session ID --script FILE --json]."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))
from hydrotrace.cli import main
if __name__ == '__main__':
    main()
