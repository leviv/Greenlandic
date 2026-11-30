"""Export a Marian model to the ONNX layout transformers.js expects.

usage: python export_onnx.py <hf model dir or id> <out dir>
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import MarianTokenizer

sys.path.insert(0, str(Path(__file__).parent / "vendor"))
from marian import generate_tokenizer_json  # noqa: E402

src, out = sys.argv[1], Path(sys.argv[2])
raw = out / "_raw"
if out.exists():
    shutil.rmtree(out)
raw.mkdir(parents=True)

subprocess.run(
    [sys.executable, "-m", "optimum.exporters.onnx", "--model", src, "--task", "text2text-generation-with-past", str(raw)],
    check=True,
)

onnx_dir = out / "onnx"
onnx_dir.mkdir()
for name in ["encoder_model", "decoder_model_merged"]:
    quantize_dynamic(raw / f"{name}.onnx", onnx_dir / f"{name}_quantized.onnx", weight_type=QuantType.QInt8, per_channel=False, reduce_range=False, extra_options={"EnableSubgraph": True, "MatMulConstBOnly": True})

for name in ["config.json", "generation_config.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.json", "source.spm", "target.spm"]:
    if (raw / name).exists():
        shutil.copy(raw / name, out / name)

tokenizer = MarianTokenizer.from_pretrained(src)
with open(out / "tokenizer.json", "w") as fp:
    json.dump(generate_tokenizer_json(src, tokenizer), fp, ensure_ascii=False)

shutil.rmtree(raw)
for f in sorted(out.rglob("*")):
    if f.is_file():
        print(f.relative_to(out), round(f.stat().st_size / 1e6, 1), "MB")
