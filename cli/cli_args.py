import argparse

def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Factorio Mod Updater — automatic mod update tool."
    )
    parser.add_argument("-y", "--yes", action="store_true",
                        help="Skip all confirmation prompts (automatic mode).")
    parser.add_argument("--no-bcp", action="store_true",
                        help="Delete old mod versions instead of backing them up.")
    parser.add_argument("--mods-path", type=str, default=None,
                        help="Override the path to the mods directory.")
    return parser.parse_args()
