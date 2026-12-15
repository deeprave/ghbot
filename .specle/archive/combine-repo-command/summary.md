# Summary: Unified repository selection

## Summary

Repository selection now uses `--repo` for direct names, files and standard input.

## Outcome

Repository lists can be combined with direct selections in command-line order.

## What changed

- Use `--repo @FILE` for a list file and `--repo @-` for standard input.
- Invalid sources and repeated standard input are rejected before scanning.

## Key decisions and limits

`--repos FILE` has been replaced by `--repo @FILE`.
