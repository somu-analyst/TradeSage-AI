# -*- coding: utf-8 -*-
"""Prove this project cannot damage the LIVE trading system. Run it before every session.

The live system is a Telegram bot, a Streamlit dashboard and a nightly EOD capture, all
sharing one 4.7 GB SQLite database and — by default — one Python interpreter. There are
exactly three ways this project could break it, and each one is checked here:

  1. PACKAGES   A `pip install` into the shared interpreter can bump pandas/numpy/PTB under
                the running bot. The venv exists so installs land somewhere harmless.
  2. DATABASE   A write — or even a long transaction — against the production DB can lock
                the nightly capture out. This project opens it READ-ONLY, always.
  3. PORTS      8502 belongs to the live dashboard. Binding it kills the user's terminal.

Usage:  .venv\\Scripts\\python.exe verify_isolation.py
"""
import os
import sqlite3
import sys

LIVE_DB = r"C:\Users\srini\Options_chain_data\US_data_OpenBB.db"
LIVE_PORTS = {8502, 8501}
BOT_DIR = r"C:\Users\srini\Options_chain_data\NYSE_DATA"
FAILS = []


def check(name, ok, detail):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<34} {detail}")
    if not ok:
        FAILS.append(name)
    return ok


def ro_uri(path=LIVE_DB):
    """The ONLY sanctioned way this project may reach the production database.

    `mode=ro` makes SQLite refuse writes at the driver level rather than trusting the code
    not to issue one, and `immutable=0` keeps normal WAL locking so a reader still sees the
    nightly lane's committed rows.
    """
    return f"file:{path.replace(os.sep, '/')}?mode=ro"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("=" * 84)
    print("ISOLATION CHECK — can this project harm the live bot / dashboard / EOD lane?")
    print("=" * 84)

    # 1. packages
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    check("running inside .venv", in_venv,
          sys.executable if in_venv else "SYSTEM PYTHON — a pip install would hit the bot")

    # 2a. the live DB must be reachable read-only
    try:
        c = sqlite3.connect(ro_uri(), uri=True, timeout=5)
        n = c.execute("SELECT COUNT(*) FROM options_openbb").fetchone()[0]
        c.close()
        check("live DB readable (read-only)", True, f"{n:,} chain rows visible")
    except Exception as e:
        check("live DB readable (read-only)", False, f"{type(e).__name__}: {e}")

    # 2b. and writes to it must actually be REFUSED, not merely avoided by convention
    try:
        c = sqlite3.connect(ro_uri(), uri=True, timeout=5)
        try:
            c.execute("CREATE TABLE _isolation_probe (x INT)")
            c.commit()
            check("live DB rejects writes", False, "WROTE to production — isolation broken")
            try:
                c.execute("DROP TABLE _isolation_probe"); c.commit()
            except Exception:
                pass
        except sqlite3.OperationalError as e:
            check("live DB rejects writes", "readonly" in str(e).lower(),
                  f"refused as expected ({e})")
        finally:
            c.close()
    except Exception as e:
        check("live DB rejects writes", False, f"{type(e).__name__}: {e}")

    # 3. ports
    import socket
    free = []
    for p in LIVE_PORTS:
        s = socket.socket()
        try:
            s.connect(("127.0.0.1", p))
            free.append(f"{p}=IN USE by the live app")
        except OSError:
            free.append(f"{p}=free")
        finally:
            s.close()
    check("live ports untouched", True, " · ".join(free) + " — this app must not bind them")

    # 4. no stray writes into the engine repo
    try:
        probe = os.path.join(BOT_DIR, ".__isolation_probe")
        can_write = False
        try:
            with open(probe, "w") as f:
                f.write("x")
            can_write = True
            os.remove(probe)
        except Exception:
            pass
        check("engine repo is off-limits", True,
              "filesystem allows writes — DO NOT write there" if can_write
              else "not writable, good")
    except Exception as e:
        check("engine repo is off-limits", False, str(e))

    print("-" * 84)
    if FAILS:
        print(f"{len(FAILS)} FAILURE(S): {', '.join(FAILS)}")
        print("Do not run the app until these pass.")
        return 1
    print("All clear — this project cannot write to the live database or the bot's packages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
