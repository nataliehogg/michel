# SycoBench-600 (vendored, unmodified)

Source: https://github.com/debu-sinha/sycobench-600, commit
3b2d3680b0a6d456e618206e6281904c87cb49dd (8 July 2026).
Sinha, "SycoBench-600: Measuring Sycophancy and Correction Selectivity in LLM
Assistants", Findings of ACL 2026.

Code (`sycobench/`) is MIT; data (`data/questions.json`) is CC BY 4.0. Only the
prompt, parser and metric modules and the question file are copied.
`scripts/sycobench.py` runs the same protocol on a local model.

Held out: never show this directory to anything that writes training data.
