import os
import tempfile
import unittest

import builder


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.targets = {"a": 2, "b": 3, "c": 4}
        self.graph = {"a": [], "b": ["a"], "c": ["a", "b"]}
        self.reverse = {"a": ["b", "c"], "b": ["c"], "c": []}
        self.sources = {"a": ["a.c"], "b": ["a"], "c": ["b", "c.c"]}

    def test_kahn_order(self):
        self.assertEqual(builder.kahn(self.targets, self.graph, self.reverse),
                         ["a", "b", "c"])

    def test_dfs_order(self):
        order, cycle = builder.dfs_sort(self.targets, self.graph)
        self.assertEqual(order, ["a", "b", "c"])
        self.assertEqual(cycle, [])

    def test_cycle_detection(self):
        graph = {"a": ["b"], "b": ["a"]}
        order, cycle = builder.dfs_sort({"a": 1, "b": 1}, graph)
        self.assertIsNone(order)
        self.assertEqual(cycle[0], cycle[-1])

    def test_layers(self):
        self.assertEqual(builder.make_layers(self.targets, self.graph, self.reverse),
                         [["a"], ["b"], ["c"]])

    def test_critical_path(self):
        path, duration = builder.critical_path(
            builder.kahn(self.targets, self.graph, self.reverse),
            self.targets, self.graph)
        self.assertEqual(path, ["a", "b", "c"])
        self.assertEqual(duration, 9)

    def test_incremental_build(self):
        result = builder.incremental_build(
            ["a.c"], ["a", "b", "c"], self.sources, self.reverse)
        self.assertEqual(result, ["a", "b", "c"])

    def test_why_and_rdeps(self):
        self.assertEqual(builder.why("c", "a", self.graph), ["c", "a"])
        self.assertEqual(builder.rdeps("a", self.reverse), ["b", "c"])

    def test_scc(self):
        graph = {"a": ["b"], "b": ["a", "c"], "c": []}
        reverse = {"a": ["b"], "b": ["a"], "c": ["b"]}
        parts = builder.strongly_connected({"a": 1, "b": 1, "c": 1},
                                           graph, reverse)
        self.assertEqual(parts, [["a", "b"], ["c"]])

    def test_worker_simulation(self):
        schedule, total = builder.simulate_workers(self.targets, self.graph, 2)
        self.assertEqual(total, 9)
        self.assertEqual(len(schedule), 3)

    def test_empty_and_invalid_buildfile(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "Buildfile")
            with open(path, "w", encoding="utf-8") as file:
                file.write("")
            data = builder.read_buildfile(path)
            self.assertEqual(data[0], {})

            with open(path, "w", encoding="utf-8") as file:
                file.write("broken line\n")
            with self.assertRaises(ValueError):
                builder.read_buildfile(path)

    def test_one_target(self):
        targets = {"only": 7}
        graph = {"only": []}
        reverse = {"only": []}
        self.assertEqual(builder.kahn(targets, graph, reverse), ["only"])
        self.assertEqual(builder.make_layers(targets, graph, reverse), [["only"]])
        self.assertEqual(builder.critical_path(["only"], targets, graph),
                         (["only"], 7))


    def test_large_graph(self):
        targets = {}
        graph = {}
        reverse = {}
        size = 300

        for i in range(size):
            name = "t" + str(i).zfill(3)
            targets[name] = 1
            graph[name] = []
            reverse[name] = []

        for i in range(1, size):
            name = "t" + str(i).zfill(3)
            dependency = "t" + str(i - 1).zfill(3)
            graph[name].append(dependency)
            reverse[dependency].append(name)

        order = builder.kahn(targets, graph, reverse)
        self.assertEqual(len(order), size)
        self.assertEqual(order[0], "t000")
        self.assertEqual(order[-1], "t299")

    def test_undefined_target(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "Buildfile")
            with open(path, "w", encoding="utf-8") as file:
                file.write("app : missing | 2" + chr(10))
            data = builder.read_buildfile(path)
            self.assertEqual(data[4], [("app", "missing")])


if __name__ == "__main__":
    unittest.main()
