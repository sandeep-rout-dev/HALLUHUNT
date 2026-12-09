import argparse

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m halluhunt.annotate")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"HalluHunt annotation tool: http://127.0.0.1:{args.port}")
    uvicorn.run("halluhunt.annotate.app:app", host="127.0.0.1", port=args.port, reload=False)


if __name__ == "__main__":
    main()
