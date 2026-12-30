import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-universities")
    parser.add_argument("command", choices=("catalog", "fetch", "build", "translate", "docs", "qc", "snapshot", "decompress",
                                            "release", "download", "clean"))
    parser.add_argument("--offline", action="store_true", help="translate: only list the missing strings, without the translator")
    parser.add_argument("--tag", help="release, download: tag such as data-2026-12-29")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")

    # Imports stay local: `download` and `qc` must not need the parsers.
    if args.command == "catalog":
        from .catalog import crawl
        crawl()
    elif args.command == "fetch":
        from .fetch import download_all
        download_all()
    elif args.command == "build":
        from .build import build
        build()
    elif args.command == "translate":
        from .translations import translate
        translate(offline=args.offline)
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "qc":
        from .build import print_qc
        print_qc()
    elif args.command == "snapshot":
        from .snapshot import create_snapshot
        create_snapshot()
    elif args.command == "decompress":
        from .snapshot import decompress_database
        decompress_database()
    elif args.command == "release":
        from .release import release
        release(args.tag)
    elif args.command == "download":
        from .release import download
        download(args.tag)
    elif args.command == "clean":
        from .snapshot import clean
        clean()
