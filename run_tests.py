"""Run all tests. Works with plain Python (no pytest needed):   python run_tests.py
Tests live in ri_tests/ (separate from any other tests in your repo)."""
import importlib
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ROOT, os.path.join(ROOT, "ri_tests")]
passed = failed = 0
for modname in sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "ri_tests")) if f.startswith("test_") and f.endswith(".py")):
    mod = importlib.import_module(modname)
    reset = getattr(mod, "_reset", lambda: importlib.import_module("conftest").st.session_state.clear())
    for name in sorted(n for n in dir(mod) if n.startswith("test_")):
        try:
            reset()
            getattr(mod, name)()
            print("PASS", modname + "." + name)
            passed += 1
        except Exception:
            print("FAIL", modname + "." + name)
            traceback.print_exc()
            failed += 1
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
