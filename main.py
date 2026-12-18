"""Fastest maze shortest-path solver (Python 3.13, standard library only).

Reads every maze in /input/<id>.in and writes one answer per maze to
/output/<id>.out: the fewest 4-directional moves from S to E, or -1.

Technique, per maze:
  * No walls at all: the answer is the Manhattan distance.
  * Monotone bitset DP: a shortest path of Manhattan length exists iff
    E is reachable moving only towards E.  That reachability is a
    row-by-row DP where each row is a Python int bitmask and the
    horizontal spread through open cells is done with doubling jumps,
    so open / low-wall / pillar / room grids are answered without a
    cell-by-cell search.
  * Otherwise a level-synchronous BFS over a padded byte grid (the
    newline at each row end and one wall row above and below act as
    the border, so neighbours are v-1, v+1, v-W, v+W with no bounds
    checks; visited cells are marked in the grid itself).  When the
    frontier grows wide the search switches to bidirectional BFS,
    always expanding the smaller frontier and stopping at the first
    contact between the two marked regions.  Once a third of the maze
    has been visited the grid is converted to a list of ints, whose
    indexing is faster than bytearray indexing for the remaining work.

    The switch is deliberately late (frontier at least 64 cells and
    depth at least 24): narrow corridor mazes, where a pure bitset BFS
    times out, keep the cheap one-directional search, and only mazes
    whose frontier proves the search will be wide pay for maintaining
    a second frontier from E.
"""

import os

# Byte translation for the monotone DP: open cells ('.'=46, 'S'=83,
# 'E'=69) become '1', the rest '0', so int(row, 2) is the row's
# open-cell bitmask with the leftmost column as the highest bit.
_TO_BITS = bytes(49 if b in (46, 83, 69) else 48 for b in range(256))


def monotone_reachable(maze, width, start, exit_):
    """True iff E is reachable from S moving only towards E.

    Such a path has exactly Manhattan length, which is a lower bound
    for any path, so it is a shortest path.
    """
    sr, sc = divmod(start, width)
    er, ec = divmod(exit_, width)
    dr = 1 if er >= sr else -1
    c1, c2 = (sc, ec) if ec >= sc else (ec, sc)
    span = c2 - c1 + 1
    reach = 0
    r = sr
    if ec >= sc:
        # Bit (span-1-c) is column c1+c; moving right shifts bits down.
        while True:
            open_row = int(maze[r * width + c1:r * width + c2 + 1]
                           .translate(_TO_BITS), 2)
            x = reach & open_row
            if r == sr:
                x |= 1 << (span - 1)
            # Spread right through open cells with doubling jumps:
            # mask has bit j set iff the k cells ending at j are open.
            mask = open_row
            k = 1
            while k < span:
                x |= (x >> k) & mask
                mask &= mask >> k
                k <<= 1
            reach = x
            if r == er:
                return bool(reach & 1)
            if not reach:
                return False
            r += dr
    else:
        # Moving left shifts bits up; start column is the rightmost bit.
        while True:
            open_row = int(maze[r * width + c1:r * width + c2 + 1]
                           .translate(_TO_BITS), 2)
            x = reach & open_row
            if r == sr:
                x |= 1
            mask = open_row
            k = 1
            while k < span:
                x |= (x << k) & mask
                mask &= mask << k
                k <<= 1
            reach = x
            if r == er:
                return bool(reach >> (span - 1) & 1)
            if not reach:
                return False
            r += dr


def bfs(maze, width, start, exit_, allow_bidirectional):
    """Level-synchronous BFS; optionally switches to bidirectional.

    The padded grid marks S-side cells 97 ('a') and, after the switch,
    E-side cells 98 ('b'); unvisited open cells stay 46 ('.').
    """
    grid = bytearray(b'#' * width)
    grid += maze
    grid += b'\n'
    grid += b'#' * width
    start += width
    exit_ += width
    grid[start] = 97
    grid[exit_] = 46
    frontier = [start]
    depth = 0
    visited = 1
    converted = False
    size = len(maze)
    while frontier:
        nxt = []
        append = nxt.append
        depth += 1
        for v in frontier:
            n = v - 1
            if grid[n] == 46:
                grid[n] = 97
                append(n)
            n = v + 1
            if grid[n] == 46:
                grid[n] = 97
                append(n)
            n = v - width
            if grid[n] == 46:
                grid[n] = 97
                append(n)
            n = v + width
            if grid[n] == 46:
                grid[n] = 97
                append(n)
        if exit_ in nxt:
            return depth
        frontier = nxt
        visited += len(nxt)
        if depth % 32 == 0:
            if allow_bidirectional and depth >= 24 and len(frontier) >= 64:
                return _bidirectional(grid, width, frontier, depth, exit_,
                                      visited, size, converted)
            if not converted and visited * 3 > size:
                grid = list(grid)
                converted = True
    return -1


def _bidirectional(grid, width, frontier_a, depth_a, exit_, visited,
                   size, converted):
    """Continue the BFS from both ends, expanding the smaller frontier.

    Both sides expand whole levels, so the first contact between an
    'a' cell and a 'b' cell closes a shortest path: any shorter path
    would already have produced a contact at an earlier level.
    """
    grid[exit_] = 98
    frontier_b = [exit_]
    depth_b = 0
    while frontier_a and frontier_b:
        if len(frontier_a) < len(frontier_b) or (
                len(frontier_a) == len(frontier_b) and depth_a <= depth_b):
            nxt = []
            append = nxt.append
            answer = depth_a + depth_b + 1
            for v in frontier_a:
                n = v - 1
                c = grid[n]
                if c == 46:
                    grid[n] = 97
                    append(n)
                elif c == 98:
                    return answer
                n = v + 1
                c = grid[n]
                if c == 46:
                    grid[n] = 97
                    append(n)
                elif c == 98:
                    return answer
                n = v - width
                c = grid[n]
                if c == 46:
                    grid[n] = 97
                    append(n)
                elif c == 98:
                    return answer
                n = v + width
                c = grid[n]
                if c == 46:
                    grid[n] = 97
                    append(n)
                elif c == 98:
                    return answer
            frontier_a = nxt
            depth_a += 1
            visited += len(nxt)
        else:
            nxt = []
            append = nxt.append
            answer = depth_a + depth_b + 1
            for v in frontier_b:
                n = v - 1
                c = grid[n]
                if c == 46:
                    grid[n] = 98
                    append(n)
                elif c == 97:
                    return answer
                n = v + 1
                c = grid[n]
                if c == 46:
                    grid[n] = 98
                    append(n)
                elif c == 97:
                    return answer
                n = v - width
                c = grid[n]
                if c == 46:
                    grid[n] = 98
                    append(n)
                elif c == 97:
                    return answer
                n = v + width
                c = grid[n]
                if c == 46:
                    grid[n] = 98
                    append(n)
                elif c == 97:
                    return answer
            frontier_b = nxt
            depth_b += 1
            visited += len(nxt)
        if not converted and visited * 3 > size and (depth_a + depth_b) % 32 == 0:
            grid = list(grid)
            converted = True
    return -1


def _isolated(maze, width, pos, col):
    """True iff the cell has no open neighbour."""
    if col > 0 and maze[pos - 1] != 35:
        return False
    if maze[pos + 1:pos + 2] not in (b'#', b'\n', b''):
        return False
    if pos >= width and maze[pos - width] != 35:
        return False
    if pos + width < len(maze) and maze[pos + width] != 35:
        return False
    return True


def solve_maze(maze):
    newline = maze.find(b'\n')
    width = newline + 1 if newline >= 0 else len(maze) + 1
    start = maze.find(83)  # 'S'
    exit_ = maze.find(69)  # 'E'
    size = len(maze)
    sr, sc = divmod(start, width)
    er, ec = divmod(exit_, width)
    manhattan = abs(sr - er) + abs(sc - ec)
    walls = maze.count(35)  # '#'
    if walls == 0:
        return manhattan
    if size < 3000:
        return bfs(maze, width, start, exit_, False)
    if _isolated(maze, width, start, sc) or _isolated(maze, width, exit_, ec):
        return -1
    if (walls * 100 <= 38 * size
            and (abs(sr - er) + 1) * (abs(sc - ec) + 1) >= 2000
            and monotone_reachable(maze, width, start, exit_)):
        return manhattan
    # Bidirectional search pays off only when the frontier can grow
    # wide: not in dense/perfect mazes, and not when a near-empty grid
    # failed the monotone test (a barrier splits it, so searching from
    # both ends would explore both halves).
    allow_bidirectional = not (walls * 2 >= size or walls * 100 < 3 * size)
    return bfs(maze, width, start, exit_, allow_bidirectional)


def main():
    name = os.listdir('/input')[0]
    with open('/input/' + name, 'rb') as handle:
        data = handle.read()
    answers = [str(solve_maze(maze))
               for maze in data.rstrip(b'\n').split(b'\n\n')]
    out_name = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    os.makedirs('/output', exist_ok=True)
    with open('/output/' + out_name, 'w') as handle:
        handle.write('\n'.join(answers) + '\n')


if __name__ == '__main__':
    main()
