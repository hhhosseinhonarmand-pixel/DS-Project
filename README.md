# Builder - Project 9

A small software build planner based on a directed dependency graph.

## Requirements

- Python 3.10+
- matplotlib

Install the plotting library:

```bash
python -m pip install matplotlib
```

## Files

- `builder.py`: main program and graph algorithms
- `Buildfile`: targets, dependencies and build durations
- `test_builder.py`: automatic unit tests
- `builder_graph.png`: dependency graph (Matplotlib)
- `builder_gantt.png`: parallel worker schedule (Matplotlib)
- `builder_graph.dot`: optional Graphviz graph source
- `builder_report.txt`: saved text report

## Buildfile format

Each non-comment line follows this format:

```text
target : dependency1 dependency2 | build_time
```

A dependency that is another target creates a graph edge. File dependencies such as
`src/main.c` are treated as source files, not as undefined targets.

## Run

Plan the build:

```bash
python builder.py plan
```

Find targets that need rebuilding after a source file changes:

```bash
python builder.py build --changed src/ui.c
```

Use a chosen number of workers:

```bash
python builder.py plan --workers 3
```

Dependency queries:

```bash
python builder.py why app utils
python builder.py rdeps utils
```

The program prints the plan and writes the graph, Gantt chart, DOT file and report
next to `builder.py`.

## Implemented requirements

1. Buildfile parsing, direct/reverse adjacency lists and undefined-target warnings.
2. Kahn and DFS topological sorts, with alphabetical tie handling in Kahn.
3. DFS cycle detection with a concrete cycle path.
4. Parallel build layers.
5. Weighted critical path using dynamic programming.
6. Incremental build using BFS on the reverse graph.
7. `why X Y` and `rdeps X` dependency queries.
8. Strongly connected components using Kosaraju.
9. Parallel worker simulation and a Gantt chart.
10. Matplotlib dependency graph with critical path highlighted; DOT export is also saved.

## Complexity

Let V be the number of targets and E the number of target-to-target dependencies.

| Operation | Time | Extra space |
|---|---:|---:|
| Buildfile parsing | O(V + E + S) | O(V + E + S) |
| Kahn topological sort | O((V + E) log V) with sorted queue insertion | O(V) |
| DFS sort and cycle detection | O(V + E) | O(V) |
| Build layers | O(V + E + V log V) | O(V) |
| Critical path | O(V + E) | O(V) |
| Incremental build | O(V + E + V·C) | O(V) |
| `why` query | O(V + E) | O(V) |
| `rdeps` query | O(V + E) | O(V) |
| Kosaraju SCC | O(V + E) | O(V) |
| Worker simulation | O(V² + E) in this simple implementation | O(V) |

S is the total number of dependency tokens and C is the number of changed files.
The worker simulator deliberately uses simple lists to keep the implementation readable.

## Design notes

- The graph stores `target -> dependency`; the reverse graph stores
  `dependency -> target`.
- The custom linked queue avoids using Python's built-in queue/deque structures.
- Kahn's algorithm chooses alphabetically among currently ready targets.
- The critical path is the longest weighted dependency chain. With unlimited workers,
  its duration is the minimum possible total build time.
- Kosaraju performs two DFS passes, first on the graph and then on the reverse graph.
- The worker simulation starts a target only after all its dependencies are complete.

## AI use

AI assistance was used while developing and reviewing parts of this implementation.
The student should review the code, run the tests, and be able to explain each algorithm.
