# Maze Shortest-Path Solver: Monotone Bitset DP + Adaptive Bidirectional BFS

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/akdeaso/maze-shortest-path-solver/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/akdeaso/maze-shortest-path-solver/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the [make.fun bounty](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447).

Python 3.13 program that reads the mazes in `/input/<id>.in` and writes
the shortest-path length from S to E (or -1) for each maze to
`/output/<id>.out`. Least total CPU wins. Pure standard library.

## How it works

- No walls: the answer is the Manhattan distance.
- Monotone bitset DP: a Manhattan-length path exists iff E is reachable
  moving only towards E. That reachability is a row-by-row DP with each
  row as a Python int bitmask and horizontal spread through open cells
  done with doubling jumps, so open, low-wall, pillar and room grids
  are answered without a cell-by-cell search.
- Otherwise level-synchronous BFS over a padded byte grid: the newline
  at each row end plus one wall row above and below act as the border,
  so neighbours are `v-1, v+1, v-W, v+W` with no bounds checks and
  visited cells are marked in the grid itself.
- When the frontier grows wide the BFS switches to bidirectional
  search, always expanding the smaller frontier and stopping at the
  first contact between the two marked regions. Dense/perfect mazes
  and barrier-split near-empty grids stay one-directional.
- Once a third of the maze has been visited, the grid converts to a
  list of ints, whose indexing beats bytearray indexing for the rest.

Verified locally against an independent BFS oracle on 6,000 random
mazes (random walls, perfect/looped mazes, pillars, rooms,
serpentines, wall lines) plus the public examples, byte-identical
across repeated runs.
