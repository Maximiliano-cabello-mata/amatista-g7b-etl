# [REVISION 2026-11-27] python -m g7b_telemetria: delega en recopilar.main.
from .recopilar import main

if __name__ == "__main__":
    raise SystemExit(main())
