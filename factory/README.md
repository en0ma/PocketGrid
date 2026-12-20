# Engineering factory

Gas City orchestrates OpenCode agents using OpenRouter. Initial file-backed beads pilot (GC_BEADS=file), later evaluate Dolt. See https://github.com/gastownhall/gascity and https://opencode.ai/docs/providers/ .

The initial workflows are deliberately credential-free. Before enabling paid agents, pin tool versions, validate Gas City provider/model selection, isolate agent processes from GitHub and OpenRouter credentials, enforce spending via a trusted proxy, and test checkpoint recovery. Do not expose raw city directories or transcripts in public artifacts. Git is durable state; artifacts are recovery evidence; cache is disposable acceleration. Only maintainer-dispatched jobs may use secrets. No automatic continuation until recovery is proven.
