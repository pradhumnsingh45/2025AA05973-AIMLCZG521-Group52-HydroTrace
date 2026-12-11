"""python -m hydrotrace.cli --db data/hydrotrace.db --session demo"""
import argparse
import json
import sqlite3
from pathlib import Path
from .dialogue import Bot, HELP
from .store import Store


def main():
    parser = argparse.ArgumentParser(description='HydroTrace synthetic-data conversational CLI')
    parser.add_argument('--db', default='data/hydrotrace.db')
    parser.add_argument('--session', default='default')
    parser.add_argument('--script', help='UTF-8 text file: one user turn per line; # lines ignored')
    parser.add_argument('--json', action='store_true', help='Print JSON responses')
    args = parser.parse_args()
    store = None
    try:
        if args.db != ':memory:':
            Path(args.db).parent.mkdir(parents=True, exist_ok=True)
        store = Store(args.db)
        bot = Bot(store, args.session)
        if args.script:
            lines = Path(args.script).read_text(encoding='utf-8').splitlines()
            for line in lines:
                if line.strip() and not line.lstrip().startswith('#'):
                    response = bot.handle(line)
                    if args.json:
                        print(json.dumps({'user': line, **response}))
                    else:
                        print(f"You: {line}\nHydroTrace [{response['status']}]: {response['message']}\n")
        else:
            print(HELP)
            while True:
                try:
                    line = input('\nYou: ')
                except (EOFError, KeyboardInterrupt):
                    print('\nGoodbye.')
                    break
                if line.strip().lower() in ('exit', 'quit'):
                    break
                response = bot.handle(line)
                print(json.dumps(response) if args.json else f"HydroTrace [{response['status']}]: {response['message']}")
    except (OSError, sqlite3.Error) as exc:
        parser.exit(1, f'Startup failed; no success claimed: {exc}\n')
    finally:
        if store:
            store.close()


if __name__ == '__main__':
    main()
