                {
                    "importPath": package,
                    "packageDirectoryRelative": package_roots[0]["packageDirectoryRelative"],
                    "binaryName": package_roots[0]["binaryName"],
                    "binarySha256": package_roots[0]["binarySha256"],
                    "runRegex": compressed_run_regex(item["name"] for item in package_roots),
                    "roots": [
                        {
                            "name": item["name"],
                            "kind": item["kind"],
                            "weightSeconds": item["weightSeconds"],
                            "weightSource": item["weightSource"],
                            **({"parallel": True} if item["parallel"] else {}),
                        }
                        for item in package_roots
                    ],
                }
            )
        shards.append(
            {
                "index": index,
                "estimatedWeightSeconds": round(totals[index], 6),
                "rootCount": len(roots),
                "assignments": assignments,
            }
        )

    unused = sorted(f"{package}::{name}" for package, name in set(weights) - used_weight_keys)
    packages = [
        {
            "importPath": item["importPath"],
            "packageDirectoryRelative": item["packageDirectoryRelative"],
            "binaryName": item["binaryName"],
            "binarySha256": item["binarySha256"],
            "binarySizeBytes": item["binarySizeBytes"],
            "rootCount": len(item["roots"]),
            "excludedBenchmarkCount": len(item["excludedBenchmarks"]),
            "testMainDeclarations": item["testMainDeclarations"],
        }
        for item in inventories
    ]
    return {
        "schema": PLAN_SCHEMA,
        "algorithm": "deterministic-greedy-process-wall-time-v2",
        "repositorySha": next(iter(repository_shas)),
        "goVersion": next(iter(go_versions)),
        "targetEnvironment": {
            key: target.environment[key] for key in ("GOOS", "GOARCH", "CGO_ENABLED")
        },
        "inventorySetSha256": _inventory_digest(inventories),
        "shardCount": shard_count,
        "rootCount": len(work),
        "packageCount": len(inventories),
        "settings": {
            "timeout": settings["timeout"],
            "commandLineLimit": settings["commandLineLimit"],
            "shuffle": settings["shuffle"],
            "testParallel": settings["testParallel"],
            "goMaxProcs": settings["goMaxProcs"],
            "defaultWeightSeconds": settings["defaultWeightSeconds"],
        },
        "historicalWeights": {
            **weight_metadata,
            "usedCount": len(used_weight_keys),
            "defaultedCount": len(work) - len(used_weight_keys),
            "unusedKeys": unused,
        },
        "packages": packages,
        "shards": shards,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--inventory", action="append", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        settings = load_settings(args.settings)
        weights, metadata = load_weights(args.weights)
        inventories = load_inventories(args.inventory, settings_target(settings))
        plan = create_plan(inventories, settings, weights, metadata)
        write_json(args.output, plan)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
