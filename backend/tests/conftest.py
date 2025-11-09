import sys, os
# Ensure backend/app is importable as 'app'
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'app'))
PARENT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

