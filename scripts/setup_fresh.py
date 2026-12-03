"""Generate private local credentials without overwriting an existing file."""
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("FRESH_DB_PASSWORD", "FRESH_ADMIN_PASSWORD",
        "FRESH_READER_SECRET", "FRESH_WRITER_SECRET")


def main():
    target = ROOT / ".env.fresh"
    try:
        with target.open("x", encoding="ascii", newline="\n") as handle:
            for key in KEYS:
                handle.write(f"{key}={secrets.token_hex(32)}\n")
    except FileExistsError:
        print("Existing .env.fresh preserved. No credentials changed.")
        return
    print("Created .env.fresh with four new local credentials (not displayed).")


if __name__ == "__main__":
    main()
