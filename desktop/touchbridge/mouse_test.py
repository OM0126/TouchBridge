"""A fixed, movement-only smoke test. Mock by default."""

import argparse
import time

from .controllers.mock_controller import MockController


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", help="move the local pointer right and back")
    args = parser.parse_args()
    try:
        if args.real:
            from .controllers.linux_controller import LinuxController

            controller = LinuxController()
        else:
            controller = MockController()
        with controller:
            if args.real:
                print("Release all mouse buttons. Moving in 3 seconds. Ctrl+C cancels.", flush=True)
                time.sleep(3)
            for step in (2, -2):
                for _ in range(12):
                    controller.move(step, 0)
                    if args.real:
                        time.sleep(0.016)
                if args.real:
                    time.sleep(0.3)
        if args.real:
            print("Sent 24 counts right and 24 left. Confirm visible movement separately.")
        else:
            print("Mock only. No desktop input.", list(controller.events))
    except OSError as exc:
        print(exc)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
