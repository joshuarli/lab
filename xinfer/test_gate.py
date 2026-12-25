import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

import gate


class Controls(unittest.TestCase):
    def test_production_witnesses(self):
        metadata = json.loads((gate.ROOT / "glimmer.json").read_bytes())
        config = metadata["text_config"]
        rows = gate.corpus(gate.PUBLIC)
        self.assertIn(("layers", [config["num_hidden_layers"], 4, 500000],
                       config["layer_rope_theta"]), rows)
        self.assertEqual([angle == 0 for angle in config["layer_rope_theta"]],
                         [kind == "full_attention" for kind in config["layer_types"]])
        quant = metadata["quantization"]
        widths = {quant["bits"]}
        for value in quant.values():
            if isinstance(value, dict):
                self.assertEqual((value["mode"], value["group_size"]), ("affine", 64))
                widths.add(value["bits"])
        self.assertEqual(widths, {inputs[0] for n, inputs, out in rows if n == "unpack" and len(out) == 64})
        for key in ("num_attention_heads", "num_key_value_heads"):
            for bits in widths:
                dims = [config[key] * config["head_dim"], config["hidden_size"], bits]
                self.assertIn(dims, [inputs for n, inputs, _ in rows if n == "layout"])

    def test_exact_comparison(self):
        for output in (b"", b"[2]", b"[true]", b"[1.0]", b"[NaN]", b"[1]\n[1]", b"delegated"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                gate.compare("heads", output, ([1],))

    def test_oracle_identity(self):
        rows = gate.corpus(gate.PUBLIC)
        with patch.object(gate, "vectors", return_value=rows[:-1]), self.assertRaises(ValueError):
            gate.corpus(gate.PUBLIC)

    def test_regression(self):
        for names in ([], ["layout"], ["heads"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                gate.verify(names, {"heads": "stale"}, gate.corpus(gate.PUBLIC))

    def test_checked_mutation(self):
        module = gate.source("heads")
        rows = gate.corpus(gate.PUBLIC)
        gate.evaluate("heads", module, rows)
        wrong = module.replace(b"i / group", b"i % group")
        self.assertNotEqual(wrong, module)
        with self.assertRaisesRegex(ValueError, "incorrect result"):
            gate.evaluate("heads", wrong, rows)
        with self.assertRaisesRegex(ValueError, "isolated check/run failed"):
            gate.evaluate("heads", module.replace(b"pure heads", b"proc heads"), rows)

    def test_open_interfaces(self):
        rows = gate.corpus(gate.PUBLIC)
        for name, (signature, _) in gate.TASKS.items():
            module = (f"##! Interface probe.\n## Deliberately wrong.\n"
                      f"export pure {name}({signature}) -> List[Int] {{ [-1] }}\n")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "incorrect result"):
                gate.evaluate(name, module.encode(), rows)

    def test_timeout(self):
        original = gate.run

        def delayed(kit: Path) -> bytes:
            (kit / "main.xsh").write_text('time.sleep(30s)?\nprint "late"\n')
            return original(kit, seconds=1)

        with patch.object(gate, "run", delayed), self.assertRaisesRegex(ValueError, "runtime rejected"):
            gate.evaluate("heads", gate.source("heads"), gate.corpus(gate.PUBLIC))

    def test_interrupt(self):
        with patch.object(subprocess, "run", side_effect=[KeyboardInterrupt, None]) as call:
            with self.assertRaises(KeyboardInterrupt):
                gate.run(gate.ROOT)
            self.assertEqual(call.call_args.args[0][:3], ["docker", "rm", "-f"])


if __name__ == "__main__":
    unittest.main()
