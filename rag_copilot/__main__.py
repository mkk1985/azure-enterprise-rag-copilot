import argparse
import json
from .core import Copilot, LocalRetriever, ExtractiveAnswerer, ALLOWED_GROUPS, GraphRetriever, GraphExtractiveAnswerer

def main():
    parser = argparse.ArgumentParser(description="Synthetic enterprise knowledge copilot")
    parser.add_argument("question")
    parser.add_argument("--group", choices=sorted(ALLOWED_GROUPS), default="public")
    parser.add_argument("--mode", choices=["local", "graph", "azure"], default="local")
    args = parser.parse_args()
    try:
        if args.mode == "azure":
            from .azure_adapters import azure_copilot
            app = azure_copilot()
        elif args.mode == "graph":
            app = Copilot(GraphRetriever(), GraphExtractiveAnswerer())
        else:
            app = Copilot(LocalRetriever(), ExtractiveAnswerer())
        print(json.dumps(app.ask(args.question, [args.group]).to_dict(), indent=2))
    except (ValueError, RuntimeError, KeyError) as exc:
        parser.exit(2, f"Configuration/request error: {exc}\n")

if __name__ == "__main__":
    main()
