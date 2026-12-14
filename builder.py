import os
import sys
import matplotlib.pyplot as plt


# A small linked queue: insert alphabetically, remove from the front.
class Node:
    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    def __init__(self):
        self.front = None
        self.rear = None

    def enqueue(self, value):
        node = Node(value)

        if self.front is None:
            self.front = node
            self.rear = node
            return

        if value < self.front.value:
            node.next = self.front
            self.front = node
            return

        current = self.front
        while current.next is not None and current.next.value < value:
            current = current.next

        node.next = current.next
        current.next = node

        if node.next is None:
            self.rear = node

    def dequeue(self):
        if self.front is None:
            return None

        value = self.front.value
        self.front = self.front.next

        if self.front is None:
            self.rear = None

        return value

    def empty(self):
        return self.front is None


# Read targets, dependencies and build times from Buildfile.
def read_buildfile(path):
    targets = {}
    source_files = {}
    graph = {}
    reverse_graph = {}
    undefined = []

    with open(path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            line = line.split("#")[0].strip()

            if line == "":
                continue

            if ":" not in line or "|" not in line:
                raise ValueError("Invalid Buildfile line " + str(line_number))

            left, right = line.split(":", 1)
            dependencies, build_time = right.split("|", 1)
            name = left.strip()

            if name == "" or name in targets:
                raise ValueError("Empty or repeated target at line " + str(line_number))

            try:
                duration = int(build_time.strip())
            except ValueError:
                raise ValueError("Invalid build time at line " + str(line_number))

            if duration <= 0:
                raise ValueError("Build time must be positive at line " + str(line_number))

            targets[name] = duration
            source_files[name] = dependencies.split()
            graph[name] = []
            reverse_graph[name] = []

    for name in targets:
        for dependency in source_files[name]:
            if dependency in targets:
                graph[name].append(dependency)
                reverse_graph[dependency].append(name)
            elif "." not in dependency and "/" not in dependency and "\\" not in dependency:
                undefined.append((name, dependency))

    for name in targets:
        graph[name].sort()
        reverse_graph[name].sort()

    return targets, source_files, graph, reverse_graph, undefined


# Kahn topological sort. The custom queue keeps ties alphabetical.
def kahn(targets, graph, reverse_graph):
    degree = {}
    queue = Queue()

    for name in targets:
        degree[name] = len(graph[name])

        if degree[name] == 0:
            queue.enqueue(name)

    order = []

    while not queue.empty():
        name = queue.dequeue()
        order.append(name)

        for child in reverse_graph[name]:
            degree[child] -= 1

            if degree[child] == 0:
                queue.enqueue(child)

    if len(order) != len(targets):
        return None

    return order


# DFS topological sort with white, gray and black colors.
def dfs_sort(targets, graph):
    color = {}
    order = []
    path = []
    cycle = []

    for name in targets:
        color[name] = 0

    def visit(name):
        color[name] = 1
        path.append(name)

        for dependency in graph[name]:
            if color[dependency] == 0:
                if not visit(dependency):
                    return False
            elif color[dependency] == 1:
                start = path.index(dependency)
                cycle.extend(path[start:] + [dependency])
                return False

        path.pop()
        color[name] = 2
        order.append(name)
        return True

    for name in sorted(targets):
        if color[name] == 0:
            if not visit(name):
                return None, cycle

    return order, cycle


# Return all build layers. Targets in one layer can run together.
def make_layers(targets, graph, reverse_graph):
    degree = {}
    current = []

    for name in targets:
        degree[name] = len(graph[name])

        if degree[name] == 0:
            current.append(name)

    layers = []
    done = 0

    while current:
        current.sort()
        layers.append(current)
        next_layer = []

        for name in current:
            done += 1

            for child in reverse_graph[name]:
                degree[child] -= 1

                if degree[child] == 0:
                    next_layer.append(child)

        current = next_layer

    if done != len(targets):
        return None

    return layers


# Dynamic programming for the longest weighted path.
def critical_path(order, targets, graph):
    if not order:
        return [], 0

    best = {}
    parent = {}

    for name in order:
        best[name] = targets[name]
        parent[name] = None

        for dependency in graph[name]:
            value = best[dependency] + targets[name]

            if value > best[name]:
                best[name] = value
                parent[name] = dependency

    end = order[0]

    for name in order:
        if best[name] > best[end]:
            end = name

    path = []
    current = end

    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()
    return path, best[end]


# Find targets that depend on changed source files using BFS.
def incremental_build(changed_files, order, source_files, reverse_graph):
    queue = Queue()
    rebuild = []

    for name in source_files:
        for changed_file in changed_files:
            if changed_file in source_files[name]:
                queue.enqueue(name)

                if name not in rebuild:
                    rebuild.append(name)

                break

    while not queue.empty():
        name = queue.dequeue()

        for child in reverse_graph[name]:
            if child not in rebuild:
                rebuild.append(child)
                queue.enqueue(child)

    result = []

    for name in order:
        if name in rebuild:
            result.append(name)

    return result


# Find one path from a target to one of its dependencies.
def why(start, end, graph):
    if start not in graph or end not in graph:
        return []

    queue = Queue()
    queue.enqueue(start)
    parent = {start: None}

    while not queue.empty():
        name = queue.dequeue()

        if name == end:
            path = []

            while name is not None:
                path.append(name)
                name = parent[name]

            path.reverse()
            return path

        for dependency in graph[name]:
            if dependency not in parent:
                parent[dependency] = name
                queue.enqueue(dependency)

    return []


# Find all direct and indirect users of a target.
def rdeps(start, reverse_graph):
    if start not in reverse_graph:
        return []

    queue = Queue()
    queue.enqueue(start)
    found = []

    while not queue.empty():
        name = queue.dequeue()

        for child in reverse_graph[name]:
            if child not in found:
                found.append(child)
                queue.enqueue(child)

    found.sort()
    return found


# Kosaraju algorithm: find strongly connected components.
def strongly_connected(targets, graph, reverse_graph):
    visited = set()
    order = []

    def first_dfs(name):
        visited.add(name)

        for child in graph[name]:
            if child not in visited:
                first_dfs(child)

        order.append(name)

    for name in sorted(targets):
        if name not in visited:
            first_dfs(name)

    visited.clear()
    components = []

    def second_dfs(name, component):
        visited.add(name)
        component.append(name)

        for child in reverse_graph[name]:
            if child not in visited:
                second_dfs(child, component)

    while order:
        name = order.pop()

        if name not in visited:
            component = []
            second_dfs(name, component)
            component.sort()
            components.append(component)

    components.sort()
    return components


# Simulate a build with p workers and return Gantt chart data.
def simulate_workers(targets, graph, workers):
    if workers < 1:
        raise ValueError("Worker count must be at least 1")

    done = set()
    started = set()
    active = []
    schedule = []
    current_time = 0

    while len(done) < len(targets):
        finished = []

        for job in active:
            if job[0] <= current_time:
                finished.append(job)

        for job in finished:
            active.remove(job)
            done.add(job[1])

        ready = []

        for name in targets:
            if name in started:
                continue

            can_start = True

            for dependency in graph[name]:
                if dependency not in done:
                    can_start = False

            if can_start:
                ready.append(name)

        ready.sort()

        while ready and len(active) < workers:
            name = ready.pop(0)
            used_workers = []

            for job in active:
                used_workers.append(job[2])

            worker = 1

            while worker in used_workers:
                worker += 1

            finish_time = current_time + targets[name]
            active.append((finish_time, name, worker))
            schedule.append((name, worker, current_time, finish_time))
            started.add(name)

        if len(done) == len(targets):
            break

        if active:
            next_time = active[0][0]

            for job in active:
                if job[0] < next_time:
                    next_time = job[0]

            current_time = next_time
        else:
            raise ValueError("Build graph contains a cycle")

    return schedule, current_time


# Save the dependency graph in DOT format.
def save_dot(folder, targets, graph, critical):
    lines = ["digraph Builder {", "rankdir=LR;"]

    for name in targets:
        lines.append('"' + name + '" [label="' + name + ' (' + str(targets[name]) + ')"];')

    critical_edges = []

    for i in range(len(critical) - 1):
        critical_edges.append((critical[i + 1], critical[i]))

    for name in targets:
        for dependency in graph[name]:
            if (name, dependency) in critical_edges:
                lines.append('"' + name + '" -> "' + dependency + '" [color=red, penwidth=2];')
            else:
                lines.append('"' + name + '" -> "' + dependency + '";')

    lines.append("}")

    with open(os.path.join(folder, "builder_graph.dot"), "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


# Draw the dependency graph with Matplotlib.
def draw_graph(folder, targets, graph, layers, critical):
    position = {}

    for x in range(len(layers)):
        for y in range(len(layers[x])):
            name = layers[x][y]
            position[name] = (x, (len(layers[x]) - 1) / 2 - y)

    figure, axis = plt.subplots(figsize=(10, 6))
    critical_edges = []

    for i in range(len(critical) - 1):
        critical_edges.append((critical[i + 1], critical[i]))

    for name in targets:
        for dependency in graph[name]:
            x1, y1 = position[name]
            x2, y2 = position[dependency]
            color = "red" if (name, dependency) in critical_edges else "gray"
            axis.annotate("", xy=(x2, y2), xytext=(x1, y1),
                          arrowprops=dict(arrowstyle="->", color=color, lw=2,
                                          shrinkA=30, shrinkB=30))

    for name in targets:
        x, y = position[name]
        color = "tomato" if name in critical else "skyblue"
        axis.scatter(x, y, s=1900, color=color, edgecolors="black", zorder=3)
        axis.text(x, y, name + "\n" + str(targets[name]),
                  ha="center", va="center", zorder=4)

    axis.set_title("Build Dependency Graph (red = critical path)")
    axis.axis("off")
    figure.tight_layout()
    figure.savefig(os.path.join(folder, "builder_graph.png"), dpi=200)
    plt.close(figure)


# Draw the worker schedule as a Gantt chart.
def draw_gantt(folder, schedule, total_time):
    figure, axis = plt.subplots(figsize=(10, 4))

    for name, worker, start, finish in schedule:
        axis.barh(worker, finish - start, left=start, edgecolor="black")
        axis.text(start + (finish - start) / 2, worker, name,
                  ha="center", va="center")

    axis.set_yticks(list(range(1, max([item[1] for item in schedule] + [1]) + 1)))
    axis.set_yticklabels(["Worker " + str(i) for i in
                          range(1, max([item[1] for item in schedule] + [1]) + 1)])
    axis.set_xlabel("Build time")
    axis.set_title("Parallel Build - Gantt Chart (total: " + str(total_time) + ")")
    axis.grid(axis="x", linestyle="--", alpha=0.4)
    figure.tight_layout()
    figure.savefig(os.path.join(folder, "builder_gantt.png"), dpi=200)
    plt.close(figure)


def make_report(folder, order, dfs_order, layers, critical, duration,
                rebuild, targets, components, schedule, parallel_time):
    report = []
    report.append("BUILD PLAN")
    report.append("Kahn order: " + ", ".join(order))
    report.append("DFS order: " + ", ".join(dfs_order))
    report.append("Layers: " + " ".join("[" + ", ".join(layer) + "]" for layer in layers))
    report.append("Critical path: " + " -> ".join(critical) + " (" + str(duration) + ")")
    report.append("Unlimited-worker minimum time: " + str(duration))
    report.append("Rebuild: " + ", ".join(rebuild) + " (" +
                  str(len(rebuild)) + " of " + str(len(targets)) + " targets)")
    report.append("Strongly connected components: " +
                  " | ".join("{" + ", ".join(part) + "}" for part in components))
    report.append("Parallel build time: " + str(parallel_time))
    report.append("Worker schedule:")

    for name, worker, start, finish in schedule:
        report.append("  " + name + ": worker " + str(worker) +
                      ", " + str(start) + " -> " + str(finish))

    with open(os.path.join(folder, "builder_report.txt"), "w", encoding="utf-8") as file:
        file.write("\n".join(report) + "\n")

    print("\n".join(report))


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    buildfile = os.path.join(folder, "Buildfile")

    try:
        targets, source_files, graph, reverse_graph, undefined = read_buildfile(buildfile)
    except (OSError, ValueError) as error:
        print("Buildfile error:", error)
        return

    if not targets:
        print("Buildfile has no targets.")
        return

    for owner, missing in undefined:
        print("Undefined target:", owner, "->", missing)

    order = kahn(targets, graph, reverse_graph)
    dfs_order, cycle = dfs_sort(targets, graph)

    if order is None:
        print("Cycle:", " -> ".join(cycle))
        print("Strongly connected components:",
              strongly_connected(targets, graph, reverse_graph))
        return

    layers = make_layers(targets, graph, reverse_graph)
    critical, duration = critical_path(order, targets, graph)

    changed_files = []
    workers = 2
    command = "plan"

    if len(sys.argv) > 1:
        command = sys.argv[1]

    if "--changed" in sys.argv:
        index = sys.argv.index("--changed")
        if index + 1 < len(sys.argv):
            changed_files = sys.argv[index + 1].split(",")

    if "--workers" in sys.argv:
        index = sys.argv.index("--workers")
        if index + 1 < len(sys.argv):
            workers = int(sys.argv[index + 1])

    if not changed_files:
        changed_files = ["src/ui.c"]

    rebuild = incremental_build(changed_files, order, source_files, reverse_graph)
    components = strongly_connected(targets, graph, reverse_graph)
    schedule, parallel_time = simulate_workers(targets, graph, workers)

    make_report(folder, order, dfs_order, layers, critical, duration,
                rebuild, targets, components, schedule, parallel_time)

    print("why app utils:", " -> ".join(why("app", "utils", graph)))
    print("rdeps utils:", ", ".join(rdeps("utils", reverse_graph)))
    print("Changed files:", ", ".join(changed_files))
    print("Workers:", workers)

    draw_graph(folder, targets, graph, layers, critical)
    draw_gantt(folder, schedule, parallel_time)
    save_dot(folder, targets, graph, critical)

    if command == "why" and len(sys.argv) >= 4:
        print("why:", " -> ".join(why(sys.argv[2], sys.argv[3], graph)))
    elif command == "rdeps" and len(sys.argv) >= 3:
        print("rdeps:", ", ".join(rdeps(sys.argv[2], reverse_graph)))
    elif command == "build":
        print("Build targets:", ", ".join(rebuild))
    else:
        print("Graph image: builder_graph.png")
        print("Gantt image: builder_gantt.png")
        print("DOT file: builder_graph.dot")


if __name__ == "__main__":
    main()
