"""Run the analysis, build figures, then run tests. Usage: .venv/bin/python -m scripts.run_all"""
import os
import sys
import unittest

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
from scripts import analysis

analysis.main()
from scripts import diagrams, poster_plots  # imported after analysis so they read fresh tables
diagrams.main()
poster_plots.cap_gain()
poster_plots.life_by_rate()

result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover("tests", top_level_dir="."))
sys.exit(0 if result.wasSuccessful() else 1)
