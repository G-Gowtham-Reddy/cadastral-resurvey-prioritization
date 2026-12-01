"""
Root Test Runner for Agricultural Parcel Grouping System.
Executes all unit and integration test suites using Python's built-in unittest framework.
"""

import os
import sys
import unittest

def run_all_tests():
    project_root = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, project_root)
    sys.path.insert(0, os.path.join(project_root, "backend"))
    
    loader = unittest.TestLoader()
    test_dir = os.path.join(project_root, "backend", "tests") if os.path.exists(os.path.join(project_root, "backend", "tests")) else os.path.join(project_root, "tests")
    suite = loader.discover(start_dir=test_dir, pattern="test_*.py")
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    if result.wasSuccessful():
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED SUCCESSFULLY! (0 ERRORS, 0 FAILURES)")
        print("=" * 60)
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print(f"TESTS FAILED: {len(result.failures)} failures, {len(result.errors)} errors")
        print("=" * 60)
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
