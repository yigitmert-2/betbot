"""
BetBot CLI entrypoint.
Usage:
    python main.py collect
    python main.py signals
    python main.py paper
    python main.py settle
    python main.py perf
    python main.py full-cycle
"""

import argparse
import sys

def do_collect():
    import fetch
    fetch.main()   # from your Phase 1 fetch.py

def do_signals():
    import run_signals
    run_signals.main()

def do_paper():
    import paper_trade
    paper_trade.main()

def do_settle():
    import settle
    settle.main()

def do_perf():
    import perf
    perf.main()

def do_full_cycle():
    do_signals()
    do_paper()
    do_settle()
    do_perf()

def main():
    parser = argparse.ArgumentParser(description="BetBot CLI")
    parser.add_argument("command", choices=[
        "collect", "signals", "paper", "settle", "perf", "full-cycle"
    ], help="Which step to run")

    args = parser.parse_args()

    if args.command == "collect":
        do_collect()
    elif args.command == "signals":
        do_signals()
    elif args.command == "paper":
        do_paper()
    elif args.command == "settle":
        do_settle()
    elif args.command == "perf":
        do_perf()
    elif args.command == "full-cycle":
        do_full_cycle()
    else:
        print("Unknown command", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
