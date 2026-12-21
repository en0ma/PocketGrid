# Native migration

Stage 1: compile and materialize a v2 formula using pinned Gas City v1.5.3 and built-in OpenCode configuration. Source: https://github.com/gastownhall/gascity/blob/v1.5.3/docs/tutorials/05-formulas.md and docs/reference/config.md at the same tag. No inference credentials. File store is for this isolated compilation experiment only; production remains bd/Dolt. Review independence is an instruction, not an enforced gate yet. Next stages: native role routing, deterministic execution and failure checks, cold restore, then approved paid pilot. Existing swarm remains unchanged.
